from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.auth import require_roles
from app.database import get_db
from app.models import Alert, AlertNote, AlertStatus, Role, Severity, User
from app.policy import (
    ALERT_CLAIM,
    ALERT_CLASSIFY,
    ALERT_ESCALATE,
    ALERT_LIST,
    ALERT_VIEW,
    can,
    require_can,
)
from app.schemas import (
    AlertOut,
    AnalystReportOut,
    ClassifyAlert,
    EscalateAlert,
    NoteOut,
    SeverityReportRow,
    sanitize_text,
)
from app.services.audit import write_audit
from app.workflow import can_transition

router = APIRouter(prefix="/api/alerts", tags=["alerts"])

_SOLVED = (AlertStatus.CLASSIFIED, AlertStatus.CLOSED)


def _queue_for_role(role: Role) -> Optional[str]:
    if role == Role.L1:
        return "l1"
    if role == Role.L2:
        return "l2"
    return None


def _load_alert_or_404(db: Session, alert_id: int, *, for_update: bool = False) -> Alert:
    q = db.query(Alert).filter(Alert.id == alert_id)
    if for_update:
        q = q.with_for_update()
    alert = q.first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    return alert


@router.get("/report-stats", response_model=AnalystReportOut)
def analyst_report_stats(
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.L1, Role.L2, Role.ADMIN)),
):
    """L1/L2 reports: totals vs solved (classified/closed) broken down by severity."""
    require_can(user, ALERT_LIST)

    if user.role == Role.L1:
        tier = "l1"
        query = db.query(Alert).filter(
            Alert.queue == "l1",
            Alert.severity != Severity.CRITICAL,
        )
        sev_order = [Severity.HIGH, Severity.MEDIUM, Severity.LOW]
    elif user.role == Role.L2:
        tier = "l2"
        query = db.query(Alert).filter(Alert.queue == "l2")
        sev_order = [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW]
    else:
        # Admin overview of both queues combined for convenience
        tier = "admin"
        query = db.query(Alert).filter(Alert.queue.in_(["l1", "l2"]))
        sev_order = [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW]

    rows = query.all()
    by_sev: dict[str, dict[str, int]] = {
        s.value: {"total": 0, "solved": 0, "open": 0} for s in sev_order
    }
    solved_rows: list[Alert] = []

    for a in rows:
        key = a.severity.value if hasattr(a.severity, "value") else str(a.severity)
        if key not in by_sev:
            by_sev[key] = {"total": 0, "solved": 0, "open": 0}
        by_sev[key]["total"] += 1
        if a.status in _SOLVED:
            by_sev[key]["solved"] += 1
            solved_rows.append(a)
        else:
            by_sev[key]["open"] += 1

    solved_rows.sort(key=lambda x: x.classified_at or x.updated_at or x.created_at, reverse=True)

    return AnalystReportOut(
        tier=tier,
        total=len(rows),
        solved=sum(1 for a in rows if a.status in _SOLVED),
        open=sum(1 for a in rows if a.status not in _SOLVED),
        by_severity=[
            SeverityReportRow(
                severity=s.value,
                total=by_sev[s.value]["total"],
                solved=by_sev[s.value]["solved"],
                open=by_sev[s.value]["open"],
            )
            for s in sev_order
        ],
        recent_solved=solved_rows[:25],
    )


@router.get("", response_model=list[AlertOut])
def list_alerts(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(Role.L1, Role.L2, Role.L3, Role.ADMIN, Role.AUDITOR)
    ),
    status_filter: Optional[str] = Query(None, alias="status", max_length=32),
    severity: Optional[str] = Query(None, max_length=16),
    source_ip: Optional[str] = Query(None, max_length=64),
    event_type: Optional[str] = Query(None, max_length=128),
    q: Optional[str] = Query(None, max_length=128),
    limit: int = Query(100, ge=1, le=500),
):
    require_can(user, ALERT_LIST)
    query = db.query(Alert)

    queue = _queue_for_role(user.role)
    if queue == "l1":
        # Low / medium / high land on L1 (critical never appears here)
        query = query.filter(
            Alert.queue == "l1",
            Alert.severity != Severity.CRITICAL,
            Alert.status.in_([AlertStatus.NEW, AlertStatus.IN_REVIEW]),
        )
    elif queue == "l2":
        # Critical auto-route + L1 escalations
        query = query.filter(
            Alert.queue == "l2",
            Alert.status.in_([AlertStatus.ESCALATED, AlertStatus.IN_REVIEW, AlertStatus.NEW]),
        )
    elif user.role == Role.L3:
        query = query.filter(Alert.queue == "l3")

    if status_filter:
        query = query.filter(Alert.status == sanitize_text(status_filter))
    if severity:
        query = query.filter(Alert.severity == sanitize_text(severity))
    if source_ip:
        query = query.filter(Alert.source_ip.ilike(f"%{sanitize_text(source_ip)}%"))
    if event_type:
        query = query.filter(Alert.event_type.ilike(f"%{sanitize_text(event_type)}%"))
    if q:
        like = f"%{sanitize_text(q)}%"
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
    alert = _load_alert_or_404(db, alert_id)
    # Horizontal denial: hide existence when out of scope (404) for L1
    if not can(user, ALERT_VIEW, alert):
        if user.role == Role.L1:
            raise HTTPException(status_code=404, detail="Alert not found")
        raise HTTPException(status_code=403, detail="Insufficient privileges for this resource")
    return alert


