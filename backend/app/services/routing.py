"""Alert queue routing rules."""

from app.models import AlertStatus, Severity


def route_for_severity(severity: Severity) -> tuple[str, AlertStatus]:
    """
    Critical alerts skip L1 and go straight to the L2 investigation queue.
    All other severities land on the L1 triage queue.
    """
    if severity == Severity.CRITICAL:
        return "l2", AlertStatus.ESCALATED
    return "l1", AlertStatus.NEW
