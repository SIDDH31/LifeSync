"""Run via db/check.py. All tests are isolated from configured database URLs."""

import csv
import os
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from uuid import UUID, uuid4

import psycopg
from database import BASE, migrate, owner_transaction, training_copy
from psycopg import sql

PARAMS = None
ALICE = UUID("00000000-0000-4000-8000-000000000001")
BOB = UUID("00000000-0000-4000-8000-000000000002")


class Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if PARAMS is None:
            raise RuntimeError("Use the isolated db/check.py runner")
        cls.db = psycopg.connect(**PARAMS, autocommit=True)
        cls.addClassCleanup(cls.db.close)
        migrate(cls.db)
        migrate(cls.db)
        for _ in range(2):
            with cls.db.transaction():
                cls.db.execute((BASE / "seed.sql").read_text(encoding="utf8"))

    def setUp(self):
        self.db.execute("RESET ROLE")
        self.tx = self.db.transaction(force_rollback=True)
        self.tx.__enter__()
        self.addCleanup(self.tx.__exit__, None, None, None)
        self.db.execute("SET LOCAL search_path = lifesync, pg_catalog")
        self.db.execute("SET LOCAL TIME ZONE 'UTC'")
        self.as_user(ALICE)

    def test_time_zone_validation(self):
        for name, expected in (("UTC", True), ("Asia/Kolkata", True),
                               ("UTC-invalid", False), (None, False)):
            with self.subTest(name=name):
                self.assertEqual(self.db.execute(
                    "SELECT valid_zone(%s::text)", (name,)
                ).fetchone()[0], expected)

    def as_user(self, user, role="ls_api"):
        self.db.execute(sql.SQL("SET LOCAL ROLE {}").format(sql.Identifier(role)))
        self.db.execute("SELECT set_config('lifesync.subject',%s,true)", (str(user),))

    def one(self, query, *args):
        return self.db.execute(query, args).fetchone()[0]

    def reject(self, query, *args, error=psycopg.Error):
        with self.assertRaises(error), self.db.transaction():
            self.db.execute(query, args)

    def test_isolation(self):
        self.assertEqual(self.one("SELECT count(*) FROM users"), 1)
        task = self.one("SELECT id FROM tasks")
        self.as_user(BOB)
        self.assertEqual(self.one("SELECT count(*) FROM tasks WHERE id=%s", task), 0)
        self.reject("SELECT promise(%s)", task)
        self.reject("INSERT INTO recommendations(task_id,reason,starts_at,ends_at) "
                    "VALUES(%s,'deadline',now(),now()+interval '1 hour')", task,
                    error=psycopg.errors.ForeignKeyViolation)
        self.reject("UPDATE predictions SET priority=3", error=psycopg.errors.InsufficientPrivilege)
        self.as_user("")
        self.assertEqual(self.one("SELECT count(*) FROM users"),0)

    def test_upgrade_and_rollback(self):
        with psycopg.connect(**PARAMS, autocommit=True) as admin:
            admin.execute("CREATE DATABASE lifesync_upgrade_test")
        settings = dict(PARAMS, dbname="lifesync_upgrade_test")
        with TemporaryDirectory() as folder, psycopg.connect(**settings,autocommit=True) as conn:
            scripts = Path(folder)
            first = scripts / "001_core.sql"
            first.write_bytes((BASE / "migrations" / first.name).read_bytes())
            migrate(conn,scripts)
            failed = scripts / "002_bad.sql"
            failed.write_text("CREATE TABLE never_committed(id int); SELECT 1/0;")
            with self.assertRaises(psycopg.errors.DivisionByZero):
                migrate(conn,scripts)
            self.assertIsNone(conn.execute("SELECT to_regclass('never_committed')").fetchone()[0])
            first.write_text("-- edited")
            with self.assertRaises(ValueError):
                migrate(conn,scripts)
            migrate(conn)
            self.assertEqual(conn.execute("SELECT count(*) FROM lifesync_admin.migrations")
                             .fetchone()[0],len(list((BASE / "migrations").glob("*.sql"))))

    def test_existing_consent_and_versions_survive_009_upgrade(self):
        with psycopg.connect(**PARAMS, autocommit=True) as admin:
            admin.execute("CREATE DATABASE lifesync_consent_upgrade")
        settings = dict(PARAMS, dbname="lifesync_consent_upgrade")
        with TemporaryDirectory() as folder, psycopg.connect(**settings, autocommit=True) as conn:
            previous = Path(folder)
            for script in (BASE / "migrations").glob("00[1-8]_*.sql"):
                (previous / script.name).write_bytes(script.read_bytes())
            migrate(conn, previous)
            conn.execute("SET search_path=pg_catalog,lifesync,pg_temp")
            with owner_transaction(conn, ALICE):
                conn.execute("SET LOCAL ROLE ls_owner")
                conn.execute("SELECT provision('UTC')")
                conn.execute("SELECT consent(true,'personal-v1')")
                conn.execute("""INSERT INTO model_versions(target,data_epoch,trained_through,
                    revision,expires_at,parameters,metrics) VALUES ('focus',1,clock_timestamp(),
                    'fixture',now()+interval '1 day','{}','{}')""")
                conn.execute("SELECT consent(true,'adaptive-v2')")
            migrate(conn)
            migrate(conn)
            with owner_transaction(conn, ALICE):
                conn.execute("SET LOCAL ROLE ls_owner")
                conn.execute("UPDATE model_versions SET active=true")
                self.assertTrue(conn.execute("""SELECT m.active AND forecast_since()<=m.trained_through
                    AND m.trained_through<=a.since FROM model_versions m JOIN learning_scope a
                    USING(user_id)""").fetchone()[0])
                conn.execute("SELECT consent(false,'adaptive-v2')")
                conn.execute("SELECT consent(true,'personal-v1')")
                self.assertEqual(conn.execute("SELECT count(*) FROM model_versions").fetchone()[0], 0)
                # Even a new epoch cannot authorize training before the renewed grant.
                with self.assertRaises(psycopg.errors.RaiseException), conn.transaction():
                    conn.execute("""INSERT INTO model_versions(target,data_epoch,trained_through,
                        revision,active,expires_at,parameters,metrics) SELECT 'focus',data_epoch,
                        now()-interval '1 day','stale',true,now()+interval '1 day','{}','{}' FROM users""")

    def test_all_tables_enforce_rls(self):
        self.assertTrue(self.one("""SELECT bool_and(relrowsecurity AND relforcerowsecurity)
            FROM pg_class WHERE relnamespace='lifesync'::regnamespace AND relkind='r'"""))
        self.reject("SELECT invalidate_ml()",error=psycopg.errors.InsufficientPrivilege)
        self.reject("SELECT forecast_since()",error=psycopg.errors.InsufficientPrivilege)
        self.reject("SELECT * FROM training_rows('focus',now())",
                    error=psycopg.errors.InsufficientPrivilege)

    def test_training(self):
        self.as_user(ALICE, "ls_trainer")
        self.reject("SELECT * FROM tasks", error=psycopg.errors.InsufficientPrivilege)
        self.assertEqual(self.one("SELECT count(*) FROM training_rows('focus',now())"),0)
        self.assertEqual(self.one("SELECT label FROM training_rows('focus',now(),true)"),25)
        self.assertEqual(self.one("SELECT label FROM training_rows('completion',now(),true)"),1)
        self.as_user(BOB, "ls_trainer")
        self.assertEqual(self.one("SELECT label FROM training_rows('completion',now(),true)"),0)

    def test_opt_in_and_immutable_inputs(self):
        self.as_user(uuid4())
        self.one("SELECT provision('Asia/Kolkata')")
        self.reject("UPDATE preferences SET zone='Nonsense/Zone'", error=psycopg.errors.CheckViolation)
        self.reject("INSERT INTO tasks(title) VALUES ('   ')", error=psycopg.errors.CheckViolation)
        task = self.one("INSERT INTO tasks(title,priority) VALUES ('SYNTHETIC',1) RETURNING id")
        self.one("SELECT promise(%s)",task)
        self.reject("SELECT promise(%s)",task,error=psycopg.errors.UniqueViolation)
        self.assertEqual(self.one("SELECT count(*) FROM predictions"),0)
        self.one("SELECT consent(true,'v1')")
        session = self.one("SELECT start_focus(20,%s)",task)
        self.db.execute("UPDATE tasks SET priority=3")
        self.assertEqual(self.one("SELECT priority FROM predictions WHERE session_id=%s",session),1)
        self.assertEqual(self.one("SELECT count(*) FROM predictions"),1)
        self.one("SELECT consent(false,'v1')")
        self.one("SELECT consent(true,'v1')")
        self.assertEqual(self.one("SELECT count(*) FROM predictions"),0)
        self.assertEqual(self.one("SELECT count(*) FROM tasks"),1)
        self.assertEqual(self.one("SELECT data_epoch FROM users"),2)

    def test_timer_lifecycle(self):
        self.reject("SELECT start_focus(0)",error=psycopg.errors.CheckViolation)
        session = self.one("SELECT start_focus(25)")
        self.reject("SELECT start_focus(10)",error=psycopg.errors.UniqueViolation)
        self.one("SELECT timer_action(%s,'pause')",session)
        self.reject("SELECT timer_action(%s,'pause')",session)
        self.one("SELECT timer_action(%s,'resume')",session)
        self.one("SELECT timer_action(%s,'stop')",session)
        self.reject("SELECT review_focus(%s,tstzmultirange(tstzrange(now()-interval '2 hours',now())))",
                    session,error=psycopg.errors.CheckViolation)
        self.one("SELECT review_focus(%s,'{}')",session)
        self.assertEqual(self.one("SELECT prior_count FROM predictions WHERE session_id=%s",session),1)
        other = self.one("SELECT start_focus(5)")
        self.one("SELECT review_focus(%s,NULL,true)",other)
        self.as_user(ALICE,"ls_trainer")
        self.assertEqual(self.one("SELECT count(*) FROM training_rows('focus',clock_timestamp(),true)"),2)
        self.assertEqual(self.one("SELECT min(label) FROM training_rows('focus',clock_timestamp(),true)"),0)

    def test_competing_starts(self):
        subject = uuid4()
        with psycopg.connect(**PARAMS,autocommit=True) as connection:
            connection.execute("SET ROLE ls_api")
            with owner_transaction(connection,subject):
                connection.execute("SELECT lifesync.provision('UTC')")
        barrier = Barrier(2)

        def start():
            with psycopg.connect(**PARAMS,autocommit=True) as connection:
                connection.execute("SET ROLE ls_api")
                connection.execute("SET statement_timeout='30s'")
                barrier.wait(timeout=15)
                try:
                    with owner_transaction(connection,subject):
                        connection.execute("SELECT lifesync.start_focus(25)")
                    return "started"
                except psycopg.errors.UniqueViolation:
                    return "rejected"

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(start) for _ in range(2)]
            self.assertCountEqual([f.result() for f in futures],["started","rejected"])

    def test_expiry_at_fixed_cutoff(self):
        self.as_user(ALICE,"ls_owner")
        old = self.one("""INSERT INTO focus_sessions(zone,started_at,budget_minutes,cutoff_at,running_since)
            VALUES('UTC',now()-interval '2 hours',60,now()-interval '1 hour',now()-interval '2 hours')
            RETURNING id""")
        self.as_user(ALICE)
        self.one("SELECT start_focus(15)")
        self.assertTrue(self.one("SELECT stopped_at=cutoff_at AND confirmed IS NULL "
                                 "FROM focus_sessions WHERE id=%s",old))

    def test_optional_collection(self):
        self.one("SELECT check_in(current_date,420,3,NULL,15)")
        self.one("SELECT check_in(current_date,NULL,NULL,4)")
        self.assertEqual(self.one("SELECT mood*10+energy FROM check_ins"),34)
        self.reject("SELECT check_in(current_date,550,0)",error=psycopg.errors.CheckViolation)
        self.assertEqual(self.one("SELECT minutes FROM sleep_records"),420)
        habit = self.one("INSERT INTO habits(name,started) VALUES('SYNTHETIC',current_date) RETURNING id")
        self.reject("SELECT log_habit(%s,current_date-1,'done')",habit)
        for action in ("done","skipped"):
            self.one("SELECT log_habit(%s,current_date,%s)",habit,action)
        self.assertEqual(self.one("SELECT count(*) FROM habit_logs"),1)
        self.assertEqual(self.one("SELECT status FROM habit_logs"),"skipped")

    def test_local_cutoff_and_unknown(self):
        self.db.execute("UPDATE preferences SET zone='Asia/Kolkata'")
        task = self.one("INSERT INTO tasks(title) VALUES('SYNTHETIC') RETURNING id")
        promise = self.one("SELECT promise(%s)",task)
        self.assertTrue(self.one("""SELECT cutoff_at AT TIME ZONE zone=(local_date+1)::timestamp
                                   FROM commitments WHERE id=%s""",promise))
        self.one("SELECT task_event(%s,'complete')",task)
        self.reject("SELECT task_event(%s,'yes',%s)",task,promise)
        self.assertIsNone(self.one("SELECT outcome FROM commitment_results WHERE id=%s",promise))
        self.as_user(ALICE,"ls_owner")
        duration = self.one("""INSERT INTO commitments(task_id,committed_at,zone)
            VALUES(%s,'2026-03-08 00:00:00-05','America/New_York')
            RETURNING extract(epoch FROM cutoff_at-committed_at)/3600""",task)
        self.assertEqual(duration,23)

    def test_reconciliation_and_availability(self):
        self.as_user(ALICE,"ls_owner")
        self.db.execute("DELETE FROM task_events")
        self.as_user(ALICE)
        task, promise = self.db.execute("SELECT task_id,id FROM commitments").fetchone()
        self.assertEqual(self.one("SELECT unresolved FROM productivity(current_date-3)"),1)
        before = self.one("SELECT clock_timestamp()")
        self.one("SELECT task_event(%s,'no',%s)",task,promise)
        self.as_user(ALICE,"ls_trainer")
        self.assertEqual(self.one("SELECT count(*) FROM training_rows('completion',%s,true)",before),0)
        self.assertEqual(self.one("SELECT label FROM training_rows('completion',clock_timestamp(),true)"),0)
        self.as_user(ALICE)
        self.one("SELECT task_event(%s,'yes',%s)",task,promise)
        self.assertEqual(self.one("SELECT completed FROM productivity(current_date-3)"),1)
        self.assertEqual(self.one("SELECT count(*) FROM predictions"),0)

    def test_midnight_split(self):
        self.as_user(ALICE,"ls_owner")
        self.db.execute("""WITH t AS (SELECT current_date::timestamptz AS d)
            INSERT INTO focus_sessions(zone,started_at,budget_minutes,cutoff_at,stopped_at,
                                       timer,confirmed,reviewed_at)
            SELECT 'UTC', d-interval '10 minutes',20,d+interval '10 minutes',d+interval '10 minutes',
                   span,span,d+interval '15 minutes' FROM t,
                   LATERAL (SELECT tstzmultirange(tstzrange(d-interval '10 minutes',
                           d+interval '10 minutes','[)')) AS span) q""")
        self.as_user(ALICE)
        for day in ("current_date-1","current_date"):
            self.assertEqual(self.one(f"SELECT focus_minutes FROM productivity({day})"),10)

    def test_exact_midnight_and_empty_review(self):
        self.as_user(ALICE,"ls_owner")
        self.db.execute("""WITH t AS (SELECT current_date::timestamptz AS d)
            INSERT INTO focus_sessions(zone,started_at,budget_minutes,cutoff_at,stopped_at,
                                       confirmed,reviewed_at)
            SELECT 'UTC',d-interval '10 minutes',10,d,d,'{}',d FROM t""")
        self.as_user(ALICE)
        self.assertEqual(self.one("SELECT focus_minutes FROM productivity(current_date-1)"),0)
        self.assertIsNone(self.one("SELECT focus_minutes FROM productivity(current_date)"))
        self.assertEqual(self.one("SELECT reviewed FROM productivity(current_date)"),1)

    def test_goal_steps_cannot_link_another_owner(self):
        task = self.one("SELECT id FROM tasks")
        self.as_user(BOB)
        insert = """INSERT INTO goals(title,starting_point,deadline,weekly_minutes,source)
                    VALUES ('Finish project','',current_date+7,60,'rules') RETURNING id"""
        goal = self.one(insert)
        link = "INSERT INTO goal_steps(goal_id,position,task_id,criterion) VALUES (%s,1,%s,'Ready')"
        self.reject(link, goal, task, error=psycopg.errors.ForeignKeyViolation)
        self.as_user(ALICE)
        self.assertEqual(self.one("SELECT count(*) FROM goals"), 0)
        self.reject(link, goal, task, error=psycopg.errors.ForeignKeyViolation)
        goal = self.one(insert)
        self.db.execute(link, (goal, task))
        self.as_user(ALICE, "ls_privacy")
        data = self.one("SELECT export_account()")
        self.assertEqual(len(data["goals"]), 1)
        self.assertEqual(data["goal_steps"][0]["task_id"], str(task))
        self.one("SELECT erase_account()")
        self.as_user(ALICE)
        self.assertEqual(self.one("SELECT count(*) FROM goals"), 0)
        self.assertEqual(self.one("SELECT count(*) FROM goal_steps"), 0)

    def test_export_and_erasure(self):
        self.reject("SELECT erase_account()",error=psycopg.errors.InsufficientPrivilege)
        self.as_user(ALICE,"ls_privacy")
        data = self.one("SELECT export_account()")
        self.assertEqual(len(data["tasks"]),1)
        self.assertNotIn(str(BOB),str(data))
        self.assertNotIn("model_versions",data)
        self.one("SELECT erase_account()")
        self.as_user(ALICE)
        for relation in ("users","focus_sessions","predictions","tasks","consent_events"):
            self.assertEqual(self.one(f"SELECT count(*) FROM {relation}"),0)
        self.as_user(BOB)
        self.assertEqual(self.one("SELECT count(*) FROM predictions"),2)

    def test_retention(self):
        self.one("SELECT check_in(current_date-10,460,4)")
        self.one("SELECT check_in(current_date,400,2)")
        self.db.execute("UPDATE preferences SET retention_days=2")
        self.as_user(ALICE,"ls_privacy")
        self.one("SELECT prune()")
        self.one("SELECT prune()")
        self.as_user(ALICE)
        self.assertEqual(self.one("SELECT count(*) FROM focus_sessions"),0)
        self.assertEqual(self.one("SELECT count(*) FROM predictions"),0)
        self.assertEqual(self.one("SELECT count(*) FROM sleep_records"),1)
        self.assertEqual(self.one("SELECT data_epoch FROM users"),2)

    def test_pipeline_and_connection_reuse(self):
        with psycopg.connect(**PARAMS,autocommit=True) as conn:
            conn.execute("SET ROLE ls_trainer")
            for user, expected in ((ALICE,"1"),(BOB,"0")):
                sink = BytesIO()
                training_copy(conn,user,"completion",datetime.now(UTC),sink,synthetic=True)
                records = list(csv.DictReader(sink.getvalue().decode().splitlines()))
                self.assertEqual(len(records),1)
                self.assertEqual(records[0]["user_id"],str(user))
                self.assertEqual(records[0]["label"],expected)
                self.assertNotIn("title",records[0])
                self.assertTrue(records[0]["label_at"] >= records[0]["horizon_at"])
                self.assertIsNone(conn.execute("SELECT lifesync.subject()").fetchone()[0])
            conn.execute("SET ROLE ls_api")
            with self.assertRaises(ValueError), owner_transaction(conn,ALICE):
                raise ValueError("Simulated failure")
            self.assertIsNone(conn.execute("SELECT lifesync.subject()").fetchone()[0])

    def test_training_cli(self):
        # A fresh, isolated connection inherits only trainer permissions via SET ROLE.
        env = dict(os.environ, LIFESYNC_DATABASE_URL=psycopg.conninfo.make_conninfo(
            **PARAMS, options="-c role=ls_trainer"))
        cmd = [sys.executable, str(BASE / "database.py"), "training",
               "--subject",str(ALICE),"--target","focus",
               "--as-of",datetime.now(UTC).isoformat()]
        real = subprocess.check_output(cmd,env=env,text=True)
        self.assertEqual(list(csv.DictReader(real.splitlines())),[])
        fixture = subprocess.check_output([*cmd,"--synthetic"],env=env,text=True)
        rows = list(csv.DictReader(fixture.splitlines()))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["synthetic"],"t")
        self.assertEqual(float(rows[0]["label"]),25)

    def test_first_commitment_history(self):
        task = self.one("INSERT INTO tasks(title) VALUES('SYNTHETIC A') RETURNING id")
        self.one("SELECT task_event(%s,'defer')",task)
        self.one("SELECT promise(%s)",task)
        second = self.one("INSERT INTO tasks(title) VALUES('SYNTHETIC B') RETURNING id")
        promise = self.one("SELECT promise(%s)",second)
        row = self.db.execute("""SELECT open_count,prior_count,prior_value FROM predictions
            WHERE commitment_id=%s""",(promise,)).fetchone()
        self.assertEqual(row,(1,1,1))

    def test_model_and_feedback(self):
        task = self.one("SELECT id FROM tasks")
        suggestion = self.one("""INSERT INTO recommendations(task_id,reason,starts_at,ends_at)
             VALUES(%s,'deadline',now(),now()+interval '1 hour') RETURNING id""",task)
        self.db.execute("INSERT INTO feedback(recommendation_id,response) VALUES(%s,'accepted')",
                        (suggestion,))
        self.reject("INSERT INTO feedback(recommendation_id,response) VALUES(%s,'dismissed')",
                    suggestion,error=psycopg.errors.UniqueViolation)
        self.as_user(ALICE,"ls_owner")
        stmt = """INSERT INTO model_versions(target,data_epoch,trained_through,revision,
            active,expires_at,parameters,metrics) VALUES('focus',1,now()-interval '1 hour',
            'SYNTHETIC',true,now()+interval '1 day','{}','{}') RETURNING id"""
        model = self.one(stmt)
        self.reject(stmt,error=psycopg.errors.UniqueViolation)
        self.as_user(ALICE)
        session = self.one("SELECT start_focus(20)")
        prediction = self.one("SELECT id FROM predictions WHERE session_id=%s",session)
        insert = """INSERT INTO estimates(prediction_id,model_id,target,data_epoch,value)
                    VALUES(%s,%s,'focus',1,%s)"""
        self.reject(insert,prediction,model,21)
        self.db.execute(insert,(prediction,model,10))
        self.one("SELECT consent(false,'v2')")
        self.assertEqual(self.one("SELECT count(*) FROM estimates"),0)
        self.as_user(ALICE,"ls_owner")
        self.assertEqual(self.one("SELECT count(*) FROM model_versions"),0)
        self.reject(stmt,error=psycopg.errors.RaiseException)

    def test_identical_review_and_answer_preserve_history(self):
        session = self.one("SELECT start_focus(25)")
        self.one("SELECT review_focus(%s,'{}')", session)
        self.as_user(ALICE, "ls_owner")
        self.db.execute("DELETE FROM task_events")
        self.as_user(ALICE)
        task, commitment = self.db.execute("SELECT task_id,id FROM commitments").fetchone()
        self.one("SELECT task_event(%s,'yes',%s)", task, commitment)
        reviewed = self.one("SELECT reviewed_at FROM focus_sessions WHERE id=%s", session)
        self.one("SELECT review_focus(%s,'{}')", session)
        self.one("SELECT task_event(%s,'yes',%s)", task, commitment)
        self.assertEqual(self.one("SELECT reviewed_at FROM focus_sessions WHERE id=%s", session), reviewed)
        self.assertEqual(self.one("SELECT count(*) FROM task_events"), 1)
        self.assertEqual(self.one("SELECT count(*) FROM predictions"), 3)
        self.assertEqual(self.one("SELECT data_epoch FROM users"), 1)
        self.one("SELECT review_focus(%s,NULL,true)", session)
        self.assertEqual(self.one("SELECT count(*) FROM predictions"), 0)
        self.one("SELECT review_focus(%s,NULL,true)", session)
        self.assertEqual(self.one("SELECT data_epoch FROM users"), 2)

    def test_archive_preserves_recent_log(self):
        habit = self.one("INSERT INTO habits(name,started) VALUES('SYNTHETIC',current_date-10) RETURNING id")
        self.one("SELECT log_habit(%s,current_date,'done')", habit)
        self.reject("UPDATE habits SET archived=current_date-2", error=psycopg.errors.CheckViolation)
        self.db.execute("UPDATE habits SET archived=current_date")
        self.db.execute("UPDATE preferences SET retention_days=1")
        self.as_user(ALICE, "ls_privacy")
        self.one("SELECT prune()")
        self.as_user(ALICE)
        self.assertEqual(self.one("SELECT count(*) FROM habit_logs"), 1)

    def test_finite_deadline(self):
        for value in ("infinity", "-infinity"):
            self.reject("INSERT INTO tasks(title,due_at) VALUES('SYNTHETIC',%s)", value,
                        error=psycopg.errors.CheckViolation)
        self.db.execute("UPDATE tasks SET due_at=NULL")

    def test_live_progress_never_becomes_early_label(self):
        task = self.one("INSERT INTO tasks(title) VALUES('SYNTHETIC') RETURNING id")
        self.one("SELECT promise(%s)", task)
        for action, state in (("complete","completed"), ("reopen","open"),
                              ("defer","deferred"), ("cancel","withdrawn")):
            self.one("SELECT task_event(%s,%s)", task, action)
            self.assertEqual(self.one("SELECT state FROM commitment_progress"), state)
            self.assertIsNone(self.one("SELECT outcome FROM commitment_results WHERE task_id=%s", task))
        self.as_user(BOB)
        self.assertEqual(self.one("SELECT count(*) FROM commitment_progress"), 0)
        self.as_user(ALICE, "ls_trainer")
        self.assertEqual(self.one("SELECT count(*) FROM training_rows('completion',now(),true)"), 1)

    def test_issuance_and_forecast_erasure(self):
        self.as_user(ALICE, "ls_owner")
        model = self.one("""INSERT INTO model_versions(target,data_epoch,trained_through,revision,
            active,expires_at,parameters,metrics) VALUES('focus',1,now()-interval '1 hour',
            'SYNTHETIC',true,now()+interval '1 day','{}','{}') RETURNING id""")
        self.as_user(ALICE)
        task = self.one("SELECT id FROM tasks")
        issue = """INSERT INTO estimates(prediction_id,model_id,target,data_epoch,value)
                   VALUES(%s,%s,'focus',1,10)"""
        recommend = """INSERT INTO recommendations(task_id,prediction_id,reason,starts_at,ends_at)
                       VALUES(%s,%s,%s,now(),now()+interval '1 hour')"""
        self.reject(recommend, task, None, "forecast", error=psycopg.errors.CheckViolation)
        session = self.one("SELECT start_focus(20,%s)", task)
        pred = self.one("SELECT id FROM predictions WHERE session_id=%s", session)
        self.reject(recommend, task, pred, "forecast", error=psycopg.errors.ForeignKeyViolation)
        self.one("SELECT timer_action(%s,'pause')", session)
        self.reject(issue, pred, model, error=psycopg.errors.RaiseException)
        self.one("SELECT timer_action(%s,'resume')", session)
        self.reject(issue, pred, model, error=psycopg.errors.RaiseException)
        self.one("SELECT timer_action(%s,'stop')", session)
        session = self.one("SELECT start_focus(20,%s)", task)
        pred = self.one("SELECT id FROM predictions WHERE session_id=%s", session)
        self.db.execute(issue, (pred, model))
        self.db.execute(recommend, (task, pred, "forecast"))
        self.db.execute(recommend, (task, None, "deadline"))
        self.one("SELECT consent(false,'v2')")
        self.assertEqual(self.db.execute("SELECT reason FROM recommendations").fetchall(), [("deadline",)])

    def test_later_transaction_cannot_issue_forecast(self):
        with psycopg.connect(**PARAMS, autocommit=True) as conn:
            person = uuid4()
            conn.execute("SET ROLE ls_api")
            with owner_transaction(conn, person):
                conn.execute("SELECT lifesync.provision('UTC')")
                conn.execute("SELECT lifesync.consent(true,'SYNTHETIC')")
            conn.execute("SET ROLE ls_owner")
            with owner_transaction(conn, person):
                conn.execute("""INSERT INTO lifesync.model_versions(target,data_epoch,trained_through,
                    revision,active,expires_at,parameters,metrics) VALUES('focus',1,now(),
                    'SYNTHETIC',true,now()+interval '1 hour','{}','{}')""")
                model = conn.execute("SELECT id FROM lifesync.model_versions").fetchone()[0]
            conn.execute("SET ROLE ls_api")
            with owner_transaction(conn, person):
                conn.execute("SELECT lifesync.start_focus(20)")
            with (
                self.assertRaisesRegex(psycopg.errors.RaiseException, "original, untouched"),
                owner_transaction(conn, person),
            ):
                conn.execute("""INSERT INTO lifesync.estimates(prediction_id,model_id,target,data_epoch,value)
                    SELECT id,%s,'focus',1,10 FROM lifesync.predictions""", (model,))

    def test_task_removal(self):
        task = self.one("SELECT id FROM tasks")
        self.one("SELECT remove_record('task',%s)",task)
        self.assertIsNone(self.one("SELECT task_id FROM focus_sessions"))
        self.assertEqual(self.one("SELECT count(*) FROM predictions"),0)
        self.assertEqual(self.one("SELECT count(*) FROM commitments"),0)
