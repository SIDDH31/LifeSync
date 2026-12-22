"""Run integration tests on a disposable PostgreSQL cluster bound to loopback."""

import os
import secrets
import socket
import subprocess
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

import psycopg


@contextmanager
def isolated_postgres():
    binary = Path(os.environ["PG_BIN"])
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    with tempfile.TemporaryDirectory(prefix="lifesync-postgres-") as folder:
        root = Path(folder)
        cluster = root / "cluster"
        password = secrets.token_hex(32)
        password_file = root / "init-password"
        password_file.write_text(password, encoding="ascii")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]

        def pg(command, *args):
            exe = binary / (command + ".exe" if os.name == "nt" else command)
            subprocess.run([exe, "-D", cluster, *args], check=True, creationflags=flags)

        pg("initdb", "-U", "postgres", "--auth=scram-sha-256", "--pwfile", password_file,
           "--encoding=UTF8", "--locale=C", "--no-sync")
        password_file.unlink()
        pg("pg_ctl", "-l", root / "server.log", "-o", f"-h 127.0.0.1 -p {port}", "-w", "start")
        try:
            params = {"user": "postgres", "password": password, "host": "127.0.0.1", "port": port}
            with psycopg.connect(**params, dbname="postgres", autocommit=True) as admin:
                admin.execute("CREATE DATABASE lifesync_test")
            yield dict(**params, dbname="lifesync_test")
        finally:
            pg("pg_ctl", "-m", "fast", "-w", "stop")


def run():
    import test_database
    with isolated_postgres() as params:
        test_database.PARAMS = params
        suite = unittest.defaultTestLoader.loadTestsFromModule(test_database)
        return unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful()


if __name__ == "__main__":
    raise SystemExit(0 if run() else 1)
