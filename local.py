"""Run LifeSync on this computer. Requires Python 3.11+ and local Docker Desktop."""

import argparse
import base64
import hashlib
import json
import os
import secrets
import ssl
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
HOME = (
    Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local/share"))
    / "LifeSync"
    / "daily"
)
DAILY = "lifesync-daily"


def docker(*args, **kwargs):
    return subprocess.run(["docker", *args], cwd=ROOT, check=True, **kwargs)


def engine():
    if os.environ.get("DOCKER_HOST"):
        raise SystemExit("Unset DOCKER_HOST and select a local Docker context first.")
    endpoint = docker(
        "context",
        "inspect",
        "--format",
        "{{.Endpoints.docker.Host}}",
        capture_output=True,
        text=True,
    ).stdout.strip()
    if not endpoint.startswith(("unix://", "npipe://")):
        raise SystemExit("Daily use requires a local Docker context.")
    probe = subprocess.run(
        ["docker", "info", "--format", "{{.OSType}}"],
        check=False,
        capture_output=True,
        text=True,
    )
    if probe.returncode and os.name == "nt":
        docker("desktop", "start", "--timeout", "120")
    if (
        docker(
            "info", "--format", "{{.OSType}}", capture_output=True, text=True
        ).stdout.strip()
        != "linux"
    ):
        raise SystemExit("Start Docker in Linux container mode.")


def build(force=False):
    for part in ("api", "web"):
        tag = f"lifesync-{part}:daily"
        exists = docker("image", "ls", "-q", tag, capture_output=True).stdout.strip()
        if force or not exists:
            flags = (
                ["--build-arg", "NEXT_PUBLIC_LIFESYNC_LOCAL_MAIL=1"]
                if part == "web"
                else []
            )
            docker("build", "-f", f"deploy/{part}.Dockerfile", "-t", tag, *flags, ".")


class Stack:
    def __init__(self, home, project, port, net):
        self.home = home
        self.model = home / "coach" / "qwen.gguf"
        self.project = project
        self.port = port
        self.net = net
        self.volume = project + "-records"
        self.keys = home / "settings.json"
        self.origin = f"https://localhost:{port}"

    def prepare(self):
        self.home.mkdir(mode=0o700, parents=True, exist_ok=True)
        present = (
            self.volume
            in docker(
                "volume", "ls", "--format", "{{.Name}}", text=True, capture_output=True
            ).stdout.splitlines()
        )
        if self.keys.exists() != present:
            raise SystemExit(
                "Local settings and database volume do not match. Restore the missing item first."
            )
        if not present:
            values = {
                "LS_" + name: secrets.token_hex(32)
                for name in ("ADMIN", "AUTH", "JWT", "PUBLIC", "RUNTIME")
            }
            values["LS_SESSION"] = base64.urlsafe_b64encode(
                secrets.token_bytes(32)
            ).decode()
            with self.keys.open("x", encoding="ascii") as output:
                self.keys.chmod(0o600)
                json.dump(values, output)
            docker("volume", "create", self.volume)
        previous = self.home / "site/site.crt"
        before = previous.read_bytes() if previous.exists() else None
        docker(
            "run",
            "--rm",
            "--network",
            "none",
            "--user",
            f"{getattr(os, 'getuid', lambda: 0)()}:0",
            "-v",
            f"{self.home}:/state",
            "-v",
            f"{ROOT / 'deploy/daily/certificates.py'}:/issue.py:ro",
            "--entrypoint",
            "python",
            "lifesync-api:daily",
            "/issue.py",
        )
        return before is not None and before != previous.read_bytes()

    def compose(self, *args, **kwargs):
        if not self.keys.exists():
            raise SystemExit("Run python local.py start first.")
        env = dict(
            os.environ,
            **json.loads(self.keys.read_text(encoding="ascii")),
            LS_HOME=str(self.home),
            LS_MODEL=str(self.model),
            LS_VOLUME=self.volume,
            LS_PORT=str(self.port),
            LS_NET=self.net,
        )
        enabled = self.model.is_file()
        env["COMPOSE_PROFILES"] = "coach" if enabled else ""
        env["LS_COACH"] = "1" if enabled else "0"
        blank = self.home / "empty.env"
        blank.touch()
        return docker(
            "compose",
            "--env-file",
            str(blank),
            "-p",
            self.project,
            "-f",
            "compose.daily.yaml",
            *args,
            env=env,
            **kwargs,
        )

    def start(self):
        startup_seconds = 360 if self.model.is_file() else 150
        renewed = self.prepare()
        self.compose("config", "--quiet")
        flags = ["--force-recreate"] if renewed else []
        self.compose(
            "up", "-d", "--wait", "--wait-timeout", str(startup_seconds), *flags
        )
        if renewed:
            print(
                "Certificate renewed. Run python local.py untrust then python local.py trust on Windows."
            )
        ctx = ssl.create_default_context(cafile=str(self.home / "site/site.crt"))
        for attempt in range(15):
            try:
                with urlopen(
                    self.origin + "/register/", context=ctx, timeout=5
                ) as response:
                    if response.status == 200:
                        print("LifeSync is running at", self.origin, flush=True)
                        print(
                            "After clicking Send code in the browser, run: python local.py code",
                            flush=True,
                        )
                        return
            except OSError:
                if attempt == 14:
                    raise
                time.sleep(1)
        raise SystemExit("The local registration page is unavailable.")

    def code(self):
        self.compose("exec", "-T", "api", "python", "-m", "deploy.services", "code")

    def backup(self):
        folder = self.home / "backups" / time.strftime("%Y%m%d-%H%M%S")
        folder.mkdir(parents=True, mode=0o700)
        for database in ("identity", "lifesync"):
            path = folder / (database + ".dump")
            with path.open("xb") as output:
                self.compose(
                    "exec",
                    "-T",
                    "db",
                    "pg_dump",
                    "-U",
                    "postgres",
                    "-Fc",
                    "--exclude-table-data=lifesync_web.sessions",
                    database,
                    stdout=output,
                )
            with path.open("rb") as data:
                self.compose(
                    "exec",
                    "-T",
                    "db",
                    "pg_restore",
                    "--list",
                    stdin=data,
                    stdout=subprocess.DEVNULL,
                )
        print("Private PostgreSQL archives with readable catalogs:", folder)
        return folder


