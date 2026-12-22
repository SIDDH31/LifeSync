-- Provision once per cluster. Runtime logins inherit only the corresponding service role.
DO $$
DECLARE r text;
BEGIN
    FOREACH r IN ARRAY ARRAY['ls_owner','ls_api','ls_trainer','ls_privacy'] LOOP
        IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname=r) THEN
            EXECUTE format('CREATE ROLE %I NOLOGIN NOBYPASSRLS', r);
        ELSIF EXISTS (SELECT FROM pg_roles WHERE rolname=r AND
                     (rolsuper OR rolbypassrls OR rolcanlogin OR rolcreaterole)) THEN
            RAISE EXCEPTION 'Unsafe existing role %', r;
        END IF;
    END LOOP;
END $$;
GRANT ls_owner TO CURRENT_USER;
CREATE SCHEMA lifesync AUTHORIZATION ls_owner;
SET LOCAL ROLE ls_owner;
SET LOCAL search_path = lifesync, pg_catalog;
REVOKE ALL ON SCHEMA lifesync FROM PUBLIC;
ALTER DEFAULT PRIVILEGES REVOKE EXECUTE ON FUNCTIONS FROM PUBLIC;

CREATE FUNCTION subject() RETURNS uuid LANGUAGE sql STABLE AS $$
    SELECT nullif(current_setting('lifesync.subject',true),'')::uuid
$$;
CREATE FUNCTION valid_zone(z text) RETURNS boolean LANGUAGE sql STABLE AS $$
    SELECT EXISTS (SELECT FROM pg_timezone_names WHERE name=z)
$$;

CREATE TABLE users (
    user_id uuid PRIMARY KEY DEFAULT subject(),
    synthetic boolean NOT NULL DEFAULT false,
    data_epoch bigint NOT NULL DEFAULT 1 CHECK(data_epoch>0),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp()
);
CREATE TABLE preferences (
    user_id uuid PRIMARY KEY DEFAULT subject() REFERENCES users ON DELETE CASCADE,
    zone text NOT NULL CHECK(valid_zone(zone)),
    preferred_start time, preferred_end time,
    retention_days integer CHECK(retention_days BETWEEN 1 AND 36500),
    CHECK ((preferred_start IS NULL) = (preferred_end IS NULL)),
    CHECK (preferred_start < preferred_end)
);
CREATE TABLE consent_events (
    user_id uuid NOT NULL DEFAULT subject() REFERENCES users ON DELETE CASCADE,
    seq bigint GENERATED ALWAYS AS IDENTITY,
    granted boolean NOT NULL,
    policy_version text NOT NULL CHECK(length(trim(policy_version)) BETWEEN 1 AND 60),
    recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY(user_id,seq)
);
CREATE TABLE tasks (
    user_id uuid NOT NULL DEFAULT subject() REFERENCES users ON DELETE CASCADE,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    title text NOT NULL CHECK(length(btrim(title)) BETWEEN 1 AND 200),
    priority smallint NOT NULL DEFAULT 2 CHECK(priority BETWEEN 1 AND 3),
    block_minutes integer CHECK(block_minutes BETWEEN 1 AND 1440),
    due_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY(user_id,id)
);
CREATE INDEX tasks_due ON tasks(user_id,due_at);
CREATE TABLE commitments (
    user_id uuid NOT NULL DEFAULT subject(),
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    task_id uuid NOT NULL,
    committed_at timestamptz NOT NULL,
    zone text NOT NULL CHECK(valid_zone(zone)),
    local_date date GENERATED ALWAYS AS ((committed_at AT TIME ZONE zone)::date) STORED,
    cutoff_at timestamptz GENERATED ALWAYS AS
        ((((committed_at AT TIME ZONE zone)::date + 1)::timestamp) AT TIME ZONE zone) STORED,
    PRIMARY KEY(user_id,id),
    FOREIGN KEY(user_id,task_id) REFERENCES tasks ON DELETE CASCADE,
    UNIQUE(user_id,task_id,local_date),
    UNIQUE(user_id,task_id,id)
);
CREATE INDEX promises_day ON commitments(user_id,local_date);
CREATE TABLE task_events (
    user_id uuid NOT NULL DEFAULT subject(),
    seq bigint GENERATED ALWAYS AS IDENTITY,
    task_id uuid NOT NULL,
    commitment_id uuid,
    kind text NOT NULL CHECK(kind IN ('complete','reopen','defer','cancel','yes','no','withdrawn')),
    effective_at timestamptz NOT NULL,
    recorded_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    CHECK(effective_at<=recorded_at),
    CHECK((commitment_id IS NOT NULL) = (kind IN ('yes','no','withdrawn'))),
    PRIMARY KEY(user_id,seq),
    FOREIGN KEY(user_id,task_id) REFERENCES tasks ON DELETE CASCADE,
    FOREIGN KEY(user_id,task_id,commitment_id)
        REFERENCES commitments(user_id,task_id,id) ON DELETE CASCADE
);
CREATE INDEX task_history ON task_events(user_id,task_id,effective_at DESC,seq DESC);
CREATE INDEX corrections ON task_events(user_id,commitment_id,seq DESC) WHERE commitment_id IS NOT NULL;