@router.get("/{alert_id}/notes", response_model=list[NoteOut])
def list_notes(
    alert_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(
        require_roles(Role.L1, Role.L2, Role.L3, Role.ADMIN, Role.AUDITOR)
    ),
):
    alert = _load_alert_or_404(db, alert_id)
    if not can(user, ALERT_VIEW, alert):
        if user.role == Role.L1:
            raise HTTPException(status_code=404, detail="Alert not found")
        raise HTTPException(status_code=403, detail="Insufficient privileges for this resource")

    notes = (
        db.query(AlertNote)
        .filter(AlertNote.alert_id == alert_id)
        .order_by(AlertNote.created_at.asc())
        .all()
    )
    return [
        NoteOut(
            id=n.id,
            body=n.body,
            author_id=n.author_id,
            author_name=n.author.full_name if n.author else None,
            created_at=n.created_at,
        )
        for n in notes
    ]


@router.post("/{alert_id}/classify", response_model=AlertOut)
def classify_alert(
    alert_id: int,
    body: ClassifyAlert,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.L1, Role.L2, Role.ADMIN)),
):
    """Atomic: note + classification + audit in one transaction; row locked."""
    try:
        alert = _load_alert_or_404(db, alert_id, for_update=True)
        require_can(user, ALERT_CLASSIFY, alert)

        transition = can_transition(alert.status, ALERT_CLASSIFY)
        if not transition.allowed:
            raise HTTPException(status_code=409, detail=transition.reason)

        # Separation of duties: auditors never classify (role gate already);
        # L3 cannot classify (role gate). Additional: reject client-supplied status.
        db.add(AlertNote(alert_id=alert.id, author_id=user.id, body=body.note))
        alert.classification = body.classification
        alert.status = transition.next_state  # CLASSIFIED — not client-chosen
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
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise


@router.post("/{alert_id}/escalate", response_model=AlertOut)
def escalate_alert(
    alert_id: int,
    body: EscalateAlert,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.L1, Role.L2, Role.ADMIN)),
):
    """L1 escalates to L2; L2 escalates to L3."""
    try:
        alert = _load_alert_or_404(db, alert_id, for_update=True)
        require_can(user, ALERT_ESCALATE, alert)

        transition = can_transition(alert.status, ALERT_ESCALATE)
        if not transition.allowed:
            raise HTTPException(status_code=409, detail=transition.reason)

        if user.role == Role.L1 or (user.role == Role.ADMIN and alert.queue == "l1"):
            to_queue = "l2"
        elif user.role == Role.L2 or (user.role == Role.ADMIN and alert.queue == "l2"):
            to_queue = "l3"
        else:
            raise HTTPException(status_code=409, detail="Cannot escalate from this queue")

        if alert.queue == to_queue:
            raise HTTPException(status_code=409, detail=f"Alert already on {to_queue.upper()} queue")

        db.add(
            AlertNote(
                alert_id=alert.id,
                author_id=user.id,
                body=f"[ESCALATION → {to_queue.upper()}] {body.note}",
            )
        )
        alert.status = transition.next_state  # ESCALATED
        alert.queue = to_queue
        alert.assignee_id = None
        alert.updated_at = datetime.utcnow()

        write_audit(
            db,
            action="escalate",
            resource_type="alert",
            resource_id=str(alert.id),
            details={"to_queue": to_queue, "escalated_by": user.username},
            actor=user,
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
        db.commit()
        db.refresh(alert)
        return alert
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise


@router.post("/{alert_id}/claim", response_model=AlertOut)
def claim_alert(
    alert_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_roles(Role.L1, Role.L2, Role.ADMIN)),
):
    """
    Limited-resource style claim: conditional UPDATE inside a transaction.
    Concurrent analysts cannot both claim the same in-review alert.
    """
    try:
        alert = _load_alert_or_404(db, alert_id, for_update=True)
        require_can(user, ALERT_CLAIM, alert)

        transition = can_transition(alert.status, ALERT_CLAIM)
        if not transition.allowed:
            raise HTTPException(status_code=409, detail=transition.reason)

        # Atomic conditional update — capacity of "one active assignee"
        now = datetime.utcnow()
        rowcount = (
            db.query(Alert)
            .filter(
                Alert.id == alert_id,
                Alert.status.in_(
                    [AlertStatus.NEW, AlertStatus.ESCALATED, AlertStatus.IN_REVIEW]
                ),
                or_(
                    Alert.assignee_id.is_(None),
                    Alert.assignee_id == user.id,
                    Alert.status != AlertStatus.IN_REVIEW,
                ),
            )
            .update(
                {
                    Alert.assignee_id: user.id,
                    Alert.status: AlertStatus.IN_REVIEW,
                    Alert.updated_at: now,
                },
                synchronize_session=False,
            )
        )
        if rowcount != 1:
            raise HTTPException(
                status_code=409,
                detail="Alert already claimed by another analyst",
            )

        write_audit(
            db,
            action="claim",
            resource_type="alert",
            resource_id=str(alert_id),
            actor=user,
            ip_address=request.client.host if request.client else None,
        )
        db.commit()
        alert = _load_alert_or_404(db, alert_id)
        return alert
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise
