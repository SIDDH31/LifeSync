-- Phase 11. Preserve the first review even if a block is subsequently released.
SET LOCAL ROLE ls_owner;
SET LOCAL search_path=lifesync,pg_catalog;

ALTER TABLE feedback ADD COLUMN first_response text
    CHECK(first_response IN ('accepted','edited','dismissed')),
    ADD COLUMN learning_epoch bigint, ADD COLUMN decision_zone text,
    ADD COLUMN adjusted boolean NOT NULL DEFAULT true,
    ADD COLUMN rating text CHECK(rating IN ('helpful','unhelpful'));
GRANT INSERT(adjusted), UPDATE(rating) ON feedback TO ls_api;

CREATE FUNCTION capture_response() RETURNS trigger LANGUAGE plpgsql
SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
BEGIN
    NEW.first_response:=NEW.response;
    IF (SELECT granted AND policy_version='adaptive-v2' FROM consent_events ORDER BY seq DESC LIMIT 1) THEN
        SELECT u.data_epoch,a.zone INTO NEW.learning_epoch,NEW.decision_zone
          FROM users u JOIN preferences a USING(user_id) WHERE u.user_id=subject();
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER initial_response BEFORE INSERT ON feedback FOR EACH ROW EXECUTE FUNCTION capture_response();

-- A quality rating can arrive after a start. It cannot change the reservation.
DROP TRIGGER protect_schedule ON feedback;
CREATE TRIGGER protect_schedule BEFORE INSERT OR UPDATE OF response ON feedback
    FOR EACH ROW EXECUTE FUNCTION protect_schedule();
CREATE OR REPLACE VIEW scheduled WITH (security_invoker=true) AS
SELECT r.user_id,r.id,r.task_id,r.starts_at,r.ends_at,r.proposed_start,f.response,f.version,f.rating
FROM recommendations r JOIN feedback f
  ON (r.user_id,r.id)=(f.user_id,f.recommendation_id)
WHERE r.proposed_start IS NOT NULL AND f.response IN ('accepted','edited');

-- Explicit opt-in to analysis of habits and schedule feedback is prospective.
CREATE VIEW learning_scope WITH (security_invoker=true) AS
    SELECT u.user_id,u.data_epoch,a.zone,c.recorded_at AS since,
        (statement_timestamp() AT TIME ZONE a.zone)::date AS today
    FROM users u JOIN preferences a USING(user_id)
    JOIN LATERAL (SELECT * FROM consent_events WHERE user_id=u.user_id
                  ORDER BY seq DESC LIMIT 1) c ON true
    WHERE u.user_id=subject() AND c.granted AND c.policy_version='adaptive-v2';
GRANT SELECT ON learning_scope TO ls_api;

-- Replace the provisional three-observation heuristic. Only closed local days
-- enter the walk-forward comparison, with the actual date each label arrived.
DROP FUNCTION lifesync_web.plan_history();
CREATE FUNCTION lifesync_web.learning_rows()
RETURNS TABLE(signal text,bucket int,day date,known date,value float8)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
    SELECT p.target,(CASE WHEN p.target='focus' THEN p.local_hour ELSE p.weekday END)::int,
        (p.decided_at AT TIME ZONE a.zone)::date,(p.label_at AT TIME ZONE a.zone)::date,
        CASE WHEN p.target='focus' THEN p.label/p.budget_minutes ELSE p.label END
    FROM labeled p JOIN learning_scope a USING(user_id,data_epoch)
    LEFT JOIN focus_sessions f ON (f.user_id,f.id)=(p.user_id,p.session_id)
    LEFT JOIN commitments c ON (c.user_id,c.id)=(p.user_id,p.commitment_id)
    WHERE p.label IS NOT NULL AND coalesce(f.zone,c.zone)=a.zone AND p.decided_at>=a.since
        AND (p.decided_at AT TIME ZONE a.zone)::date>=a.today-112
        AND (p.label_at AT TIME ZONE a.zone)::date<a.today
        -- Avoid reinforcing times the ranker itself selected. A commitment
        -- may have been made before the related reservation was accepted.
        AND NOT EXISTS (
            SELECT FROM recommendations r JOIN feedback v
                ON (r.user_id,r.id)=(v.user_id,v.recommendation_id)
            WHERE r.user_id=p.user_id AND v.adjusted AND v.response IN ('accepted','edited')
              AND r.starts_at<p.horizon_at AND r.ends_at>p.decided_at
              AND (r.task_id=coalesce(c.task_id,f.task_id) OR (p.target='focus' AND f.task_id IS NULL)))
    UNION ALL
    SELECT 'feedback',extract(hour FROM r.proposed_start AT TIME ZONE a.zone)::int,
        (r.created_at AT TIME ZONE a.zone)::date,(f.updated_at AT TIME ZONE a.zone)::date,
        CASE WHEN f.rating IS NOT NULL THEN (f.rating='helpful')::int::float8
             ELSE (f.first_response='accepted')::int::float8 END
    FROM recommendations r JOIN feedback f ON (r.user_id,r.id)=(f.user_id,f.recommendation_id)
    JOIN learning_scope a ON a.user_id=r.user_id AND a.data_epoch=f.learning_epoch
    WHERE r.created_at>=a.since AND r.proposed_start IS NOT NULL AND NOT f.adjusted
        AND f.decision_zone=a.zone AND f.first_response IN ('accepted','dismissed')
        AND f.response=f.first_response
        AND (r.created_at AT TIME ZONE a.zone)::date>=a.today-112
        AND (f.updated_at AT TIME ZONE a.zone)::date<a.today
