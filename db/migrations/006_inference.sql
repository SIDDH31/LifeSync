-- Preserve the existing owner policies, export and erasure cascades.
SET LOCAL ROLE ls_owner;
SET LOCAL search_path = lifesync, pg_catalog;

ALTER TABLE predictions ADD COLUMN abstention text CHECK (abstention IN
    ('insufficient_history','no_validated_model','invalid_model','low_confidence','inference_failed'));
ALTER TABLE estimates
    ADD COLUMN factors text[] NOT NULL DEFAULT '{}' CHECK(cardinality(factors)<=2),
    ADD COLUMN support_count integer CHECK(support_count>0),
    ADD COLUMN validation_error float8 CHECK(validation_error BETWEEN 0 AND 1440),
    ADD COLUMN rating text CHECK(rating IN ('helpful','unhelpful')),
    ADD COLUMN rated_at timestamptz,
    ADD CONSTRAINT dated_rating CHECK((rating IS NULL)=(rated_at IS NULL));
GRANT INSERT(factors,support_count,validation_error) ON estimates TO ls_api;

-- Legacy records remain readable. Each new reviewed revision is unambiguous.
CREATE UNIQUE INDEX personal_revision ON model_versions(user_id,target,data_epoch,revision)
    WHERE parameters->>'format'='personal-v1';

-- Only the offline owner can switch versions. A failed switch rolls back atomically.
CREATE FUNCTION activate_personal(candidate uuid) RETURNS void
LANGUAGE plpgsql SET search_path=pg_catalog,lifesync,pg_temp AS $$
DECLARE m model_versions;
BEGIN
    PERFORM lock_user();
    SELECT * INTO STRICT m FROM model_versions WHERE user_id=subject() AND id=candidate
        AND parameters->>'format'='personal-v1' AND metrics->>'review'='approved'
        AND (metrics->'synthetic'='false'::jsonb OR
             (current_database()='lifesync_test' AND metrics->'synthetic'='true'::jsonb))
        AND metrics->>'sha256' ~ '^[a-f0-9]{64}$' AND revision ~ '^[a-zA-Z0-9._-]{1,64}$'
        FOR UPDATE;
    UPDATE model_versions SET active=false WHERE user_id=subject() AND target=m.target AND active;
    -- Existing valid_model trigger rechecks consent, epoch, training time and expiry.
    UPDATE model_versions SET active=true WHERE user_id=subject() AND id=candidate;
END $$;

-- No user-supplied timestamp, feature dictionary, outcomes, or global artifact lookup.
CREATE FUNCTION lifesync_web.personal_input(anchor uuid, wanted text)
RETURNS TABLE(user_id uuid, prediction_id uuid, target text, feature_version integer, data_epoch bigint,
    decided_at timestamptz, horizon_at timestamptz, weekday smallint, local_hour smallint,
    budget_minutes integer, priority smallint, task_age_minutes numeric, deadline_minutes numeric,
    open_count integer, prior_count integer, prior_value float8, model_id uuid, revision text,
    trained_through timestamptz, parameters jsonb, checksum text)
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
    SELECT p.user_id,p.id,p.target,p.feature_version,p.data_epoch,p.decided_at,p.horizon_at,p.weekday,
           p.local_hour,p.budget_minutes,p.priority,p.task_age_minutes,p.deadline_minutes,
           p.open_count,p.prior_count,p.prior_value,m.id,m.revision,m.trained_through,
           CASE WHEN pg_column_size(m.parameters)<=32768 AND length(m.parameters::text)<=32768
                THEN m.parameters END,m.metrics->>'sha256'
    FROM predictions p JOIN users u USING(user_id,data_epoch)
    LEFT JOIN model_versions m ON (m.user_id,m.target,m.data_epoch)=(p.user_id,p.target,p.data_epoch)
        AND m.active AND m.trained_through<p.decided_at AND m.expires_at>clock_timestamp()
        AND m.metrics->>'review'='approved'
        AND (m.metrics->'synthetic'='false'::jsonb OR
             (current_database()='lifesync_test' AND m.metrics->'synthetic'='true'::jsonb))
    WHERE p.user_id=subject() AND p.decision_tx=pg_current_xact_id()
        AND p.target=wanted AND coalesce(p.session_id,p.commitment_id)=anchor
        AND p.abstention IS NULL AND (SELECT granted FROM consent_events ORDER BY seq DESC LIMIT 1)
$$;

