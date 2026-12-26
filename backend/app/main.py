from contextlib import asynccontextmanager
from pathlib import Path
import logging

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware

from app.config import settings
from app.database import Base, engine, enforce_worm_audit
from app.routers import admin, alerts, audit_routes, auth_routes, ingest, profile, ssh
from app.security import CSRFProtectMiddleware, PathTraversalGuardMiddleware

logger = logging.getLogger("sentinelai")

SPA_DIR = Path(__file__).resolve().parent / "static" / "spa"
SPA_INDEX = SPA_DIR / "index.html"
SPA_ENABLED = SPA_INDEX.is_file()


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        # Allow Google Fonts when SPA is served; API-only responses still get CSP
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
            "font-src 'self' https://fonts.gstatic.com data:; "
            "img-src 'self' data:; "
            "connect-src 'self' ws: wss:; "
            "frame-ancestors 'none'; "
            "base-uri 'self'; "
            "form-action 'self'"
        )
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        response.headers["X-XSS-Protection"] = "0"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        try:
            enforce_worm_audit(conn)
        except Exception:
            pass
    try:
        from app.seed import ensure_profile_columns

        ensure_profile_columns()
    except Exception as exc:
        logger.warning("Profile column migrate skipped: %s", exc)
    yield


app = FastAPI(
    title="SentinelAI Triage",
    description="Secure SOC alert triage platform with AI scoring and RBAC",
    version="1.2.0",
    lifespan=lifespan,
)

# Order: outermost first added last in Starlette — PathTraversal runs first on request
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(CSRFProtectMiddleware)
app.add_middleware(PathTraversalGuardMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "PUT", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-API-Key", "Accept", "X-CSRF-Token"],
)

# Legacy Jinja static assets
app.mount("/static", StaticFiles(directory="app/static"), name="static")

# React production build (Vite) — hashed assets under /assets
if SPA_ENABLED and (SPA_DIR / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=str(SPA_DIR / "assets")), name="spa-assets")

app.include_router(auth_routes.router)
app.include_router(profile.router)
app.include_router(ingest.router)
app.include_router(alerts.router)
app.include_router(admin.router)
app.include_router(ssh.router)
app.include_router(audit_routes.router)


def _error_body(code: str, message: str) -> dict:
    """Uniform masked error schema — never leak SQL/stack internals."""
    return {"detail": message, "error_code": code}


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    accept = request.headers.get("accept", "")
    if "text/html" in accept and exc.status_code in (401, 403):
        from fastapi.responses import RedirectResponse

        return RedirectResponse(url="/login", status_code=302)
    detail = exc.detail if isinstance(exc.detail, str) else "Request rejected"
    code_map = {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        409: "CONFLICT",
        422: "VALIDATION_ERROR",
        429: "RATE_LIMITED",
    }
    return JSONResponse(
        status_code=exc.status_code,
        content=_error_body(code_map.get(exc.status_code, "HTTP_ERROR"), detail),
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.info("validation_rejected path=%s", request.url.path)
    return JSONResponse(
        status_code=422,
        content=_error_body("VALIDATION_ERROR", "Invalid request input"),
    )


@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.exception("unhandled_error path=%s", request.url.path)
    return JSONResponse(
        status_code=500,
        content=_error_body(
            "INTERNAL_ERROR",
            "An internal error occurred. Contact the platform administrator.",
        ),
    )


@app.get("/health")
def health():
    return {
        "status": "ok",
        "service": "sentinelai-triage",
        "version": "1.2.0",
        "spa": SPA_ENABLED,
    }


if SPA_ENABLED:

    @app.get("/")
    @app.get("/login")
    @app.get("/dashboard")
    @app.get("/l1")
    @app.get("/l1/alerts")
    @app.get("/l1/events")
    @app.get("/l1/reports")
    @app.get("/l2")
    @app.get("/l2/alerts")
    @app.get("/l2/events")
    @app.get("/l2/reports")
    @app.get("/l3")
    @app.get("/gm")
    @app.get("/admin")
    @app.get("/auditor")
    @app.get("/alerts/{alert_id}")
    def spa_shell(alert_id: int | None = None):
        return FileResponse(SPA_INDEX)

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str):
        # Never hijack API / health / static / mounted assets
        if full_path.startswith(("api/", "health", "static/", "assets/", "docs", "openapi.json", "redoc")):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = SPA_DIR / full_path
        if candidate.is_file() and SPA_DIR in candidate.resolve().parents:
            return FileResponse(candidate)
        return FileResponse(SPA_INDEX)
