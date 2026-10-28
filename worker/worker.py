"""AI Triage Worker — consumes Redis queue and re-scores alerts asynchronously."""

import json
import os
import time
from datetime import datetime

import redis
from sqlalchemy import JSON, Column, DateTime, Float, Integer, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from triage import score_alert

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://sentinel:sentinel_secure_pass@db:5432/sentinelai",
)
REDIS_URL = os.getenv("REDIS_URL", "redis://redis:6379/0")


class Base(DeclarativeBase):
    pass


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True)
    event_type = Column(String(128))
    severity = Column(String(32))
    source_ip = Column(String(64))
    raw_payload = Column(JSON)
    ai_score = Column(Float)
    ai_reasoning = Column(Text)
    ai_recommendation = Column(String(64))
    updated_at = Column(DateTime)


engine = create_engine(DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine)


def process_alert(alert_id: int) -> None:
    db = SessionLocal()
    try:
        alert = db.query(Alert).filter(Alert.id == alert_id).first()
        if not alert:
            print(f"[worker] alert {alert_id} not found")
            return

        severity = alert.severity.value if hasattr(alert.severity, "value") else str(alert.severity)
        payload = alert.raw_payload or {}
        score, reasoning, recommendation = score_alert(
            event_type=alert.event_type or "",
            severity=severity,
            source_ip=alert.source_ip,
            raw_payload=payload if isinstance(payload, dict) else {},
        )
        # Slight async refinement stamp
        reasoning = f"[AI Worker] {reasoning}"
        alert.ai_score = score
        alert.ai_reasoning = reasoning
        alert.ai_recommendation = recommendation
        alert.updated_at = datetime.utcnow()
        db.commit()
        print(f"[worker] rescored alert {alert_id} -> {score}% ({recommendation})")
    finally:
        db.close()


def main() -> None:
    print("[worker] SentinelAI Triage Worker starting...")
    r = None
    while r is None:
        try:
            r = redis.from_url(REDIS_URL)
            r.ping()
            print("[worker] connected to Redis")
        except Exception as exc:
            print(f"[worker] waiting for Redis: {exc}")
            time.sleep(2)

    while True:
        try:
            item = r.brpop("triage_queue", timeout=5)
            if not item:
                # Periodically rescore any unscored alerts (wait until web creates schema)
                db = SessionLocal()
                try:
                    pending = (
                        db.query(Alert)
                        .filter(Alert.ai_score.is_(None))
                        .limit(10)
                        .all()
                    )
                    ids = [a.id for a in pending]
                except Exception as exc:
                    db.rollback()
                    print(f"[worker] waiting for schema: {exc}")
                    time.sleep(5)
                    continue
                finally:
                    db.close()
                for aid in ids:
                    process_alert(aid)
                continue

            _, raw = item
            alert_id = int(raw.decode() if isinstance(raw, bytes) else raw)
            process_alert(alert_id)
        except Exception as exc:
            print(f"[worker] error: {exc}")
            time.sleep(2)


if __name__ == "__main__":
    main()
