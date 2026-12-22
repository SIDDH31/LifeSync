-- Accepted suggestions remain in the owner-scoped recommendation and feedback ledger.
SET LOCAL ROLE ls_owner;
SET LOCAL search_path=lifesync,pg_catalog;

ALTER TABLE tasks ADD COLUMN difficulty smallint NOT NULL DEFAULT 2 CHECK(difficulty BETWEEN 1 AND 3);
GRANT INSERT(difficulty), UPDATE(difficulty) ON tasks TO ls_api;
ALTER TABLE preferences
    ADD COLUMN break_minutes integer NOT NULL DEFAULT 5 CHECK(break_minutes BETWEEN 0 AND 60),
    ADD COLUMN daily_limit integer NOT NULL DEFAULT 480 CHECK(daily_limit BETWEEN 1 AND 1440),
    ADD COLUMN strict_hours boolean NOT NULL DEFAULT false,
    ADD CONSTRAINT preferred_required CHECK(NOT strict_hours OR preferred_start IS NOT NULL);
GRANT UPDATE(break_minutes,daily_limit,strict_hours) ON preferences TO ls_api;

-- A non-null original start distinguishes Phase 10 decisions from legacy previews.
-- The chosen interval has the same duration. No model foreign key can erase a booking.
ALTER TABLE recommendations ADD COLUMN proposed_start timestamptz,
    ADD CONSTRAINT plan_origin CHECK(proposed_start IS NULL OR
      (isfinite(proposed_start) AND isfinite(starts_at) AND isfinite(ends_at)
        AND prediction_id IS NULL AND ends_at-starts_at<=interval '24 hours'));
GRANT INSERT(proposed_start) ON recommendations TO ls_api;

CREATE VIEW scheduled WITH (security_invoker=true) AS
SELECT r.user_id,r.id,r.task_id,r.starts_at,r.ends_at,r.proposed_start,f.response,f.version
FROM recommendations r JOIN feedback f
  ON (r.user_id,r.id)=(f.user_id,f.recommendation_id)
WHERE r.proposed_start IS NOT NULL AND f.response IN ('accepted','edited');
GRANT SELECT ON scheduled TO ls_api;

-- Independent final guard against double booking, including competing writes.
CREATE FUNCTION protect_schedule() RETURNS trigger LANGUAGE plpgsql
SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
DECLARE r recommendations; gap interval;
BEGIN
    PERFORM lock_user();
    SELECT * INTO STRICT r FROM recommendations WHERE id=NEW.recommendation_id;
    IF r.proposed_start IS NULL THEN RETURN NEW; END IF;
    IF NEW.response='dismissed' AND TG_OP='INSERT' THEN RETURN NEW; END IF;
    IF r.starts_at<=clock_timestamp() THEN RAISE EXCEPTION 'Block already started'; END IF;
    IF NEW.response='dismissed' THEN RETURN NEW; END IF;
    SELECT make_interval(mins=>break_minutes) INTO STRICT gap FROM preferences;
    IF EXISTS(SELECT FROM scheduled s WHERE s.id<>r.id AND
         ((s.task_id=r.task_id AND s.ends_at>clock_timestamp()) OR
          (s.ends_at+gap>r.starts_at AND s.starts_at<r.ends_at+gap))) THEN
        RAISE EXCEPTION 'Plan conflict';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER protect_schedule BEFORE INSERT OR UPDATE ON feedback
    FOR EACH ROW EXECUTE FUNCTION protect_schedule();

-- Only a current, reviewed decision's estimate can be used as an urgency signal.
-- The API cannot ask this function to score a hypothetical start.
CREATE FUNCTION lifesync_web.commitment_risks()
RETURNS TABLE(task_id uuid,cutoff_at timestamptz,probability float8)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
    SELECT c.task_id,c.cutoff_at,
        CASE WHEN m.id IS NOT NULL AND e.support_count IS NOT NULL AND
          (SELECT granted FROM consent_events ORDER BY seq DESC LIMIT 1)
        THEN e.value END
    FROM commitment_progress c
    LEFT JOIN predictions p ON (p.user_id,p.commitment_id)=(c.user_id,c.id)
        AND p.data_epoch=(SELECT data_epoch FROM users WHERE user_id=subject())
        AND p.decided_at<=statement_timestamp() AND p.abstention IS NULL
    LEFT JOIN estimates e ON (e.user_id,e.prediction_id)=(p.user_id,p.id)
    LEFT JOIN model_versions m ON (m.user_id,m.id)=(e.user_id,e.model_id)
        AND m.active AND m.expires_at>statement_timestamp() AND e.issued_at<=statement_timestamp()
        AND (m.metrics->'synthetic'='false'::jsonb OR
             (current_database()='lifesync_test' AND m.metrics->'synthetic'='true'::jsonb))
        AND m.metrics->>'review'='approved' AND m.parameters->>'format'='personal-v1'
    WHERE c.user_id=subject() AND c.state='open'
$$;
GRANT EXECUTE ON FUNCTION lifesync_web.commitment_risks() TO ls_api;

-- Only past resolved observations from the current consent epoch. Never expose
-- individual labels or compare two owners. Ignore a change of time zone.
CREATE FUNCTION lifesync_web.plan_history()
RETURNS TABLE(target text,bucket int)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
    WITH observations AS (
        SELECT p.target, (CASE WHEN p.target='focus' THEN p.local_hour ELSE p.weekday END)::int AS bucket,
            CASE WHEN p.target='focus' THEN p.label/p.budget_minutes ELSE p.label END AS value
        FROM labeled p JOIN preferences a USING(user_id)
        LEFT JOIN focus_sessions f ON (f.user_id,f.id)=(p.user_id,p.session_id)
        LEFT JOIN commitments c ON (c.user_id,c.id)=(p.user_id,p.commitment_id)
        WHERE p.user_id=subject() AND p.label IS NOT NULL AND p.label_at<statement_timestamp()
            AND p.decided_at>=statement_timestamp()-interval '8 weeks' AND p.decided_at<statement_timestamp()
            AND coalesce(f.zone,c.zone)=a.zone
    ), scored AS (
        SELECT o.*, avg(o.value) OVER(PARTITION BY o.target) AS mean FROM observations o
    )
    SELECT s.target,s.bucket FROM scored s GROUP BY s.target,s.bucket
    HAVING count(*)>=3 AND avg(s.value)>max(s.mean)+0.000001
$$;
GRANT EXECUTE ON FUNCTION lifesync_web.plan_history() TO ls_api;
