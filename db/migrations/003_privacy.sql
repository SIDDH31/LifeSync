SET LOCAL ROLE ls_owner;
SET LOCAL search_path = lifesync,pg_catalog;

-- Compute on read so corrections, midnight boundaries and deletion affect totals immediately.
CREATE FUNCTION productivity(day_on date)
RETURNS TABLE(focus_minutes float8, completed bigint, missed bigint, unresolved bigint, withdrawn bigint,
              awaiting_review bigint, reviewed bigint, discarded_count bigint)
LANGUAGE sql STABLE AS $$
    WITH bounds AS (
        SELECT tstzrange(day_on::timestamp AT TIME ZONE zone,
                        (day_on+1)::timestamp AT TIME ZONE zone,'[)') AS period FROM preferences
    ), windows AS (
        SELECT confirmed, discarded, period, reviewed_at,
            coalesce(stopped_at,cutoff_at)<@period
                AND coalesce(stopped_at,cutoff_at)<=statement_timestamp() AS ended,
            started_at>=lower(period) OR coalesce(stopped_at,cutoff_at)>lower(period) AS touches
        FROM focus_sessions CROSS JOIN bounds
        WHERE tstzrange(started_at,coalesce(stopped_at,cutoff_at),'[]') && period
    ), times AS (
        SELECT minutes_in(range_agg(confirmed * tstzmultirange(period))
                       FILTER (WHERE touches)) AS minutes,
            count(*) FILTER(WHERE ended AND reviewed_at IS NULL) AS pending,
            count(*) FILTER(WHERE ended AND confirmed IS NOT NULL) AS confirmed_count,
            count(*) FILTER(WHERE ended AND discarded) AS discarded_count
        FROM windows
    ), totals AS (
        SELECT count(*) FILTER(WHERE outcome='yes') AS y,
               count(*) FILTER(WHERE outcome='no') AS n,
               count(*) FILTER(WHERE outcome IS NULL) AS u,
               count(*) FILTER(WHERE outcome='withdrawn') AS w
        FROM commitment_results WHERE local_date=day_on
    )
    SELECT minutes,y,n,u,w,pending,confirmed_count,discarded_count FROM times CROSS JOIN totals
$$;

-- Live projection, one feature row per original decision. No wellness fields or free text.
CREATE FUNCTION training_rows(wanted text, as_of timestamptz, use_synthetic boolean DEFAULT false)
RETURNS TABLE(user_id uuid, decision_id uuid, target text, feature_version integer, data_epoch bigint,
              synthetic boolean, decided_at timestamptz, horizon_at timestamptz,
              weekday smallint, local_hour smallint, budget_minutes integer, priority smallint,
              task_age_minutes numeric, deadline_minutes numeric, open_count integer,
              prior_count integer, prior_value float8, horizon_minutes numeric,
              label_at timestamptz, label float8)
LANGUAGE plpgsql AS $$
BEGIN
    PERFORM lock_user();
    RETURN QUERY
    SELECT p.user_id,p.id,p.target,p.feature_version,p.data_epoch,p.synthetic,p.decided_at,p.horizon_at,
           p.weekday,p.local_hour,p.budget_minutes,p.priority,p.task_age_minutes,p.deadline_minutes,
           p.open_count,p.prior_count,p.prior_value,extract(epoch FROM p.horizon_at-p.decided_at)/60,
           p.label_at,p.label
    FROM labeled p WHERE p.target=wanted AND p.synthetic=use_synthetic AND p.label IS NOT NULL
        AND p.label_at>=p.decided_at AND p.label_at<=as_of AND p.label_at<=statement_timestamp()
    ORDER BY p.decided_at,p.id;
END $$;

