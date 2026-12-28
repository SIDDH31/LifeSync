-- Preserve the origin of reviewed cloud drafts without touching existing rows.
SET LOCAL ROLE ls_owner;
SET LOCAL search_path = lifesync, pg_catalog;
ALTER TABLE goals DROP CONSTRAINT goals_source_check,
    ADD CONSTRAINT goals_source_check CHECK (source IN ('rules','local_ai','cloud_ai','custom'));
