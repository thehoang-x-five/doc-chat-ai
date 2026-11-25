"""Persistent team work, independent from private actor histories and tool inputs."""
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import ARRAY, UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.models import Base


class AgentTeamTask(Base):
    __tablename__ = "agent_team_tasks"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True)
    root_run_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("agent_runs.id", ondelete="CASCADE"), nullable=False)
    task_key: Mapped[str | None] = mapped_column(String(40))
    requester_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    requested_assignee_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    assignee_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    goal: Mapped[str] = mapped_column(Text, nullable=False)
    expected_output: Mapped[str] = mapped_column(String(1000), nullable=False)
    depends_on: Mapped[list] = mapped_column(ARRAY(PGUUID(as_uuid=True)), nullable=False, default=list, server_default="{}")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="queued")
    phase: Mapped[str] = mapped_column(String(24), nullable=False, default="queued")
    reason: Mapped[str | None] = mapped_column(String(64))
    result_exchange_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    result_event_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True))
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        UniqueConstraint("root_run_id", "task_key", name="uq_agent_team_task_key"),
        Index("idx_agent_team_tasks_root", "root_run_id", "created_at", "id"),
        CheckConstraint("status IN ('queued','running','completed','waiting_human','deferred','blocked','failed','cancelled','interrupted')", name="ck_team_task_status"),
        CheckConstraint("revision >= 1 AND cardinality(depends_on) <= 12", name="ck_team_task_revision"),
        CheckConstraint("status != 'completed' OR (result_exchange_id IS NOT NULL AND result_event_id IS NOT NULL)", name="ck_team_task_result"),
    )


class AgentTeamTaskAttempt(Base):
    __tablename__ = "agent_team_task_attempts"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    task_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("agent_team_tasks.id", ondelete="CASCADE"), nullable=False)
    actor_run_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("agent_runs.id", ondelete="CASCADE"), nullable=False)
    attempt: Mapped[int] = mapped_column(Integer, nullable=False)
    lease_token: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False, default=uuid4, unique=True)
    lease_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    heartbeat_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="active")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_code: Mapped[str | None] = mapped_column(String(64))

    __table_args__ = (
        UniqueConstraint("task_id", "attempt", name="uq_agent_team_attempt"),
        UniqueConstraint("actor_run_id", name="uq_agent_team_attempt_actor"),
        Index("uq_agent_team_active_attempt", "task_id", unique=True, postgresql_where=text("status = 'active'")),
        Index("idx_agent_team_attempt_lease", "status", "lease_expires_at"),
        CheckConstraint("attempt >= 1", name="ck_team_attempt_number"),
        CheckConstraint("status IN ('active','completed','waiting_human','deferred','failed','cancelled','interrupted')", name="ck_team_attempt_status"),
    )
