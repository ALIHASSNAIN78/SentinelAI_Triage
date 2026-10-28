from datetime import datetime, timedelta

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Alert, AlertStatus, Classification, Role, Severity, User
from app.schemas import MetricsOut


def compute_metrics(db: Session) -> MetricsOut:
    open_statuses = [AlertStatus.NEW, AlertStatus.IN_REVIEW, AlertStatus.ESCALATED]
    open_incidents = db.query(Alert).filter(Alert.status.in_(open_statuses)).count()
    escalated = db.query(Alert).filter(Alert.status == AlertStatus.ESCALATED).count()

    start_of_day = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    classified_today = (
        db.query(Alert)
        .filter(Alert.classified_at.isnot(None), Alert.classified_at >= start_of_day)
        .count()
    )

    classified = (
        db.query(Alert)
        .filter(Alert.classified_at.isnot(None), Alert.created_at.isnot(None))
        .all()
    )
    if classified:
        deltas = [
            (a.classified_at - a.created_at).total_seconds() / 60.0
            for a in classified
            if a.classified_at and a.created_at
        ]
        mttr = round(sum(deltas) / len(deltas), 1) if deltas else 0.0
    else:
        mttr = 0.0

    analysts = db.query(User).filter(User.role.in_([Role.L1, Role.L2]), User.is_active.is_(True)).all()
    utilization: dict[str, int] = {}
    for analyst in analysts:
        count = (
            db.query(Alert)
            .filter(
                Alert.classified_by_id == analyst.id,
                Alert.classified_at >= datetime.utcnow() - timedelta(days=7),
            )
            .count()
        )
        utilization[analyst.username] = count

    by_severity = {
        s.value: db.query(Alert).filter(Alert.severity == s).count() for s in Severity
    }
    by_classification = {
        c.value: db.query(Alert).filter(Alert.classification == c).count() for c in Classification
    }
    total = db.query(func.count(Alert.id)).scalar() or 0

    return MetricsOut(
        open_incidents=open_incidents,
        escalated=escalated,
        classified_today=classified_today,
        mttr_minutes=mttr,
        analyst_utilization=utilization,
        by_severity=by_severity,
        by_classification=by_classification,
        total_alerts=total,
    )
