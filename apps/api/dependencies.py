"""FastAPI transaction boundaries and request guards."""

from typing import Annotated
from uuid import UUID

from fastapi import Depends, Header, Request, Security
from fastapi.security import APIKeyCookie
from psycopg import Connection
from pydantic import BaseModel, Field

from db.database import owner_transaction

from .common import Failure, connect
from .repository import Repository
from .services import Service
from .sessions import COOKIE, Auth, unauthorized


class Page(BaseModel):
    after: UUID | None = None
    limit: int = Field(default=50, ge=1, le=100)


cookie = APIKeyCookie(name=COOKIE, auto_error=False)


def connection(request: Request):
    yield from connect(request.app.state.settings)


def auth(
    request: Request,
    db: Annotated[
        Connection, Depends(connection, scope="function", max_concurrency=12)
    ],
    raw: Annotated[str | None, Security(cookie)],
    x_csrf_token: Annotated[str | None, Header()] = None,
):
    settings = request.app.state.settings
    unsafe = request.method != "GET"
    if unsafe:
        if (
            request.headers.getlist("origin") != [settings.origin]
            or len(request.headers.getlist("x-csrf-token")) != 1
            or not x_csrf_token
        ):
            raise Failure(403, "csrf", "Origin and CSRF token required")
        if request.method != "DELETE" and (
            len(request.headers.getlist("content-type")) != 1
            or request.headers.get("content-type", "").split(";")[0].strip().lower()
            != "application/json"
        ):
            raise Failure(415, "media_type", "Expected application/json")
    return Auth(
        db,
        settings,
        request.app.state.provider,
        raw,
        # A workspace also pins its session on reads across tab/account changes.
        x_csrf_token,
        request.client.host if request.client else "unknown",
    )


Identity = Annotated[Auth, Depends(auth, scope="function")]


def owner(request: Request, identity: Identity):
    subject = identity.authenticate()
    if not subject:
        raise unauthorized()
    with owner_transaction(identity.db, subject) as db:
        # Same lock as database commands. Check versions and retries after acquiring it.
        if request.method != "GET":
            db.execute("SELECT 1 FROM users WHERE user_id=subject() FOR UPDATE")
        repo = Repository(db)
        repo.owner()
        service = Service(repo, identity.digest, request.headers)
        request.state.service = service
        yield service


Current = Annotated[Service, Depends(owner, scope="function")]
Pagination = Annotated[Page, Depends()]


def require_key(idempotency_key: Annotated[str, Header(min_length=1, max_length=128)]):
    """Declare the required retry key in OpenAPI."""


def condition(
    if_match: Annotated[str | None, Header()] = None,
    if_none_match: Annotated[str | None, Header()] = None,
):
    """The service checks these against the owner-scoped representation."""


EDIT = [Depends(condition)]
ACTION = [Depends(require_key), Depends(condition)]
CREATE = [Depends(require_key)]
