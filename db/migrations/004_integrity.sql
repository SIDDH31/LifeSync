-- Phase 4.1. Existing decisions cannot be reissued in a later transaction.
SET LOCAL ROLE ls_owner;
SET LOCAL search_path = lifesync, pg_catalog;

ALTER TABLE predictions ADD COLUMN decision_tx xid8;
ALTER TABLE predictions ALTER COLUMN decision_tx SET DEFAULT pg_current_xact_id();
ALTER TABLE tasks ADD CONSTRAINT finite_due CHECK (isfinite(due_at));
ALTER TABLE predictions ADD CONSTRAINT finite_slack
    CHECK (deadline_minutes > '-Infinity'::numeric AND deadline_minutes < 'Infinity'::numeric);

CREATE FUNCTION check_issue_boundary() RETURNS trigger LANGUAGE plpgsql
SECURITY DEFINER SET search_path = pg_catalog,lifesync,pg_temp AS $$
BEGIN
    PERFORM lock_user();
    IF NOT EXISTS (
        SELECT FROM predictions p LEFT JOIN focus_sessions s
          ON (s.user_id,s.id)=(p.user_id,p.session_id)
        WHERE p.id=NEW.prediction_id AND p.decision_tx=pg_current_xact_id()
          AND (p.target='completion' OR (s.version=1 AND s.running_since=s.started_at))
    ) THEN RAISE EXCEPTION 'Forecast must accompany the original, untouched decision'; END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER issue_boundary BEFORE INSERT ON estimates
    FOR EACH ROW EXECUTE FUNCTION check_issue_boundary();

-- A forecast must point to an issued estimate. Expiry and withdrawal cascade.
ALTER TABLE recommendations ADD CONSTRAINT forecast_source
    CHECK ((reason='forecast')=(prediction_id IS NOT NULL)),
    ADD CONSTRAINT issued_source FOREIGN KEY(user_id,prediction_id)
        REFERENCES estimates(user_id,prediction_id) ON DELETE CASCADE;

CREATE OR REPLACE FUNCTION task_event(task uuid, action text, promise_id uuid DEFAULT NULL)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog,lifesync,pg_temp AS $$
DECLARE c commitments; previous text;
BEGIN
    PERFORM lock_user();
    IF promise_id IS NOT NULL THEN
        SELECT * INTO STRICT c FROM commitments WHERE id=promise_id AND task_id=task;
        IF c.cutoff_at>clock_timestamp() THEN RAISE EXCEPTION 'Day still open'; END IF;
        SELECT outcome INTO previous FROM commitment_results WHERE id=c.id;
        IF previous=action THEN RETURN; END IF;
        IF previous IS NOT NULL THEN PERFORM invalidate_ml(); END IF;
    END IF;
    INSERT INTO task_events(task_id,kind,commitment_id,effective_at)
        VALUES(task,action,promise_id,clock_timestamp());
END $$;

CREATE OR REPLACE FUNCTION review_focus(session uuid, reviewed tstzmultirange DEFAULT NULL,
                                        discard boolean DEFAULT false)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog,lifesync,pg_temp AS $$
DECLARE s focus_sessions; accepted tstzmultirange;
BEGIN
    PERFORM lock_user();
    SELECT * INTO STRICT s FROM focus_sessions WHERE id=session FOR UPDATE;
    IF s.stopped_at IS NULL THEN
        PERFORM timer_action(session,'stop');
        SELECT * INTO STRICT s FROM focus_sessions WHERE id=session;
    END IF;
    accepted := CASE WHEN NOT discard THEN coalesce(reviewed,s.timer) END;
    IF s.reviewed_at IS NOT NULL THEN
        IF s.discarded=discard AND s.confirmed IS NOT DISTINCT FROM accepted THEN RETURN; END IF;
        PERFORM invalidate_ml();
    END IF;
    UPDATE focus_sessions SET confirmed=accepted, discarded=discard, reviewed_at=clock_timestamp()
        WHERE id=session;
END $$;

-- Serialize a log and an archive edit on their shared habit row.
CREATE FUNCTION check_archive() RETURNS trigger LANGUAGE plpgsql
SECURITY DEFINER SET search_path = pg_catalog,lifesync,pg_temp AS $$
BEGIN
    IF EXISTS (SELECT FROM habit_logs WHERE habit_id=NEW.id AND local_date>NEW.archived) THEN
        RAISE EXCEPTION 'Archive date precedes an existing log' USING ERRCODE='23514';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER archive_boundary BEFORE UPDATE OF archived ON habits
    FOR EACH ROW EXECUTE FUNCTION check_archive();

CREATE OR REPLACE FUNCTION log_habit(habit uuid, day_on date, result text) RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog,lifesync,pg_temp AS $$
DECLARE z text; h habits;
BEGIN
    PERFORM lock_user();
    SELECT zone INTO STRICT z FROM preferences;
    SELECT * INTO STRICT h FROM habits WHERE id=habit FOR UPDATE;
    IF day_on>(clock_timestamp() AT TIME ZONE z)::date OR day_on<h.started OR day_on>h.archived
    THEN RAISE EXCEPTION 'Habit is not scheduled on that date'; END IF;
    INSERT INTO habit_logs(habit_id,local_date,status,zone) VALUES(habit,day_on,result,z)
    ON CONFLICT(user_id,habit_id,local_date) DO UPDATE SET status=excluded.status;
END $$;

-- Only finalized commitment_results can enter training. This view is for live counts.
CREATE VIEW commitment_progress WITH (security_invoker=true) AS
SELECT c.user_id, c.id, c.task_id, c.local_date, c.cutoff_at,
       CASE e.kind WHEN 'complete' THEN 'completed' WHEN 'defer' THEN 'deferred'
                   WHEN 'cancel' THEN 'withdrawn' ELSE 'open' END AS state
FROM commitments c
LEFT JOIN LATERAL (
    SELECT kind FROM task_events t
    WHERE t.user_id=c.user_id AND t.task_id=c.task_id AND t.commitment_id IS NULL
      AND t.effective_at>=c.committed_at AND t.effective_at<c.cutoff_at
    ORDER BY effective_at DESC,seq DESC LIMIT 1
) e ON true
WHERE c.cutoff_at>statement_timestamp();
GRANT SELECT ON commitment_progress TO ls_api;
