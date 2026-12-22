"""Synthetic history and model releases strictly for the disposable integration database."""

from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from psycopg.types.json import Jsonb

from apps.api.personal import Policy
from db.database import owner_transaction
from scripts.personal_fit import candidate, read_history

# Deliberately predictable fixture. These tolerances are not pilot criteria.
POLICY = Policy(
    min_history=5, min_fit=30, min_band=4, max_error=0.4, min_improvement=0.01
)


def require_test_database(db):
    if db.info.dbname != "lifesync_test" or db.info.host != "127.0.0.1":
        raise RuntimeError("Disposable loopback test database required")


@contextmanager
def fixture_owner(db, subject):
    require_test_database(db)
    with owner_transaction(db, subject):
        db.execute("SET LOCAL ROLE ls_owner")
        db.execute("SET LOCAL search_path=pg_catalog,lifesync,pg_temp")
        yield


def seed(db, subject=None):
    """Test login uses the normal account path. All records are fictional and ephemeral."""
    provision = subject is None
    subject = subject or str(uuid4())
    with fixture_owner(db, subject):
        if provision:
            db.execute("SELECT provision('UTC')")
        db.execute("UPDATE users SET display_name='Fixture'")
        db.execute("""INSERT INTO consent_events(granted,policy_version,recorded_at)
            VALUES(true,'SYNTHETIC-TEST',current_date-110)""")
        db.execute("""DO $seed$
            DECLARE instant timestamptz; tid uuid; cid uuid; sid uuid;
                    good boolean; finish timestamptz; spans tstzmultirange;
            BEGIN
            FOR i IN 1..60 LOOP
                instant := (current_date-105+i) + time '10:00';
                good := i%2=0;
                INSERT INTO tasks(title,priority,block_minutes,created_at)
                    VALUES('SYNTHETIC '||i,CASE WHEN good THEN 2 ELSE 3 END,25,
                        instant-interval '1 minute') RETURNING id INTO tid;
                INSERT INTO commitments(task_id,committed_at,zone) VALUES(tid,instant,'UTC')
                    RETURNING id,cutoff_at INTO cid,finish;
                PERFORM snapshot('completion',cid,tid,instant,finish,'UTC',NULL);
                finish := instant+interval '25 minutes';
                spans := tstzmultirange(tstzrange(instant,finish));
                INSERT INTO focus_sessions(task_id,zone,started_at,budget_minutes,cutoff_at,
                    stopped_at,timer,confirmed,reviewed_at)
                    VALUES(tid,'UTC',instant,25,finish,finish,spans,
                        tstzmultirange(tstzrange(instant,instant+CASE WHEN good THEN interval '20 minutes'
                            ELSE interval '5 minutes' END)),finish)
                    RETURNING id INTO sid;
                PERFORM snapshot('focus',sid,tid,instant,finish,'UTC',25);
                INSERT INTO task_events(task_id,kind,effective_at,recorded_at)
                    VALUES(tid,CASE WHEN good THEN 'complete' ELSE 'defer' END,finish,finish);
            END LOOP;
            END $seed$""")
    return subject


def fit(db, subject, target, revision="synthetic-v1", policy=POLICY):
    require_test_database(db)
    cutoff = datetime.now(UTC).replace(
        hour=0, minute=0, second=0, microsecond=0
    ) - timedelta(days=1)
    rows = read_history(db, subject, target, cutoff)
    model, metrics = candidate(
        rows, policy, revision, cutoff - timedelta(days=64), cutoff
    )
    return model, metrics, rows


def install(db, subject, target, revision="synthetic-v1", policy=POLICY, broken=False):
    model, metrics, _ = fit(db, subject, target, revision, policy)
    with fixture_owner(db, subject):
        # This substitutes for manual review only in the isolated test cluster.
        metadata = dict(metrics, review="approved", synthetic=True)
        if broken:
            metadata["sha256"] = "0" * 64
        item = db.execute(
            """INSERT INTO model_versions(target,data_epoch,trained_through,
            revision,expires_at,parameters,metrics) VALUES(%s,%s,%s,%s,now()+interval '1 day',%s,%s)
            RETURNING id""",
            (
                target,
                model.epoch,
                model.through,
                revision,
                Jsonb(model.model_dump()),
                Jsonb(metadata),
            ),
        ).fetchone()[0]
        db.execute("SELECT activate_personal(%s)", (item,))
    return model
