from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.auth import get_current_user, require_roles
from app.database import get_db
from app.models import Alert, AlertNote, AlertStatus, Role, Severity, User
from app.schemas import AlertOut, ClassifyAlert, EscalateAlert, NoteOut
from app.services.audit import write_audit

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


def _queue_for_role(role: Role) -> Optional[str]:
    if role == Role.L1:
        return "l1"
    if role == Role.L2:
        return "l2"
    return None  # admin/l3/auditor can see all


@router.get("", response_model=list[AlertOut])
def list_alerts(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(Role.L1, Role.L2, Role.L3, Role.ADMIN, Role.AUDITOR)
    ),
    status_filter: Optional[str] = Query(None, alias="status"),
    severity: Optional[str] = Query(None),
    source_ip: Optional[str] = Query(None),
    event_type: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    limit: int = Query(100, ge=1, le=500),
):
    query = db.query(Alert)

    queue = _queue_for_role(user.role)
    if queue == "l1":
        # Critical severity never goes to L1
        query = query.filter(
            Alert.queue == "l1",
            Alert.severity != Severity.CRITICAL,
            Alert.status.in_([AlertStatus.NEW, AlertStatus.IN_REVIEW]),
        )
    elif queue == "l2":
        query = query.filter(
            Alert.queue == "l2",
            Alert.status.in_([AlertStatus.ESCALATED, AlertStatus.IN_REVIEW, AlertStatus.NEW]),
        )

    if status_filter:
        query = query.filter(Alert.status == status_filter)
    if severity:
        query = query.filter(Alert.severity == severity)
    if source_ip:
        query = query.filter(Alert.source_ip.ilike(f"%{source_ip.strip()}%"))
    if event_type:
        query = query.filter(Alert.event_type.ilike(f"%{event_type.strip()}%"))
    if q:
        like = f"%{q.strip()}%"
        query = query.filter(
            (Alert.event_type.ilike(like))
            | (Alert.source_ip.ilike(like))
            | (Alert.hostname.ilike(like))
            | (Alert.external_id.ilike(like))
        )

    return query.order_by(Alert.created_at.desc()).limit(limit).all()


@router.get("/{alert_id}", response_model=AlertOut)
def get_alert(
    alert_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(Role.L1, Role.L2, Role.L3, Role.ADMIN, Role.AUDITOR)
    ),
):
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.get("/{alert_id}/notes", response_model=list[NoteOut])
def list_notes(
    alert_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(Role.L1, Role.L2, Role.L3, Role.ADMIN, Role.AUDITOR)
    ),
):
    notes = (
        db.query(AlertNote)
        .filter(AlertNote.alert_id == alert_id)
        .order_by(AlertNote.created_at.asc())
        .all()
    )
    out = []
    for n in notes:
        out.append(
            NoteOut(
                id=n.id,
                body=n.body,
                author_id=n.author_id,
                author_name=n.author.full_name if n.author else None,
                created_at=n.created_at,
            )
        )
    return out


@router.post("/{alert_id}/classify", response_model=AlertOut)
def classify_alert(
    alert_id: int,
    body: ClassifyAlert,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.L1, Role.L2, Role.ADMIN)),
):
    alert = db.query(Alert).filter(Alert.id == alert_id).with_for_update().first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    if user.role == Role.L1 and alert.queue != "l1":
        raise HTTPException(status_code=403, detail="L1 can only classify L1 queue alerts")
    if user.role == Role.L2 and alert.queue not in ("l1", "l2"):
        raise HTTPException(status_code=403, detail="Alert not in L2 scope")

    note = AlertNote(alert_id=alert.id, author_id=user.id, body=body.note)
    db.add(note)

    alert.classification = body.classification
    alert.status = AlertStatus.CLASSIFIED
    alert.classified_at = datetime.utcnow()
    alert.classified_by_id = user.id
    alert.assignee_id = user.id
    alert.updated_at = datetime.utcnow()

    write_audit(
        db,
        action="classify",
        resource_type="alert",
        resource_id=str(alert.id),
        details={"classification": body.classification.value, "note_len": len(body.note)},
        actor=user,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    db.refresh(alert)
    return alert


@router.post("/{alert_id}/escalate", response_model=AlertOut)
def escalate_alert(
    alert_id: int,
    body: EscalateAlert,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.L1, Role.ADMIN)),
):
    alert = db.query(Alert).filter(Alert.id == alert_id).with_for_update().first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")

    note = AlertNote(alert_id=alert.id, author_id=user.id, body=f"[ESCALATION] {body.note}")
    db.add(note)

    alert.status = AlertStatus.ESCALATED
    alert.queue = "l2"
    alert.updated_at = datetime.utcnow()

    write_audit(
        db,
        action="escalate",
        resource_type="alert",
        resource_id=str(alert.id),
        details={"to_queue": "l2"},
        actor=user,
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    db.commit()
    db.refresh(alert)
    return alert


@router.post("/{alert_id}/claim", response_model=AlertOut)
def claim_alert(
    alert_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.L1, Role.L2, Role.ADMIN)),
):
    alert = db.query(Alert).filter(Alert.id == alert_id).with_for_update().first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    if alert.assignee_id and alert.assignee_id != user.id and alert.status == AlertStatus.IN_REVIEW:
        raise HTTPException(status_code=409, detail="Alert already claimed by another analyst")

    alert.assignee_id = user.id
    alert.status = AlertStatus.IN_REVIEW
    alert.updated_at = datetime.utcnow()

    write_audit(
        db,
        action="claim",
        resource_type="alert",
        resource_id=str(alert.id),
        actor=user,
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    db.refresh(alert)
    return alert
