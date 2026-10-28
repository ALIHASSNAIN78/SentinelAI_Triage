from fastapi import APIRouter, Depends, Form, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.auth import (
    COOKIE_NAME,
    authenticate_user,
    create_access_token,
    get_current_user,
    get_optional_user,
)
from app.config import settings
from app.database import get_db
from app.models import User
from app.schemas import TokenResponse, UserOut
from app.services.audit import write_audit

router = APIRouter(tags=["auth"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request, user: User | None = Depends(get_optional_user)):
    if user:
        return RedirectResponse(url="/dashboard", status_code=302)
    return templates.TemplateResponse(
        "login.html",
        {"request": request, "error": None},
    )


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
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": exc.detail},
            status_code=exc.status_code,
        )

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
    redirect.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite=settings.cookie_samesite,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )
    return redirect


@router.post("/api/auth/login", response_model=TokenResponse)
def api_login(
    request: Request,
    username: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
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


@router.get("/api/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
