"""Private notebook history, deliberately unrelated to Chat and Memori sessions."""
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import BigInteger, Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import UUID as PGUUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.models import Base


class NotebookAssistantThread(Base):
    __tablename__ = "notebook_assistant_threads"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    page_key: Mapped[str] = mapped_column(String(42), nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True, server_default="true")
    title: Mapped[str] = mapped_column(String(120), nullable=False, default="", server_default="")
    revision: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    reset_revision: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    page_hash: Mapped[str | None] = mapped_column(String(64))
    summary_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict, server_default="{}")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index("uq_notebook_assistant_default", "owner_id", "workspace_id", "page_key", unique=True, postgresql_where=text("is_default")),
        Index("idx_notebook_assistant_page", "owner_id", "workspace_id", "page_key", "created_at", "id"),
        CheckConstraint("revision >= 0 AND reset_revision >= 0 AND reset_revision <= revision", name="ck_notebook_assistant_revision"),
    )


class NotebookAssistantTurn(Base):
    __tablename__ = "notebook_assistant_turns"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    user_message_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False, default=uuid4)
    thread_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("notebook_assistant_threads.id", ondelete="CASCADE"), nullable=False)
    revision: Mapped[int] = mapped_column(BigInteger, nullable=False)
    idempotency_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    question: Mapped[str | None] = mapped_column(Text)
    answer: Mapped[str | None] = mapped_column(Text)
    page_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    model: Mapped[str] = mapped_column(String(200), nullable=False)
    provider: Mapped[str] = mapped_column(String(200), nullable=False)
    evidence_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict, server_default="{}")
    attached_image: Mapped[str | None] = mapped_column(Text)
    attachment_hash: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("thread_id", "idempotency_hash", name="uq_notebook_assistant_idempotency"),
        UniqueConstraint("thread_id", "revision", name="uq_notebook_assistant_turn_revision"),
        CheckConstraint("revision > 0", name="ck_notebook_assistant_turn_revision"),
        CheckConstraint("(question IS NULL AND answer IS NULL) OR (question IS NOT NULL AND answer IS NOT NULL AND length(question) BETWEEN 1 AND 900 AND length(answer) BETWEEN 1 AND 24000)", name="ck_notebook_assistant_completed_pair"),
    )


class NotebookEditProposal(Base):
    __tablename__ = "notebook_edit_proposals"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    thread_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("notebook_assistant_threads.id", ondelete="CASCADE"), nullable=False)
    turn_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("notebook_assistant_turns.id", ondelete="CASCADE"), nullable=False)
    request_key: Mapped[str] = mapped_column(String(64), nullable=False)
    request_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    operation: Mapped[str] = mapped_column(String(12), nullable=False)
    base_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    start: Mapped[int] = mapped_column(Integer, nullable=False)
    end: Mapped[int] = mapped_column(Integer, nullable=False)
    original: Mapped[str] = mapped_column(Text, nullable=False)
    replacement: Mapped[str] = mapped_column(Text, nullable=False)
    artifact_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict, server_default="{}")
    status: Mapped[str] = mapped_column(String(12), nullable=False, default="pending", server_default="pending")
    result_hash: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        UniqueConstraint("thread_id", "request_key", name="uq_notebook_proposal_request"),
        CheckConstraint("operation IN ('insert', 'replace', 'delete', 'comment')", name="ck_notebook_proposal_operation"),
        CheckConstraint("status IN ('pending', 'accepted', 'rejected')", name="ck_notebook_proposal_status"),
        CheckConstraint('start >= 0 AND "end" >= start AND "end" <= 60000', name="ck_notebook_proposal_anchor"),
        Index("idx_notebook_proposal_thread", "thread_id", "created_at", "id"),
    )


class NotebookPageState(Base):
    __tablename__ = "notebook_page_states"
    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    page_key: Mapped[str] = mapped_column(String(42), nullable=False)
    revision: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    page_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    anchors_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    promotion_json: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    __table_args__ = (UniqueConstraint("owner_id", "workspace_id", "page_key", name="uq_notebook_page_state"),)
