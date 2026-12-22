"""Run from repository root with python -m apps.web.tests.integration.

Temporary identities and a clearly synthetic personal model fixture. No persistent accounts, data or keys.
"""
import logging
import os
import secrets
import socket
import subprocess
import threading
import time
from datetime import UTC, datetime, timedelta
from ipaddress import ip_address
from pathlib import Path
from tempfile import TemporaryDirectory

import httpx
import psycopg
import uvicorn
from cryptography import x509
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.staticfiles import StaticFiles
from psycopg import sql
from psycopg.conninfo import make_conninfo

from apps.api.common import Settings
from apps.api.main import create_app
from apps.api.tests.personal_fixture import install, seed
from apps.api.tests.test_api import ProviderFixture
from db.check import isolated_postgres
from db.database import migrate

WEB = Path(__file__).resolve().parents[1]


def certificate(folder):
    key = ec.generate_private_key(ec.SECP256R1())
    subject = x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "localhost")])
    now = datetime.now(UTC)
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=1))
        .not_valid_after(now + timedelta(hours=1))
        .add_extension(x509.SubjectAlternativeName([x509.IPAddress(ip_address("127.0.0.1"))]), False)
        .sign(key, hashes.SHA256())
    )
    path = Path(folder) / "ephemeral.pem"
    path.write_bytes(cert.public_bytes(serialization.Encoding.PEM) + key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
    ))
    return str(path)


def run():
    os.environ["LIFESYNC_STUDY_MODELS"] = "1"
    os.environ["LIFESYNC_LOCAL_COACH"] = "0"
    logging.getLogger("lifesync").setLevel(logging.WARNING)
    with isolated_postgres() as params, TemporaryDirectory() as folder, socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        origin = f"https://127.0.0.1:{sock.getsockname()[1]}"
        password = secrets.token_hex(32)
        identity = ProviderFixture()
        with psycopg.connect(**params, autocommit=True) as db:
            migrate(db)
            subject = seed(db)
            identity.users["synthetic@example.com"] = subject
            for target in ("completion", "focus"):
                install(db, subject, target)
            db.execute(sql.SQL("CREATE ROLE web_test LOGIN PASSWORD {} IN ROLE ls_api").format(
                sql.Literal(password)))
        params.update(user="web_test", password=password)
        settings = Settings(make_conninfo(**params), origin, "https://auth.example",
                            "sb_publishable_fixture", Fernet.generate_key().decode())
        app = create_app(settings, transport=httpx.MockTransport(identity))
        app.mount("/", StaticFiles(directory=WEB / "out", html=True))
        server = uvicorn.Server(uvicorn.Config(
            app, ssl_certfile=certificate(folder), access_log=False, log_level="warning"
        ))
        thread = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(.1)
            if not server.started:
                raise RuntimeError("Test server did not start")
            subprocess.run(
                ["node", "node_modules/@playwright/test/cli.js", "test", "--grep", "HTTPS", "--output", str(Path(folder) / "results")],
                cwd=WEB, check=True,
                env=dict(os.environ, LIFESYNC_E2E_ORIGIN=origin, LIFESYNC_E2E_CODE=identity.code),
            )
        finally:
            server.should_exit = True
            thread.join(timeout=10)


if __name__ == "__main__":
    run()
