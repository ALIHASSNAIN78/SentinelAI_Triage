"""Initialize schema and demo users / sample alerts."""

from datetime import datetime, timedelta
import time

from sqlalchemy.exc import OperationalError

from app.auth import hash_password
from app.database import Base, SessionLocal, engine, enforce_worm_audit
from app.models import Alert, AlertStatus, Machine, MachineStatus, Role, Severity, User
from app.services.routing import route_for_severity
from app.services.triage import score_alert


DEMO_USERS = [
    ("admin", "admin@sentinel.local", "Platform Admin", "Admin@1234", Role.ADMIN),
    ("l1.analyst", "l1@sentinel.local", "Sara Khan (L1)", "Analyst@1234", Role.L1),
    ("l2.analyst", "l2@sentinel.local", "Omar Riaz (L2)", "Analyst@1234", Role.L2),
    ("l3.manager", "l3@sentinel.local", "Nadia Malik (L3)", "Manager@1234", Role.L3),
    ("auditor", "auditor@sentinel.local", "External Auditor", "Audit@1234", Role.AUDITOR),
]

SAMPLE_MACHINES = [
    {
        "hostname": "DC01-SRV",
        "display_name": "Domain Controller 01",
        "os_type": "windows_server",
        "os_version": "Windows Server 2022 Datacenter",
        "ip_address": "10.0.0.10",
        "agent_id": "wazuh-agent-dc01",
        "status": MachineStatus.ONLINE,
        "department": "Infrastructure",
    },
    {
        "hostname": "FS01-SRV",
        "display_name": "File Server 01",
        "os_type": "windows_server",
        "os_version": "Windows Server 2019 Standard",
        "ip_address": "10.0.5.10",
        "agent_id": "wazuh-agent-fs01",
        "status": MachineStatus.ONLINE,
        "department": "Infrastructure",
    },
    {
        "hostname": "WS-FINANCE-07",
        "display_name": "Finance Workstation 07",
        "os_type": "windows_11",
        "os_version": "Windows 11 Pro 23H2",
        "ip_address": "10.0.2.15",
        "agent_id": "wazuh-agent-07",
        "status": MachineStatus.ONLINE,
        "department": "Finance",
    },
    {
        "hostname": "WS-HR-03",
        "display_name": "HR Laptop 03",
        "os_type": "windows_11",
        "os_version": "Windows 11 Enterprise",
        "ip_address": "10.0.2.33",
        "agent_id": "wazuh-agent-hr03",
        "status": MachineStatus.DEGRADED,
        "department": "HR",
    },
    {
        "hostname": "WS-DEV-12",
        "display_name": "Developer PC 12",
        "os_type": "windows_11",
        "os_version": "Windows 11 Pro",
        "ip_address": "10.0.1.22",
        "agent_id": "wazuh-agent-dev12",
        "status": MachineStatus.ONLINE,
        "department": "Engineering",
    },
    {
        "hostname": "EXCH-SRV",
        "display_name": "Exchange Mail Server",
        "os_type": "windows_server",
        "os_version": "Windows Server 2022",
        "ip_address": "10.0.0.25",
        "agent_id": "wazuh-agent-exch",
        "status": MachineStatus.OFFLINE,
        "department": "Infrastructure",
    },
    {
        "hostname": "JUMPBOX-02",
        "display_name": "Admin Jump Box",
        "os_type": "windows_server",
        "os_version": "Windows Server 2022 Core",
        "ip_address": "10.0.4.9",
        "agent_id": "wazuh-agent-jump02",
        "status": MachineStatus.ONLINE,
        "department": "SOC",
    },
    {
        "hostname": "WS-EXEC-01",
        "display_name": "Executive Laptop",
        "os_type": "windows_11",
        "os_version": "Windows 11 Pro",
        "ip_address": "10.0.8.4",
        "agent_id": "wazuh-agent-exec01",
        "status": MachineStatus.ONLINE,
        "department": "Executive",
    },
]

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


def seed() -> None:
    wait_for_db()
    # checkfirst=True skips existing tables/indexes (safe on restart)
    Base.metadata.create_all(bind=engine, checkfirst=True)
    with engine.begin() as conn:
        try:
            enforce_worm_audit(conn)
        except Exception:
            pass

    db = SessionLocal()
    try:
        for username, email, full_name, password, role in DEMO_USERS:
            existing = db.query(User).filter(User.username == username).first()
            if not existing:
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
