"""Opaque server sessions and browser-bound sign-in challenges."""

import base64
import hashlib
import hmac
import json
import logging
import secrets
from datetime import UTC, datetime

from cryptography.fernet import Fernet, InvalidToken

from db.database import owner_transaction

from .common import Failure

COOKIE = "__Host-lifesync"


def unauthorized():
    return Failure(401, "session_required", "Sign in required")


class SessionStore:
    def __init__(self, db):
        self.db = db

    def bind(self, raw):
        digest = hashlib.sha256(raw.encode()).hexdigest()
        self.db.execute("SELECT set_config('lifesync.browser',%s,true)", (digest,))
        return digest

    def lookup(self, raw):
        if not raw:
            return None
        digest = self.bind(raw)
        return self.db.execute(
            """SELECT * FROM lifesync_web.sessions WHERE digest=%s
            AND least(idle_until,expires)>clock_timestamp() FOR UPDATE""",
            (digest,),
        ).fetchone()

    def issue(self, subject=None, sealed=None, ttl=None):
        raw = secrets.token_urlsafe(32)
        csrf = secrets.token_urlsafe(32)
        self.db.execute(
            """INSERT INTO lifesync_web.sessions
            (digest,csrf,user_id,sealed,access_until,idle_until,expires)
            VALUES(%s,%s,%s,%s,now()+make_interval(secs=>%s),now()+interval '30 minutes',
               now()+make_interval(mins=>%s))""",
            (self.bind(raw), csrf, subject, sealed, ttl, 720 if subject else 10),
        )
        return raw, csrf, subject is not None

    def remove(self):
        self.db.execute(
            "DELETE FROM lifesync_web.sessions WHERE digest=current_setting('lifesync.browser')"
        )

    def limit(self, bucket, maximum, seconds):
        row = self.db.execute(
            """INSERT INTO lifesync_web.throttles VALUES(%s,1,now()+make_interval(secs=>%s))
            ON CONFLICT(bucket) DO UPDATE SET
              hits=CASE WHEN throttles.expires<=now() THEN 1 ELSE throttles.hits+1 END,
              expires=CASE WHEN throttles.expires<=now() THEN excluded.expires ELSE throttles.expires END
            RETURNING hits""",
            (bucket, seconds),
        ).fetchone()
        if row["hits"] > maximum:
            raise Failure(429, "rate_limit", "Please wait before trying again")


