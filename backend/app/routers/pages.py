from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from app.auth import get_current_user, get_optional_user, require_roles
from app.database import get_db
from app.models import Alert, AlertStatus, AuditLog, Machine, Role, Severity, User
from app.services.metrics import compute_metrics

router = APIRouter(tags=["pages"])
templates = Jinja2Templates(directory="app/templates")


def _ctx(request: Request, user: User, **extra):
    return {"request": request, "user": user, "role": user.role.value, **extra}


@router.get("/", response_class=HTMLResponse)
def home(user: User | None = Depends(get_optional_user)):
    if user:
        return RedirectResponse("/dashboard", status_code=302)
    return RedirectResponse("/login", status_code=302)


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    role = user.role
    if role == Role.L1:
        return RedirectResponse("/l1", status_code=302)
    if role == Role.L2:
        return RedirectResponse("/l2", status_code=302)
    if role == Role.L3:
        return RedirectResponse("/l3", status_code=302)
    if role == Role.ADMIN:
        return RedirectResponse("/admin", status_code=302)
    if role == Role.AUDITOR:
        return RedirectResponse("/auditor", status_code=302)
    return RedirectResponse("/login", status_code=302)


@router.get("/l1", response_class=HTMLResponse)
def l1_dashboard(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.L1, Role.ADMIN)),
):
    # Critical never appears on L1 — routed straight to L2
    alerts = (
        db.query(Alert)
        .filter(
            Alert.queue == "l1",
            Alert.severity != Severity.CRITICAL,
            Alert.status.in_([AlertStatus.NEW, AlertStatus.IN_REVIEW]),
        )
        .order_by(Alert.created_at.desc())
        .limit(100)
        .all()
    )
    return templates.TemplateResponse(
        "dashboard_l1.html",
        _ctx(request, user, alerts=alerts, page="l1"),
    )


@router.get("/l2", response_class=HTMLResponse)
def l2_dashboard(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.L2, Role.ADMIN)),
):
    alerts = (
        db.query(Alert)
        .filter(
            Alert.queue == "l2",
            Alert.status.in_([AlertStatus.ESCALATED, AlertStatus.IN_REVIEW, AlertStatus.NEW]),
        )
        .order_by(Alert.created_at.desc())
        .limit(100)
        .all()
    )
    return templates.TemplateResponse(
        "dashboard_l2.html",
        _ctx(request, user, alerts=alerts, page="l2"),
    )


@router.get("/l3", response_class=HTMLResponse)
def l3_dashboard(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.L3, Role.ADMIN)),
):
    metrics = compute_metrics(db)
    return templates.TemplateResponse(
        "dashboard_l3.html",
        _ctx(request, user, metrics=metrics, page="l3"),
    )


@router.get("/admin", response_class=HTMLResponse)
def admin_dashboard(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.ADMIN)),
):
    users = db.query(User).order_by(User.username).all()
    recent = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(50).all()
    machines = db.query(Machine).order_by(Machine.hostname).all()
    online = sum(1 for m in machines if m.status.value == "online")
    return templates.TemplateResponse(
        "dashboard_admin.html",
        _ctx(
            request,
            user,
            users=users,
            audit_logs=recent,
            machines=machines,
            machines_online=online,
            machines_total=len(machines),
            page="admin",
        ),
    )


@router.get("/auditor", response_class=HTMLResponse)
def auditor_dashboard(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.AUDITOR, Role.ADMIN)),
):
    logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(300).all()
    return templates.TemplateResponse(
        "dashboard_auditor.html",
        _ctx(request, user, audit_logs=logs, page="auditor"),
    )


@router.get("/alerts/{alert_id}", response_class=HTMLResponse)
def alert_detail(
    alert_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(Role.L1, Role.L2, Role.L3, Role.ADMIN, Role.AUDITOR)
    ),
):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        return templates.TemplateResponse(
            "error.html",
            _ctx(request, user, message="Alert not found", code=404),
            status_code=404,
        )
    return templates.TemplateResponse(
        "alert_detail.html",
        _ctx(request, user, alert=alert, notes=alert.notes, page="alerts"),
    )
