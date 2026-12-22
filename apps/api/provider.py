"""Supabase Auth HTTP boundary. Only a verified /user response supplies identity."""

from urllib.parse import urlencode
from uuid import UUID

import httpx
from pydantic import BaseModel, Field, ValidationError

from .common import Failure


class Tokens(BaseModel):
    access_token: str = Field(min_length=1, repr=False)
    refresh_token: str = Field(min_length=1, repr=False)
    expires_in: int = Field(gt=0)


class Identity(BaseModel):
    id: UUID
    email: str
    email_confirmed_at: str = Field(min_length=1)


class LinkedIdentity(BaseModel):
    provider: str


class AuthMethods(BaseModel):
    external: dict[str, bool]


class SocialIdentity(Identity):
    identities: list[LinkedIdentity]


class Provider:
    def __init__(self, settings, transport=None):
        self.url = settings.supabase + "/auth/v1/"
        self.origin = settings.origin
        self.key = settings.publishable_key
        self.transport = transport

    def call(self, path, body=None, access=None, model=None):
        headers = {"apikey": self.key}
        if access:
            headers["Authorization"] = "Bearer " + access
        try:
            with httpx.Client(
                transport=self.transport, timeout=5, trust_env=False
            ) as client:
                result = client.request(
                    "GET" if body is None else "POST",
                    self.url + path,
                    headers=headers,
                    json=body,
                )
            if result.status_code == 429:
                raise Failure(429, "rate_limit", "Please wait before trying again")
            if result.status_code in (400, 401, 403, 404, 422):
                if path == "otp":
                    return  # Do not disclose whether the account exists.
                raise Failure(401, "invalid_identity", "Verification failed")
            result.raise_for_status()
            if model:
                return model.model_validate_json(result.content)
        except (httpx.HTTPError, ValidationError):
            raise Failure(
                503, "identity_unavailable", "Authentication service unavailable"
            ) from None

    def request_code(self, email, register):
        self.call("otp", {"email": email, "create_user": register})

    def verify(self, email, code):
        pair = self.call(
            "verify", {"email": email, "token": code, "type": "email"}, model=Tokens
        )
        identity = self.call("user", access=pair.access_token, model=Identity)
        if identity.email.casefold() != email.casefold():
            raise Failure(401, "invalid_identity", "Verification failed")
        return identity.id, pair

    def enabled_providers(self):
        settings = self.call("settings", model=AuthMethods)
        return [name for name in ("google", "github") if settings.external.get(name)]

    def oauth_url(self, challenge, provider):
        return (
            self.url
            + "authorize?"
            + urlencode(
                {
                    "provider": provider,
                    "redirect_to": self.origin + "/",
                    "code_challenge_method": "s256",
                    "code_challenge": challenge,
                }
            )
        )

    def oauth_exchange(self, code, verifier, provider):
        pair = self.call(
            "token?grant_type=pkce",
            {"auth_code": code, "code_verifier": verifier},
            model=Tokens,
        )
        user = self.call("user", access=pair.access_token, model=SocialIdentity)
        if not any(identity.provider == provider for identity in user.identities):
            raise Failure(401, "invalid_identity", "Sign-in verification failed")
        return user.id, pair

    def refresh(self, token):
        pair = self.call(
            "token?grant_type=refresh_token", {"refresh_token": token}, model=Tokens
        )
        return self.call("user", access=pair.access_token, model=Identity).id, pair

    def revoke(self, access):
        self.call("logout?scope=local", {}, access)
