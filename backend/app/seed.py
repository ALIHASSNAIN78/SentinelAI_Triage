"""Initialize schema and demo users / sample alerts."""

from datetime import datetime, timedelta
import time

from sqlalchemy.exc import OperationalError

from app.auth import hash_password
from app.database import Base, SessionLocal, engine, enforce_worm_audit
from app.models import Alert, AlertStatus, Machine, MachineStatus, Role, Severity, User
from app.services.routing import route_for_severity
from app.services.triage import score_alert


# Temporary simple demo credentials (username == password for L1/L2/L3/admin)
DEMO_USERS = [
    ("admin", "admin@sentinel.local", "Platform Admin", "admin", Role.ADMIN),
    ("l1", "l1@sentinel.local", "Sara Khan (L1)", "l1", Role.L1),
    ("l2", "l2@sentinel.local", "Omar Riaz (L2)", "l2", Role.L2),
    ("l3", "l3@sentinel.local", "Nadia Malik (L3)", "l3", Role.L3),
    ("auditor", "auditor@sentinel.local", "External Auditor", "auditor", Role.AUDITOR),
]

# Old usernames from earlier seeds — renamed on startup
LEGACY_USERNAMES = {
    "admin": ["admin"],
    "l1": ["l1", "l1.analyst"],
    "l2": ["l2", "l2.analyst"],
    "l3": ["l3", "l3.manager"],
    "auditor": ["auditor"],
}

SAMPLE_MACHINES = []

SAMPLE_ALERTS = [
    {
        "external_id": "wazuh-1001",
        "source_engine": "wazuh",
        "event_type": "Possible ransomware file encryption pattern",
        "severity": Severity.CRITICAL,
        "source_ip": "203.0.113.45",
        "dest_ip": "10.0.2.15",
        "hostname": "ws-finance-07",
        "raw_payload": {
            "rule": "ransomware",
            "rule_level": 15,
            "description": "Multiple file rename + encrypt extensions detected",
            "agent": "wazuh-agent-07",
        },
    },
    {
        "external_id": "suricata-2002",
        "source_engine": "suricata",
        "event_type": "ET C2 beaconing HTTP pattern",
        "severity": Severity.HIGH,
        "source_ip": "10.0.1.22",
        "dest_ip": "198.51.100.8",
        "hostname": "dev-build-03",
        "raw_payload": {
            "signature": "ET MALWARE C2 Beacon",
            "rule_level": 12,
            "description": "Periodic beacon to known C2 domain",
        },
    },
    {
        "external_id": "wazuh-1003",
        "source_engine": "wazuh",
        "event_type": "Successful login from known VPN",
        "severity": Severity.LOW,
        "source_ip": "10.8.0.14",
        "dest_ip": "10.0.0.5",
        "hostname": "auth-gateway",
        "raw_payload": {
            "rule": "authentication",
            "rule_level": 3,
            "description": "Successful login informational event",
        },
    },
    {
        "external_id": "suricata-2004",
        "source_engine": "suricata",
        "event_type": "Suspicious lateral movement SMB",
        "severity": Severity.HIGH,
        "source_ip": "10.0.3.44",
        "dest_ip": "10.0.5.10",
        "hostname": "srv-files-01",
        "raw_payload": {
            "signature": "lateral movement smb",
            "rule_level": 10,
            "description": "Unusual SMB admin share access across segments",
        },
    },
    {
        "external_id": "wazuh-1005",
        "source_engine": "wazuh",
        "event_type": "Privilege escalation attempt via sudo",
        "severity": Severity.MEDIUM,
        "source_ip": "10.0.4.9",
        "dest_ip": None,
        "hostname": "jumpbox-02",
        "raw_payload": {
            "rule": "privilege",
            "rule_level": 8,
            "description": "Repeated failed sudo then successful root shell",
        },
    },
]


def wait_for_db(retries: int = 30) -> None:
    for i in range(retries):
        try:
            with engine.connect() as conn:
                conn.exec_driver_sql("SELECT 1")
            return
        except OperationalError:
            time.sleep(2)
    raise RuntimeError("Database not ready")


def ensure_profile_columns() -> None:
    """Add profile columns on existing DBs (create_all does not ALTER)."""
    stmts = [
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS phone VARCHAR(32)",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS job_title VARCHAR(128)",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS department VARCHAR(128)",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS bio TEXT",
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS avatar_path VARCHAR(255)",
    ]
    with engine.begin() as conn:
        for sql in stmts:
            conn.exec_driver_sql(sql)


def seed() -> None:
    wait_for_db()
    # checkfirst=True skips existing tables/indexes (safe on restart)
    Base.metadata.create_all(bind=engine, checkfirst=True)
    try:
        ensure_profile_columns()
    except Exception as exc:
        print(f"Profile column migrate skipped: {exc}")
    with engine.begin() as conn:
        try:
            enforce_worm_audit(conn)
        except Exception:
            pass

    db = SessionLocal()
    try:
        for username, email, full_name, password, role in DEMO_USERS:
            aliases = LEGACY_USERNAMES.get(username, [username])
            existing = (
                db.query(User)
                .filter(User.username.in_(aliases))
                .order_by(User.id.asc())
                .first()
            )
            if existing:
                # Temporary: always reset demo passwords / usernames on boot
                existing.username = username
                existing.email = email
                existing.full_name = full_name
                existing.hashed_password = hash_password(password)
                existing.role = role
                existing.is_active = True
                existing.failed_login_attempts = 0
                existing.locked_until = None
            else:
                db.add(
                    User(
                        username=username,
                        email=email,
                        full_name=full_name,
                        hashed_password=hash_password(password),
                        role=role,
                        is_active=True,
                    )
                )
        db.commit()
        print("Demo users synced: admin/admin, l1/l1, l2/l2, l3/l3")

        if db.query(Machine).count() == 0:
            for m in SAMPLE_MACHINES:
                db.add(Machine(**m, last_seen=datetime.utcnow()))
            db.commit()
            print("Seeded machine inventory.")

        if db.query(Alert).count() == 0:
            for i, sample in enumerate(SAMPLE_ALERTS):
                score, reasoning, recommendation = score_alert(
                    event_type=sample["event_type"],
                    severity=sample["severity"].value,
                    source_ip=sample["source_ip"],
                    raw_payload=sample["raw_payload"],
                )
                queue, status_val = route_for_severity(sample["severity"])
                db.add(
                    Alert(
                        **sample,
                        status=status_val,
                        queue=queue,
                        ai_score=score,
                        ai_reasoning=reasoning,
                        ai_recommendation=recommendation,
                        created_at=datetime.utcnow() - timedelta(minutes=30 - i * 5),
                    )
                )
            db.commit()
            print("Seeded demo users and sample alerts.")
        else:
            # Ensure any existing critical alerts are not stuck on L1
            moved = (
                db.query(Alert)
                .filter(Alert.severity == Severity.CRITICAL, Alert.queue == "l1")
                .update(
                    {"queue": "l2", "status": AlertStatus.ESCALATED},
                    synchronize_session=False,
                )
            )
            db.commit()
            print(f"Database already seeded. Moved {moved} critical alert(s) L1→L2.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
