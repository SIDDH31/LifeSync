-- Run once as the administrator after migration. Supply a password privately.
-- Reusing an existing principal could carry unexpected inherited privileges.
CREATE ROLE lifesync_runtime LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOREPLICATION NOBYPASSRLS IN ROLE ls_api;
ALTER ROLE lifesync_runtime SET statement_timeout = '8s';
ALTER ROLE lifesync_runtime SET idle_in_transaction_session_timeout = '30s';
ALTER ROLE lifesync_runtime SET lock_timeout = '4s';
ALTER ROLE lifesync_runtime SET timezone = 'UTC';