class Auth:
    def __init__(self, db, settings, provider, raw, csrf, client):
        self.store = SessionStore(db)
        self.db = db
        self.provider = provider
        self.raw = raw
        self.csrf = csrf
        self.client = client
        self.oauth_only = settings.oauth_only
        self.key = settings.session_key.encode()
        self.cipher = Fernet(self.key)

    def digest(self, value):
        return hmac.new(self.key, value.encode(), "sha256").hexdigest()

    def reserve_cloud(self, subject) -> bool:
        """Count attempts across processes. Release both locks before HTTP."""
        try:
            with self.db.transaction():
                day = self.db.execute(
                    "SELECT (now() AT TIME ZONE 'UTC')::date AS day"
                ).fetchone()["day"]
                # A fresh bucket every UTC day. Existing expiry cleanup removes old ones.
                self.store.limit(self.digest(f"cloud:{day}:{subject}"), 10, 86400)
                self.store.limit(self.digest(f"cloud:{day}:all"), 100, 86400)
        except Failure as error:
            if error.code != "rate_limit":
                raise
            # The transaction rolls back both counters on denial.
            return False
        return True

    def seal(self, data):
        return self.cipher.encrypt(json.dumps(data).encode())

    def read(self, blob):
        try:
            return json.loads(self.cipher.decrypt(blob))
        except InvalidToken:
            raise unauthorized() from None

    def checked(self, authenticated):
        row = self.store.lookup(self.raw)
        if not row or bool(row["user_id"]) != authenticated:
            raise unauthorized()
        if self.csrf is not None and not hmac.compare_digest(
            self.csrf.encode(), row["csrf"].encode()
        ):
            raise Failure(403, "csrf", "Invalid request token")
        return row

    def bootstrap(self):
        with self.db.transaction():
            row = self.store.lookup(self.raw)
            if row:
                return self.raw, row["csrf"], row["user_id"] is not None
            self.store.limit(self.digest("browser:" + self.client), 60, 60)
            self.db.execute("SELECT lifesync_web.sweep()")
            return self.store.issue()

    def check_zone(self, zone):
        if not self.db.execute("SELECT valid_zone(%s) AS valid", (zone,)).fetchone()[
            "valid"
        ]:
            raise Failure(422, "invalid_zone", "Unknown time zone")

    def oauth_start(self, zone, provider):
        if not self.oauth_only:
            raise Failure(404, "disabled", "Social sign-in unavailable")
        verifier = secrets.token_urlsafe(48)
        digest = hashlib.sha256(verifier.encode("ascii")).digest()
        with self.db.transaction():
            row = self.checked(False)
            self.check_zone(zone)
            self.store.limit(self.digest("oauth:" + self.client), 30, 60)
            self.db.execute(
                """UPDATE lifesync_web.sessions SET sealed=%s, attempts=0,
                expires=now()+interval '10 minutes', idle_until=now()+interval '10 minutes'
                WHERE digest=%s""",
                (
                    self.seal(
                        {"verifier": verifier, "zone": zone, "provider": provider}
                    ),
                    row["digest"],
                ),
            )
        return self.provider.oauth_url(
            base64.urlsafe_b64encode(digest).rstrip(b"=").decode(), provider
        )

    def oauth_finish(self, code):
        if not self.oauth_only:
            raise unauthorized()
        with self.db.transaction():
            row = self.checked(False)
            if not row["sealed"] or row["attempts"]:
                raise unauthorized()
            challenge = self.read(row["sealed"])
            if "verifier" not in challenge:
                raise unauthorized()
            # Consume this attempt before contacting Supabase. A retry starts fresh.
            self.db.execute(
                "UPDATE lifesync_web.sessions SET attempts=1 WHERE digest=%s",
                (row["digest"],),
            )
        subject, pair = self.provider.oauth_exchange(
            code, challenge["verifier"], challenge.get("provider", "github")
        )
        return self.finish(row, subject, pair, True, challenge["zone"])

    def send(self, email, register, zone):
        if self.oauth_only:
            raise Failure(404, "disabled", "Email sign-in unavailable")
        with self.db.transaction():
            row = self.checked(False)
            self.store.limit(self.digest("mail:" + self.client), 20, 60)
            self.store.limit(self.digest("email:" + email.casefold()), 1, 60)
            self.check_zone(zone)
            self.db.execute(
                """UPDATE lifesync_web.sessions SET sealed=%s, attempts=0
                WHERE digest=%s""",
                (
                    self.seal({"email": email, "register": register, "zone": zone}),
                    row["digest"],
                ),
            )
        self.provider.request_code(email, register)

    def verify(self, code):
        if self.oauth_only:
            raise unauthorized()
        with self.db.transaction():
            row = self.checked(False)
            if not row["sealed"]:
                raise unauthorized()
            if row["attempts"] >= 5:
                raise Failure(429, "rate_limit", "Request a new code")
            self.db.execute(
                "UPDATE lifesync_web.sessions SET attempts=attempts+1 WHERE digest=%s",
                (row["digest"],),
            )
            challenge = self.read(row["sealed"])
        if "email" not in challenge:
            raise unauthorized()
        subject, pair = self.provider.verify(challenge["email"], code)
        issued, _ = self.finish(
            row, subject, pair, challenge["register"], challenge["zone"]
        )
        return issued

    def finish(self, row, subject, pair, register, zone):
        with owner_transaction(self.db, subject):
            current = self.checked(False)
            if current["sealed"] != row["sealed"]:
                raise unauthorized()
            self.db.execute(
                "SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (str(subject),)
            )
            new_user = not self.db.execute(
                "SELECT 1 FROM users WHERE user_id=subject() AND NOT synthetic"
            ).fetchone()
            if new_user:
                if not register:
                    raise unauthorized()
                self.db.execute("SELECT provision(%s)", (zone,))
            self.store.remove()
            return self.store.issue(
                subject, self.seal(pair.model_dump()), pair.expires_in
            ), new_user

    def authenticate(self):
        # Commit revocation even when the caller will receive a 401.
        with self.db.transaction():
            row = self.checked(True)
            digest = row["digest"]
            if row["access_until"] <= datetime.now(UTC):
                try:
                    subject, pair = self.provider.refresh(
                        self.read(row["sealed"])["refresh_token"]
                    )
                    if subject != row["user_id"]:
                        raise unauthorized()
                except Failure as exc:
                    if exc.status != 401:
                        raise
                    self.store.remove()
                    return None
                self.db.execute(
                    """UPDATE lifesync_web.sessions SET sealed=%s,
                    access_until=now()+make_interval(secs=>%s) WHERE digest=%s""",
                    (self.seal(pair.model_dump()), pair.expires_in, digest),
                )
            self.db.execute(
                """UPDATE lifesync_web.sessions SET idle_until=now()+interval '30 minutes'
                WHERE digest=%s""",
                (digest,),
            )
            return row["user_id"]

    def logout(self):
        with self.db.transaction():
            row = self.checked(True)
            self.store.remove()
        for _ in range(2):
            try:
                self.provider.revoke(self.read(row["sealed"])["access_token"])
                return
            except Failure:
                pass
        logging.getLogger("lifesync").warning('{"event":"provider_revocation_failed"}')
