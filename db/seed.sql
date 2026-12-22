-- Fictional, deterministic identities. Apply only through the guarded development runner.
SET LOCAL ROLE ls_owner;
SET LOCAL search_path = lifesync,pg_catalog;
DO $$
DECLARE person uuid; task uuid; c commitments; s focus_sessions;
        start_time timestamptz := date_trunc('day',clock_timestamp() AT TIME ZONE 'UTC')
                                  AT TIME ZONE 'UTC' - interval '3 days' + interval '9 hours';
BEGIN
    IF current_database() !~ '_(dev|test)$' THEN RAISE EXCEPTION 'Development only'; END IF;
    FOREACH person IN ARRAY ARRAY['00000000-0000-4000-8000-000000000001'::uuid,
                                   '00000000-0000-4000-8000-000000000002'::uuid] LOOP
        PERFORM set_config('lifesync.subject',person::text,true);
        IF EXISTS(SELECT FROM users WHERE synthetic) THEN CONTINUE; END IF;
        INSERT INTO users(synthetic,created_at) VALUES(true,start_time-interval '2 days');
        INSERT INTO preferences(zone) VALUES('UTC');
        INSERT INTO consent_events(granted,policy_version,recorded_at)
            VALUES(true,'SYNTHETIC-dev',start_time-interval '1 day');
        INSERT INTO tasks(title,block_minutes,created_at)
            VALUES('SYNTHETIC study block',30,start_time-interval '1 hour') RETURNING id INTO task;
        INSERT INTO commitments(task_id,committed_at,zone)
            VALUES(task,start_time-interval '30 minutes','UTC') RETURNING * INTO c;
        PERFORM snapshot('completion',c.id,task,c.committed_at,c.cutoff_at,c.zone,NULL);
        INSERT INTO focus_sessions(task_id,zone,started_at,budget_minutes,cutoff_at,stopped_at,timer)
            VALUES(task,'UTC',start_time,30,start_time+interval '30 minutes',
                   start_time+interval '25 minutes',
                   tstzmultirange(tstzrange(start_time,start_time+interval '25 minutes','[)')))
            RETURNING * INTO s;
        PERFORM snapshot('focus',s.id,task,start_time,s.cutoff_at,'UTC',30);
        UPDATE focus_sessions SET confirmed=timer,reviewed_at=start_time+interval '26 minutes'
            WHERE id=s.id;
        INSERT INTO task_events(task_id,kind,effective_at,recorded_at)
            VALUES(task,CASE WHEN right(person::text,1)='1' THEN 'complete' ELSE 'defer' END,
                   start_time+interval '28 minutes',start_time+interval '28 minutes');
    END LOOP;
END $$;