def trust(remove=False):
    if os.name != "nt":
        raise SystemExit("Use your browser's local certificate manager.")
    cert = HOME / "site" / "localhost.cer"
    if not cert.exists():
        raise SystemExit("Start the daily stack first.")
    # Match the exact DER file issued for this site. Never import an issuer or private key.
    fingerprint = hashlib.sha1(cert.read_bytes()).hexdigest()
    rec = HOME / "trusted.txt"
    if remove:
        if not rec.exists():
            raise SystemExit("No trust record for this installation.")
        old = rec.read_text(encoding="ascii")
        if len(old) != 40 or any(c not in "0123456789abcdef" for c in old):
            raise SystemExit("Invalid certificate record")
        subprocess.run(["certutil", "-user", "-delstore", "Root", old], check=True)
        rec.unlink()
    else:
        if rec.exists() and rec.read_text(encoding="ascii") != fingerprint:
            raise SystemExit(
                "Remove the previous leaf with python local.py untrust first."
            )
        pem = (HOME / "site" / "site.crt").read_text(encoding="ascii")
        if ssl.PEM_cert_to_DER_cert(pem) != cert.read_bytes():
            raise SystemExit("Unexpected certificate")
        subprocess.run(
            ["certutil", "-user", "-addstore", "Root", str(cert)], check=True
        )
        rec.write_text(fingerprint, encoding="ascii")


def verify_test_restore(stack, folder):
    """Restore only the generated fixtures into blank databases in the test cluster."""
    if not stack.project.startswith("ls-check-"):
        raise ValueError("Expected the disposable check stack")
    run = ("exec", "-T", "db")
    for database in ("identity", "lifesync"):
        target = database + "_restored"
        stack.compose(*run, "createdb", "-U", "postgres", target)
        with (folder / (database + ".dump")).open("rb") as data:
            stack.compose(
                *run,
                "pg_restore",
                "-U",
                "postgres",
                "--exit-on-error",
                "-d",
                target,
                stdin=data,
            )
        query = (
            "SELECT count(*) FROM auth.users"
            if database == "identity"
            else "SELECT count(*) FROM lifesync.tasks WHERE NOT EXISTS "
            "(SELECT 1 FROM lifesync_web.sessions)"
        )
        result = stack.compose(
            *run,
            "psql",
            "-U",
            "postgres",
            "-d",
            target,
            "-Atc",
            query,
            capture_output=True,
            text=True,
        )
        if result.stdout.strip() != "1":
            raise RuntimeError(f"Unexpected restored records in {target}")
    print(
        "Restored both archives with one local identity, one task and no web sessions."
    )


def check():
    with_chat = os.environ.get("LS_TEST_CHAT") == "1"
    model = HOME / "coach" / "qwen.gguf"
    if with_chat and not model.is_file():
        raise SystemExit(
            "The optional local model is missing. See docs/LOCAL_TESTING.md."
        )
    with TemporaryDirectory(prefix="ls-daily-check-") as folder:
        stack = Stack(
            Path(folder), "ls-check-" + secrets.token_hex(5), 18443, "172.29.135"
        )
        try:
            stack.start()
            begun = time.monotonic()
            for mode in ("register", "login"):
                if mode == "login":
                    stack.compose("down")
                    # Only the login pass needs inference. Mount just the weights read-only.
                    if with_chat:
                        stack.model = model
                    stack.start()
                    # Honour the per-email cooldown across container recreation.
                    time.sleep(max(0, 72 - (time.monotonic() - begun)))
                subprocess.run(
                    ["node", "deploy/daily/check.cjs", mode, stack.project],
                    check=True,
                    cwd=ROOT,
                    timeout=360 if with_chat else 150,
                )
            verify_test_restore(stack, stack.backup())
        finally:
            if stack.keys.exists():
                stack.compose("down", "--volumes")
                docker("volume", "rm", stack.volume)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "command",
        nargs="?",
        default="start",
        choices=[
            "start",
            "rebuild",
            "stop",
            "status",
            "code",
            "backup",
            "database",
            "trust",
            "untrust",
            "check",
        ],
    )
    cmd = parser.parse_args().command
    if cmd in {"trust", "untrust"}:
        trust(cmd == "untrust")
        return
    engine()
    stack = Stack(HOME, DAILY, 8443, "172.29.134")
    if cmd in {"start", "rebuild", "check"}:
        build(cmd == "rebuild")
        if cmd == "check":
            check()
        else:
            stack.start()
    elif cmd == "code":
        stack.code()
    elif cmd == "database":
        stack.compose(
            "exec",
            "-e",
            "PGOPTIONS=-c default_transaction_read_only=on",
            "db",
            "psql",
            "-U",
            "postgres",
            "-d",
            "lifesync",
        )
    elif cmd == "backup":
        stack.backup()
    else:
        stack.compose("stop" if cmd == "stop" else "ps")


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        raise SystemExit(error.returncode) from None
