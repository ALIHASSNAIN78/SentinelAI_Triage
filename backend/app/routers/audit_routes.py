from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.auth import require_roles
from app.database import get_db
from app.models import AuditLog, Role, User
from app.schemas import AuditOut, MetricsOut
from app.services.metrics import compute_metrics

router = APIRouter(prefix="/api", tags=["audit", "metrics"])


@router.get("/audit", response_model=list[AuditOut])
def list_audit(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.AUDITOR, Role.ADMIN, Role.L3)),
    action: Optional[str] = Query(None),
    limit: int = Query(200, ge=1, le=1000),
):
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action == action)
    return query.order_by(AuditLog.timestamp.desc()).limit(limit).all()


@router.get("/metrics", response_model=MetricsOut)
def metrics(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.L3, Role.ADMIN)),
):
    return compute_metrics(db)
