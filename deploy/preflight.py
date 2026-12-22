"""Check the release Compose configuration locally without echoing secrets."""

import argparse
import base64
import json
import os
import re
import ssl
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

import psycopg
from psycopg.conninfo import conninfo_to_dict

ROOT = Path(__file__).resolve().parents[1]


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def check_config(config):
    services = config["services"]
    require(set(services) == {"api", "web"}, "Use only the release Compose file.")
    for name, service in services.items():
        require(
            re.fullmatch(r"[^\s@]+@sha256:[a-f0-9]{64}", service["image"]),
            f"Pin the {name} image by SHA-256 digest.",
        )
    api = services["api"]
    require(not api.get("ports"), "The API must stay on the private network.")
    env = api["environment"]
    origin = env["LIFESYNC_ORIGIN"]
    require(
        services["web"]["environment"] == {"LIFESYNC_ORIGIN": origin},
        "The web container may receive only the shared origin.",
    )
    for key in ("LIFESYNC_ORIGIN", "LIFESYNC_SUPABASE_URL"):
        url = urlsplit(env[key])
        host = url.hostname or ""
        require(
            env[key] == "https://" + host
            and "." in host
            and re.fullmatch(r"[a-z0-9.-]+", host)
            and not host.endswith((".invalid", ".localhost", ".test", ".example")),
            f"Use a real HTTPS hostname without a path or port for {key}.",
        )
    require(
        re.fullmatch(r"sb_publishable_[A-Za-z0-9_-]+", env["LIFESYNC_PUBLISHABLE_KEY"]),
        "Provide a Supabase publishable key.",
    )
    key = env["LIFESYNC_SESSION_KEY"]
    require(
        re.fullmatch(r"[A-Za-z0-9_-]{43}=", key)
        and len(base64.urlsafe_b64decode(key)) == 32,
        "Provide a fresh Fernet session key.",
    )
    db = conninfo_to_dict(env["LIFESYNC_DATABASE_URL"])
    require(
        db.get("user") == "lifesync_runtime"
        and db.get("password")
        and db.get("dbname")
        and db.get("host")
        and not db["host"].startswith(("/", "@"))
        and "," not in db["host"]
        and db.get("sslmode") == "verify-full"
        and db.get("sslrootcert") == "/run/db-ca.crt",
        "Use the restricted runtime DSN with one TCP host and verified TLS.",
    )
    ca = next((v for v in api["volumes"] if v["target"] == "/run/db-ca.crt"), {})
    require(
        ca.get("read_only") and ca.get("type") == "bind",
        "Mount the database CA read-only.",
    )
    try:
        ssl.create_default_context(cafile=ca["source"])
    except (OSError, ValueError):
        raise SystemExit("Cannot load the database CA on this host.") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, required=True)
    path = parser.parse_args().env_file.resolve()
    require(
        path.is_file() and not path.is_relative_to(ROOT),
        "Keep the release file outside the checkout.",
    )
    if os.name == "posix":
        require(
            not path.stat().st_mode & 0o077, "Restrict the release file to its owner."
        )
    require(
        not any(
            k.startswith("LIFESYNC_")
            or k in {"BIND_ADDRESS", "HTTP_PORT", "HTTPS_PORT"}
            for k in os.environ
        ),
        "Clear shell overrides before validating the release file.",
    )
    # Both streams can include secrets, even on a Compose parse error.
    try:
        result = subprocess.run(
            [
                "docker",
                "compose",
                "--env-file",
                str(path),
                "-f",
                "compose.yaml",
                "config",
                "--format",
                "json",
            ],
            cwd=ROOT,
            check=True,
            capture_output=True,
            timeout=30,
        )
        check_config(json.loads(result.stdout))
    except (
        OSError,
        subprocess.SubprocessError,
        KeyError,
        ValueError,
        TypeError,
        psycopg.Error,
    ):
        raise SystemExit(
            "Check Docker Compose, release variables and database URL syntax."
        ) from None
    print(
        "Release configuration passed local checks. Remote services were not contacted."
    )


if __name__ == "__main__":
    main()
