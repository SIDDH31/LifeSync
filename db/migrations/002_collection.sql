SET LOCAL ROLE ls_owner;
SET LOCAL search_path = lifesync, pg_catalog;

CREATE FUNCTION lock_user() RETURNS users LANGUAGE plpgsql AS $$
DECLARE u users;
BEGIN
    SELECT * INTO STRICT u FROM users WHERE user_id=subject() FOR UPDATE;
    RETURN u;
END $$;

CREATE FUNCTION provision(z text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    INSERT INTO users DEFAULT VALUES;
    INSERT INTO preferences(zone) VALUES(z);
END $$;

CREATE FUNCTION invalidate_ml() RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    UPDATE users SET data_epoch=data_epoch+1 WHERE user_id=subject();
    DELETE FROM predictions WHERE user_id=subject();
    DELETE FROM model_versions WHERE user_id=subject();
END $$;

CREATE FUNCTION consent(allow_ml boolean, policy text) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    PERFORM lock_user();
    IF NOT allow_ml THEN PERFORM invalidate_ml(); END IF;
    INSERT INTO consent_events(granted,policy_version) VALUES(allow_ml,policy);
END $$;

CREATE FUNCTION minutes_in(spans tstzmultirange) RETURNS double precision
LANGUAGE sql IMMUTABLE STRICT AS $$
    SELECT coalesce(sum(extract(epoch FROM upper(i)-lower(i))),0)::double precision/60
    FROM unnest(spans) i
$$;

-- Direct reconciliation takes precedence over the last in-window state transition.
CREATE VIEW commitment_results WITH (security_invoker=true) AS
SELECT c.*, CASE WHEN c.cutoff_at<=clock_timestamp() THEN
    CASE e.kind WHEN 'complete' THEN 'yes' WHEN 'defer' THEN 'no' WHEN 'cancel' THEN 'withdrawn'
                WHEN 'reopen' THEN NULL ELSE e.kind END END AS outcome,
    CASE WHEN e.seq IS NOT NULL THEN greatest(c.cutoff_at,e.recorded_at) END AS available_at
FROM commitments c
LEFT JOIN LATERAL (
    SELECT * FROM task_events t WHERE t.user_id=c.user_id AND t.task_id=c.task_id
    AND (t.commitment_id=c.id OR (t.commitment_id IS NULL AND t.effective_at>=c.committed_at
         AND t.effective_at<c.cutoff_at))
    ORDER BY (t.commitment_id IS NOT NULL) DESC,t.effective_at DESC,t.seq DESC LIMIT 1
) e ON true;

CREATE VIEW labeled WITH (security_invoker=true) AS
SELECT p.*,u.synthetic,
    CASE WHEN p.target='focus' THEN minutes_in(s.confirmed)
         WHEN c.outcome='yes' THEN 1 WHEN c.outcome='no' THEN 0 END AS label,
    coalesce(s.reviewed_at,c.available_at) AS label_at
FROM predictions p JOIN users u USING(user_id,data_epoch)
LEFT JOIN focus_sessions s ON (s.user_id,s.id)=(p.user_id,p.session_id)
LEFT JOIN commitment_results c ON (c.user_id,c.id)=(p.user_id,p.commitment_id)
WHERE (SELECT granted FROM consent_events WHERE user_id=p.user_id ORDER BY seq DESC LIMIT 1);

-- Called by the two start commands only. No caller-supplied feature JSON or historical time.
CREATE FUNCTION snapshot(which text, anchor uuid, task uuid, at_time timestamptz,
                           horizon timestamptz, z text, budget integer) RETURNS void LANGUAGE plpgsql AS $$
DECLARE choice consent_events; t tasks; n integer; prior float8; workload integer;
BEGIN
    SELECT * INTO choice FROM consent_events WHERE user_id=subject() ORDER BY seq DESC LIMIT 1;
    IF choice.granted IS DISTINCT FROM true OR choice.recorded_at>at_time THEN RETURN; END IF;
    IF task IS NOT NULL THEN
        SELECT * INTO STRICT t FROM tasks WHERE user_id=subject() AND id=task;
    END IF;
    IF which='focus' THEN
        SELECT count(*), percentile_cont(0.5) WITHIN GROUP(ORDER BY label/budget_minutes)
        INTO n,prior FROM labeled WHERE target=which AND label_at<at_time AND label IS NOT NULL;
    ELSE
        SELECT count(*),avg(label) INTO n,prior FROM labeled
        WHERE target=which AND label_at<at_time AND label IS NOT NULL;
        SELECT count(*) INTO workload FROM commitments c
        WHERE c.cutoff_at>at_time AND c.committed_at<at_time AND c.id<>anchor
        AND coalesce((SELECT e.kind FROM task_events e WHERE e.task_id=c.task_id
            AND e.user_id=c.user_id AND e.commitment_id IS NULL
            AND e.effective_at>=c.committed_at AND e.effective_at<at_time
            ORDER BY effective_at DESC,seq DESC LIMIT 1),'reopen')='reopen';
    END IF;
    INSERT INTO predictions(target,session_id,commitment_id,consent_seq,data_epoch,
        decided_at,horizon_at,weekday,local_hour,budget_minutes,priority,task_age_minutes,
        deadline_minutes,open_count,prior_count,prior_value)
    SELECT which,CASE WHEN which='focus' THEN anchor END,
        CASE WHEN which='completion' THEN anchor END,choice.seq,u.data_epoch,at_time,horizon,
        extract(isodow FROM at_time AT TIME ZONE z),extract(hour FROM at_time AT TIME ZONE z),
        coalesce(budget,t.block_minutes),t.priority,extract(epoch FROM at_time-t.created_at)/60,
        extract(epoch FROM t.due_at-at_time)/60,workload,n,prior
    FROM users u WHERE u.user_id=subject();
END $$;

CREATE FUNCTION promise(task uuid) RETURNS uuid LANGUAGE plpgsql AS $$
DECLARE c commitments;
BEGIN
    PERFORM lock_user();
    PERFORM 1 FROM tasks WHERE user_id=subject() AND id=task FOR UPDATE;
    IF NOT FOUND OR (SELECT kind FROM task_events WHERE task_id=task AND commitment_id IS NULL
                      ORDER BY effective_at DESC,seq DESC LIMIT 1) IN ('complete','cancel') THEN
        RAISE EXCEPTION 'An open task is required';
    END IF;
    INSERT INTO commitments(task_id,committed_at,zone)
    SELECT task,clock_timestamp(),zone FROM preferences WHERE user_id=subject()
    RETURNING * INTO STRICT c;
    PERFORM snapshot('completion',c.id,task,c.committed_at,c.cutoff_at,c.zone,NULL);
    RETURN c.id;
END $$;

CREATE FUNCTION task_event(task uuid, action text, promise_id uuid DEFAULT NULL)
RETURNS void LANGUAGE plpgsql AS $$
DECLARE c commitments;
BEGIN
    PERFORM lock_user();
    IF promise_id IS NOT NULL THEN
        SELECT * INTO STRICT c FROM commitments WHERE id=promise_id AND task_id=task;
        IF c.cutoff_at>clock_timestamp() THEN RAISE EXCEPTION 'Day still open'; END IF;
        IF EXISTS(SELECT FROM commitment_results WHERE id=c.id AND outcome IS NOT NULL) THEN
            PERFORM invalidate_ml();
        END IF;
    END IF;
    INSERT INTO task_events(task_id,kind,commitment_id,effective_at)
        VALUES(task,action,promise_id,clock_timestamp());
END $$;

CREATE FUNCTION start_focus(minutes integer, task uuid DEFAULT NULL) RETURNS uuid LANGUAGE plpgsql AS $$
DECLARE s focus_sessions; instant timestamptz;
BEGIN
    PERFORM lock_user();
    IF task IS NOT NULL THEN
        PERFORM 1 FROM tasks WHERE id=task FOR UPDATE;
        IF NOT FOUND THEN RAISE EXCEPTION 'Unknown task'; END IF;
    END IF;
    instant := clock_timestamp();
    UPDATE focus_sessions SET stopped_at=cutoff_at,
        timer=CASE WHEN running_since IS NULL THEN timer ELSE
            timer+tstzmultirange(tstzrange(running_since,cutoff_at,'[)')) END,
        running_since=NULL WHERE stopped_at IS NULL AND cutoff_at<=instant;
    INSERT INTO focus_sessions(task_id,zone,started_at,budget_minutes,cutoff_at,running_since)
        SELECT task,zone,instant,minutes,instant+make_interval(mins=>minutes),instant FROM preferences
        WHERE user_id=subject() RETURNING * INTO STRICT s;
    PERFORM snapshot('focus',s.id,task,instant,s.cutoff_at,s.zone,minutes);
    RETURN s.id;
END $$;

CREATE FUNCTION timer_action(session uuid, action text) RETURNS void LANGUAGE plpgsql AS $$
DECLARE s focus_sessions; instant timestamptz;
BEGIN
    PERFORM lock_user();
    SELECT * INTO STRICT s FROM focus_sessions WHERE id=session AND stopped_at IS NULL FOR UPDATE;
    instant := least(clock_timestamp(),s.cutoff_at);
    IF instant=s.cutoff_at THEN action := 'stop'; END IF;
    IF action='resume' AND s.running_since IS NULL THEN
        UPDATE focus_sessions SET running_since=instant WHERE id=session;
    ELSIF action='stop' OR (action='pause' AND s.running_since IS NOT NULL) THEN
        UPDATE focus_sessions SET running_since=NULL,
          stopped_at=CASE WHEN action='stop' THEN instant END,
          timer=CASE WHEN s.running_since IS NULL THEN s.timer ELSE
            s.timer+tstzmultirange(tstzrange(s.running_since,instant,'[)')) END WHERE id=session;
    ELSE RAISE EXCEPTION 'Invalid timer transition'; END IF;
END $$;

CREATE FUNCTION review_focus(session uuid, reviewed tstzmultirange DEFAULT NULL,
                             discard boolean DEFAULT false) RETURNS void LANGUAGE plpgsql AS $$
DECLARE s focus_sessions;
BEGIN
    PERFORM lock_user();
    SELECT * INTO STRICT s FROM focus_sessions WHERE id=session FOR UPDATE;
    IF s.stopped_at IS NULL THEN
        PERFORM timer_action(session,'stop');
    END IF;
    IF s.reviewed_at IS NOT NULL THEN PERFORM invalidate_ml(); END IF;
    UPDATE focus_sessions SET confirmed=CASE WHEN NOT discard THEN coalesce(reviewed,timer) END,
        discarded=discard, reviewed_at=clock_timestamp() WHERE id=session;
END $$;

-- A single optional daily interaction. Null fields leave earlier answers alone.
CREATE FUNCTION check_in(day_on date, sleep_minutes integer DEFAULT NULL,
                         mood_level integer DEFAULT NULL, energy_level integer DEFAULT NULL,
                         active_minutes integer DEFAULT NULL) RETURNS void LANGUAGE plpgsql AS $$
DECLARE z text;
BEGIN
    PERFORM lock_user();
    SELECT zone INTO STRICT z FROM preferences;
    IF day_on IS NULL OR day_on>(clock_timestamp() AT TIME ZONE z)::date THEN
        RAISE EXCEPTION 'Invalid local date';
    END IF;
    IF sleep_minutes IS NOT NULL THEN
        INSERT INTO sleep_records(wake_date,zone,minutes) VALUES(day_on,z,sleep_minutes)
        ON CONFLICT(user_id,wake_date) DO UPDATE SET minutes=excluded.minutes;
    END IF;
    IF mood_level IS NOT NULL OR energy_level IS NOT NULL THEN
        INSERT INTO check_ins(local_date,zone,mood,energy) VALUES(day_on,z,mood_level,energy_level)
        ON CONFLICT(user_id,local_date) DO UPDATE SET mood=coalesce(excluded.mood,check_ins.mood),
            energy=coalesce(excluded.energy,check_ins.energy);
    END IF;
    IF active_minutes IS NOT NULL THEN
        INSERT INTO daily_logs(local_date,zone,activity_minutes) VALUES(day_on,z,active_minutes)
        ON CONFLICT(user_id,local_date) DO UPDATE SET activity_minutes=excluded.activity_minutes;
    END IF;
END $$;

CREATE FUNCTION log_habit(habit uuid, day_on date, result text) RETURNS void LANGUAGE plpgsql AS $$
DECLARE z text;
BEGIN
    PERFORM lock_user();
    SELECT zone INTO STRICT z FROM preferences;
    IF day_on>(clock_timestamp() AT TIME ZONE z)::date OR NOT EXISTS (
        SELECT FROM habits WHERE id=habit AND started<=day_on AND (archived IS NULL OR archived>=day_on)
    ) THEN RAISE EXCEPTION 'Habit is not scheduled on that date'; END IF;
    INSERT INTO habit_logs(habit_id,local_date,status,zone) VALUES(habit,day_on,result,z)
    ON CONFLICT(user_id,habit_id,local_date) DO UPDATE SET status=excluded.status;
END $$;
