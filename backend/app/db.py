import os
from datetime import datetime, timezone
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import Boolean, DateTime, Float, Integer, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./pulseops_local.db")
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(DATABASE_URL, connect_args=connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


class Deployment(Base):
    __tablename__ = "deployments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    service_name: Mapped[str] = mapped_column(String(100), index=True)
    version: Mapped[str] = mapped_column(String(40))
    commit_sha: Mapped[str] = mapped_column(String(40))
    status: Mapped[str] = mapped_column(String(30))  # active | rollback_target | rolled_back
    error_rate_pct: Mapped[float] = mapped_column(Float, default=0.2)
    p95_latency_ms: Mapped[int] = mapped_column(Integer, default=180)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class ApprovalAuditLog(Base):
    __tablename__ = "approval_audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    thread_id: Mapped[str] = mapped_column(String(100), index=True)
    service_name: Mapped[str] = mapped_column(String(100))
    action: Mapped[str] = mapped_column(String(80))
    approved: Mapped[bool] = mapped_column(Boolean)
    operator_note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


def init_db_and_seed() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        existing = db.scalars(select(Deployment).where(Deployment.service_name == "checkout-api")).all()
        if not existing:
            db.add_all([
                Deployment(
                    service_name="checkout-api",
                    version="v2.4.1",
                    commit_sha="8f3a19c",
                    status="active",
                    error_rate_pct=9.4,
                    p95_latency_ms=1480,
                ),
                Deployment(
                    service_name="checkout-api",
                    version="v2.4.0",
                    commit_sha="3c91d04",
                    status="rollback_target",
                    error_rate_pct=0.2,
                    p95_latency_ms=190,
                ),
                Deployment(
                    service_name="payments-worker",
                    version="v1.9.2",
                    commit_sha="7d10e42",
                    status="active",
                    error_rate_pct=4.1,
                    p95_latency_ms=920,
                ),
                Deployment(
                    service_name="payments-worker",
                    version="v1.9.1",
                    commit_sha="1a88c09",
                    status="rollback_target",
                    error_rate_pct=0.1,
                    p95_latency_ms=210,
                ),
            ])
            db.commit()


def apply_rollback_in_db(service_name: str, target_version: str, thread_id: str, note: str = "") -> dict:
    with SessionLocal() as db:
        rows = db.scalars(select(Deployment).where(Deployment.service_name == service_name)).all()
        if not rows:
            return {"rolled_back": False, "error": f"Unknown service: {service_name}"}

        target_found = False
        for row in rows:
            if row.version == target_version:
                row.status = "active"
                row.error_rate_pct = 0.2
                row.p95_latency_ms = 195
                row.updated_at = datetime.now(timezone.utc)
                target_found = True
            elif row.status == "active":
                row.status = "rolled_back"
                row.updated_at = datetime.now(timezone.utc)

        if not target_found:
            return {"rolled_back": False, "error": f"Target version {target_version} not found"}

        db.add(
            ApprovalAuditLog(
                thread_id=thread_id,
                service_name=service_name,
                action=f"rollback_to_{target_version}",
                approved=True,
                operator_note=note or "Approved via PulseOps HITL gate",
            )
        )
        db.commit()
        return {
            "rolled_back": True,
            "service_name": service_name,
            "active_version": target_version,
            "post_rollback_error_rate_pct": 0.2,
        }


def log_rejection_in_db(service_name: str, action: str, thread_id: str, note: str = "") -> None:
    with SessionLocal() as db:
        db.add(
            ApprovalAuditLog(
                thread_id=thread_id,
                service_name=service_name,
                action=action,
                approved=False,
                operator_note=note or "Rejected by operator",
            )
        )
        db.commit()