$$;
GRANT EXECUTE ON FUNCTION lifesync_web.learning_rows() TO ls_api;

-- Explicit reset keeps definitions, current task status, live commitments and reservations.
CREATE FUNCTION lifesync_web.reset_history() RETURNS void LANGUAGE plpgsql
SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
BEGIN
    PERFORM lock_user();
    IF EXISTS(SELECT FROM focus_sessions WHERE stopped_at IS NULL AND cutoff_at>clock_timestamp())
        THEN RAISE EXCEPTION 'Finish active timer before reset'; END IF;
    PERFORM consent(false,'adaptive-v2');
    DELETE FROM focus_sessions;
    DELETE FROM check_ins;
    DELETE FROM sleep_records;
    DELETE FROM daily_logs;
    DELETE FROM habit_logs;
    DELETE FROM commitments WHERE cutoff_at<=statement_timestamp();
    -- Keep only the state needed by current tasks and still-open commitment days.
    DELETE FROM task_events e WHERE e.commitment_id IS NULL
      AND NOT EXISTS(SELECT FROM commitments c WHERE c.task_id=e.task_id AND e.effective_at>=c.committed_at)
      AND (e.kind='reopen' OR EXISTS(SELECT FROM task_events o WHERE o.task_id=e.task_id
        AND o.commitment_id IS NULL AND (o.effective_at,o.seq)>(e.effective_at,e.seq)));
    DELETE FROM recommendations r WHERE r.ends_at<=statement_timestamp()
        OR NOT EXISTS(SELECT FROM scheduled s WHERE s.id=r.id);
    UPDATE feedback SET rating=NULL,learning_epoch=NULL,decision_zone=NULL,first_response=NULL,adjusted=true;
    DELETE FROM time_windows WHERE ends_at<=statement_timestamp();
END $$;
GRANT EXECUTE ON FUNCTION lifesync_web.reset_history() TO ls_api;

-- The offline trainer can stage an inert candidate only. No promotion privileges.
CREATE FUNCTION stage_personal(payload jsonb, report jsonb, valid_until timestamptz)
RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
DECLARE u users; through_at timestamptz; choice consent_events;
BEGIN
    u:=lock_user();
    SELECT * INTO STRICT choice FROM consent_events ORDER BY seq DESC LIMIT 1;
    through_at:=(payload->>'through')::timestamptz;
    IF NOT choice.granted OR u.synthetic OR (payload->>'epoch')::bigint IS DISTINCT FROM u.data_epoch
      OR through_at NOT BETWEEN choice.recorded_at AND clock_timestamp() OR valid_until<=clock_timestamp()
      OR payload->>'format' IS DISTINCT FROM 'personal-v1' OR pg_column_size(payload)>32768
      OR report->>'review' IS DISTINCT FROM 'pending'
      OR report->'synthetic' IS DISTINCT FROM to_jsonb(current_database()='lifesync_test')
      OR report->>'sha256' IS NULL OR report->>'sha256' !~ '^[a-f0-9]{64}$'
      THEN RAISE EXCEPTION 'Candidate no longer eligible'; END IF;
    IF EXISTS(SELECT FROM model_versions m WHERE m.data_epoch=u.data_epoch AND m.target=payload->>'target'
              AND m.trained_through>=through_at) THEN RETURN false; END IF;
    INSERT INTO model_versions(target,data_epoch,trained_through,revision,expires_at,parameters,metrics)
      VALUES(payload->>'target',u.data_epoch,through_at,payload->>'revision',valid_until,payload,report);
    RETURN true;
END $$;
CREATE FUNCTION last_personal(wanted text) RETURNS timestamptz
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
    SELECT max(m.trained_through) FROM model_versions m JOIN users USING(user_id,data_epoch)
    WHERE m.user_id=subject() AND m.target=wanted AND m.parameters->>'format'='personal-v1'
$$;
GRANT EXECUTE ON FUNCTION stage_personal(jsonb,jsonb,timestamptz),last_personal(text) TO ls_trainer;
