-- Private web state. Neither browser roles nor training jobs have access.
CREATE SCHEMA lifesync_web AUTHORIZATION ls_owner;
SET LOCAL ROLE ls_owner;
SET LOCAL search_path = pg_catalog, lifesync, pg_temp;
REVOKE ALL ON SCHEMA lifesync_web FROM PUBLIC;
GRANT USAGE ON SCHEMA lifesync_web TO ls_api;

ALTER TABLE users ADD COLUMN display_name text
    CHECK(length(trim(display_name)) BETWEEN 1 AND 80);
GRANT UPDATE(display_name) ON users TO ls_api;

CREATE TABLE lifesync_web.sessions (
    digest text PRIMARY KEY,
    csrf text NOT NULL,
    user_id uuid REFERENCES users ON DELETE CASCADE,
    sealed bytea,
    access_until timestamptz,
    idle_until timestamptz NOT NULL,
    expires timestamptz NOT NULL,
    attempts int NOT NULL DEFAULT 0,
    CHECK ((user_id IS NULL) = (access_until IS NULL)),
    CHECK (user_id IS NULL OR sealed IS NOT NULL)
);
CREATE INDEX session_cleanup ON lifesync_web.sessions(least(idle_until,expires));
CREATE INDEX session_account ON lifesync_web.sessions(user_id);
ALTER TABLE lifesync_web.sessions ENABLE ROW LEVEL SECURITY;
ALTER TABLE lifesync_web.sessions FORCE ROW LEVEL SECURITY;
CREATE POLICY browser ON lifesync_web.sessions
    USING (digest=current_setting('lifesync.browser',true));

CREATE TABLE lifesync_web.throttles (
    bucket text PRIMARY KEY,
    hits integer NOT NULL,
    expires timestamptz NOT NULL
);
CREATE INDEX throttle_cleanup ON lifesync_web.throttles(expires);
CREATE TABLE lifesync_web.retries (
    user_id uuid NOT NULL DEFAULT subject() REFERENCES users ON DELETE CASCADE,
    key_hash text NOT NULL,
    body_hash text NOT NULL,
    resource uuid NOT NULL,
    expires timestamptz NOT NULL DEFAULT now()+interval '24 hours',
    PRIMARY KEY(user_id,key_hash)
);
CREATE INDEX retry_cleanup ON lifesync_web.retries(expires);
ALTER TABLE lifesync_web.retries ENABLE ROW LEVEL SECURITY;
ALTER TABLE lifesync_web.retries FORCE ROW LEVEL SECURITY;
CREATE POLICY own ON lifesync_web.retries USING (user_id=subject());
GRANT SELECT,INSERT,UPDATE,DELETE ON ALL TABLES IN SCHEMA lifesync_web TO ls_api;

-- Allow only expired operational state to be swept across accounts.
CREATE POLICY expired_sessions ON lifesync_web.sessions TO ls_owner
    USING (least(idle_until,expires)<=now());
CREATE POLICY expired_retries ON lifesync_web.retries TO ls_owner USING (expires<=now());
CREATE FUNCTION lifesync_web.sweep() RETURNS void LANGUAGE sql SECURITY DEFINER
    SET search_path=pg_catalog,lifesync_web,pg_temp AS $$
    DELETE FROM sessions WHERE least(idle_until,expires)<=now();
    DELETE FROM retries WHERE expires<=now();
    DELETE FROM throttles WHERE expires<=now();
$$;
GRANT EXECUTE ON FUNCTION lifesync_web.sweep() TO ls_api;

-- Restrict model metadata to issued estimates on the caller's current generation.
CREATE FUNCTION lifesync_web.forecast(anchor uuid, wanted text)
RETURNS TABLE(decided_at timestamptz,horizon_at timestamptz,prior_count integer,
              value float8,revision text)
LANGUAGE sql STABLE SECURITY DEFINER SET search_path=pg_catalog,lifesync,pg_temp AS $$
    SELECT p.decided_at,p.horizon_at,p.prior_count,
           CASE WHEN m.id IS NOT NULL THEN e.value END,m.revision
    FROM predictions p JOIN users u USING(user_id,data_epoch)
    LEFT JOIN estimates e ON (e.user_id,e.prediction_id)=(p.user_id,p.id)
    LEFT JOIN model_versions m ON (m.user_id,m.id)=(e.user_id,e.model_id)
        AND m.active AND m.expires_at>now()
    WHERE p.user_id=subject() AND p.target=wanted
      AND coalesce(p.session_id,p.commitment_id)=anchor
      AND (SELECT granted FROM consent_events ORDER BY seq DESC LIMIT 1)
$$;
GRANT EXECUTE ON FUNCTION lifesync_web.forecast(uuid,text) TO ls_api;
