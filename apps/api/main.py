"""Launch from the repository root using uvicorn apps.api.main:create_app --factory."""

import json
import logging
from contextlib import contextmanager
from time import monotonic
from uuid import uuid4

import psycopg
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Receive, Scope, Send

from .common import Failure, Problem, Settings, connect
from .provider import Provider
from .routes import router

log = logging.getLogger("lifesync")
log.setLevel(logging.INFO)
if not log.hasHandlers():
    log.addHandler(logging.StreamHandler())


def problem(request, status, code, message, fields=()):
    body = Problem(
        code=code, message=message, fields=list(fields), request_id=request.state.trace
    )
    return JSONResponse(
        body.model_dump(),
        status_code=status,
        headers={"Retry-After": "60"} if status == 429 else None,
    )


MAX_BODY_BYTES = 128 * 1024


class RequestLimits:
    """Bound JSON writes before parsing, including bodies without Content-Length."""

    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http" or not scope["path"].startswith("/api/"):
            return await self.app(scope, receive, send)
        request = Request(scope, receive)
        if scope["scheme"] != "https":
            return await problem(request, 400, "https_required", "HTTPS required")(
                scope, receive, send
            )
        if request.method not in {"POST", "PATCH", "PUT", "DELETE"}:
            return await self.app(scope, receive, send)
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > MAX_BODY_BYTES:
                return await problem(
                    request, 413, "too_large", "Request body too large"
                )(scope, receive, send)
            body.extend(chunk)

        # Replay once. Subsequent reads must still observe a client disconnect.
        delivered = False

        async def replay():
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        return await self.app(scope, replay, send)


def database_error(request, exc):
    if exc.sqlstate in ("23503", "P0002"):
        return problem(request, 404, "not_found", "Record not found")
    if exc.sqlstate in ("23514", "22000", "22007", "22008", "22023"):
        return problem(request, 422, "invalid_value", "Invalid field or interval")
    if exc.sqlstate in ("P0001", "23505", "40001", "40P01"):
        return problem(
            request, 409, "conflict", "Operation conflicts with current state"
        )
    log.error(json.dumps({"request_id": request.state.trace, "sqlstate": exc.sqlstate}))
    return problem(request, 503, "database_unavailable", "Data service unavailable")


def create_app(settings: Settings | None = None, *, transport=None):
    app = FastAPI(
        title="LifeSync API",
        version="1.7.0",
        docs_url="/docs",
        redoc_url=None,
        description="HTTPS only. Bootstrap CSRF first. Send Origin and X-CSRF-Token on writes. "
        "Use Idempotency-Key on creates and actions. Send current If-Match on edits or "
        "If-None-Match: * for the first daily entry or habit log.",
    )
    app.add_middleware(RequestLimits)
    app.state.settings = settings or Settings.from_env()
    app.state.provider = Provider(app.state.settings, transport)
    app.include_router(
        router,
        responses={
            n: {"model": Problem}
            for n in (400, 401, 403, 404, 409, 412, 413, 415, 422, 428, 429, 500, 503)
        },
    )

    # Container probes stay off the public router and never create a session.
    @app.get("/health/live", include_in_schema=False)
    async def live():
        return {"status": "alive"}

    @app.get("/health/ready", include_in_schema=False)
    def ready():
        try:
            with contextmanager(connect)(app.state.settings) as db:
                state = db.execute("""
                    SELECT has_table_privilege('lifesync.tasks','SELECT')
                       AND has_table_privilege('lifesync.goals','SELECT')
                       AND has_table_privilege('lifesync.goal_steps','SELECT')
                       AND has_table_privilege('lifesync_web.sessions','SELECT')
                       AND to_regprocedure('lifesync.forecast_since()') IS NOT NULL
                       AS compatible
                """).fetchone()
                if state and state["compatible"]:
                    return {"status": "ready"}
        except (Failure, psycopg.Error):
            pass
        return JSONResponse({"status": "unavailable"}, status_code=503)

    @app.exception_handler(Failure)
    async def failure(request, exc):
        return problem(request, exc.status, exc.code, exc.message)

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return problem(request, exc.status_code, "request_failed", "Request failed")

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        # Extra field names can contain personal data. Never reflect them.
        fields = sorted(
            {
                str(e["loc"][1])
                for e in exc.errors()
                if len(e["loc"]) > 1 and e["type"] != "extra_forbidden"
            }
        )
        return problem(request, 422, "validation", "Check request fields", fields)

    @app.middleware("http")
    async def boundary(request: Request, call_next):
        started = monotonic()
        request.state.trace = str(uuid4())
        try:
            response = await call_next(request)
        except psycopg.Error as exc:
            response = database_error(request, exc)
        except Exception as exc:  # noqa: BLE001 - avoid logging request data in tracebacks
            log.error(
                json.dumps(
                    {"request_id": request.state.trace, "error": type(exc).__name__}
                )
            )
            response = problem(request, 500, "internal", "Unexpected service failure")
        service = getattr(request.state, "service", None)
        if service and service.etag and response.status_code in (200, 201):
            response.headers["ETag"] = service.etag
        response.headers.update(
            {
                "X-Request-ID": request.state.trace,
                "Cache-Control": "private, no-store",
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "no-referrer",
                "Strict-Transport-Security": "max-age=31536000",
            }
        )
        log.info(
            json.dumps(
                {
                    "request_id": request.state.trace,
                    "method": request.method,
                    "route": getattr(request.scope.get("route"), "path", "unmatched"),
                    "status": response.status_code,
                    "duration_ms": round((monotonic() - started) * 1000, 1),
                }
            )
        )
        return response

    return app
