import enum
from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    JSON,
    Index,
)
from sqlalchemy.orm import relationship

from app.database import Base


class Role(str, enum.Enum):
    ADMIN = "admin"
    L1 = "l1"
    L2 = "l2"
    L3 = "l3"
    AUDITOR = "auditor"


class AlertStatus(str, enum.Enum):
    NEW = "new"
    IN_REVIEW = "in_review"
    ESCALATED = "escalated"
    CLASSIFIED = "classified"
    CLOSED = "closed"


class Classification(str, enum.Enum):
    TP = "TP"
    FP = "FP"
    TN = "TN"
    FN = "FN"


class Severity(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(255), unique=True, nullable=False)
    full_name = Column(String(128), nullable=False)
    phone = Column(String(32), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(Role), nullable=False, index=True)
    is_active = Column(Boolean, default=True)
    failed_login_attempts = Column(Integer, default=0)
    locked_until = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    # Self-service profile (name / email / phone are locked for self-edit)
    job_title = Column(String(128), nullable=True)
    department = Column(String(128), nullable=True)
    bio = Column(Text, nullable=True)
    avatar_path = Column(String(255), nullable=True)

    notes = relationship("AlertNote", back_populates="author")
    assignments = relationship("Alert", back_populates="assignee", foreign_keys="Alert.assignee_id")

    @property
    def avatar_url(self) -> str | None:
        if not self.avatar_path:
            return None
        name = self.avatar_path.rsplit("/", 1)[-1]
        return f"/static/avatars/{name}"


class Alert(Base):
    __tablename__ = "alerts"
    __table_args__ = (
        Index("ix_alerts_status_severity", "status", "severity"),
    )

    id = Column(Integer, primary_key=True, index=True)
    external_id = Column(String(128), unique=True, nullable=True, index=True)
    source_engine = Column(String(32), nullable=False)  # wazuh | suricata
    event_type = Column(String(128), nullable=False)
    severity = Column(Enum(Severity), nullable=False, index=True)
    source_ip = Column(String(64), nullable=True, index=True)
    dest_ip = Column(String(64), nullable=True)
    hostname = Column(String(255), nullable=True)
    raw_payload = Column(JSON, nullable=False, default=dict)
    status = Column(Enum(AlertStatus), default=AlertStatus.NEW, index=True)
    queue = Column(String(16), default="l1", index=True)  # l1 | l2 | l3
    ai_score = Column(Float, nullable=True)
    ai_reasoning = Column(Text, nullable=True)
    ai_recommendation = Column(String(64), nullable=True)
    classification = Column(Enum(Classification), nullable=True)
    assignee_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    classified_at = Column(DateTime, nullable=True)
    classified_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    assignee = relationship("User", foreign_keys=[assignee_id], back_populates="assignments")
    notes = relationship("AlertNote", back_populates="alert", cascade="all, delete-orphan")


class AlertNote(Base):
    __tablename__ = "alert_notes"

    id = Column(Integer, primary_key=True)
    alert_id = Column(Integer, ForeignKey("alerts.id"), nullable=False, index=True)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    body = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    alert = relationship("Alert", back_populates="notes")
    author = relationship("User", back_populates="notes")


class AuditLog(Base):
    """Append-only WORM audit trail. UPDATE/DELETE revoked at DB level."""

    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True)
    timestamp = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    actor_id = Column(Integer, nullable=True)
    actor_username = Column(String(64), nullable=True)
    actor_role = Column(String(32), nullable=True)
    action = Column(String(64), nullable=False, index=True)
    resource_type = Column(String(64), nullable=False)
    resource_id = Column(String(64), nullable=True)
    details = Column(JSON, nullable=False, default=dict)
    ip_address = Column(String(64), nullable=True)
    user_agent = Column(String(512), nullable=True)


class ApiKey(Base):
    __tablename__ = "api_keys"

    id = Column(Integer, primary_key=True)
    name = Column(String(128), nullable=False)
    key_hash = Column(String(255), nullable=False, unique=True)
    engine = Column(String(32), nullable=False)
    is_active = Column(Boolean, default=True)
    created_by_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_used_at = Column(DateTime, nullable=True)


class MachineStatus(str, enum.Enum):
    ONLINE = "online"
    OFFLINE = "offline"
    DEGRADED = "degraded"


class Machine(Base):
    """Admin-visible endpoint / host inventory (Windows Server, Win11, etc.)."""

    __tablename__ = "machines"

    id = Column(Integer, primary_key=True)
    hostname = Column(String(255), unique=True, nullable=False, index=True)
    display_name = Column(String(255), nullable=False)
    os_type = Column(String(64), nullable=False)  # windows_server, windows_11, linux, ...
    os_version = Column(String(128), nullable=True)
    ip_address = Column(String(64), nullable=False, index=True)
    agent_id = Column(String(128), nullable=True)
    status = Column(Enum(MachineStatus), default=MachineStatus.ONLINE, index=True)
    last_seen = Column(DateTime, default=datetime.utcnow)
    department = Column(String(128), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
