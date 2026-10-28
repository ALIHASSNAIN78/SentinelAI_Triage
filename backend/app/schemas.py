from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator
import bleach

from app.models import AlertStatus, Classification, Role, Severity


def sanitize_text(value: str) -> str:
    return bleach.clean(value, tags=[], strip=True).strip()


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: str
    username: str
    full_name: str


class UserOut(BaseModel):
    id: int
    username: str
    email: str
    full_name: str
    role: Role
    is_active: bool
    last_login: Optional[datetime] = None

    class Config:
        from_attributes = True


class UserCreate(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    email: str
    full_name: str = Field(min_length=2, max_length=128)
    password: str = Field(min_length=8, max_length=128)
    role: Role

    @field_validator("username", "full_name", "email")
    @classmethod
    def clean_strings(cls, v: str) -> str:
        return sanitize_text(v)


class IngestAlert(BaseModel):
    external_id: Optional[str] = None
    source_engine: str = Field(pattern="^(wazuh|suricata)$")
    event_type: str = Field(min_length=1, max_length=128)
    severity: Severity
    source_ip: Optional[str] = None
    dest_ip: Optional[str] = None
    hostname: Optional[str] = None
    raw_payload: dict[str, Any] = Field(default_factory=dict)

    @field_validator("event_type", "hostname", "source_ip", "dest_ip")
    @classmethod
    def clean_optional(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        return sanitize_text(v)


class AlertNoteCreate(BaseModel):
    body: str = Field(min_length=10, max_length=4000)

    @field_validator("body")
    @classmethod
    def clean_body(cls, v: str) -> str:
        cleaned = sanitize_text(v)
        if len(cleaned) < 10:
            raise ValueError("Justification note must be at least 10 characters")
        return cleaned


class ClassifyAlert(BaseModel):
    classification: Classification
    note: str = Field(min_length=10, max_length=4000)

    @field_validator("note")
    @classmethod
    def clean_note(cls, v: str) -> str:
        cleaned = sanitize_text(v)
        if len(cleaned) < 10:
            raise ValueError("Justification note is required (min 10 characters)")
        return cleaned


class EscalateAlert(BaseModel):
    note: str = Field(min_length=10, max_length=4000)

    @field_validator("note")
    @classmethod
    def clean_note(cls, v: str) -> str:
        cleaned = sanitize_text(v)
        if len(cleaned) < 10:
            raise ValueError("Escalation note is required (min 10 characters)")
        return cleaned


class AlertOut(BaseModel):
    id: int
    external_id: Optional[str]
    source_engine: str
    event_type: str
    severity: Severity
    source_ip: Optional[str]
    dest_ip: Optional[str]
    hostname: Optional[str]
    status: AlertStatus
    queue: str
    ai_score: Optional[float]
    ai_reasoning: Optional[str]
    ai_recommendation: Optional[str]
    classification: Optional[Classification]
    assignee_id: Optional[int]
    created_at: datetime
    updated_at: datetime
    classified_at: Optional[datetime]
    raw_payload: dict[str, Any]

    class Config:
        from_attributes = True


class NoteOut(BaseModel):
    id: int
    body: str
    author_id: int
    author_name: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class AuditOut(BaseModel):
    id: int
    timestamp: datetime
    actor_username: Optional[str]
    actor_role: Optional[str]
    action: str
    resource_type: str
    resource_id: Optional[str]
    details: dict[str, Any]
    ip_address: Optional[str]

    class Config:
        from_attributes = True


class MetricsOut(BaseModel):
    open_incidents: int
    escalated: int
    classified_today: int
    mttr_minutes: float
    analyst_utilization: dict[str, int]
    by_severity: dict[str, int]
    by_classification: dict[str, int]
    total_alerts: int
