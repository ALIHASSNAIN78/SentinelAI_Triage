from pathlib import Path

from fastapi import APIRouter, Depends, Form, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.auth import (
    COOKIE_NAME,
    authenticate_user,
    create_access_token,
    get_optional_user,
)
from app.config import settings
from app.database import get_db
from app.models import User
from app.schemas import TokenResponse
from app.security import attach_csrf_cookie, generate_csrf_token
from app.services.audit import write_audit

router = APIRouter(tags=["auth"])
templates = Jinja2Templates(directory="app/templates")
# When React build is present, HTML login/logout redirects are handled by the SPA shell.
SPA_ENABLED = (Path(__file__).resolve().parent.parent / "static" / "spa" / "index.html").is_file()


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )


@router.get("/api/auth/csrf")
def csrf_bootstrap(response: Response):
    """Issue a readable CSRF cookie for the React SPA before login mutations."""
    token = generate_csrf_token()
    attach_csrf_cookie(response, token)
    return {"csrf_token": token}


if not SPA_ENABLED:

    @router.get("/login", response_class=HTMLResponse)
    def login_page(request: Request, user: User | None = Depends(get_optional_user)):
        if user:
            return RedirectResponse(url="/dashboard", status_code=302)
        csrf = request.cookies.get("csrf_token") or generate_csrf_token()
        response = templates.TemplateResponse(
            "login.html",
            {"request": request, "error": None, "csrf_token": csrf},
        )
        attach_csrf_cookie(response, csrf)
        return response

    @router.post("/login")
    def login_submit(
        request: Request,
        response: Response,
        username: str = Form(...),
        password: str = Form(...),
        db: Session = Depends(get_db),
    ):
        try:
            user = authenticate_user(db, username.strip(), password)
        except HTTPException as exc:
            csrf = request.cookies.get("csrf_token") or generate_csrf_token()
            response = templates.TemplateResponse(
                "login.html",
                {"request": request, "error": exc.detail, "csrf_token": csrf},
                status_code=exc.status_code,
            )
            attach_csrf_cookie(response, csrf)
            return response

        token = create_access_token(user)
        write_audit(
            db,
            action="login",
            resource_type="session",
            resource_id=str(user.id),
            details={"username": user.username},
            actor=user,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
        db.commit()

        redirect = RedirectResponse(url="/dashboard", status_code=302)
        _set_session_cookie(redirect, token)
        attach_csrf_cookie(redirect, generate_csrf_token())
        return redirect


@router.post("/api/auth/login", response_model=TokenResponse)
def api_login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    """
    SPA login — returns a Bearer token only (no session cookie).

    Cookie-less Bearer clients are CSRF-exempt; React stores the token and
    sends Authorization: Bearer on subsequent API calls.
    """
    user = authenticate_user(db, username.strip(), password)
    token = create_access_token(user)
    write_audit(
        db,
        action="api_login",
        resource_type="session",
        resource_id=str(user.id),
        details={"username": user.username},
        actor=user,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()

    return TokenResponse(
        access_token=token,
        role=user.role.value,
        username=user.username,
        full_name=user.full_name,
    )


@router.post("/api/auth/logout")
def api_logout(
    request: Request,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_user),
):
    if user:
        write_audit(
            db,
            action="logout",
            resource_type="session",
            resource_id=str(user.id),
            actor=user,
            ip_address=request.client.host if request.client else None,
        )
        db.commit()
    response = JSONResponse(content={"ok": True})
    # Clear legacy cookie sessions if present
    response.delete_cookie(COOKIE_NAME, path="/")
    return response


@router.post("/logout")
@router.get("/logout")
def logout(request: Request, db: Session = Depends(get_db), user: User | None = Depends(get_optional_user)):
    if user:
        write_audit(
            db,
            action="logout",
            resource_type="session",
            resource_id=str(user.id),
            actor=user,
            ip_address=request.client.host if request.client else None,
        )
        db.commit()
    response = RedirectResponse(url="/login", status_code=302)
    response.delete_cookie(COOKIE_NAME, path="/")
    return response


# /api/me profile routes live in app.routers.profile
