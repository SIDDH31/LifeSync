"""SQL for a transaction already scoped to one authenticated subject.

Only internal constants choose relations, functions and column names. All
caller data uses bound parameters. RLS also applies inside subqueries.
"""

from psycopg import sql
from psycopg.types.multirange import Multirange
from psycopg.types.range import Range

from .common import required
from .learning import drift, evaluate, signals

TASKS = """SELECT t.id,title,priority,difficulty,block_minutes,due_at,created_at,
    (updated_at,(SELECT max(seq) FROM task_events e WHERE e.user_id=t.user_id
        AND e.task_id=t.id AND commitment_id IS NULL)) AS _rev,
    CASE (SELECT e.kind FROM task_events e WHERE e.user_id=t.user_id AND e.task_id=t.id
        AND commitment_id IS NULL ORDER BY effective_at DESC,seq DESC LIMIT 1)
        WHEN 'complete' THEN 'completed' WHEN 'defer' THEN 'deferred'
        WHEN 'cancel' THEN 'cancelled' ELSE 'open' END AS state
    FROM tasks t WHERE t.user_id=subject()"""

READ = {
    "goals": """SELECT id,title,starting_point,deadline,weekly_minutes,source,created_at,
        (SELECT jsonb_agg(jsonb_build_object('task_id',s.task_id,'criterion',s.criterion)
           ORDER BY s.position) FROM goal_steps s
           WHERE s.user_id=g.user_id AND s.goal_id=g.id) AS steps
        FROM goals g WHERE g.user_id=subject()""",
    "scheduled": """SELECT s.id,s.task_id,s.starts_at,s.ends_at,s.proposed_start,s.response,s.rating,
        s.version AS _rev,
        EXISTS(SELECT FROM time_windows w WHERE w.kind='busy' AND w.starts_at<s.ends_at
            AND w.ends_at>s.starts_at) OR NOT coalesce(tstzrange(s.starts_at,s.ends_at)
            <@ (SELECT range_agg(tstzrange(w.starts_at,w.ends_at)) FROM time_windows w
                 WHERE w.kind='available'),false) AS conflict
        FROM scheduled s WHERE s.user_id=subject()""",
    "tasks": TASKS,
    "habits": "SELECT id,name,started,archived,updated_at AS _rev FROM habits WHERE user_id=subject()",
    "time_windows": "SELECT id,kind,starts_at,ends_at,updated_at AS _rev FROM time_windows WHERE user_id=subject()",
    "commitments": """SELECT c.id,c.task_id,c.zone,c.local_date,c.committed_at,c.cutoff_at,
        coalesce(p.state,c.outcome,'unresolved') AS state
        FROM commitment_results c LEFT JOIN commitment_progress p USING(user_id,id)
        WHERE c.user_id=subject()""",
    "focus_sessions": """SELECT id,task_id,zone,started_at,budget_minutes,cutoff_at,
        running_since,stopped_at,timer,confirmed,reviewed_at,discarded,updated_at AS _rev,
        cutoff_at<=statement_timestamp() AS expired FROM focus_sessions WHERE user_id=subject()""",
}