CREATE FUNCTION lifesync_web.abstain(anchor uuid, wanted text, why text) RETURNS void
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
    UPDATE predictions p SET abstention=why
    WHERE p.user_id=subject() AND p.decision_tx=pg_current_xact_id()
        AND p.target=wanted AND coalesce(p.session_id,p.commitment_id)=anchor
        AND p.abstention IS NULL AND NOT EXISTS
            (SELECT FROM estimates e WHERE (e.user_id,e.prediction_id)=(p.user_id,p.id))
$$;

-- Keep the results read path separate from the feature query.
CREATE FUNCTION lifesync_web.forecast_detail(anchor uuid, wanted text)
RETURNS TABLE(decided_at timestamptz,horizon_at timestamptz,prior_count integer,
    value float8,revision text,abstention text,factors text[],support_count integer,
    validation_error float8,rating text,issued_at timestamptz,outcome float8,observed_at timestamptz)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
    SELECT p.decided_at,p.horizon_at,p.prior_count,
           CASE WHEN m.id IS NOT NULL THEN e.value END,m.revision,d.abstention,
           e.factors,e.support_count,e.validation_error,e.rating,e.issued_at,
           CASE WHEN p.label_at<=statement_timestamp() THEN p.label END,
           CASE WHEN p.label IS NOT NULL AND p.label_at<=statement_timestamp() THEN p.label_at END
    FROM labeled p JOIN predictions d ON (d.user_id,d.id)=(p.user_id,p.id)
    LEFT JOIN estimates e ON (e.user_id,e.prediction_id)=(p.user_id,p.id)
    LEFT JOIN model_versions m ON (m.user_id,m.id)=(e.user_id,e.model_id)
        AND m.active AND m.expires_at>statement_timestamp()
    WHERE p.user_id=subject() AND p.target=wanted AND coalesce(p.session_id,p.commitment_id)=anchor
$$;

CREATE FUNCTION lifesync_web.rate_forecast(anchor uuid,wanted text,answer text) RETURNS boolean
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
    UPDATE estimates e SET rating=answer,rated_at=CASE WHEN answer IS NOT NULL THEN clock_timestamp() END
    FROM predictions p, model_versions m
    WHERE e.user_id=subject() AND (p.user_id,p.id)=(e.user_id,e.prediction_id)
        AND p.target=wanted AND coalesce(p.session_id,p.commitment_id)=anchor
        AND (m.user_id,m.id)=(e.user_id,e.model_id) AND m.active AND m.expires_at>clock_timestamp()
        AND (SELECT granted FROM consent_events ORDER BY seq DESC LIMIT 1)
    RETURNING true
$$;

GRANT EXECUTE ON FUNCTION lifesync_web.personal_input(uuid,text),
    lifesync_web.abstain(uuid,text,text),lifesync_web.forecast_detail(uuid,text),
    lifesync_web.rate_forecast(uuid,text,text) TO ls_api;

-- Historical monitoring includes resolved outcomes only in the loss denominator.
CREATE FUNCTION lifesync_web.reliability(first_day date,last_day date)
RETURNS TABLE(target text,revision text,issued bigint,observed bigint,loss float8,baseline_loss float8)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
    WITH scored AS (
        SELECT p.target,m.revision,m.id,e.value,
            CASE WHEN p.label_at<=statement_timestamp() THEN p.label END AS actual,
            p.prior_value*CASE WHEN p.target='focus' THEN p.budget_minutes ELSE 1 END AS baseline
        FROM labeled p JOIN estimates e ON (e.user_id,e.prediction_id)=(p.user_id,p.id)
        JOIN model_versions m ON (m.user_id,m.id)=(e.user_id,e.model_id)
        LEFT JOIN focus_sessions s ON (s.user_id,s.id)=(p.user_id,p.session_id)
        LEFT JOIN commitments c ON (c.user_id,c.id)=(p.user_id,p.commitment_id)
        WHERE p.user_id=subject() AND m.expires_at>statement_timestamp()
          AND m.parameters->>'format'='personal-v1' AND p.prior_value IS NOT NULL
          AND (p.decided_at AT TIME ZONE coalesce(s.zone,c.zone))::date BETWEEN first_day AND last_day
    )
    SELECT target,revision,count(*),count(actual),
        avg(CASE WHEN target='focus' THEN abs(value-actual) ELSE (value-actual)^2 END),
        avg(CASE WHEN target='focus' THEN abs(baseline-actual) ELSE (baseline-actual)^2 END)
    FROM scored GROUP BY target,id,revision ORDER BY target,revision
$$;
GRANT EXECUTE ON FUNCTION lifesync_web.reliability(date,date) TO ls_api;
