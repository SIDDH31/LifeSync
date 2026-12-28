"""Check prebuilt release images with local-only TLS, synthetic rows and recovery."""

import base64
import os
import secrets
import socket
import ssl
import subprocess
import time
from http.client import HTTPConnection, HTTPException, HTTPSConnection
from pathlib import Path
from tempfile import TemporaryDirectory

from monitor import summarize

ROOT = Path(__file__).resolve().parents[1]
MIGRATION_COUNT = len(list((ROOT / "db/migrations").glob("*.sql")))


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return str(sock.getsockname()[1])


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def check_hosted(port):
    def request(path, expected, *, host="test.onrender.com", scheme="https"):
        conn = HTTPConnection("127.0.0.1", port, timeout=10)
        try:
            conn.request(
                "GET", path, headers={"Host": host, "X-Forwarded-Proto": scheme}
            )
            response = conn.getresponse()
            body = response.read()
            require(
                response.status == expected, f"Hosted {path} returned {response.status}"
            )
            if expected == 303:
                require(
                    response.getheader("Location") == "/login/?signin=failed",
                    "OAuth cancellation must return to a clean sign-in URL",
                )
            if path == "/" and expected == 200:
                require(
                    b"LifeSync" in body
                    and "sha256-" in response.getheader("Content-Security-Policy", ""),
                    "Hosted static export",
                )
            if path.endswith("csrf") and expected == 200:
                require(
                    "Secure" in response.getheader("Set-Cookie", "")
                    and b"csrf_token" in body,
                    "Hosted CSRF bootstrap",
                )
        finally:
            conn.close()

    for _ in range(60):
        try:
            request("/_ready", 200)
            break
        except (OSError, HTTPException, RuntimeError):
            time.sleep(1)
    else:
        raise RuntimeError("Hosted container readiness failed")
    for path in ("/", "/register/", "/demo/recommendations/", "/api/v1/auth/csrf"):
        request(path, 200)
    request("/?code=invalid", 303)
    request("/?error=access_denied", 303)
    request("/?code=invalid", 400, scheme="http")
    request("/?code=invalid", 421, host="wrong.invalid")
    request("/api/v1/tasks", 401)
    request("/docs", 404)
    request("/", 421, host="wrong.invalid")
    request("/api/v1/auth/csrf", 400, scheme="http")
    print("Single-container pilot passed with a 512 MiB memory limit.", flush=True)