class Repository:
    def __init__(self, db):
        self.db = db

    def one(self, query, *args):
        return self.db.execute(query, args).fetchone()

    def owner(self):
        return required(
            self.one("""SELECT user_id,display_name,created_at,
            (SELECT max(seq) FROM consent_events) AS _rev,
            EXISTS(SELECT FROM learning_scope) AS adaptive,
            coalesce((SELECT granted FROM consent_events ORDER BY seq DESC LIMIT 1),false) AS ml_consent
            FROM users WHERE user_id=subject() AND NOT synthetic""")
        )

    def settings(self):
        return required(
            self.one("""SELECT zone,preferred_start,preferred_end,retention_days,break_minutes,daily_limit,strict_hours,
            updated_at AS _rev FROM preferences WHERE user_id=subject()""")
        )

    def update(self, table, data, item=None):
        assignments = sql.SQL(",").join(
            sql.SQL("{}=%s").format(sql.Identifier(k)) for k in data
        )
        query = sql.SQL("UPDATE {} SET {} WHERE user_id=subject()").format(
            sql.Identifier(table), assignments
        )
        args = list(data.values())
        if item is not None:
            query += sql.SQL(" AND id=%s")
            args.append(item)
        self.db.execute(query, args)

    def create(self, table, data):
        query = sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING id").format(
            sql.Identifier(table),
            sql.SQL(",").join(map(sql.Identifier, data)),
            sql.SQL(",").join(sql.Placeholder() for _ in data),
        )
        return self.one(query, *data.values())["id"]

    def get(self, table, item):
        return required(self.one(READ[table] + " AND id=%s", item))

    def listing(self, table, limit, after):
        query = READ[table]
        args = []
        if after:
            query += " AND id>%s"
            args.append(after)
        return self.db.execute(
            query + " ORDER BY id LIMIT %s", [*args, limit]
        ).fetchall()

    def remove(self, table, item):
        if table == "goals":
            self.db.execute(
                "DELETE FROM goals WHERE user_id=subject() AND id=%s", (item,)
            )
        elif table == "time_windows":
            self.db.execute(
                "DELETE FROM time_windows WHERE user_id=subject() AND id=%s", (item,)
            )
        else:
            kind = {
                "tasks": "task",
                "habits": "habit",
                "commitments": "commitment",
                "focus_sessions": "focus",
            }
            self.one("SELECT remove_record(%s,%s)", kind[table], item)

    def link_step(self, goal, position, task, criterion):
        self.db.execute(
            "INSERT INTO goal_steps(goal_id,position,task_id,criterion) VALUES (%s,%s,%s,%s)",
            (goal, position, task, criterion),
        )

    def retry(self, key):
        return self.one(
            """SELECT resource,body_hash FROM lifesync_web.retries
            WHERE user_id=subject() AND key_hash=%s AND expires>now()""",
            key,
        )

    def remember(self, key, body, item):
        self.db.execute(
            """INSERT INTO lifesync_web.retries(key_hash,body_hash,resource)
            VALUES (%s,%s,%s) ON CONFLICT(user_id,key_hash) DO UPDATE SET
            resource=excluded.resource, body_hash=excluded.body_hash, expires=excluded.expires""",
            (key, body, item),
        )

    def habit_activity(self, day, limit, after):
        # Page habits before joining logs so a long streak never splits a page.
        return self.db.execute(
            """WITH page AS (
                SELECT user_id,id FROM habits
                WHERE user_id=subject() AND archived IS NULL AND started<=%s
                  AND (%s::uuid IS NULL OR id>%s::uuid)
                ORDER BY id LIMIT %s)
            SELECT p.id,l.local_date,l.status,l.zone,l.updated_at AS _rev
            FROM page p LEFT JOIN habit_logs l
              ON l.user_id=p.user_id AND l.habit_id=p.id
              AND l.local_date BETWEEN %s::date-30 AND %s
            ORDER BY p.id,l.local_date DESC""",
            (day, after, after, limit, day, day),
        ).fetchall()

    def habit_log(self, item, day):
        return self.one(
            """SELECT local_date,status,zone,updated_at AS _rev FROM habit_logs
            WHERE user_id=subject() AND habit_id=%s AND local_date=%s""",
            item,
            day,
        )

    def delete_log(self, item, day):
        self.db.execute(
            "DELETE FROM habit_logs WHERE user_id=subject() AND habit_id=%s AND local_date=%s",
            (item, day),
        )

    def daily(self, day):
        return self.one(
            """SELECT coalesce(s.wake_date,c.local_date,d.local_date) AS local_date,
            coalesce(s.zone,c.zone,d.zone) AS zone,minutes AS sleep_minutes,mood,energy,activity_minutes,
            greatest(s.updated_at,c.updated_at,d.updated_at) AS _rev
            FROM sleep_records s FULL JOIN check_ins c ON (s.user_id,s.wake_date)=(c.user_id,c.local_date)
            FULL JOIN daily_logs d ON (coalesce(s.user_id,c.user_id),coalesce(s.wake_date,c.local_date))
              =(d.user_id,d.local_date)
            WHERE coalesce(s.user_id,c.user_id,d.user_id)=subject()
              AND coalesce(s.wake_date,c.local_date,d.local_date)=%s""",
            day,
        )

    def delete_daily(self, day):
        for table, column in (
            ("sleep_records", "wake_date"),
            ("check_ins", "local_date"),
            ("daily_logs", "local_date"),
        ):
            self.db.execute(
                sql.SQL("DELETE FROM {} WHERE user_id=subject() AND {}=%s").format(
                    sql.Identifier(table), sql.Identifier(column)
                ),
                (day,),
            )

    def save_daily(self, day, data, partial):
        if not partial:
            self.delete_daily(day)
        self.one(
            "SELECT check_in(%s,%s,%s,%s,%s)",
            day,
            data.sleep_minutes,
            data.mood,
            data.energy,
            data.activity_minutes,
        )

    def review(self, item, data):
        spans = None
        if data.intervals is not None:
            spans = Multirange([Range(i.starts_at, i.ends_at) for i in data.intervals])
        self.one(
            "SELECT review_focus(%s,%s::tstzmultirange,%s)", item, spans, data.discard
        )

    def calendar(self):
        return self.one("""SELECT zone,statement_timestamp() AS instant,
            (statement_timestamp() AT TIME ZONE zone)::date AS today FROM preferences
            WHERE user_id=subject()""")

    def personal_input(self, item, target):
        return self.one(
            "SELECT * FROM lifesync_web.personal_input(%s,%s)", item, target
        )

    def issue(self, row, estimate):
        self.db.execute(
            """INSERT INTO estimates(prediction_id,model_id,target,data_epoch,
            value,factors,support_count,validation_error) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)""",
            (
                row["prediction_id"],
                row["model_id"],
                row["target"],
                row["data_epoch"],
                estimate.value,
                estimate.factors,
                estimate.support_count,
                estimate.validation_error,
            ),
        )

    def abstain(self, item, target, reason):
        self.one("SELECT lifesync_web.abstain(%s,%s,%s)", item, target, reason)

    def patterns(self, start, end):
        hours = self.db.execute(
            """WITH windows AS (
            SELECT extract(hour FROM started_at AT TIME ZONE zone)::int AS hour,
                budget_minutes,confirmed,reviewed_at,
                coalesce((SELECT sum(extract(epoch FROM upper(i)-lower(i)))/60
                          FROM unnest(confirmed) i),0)::float8 AS minutes
            FROM focus_sessions WHERE user_id=subject() AND NOT discarded
                AND (started_at AT TIME ZONE zone)::date BETWEEN %s AND %s
                AND coalesce(stopped_at,cutoff_at)<=statement_timestamp())
            SELECT hour,count(reviewed_at) AS reviewed,count(*)-count(reviewed_at) AS pending,
                coalesce(sum(budget_minutes) FILTER(WHERE confirmed IS NOT NULL),0) AS planned,
                sum(minutes) FILTER(WHERE confirmed IS NOT NULL) AS minutes
            FROM windows GROUP BY hour ORDER BY hour""",
            (start, end),
        ).fetchall()
        for row in hours:
            row["share"] = row["minutes"] / row["planned"] if row["planned"] else None
        versions = self.db.execute(
            "SELECT * FROM lifesync_web.reliability(%s,%s)", (start, end)
        ).fetchall()
        return {"hours": hours, "versions": versions}

    def evidence(self):
        return evaluate(
            self.db.execute("SELECT * FROM lifesync_web.learning_rows()").fetchall()
        )

    def decision_features(self):
        return self.db.execute("""SELECT p.target,p.budget_minutes,p.local_hour,
            (p.decided_at AT TIME ZONE a.zone)::date AS day
            FROM predictions p JOIN learning_scope a USING(user_id,data_epoch)
            LEFT JOIN focus_sessions f ON (p.user_id,p.session_id)=(f.user_id,f.id)
            LEFT JOIN commitments c ON (p.user_id,p.commitment_id)=(c.user_id,c.id)
            WHERE p.decided_at>=a.since AND p.decided_at>=statement_timestamp()-interval '114 days'
            AND coalesce(f.zone,c.zone)=a.zone""").fetchall()

    def associations(self):
        # Counts and comparisons are descriptive, never prediction features.
        habit_prompt = self.one("""
            SELECT h.id, h.name,
                count(*) FILTER (WHERE g.status='done') AS done,
                count(*) FILTER (WHERE g.status='missed') AS missed
            FROM learning_scope a JOIN habits h USING(user_id)
            LEFT JOIN habit_logs g ON (g.user_id,g.habit_id)=(h.user_id,h.id)
                AND g.zone=a.zone AND g.updated_at>=a.since
                AND g.local_date>=greatest(a.today-7,(a.since AT TIME ZONE a.zone)::date)
                AND g.local_date<a.today
            WHERE h.archived IS NULL AND h.started<=a.today
              AND NOT EXISTS (SELECT FROM habit_logs t
                  WHERE (t.user_id,t.habit_id,t.local_date)=(h.user_id,h.id,a.today))
            GROUP BY h.id,h.name
            ORDER BY missed DESC, done DESC, h.id LIMIT 1""")
        deferred = self.db.execute("""SELECT t.id,t.title,count(DISTINCT (e.recorded_at AT TIME ZONE a.zone)::date) AS days
            FROM task_events e JOIN learning_scope a USING(user_id) JOIN tasks t ON (t.user_id,t.id)=(e.user_id,e.task_id)
            WHERE e.kind='defer' AND e.recorded_at>=a.since GROUP BY t.id,t.title HAVING
            count(DISTINCT (e.recorded_at AT TIME ZONE a.zone)::date)>1 ORDER BY days DESC,t.id LIMIT 5""").fetchall()
        habits = self.db.execute("""WITH daily AS (
            SELECT c.local_date,avg((c.outcome='yes')::int)::float8 AS rate
            FROM commitment_results c JOIN learning_scope a USING(user_id)
            WHERE c.committed_at>=a.since AND c.outcome IN ('yes','no') AND c.zone=a.zone
            GROUP BY c.local_date)
            SELECT h.id,h.name,avg(d.rate) FILTER (WHERE g.status='done') AS first,
                avg(d.rate) FILTER (WHERE g.status='missed') AS second,
                count(*) FILTER (WHERE g.status='done') AS n_first,
                count(*) FILTER (WHERE g.status='missed') AS n_second
            FROM habit_logs g JOIN learning_scope a USING(user_id)
            JOIN habits h ON (g.user_id,g.habit_id)=(h.user_id,h.id)
            JOIN daily d ON d.local_date=g.local_date
            WHERE g.zone=a.zone AND g.updated_at>=a.since AND g.status IN ('done','missed')
            GROUP BY h.id,h.name HAVING count(DISTINCT g.status)=2
            ORDER BY count(*) DESC,h.id LIMIT 5""").fetchall()
        focus = self.one("""WITH sessions AS (
            SELECT f.task_id IS NOT NULL AS linked,
                coalesce((SELECT sum(extract(epoch FROM upper(i)-lower(i)))/60 FROM unnest(f.confirmed) i),0)
                 / f.budget_minutes AS share
            FROM focus_sessions f JOIN learning_scope a USING(user_id)
            WHERE f.started_at>=a.since AND f.confirmed IS NOT NULL AND f.reviewed_at<statement_timestamp())
            SELECT 'Linked to a task' AS name, avg(share) FILTER (WHERE linked) AS first,
                avg(share) FILTER (WHERE NOT linked) AS second,
                count(*) FILTER (WHERE linked) AS n_first,count(*) FILTER (WHERE NOT linked) AS n_second
            FROM sessions HAVING count(DISTINCT linked)=2""")
        # This summary describes retained reviews during this opt-in. Deleting an
        # unrelated record invalidates training data, not the user's review history.
        reviews = self.one("""SELECT count(*) FILTER(WHERE f.first_response='accepted') AS accepted,
            count(*) FILTER(WHERE f.first_response='edited') AS edited,
            count(*) FILTER(WHERE f.first_response='dismissed') AS dismissed,
            count(*) FILTER(WHERE f.first_response IN ('accepted','edited') AND f.response='dismissed') AS released,
            count(*) FILTER(WHERE rating='helpful') AS helpful,
            count(*) FILTER(WHERE rating='unhelpful') AS unhelpful
            FROM feedback f JOIN recommendations r ON (r.user_id,r.id)=(f.user_id,f.recommendation_id)
            JOIN learning_scope a ON f.user_id=a.user_id
            WHERE f.learning_epoch IS NOT NULL AND r.proposed_start IS NOT NULL AND r.created_at>=a.since""")
        return {
            "deferred": deferred,
            "focus": focus,
            "habits": habits,
            "habit_prompt": habit_prompt,
            "reviews": reviews,
        }

    def plan_inputs(self, items, start, end, personalized):
        tasks = self.db.execute(
            TASKS + " AND t.id=ANY(%s) ORDER BY t.id", (items,)
        ).fetchall()
        risks = self.db.execute(
            """SELECT DISTINCT ON(task_id) * FROM lifesync_web.commitment_risks()
            WHERE task_id=ANY(%s) ORDER BY task_id,cutoff_at""",
            (items,),
        ).fetchall()
        for risk in risks:
            task = next(t for t in tasks if t["id"] == risk["task_id"])
            if task["due_at"] is None or risk["cutoff_at"] <= task["due_at"]:
                task.update(due_at=risk["cutoff_at"], committed=True)
            if personalized:
                task["probability"] = risk["probability"]
        history = signals([])
        if personalized:
            alerts = {
                d.target
                for d in drift(self.decision_features(), self.calendar()["today"])
                if d.alert
            }
            history = signals(
                [item for item in self.evidence() if item.signal not in alerts]
            )
            if alerts:
                history["feedback"] = []
            if "completion" in alerts:
                for task in tasks:
                    task.pop("probability", None)
        windows = self.db.execute(
            READ["time_windows"] + " AND starts_at<%s AND ends_at>%s ORDER BY id",
            (end, start),
        ).fetchall()
        pins = self.db.execute(
            """SELECT id,task_id,starts_at,ends_at FROM scheduled WHERE user_id=subject()
            AND ((starts_at<%s AND ends_at>%s) OR task_id=ANY(%s)) ORDER BY id""",
            (end, start, items),
        ).fetchall()
        busy = self.db.execute("""SELECT started_at AS starts_at,cutoff_at AS ends_at
            FROM focus_sessions WHERE stopped_at IS NULL AND cutoff_at>statement_timestamp()
            ORDER BY id""").fetchall()
        return tasks, {
            "windows": windows,
            "pins": pins,
            "busy": busy,
            "history": history,
        }

    def record_plan(self, task, original, start, response, adjusted):
        item = self.one(
            """INSERT INTO recommendations(task_id,reason,proposed_start,starts_at,ends_at)
            VALUES (%s,%s,%s,%s,%s::timestamptz+make_interval(mins=>%s)) RETURNING id""",
            task["id"],
            "deadline" if task["due_at"] else "availability",
            original,
            start,
            start,
            task["block_minutes"],
        )
        self.db.execute(
            "INSERT INTO feedback(recommendation_id,response,adjusted) VALUES (%s,%s,%s)",
            (item["id"], response, adjusted),
        )

    def rate_plan(self, item, rating):
        self.db.execute(
            "UPDATE feedback SET rating=%s WHERE recommendation_id=%s", (rating, item)
        )

    def release(self, item):
        self.db.execute(
            "UPDATE feedback SET response='dismissed' WHERE recommendation_id=%s",
            (item,),
        )

    def metrics(self, start, end):
        return self.db.execute(
            """WITH days AS (SELECT %s::date+n AS day
              FROM generate_series(0,%s::date-%s::date) n)
            SELECT day AS local_date, m.focus_minutes,m.completed,m.missed,
                greatest(0,m.unresolved-l.live) AS unresolved,m.withdrawn,m.awaiting_review,
                m.reviewed,m.discarded_count,l.*,h.*,s.minutes AS sleep_minutes,c.mood,c.energy,d.activity_minutes
            FROM days CROSS JOIN LATERAL productivity(day) m
            CROSS JOIN LATERAL (SELECT count(*) AS live,count(*) FILTER(WHERE state='completed')
                AS live_completed FROM commitment_progress WHERE local_date=day) l
            CROSS JOIN LATERAL (SELECT count(*) FILTER(WHERE status='done') AS done,
                count(*) FILTER(WHERE status='missed') AS habit_missed,
                count(*) FILTER(WHERE status='skipped') AS skipped,
                count(*) FILTER(WHERE status IS NULL) AS unreported
                FROM habits a LEFT JOIN habit_logs g ON g.user_id=a.user_id AND g.habit_id=a.id
                 AND g.local_date=day WHERE a.started<=day AND (a.archived IS NULL OR a.archived>=day)) h
            LEFT JOIN sleep_records s ON s.wake_date=day AND s.user_id=subject()
            LEFT JOIN check_ins c ON c.local_date=day AND c.user_id=subject()
            LEFT JOIN daily_logs d ON d.local_date=day AND d.user_id=subject()
            ORDER BY day""",
            (start, end, start),
        ).fetchall()
