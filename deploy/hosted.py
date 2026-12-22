"""Single free web instance, TLS at Render, static Caddy and a loopback API."""

import os
import re
import signal
import ssl
import subprocess
import sys
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import psycopg
from psycopg.conninfo import conninfo_to_dict, make_conninfo

from apps.api.common import Settings
from deploy.runtime import verified_dsn


def configure(env, folder):
    host = env["RENDER_EXTERNAL_HOSTNAME"]
    port = int(env.get("PORT", "10000"))
    if (
        not re.fullmatch(r"[a-z0-9-]+\.onrender\.com", host)
        or not 1024 <= port <= 65535
        or port == 8000
    ):
        raise ValueError("Invalid Render host or port")
    ca = folder / "db-ca.crt"
    ca.write_text(env["LIFESYNC_DB_CA_PEM"].replace("\\n", "\n"), encoding="ascii")
    ssl.create_default_context(cafile=str(ca))
    fields = conninfo_to_dict(env["LIFESYNC_DATABASE_URL"])
    if (
        not re.fullmatch(r"lifesync_runtime(?:\.[a-z0-9]+)?", fields.get("user", ""))
        or not fields.get("password")
        or not fields.get("dbname")
        or fields.get("port", "5432") != "5432"
        or "," in fields.get("host", "")
    ):
        raise ValueError("Use the restricted login and session connection")
    dsn = verified_dsn(
        make_conninfo(**(fields | {"sslrootcert": str(ca), "sslmode": "verify-full"}))
    )
    origin = "https://" + host
    settings = Settings(
        dsn,
        origin,
        env["LIFESYNC_SUPABASE_URL"],
        env["LIFESYNC_PUBLISHABLE_KEY"],
        env["LIFESYNC_SESSION_KEY"],
    )
    common = {
        "PATH": os.defpath,
        "HOME": str(folder),
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
    }
    api = dict(
        common,
        LIFESYNC_DATABASE_URL=dsn,
        LIFESYNC_ORIGIN=origin,
        LIFESYNC_SUPABASE_URL=settings.supabase,
        LIFESYNC_PUBLISHABLE_KEY=settings.publishable_key,
        LIFESYNC_SESSION_KEY=settings.session_key,
        LIFESYNC_STUDY_MODELS="1",
        LIFESYNC_OAUTH_ONLY="1",
        PYTHONDONTWRITEBYTECODE="1",
    )
    for name in (
        "LIFESYNC_CF_ACCOUNT",
        "LIFESYNC_CF_TOKEN",
        "LIFESYNC_CLOUD_FREE_CONFIRMED",
    ):
        if name in env:
            api[name] = env[name]
    web = dict(
        common,
        RENDER_EXTERNAL_HOSTNAME=host,
        LIFESYNC_ORIGIN=f":{port}",
        LIFESYNC_UPSTREAM="127.0.0.1:8000",
        GOMAXPROCS="1",
        GOMEMLIMIT="64MiB",
    )
    return api, web


def serve():
    with TemporaryDirectory() as folder:
        try:
            api, web = configure(os.environ, Path(folder))
        except (KeyError, ValueError, OSError, psycopg.Error):
            raise SystemExit(
                "Invalid hosting settings. Check origin, keys, runtime login and CA."
            ) from None
        processes = []

        def stop(*_):
            raise SystemExit(0)

        signal.signal(signal.SIGTERM, stop)
        try:
            processes.append(
                subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "uvicorn",
                        "apps.api.main:create_app",
                        "--factory",
                        "--host",
                        "127.0.0.1",
                        "--port",
                        "8000",
                        "--no-access-log",
                        "--forwarded-allow-ips",
                        "127.0.0.1",
                    ],
                    env=api,
                )
            )
            processes.append(
                subprocess.Popen(
                    [
                        "/usr/bin/caddy",
                        "run",
                        "--config",
                        "/etc/caddy/Caddyfile",
                    ],
                    env=web,
                )
            )
            while all(p.poll() is None for p in processes):
                time.sleep(1)
            raise SystemExit("A hosted process stopped")
        finally:
            for p in reversed(processes):
                if p.poll() is None:
                    p.terminate()
            for p in processes:
                try:
                    p.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait()


if __name__ == "__main__":
    serve()
