"""Content-free execution telemetry; separate from answer quality and billing."""
from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, Float, Index, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.models import Base


class AIExecutionSpan(Base):
    __tablename__ = "ai_execution_spans"

    span_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    trace_id: Mapped[str] = mapped_column(String(36), nullable=False)
    parent_span_id: Mapped[str | None] = mapped_column(String(32))
    instance_id: Mapped[str] = mapped_column(String(32), nullable=False)
    surface: Mapped[str] = mapped_column(String(16), nullable=False)
    operation: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)
    error_code: Mapped[str] = mapped_column(String(24), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[float | None] = mapped_column(Float)

    __table_args__ = (
        Index("idx_ai_execution_trace", "trace_id", "started_at", "span_id"),
        Index("idx_ai_execution_time", "started_at"),
        CheckConstraint("surface IN ('chat','agent','group','notebook','study')", name="ck_ai_execution_surface"),
        CheckConstraint("operation IN ('completion','stream','adapter','tool')", name="ck_ai_execution_operation"),
        CheckConstraint("status IN ('running','succeeded','failed','cancelled')", name="ck_ai_execution_status"),
        CheckConstraint("duration_ms IS NULL OR (duration_ms >= 0 AND duration_ms <= 86400000)", name="ck_ai_execution_duration"),
    )


class AIExecutionInstance(Base):
    __tablename__ = "ai_execution_instances"

    instance_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    queued: Mapped[int] = mapped_column(Integer, nullable=False)
    dropped: Mapped[int] = mapped_column(BigInteger, nullable=False)
    write_failures: Mapped[int] = mapped_column(BigInteger, nullable=False)
    __table_args__ = (CheckConstraint("queued >= 0 AND dropped >= 0 AND write_failures >= 0", name="ck_ai_instance_counts"),)


class AIExecutionAlert(Base):
    __tablename__ = "ai_execution_alerts"

    alert_key: Mapped[str] = mapped_column(String(120), primary_key=True)
    window_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    surface: Mapped[str] = mapped_column(String(16), nullable=False)
    operation: Mapped[str] = mapped_column(String(16), nullable=False)
    kind: Mapped[str] = mapped_column(String(24), nullable=False)
    observed: Mapped[float] = mapped_column(Float, nullable=False)
    threshold: Mapped[float] = mapped_column(Float, nullable=False)
    sample_count: Mapped[int] = mapped_column(Integer, nullable=False)
    acknowledged_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    __table_args__ = (Index("idx_ai_alert_time", "window_start"),)


class AIExecutionMaintenance(Base):
    __tablename__ = "ai_execution_maintenance"

    key: Mapped[str] = mapped_column(String(16), primary_key=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    spans_deleted: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    alerts_deleted: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    instances_deleted: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