CREATE TABLE habits (
    user_id uuid NOT NULL DEFAULT subject() REFERENCES users ON DELETE CASCADE,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    name text NOT NULL CHECK(length(trim(name)) BETWEEN 1 AND 100),
    started date NOT NULL,
    archived date CHECK(archived>=started),
    PRIMARY KEY(user_id,id)
);
CREATE TABLE habit_logs (
    user_id uuid NOT NULL DEFAULT subject(),
    habit_id uuid NOT NULL,
    local_date date NOT NULL,
    status text NOT NULL CHECK(status IN ('done','missed','skipped')),
    zone text NOT NULL CHECK(valid_zone(zone)),
    PRIMARY KEY(user_id,habit_id,local_date),
    FOREIGN KEY(user_id,habit_id) REFERENCES habits ON DELETE CASCADE
);
CREATE INDEX habit_day ON habit_logs(user_id,local_date);
CREATE TABLE sleep_records (
    user_id uuid NOT NULL DEFAULT subject() REFERENCES users ON DELETE CASCADE,
    wake_date date NOT NULL,
    zone text NOT NULL CHECK(valid_zone(zone)),
    minutes integer NOT NULL CHECK(minutes BETWEEN 0 AND 1440),
    PRIMARY KEY(user_id,wake_date)
);
CREATE TABLE check_ins (
    user_id uuid NOT NULL DEFAULT subject() REFERENCES users ON DELETE CASCADE,
    local_date date NOT NULL,
    zone text NOT NULL CHECK(valid_zone(zone)),
    mood smallint CHECK(mood BETWEEN 1 AND 5),
    energy smallint CHECK(energy BETWEEN 1 AND 5),
    CHECK(mood IS NOT NULL OR energy IS NOT NULL),
    PRIMARY KEY(user_id,local_date)
);
CREATE TABLE daily_logs (
    user_id uuid NOT NULL DEFAULT subject() REFERENCES users ON DELETE CASCADE,
    local_date date NOT NULL,
    zone text NOT NULL CHECK(valid_zone(zone)),
    activity_minutes integer CHECK(activity_minutes BETWEEN 0 AND 1440),
    PRIMARY KEY(user_id,local_date)
);
CREATE TABLE time_windows (
    user_id uuid NOT NULL DEFAULT subject() REFERENCES users ON DELETE CASCADE,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    kind text NOT NULL CHECK(kind IN ('available','busy')),
    starts_at timestamptz NOT NULL, ends_at timestamptz NOT NULL,
    CHECK(ends_at>starts_at),
    PRIMARY KEY(user_id,id)
);
CREATE INDEX windows_start ON time_windows(user_id,starts_at);

