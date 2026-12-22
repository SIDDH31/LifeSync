-- Phase 11 corrections. Preserve previously applied migration checksums.
SET LOCAL ROLE ls_owner;
SET LOCAL search_path=lifesync,pg_catalog;

-- The first grant after the most recent withdrawal starts the uninterrupted
-- forecasting interval. A change in adaptive policy alone does not restart it.
CREATE FUNCTION forecast_since() RETURNS timestamptz
LANGUAGE sql STABLE SET search_path=pg_catalog,lifesync,pg_temp AS $$
    SELECT recorded_at FROM consent_events
    WHERE user_id=subject() AND granted
      AND seq>coalesce((SELECT max(seq) FROM consent_events
                        WHERE user_id=subject() AND NOT granted),0)
    ORDER BY seq LIMIT 1
$$;

CREATE OR REPLACE FUNCTION validate_model() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
DECLARE u users; since timestamptz;
BEGIN
    u := lock_user();
    since := forecast_since();
    IF since IS NULL OR NEW.data_epoch<>u.data_epoch
       OR NEW.trained_through<since OR NEW.trained_through>clock_timestamp()
       OR NEW.expires_at<=clock_timestamp() THEN
        RAISE EXCEPTION 'Invalid training generation, consent or time';
    END IF;
    RETURN NEW;
END $$;

CREATE OR REPLACE FUNCTION stage_personal(payload jsonb, report jsonb, valid_until timestamptz)
RETURNS boolean LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
DECLARE u users; through_at timestamptz; since timestamptz;
BEGIN
    u:=lock_user();
    since := forecast_since();
    through_at:=(payload->>'through')::timestamptz;
    IF since IS NULL OR u.synthetic OR (payload->>'epoch')::bigint IS DISTINCT FROM u.data_epoch
      OR through_at IS NULL OR through_at NOT BETWEEN since AND clock_timestamp() OR valid_until<=clock_timestamp()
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

-- Keep the commitment even when there is no adaptive permission. Only the
-- optional score requires a decision and estimate from the current interval.
CREATE OR REPLACE FUNCTION lifesync_web.commitment_risks()
RETURNS TABLE(task_id uuid,cutoff_at timestamptz,probability float8)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
    SELECT c.task_id,c.cutoff_at,
        CASE WHEN m.id IS NOT NULL AND e.support_count IS NOT NULL AND
          p.decided_at>=a.since AND e.issued_at>=a.since
        THEN e.value END
    FROM commitment_progress c
    LEFT JOIN learning_scope a ON a.user_id=c.user_id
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
