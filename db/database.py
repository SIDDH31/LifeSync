"""LifeSync database administration and owner-scoped, point-in-time data access."""

import argparse
import hashlib
import os
import sys
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from uuid import UUID

import psycopg
from psycopg import sql

BASE = Path(__file__).resolve().parent


def migrate(conn, directory=BASE / "migrations"):
    """Apply ordered migrations atomically. Refuse edited, missing or reordered history."""
    with conn.transaction():
        conn.execute("SELECT pg_advisory_xact_lock(hashtext('lifesync.migrations'))")
        conn.execute("CREATE SCHEMA IF NOT EXISTS lifesync_admin")
        conn.execute("""CREATE TABLE IF NOT EXISTS lifesync_admin.migrations (
            name text PRIMARY KEY, sha256 text NOT NULL, applied_at timestamptz DEFAULT now())""")
        history = conn.execute(
            "SELECT name, sha256 FROM lifesync_admin.migrations ORDER BY name").fetchall()
        scripts = sorted(directory.glob("*.sql"))
        if not scripts or [r[0] for r in history] != [p.name for p in scripts[:len(history)]]:
            raise ValueError("Migration history mismatch")
        for index, path in enumerate(scripts):
            body = path.read_text(encoding="utf-8")
            digest = hashlib.sha256(body.encode()).hexdigest()
            if index < len(history):
                if history[index][1] != digest:
                    raise ValueError(f"Applied migration changed: {path.name}")
                continue
            conn.execute(body)
            conn.execute("RESET ROLE")
            conn.execute("INSERT INTO lifesync_admin.migrations(name, sha256) VALUES (%s,%s)",
                         (path.name, digest))


@contextmanager
def owner_transaction(conn, subject):
    """The service supplies a verified identity. Use a dedicated runtime login per service."""
    if conn.info.transaction_status != psycopg.pq.TransactionStatus.IDLE:
        raise ValueError("Owner scope requires a fresh transaction")
    with conn.transaction():
        conn.execute("SELECT set_config('lifesync.subject', %s, true)", (str(UUID(str(subject))),))
        conn.execute("SET LOCAL TIME ZONE 'UTC'")
        yield conn


def training_copy(conn, subject, target, cutoff, destination, synthetic=False):
    """Stream to a caller-owned binary sink. Never write a shared training cache."""
    if cutoff.tzinfo is None or target not in ("focus", "completion"):
        raise ValueError("Supply a timezone-aware cutoff and a valid target")
    with owner_transaction(conn, subject):
        query = sql.SQL("COPY (SELECT * FROM lifesync.training_rows({}, {}, {})) "
                        "TO STDOUT WITH CSV HEADER").format(
                            sql.Literal(target), sql.Literal(cutoff), sql.Literal(synthetic))
        with conn.cursor().copy(query) as stream:
            for chunk in stream:
                destination.write(bytes(chunk))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["migrate", "seed", "prune", "training"])
    parser.add_argument("--subject", type=UUID)
    parser.add_argument("--target", choices=["focus", "completion"])
    parser.add_argument("--as-of", type=datetime.fromisoformat)
    parser.add_argument("--synthetic", action="store_true")
    args = parser.parse_args()
    if args.command == "training" and not (
        args.subject and args.target and args.as_of and args.as_of.tzinfo
    ):
        parser.error("training requires --subject, --target and --as-of with an offset")
    with psycopg.connect(os.environ["LIFESYNC_DATABASE_URL"], autocommit=True) as conn:
        if args.command == "migrate":
            migrate(conn)
        elif args.command == "seed":
            if not conn.info.dbname.endswith(("_dev", "_test")):
                parser.error("Seed requires a dedicated *_dev or *_test database")
            with conn.transaction():
                conn.execute((BASE / "seed.sql").read_text(encoding="utf-8"))
        elif args.command == "training":
            training_copy(conn, args.subject, args.target, args.as_of, sys.stdout.buffer,
                          synthetic=args.synthetic)
        else:
            if not args.subject:
                parser.error("prune requires --subject")
            with owner_transaction(conn, args.subject):
                conn.execute("SELECT lifesync.prune()")


if __name__ == "__main__":
    main()