-- PostgreSQL normalizes multiranges to the union of disjoint intervals.
CREATE TABLE focus_sessions (
    user_id uuid NOT NULL DEFAULT subject() REFERENCES users ON DELETE CASCADE,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    task_id uuid,
    zone text NOT NULL CHECK(valid_zone(zone)),
    started_at timestamptz NOT NULL,
    budget_minutes integer NOT NULL CHECK(budget_minutes BETWEEN 1 AND 1440),
    cutoff_at timestamptz NOT NULL,
    running_since timestamptz,
    stopped_at timestamptz,
    timer tstzmultirange NOT NULL DEFAULT '{}',
    confirmed tstzmultirange,
    reviewed_at timestamptz,
    discarded boolean NOT NULL DEFAULT false,
    PRIMARY KEY(user_id,id),
    FOREIGN KEY(user_id,task_id) REFERENCES tasks ON DELETE SET NULL (task_id),
    CHECK(cutoff_at=started_at+make_interval(mins=>budget_minutes)),
    CHECK(stopped_at BETWEEN started_at AND cutoff_at),
    CHECK(running_since BETWEEN started_at AND cutoff_at),
    CHECK(running_since IS NULL OR stopped_at IS NULL),
    CHECK(timer <@ tstzmultirange(tstzrange(started_at,coalesce(stopped_at,cutoff_at),'[)'))),
    CHECK(confirmed <@ timer),
    CHECK((reviewed_at IS NOT NULL) = (confirmed IS NOT NULL OR discarded)),
    CHECK(NOT discarded OR confirmed IS NULL),
    CHECK(reviewed_at IS NULL OR (stopped_at IS NOT NULL AND reviewed_at>=stopped_at))
);
CREATE UNIQUE INDEX one_timer ON focus_sessions(user_id) WHERE stopped_at IS NULL;
CREATE INDEX focus_history ON focus_sessions(user_id,started_at DESC);
CREATE INDEX focus_task ON focus_sessions(user_id,task_id);