-- A later publishing job must recheck both permission and source generation.
CREATE FUNCTION validate_model() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE u users; choice consent_events;
BEGIN
    u := lock_user();
    SELECT * INTO choice FROM consent_events WHERE user_id=subject() ORDER BY seq DESC LIMIT 1;
    IF choice.granted IS DISTINCT FROM true OR NEW.data_epoch<>u.data_epoch
       OR NEW.trained_through<choice.recorded_at OR NEW.trained_through>clock_timestamp()
       OR NEW.expires_at<=clock_timestamp() THEN
        RAISE EXCEPTION 'Invalid training generation, consent or time';
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER valid_model BEFORE INSERT OR UPDATE OF active,trained_through,data_epoch,expires_at
    ON model_versions FOR EACH ROW WHEN (NEW.active)
    EXECUTE FUNCTION validate_model();

CREATE FUNCTION validate_forecast() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM lock_user();
    IF NOT EXISTS (
        SELECT FROM predictions p JOIN users u USING(user_id,data_epoch)
        JOIN model_versions m USING(user_id,data_epoch,target)
        WHERE p.id=NEW.prediction_id AND m.id=NEW.model_id AND m.active
        AND m.trained_through<p.decided_at AND NEW.issued_at>=p.decided_at
        AND NEW.issued_at<least(m.expires_at,p.horizon_at)
        AND (p.target='completion' OR NEW.value<=p.budget_minutes)
        AND NOT EXISTS(SELECT FROM focus_sessions s WHERE s.id=p.session_id AND s.stopped_at IS NOT NULL)
        AND NOT EXISTS(SELECT FROM commitments c JOIN task_events e USING(user_id,task_id)
                       WHERE c.id=p.commitment_id AND e.recorded_at>=p.decided_at)
    ) THEN RAISE EXCEPTION 'Ineligible model, time or estimate'; END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER valid_estimate BEFORE INSERT ON estimates FOR EACH ROW EXECUTE FUNCTION validate_forecast();

CREATE FUNCTION remove_record(kind text, item uuid) RETURNS void LANGUAGE plpgsql AS $$
BEGIN
    PERFORM lock_user();
    CASE kind
        WHEN 'task' THEN DELETE FROM tasks WHERE id=item;
        WHEN 'commitment' THEN DELETE FROM commitments WHERE id=item;
        WHEN 'focus' THEN DELETE FROM focus_sessions WHERE id=item;
        WHEN 'habit' THEN DELETE FROM habits WHERE id=item;
        ELSE RAISE EXCEPTION 'Unsupported record';
    END CASE;
    IF NOT FOUND THEN RAISE EXCEPTION 'Unknown record'; END IF;
    IF kind<>'habit' THEN PERFORM invalidate_ml(); END IF;
END $$;

CREATE FUNCTION prune() RETURNS void LANGUAGE plpgsql AS $$
DECLARE first_day date; boundary timestamptz; z text; days integer; changed boolean;
BEGIN
    PERFORM lock_user();
    SELECT zone,retention_days INTO STRICT z,days FROM preferences;
    DELETE FROM model_versions WHERE expires_at<=clock_timestamp();
    IF days IS NULL THEN RETURN; END IF;
    first_day := (clock_timestamp() AT TIME ZONE z)::date - (days-1);
    boundary := first_day::timestamp AT TIME ZONE z;
    DELETE FROM sleep_records WHERE wake_date<first_day;
    DELETE FROM check_ins WHERE local_date<first_day;
    DELETE FROM daily_logs WHERE local_date<first_day;
    DELETE FROM habit_logs WHERE local_date<first_day;
    DELETE FROM habits WHERE archived<first_day;
    DELETE FROM time_windows WHERE ends_at<=boundary;
    DELETE FROM recommendations WHERE ends_at<=boundary;
    DELETE FROM focus_sessions WHERE coalesce(stopped_at,cutoff_at)<=boundary;
    changed := FOUND;
    DELETE FROM commitments WHERE local_date<first_day;
    changed := changed OR FOUND;
    -- Keep active task definitions. Remove closed tasks once the final transition ages out.
    DELETE FROM tasks t WHERE t.created_at<boundary AND
        (SELECT kind FROM task_events e WHERE e.task_id=t.id AND e.commitment_id IS NULL
         ORDER BY effective_at DESC, seq DESC LIMIT 1) IN ('complete','cancel')
        AND NOT EXISTS(SELECT FROM task_events e WHERE e.task_id=t.id AND e.recorded_at>=boundary)
        AND NOT EXISTS(SELECT FROM commitments c WHERE c.task_id=t.id);
    changed := changed OR FOUND;
    DELETE FROM task_events WHERE recorded_at<boundary;
    IF changed OR FOUND THEN PERFORM invalidate_ml(); END IF;
