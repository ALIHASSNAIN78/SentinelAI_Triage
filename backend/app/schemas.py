"""Request/response DTOs — decoupled from ORM; extra fields forbidden (anti mass-assignment)."""

from datetime import datetime
from typing import Any, Optional
import re

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator
import bleach

from app.models import AlertStatus, Classification, Role, Severity

# IPv4 / simple hostname-safe patterns
_IP_RE = re.compile(
    r"^(?:(?:25[0-5]|2[0-4]\d|[01]?\d\d?)\.){3}(?:25[0-5]|2[0-4]\d|[01]?\d\d?)$"
)
_USERNAME_RE = re.compile(r"^[a-zA-Z0-9._-]{3,64}$")
_HOSTNAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,253}$")
_EXTERNAL_ID_RE = re.compile(r"^[A-Za-z0-9._:-]{1,128}$")


class StrictModel(BaseModel):
    """Base DTO: reject unknown keys to block mass-assignment of admin fields."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def sanitize_text(value: str) -> str:
    """Strip all HTML/JS tags before any persistence (stored-XSS defense)."""
    return bleach.clean(value, tags=[], attributes={}, strip=True).strip()


# ── Auth / Users ──────────────────────────────────────────────


class TokenResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    access_token: str
    token_type: str = "bearer"
    role: str
    username: str
    full_name: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int
    username: str
    email: str
    full_name: str
    phone: Optional[str] = None
    role: Role
    is_active: bool
    last_login: Optional[datetime] = None
    job_title: Optional[str] = None
    department: Optional[str] = None
    bio: Optional[str] = None
    avatar_url: Optional[str] = None


class ProfileUpdate(StrictModel):
    """Self-service profile. full_name / email / phone are intentionally absent."""

    job_title: Optional[str] = Field(default=None, max_length=128)
    department: Optional[str] = Field(default=None, max_length=128)
    bio: Optional[str] = Field(default=None, max_length=500)

    @field_validator("job_title", "department", "bio")
    @classmethod
    def clean_optional(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = sanitize_text(v)
        return cleaned or None


class PasswordChange(StrictModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=4, max_length=128)

    @field_validator("new_password")
    @classmethod
    def password_no_space(cls, v: str) -> str:
        if any(ch.isspace() for ch in v):
            raise ValueError("Password must not contain whitespace")
        return v


class UserCreate(StrictModel):
    """Admin create-user body. is_active / id / hashed_password intentionally absent."""

    username: str = Field(min_length=3, max_length=64)
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=128)
    password: str = Field(min_length=8, max_length=128)
    role: Role

    @field_validator("username")
    @classmethod
    def username_pattern(cls, v: str) -> str:
        v = sanitize_text(v)
        if not _USERNAME_RE.match(v):
            raise ValueError("Username must be 3–64 chars: letters, digits, . _ -")
        return v

    @field_validator("full_name")
    @classmethod
    def clean_name(cls, v: str) -> str:
        return sanitize_text(v)

    @field_validator("password")
    @classmethod
    def password_strength(cls, v: str) -> str:
        if any(ch.isspace() for ch in v):
            raise ValueError("Password must not contain whitespace")
        return v


# ── Ingestion ─────────────────────────────────────────────────


class IngestAlert(StrictModel):
    """Sensor ingest DTO. queue / ai_score / status / assignee_id are server-controlled."""

    external_id: Optional[str] = Field(default=None, max_length=128)
    source_engine: str = Field(pattern="^(wazuh|suricata)$")
    event_type: str = Field(min_length=1, max_length=128)
    severity: Severity
    source_ip: Optional[str] = Field(default=None, max_length=64)
    dest_ip: Optional[str] = Field(default=None, max_length=64)
    hostname: Optional[str] = Field(default=None, max_length=255)
    raw_payload: dict[str, Any] = Field(default_factory=dict)

    @field_validator("external_id")
    @classmethod
    def clean_external_id(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = sanitize_text(v)
        if not _EXTERNAL_ID_RE.match(v):
            raise ValueError("Invalid external_id format")
        return v

    @field_validator("event_type")
    @classmethod
    def clean_event(cls, v: str) -> str:
        return sanitize_text(v)

    @field_validator("hostname")
    @classmethod
    def clean_hostname(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = sanitize_text(v)
        if not _HOSTNAME_RE.match(v):
            raise ValueError("Invalid hostname")
        return v

    @field_validator("source_ip", "dest_ip")
    @classmethod
    def validate_ip(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = sanitize_text(v)
        if not _IP_RE.match(v):
            raise ValueError("IP must be a valid IPv4 address")
        return v

    @field_validator("raw_payload")
    @classmethod
    def limit_payload(cls, v: dict[str, Any]) -> dict[str, Any]:
        if len(v) > 50:
            raise ValueError("raw_payload may contain at most 50 keys")
        return v


# ── Alert mutations ───────────────────────────────────────────


class AlertNoteCreate(StrictModel):
    body: str = Field(min_length=10, max_length=4000)

    @field_validator("body")
    @classmethod
    def clean_body(cls, v: str) -> str:
        cleaned = sanitize_text(v)
        if len(cleaned) < 10:
            raise ValueError("Justification note must be at least 10 characters")
        return cleaned


class ClassifyAlert(StrictModel):
    """Triage classify body. status/queue/ai_score/role forbidden via extra=forbid."""

    classification: Classification
    note: str = Field(min_length=10, max_length=4000)

    @field_validator("note")
    @classmethod
    def clean_note(cls, v: str) -> str:
        cleaned = sanitize_text(v)
        if len(cleaned) < 10:
            raise ValueError("Justification note is required (min 10 characters)")
        return cleaned


class EscalateAlert(StrictModel):
    note: str = Field(min_length=10, max_length=4000)

    @field_validator("note")
    @classmethod
    def clean_note(cls, v: str) -> str:
        cleaned = sanitize_text(v)
        if len(cleaned) < 10:
            raise ValueError("Escalation note is required (min 10 characters)")
        return cleaned


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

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


class NoteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int
    body: str
    author_id: int
    author_name: Optional[str] = None
    created_at: datetime


class AuditOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int
    timestamp: datetime
    actor_username: Optional[str]
    actor_role: Optional[str]
    action: str
    resource_type: str
    resource_id: Optional[str]
    details: dict[str, Any]
    ip_address: Optional[str]


class MetricsOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    open_incidents: int
    escalated: int
    classified_today: int
    mttr_minutes: float
    analyst_utilization: dict[str, int]
    by_severity: dict[str, int]
    by_classification: dict[str, int]
    total_alerts: int


class SeverityReportRow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    severity: str
    total: int
    solved: int
    open: int


class AnalystReportOut(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tier: str
    total: int
    solved: int
    open: int
    by_severity: list[SeverityReportRow]
    recent_solved: list[AlertOut]


class MachineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: int
    hostname: str
    display_name: str
    os_type: str
    os_version: Optional[str]
    ip_address: str
    agent_id: Optional[str]
    status: str
    last_seen: Optional[datetime]
    department: Optional[str]


class MachineCreate(StrictModel):
    """Admin register a monitored endpoint / host."""

    hostname: str = Field(min_length=1, max_length=255)
    display_name: str = Field(min_length=1, max_length=255)
    os_type: str = Field(min_length=2, max_length=64)
    os_version: Optional[str] = Field(default=None, max_length=128)
    ip_address: str = Field(min_length=3, max_length=64)
    agent_id: Optional[str] = Field(default=None, max_length=128)
    department: Optional[str] = Field(default=None, max_length=128)
    status: str = Field(default="online", max_length=16)

    @field_validator("hostname")
    @classmethod
    def hostname_ok(cls, v: str) -> str:
        v = sanitize_text(v)
        if not _HOSTNAME_RE.match(v):
            raise ValueError("Invalid hostname")
        return v

    @field_validator("display_name", "os_type", "ip_address")
    @classmethod
    def clean_required(cls, v: str) -> str:
        return sanitize_text(v)

    @field_validator("os_version", "agent_id", "department")
    @classmethod
    def clean_optional(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = sanitize_text(v)
        return cleaned or None

    @field_validator("status")
    @classmethod
    def status_ok(cls, v: str) -> str:
        allowed = {"online", "offline", "degraded"}
        key = sanitize_text(v).lower()
        if key not in allowed:
            raise ValueError("status must be online, offline, or degraded")
        return key


class MachineHeartbeat(StrictModel):
    """Agent heartbeat / auto-registration payload (X-API-Key protected)."""

    hostname: str = Field(min_length=1, max_length=255)
    display_name: Optional[str] = Field(default=None, max_length=255)
    os_type: str = Field(default="windows_11", min_length=2, max_length=64)
    os_version: Optional[str] = Field(default=None, max_length=128)
    ip_address: Optional[str] = Field(default=None, max_length=64)
    agent_id: Optional[str] = Field(default=None, max_length=128)
    department: Optional[str] = Field(default=None, max_length=128)

    @field_validator("hostname")
    @classmethod
    def hb_hostname_ok(cls, v: str) -> str:
        v = sanitize_text(v)
        if not _HOSTNAME_RE.match(v):
            raise ValueError("Invalid hostname")
        return v

    @field_validator("display_name", "os_type", "os_version", "agent_id", "department")
    @classmethod
    def hb_clean_optional(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        cleaned = sanitize_text(v)
        return cleaned or None

    @field_validator("ip_address")
    @classmethod
    def hb_validate_ip(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        v = sanitize_text(v)
        if not _IP_RE.match(v):
            raise ValueError("IP must be a valid IPv4 address")
        return v


class UserRoleUpdate(StrictModel):
    """Admin promote / demote a user role."""

    role: Role


class AlertSearchParams(StrictModel):
    """Sanitized search filters — prevents XSS/injection via query string."""

    status: Optional[str] = Field(default=None, max_length=32)
    severity: Optional[str] = Field(default=None, max_length=16)
    source_ip: Optional[str] = Field(default=None, max_length=64)
    event_type: Optional[str] = Field(default=None, max_length=128)
    q: Optional[str] = Field(default=None, max_length=128)
    limit: int = Field(default=100, ge=1, le=500)

    @field_validator("status", "severity", "source_ip", "event_type", "q")
    @classmethod
    def clean_filters(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        return sanitize_text(v)
