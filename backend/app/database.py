from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from app.config import settings

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def enforce_worm_audit(connection):
    """Revoke UPDATE/DELETE on audit_logs for application role (WORM)."""
    connection.execute(
        text(
            """
            DO $$
            BEGIN
              IF EXISTS (
                SELECT 1 FROM information_schema.tables
                WHERE table_name = 'audit_logs'
              ) THEN
                REVOKE UPDATE, DELETE ON audit_logs FROM PUBLIC;
                REVOKE UPDATE, DELETE ON audit_logs FROM sentinel;
              END IF;
            END $$;
            """
        )
    )