def run(folder):
    pg_ca = folder / "db.crt"
    site_ca = folder / "site.crt"
    port = free_port()
    http_port = free_port()
    admin = secrets.token_hex(24)
    runtime = secrets.token_hex(24)
    suffix = "@db/lifesync_test?sslmode=verify-full&sslrootcert=/run/db-ca.crt"
    env = dict(
        os.environ,
        LIFESYNC_API_IMAGE=os.environ.get("LIFESYNC_API_IMAGE", "lifesync-api:phase13"),
        LIFESYNC_WEB_IMAGE=os.environ.get("LIFESYNC_WEB_IMAGE", "lifesync-web:phase13"),
        LIFESYNC_DATABASE_URL=f"postgresql://lifesync_runtime:{runtime}{suffix}",
        LIFESYNC_ORIGIN=f"https://localhost:{port}",
        LIFESYNC_DB_CA=str(pg_ca),
        LIFESYNC_SUPABASE_URL="https://identity.invalid",
        LIFESYNC_PUBLISHABLE_KEY="sb_publishable_fixture",
        LIFESYNC_SESSION_KEY=base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),
        REHEARSAL_PASSWORD=admin,
        BIND_ADDRESS="127.0.0.1",
        HTTPS_PORT=port,
        HTTP_PORT=http_port,
    )
    project = "ls-check-" + secrets.token_hex(5)
    blank = folder / "empty.env"
    blank.touch()
    command = [
        "docker",
        "compose",
        "--env-file",
        str(blank),
        "-p",
        project,
        "-f",
        "compose.yaml",
        "-f",
        "deploy/rehearsal.yaml",
    ]

    hosted = os.getenv("LIFESYNC_HOSTED_CHECK") == "1"
    if hosted:
        env["PILOT_PORT"] = free_port()
        command.extend(["-f", "deploy/hosted-check.yaml"])

    def compose(*args, stdin=None, variables=None):
        return subprocess.run(
            command + list(args),
            cwd=ROOT,
            check=True,
            env=env | (variables or {}),
            input=stdin,
            text=True,
            stdout=subprocess.PIPE,
            timeout=180,
        ).stdout.strip()

    def sql(statement, db="lifesync_test"):
        return compose(
            "exec",
            "-T",
            "db",
            "psql",
            "-XqAt",
            "-v",
            "ON_ERROR_STOP=1",
            "-U",
            "postgres",
            "-d",
            db,
            stdin=statement,
        )

    try:
        compose("config", "--quiet")
        compose("up", "--wait", "db")
        compose("cp", "db:/tmp/server.crt", str(pg_ca))
        for _ in range(2):
            compose(
                "run",
                "--rm",
                "--no-deps",
                "-T",
                "api",
                "migrate",
                variables={
                    "LIFESYNC_DATABASE_URL": f"postgresql://postgres:{admin}{suffix}"
                },
            )
        sql(
            (ROOT / "deploy/runtime-role.sql").read_text()
            + f"\nALTER ROLE lifesync_runtime PASSWORD '{runtime}';"
        )
        sql(
            "BEGIN;\n" + (ROOT / "db/seed.sql").read_text(encoding="utf8") + "\nCOMMIT;"
        )
        require(
            sql("SELECT count(*) FROM lifesync_admin.migrations;") == str(MIGRATION_COUNT),
            "Migration count",
        )
        print(
            "Migrations replayed over verified TLS, runtime role and synthetic seed ready.",
            flush=True,
        )
        if hosted:
            env["LIFESYNC_DB_CA_PEM"] = pg_ca.read_text(encoding="ascii")
            compose("up", "--no-build", "-d", "hosted")
            check_hosted(int(env["PILOT_PORT"]))
        compose("up", "--no-build", "--wait", "--wait-timeout", "90", "web")
        for _ in range(30):
            if compose(
                "exec",
                "-T",
                "web",
                "sh",
                "-c",
                "if test -s /data/caddy/pki/authorities/local/root.crt; then echo ready; fi",
            ):
                break
            time.sleep(1)
        compose("cp", "web:/data/caddy/pki/authorities/local/root.crt", str(site_ca))
        context = ssl.create_default_context(cafile=str(site_ca))
        if os.environ.get("LIFESYNC_BROWSER_CHECK") == "1":
            subprocess.run(
                ["node", "deploy/check-web.cjs", port], check=True, cwd=ROOT, timeout=80
            )
        for path, expected in [
            ("/", 200),
            ("/demo/dashboard/", 200),
            ("/login/", 200),
            ("/terms/", 200),
            ("/api/v1/auth/csrf", 200),
            ("/api/v1/tasks", 401),
            ("/health/ready", 404),
            ("/health/live", 404),
            ("/openapi.json", 404),
            ("/docs", 404),
        ]:
            client = HTTPSConnection(
                "localhost", int(port), context=context, timeout=15
            )
            try:
                client.request("GET", path)
                response = client.getresponse()
                body = response.read()
                require(
                    response.status == expected, f"{path} returned {response.status}"
                )
                if path == "/":
                    require(
                        "sha256-" in response.getheader("Content-Security-Policy", ""),
                        "Missing CSP",
                    )
                elif path.endswith("csrf"):
                    require(
                        "Secure" in response.getheader("Set-Cookie", "")
                        and "HttpOnly" in response.getheader("Set-Cookie", "")
                        and "no-store" in response.getheader("Cache-Control", "")
                        and b"csrf_token" in body,
                        "Missing cookie or token",
                    )
            finally:
                client.close()
        stats = summarize(compose("logs", "--no-log-prefix", "api").splitlines())
        require(
            stats["requests"] >= 2 and not stats["server_errors"], "Unexpected API logs"
        )
        print(
            "HTTPS, static routes, CSP, proxy, session, anonymous rejection and API logs verified.",
            flush=True,
        )
        compose(
            "exec",
            "-T",
            "db",
            "bash",
            "-ec",
            "pg_dump -U postgres -Fc -f /tmp/check.dump lifesync_test && "
            "createdb -U postgres restore_test && "
            "pg_restore -U postgres -d restore_test --exit-on-error /tmp/check.dump",
        )
        sql("TRUNCATE lifesync_web.sessions;", "restore_test")
        check = """SELECT (SELECT count(*) FROM lifesync_admin.migrations),
                          (SELECT count(*) FROM lifesync.users WHERE synthetic),
                          (SELECT count(*) FROM lifesync.tasks),
                          (SELECT count(*) FROM lifesync_web.sessions);"""
        require(sql(check, "restore_test") == f"{MIGRATION_COUNT}|2|2|0", "Restore verification failed")
        print(
            "Restore to a fresh database verified with two synthetic accounts and no sessions."
        )
    finally:
        compose("down", "--volumes", "--timeout", "10")


if __name__ == "__main__":
    with TemporaryDirectory(prefix="lifesync-") as tmp:
        run(Path(tmp))
