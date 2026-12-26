from datetime import datetime

import redis
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Alert, Machine, MachineStatus, Severity
from app.schemas import AlertOut, IngestAlert, MachineHeartbeat, MachineOut
from app.services.audit import write_audit
from app.services.routing import route_for_severity
from app.services.triage import score_alert

router = APIRouter(prefix="/api/ingest", tags=["ingest"])

# Simple in-process sliding window for demo rate limiting (per container)
_rate_bucket: list[float] = []
MAX_PER_SECOND = 500


def _check_rate_limit() -> None:
    now = datetime.utcnow().timestamp()
    cutoff = now - 1.0
    while _rate_bucket and _rate_bucket[0] < cutoff:
        _rate_bucket.pop(0)
    if len(_rate_bucket) >= MAX_PER_SECOND:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Rate limit exceeded")
    _rate_bucket.append(now)


def verify_ingest_key(x_api_key: str = Header(..., alias="X-API-Key")) -> str:
    if x_api_key != settings.ingest_api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid agent API key")
    return x_api_key


@router.post("/alerts", response_model=AlertOut, status_code=201)
def ingest_alert(
    payload: IngestAlert,
    request: Request,
    db: Session = Depends(get_db),
    _: str = Depends(verify_ingest_key),
):
    """
    Server assigns queue / ai_score / status — never from client body (mass-assignment safe).
    Fail-closed: validation errors never reach this handler; DB errors roll back.
    """
    _check_rate_limit()

    try:
        if payload.external_id:
            existing = db.query(Alert).filter(Alert.external_id == payload.external_id).first()
            if existing:
                return existing

        ai_score, ai_reasoning, ai_recommendation = score_alert(
            event_type=payload.event_type,
            severity=payload.severity.value,
            source_ip=payload.source_ip,
            raw_payload=payload.raw_payload,
        )
        queue, status_val = route_for_severity(payload.severity)

        alert = Alert(
            external_id=payload.external_id,
            source_engine=payload.source_engine,
            event_type=payload.event_type,
            severity=payload.severity,
            source_ip=payload.source_ip,
            dest_ip=payload.dest_ip,
            hostname=payload.hostname,
            raw_payload=payload.raw_payload,
            status=status_val,
            queue=queue,
            ai_score=ai_score,
            ai_reasoning=ai_reasoning,
            ai_recommendation=ai_recommendation,
        )
        db.add(alert)
        db.flush()

        write_audit(
            db,
            action="ingest",
            resource_type="alert",
            resource_id=str(alert.id),
            details={
                "source_engine": payload.source_engine,
                "event_type": payload.event_type,
                "severity": payload.severity.value,
                "ai_score": ai_score,
                "queue": queue,
                "auto_routed_critical": payload.severity == Severity.CRITICAL,
            },
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
        db.commit()
        db.refresh(alert)
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise

    try:
        r = redis.from_url(settings.redis_url)
        r.lpush("triage_queue", str(alert.id))
    except Exception:
        pass

    return alert


@router.post("/heartbeat", response_model=MachineOut)
def machine_heartbeat(
    payload: MachineHeartbeat,
    request: Request,
    db: Session = Depends(get_db),
    _: str = Depends(verify_ingest_key),
):
    """Register or update a live endpoint in Machine Inventory (Data Feeds)."""
    _check_rate_limit()
    now = datetime.utcnow()
    client_ip = payload.ip_address or (request.client.host if request.client else "0.0.0.0")

    try:
        machine = db.query(Machine).filter(Machine.hostname == payload.hostname).first()
        is_new = machine is None
        if is_new:
            machine = Machine(
                hostname=payload.hostname,
                display_name=payload.display_name or payload.hostname,
                os_type=payload.os_type,
                os_version=payload.os_version,
                ip_address=client_ip,
                agent_id=payload.agent_id,
                department=payload.department,
                status=MachineStatus.ONLINE,
                last_seen=now,
            )
            db.add(machine)
            db.flush()
            write_audit(
                db,
                action="register_machine",
                resource_type="machine",
                resource_id=str(machine.id),
                details={
                    "hostname": machine.hostname,
                    "os_type": machine.os_type,
                    "ip_address": machine.ip_address,
                    "agent_id": machine.agent_id,
                },
                ip_address=request.client.host if request.client else None,
                user_agent=request.headers.get("user-agent"),
            )
        else:
            machine.status = MachineStatus.ONLINE
            machine.last_seen = now
            machine.ip_address = client_ip
            if payload.display_name:
                machine.display_name = payload.display_name
            if payload.os_type:
                machine.os_type = payload.os_type
            if payload.os_version:
                machine.os_version = payload.os_version
            if payload.agent_id:
                machine.agent_id = payload.agent_id
            if payload.department:
                machine.department = payload.department

        db.commit()
        db.refresh(machine)
        return MachineOut(
            id=machine.id,
            hostname=machine.hostname,
            display_name=machine.display_name,
            os_type=machine.os_type,
            os_version=machine.os_version,
            ip_address=machine.ip_address,
            agent_id=machine.agent_id,
            status=machine.status.value if hasattr(machine.status, "value") else str(machine.status),
            last_seen=machine.last_seen,
            department=machine.department,
        )
    except Exception:
        db.rollback()
        raise

