"""
Central Policy Decision Point (PDP) for SentinelAI Triage.

Routes / services act as Policy Enforcement Points (PEP): they load the
authenticated user and resource from trusted storage, call can(...), and stop
on deny. Deny-by-default for unknown roles, actions, missing resources, or errors.
"""

from __future__ import annotations

from typing import Any, Optional

from app.models import Alert, AlertStatus, Role, Severity, User

# Action catalog used by PEPs
ALERT_VIEW = "alert:view"
ALERT_CLAIM = "alert:claim"
ALERT_CLASSIFY = "alert:classify"
ALERT_ESCALATE = "alert:escalate"
ALERT_LIST = "alert:list"
ADMIN_USERS_READ = "admin:users:read"
ADMIN_USERS_WRITE = "admin:users:write"
ADMIN_MACHINES_READ = "admin:machines:read"
ADMIN_MACHINES_WRITE = "admin:machines:write"
METRICS_READ = "metrics:read"
AUDIT_READ = "audit:read"

# Role → base actions (relationship/state checks applied afterwards)
ROLE_PERMISSIONS: dict[Role, set[str]] = {
    Role.L1: {ALERT_VIEW, ALERT_LIST, ALERT_CLAIM, ALERT_CLASSIFY, ALERT_ESCALATE},
    Role.L2: {ALERT_VIEW, ALERT_LIST, ALERT_CLAIM, ALERT_CLASSIFY, ALERT_ESCALATE},
    Role.L3: {ALERT_VIEW, ALERT_LIST, METRICS_READ},
    Role.ADMIN: {
        ALERT_VIEW,
        ALERT_LIST,
        ALERT_CLAIM,
        ALERT_CLASSIFY,
        ALERT_ESCALATE,
        ADMIN_USERS_READ,
        ADMIN_USERS_WRITE,
        ADMIN_MACHINES_READ,
        ADMIN_MACHINES_WRITE,
        METRICS_READ,
        AUDIT_READ,
    },
    Role.AUDITOR: {ALERT_VIEW, ALERT_LIST, AUDIT_READ},
}


def can(user: Optional[User], action: str, resource: Any = None) -> bool:
    """
    PDP: return True only when role, relationship and state all allow the action.
    Never raises into an allow — exceptions become deny.
    """
    try:
        if user is None or not getattr(user, "is_active", False):
            return False

        role = user.role
        allowed = ROLE_PERMISSIONS.get(role)
        if not allowed or action not in allowed:
            return False

        # Admin / metrics / audit resources need no alert relationship
        if action in {
            ADMIN_USERS_READ,
            ADMIN_USERS_WRITE,
            ADMIN_MACHINES_READ,
            ADMIN_MACHINES_WRITE,
            METRICS_READ,
            AUDIT_READ,
            ALERT_LIST,
        }:
            return True

        if not isinstance(resource, Alert):
            return False

        if not _relationship_allows(user, resource, action):
            return False
        if not _state_allows(resource, action):
            return False
        return True
    except Exception:
        return False


def require_can(user: User, action: str, resource: Any = None) -> None:
    """PEP helper — raise 403 when policy denies (imported by routes)."""
    from fastapi import HTTPException

    if not can(user, action, resource):
        raise HTTPException(
            status_code=403,
            detail="Insufficient privileges for this resource",
        )


def _relationship_allows(user: User, alert: Alert, action: str) -> bool:
    """Queue / severity / ownership style relationship checks."""
    role = user.role

    if role == Role.ADMIN:
        return True

    if role == Role.AUDITOR:
        # Read-only: may view any alert for audit scope
        return action in {ALERT_VIEW}

    if role == Role.L3:
        # L3 sees cases escalated up from L2
        if alert.queue != "l3":
            return False
        return action in {ALERT_VIEW}

    if role == Role.L1:
        # Low / medium / high only — never critical (auto-routed to L2)
        if alert.queue != "l1" or alert.severity == Severity.CRITICAL:
            return False
        return True

    if role == Role.L2:
        # Critical + L1-escalated cases on L2 queue
        if alert.queue != "l2":
            return False
        return True

    return False


def _state_allows(alert: Alert, action: str) -> bool:
    """Resource-state gate: deny mutations on finished alerts."""
    status = alert.status

    if action == ALERT_VIEW:
        return True

    if action == ALERT_CLAIM:
        return status in {
            AlertStatus.NEW,
            AlertStatus.ESCALATED,
            AlertStatus.IN_REVIEW,
        }

    if action == ALERT_CLASSIFY:
        return status in {
            AlertStatus.NEW,
            AlertStatus.IN_REVIEW,
            AlertStatus.ESCALATED,
        }

    if action == ALERT_ESCALATE:
        # L1 → L2, or L2 → L3, while still open
        if alert.queue == "l1":
            return status in {AlertStatus.NEW, AlertStatus.IN_REVIEW}
        if alert.queue == "l2":
            return status in {
                AlertStatus.NEW,
                AlertStatus.IN_REVIEW,
                AlertStatus.ESCALATED,
            }
        return False

    return False
