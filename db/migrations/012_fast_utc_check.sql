-- UTC is the canonical default. Avoid enumerating every time zone per row.
SET LOCAL ROLE ls_owner;
SET LOCAL search_path = lifesync, pg_catalog;
CREATE OR REPLACE FUNCTION valid_zone(z text) RETURNS boolean LANGUAGE sql STABLE
SECURITY DEFINER SET search_path = pg_catalog, lifesync, pg_temp AS $$
    SELECT CASE WHEN z = 'UTC' THEN true
                ELSE EXISTS (SELECT FROM pg_catalog.pg_timezone_names WHERE name=z)
           END
$$;