CREATE TABLE model_versions (
    user_id uuid NOT NULL DEFAULT subject() REFERENCES users ON DELETE CASCADE,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    target text NOT NULL CHECK(target IN ('focus','completion')),
    data_epoch bigint NOT NULL,
    trained_through timestamptz NOT NULL,
    revision text NOT NULL,
    active boolean NOT NULL DEFAULT false,
    expires_at timestamptz NOT NULL CHECK(expires_at>trained_through),
    parameters jsonb NOT NULL CHECK(jsonb_typeof(parameters)='object'),
    metrics jsonb NOT NULL CHECK(jsonb_typeof(metrics)='object'),
    PRIMARY KEY(user_id,id),
    UNIQUE(user_id,id,target,data_epoch)
);
CREATE UNIQUE INDEX one_active ON model_versions(user_id,target) WHERE active;
CREATE TABLE predictions (
    user_id uuid NOT NULL DEFAULT subject() REFERENCES users ON DELETE CASCADE,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    target text NOT NULL CHECK(target IN ('focus','completion')),
    session_id uuid, commitment_id uuid,
    consent_seq bigint NOT NULL,
    data_epoch bigint NOT NULL,
    decided_at timestamptz NOT NULL,
    horizon_at timestamptz NOT NULL CHECK(horizon_at>decided_at),
    feature_version integer NOT NULL DEFAULT 1,
    weekday smallint NOT NULL CHECK(weekday BETWEEN 1 AND 7),
    local_hour smallint NOT NULL CHECK(local_hour BETWEEN 0 AND 23),
    budget_minutes integer CHECK(budget_minutes BETWEEN 1 AND 1440),
    priority smallint CHECK(priority BETWEEN 1 AND 3),
    task_age_minutes numeric CHECK(task_age_minutes>=0),
    deadline_minutes numeric,
    open_count integer CHECK(open_count>=0),
    prior_count integer NOT NULL CHECK(prior_count>=0),
    prior_value double precision CHECK(prior_value BETWEEN 0 AND 1),
    CHECK((prior_count=0) = (prior_value IS NULL)),
    CHECK((session_id IS NOT NULL) = (target='focus')),
    CHECK((commitment_id IS NOT NULL) = (target='completion')),
    CHECK(target<>'focus' OR budget_minutes IS NOT NULL),
    PRIMARY KEY(user_id,id),
    FOREIGN KEY(user_id,consent_seq) REFERENCES consent_events,
    FOREIGN KEY(user_id,session_id) REFERENCES focus_sessions ON DELETE CASCADE,
    FOREIGN KEY(user_id,commitment_id) REFERENCES commitments ON DELETE CASCADE,
    UNIQUE(user_id,session_id), UNIQUE(user_id,commitment_id),
    UNIQUE(user_id,id,target,data_epoch)
);
CREATE INDEX forecast_history ON predictions(user_id,target,decided_at);
CREATE TABLE estimates (
    user_id uuid NOT NULL DEFAULT subject(),
    prediction_id uuid NOT NULL, model_id uuid NOT NULL,
    target text NOT NULL, data_epoch bigint NOT NULL,
    value double precision NOT NULL CHECK(value BETWEEN 0 AND CASE WHEN target='focus' THEN 1440 ELSE 1 END),
    issued_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY(user_id,prediction_id),
    FOREIGN KEY(user_id,prediction_id,target,data_epoch) REFERENCES predictions(user_id,id,target,data_epoch) ON DELETE CASCADE,
    FOREIGN KEY(user_id,model_id,target,data_epoch) REFERENCES model_versions(user_id,id,target,data_epoch) ON DELETE CASCADE
);
CREATE TABLE recommendations (
    user_id uuid NOT NULL DEFAULT subject() REFERENCES users ON DELETE CASCADE,
    id uuid NOT NULL DEFAULT gen_random_uuid(),
    task_id uuid NOT NULL,
    prediction_id uuid,
    reason text NOT NULL CHECK(reason IN ('preferred_time','deadline','availability','forecast')),
    starts_at timestamptz NOT NULL, ends_at timestamptz NOT NULL CHECK(ends_at>starts_at),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY(user_id,id),
    FOREIGN KEY(user_id,task_id) REFERENCES tasks ON DELETE CASCADE,
    FOREIGN KEY(user_id,prediction_id) REFERENCES predictions ON DELETE CASCADE
);
CREATE INDEX suggestions_day ON recommendations(user_id,starts_at);
CREATE TABLE feedback (
    user_id uuid NOT NULL DEFAULT subject(),
    recommendation_id uuid NOT NULL,
    response text NOT NULL CHECK(response IN ('accepted','edited','dismissed')),
    PRIMARY KEY(user_id,recommendation_id),
    FOREIGN KEY(user_id,recommendation_id) REFERENCES recommendations ON DELETE CASCADE
);
CREATE INDEX suggestions_task ON recommendations(user_id,task_id);
CREATE INDEX suggestions_prediction ON recommendations(user_id,prediction_id)
    WHERE prediction_id IS NOT NULL;
CREATE INDEX estimates_model ON estimates(user_id,model_id);

CREATE FUNCTION touch_row() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    NEW.version := OLD.version+1;
    NEW.updated_at := clock_timestamp();
    RETURN NEW;
END $$;

DO $$
DECLARE tab text;
BEGIN
    FOR tab IN SELECT tablename FROM pg_tables WHERE schemaname='lifesync' LOOP
        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY',tab);
        EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY',tab);
        EXECUTE format('CREATE POLICY own ON %I USING (user_id=lifesync.subject())
                        WITH CHECK (user_id=lifesync.subject())',tab);
    END LOOP;
    FOREACH tab IN ARRAY ARRAY['preferences','tasks','habits','habit_logs','sleep_records',
                               'check_ins','daily_logs','time_windows','focus_sessions','feedback'] LOOP
        EXECUTE format('ALTER TABLE %I ADD version bigint NOT NULL DEFAULT 1,
                        ADD updated_at timestamptz NOT NULL DEFAULT clock_timestamp()',tab);
        EXECUTE format('CREATE TRIGGER touch BEFORE UPDATE ON %I FOR EACH ROW
                        EXECUTE FUNCTION touch_row()',tab);
    END LOOP;
END $$;
