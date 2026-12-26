"""
Alert triage workflow state machine.

Clients request an *action* (e.g. alert:classify). They must not send a target
state such as status=classified and expect the server to trust it. The server
reads the current state from storage, validates the transition table, then
persists the next state.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from app.models import AlertStatus

# Requested action → (allowed current states, next state)
TRANSITION_TABLE: dict[str, tuple[set[AlertStatus], AlertStatus]] = {
    "alert:claim": (
        {AlertStatus.NEW, AlertStatus.ESCALATED, AlertStatus.IN_REVIEW},
        AlertStatus.IN_REVIEW,
    ),
    "alert:classify": (
        {AlertStatus.NEW, AlertStatus.IN_REVIEW, AlertStatus.ESCALATED},
        AlertStatus.CLASSIFIED,
    ),
    "alert:escalate": (
        {AlertStatus.NEW, AlertStatus.IN_REVIEW, AlertStatus.ESCALATED},
        AlertStatus.ESCALATED,
    ),
    "alert:close": (
        {AlertStatus.CLASSIFIED},
        AlertStatus.CLOSED,
    ),
}


@dataclass
class TransitionResult:
    allowed: bool
    next_state: Optional[AlertStatus] = None
    reason: str = ""


def can_transition(current: AlertStatus, action: str) -> TransitionResult:
    """Return whether action is a legal transition from current state."""
    entry = TRANSITION_TABLE.get(action)
    if entry is None:
        return TransitionResult(False, reason="unknown workflow action")
    allowed_states, nxt = entry
    if current not in allowed_states:
        return TransitionResult(
            False,
            reason=f"action {action} not permitted from state {current.value}",
        )
    return TransitionResult(True, next_state=nxt)


def next_state_for(current: AlertStatus, action: str) -> AlertStatus:
    result = can_transition(current, action)
    if not result.allowed or result.next_state is None:
        raise ValueError(result.reason or "invalid transition")
    return result.next_state
