"""Path sandboxing, CSRF validation, and request-path hardening helpers."""

from __future__ import annotations

import secrets
from pathlib import Path
from typing import Optional

from fastapi import HTTPException, Request, status
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse, Response

from app.config import settings

# Reject encoded / plain traversal probes early
_TRAVERSAL_MARKERS = (
    "..",
    "%2e%2e",
    "%2e.",
    ".%2e",
    "%252e",
    "..%2f",
    "%2f..",
    "..\\",
)

CSRF_COOKIE = "csrf_token"
CSRF_HEADER = "x-csrf-token"
CSRF_FORM_FIELD = "csrf_token"
SESSION_COOKIE = "sentinel_session"

_SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS", "TRACE"})
_CSRF_EXEMPT_PREFIXES = (
    "/health",
    "/static",
    "/api/ingest",
)
# Exact paths exempt even when a stale csrf_token cookie is present
_CSRF_EXEMPT_PATHS = frozenset(
    {
        "/api/auth/login",
        "/api/auth/csrf",
    }
)


class PathTraversalGuardMiddleware(BaseHTTPMiddleware):
    """Fail-closed on path traversal probes before routing/static handlers."""

    async def dispatch(self, request: Request, call_next) -> Response:
        raw_path = request.url.path or ""
        candidates = [raw_path.lower(), str(request.scope.get("path", "")).lower()]
        query = (request.url.query or "").lower()
        candidates.append(query)

        for candidate in candidates:
            for marker in _TRAVERSAL_MARKERS:
                if marker in candidate:
                    return Response(
                        content='{"detail":"Invalid path"}',
                        status_code=400,
                        media_type="application/json",
                    )
            if "\x00" in candidate or "%00" in candidate:
                return Response(
                    content='{"detail":"Invalid path"}',
                    status_code=400,
                    media_type="application/json",
                )

        return await call_next(request)


class CSRFProtectMiddleware(BaseHTTPMiddleware):
    """
    Synchronizer / double-submit CSRF check for cookie-authenticated mutations.

    Browser sessions that carry the session cookie must present a matching
    CSRF token (header X-CSRF-Token or form field csrf_token).

    Bearer-only API clients (Authorization header, no session cookie) and
    machine ingest (/api/ingest) are exempt — they are not cookie CSRF targets.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        if request.method in _SAFE_METHODS:
            return await call_next(request)

        path = request.url.path or ""
        if path in _CSRF_EXEMPT_PATHS:
            return await call_next(request)
        if any(path == p or path.startswith(p + "/") for p in _CSRF_EXEMPT_PREFIXES):
            return await call_next(request)

        has_session = SESSION_COOKIE in request.cookies
        auth = request.headers.get("authorization", "")
        bearer_only = auth.lower().startswith("bearer ") and not has_session

        # Cookie-less Bearer SPA clients are not CSRF targets
        if bearer_only:
            return await call_next(request)

        # No session cookie → no CSRF obligation (except legacy form login below)
        is_login = path in ("/login",)
        if not has_session and not is_login:
            return await call_next(request)

        cookie_token = request.cookies.get(CSRF_COOKIE)
        if is_login and not cookie_token and not has_session:
            response = await call_next(request)
            return _ensure_csrf_cookie(response)

        if not cookie_token:
            return _csrf_reject("CSRF cookie missing")

        submitted = await _extract_csrf_token(request)
        if not submitted or not secrets.compare_digest(cookie_token, submitted):
            return _csrf_reject("CSRF token missing or invalid")

        response = await call_next(request)
        return _ensure_csrf_cookie(response, cookie_token)


def generate_csrf_token() -> str:
    return secrets.token_urlsafe(32)


def attach_csrf_cookie(response: Response, token: Optional[str] = None) -> str:
    """Attach readable CSRF cookie so browser JS can send X-CSRF-Token."""
    value = token or generate_csrf_token()
    response.set_cookie(
        key=CSRF_COOKIE,
        value=value,
        httponly=False,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )
    return value


def _ensure_csrf_cookie(response: Response, token: Optional[str] = None) -> Response:
    attach_csrf_cookie(response, token)
    return response


def _csrf_reject(message: str) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={"detail": message, "error_code": "CSRF_FAILED"},
    )


async def _extract_csrf_token(request: Request) -> Optional[str]:
    header = request.headers.get(CSRF_HEADER) or request.headers.get("X-CSRF-Token")
    if header:
        return header.strip()

    content_type = (request.headers.get("content-type") or "").lower()
    if "application/x-www-form-urlencoded" not in content_type:
        return None

    # Re-buffer body so FastAPI Form(...) handlers still receive it
    body = await request.body()

    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}

    request._receive = receive  # noqa: SLF001 — restore body for downstream
    try:
        text = body.decode("utf-8", errors="ignore")
        for pair in text.split("&"):
            if "=" not in pair:
                continue
            key, _, value = pair.partition("=")
            from urllib.parse import unquote_plus

            if unquote_plus(key) == CSRF_FORM_FIELD:
                return unquote_plus(value).strip()
    except Exception:
        return None
    return None

def assert_safe_static_resolve(base_dir: str, requested: str) -> Path:
    """Resolve a static subpath strictly under base_dir or raise 404."""
    base = Path(base_dir).resolve()
    target = (base / requested).resolve()
    if not str(target).startswith(str(base) + "/") and target != base:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    if not target.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return target