END $$;

CREATE FUNCTION export_account() RETURNS jsonb LANGUAGE plpgsql AS $$
DECLARE tab text; result jsonb := '{}'; entries jsonb;
BEGIN
    PERFORM lock_user();
    FOREACH tab IN ARRAY ARRAY['users','preferences','consent_events','tasks','task_events',
        'commitment_results','habits','habit_logs','sleep_records','check_ins','daily_logs',
        'time_windows','focus_sessions','predictions','estimates','recommendations','feedback']
    LOOP
        EXECUTE format('SELECT coalesce(jsonb_agg(to_jsonb(t)),''[]'') FROM lifesync.%I t
                        WHERE t.user_id=lifesync.subject()',tab) INTO entries;
        result := result || jsonb_build_object(tab,entries);
    END LOOP;
    RETURN result;
END $$;

-- The identity service owns revocation and the external deletion ledger.
CREATE FUNCTION erase_account() RETURNS void LANGUAGE sql AS $$
    DELETE FROM users WHERE user_id=subject()
$$;

-- Only named entry points execute with the non-login schema owner's privileges.
-- FORCE RLS also applies inside these functions. Helper functions stay private.
DO $$
DECLARE f regprocedure;
BEGIN
    FOR f IN SELECT oid::regprocedure FROM pg_proc WHERE pronamespace='lifesync'::regnamespace LOOP
        EXECUTE format('ALTER FUNCTION %s SET search_path TO pg_catalog,lifesync,pg_temp', f);
        EXECUTE format('ALTER FUNCTION %s SECURITY DEFINER', f);
    END LOOP;
END $$;
REVOKE EXECUTE ON ALL FUNCTIONS IN SCHEMA lifesync FROM PUBLIC;
GRANT USAGE ON SCHEMA lifesync TO ls_api,ls_trainer,ls_privacy;
GRANT EXECUTE ON FUNCTION subject(), valid_zone(text) TO ls_api,ls_privacy,ls_trainer;
GRANT EXECUTE ON FUNCTION provision(text),consent(boolean,text),promise(uuid),
    task_event(uuid,text,uuid),start_focus(integer,uuid),timer_action(uuid,text),
    review_focus(uuid,tstzmultirange,boolean),check_in(date,integer,integer,integer,integer),
    log_habit(uuid,date,text),productivity(date),remove_record(text,uuid) TO ls_api;
GRANT EXECUTE ON FUNCTION training_rows(text,timestamptz,boolean) TO ls_trainer;
GRANT EXECUTE ON FUNCTION export_account(),erase_account(),prune() TO ls_privacy;
GRANT SELECT ON users,preferences,consent_events,tasks,task_events,commitments,commitment_results,
    habits,habit_logs,sleep_records,check_ins,daily_logs,time_windows,focus_sessions,
    predictions,estimates,recommendations,feedback TO ls_api;
GRANT UPDATE(zone,preferred_start,preferred_end,retention_days) ON preferences TO ls_api;
GRANT INSERT(title,priority,block_minutes,due_at),UPDATE(title,priority,block_minutes,due_at)
    ON tasks TO ls_api;
GRANT INSERT(name,started),UPDATE(name,archived) ON habits TO ls_api;
GRANT INSERT(kind,starts_at,ends_at),UPDATE(kind,starts_at,ends_at),DELETE ON time_windows TO ls_api;
GRANT DELETE ON sleep_records,check_ins,habit_logs,daily_logs TO ls_api;
GRANT INSERT(task_id,prediction_id,reason,starts_at,ends_at) ON recommendations TO ls_api;
GRANT INSERT(recommendation_id,response),UPDATE(response),DELETE ON feedback TO ls_api;
GRANT INSERT(prediction_id,model_id,target,data_epoch,value) ON estimates TO ls_api;
