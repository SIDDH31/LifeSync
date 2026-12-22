"""Offline deployment guard and monitoring checks."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import NamedTemporaryFile, TemporaryDirectory
from unittest.mock import patch

from cryptography.fernet import Fernet

from deploy.hosted import configure
from deploy.preflight import check_config, main
from deploy.runtime import verified_dsn


class ReleaseChecks(unittest.TestCase):
    def setUp(self):
        self.env = {
            "LIFESYNC_ORIGIN": "https://app.example.org",
            "LIFESYNC_SUPABASE_URL": "https://provider.example.org",
            "LIFESYNC_SESSION_KEY": Fernet.generate_key().decode(),
            "LIFESYNC_PUBLISHABLE_KEY": "sb_publishable_fixture",
            "LIFESYNC_DATABASE_URL": (
                "postgresql://lifesync_runtime:private-fixture@db.example.org/app"
                "?sslmode=verify-full&sslrootcert=/run/db-ca.crt"
            ),
        }
        self.config = {
            "services": {
                "web": {
                    "image": "web@sha256:" + "a" * 64,
                    "environment": {"LIFESYNC_ORIGIN": self.env["LIFESYNC_ORIGIN"]},
                },
                "api": {
                    "image": "api@sha256:" + "b" * 64,
                    "environment": self.env,
                    "volumes": [
                        {
                            "target": "/run/db-ca.crt",
                            "source": "fake-ca",
                            "type": "bind",
                            "read_only": True,
                        }
                    ],
                },
            }
        }

    def test_hosted_env_isolation(self):
        env = self.env | {
            "RENDER_EXTERNAL_HOSTNAME": "lifesync-test.onrender.com",
            "LIFESYNC_DB_CA_PEM": "fixture",
            "PRIVATE_BUILD_SETTING": "private-fixture",
        }
        with (
            TemporaryDirectory() as folder,
            patch("deploy.hosted.ssl.create_default_context"),
        ):
            api, web = configure(env, Path(folder))
            self.assertEqual(
                api["LIFESYNC_ORIGIN"], "https://lifesync-test.onrender.com"
            )
            self.assertIn("sslmode=verify-full", api["LIFESYNC_DATABASE_URL"])
            self.assertEqual(web["LIFESYNC_UPSTREAM"], "127.0.0.1:8000")
            self.assertEqual(api["LIFESYNC_GITHUB_ONLY"], "1")
            self.assertNotIn("PRIVATE_BUILD_SETTING", api)
            for name in (
                "LIFESYNC_SESSION_KEY",
                "LIFESYNC_DATABASE_URL",
                "LIFESYNC_PUBLISHABLE_KEY",
                "PRIVATE_BUILD_SETTING",
            ):
                self.assertNotIn(name, web)
            for override in (
                {"RENDER_EXTERNAL_HOSTNAME": "bad.example.org"},
                {"PORT": "8000"},
                {
                    "LIFESYNC_DATABASE_URL": env["LIFESYNC_DATABASE_URL"].replace(
                        "lifesync_runtime", "postgres"
                    )
                },
                {
                    "LIFESYNC_DATABASE_URL": env["LIFESYNC_DATABASE_URL"].replace(
                        "db.example.org", "db.example.org:6543"
                    )
                },
            ):
                with self.assertRaises(ValueError):
                    configure(env | override, Path(folder))

    def test_release_configuration(self):
        with patch("deploy.preflight.ssl.create_default_context") as ca:
            check_config(self.config)
            ca.assert_called_once_with(cafile="fake-ca")
        with self.assertRaisesRegex(SystemExit, "database CA"):
            check_config(self.config)

    def test_no_release_secrets_in_web_or_unpinned_images(self):
        web = self.config["services"]["web"]
        with (
            patch.dict(web, image="web:latest"),
            self.assertRaisesRegex(SystemExit, "digest"),
        ):
            check_config(self.config)
        with (
            patch.dict(web["environment"], self.env),
            self.assertRaisesRegex(SystemExit, "shared origin"),
        ):
            check_config(self.config)
        self.config["services"]["api"]["ports"] = ["8000:8000"]
        with self.assertRaisesRegex(SystemExit, "private network"):
            check_config(self.config)

    def test_invalid_release_variables(self):
        dsn = self.env["LIFESYNC_DATABASE_URL"]
        for name, value in (
            ("ORIGIN", "https://app.example.invalid"),
            ("SUPABASE_URL", "http://provider.example.org"),
            ("SESSION_KEY", "private-fixture"),
            ("PUBLISHABLE_KEY", "private-fixture"),
            ("DATABASE_URL", dsn.replace("lifesync_runtime", "postgres")),
            ("DATABASE_URL", dsn.replace("verify-full", "require")),
        ):
            with (
                self.subTest(name=name),
                patch.dict(self.env, {"LIFESYNC_" + name: value}),
                self.assertRaises(SystemExit) as error,
            ):
                check_config(self.config)
            self.assertNotIn("private-fixture", str(error.exception))

    def test_compose_failure_keeps_private_output_hidden(self):
        failure = subprocess.CalledProcessError(
            1, "docker", output="private-fixture", stderr="private-fixture"
        )
        with (
            NamedTemporaryFile() as env_file,
            patch.object(sys, "argv", ["preflight", "--env-file", env_file.name]),
            patch.dict(os.environ, clear=True),
            patch("deploy.preflight.subprocess.run", side_effect=failure) as run,
            self.assertRaises(SystemExit) as error,
        ):
            main()
        self.assertTrue(run.call_args.kwargs["capture_output"])
        self.assertNotIn("private-fixture", str(error.exception))

    def test_runtime_requires_verified_tls(self):
        dsn = "host=db.example.invalid sslmode=verify-full sslrootcert=/run/db-ca.crt"
        self.assertEqual(verified_dsn(dsn), dsn)
        for invalid in (
            "host=db.example.invalid sslmode=require",
            dsn.replace("verify-full", "verify-ca"),
            dsn.split(" sslrootcert")[0],
            dsn.replace("db.example.invalid", "/tmp"),
            "malformed_fixture",
        ):
            with (
                self.subTest(invalid=invalid),
                self.assertRaises(SystemExit) as rejected,
            ):
                verified_dsn(invalid)
            self.assertNotIn(invalid, str(rejected.exception))

    def check_summary(self, records, code, expected):
        result = subprocess.run(
            [sys.executable, Path(__file__).with_name("monitor.py")],
            input="diagnostic line\n" + "\n".join(json.dumps(row) for row in records),
            check=False,  # The exit code is part of the monitor contract.
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, code)
        self.assertEqual(json.loads(result.stdout), expected)
        self.assertNotIn("private fixture", result.stdout + result.stderr)

    def test_nearest_rank(self):
        self.check_summary(
            [{"duration_ms": i, "status": 200} for i in range(20, 0, -1)],
            0,
            {"requests": 20, "server_errors": 0, "p95_ms": 19},
        )

    def test_server_errors(self):
        self.check_summary(
            [{"duration_ms": 8, "status": 503, "route": "private fixture"}],
            1,
            {"requests": 1, "server_errors": 1, "p95_ms": 8},
        )

    def test_absent_samples(self):
        self.check_summary(
            [{"duration_ms": "nan", "status": 200}, {"error": "private fixture"}],
            2,
            {"requests": 0, "server_errors": 0, "p95_ms": None},
        )
