"""Full HTTP stack against disposable PostgreSQL. Only the external provider is simulated."""

import base64
import hashlib
import json
import secrets
import unittest
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit
from uuid import uuid4

import httpx
import psycopg
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from psycopg import sql
from psycopg.conninfo import make_conninfo

from apps.api.common import Settings
from apps.api.main import MAX_BODY_BYTES, create_app
from apps.api.sessions import COOKIE
from apps.api.tests.personal_fixture import POLICY, fixture_owner, install, seed
from db.check import isolated_postgres
from db.database import migrate
from scripts.learning_job import rollback, weekly

ORIGIN = "https://test.example"
PREFIX = "/api/v1"
NEW = {"If-None-Match": "*"}


def match(response):
    return {"If-Match": response.headers["etag"]}


def key():
    return {"Idempotency-Key": str(uuid4())}


class ProviderFixture:
    def __init__(self):
        self.users = {}
        self.access = {}
        self.refresh = {}
        self.code = str(100000 + secrets.randbelow(900000))
        self.calls = []
        self.mismatch = False
        self.outage = False
        self.pkce = {}
        self.linked = "github"
        self.google = True

    def __call__(self, req):
        assert req.headers["apikey"] == "sb_publishable_fixture"
        op = req.url.path.split("/")[-1]
        self.calls.append(op)
        if self.outage:
            raise httpx.ConnectError("fixture")
        body = json.loads(req.content or b"{}")
        if op == "settings":
            return httpx.Response(
                200,
                json={
                    "external": {"google": self.google, "github": True, "apple": True}
                },
            )
        if op == "otp":
            if body["create_user"]:
                self.users.setdefault(body["email"], str(uuid4()))
            return httpx.Response(200 if body["email"] in self.users else 422, json={})
        if op == "user":
            email = self.access[req.headers["authorization"].split()[1]]
            return httpx.Response(
                200,
                json={
                    "email": email,
                    "identities": [{"provider": self.linked}],
                    "id": str(uuid4()) if self.mismatch else self.users[email],
                    "email_confirmed_at": "2026-01-01T00:00:00Z",
                },
            )
        if op == "logout":
            assert req.url.params["scope"] == "local"
            return httpx.Response(204)
        if op == "verify":
            assert body["type"] == "email"
            email = body["email"]
            if body["token"] != self.code or email not in self.users:
                return httpx.Response(403)
        elif op == "token" and req.url.params["grant_type"] == "pkce":
            code = body["auth_code"]
            challenge = (
                base64.urlsafe_b64encode(
                    hashlib.sha256(body["code_verifier"].encode()).digest()
                )
                .rstrip(b"=")
                .decode()
            )
            if self.pkce.get(code) != challenge:
                return httpx.Response(400)
            del self.pkce[code]
            email = "github@example.com"
            self.users.setdefault(email, str(uuid4()))
        else:
            assert op == "token" and req.url.params["grant_type"] == "refresh_token"
            email = self.refresh.pop(body["refresh_token"])
        access, refresh = secrets.token_hex(), secrets.token_hex()
        self.access[access] = self.refresh[refresh] = email
        return httpx.Response(
            200,
            json={"access_token": access, "refresh_token": refresh, "expires_in": 3600},
        )


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        params = cls.enterClassContext(isolated_postgres())
        admin = cls.enterClassContext(psycopg.connect(**params, autocommit=True))
        cls.db = admin
        migrate(admin)
        migrate(admin)
        password = secrets.token_hex()
        admin.execute(
            sql.SQL("CREATE ROLE api_test LOGIN PASSWORD {} IN ROLE ls_api").format(
                sql.Literal(password)
            )
        )
        params.update(user="api_test", password=password)
        cls.settings = Settings(
            make_conninfo(**params),
            ORIGIN,
            "https://auth.example",
            "sb_publishable_fixture",
            Fernet.generate_key().decode(),
        )

    def setUp(self):
        # Each case has a fresh provider but shares this disposable test database.
        # Keep real rate limiting inside the test, without inheriting earlier cases.
        self.db.execute("DELETE FROM lifesync_web.throttles")
        self.provider = ProviderFixture()
        self.app = create_app(
            self.settings, transport=httpx.MockTransport(self.provider)
        )
        self.client = self.browser()

    def browser(self):
        client = self.enterContext(TestClient(self.app, base_url=ORIGIN))
        r = client.get(PREFIX + "/auth/csrf")
        self.assertEqual(r.status_code, 200, r.text)
        client.headers.update(
            {"Origin": ORIGIN, "X-CSRF-Token": r.json()["csrf_token"]}
        )
        return client

    def call(self, method, path, status=200, body=None, headers=None, client=None):
        r = (client or self.client).request(
            method, PREFIX + path, json=body, headers=headers
        )
        self.assertEqual(r.status_code, status, (method, path, r.text))
        self.assertIn("no-store", r.headers["Cache-Control"])
        if status >= 400:
            self.assertEqual(r.json()["request_id"], r.headers["X-Request-ID"])
        return r

    def register(self, client=None):
        client = client or self.client
        email = f"{uuid4()}@example.com"
        old = client.cookies[COOKIE]
        self.call(
            "POST",
            "/auth/register",
            202,
            {"email": email, "zone": "UTC"},
            client=client,
        )
        r = self.call(
            "POST", "/auth/verify", 200, {"code": self.provider.code}, client=client
        )
        self.assertNotEqual(old, client.cookies[COOKIE])
        self.assertIn("HttpOnly", r.headers["set-cookie"])
        self.assertIn("Secure", r.headers["set-cookie"])
        self.assertNotIn("access_token", r.text)
        client.headers["X-CSRF-Token"] = r.json()["csrf_token"]
        return email

    def github_mode(self):
        self.app.state.settings = replace(self.settings, oauth_only=True)

    def github_begin(self, client=None):
        result = self.call(
            "POST", "/auth/github", 200, {"zone": "Asia/Kolkata"}, client=client
        )
        url = urlsplit(result.json()["url"])
        self.assertEqual(
            (url.scheme, url.netloc, url.path),
            ("https", "auth.example", "/auth/v1/authorize"),
        )
        args = parse_qs(url.query)
        self.assertEqual(args["provider"], ["github"])
        self.assertEqual(args["redirect_to"], [ORIGIN + "/"])
        self.assertEqual(args["code_challenge_method"], ["s256"])
        self.assertNotIn("verifier", url.query)
        code = str(uuid4())
        self.provider.pkce[code] = args["code_challenge"][0]
        return code

    def callback(self, code, expected="/login/?signin=failed", client=None):
        response = (client or self.client).get(
            PREFIX + "/auth/oauth/callback?code=" + code, follow_redirects=False
        )
        self.assertEqual(response.status_code, 303, response.text)
        self.assertEqual(response.headers["location"], expected)
        self.assertIn("no-store", response.headers["cache-control"])
        self.assertNotIn(code, response.text)
        return response

    def test_github_signup_return_and_cookie_rotation(self):
        self.github_mode()
        cookie = self.client.cookies[COOKIE]
        code = self.github_begin()
        with self.assertLogs("lifesync", level="INFO") as log:
            response = self.callback(code, "/onboarding/")
        self.assertNotIn(code, "".join(log.output))
        self.assertNotEqual(cookie, self.client.cookies[COOKIE])
        self.assertIn("HttpOnly", response.headers["set-cookie"])
        self.assertIn("Secure", response.headers["set-cookie"])
        self.client.headers.pop("X-CSRF-Token")
        state = self.call("GET", "/auth/csrf").json()
        self.assertTrue(state["authenticated"])
        self.client.headers["X-CSRF-Token"] = state["csrf_token"]
        self.call("GET", "/me")
        self.callback(code)
        self.call("POST", "/auth/logout", 204, {})
        other = self.browser()
        self.callback(self.github_begin(other), "/recommendations/", other)

    def test_github_requires_browser_and_valid_single_use_proof(self):
        self.github_mode()
        code = self.github_begin()
        self.callback(code, client=self.browser())
        self.callback(code + "&code=" + code)
        self.callback(code + "&error=access_denied")
        self.assertNotIn("token", self.provider.calls)
        newer = self.github_begin()
        self.callback(code)
        self.callback(newer)
        self.assertEqual(self.provider.calls.count("token"), 1)
        self.provider.linked = "email"
        self.callback(self.github_begin())
        self.assertFalse(self.call("GET", "/auth/csrf").json()["authenticated"])
        code = self.github_begin()
        self.db.execute(
            "UPDATE lifesync_web.sessions SET expires=now()-interval '1 minute' WHERE digest=%s",
            (hashlib.sha256(self.client.cookies[COOKIE].encode()).hexdigest(),),
        )
        self.callback(code)
        self.assertEqual(self.provider.calls.count("token"), 2)

    def test_google_provider_discovery_and_binding(self):
        self.assertEqual(self.call("GET", "/auth/providers").json(), [])
        self.github_mode()
        self.provider.google = False
        self.assertEqual(self.call("GET", "/auth/providers").json(), ["github"])
        path = "/auth/google"
        self.call("POST", path, 503, {"zone": "UTC"})
        self.provider.google = True
        self.assertEqual(
            self.call("GET", "/auth/providers").json(), ["google", "github"]
        )
        for provider in ("github", "google"):
            self.provider.linked = provider
            response = self.call("POST", path, 200, {"zone": "UTC"})
            query = parse_qs(urlsplit(response.json()["url"]).query)
            self.assertEqual(query["provider"], ["google"])
            code = str(uuid4())
            self.provider.pkce[code] = query["code_challenge"][0]
            self.callback(
                code,
                "/onboarding/" if provider == "google" else "/login/?signin=failed",
            )
        self.client.headers.pop("X-CSRF-Token")
        self.assertTrue(self.call("GET", "/auth/csrf").json()["authenticated"])

    def test_github_guards_and_outage(self):
        path = "/auth/github"
        self.call("POST", path, 404, {"zone": "UTC"})
        self.github_mode()
        self.call("POST", "/auth/login", 404, {"email": "test@example.com"})
        self.call("POST", path, 403, {"zone": "UTC"}, {"X-CSRF-Token": "invalid"})
        self.call("POST", path, 422, {"zone": "unknown"})
        self.call(
            "POST", path, 422, {"zone": "UTC", "redirect_to": "https://example.org"}
        )
        self.provider.outage = True
        self.callback(self.github_begin())
        self.assertFalse(self.call("GET", "/auth/csrf").json()["authenticated"])

    def test_auth_guards_logout_and_login(self):
        self.assertFalse(self.call("GET", "/auth/csrf").json()["authenticated"])
        self.call("GET", "/me", 401)
        self.call(
            "POST", "/auth/register", 403, {}, {"Origin": "https://wrong.example"}
        )
        self.call(
            "POST",
            "/auth/register",
            403,
            {"email": "absent@example.com", "zone": "UTC"},
            {"X-CSRF-Token": "forged"},
        )
        self.assertEqual(self.provider.calls, [])
        self.call("POST", "/auth/login", 202, {"email": "absent@example.com"})
        self.assertFalse(self.provider.users)
        self.call("POST", "/auth/verify", 401, {"code": self.provider.code})
        email = self.register()
        session = self.call("GET", "/auth/csrf").json()
        self.assertEqual(
            session,
            {
                "csrf_token": self.client.headers["X-CSRF-Token"],
                "authenticated": True,
            },
        )
        self.call("POST", "/auth/login", 401, {"email": email})
        me = self.call("GET", "/me").json()
        self.assertEqual(me["user_id"], self.provider.users[email])
        token = self.client.cookies[COOKIE]
        self.call("POST", "/auth/logout", 204, {})
        self.assertEqual(self.provider.calls[-1], "logout")
        self.assertFalse(self.call("GET", "/auth/csrf").json()["authenticated"])
        self.call("GET", "/me", 401, headers={"Cookie": COOKIE + "=" + token})
        self.db.execute("DELETE FROM lifesync_web.throttles")
        self.client = self.browser()
        self.call("POST", "/auth/login", 202, {"email": email})
        verified = self.call("POST", "/auth/verify", 200, {"code": self.provider.code})
        self.assertTrue(verified.json()["authenticated"])
        self.client.headers["X-CSRF-Token"] = verified.json()["csrf_token"]
        self.assertEqual(self.call("GET", "/me").json(), me)

    def test_workspace_token_cannot_follow_a_different_session(self):
        self.register()
        previous = self.client.headers["X-CSRF-Token"]
        self.client = self.browser()
        self.register()
        stale = {"X-CSRF-Token": previous}
        self.call("GET", "/me", 403, headers=stale)
        self.call("POST", "/tasks", 403, {"title": "Previous draft"}, key() | stale)
        self.assertEqual(self.call("GET", "/tasks").json(), [])
        self.call("POST", "/tasks", 422, {"title": "Invalid\x00title"}, key())

    def test_verification_bound_to_browser_and_limited(self):
        body = {"email": f"{uuid4()}@example.com", "zone": "UTC"}
        self.call("POST", "/auth/register", 202, body)
        self.call("POST", "/auth/register", 429, body)
        self.call(
            "POST",
            "/auth/verify",
            401,
            {"code": self.provider.code},
            client=self.browser(),
        )
        for _ in range(5):
            self.call("POST", "/auth/verify", 401, {"code": "000000"})
        self.call("POST", "/auth/verify", 429, {"code": self.provider.code})
        self.call("GET", "/me", 401)

    def test_refresh_rotation_and_mismatch(self):
        self.register()
        expire = "UPDATE lifesync_web.sessions SET access_until=now() WHERE user_id IS NOT NULL"
        self.db.execute(expire)
        self.call("GET", "/me")
        self.assertEqual(self.provider.calls[-2:], ["token", "user"])
        self.provider.mismatch = True
        self.db.execute(expire)
        self.call("GET", "/me", 401)
        self.call("GET", "/me", 401)

    def test_transport_limits_and_duplicate_headers(self):
        with TestClient(self.app, base_url="http://test.example") as insecure:
            response = insecure.get(PREFIX + "/auth/csrf")
            self.assertEqual(response.status_code, 400)
            self.assertNotIn("set-cookie", response.headers)
        path = PREFIX + "/auth/login"
        for name, value, status in (
            ("Origin", ORIGIN, 403),
            ("X-CSRF-Token", self.client.headers["X-CSRF-Token"], 403),
            ("Content-Type", "application/json", 415),
        ):
            headers = [(name, value), (name, value)]
            self.assertEqual(
                self.client.post(
                    path, json={"email": "test@example.com"}, headers=headers
                ).status_code,
                status,
            )
        for content in (
            b" " * (MAX_BODY_BYTES + 1),
            iter([b" " * MAX_BODY_BYTES, b"x"]),
        ):
            response = self.client.post(
                path, content=content, headers={"Content-Type": "application/json"}
            )
            self.assertEqual(response.status_code, 413)
            self.assertEqual(response.json()["code"], "too_large")
            self.assertIn("no-store", response.headers["Cache-Control"])
        self.assertFalse(self.provider.calls)

    def test_private_probes(self):
        for path, status in (("live", "alive"), ("ready", "ready")):
            response = self.client.get("/health/" + path)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"status": status})
            self.assertNotIn("set-cookie", response.headers)
        with patch(
            "apps.api.common.psycopg.connect",
            side_effect=psycopg.OperationalError("private"),
        ):
            self.assertEqual(self.client.get("/health/live").status_code, 200)
            failed = self.client.get("/health/ready")
            self.assertEqual(failed.status_code, 503)
            self.assertEqual(failed.json(), {"status": "unavailable"})
        self.assertFalse(self.provider.calls)

    def test_account(self):
        self.register()
        me = self.call("GET", "/me")
        self.call("PATCH", "/me", 200, {"display_name": "Sample"}, match(me))
        pref = self.call("GET", "/me/preferences")
        self.call("PUT", "/me/preferences", 422, {"zone": "Nowhere/Bad"}, match(pref))
        self.call(
            "PUT",
            "/me/preferences",
            200,
            {
                "zone": "Asia/Kolkata",
                "preferred_start": "09:00",
                "preferred_end": "12:00",
                "retention_days": 10,
            },
            match(pref),
        )
        self.assertEqual(
            self.call("GET", "/me/preferences").json()["zone"], "Asia/Kolkata"
        )

    def test_goal_roadmap_is_atomic_owner_scoped_and_retryable(self):
        self.register()
        today = datetime.now(UTC).date()
        step = {
            "title": "Test the release",
            "criterion": "All checks pass",
            "minutes": 30,
        }
        draft = {
            "title": "Deploy a web app",
            "starting_point": "Local app",
            "deadline": str(today + timedelta(days=7)),
            "weekly_minutes": 180,
            "source": "rules",
            "steps": [step, {**step, "title": "Verify public link"}],
        }
        for invalid in (
            {"steps": []},
            {"steps": [step] * 13},
            {"weekly_minutes": 0},
            {"deadline": str(today - timedelta(days=2))},
            {"user_id": str(uuid4())},
        ):
            self.call("POST", "/goals", 422, draft | invalid, key())
        self.assertEqual(self.call("GET", "/tasks").json(), [])
        headers = key()
        created = self.call("POST", "/goals", 201, draft, headers)
        goal = created.json()
        self.assertEqual(self.call("POST", "/goals", 201, draft, headers).json(), goal)
        self.call("POST", "/goals", 409, draft | {"title": "Changed"}, headers)
        path = "/goals/" + goal["id"]
        self.assertEqual(self.call("GET", "/goals").json(), [goal])
        tasks = self.call("GET", "/tasks").json()
        self.assertEqual(len(tasks), 2)
        self.assertEqual(self.call("GET", "/plans").json(), [])
        other = self.browser()
        self.register(other)
        self.assertEqual(self.call("GET", "/goals", client=other).json(), [])
        self.call("GET", path, 404, client=other)
        self.call("DELETE", path, 404, headers=match(created), client=other)
        task_path = "/tasks/" + goal["steps"][0]["task_id"]
        task = self.call("GET", task_path)
        self.assertEqual(task.json()["title"], step["title"])
        self.call("DELETE", task_path, 204, headers=match(task))
        self.call("DELETE", path, 412, headers=match(created))
        current = self.call("GET", path)
        self.assertIsNone(current.json()["steps"][0]["task_id"])
        self.call("DELETE", path, 204, headers=match(current))
        self.assertEqual(len(self.call("GET", "/tasks").json()), 1)
        self.assertEqual(self.call("GET", "/goals").json(), [])

    def test_tasks_retry_ownership_and_stale_edits(self):
        self.register()
        headers = key()
        task = self.call("POST", "/tasks", 201, {"title": "Read"}, headers)
        path = "/tasks/" + task.json()["id"]
        self.assertEqual(
            self.call("POST", "/tasks", 201, {"title": "Read"}, headers).json(),
            task.json(),
        )
        self.call("POST", "/tasks", 409, {"title": "Different"}, headers)
        self.call("PATCH", path, 428, {"priority": 3})
        updated = self.call("PATCH", path, 200, {"priority": 3}, match(task))
        self.call("PATCH", path, 412, {"priority": 1}, match(task))
        other = self.browser()
        self.register(other)
        self.call("GET", path, 404, client=other)
        self.call("DELETE", path, 404, headers=match(updated), client=other)
        self.assertEqual(self.call("GET", "/tasks", client=other).json(), [])
        self.call(
            "POST",
            "/sessions",
            404,
            {"task_id": task.json()["id"], "budget_minutes": 15},
            key(),
            other,
        )
        self.call("DELETE", path, 204, headers=match(updated))
        self.call("POST", "/tasks", 404, {"title": "Read"}, headers)

    def test_habits_daily_and_reports(self):
        self.register()
        today = datetime.now(UTC).date().isoformat()
        path = "/check-ins/" + today
        self.call("PUT", path, 422, {"energy": 6}, NEW)
        daily = self.call(
            "PUT",
            path,
            200,
            {"sleep_minutes": 430},
            NEW,
        )
        daily = self.call(
            "PATCH",
            path,
            200,
            {"mood": 3, "energy": 4, "activity_minutes": 0},
            match(daily),
        )
        self.assertEqual(daily.json()["sleep_minutes"], 430)
        self.call("PUT", path, 412, {"energy": 1}, NEW)
        habit = self.call(
            "POST", "/habits", 201, {"name": "Read", "started": today}, key()
        )
        log = "/habits/" + habit.json()["id"] + "/logs/" + today
        status = self.call("PUT", log, 200, {"status": "done"}, NEW)
        self.assertEqual(self.call("GET", log).json()["status"], "done")
        for path2 in ("/dashboard", "/insights?period=week", "/insights?period=month"):
            report = self.call("GET", path2).json()
            self.assertIsNone(report["totals"]["focus_minutes"])
            self.assertEqual(report["totals"]["habit_adherence"], 1)
            self.assertEqual(report["totals"]["mean_sleep_minutes"], 430)
            self.assertEqual(report["days"][-1]["energy"], 4)
        daily = self.call("PUT", path, 200, {"mood": 2}, match(daily))
        self.assertIsNone(daily.json()["sleep_minutes"])
        self.call("DELETE", path, 204, headers=match(daily))
        self.call("GET", path, 404)
        self.call("DELETE", log, 204, headers=match(status))

    def test_habit_activity_is_paged_owner_scoped_and_preserves_edit_tokens(self):
        self.register()
        today = datetime.now(UTC).date()
        day = today.isoformat()
        path = "/habit-activity/" + day
        ids = sorted(
            self.call(
                "POST",
                "/habits",
                201,
                {"name": "Read", "started": (today - timedelta(days=4)).isoformat()},
                key(),
            ).json()["id"]
            for _ in range(2)
        )
        for offset in (1, 2, 4):
            self.call(
                "PUT",
                f"/habits/{ids[0]}/logs/{today - timedelta(days=offset)}",
                200,
                {"status": "done"},
                NEW,
            )
        (first,) = self.call("GET", path + "?limit=1").json()
        self.assertEqual(first, {"id": ids[0], "log": None, "etag": None, "streak": 2})
        (last,) = self.call("GET", path + "?limit=1&after=" + ids[0]).json()
        self.assertEqual((last["id"], last["streak"]), (ids[1], 0))
        log = f"/habits/{ids[0]}/logs/{day}"
        saved = self.call("PUT", log, 200, {"status": "done"}, NEW)
        first = self.call("GET", path).json()[0]
        self.assertEqual(
            (first["log"], first["etag"], first["streak"]),
            (saved.json(), saved.headers["etag"], 3),
        )
        tag = {"If-Match": first["etag"]}
        self.call("PUT", log, 200, {"status": "missed"}, tag)
        self.call("DELETE", log, 412, headers=tag)
        self.assertEqual(self.call("GET", path).json()[0]["streak"], 0)
        other = self.browser()
        self.register(other)
        self.assertEqual(self.call("GET", path, client=other).json(), [])
        self.call("GET", path + "?limit=101", 422)
        self.call("GET", f"/habit-activity/{today + timedelta(days=1)}", 422)

    def test_sessions_and_predictions(self):
        self.register()
        self.call(
            "PUT",
            "/me/consent/ml",
            200,
            {"granted": True},
            match(self.call("GET", "/me")),
        )
        session = self.call("POST", "/sessions", 201, {"budget_minutes": 30}, key())
        path = "/sessions/" + session.json()["id"]
        self.call("POST", "/sessions", 409, {"budget_minutes": 15}, key())
        self.assertEqual(
            self.call("GET", path + "/forecast").json()["reason"],
            "insufficient_history",
        )
        for action in ["pause", "resume", "stop"]:
            session = self.call(
                "POST",
                path + "/actions",
                200,
                {"action": action},
                key() | match(session),
            )
        self.assertEqual(len(session.json()["timer"]), 2)
        review = self.call(
            "PUT", path + "/review", 200, {"intervals": []}, match(session)
        )
        self.assertEqual(
            self.call("GET", "/dashboard").json()["totals"]["focus_minutes"], 0
        )
        self.call(
            "PUT",
            path + "/review",
            200,
            {"intervals": session.json()["timer"]},
            match(review),
        )
        self.call(
            "PUT",
            "/me/consent/ml",
            200,
            {"granted": False},
            match(self.call("GET", "/me")),
        )
        self.assertEqual(
            self.call("GET", path + "/forecast").json()["reason"], "consent_disabled"
        )

    def test_remove_open_commitment_keeps_task(self):
        self.register()
        task = self.call("POST", "/tasks", 201, {"title": "Practice"}, key()).json()
        promise = self.call("POST", "/commitments", 201, {"task_id": task["id"]}, key())
        path = "/commitments/" + promise.json()["id"]
        self.call("DELETE", path, 204, headers=match(promise))
        self.call("GET", path, 404)
        self.assertEqual(self.call("GET", "/tasks/" + task["id"]).json(), task)
        self.assertEqual(self.call("GET", "/dashboard").json()["totals"]["live"], 0)

    def test_commitments(self):
        self.register()
        task = self.call("POST", "/tasks", 201, {"title": "Study"}, key())
        item = task.json()["id"]
        promise = self.call("POST", "/commitments", 201, {"task_id": item}, key())
        path = "/commitments/" + promise.json()["id"]
        self.assertIsNone(self.call("GET", path + "/forecast").json()["value"])
        self.call("PATCH", path, 409, {"outcome": "yes"}, match(promise))
        action = key() | match(task)
        for _ in range(2):
            self.call(
                "POST",
                "/tasks/" + item + "/events",
                200,
                {"action": "complete"},
                action,
            )
        stats = self.call("GET", "/dashboard").json()["totals"]
        self.assertEqual(
            (stats["live_completed"], stats["unresolved"], stats["follow_through"]),
            (1, 0, None),
        )

    def adaptive(self, enabled):
        self.call(
            "PUT",
            "/me/consent/ml",
            200,
            {"granted": True, "adaptive": enabled},
            match(self.call("GET", "/me")),
        )

    def test_ranking_obeys_current_adaptive_interval(self):
        owner = self.provider.users[self.register()]
        seed(self.db, owner)
        install(self.db, owner, "completion")
        # Keep the 25-minute slot on this commitment day even near UTC midnight.
        now = datetime.now(UTC)
        zone = "UTC" if now.hour < 20 else "Etc/GMT+10"
        self.call(
            "PUT",
            "/me/preferences",
            200,
            {"zone": zone, "preferred_start": "00:00", "preferred_end": "23:59"},
            match(self.call("GET", "/me/preferences")),
        )
        start = now.replace(second=0, microsecond=0) + timedelta(minutes=30)
        self.call(
            "POST",
            "/windows",
            201,
            {
                "kind": "available",
                "starts_at": start.isoformat(),
                "ends_at": (start + timedelta(minutes=25)).isoformat(),
            },
            key(),
        )

        def issue():
            task = self.call(
                "POST",
                "/tasks",
                201,
                {"title": "Synthetic", "priority": 3, "block_minutes": 25},
                key(),
            ).json()["id"]
            commit = self.call(
                "POST", "/commitments", 201, {"task_id": task}, key()
            ).json()
            forecast = self.call(
                "GET", "/commitments/" + commit["id"] + "/forecast"
            ).json()
            self.assertEqual(forecast["source"], "ml")
            return task, forecast["value"]

        def preview(ids, personalized=True):
            return self.call(
                "POST",
                "/plans/preview",
                200,
                {
                    "task_ids": ids,
                    "start": now.date().isoformat(),
                    "days": 1,
                    "personalized": personalized,
                },
            ).json()

        reason = "Earlier ML completion estimate informed task priority"
        old, _ = issue()
        neutral = preview([old])
        self.adaptive(True)
        current = preview([old])
        self.assertEqual(current["result"], neutral["result"])
        self.assertIn(
            "Fits before your commitment cutoff", current["suggestions"][0]["reasons"]
        )
        self.assertNotIn(reason, current["suggestions"][0]["reasons"])
        new, value = issue()
        self.assertGreater(round(40 * (1 - value)), 0)
        ranked = preview([old, new])
        plain = preview([old, new], False)
        self.assertEqual(ranked["suggestions"][0]["task_id"], new)
        self.assertIn(reason, ranked["suggestions"][0]["reasons"])
        self.assertNotIn(reason, plain["suggestions"][0]["reasons"])
        path = f"/recommendations?task_id={old}&task_id={new}"
        suggested = self.call("GET", path).json()["suggestions"][0]
        self.assertEqual(suggested["task_id"], new)
        self.assertEqual(suggested["reasons"], ranked["suggestions"][0]["reasons"])
        self.assertEqual(
            ranked["result"]["objective"] - plain["result"]["objective"],
            10 * round(40 * (1 - value)),
        )
        for enabled in (False, True):
            self.adaptive(enabled)
            again = preview([old, new])
            self.assertEqual(again["result"], plain["result"])
            self.assertNotIn(reason, again["suggestions"][0]["reasons"])
            self.assertNotIn(
                reason, self.call("GET", path).json()["suggestions"][0]["reasons"]
            )

    def test_personal_ml_lifecycle(self):
        owner = self.provider.users[self.register()]
        seed(self.db, owner)
        self.adaptive(True)
        task = self.call(
            "POST", "/tasks", 201, {"title": "Synthetic", "block_minutes": 25}, key()
        )
        item = task.json()["id"]
        install(self.db, owner, "completion")
        commitment = self.call(
            "POST", "/commitments", 201, {"task_id": item}, key()
        ).json()
        path = "/commitments/" + commitment["id"] + "/forecast"
        estimate = self.call("GET", path)
        forecast = estimate.json()
        self.assertEqual(forecast["source"], "ml")
        self.assertTrue(0 < forecast["value"] < 1)
        self.assertEqual(forecast["version"], "synthetic-v1")
        self.assertGreater(forecast["support_count"], 0)
        self.assertTrue(forecast["factors"])
        self.assertNotIn("parameters", estimate.text)
        self.assertIsNone(forecast["outcome"])
        with fixture_owner(self.db, owner):
            risk = self.db.execute(
                "SELECT probability FROM lifesync_web.commitment_risks() WHERE task_id=%s",
                (item,),
            ).fetchone()
            self.assertEqual(risk[0], forecast["value"])
        self.call("PUT", path + "/feedback", 422, {"rating": "yes"}, match(estimate))
        vote = {"rating": "helpful"}
        self.call("PUT", path + "/feedback", 428, vote)
        voted = self.call("PUT", path + "/feedback", 200, vote, match(estimate))
        self.assertEqual(voted.json()["rating"], "helpful")
        self.call("PUT", path + "/feedback", 412, vote, match(estimate))
        self.call("PUT", path + "/feedback", 200, {"rating": None}, match(voted))
        other = self.browser()
        self.register(other)
        self.call("GET", path, 404, client=other)
        self.call("PUT", path + "/feedback", 404, vote, match(estimate), other)
        self.call(
            "POST",
            "/tasks/" + item + "/events",
            200,
            {"action": "complete"},
            match(task) | key(),
        )
        # A live completion cannot change the decision or resolve the label before midnight.
        self.assertEqual(self.call("GET", path).json(), forecast)
        with fixture_owner(self.db, owner):
            self.assertIsNone(
                self.db.execute(
                    "SELECT * FROM lifesync_web.commitment_risks() WHERE task_id=%s",
                    (item,),
                ).fetchone()
            )
            self.assertIsNone(
                self.db.execute(
                    "SELECT * FROM lifesync_web.personal_input(%s,'completion')",
                    (commitment["id"],),
                ).fetchone()
            )
            self.assertEqual(
                self.db.execute("SELECT count(*) FROM estimates").fetchone()[0], 1
            )

        def session(minutes, reason):
            headers = key()
            body = {"task_id": item, "budget_minutes": minutes}
            start = self.call("POST", "/sessions", 201, body, headers)
            self.assertEqual(
                start.json(), self.call("POST", "/sessions", 201, body, headers).json()
            )
            url = "/sessions/" + start.json()["id"]
            issued = self.call("GET", url + "/forecast")
            value = issued.json()
            self.assertEqual(value["reason"], reason)
            self.assertIsNone(value["observed_at"])
            if reason:
                self.assertIsNone(value["value"])
                self.assertEqual(value["source"], "rules")
                self.assertTrue(value["guidance"])
                self.call("PUT", url + "/forecast/feedback", 409, vote, match(issued))
            else:
                self.assertTrue(0 < value["value"] <= minutes)
            self.call("PUT", url + "/review", 200, {"intervals": []}, match(start))
            after = self.call("GET", url + "/forecast").json()
            self.assertEqual(after["outcome"], 0)
            self.assertEqual(after["value"], value["value"])
            self.assertEqual(after["issued_at"], value["issued_at"])
            return url + "/forecast"

        session(25, "no_validated_model")
        install(self.db, owner, "focus", broken=True)
        session(25, "invalid_model")
        install(self.db, owner, "focus", "synthetic-v2")
        session(60, "low_confidence")
        url = session(25, None)
        stored = self.call("GET", url).json()
        self.assertEqual(stored["version"], "synthetic-v2")
        report = self.call("GET", "/insights/patterns?period=week").json()
        self.assertEqual(sum(h["reviewed"] for h in report["hours"]), 4)
        self.assertEqual(sum(h["planned"] for h in report["hours"]), 135)
        self.assertTrue(all(h["share"] == 0 for h in report["hours"]))
        completion, focus = report["versions"]
        self.assertIsNone(completion["loss"])
        self.assertEqual((focus["issued"], focus["observed"]), (1, 1))
        self.assertAlmostEqual(focus["loss"], stored["value"])
        with patch(
            "apps.api.repository.Repository.issue",
            side_effect=psycopg.DataError("synthetic"),
        ):
            session(25, "inference_failed")
        install(self.db, owner, "focus", "synthetic-v3")
        self.assertIsNone(self.call("GET", url).json()["value"])
        with fixture_owner(self.db, owner):
            self.db.execute(
                "SELECT activate_personal(id) FROM model_versions WHERE revision='synthetic-v2'"
            )
        self.assertEqual(self.call("GET", url).json(), stored)
        self.call(
            "PUT",
            "/me/consent/ml",
            200,
            {"granted": False},
            match(self.call("GET", "/me")),
        )
        self.assertEqual(self.call("GET", path).json()["reason"], "consent_disabled")
        self.assertFalse(
            self.call("GET", "/insights/patterns?period=month").json()["versions"]
        )
        with fixture_owner(self.db, owner):
            self.assertEqual(
                self.db.execute("SELECT count(*) FROM estimates").fetchone()[0], 0
            )
            self.assertEqual(
                self.db.execute("SELECT count(*) FROM model_versions").fetchone()[0], 0
            )

    def test_issued_estimate_and_withdrawal(self):
        # Disposable fixture only. Stand in for a future approved issuer and
        # verify the read boundary, including a legitimate numeric zero.
        email = self.register()
        self.call(
            "PUT",
            "/me/consent/ml",
            200,
            {"granted": True},
            match(self.call("GET", "/me")),
        )
        with self.db.transaction():
            self.db.execute("SET LOCAL ROLE ls_owner")
            self.db.execute("SET LOCAL search_path=pg_catalog,lifesync,pg_temp")
            self.db.execute(
                "SELECT set_config('lifesync.subject',%s,true)",
                (self.provider.users[email],),
            )
            self.db.execute("""INSERT INTO model_versions(target,data_epoch,trained_through,revision,
                active,expires_at,parameters,metrics) VALUES ('focus',1,clock_timestamp(),'fixture-only',
                true,now()+interval '1 day','{}','{}')""")
            item = self.db.execute("SELECT start_focus(15)").fetchone()[0]
            self.db.execute(
                """INSERT INTO estimates(prediction_id,model_id,target,data_epoch,value)
                SELECT p.id,m.id,p.target,p.data_epoch,0 FROM predictions p JOIN model_versions m
                USING(user_id,target,data_epoch) WHERE p.session_id=%s""",
                (item,),
            )
        path = f"/sessions/{item}/forecast"
        result = self.call("GET", path).json()
        self.assertEqual(
            (result["status"], result["version"], result["value"]),
            ("available", "fixture-only", 0),
        )
        self.call(
            "PUT",
            "/me/consent/ml",
            200,
            {"granted": False},
            match(self.call("GET", "/me")),
        )
        self.assertIsNone(self.call("GET", path).json()["value"])

    def test_expiry_and_encrypted_storage(self):
        email = self.register()
        owner = self.provider.users[email]
        digest, sealed = self.db.execute(
            "SELECT digest,sealed FROM lifesync_web.sessions WHERE user_id=%s", (owner,)
        ).fetchone()
        self.assertNotEqual(digest, self.client.cookies[COOKIE])
        for token in (*self.provider.access, *self.provider.refresh):
            self.assertNotIn(token.encode(), sealed)
        self.db.execute(
            "UPDATE lifesync_web.sessions SET idle_until=now() WHERE user_id=%s",
            (owner,),
        )
        self.call("GET", "/me", 401)
        self.browser()
        self.assertEqual(
            self.db.execute(
                "SELECT count(*) FROM lifesync_web.sessions WHERE user_id=%s", (owner,)
            ).fetchone()[0],
            0,
        )

    def test_plan_history_is_personal_and_revocable(self):
        owner = self.provider.users[self.register()]
        self.call(
            "PUT",
            "/me/preferences",
            200,
            {"zone": "UTC", "preferred_start": "08:00", "preferred_end": "12:00"},
            match(self.call("GET", "/me/preferences")),
        )
        with fixture_owner(self.db, owner):
            self.db.execute("""INSERT INTO consent_events(granted,policy_version,recorded_at)
                VALUES(true,'adaptive-v2',current_date-30)""")
            self.db.execute("""DO $fixture$
                DECLARE t timestamptz; sid uuid; spans tstzmultirange;
                BEGIN
                FOR i IN 1..26 LOOP
                    t := current_date-i+CASE WHEN i%2=0 THEN time '10:00' ELSE time '08:00' END;
                    spans := tstzmultirange(tstzrange(t,t+interval '30 minutes'));
                    INSERT INTO focus_sessions(zone,started_at,budget_minutes,cutoff_at,stopped_at,timer,confirmed,reviewed_at)
                        VALUES('UTC',t,30,t+interval '30 minutes',t+interval '30 minutes',spans,
                        CASE WHEN i%2=0 THEN spans ELSE '{}'::tstzmultirange END,t+interval '31 minutes')
                        RETURNING id INTO sid;
                    PERFORM snapshot('focus',sid,NULL,t,t+interval '30 minutes','UTC',30);
                END LOOP;
                END $fixture$""")
        task = self.call(
            "POST",
            "/tasks",
            201,
            {"title": "Review", "difficulty": 3, "block_minutes": 30},
            key(),
        ).json()
        day = (datetime.now(UTC).date() + timedelta(days=1)).isoformat()
        self.call(
            "POST",
            "/windows",
            201,
            {
                "kind": "available",
                "starts_at": day + "T08:00:00Z",
                "ends_at": day + "T12:00:00Z",
            },
            key(),
        )
        selection = {"task_ids": [task["id"]], "start": day, "days": 1}

        def preview():
            return self.call("POST", "/plans/preview", 200, selection).json()

        result = preview()
        self.assertEqual(result["suggestions"][0]["starts_at"], day + "T10:00:00Z")
        neutral = self.call(
            "POST", "/plans/preview", 200, {**selection, "personalized": False}
        ).json()
        self.assertEqual(neutral["suggestions"][0]["starts_at"], day + "T08:00:00Z")
        report = self.call("GET", "/insights/learning").json()
        self.assertEqual(
            [e["bucket"] for e in report["evidence"] if e["enabled"]], [10]
        )
        self.call(
            "PUT",
            "/me/consent/ml",
            200,
            {"granted": False},
            match(self.call("GET", "/me")),
        )
        self.call(
            "POST",
            "/plans/decisions",
            412,
            {"proof": result["proof"], "selected": result["proof"]["original"]},
            key(),
        )
        self.assertEqual(preview()["suggestions"][0]["starts_at"], day + "T08:00:00Z")

    def test_plan_review(self):
        self.register()
        self.call(
            "PUT",
            "/me/consent/ml",
            200,
            {"granted": True, "adaptive": True},
            match(self.call("GET", "/me")),
        )
        tomorrow = (datetime.now(UTC) + timedelta(days=1)).replace(
            hour=10, minute=0, second=0, microsecond=0
        )

        def at(minutes):
            return (tomorrow + timedelta(minutes=minutes)).isoformat()

        tasks = [
            self.call(
                "POST",
                "/tasks",
                201,
                {"title": title, "block_minutes": 30, "difficulty": 3},
                key(),
            ).json()["id"]
            for title in ["Review", "Unexpected"]
        ]
        selection = {"task_ids": tasks, "days": 7, "start": tomorrow.date().isoformat()}

        def preview():
            return self.call("POST", "/plans/preview", 200, selection).json()

        self.call(
            "POST",
            "/windows",
            201,
            {"kind": "available", "starts_at": at(0), "ends_at": at(120)},
            key(),
        )
        offer = preview()
        self.assertEqual(offer["result"]["scheduled"], 2)
        self.assertEqual(self.call("GET", "/plans").json(), [])
        proof = offer["proof"]
        path = "/plans/decisions"
        self.assertFalse(proof["adjusted"])
        self.call(
            "POST",
            path,
            412,
            {"proof": {**proof, "adjusted": True}, "selected": []},
            key(),
        )
        review = {
            "proof": proof,
            "selected": [
                {"task_id": tid, "starts_at": at(i * 30)} for i, tid in enumerate(tasks)
            ],
        }
        self.call("POST", path, 422, review, key())  # missing break
        self.assertFalse(self.call("GET", "/plans").json())
        review["selected"] = [{"task_id": tasks[0], "starts_at": at(75)}]
        self.call(
            "POST",
            path,
            412,
            {**review, "proof": {**proof, "signature": "0" * 64}},
            key(),
        )
        retry = key()
        self.call("POST", path, 204, review, retry)
        self.call("POST", path, 204, review, retry)
        self.call("POST", path, 409, {**review, "selected": []}, retry)
        self.call("POST", path, 412, review, key())
        (saved,) = self.call("GET", "/plans").json()
        self.assertEqual(saved["response"], "edited")
        self.assertEqual(
            datetime.fromisoformat(saved["starts_at"]), tomorrow + timedelta(minutes=75)
        )
        item = "/plans/" + saved["id"]
        other = self.browser()
        self.register(other)
        self.assertEqual(self.call("GET", "/plans", client=other).json(), [])
        self.call("GET", item, 404, client=other)
        self.call("POST", path, 404, review, key(), client=other)
        next_offer = preview()
        self.assertEqual(
            next_offer["unplaced"], [{"task_id": tasks[0], "reason": "already_saved"}]
        )
        self.call(
            "POST", path, 204, {"proof": next_offer["proof"], "selected": []}, key()
        )
        self.assertEqual(self.call("GET", "/plans").json(), [saved])
        old = self.call("GET", item)
        rated = self.call(
            "PUT", item + "/feedback", 200, {"rating": "helpful"}, match(old)
        )
        self.assertEqual(rated.json()["rating"], "helpful")
        self.call("PUT", item + "/feedback", 412, {"rating": None}, match(old))
        old = self.call("GET", item)
        self.call(
            "POST",
            "/windows",
            201,
            {"kind": "busy", "starts_at": at(80), "ends_at": at(90)},
            key(),
        )
        changed = self.call("GET", item)
        self.assertTrue(changed.json()["conflict"])
        self.call("DELETE", item, 412, headers=match(old))
        self.call("DELETE", item, 204, headers=match(changed))
        reviews = self.call("GET", "/insights/learning").json()["reviews"]
        self.assertEqual(
            (
                reviews["edited"],
                reviews["dismissed"],
                reviews["released"],
                reviews["helpful"],
            ),
            (1, 2, 1, 1),
        )
        self.assertFalse(self.call("GET", "/plans").json())
        self.call("POST", path, 412, review, key())  # calendar changed
        final = preview()["proof"]
        self.call(
            "POST", path, 204, {"proof": final, "selected": final["original"]}, key()
        )
        self.assertEqual(self.call("GET", "/plans").json()[0]["response"], "accepted")
        before = self.call("GET", "/insights/learning").json()["reviews"]
        self.assertGreater(before["accepted"], 0)
        extra = self.call("POST", "/tasks", 201, {"title": "Unrelated"}, key())
        self.call("DELETE", "/tasks/" + extra.json()["id"], 204, headers=match(extra))
        self.assertEqual(
            self.call("GET", "/insights/learning").json()["reviews"], before
        )
        self.adaptive(False)
        self.assertIsNone(self.call("GET", "/insights/learning").json()["reviews"])
        self.adaptive(True)
        self.assertFalse(
            any(self.call("GET", "/insights/learning").json()["reviews"].values())
        )
        self.call(
            "POST",
            "/me/history/reset",
            200,
            {"confirmation": "RESET"},
            match(self.call("GET", "/me")),
        )
        self.adaptive(True)
        self.assertFalse(
            any(self.call("GET", "/insights/learning").json()["reviews"].values())
        )

    def test_private_weekly_candidate_and_rollback(self):
        owner = self.provider.users[self.register()]
        seed(self.db, owner)
        self.adaptive(
            True
        )  # Training predates this switch, but forecast consent is continuous.
        when = datetime.now(UTC) - timedelta(days=43)

        def stage():
            return weekly(self.db, owner, "completion", POLICY, 10, 8, 90, now=when)

        self.db.execute("SET ROLE ls_trainer")
        try:
            job = stage()
            self.assertEqual(job["status"], "pending_review", job)
            self.assertLess(job["evaluation"]["model"], job["evaluation"]["midpoint"])
            self.assertIn("calibrated_diagnostic", job["evaluation"])
            evidence = job["evaluation"]
            self.assertEqual(
                evidence["coverage"], evidence["eligible"] / evidence["total"]
            )
            self.assertEqual(stage()["status"], "already_staged")
        finally:
            self.db.execute("RESET ROLE")
        with fixture_owner(self.db, owner):
            self.assertFalse(
                self.db.execute("SELECT active FROM model_versions").fetchone()[0]
            )
        install(self.db, owner, "completion", "first")
        install(self.db, owner, "completion", "second")
        self.adaptive(False)
        with self.assertRaises(ValueError):
            rollback(self.db, owner, "completion", "second", "unknown")
        self.assertEqual(
            rollback(self.db, owner, "completion", "second", "first")["status"],
            "rolled_back",
        )
        self.adaptive(True)
        self.assertEqual(
            rollback(self.db, owner, "completion", "first", "second")["status"],
            "rolled_back",
        )
        self.assertEqual(
            rollback(self.db, owner, "completion", "second")["status"], "rules"
        )
        with fixture_owner(self.db, owner):
            self.db.execute("SELECT consent(false,'adaptive-v2')")
            self.assertIsNone(self.db.execute("SELECT forecast_since()").fetchone()[0])
            self.db.execute("SELECT consent(true,'personal-v1')")
            self.assertGreater(
                self.db.execute("SELECT forecast_since()").fetchone()[0], when
            )
        with self.assertRaises(ValueError):
            rollback(self.db, owner, "completion", "second", "first")
        self.assertEqual(stage()["status"], "no_new_labels")

    def test_learning_associations_and_reset_preserve_definitions(self):
        owner = self.provider.users[self.register()]
        with fixture_owner(self.db, owner):
            self.db.execute("""INSERT INTO consent_events(granted,policy_version,recorded_at)
                VALUES(true,'adaptive-v2',current_date-10)""")
            self.db.execute("""DO $fixture$
                DECLARE habit uuid; task uuid; t timestamptz; spans tstzmultirange;
                BEGIN
                INSERT INTO habits(name,started) VALUES('Walk',current_date-8) RETURNING id INTO habit;
                INSERT INTO tasks(title,created_at) VALUES('Read',current_date-8) RETURNING id INTO task;
                FOR i IN 1..4 LOOP
                    t:=current_date-(5-i)+time '10:00';
                    INSERT INTO habit_logs(habit_id,local_date,status,zone)
                      VALUES(habit,t::date,CASE WHEN i<=2 THEN 'done' ELSE 'missed' END,'UTC');
                    INSERT INTO commitments(task_id,committed_at,zone) VALUES(task,t,'UTC');
                    INSERT INTO task_events(task_id,kind,effective_at,recorded_at)
                      VALUES(task,CASE WHEN i<=2 THEN 'complete' ELSE 'defer' END,t+interval '1 hour',t+interval '1 hour');
                    spans:=tstzmultirange(tstzrange(t,t+interval '15 minutes'));
                    INSERT INTO focus_sessions(task_id,zone,started_at,budget_minutes,cutoff_at,stopped_at,timer,confirmed,reviewed_at)
                      VALUES(CASE WHEN i<=2 THEN task END,'UTC',t,15,t+interval '15 minutes',t+interval '15 minutes',
                      spans,CASE WHEN i<=2 THEN spans ELSE '{}'::tstzmultirange END,t+interval '16 minutes');
                END LOOP;
                END $fixture$""")
        report = self.call("GET", "/insights/learning").json()
        task_id = self.call("GET", "/tasks").json()[0]["id"]
        habit_id = self.call("GET", "/habits").json()[0]["id"]
        self.assertEqual(
            report["deferred"], [{"id": task_id, "title": "Read", "days": 2}]
        )
        self.assertEqual(report["habits"][0]["id"], habit_id)
        self.assertEqual(
            report["habit_prompt"],
            {"id": habit_id, "name": "Walk", "done": 2, "missed": 2},
        )
        with fixture_owner(self.db, owner):
            self.db.execute(
                """INSERT INTO habit_logs(habit_id,local_date,status,zone)
                   VALUES(%s,current_date,'skipped','UTC')""",
                (habit_id,),
            )
        self.assertIsNone(self.call("GET", "/insights/learning").json()["habit_prompt"])
        for pair in [report["habits"][0], report["focus"]]:
            self.assertEqual(
                (pair["first"], pair["second"], pair["n_first"], pair["n_second"]),
                (1, 0, 2, 2),
            )
        self.call(
            "POST",
            "/me/history/reset",
            200,
            {"confirmation": "RESET"},
            match(self.call("GET", "/me")),
        )
        self.assertEqual(self.call("GET", "/tasks").json()[0]["state"], "deferred")
        self.assertEqual(len(self.call("GET", "/habits").json()), 1)
        self.assertEqual(self.call("GET", "/commitments").json(), [])
        self.assertEqual(self.call("GET", "/sessions").json(), [])

    def test_explicit_history_reset(self):
        self.register()
        path = "/me/history/reset"
        original = self.call("GET", "/me")
        self.assertFalse(self.call("GET", "/insights/learning").json()["adaptive"])
        self.assertIsNone(self.call("GET", "/insights/learning").json()["habit_prompt"])
        consent = self.call(
            "PUT",
            "/me/consent/ml",
            200,
            {"granted": True, "adaptive": True},
            match(original),
        )
        task = self.call("POST", "/tasks", 201, {"title": "Keep me"}, key())
        self.call(
            "POST",
            "/tasks/" + task.json()["id"] + "/events",
            200,
            {"action": "complete"},
            match(task) | key(),
        )
        active = self.call("POST", "/sessions", 201, {"budget_minutes": 20}, key())
        body = {"confirmation": "RESET"}
        self.call("POST", path, 422, {}, match(consent))
        self.call("POST", path, 412, body, match(original))
        self.call("POST", path, 409, body, match(consent))
        self.call(
            "PUT",
            "/sessions/" + active.json()["id"] + "/review",
            200,
            {"intervals": []},
            match(active),
        )
        after = self.call("POST", path, 200, body, match(consent))
        self.assertFalse(after.json()["ml_consent"])
        self.assertEqual(self.call("GET", "/sessions").json(), [])
        self.assertEqual(self.call("GET", "/tasks").json()[0]["state"], "completed")
        self.call("POST", path, 412, body, match(consent))
        self.assertFalse(self.call("GET", "/insights/learning").json()["adaptive"])

    def test_coach_is_private_and_drafts_do_not_save(self):
        self.register()
        self.call("POST", "/coach", 422, {"message": "Hello", "mode": "save"})
        self.call("POST", "/coach", 422, {"message": "Why?", "context": "x" * 1001})
        self.call("POST", "/coach", 422, {"message": "  "})
        self.call("POST", "/coach", 422, {"message": "a" * 2001})
        with patch.dict("os.environ", {"LIFESYNC_LOCAL_COACH": "0"}):
            response = self.call(
                "POST", "/coach", 200, {"message": "Study for an exam"}
            )
            self.assertEqual(response.json()["source"], "unavailable")
        self.assertEqual(self.call("GET", "/goals").json(), [])

    def test_cloud_is_opt_in_and_limited_across_requests(self):
        query = {
            "message": "Help me rehearse",
            "mode": "ask",
            "cloud_consent": True,
            "context": "Private prior turn",
        }
        self.call("POST", "/coach", 401, query)
        self.register()
        env = {
            "LIFESYNC_CF_ACCOUNT": "a" * 32,
            "LIFESYNC_CF_TOKEN": "fixture",
            "LIFESYNC_CLOUD_FREE_CONFIRMED": "1",
            "LIFESYNC_LOCAL_COACH": "0",
        }
        with (
            patch.dict("os.environ", env),
            patch("apps.api.cloud_coach.httpx.Client.post") as send,
        ):
            send.return_value.json.return_value = {
                "choices": [
                    {"finish_reason": "stop", "message": {"content": "Rehearse aloud."}}
                ]
            }
            self.assertTrue(self.call("GET", "/me").json()["cloud_coach"])
            self.call("POST", "/coach", 422, query | {"cloud_consent": "true"})
            self.call("POST", "/coach", 200, query | {"cloud_consent": False})
            send.assert_not_called()
            for _ in range(10):
                self.assertEqual(
                    self.call("POST", "/coach", 200, query).json()["source"], "cloud_ai"
                )
            self.assertNotIn("Private prior turn", str(send.call_args.kwargs))
            self.assertEqual(
                self.call("POST", "/coach", 200, query).json()["source"], "unavailable"
            )
            self.assertEqual(send.call_count, 10)
            # Another user still has quota. Shared cap denial rolls back their reservation.
            other = self.browser()
            self.register(other)
            self.assertEqual(
                self.call("POST", "/coach", 200, query, client=other).json()["source"],
                "cloud_ai",
            )
            self.db.execute("UPDATE lifesync_web.throttles SET hits=100 WHERE hits=11")
            self.assertEqual(
                self.call("POST", "/coach", 200, query, client=other).json()["source"],
                "unavailable",
            )
            self.assertEqual(send.call_count, 11)
            self.db.execute("UPDATE lifesync_web.throttles SET expires=now()")
            self.assertEqual(
                self.call("POST", "/coach", 200, query).json()["source"], "cloud_ai"
            )

    def test_cloud_plan_keeps_origin_after_review(self):
        self.register()
        draft = {
            "title": "Rehearse a talk",
            "weekly_minutes": 60,
            "source": "cloud_ai",
            "deadline": str(datetime.now(UTC).date() + timedelta(days=7)),
            "steps": [
                {
                    "title": "Time the talk",
                    "criterion": "Record the duration",
                    "minutes": 10,
                }
            ],
        }
        self.call("POST", "/goals", 201, draft, key())
        self.assertEqual(self.call("GET", "/goals").json()[0]["source"], "cloud_ai")

    def test_planify_question_is_text_only(self):
        self.register()
        with (
            patch.dict("os.environ", {"LIFESYNC_LOCAL_COACH": "1"}),
            patch("apps.api.coach.httpx.Client.post") as send,
        ):
            send.return_value.json.return_value = {
                "choices": [{"message": {"content": "Try one example."}}]
            }
            query = {
                "message": "How do I start?",
                "mode": "ask",
                "context": "Practice joins",
            }
            reply = self.call("POST", "/coach", 200, query).json()
            self.assertEqual(reply["answer"], "Try one example.")
            self.assertIsNone(reply["outline"])
            payload = send.call_args.kwargs["json"]
            self.assertNotIn("response_format", payload)
            self.assertIn("Practice joins", payload["messages"][1]["content"])
            send.return_value.json.return_value = {"choices": []}
            self.assertEqual(
                self.call("POST", "/coach", 200, query).json()["source"], "unavailable"
            )
        self.assertEqual(self.call("GET", "/tasks").json(), [])

    def test_study_context_is_explicit_stateless_and_separate_from_personal_models(
        self,
    ):
        self.register()
        query = {
            "message": "Make a revision plan",
            "study_history": {"kind": "ratings", "ratings": [0, 1, 0]},
        }
        self.call(
            "POST",
            "/coach",
            422,
            {**query, "study_history": {"kind": "ratings", "ratings": [0, 5]}},
        )
        self.call(
            "POST",
            "/coach",
            422,
            {
                **query,
                "study_history": {
                    "kind": "ratings",
                    "ratings": [2],
                    "user_id": "other",
                },
            },
        )
        with (
            patch.dict(
                "os.environ",
                {"LIFESYNC_STUDY_MODELS": "1", "LIFESYNC_LOCAL_COACH": "1"},
            ),
            patch("apps.api.coach.httpx.Client.post") as post,
        ):
            profile = self.call("GET", "/me").json()
            self.assertTrue(profile["study_models"])
            self.assertFalse(profile["ml_consent"])
            post.return_value.json.return_value = {
                "choices": [{"message": {"content": "Try an example."}}]
            }
            result = self.call("POST", "/coach", 200, {**query, "mode": "ask"}).json()
            comparison = result["comparison"]
            self.assertEqual(comparison["version"], "study-v1")
            messages = post.call_args.kwargs["json"]["messages"]
            self.assertIn(comparison["tip"], messages[0]["content"])
            self.assertEqual(messages[1], {"role": "user", "content": query["message"]})
            self.assertNotIn("ratings", json.dumps(messages))
            self.assertNotIn(profile["user_id"], json.dumps(messages))
            self.assertIsNone(
                self.call(
                    "POST", "/coach", 200, {"mode": "ask", "message": "Next"}
                ).json()["comparison"]
            )
            self.assertNotIn(
                comparison["tip"],
                post.call_args.kwargs["json"]["messages"][0]["content"],
            )
            self.assertEqual(self.call("GET", "/tasks").json(), [])

    def test_recommendation(self):
        self.register()
        task = self.call(
            "POST", "/tasks", 201, {"title": "Test", "block_minutes": 5}, key()
        )
        path = "/recommendations?task_id=" + task.json()["id"]
        self.assertEqual(
            self.call("GET", path).json()["unplaced"][0]["reason"], "no_availability"
        )
        now = datetime.now(UTC)
        pref = self.call("GET", "/me/preferences")
        zone = "Asia/Kolkata" if now.hour >= 22 else "UTC"
        self.call("PUT", "/me/preferences", 200, {"zone": zone}, match(pref))
        for kind, minutes in [("available", 60), ("busy", 20)]:
            end = (now + timedelta(minutes=minutes)).isoformat()
            self.call(
                "POST",
                "/windows",
                201,
                {"kind": kind, "starts_at": now.isoformat(), "ends_at": end},
                key(),
            )
        result = self.call("GET", path).json()["suggestions"]
        delay = datetime.fromisoformat(result[0]["starts_at"]) - datetime.fromisoformat(
            end
        )
        self.assertTrue(timedelta(0) <= delay < timedelta(minutes=1))

    def test_documentation_redaction_and_outage(self):
        spec = self.client.get("/openapi.json").json()
        self.assertIn(PREFIX + "/dashboard", spec["paths"])
        self.assertIn("security", spec["paths"][PREFIX + "/tasks"]["post"])
        self.register()
        with self.assertLogs("lifesync", level="INFO") as captured:
            error = self.call(
                "POST",
                "/tasks",
                422,
                {"title": "private sample", "user_id": str(uuid4())},
                key(),
            )
        self.assertNotIn("private sample", error.text + str(captured.output))
        self.provider.outage = True
        self.call(
            "POST",
            "/auth/register",
            503,
            {"email": f"{uuid4()}@example.com", "zone": "UTC"},
            client=self.browser(),
        )
