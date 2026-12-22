"""Only mounted by the private daily Compose project. No public auth routes."""

import os
import re
import ssl
import sys

import httpx
import psycopg
import uvicorn
from psycopg import sql

from apps.api.main import create_app
from db.database import migrate
from deploy.runtime import verified_dsn


def provision():
    with psycopg.connect(verified_dsn(os.environ["ADMIN_DSN"]), autocommit=True) as db:
        migrate(db)
        with db.transaction():
            db.execute("SELECT pg_advisory_xact_lock(hashtext('lifesync.daily'))")
            if not db.execute(
                "SELECT 1 FROM pg_roles WHERE rolname='lifesync_runtime'"
            ).fetchone():
                with open("/run/runtime-role.sql", encoding="utf8") as role:
                    db.execute(role.read())
                db.execute(
                    sql.SQL("ALTER ROLE lifesync_runtime PASSWORD {}").format(
                        sql.Literal(os.environ["RUNTIME_PASSWORD"])
                    )
                )
            if not db.execute(
                "SELECT 1 FROM pg_roles WHERE rolname='daily_auth'"
            ).fetchone():
                db.execute(
                    sql.SQL("CREATE ROLE daily_auth LOGIN PASSWORD {}").format(
                        sql.Literal(os.environ["AUTH_PASSWORD"])
                    )
                )
            db.execute("REVOKE CONNECT ON DATABASE lifesync FROM PUBLIC")
            db.execute("GRANT CONNECT ON DATABASE lifesync TO lifesync_runtime")
        if not db.execute(
            "SELECT 1 FROM pg_database WHERE datname='identity'"
        ).fetchone():
            db.execute("CREATE DATABASE identity OWNER daily_auth")
        db.execute("REVOKE CONNECT ON DATABASE identity FROM PUBLIC")
    with psycopg.connect(
        verified_dsn(os.environ["ADMIN_DSN"]), dbname="identity"
    ) as db:
        db.execute("CREATE SCHEMA IF NOT EXISTS auth AUTHORIZATION daily_auth")
        db.execute(
            "ALTER ROLE daily_auth IN DATABASE identity SET search_path=auth,public"
        )
    print("Database schema and local roles ready.")


def code():
    # A local mailbox only. Restrict this helper to the newest LifeSync message.
    with httpx.Client(base_url="http://mail:8025/api/v1/", trust_env=False) as client:
        messages = (
            client.get("messages", params={"limit": 1})
            .raise_for_status()
            .json()["messages"]
        )
        if not messages:
            raise SystemExit("No local email yet. Use Send code first.")
        message = client.get("message/" + messages[0]["ID"]).raise_for_status().json()
        match = re.search(r"<strong>([0-9]{6,10})</strong>", message["HTML"])
        if not match:
            raise SystemExit("Unexpected email template. Request a new code.")
        print("Local code for", message["To"][0]["Address"], match[1])


def serve():
    verified_dsn(os.environ["LIFESYNC_DATABASE_URL"])
    context = ssl.create_default_context(cafile="/run/web.crt")
    app = create_app(transport=httpx.HTTPTransport(verify=context, trust_env=False))
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        access_log=False,
        forwarded_allow_ips=os.environ["LIFESYNC_PROXY_IP"],
    )


if __name__ == "__main__":
    {"provision": provision, "serve": serve, "code": code}[sys.argv[1]]()
