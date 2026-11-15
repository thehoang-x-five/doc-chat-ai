"""Private notebook history, deliberately unrelated to Chat and Memori sessions."""
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.models import Base


class NotebookAssistantThread(Base):
    __tablename__ = "notebook_assistant_threads"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    owner_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    workspace_id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    page_key: Mapped[str] = mapped_column(String(42), nullable=False)
    revision: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    reset_revision: Mapped[int] = mapped_column(BigInteger, nullable=False, default=0)
    page_hash: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        UniqueConstraint("owner_id", "workspace_id", "page_key", name="uq_notebook_assistant_scope"),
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
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("thread_id", "idempotency_hash", name="uq_notebook_assistant_idempotency"),
        UniqueConstraint("thread_id", "revision", name="uq_notebook_assistant_turn_revision"),
        CheckConstraint("revision > 0", name="ck_notebook_assistant_turn_revision"),
        CheckConstraint("(question IS NULL AND answer IS NULL) OR (question IS NOT NULL AND answer IS NOT NULL AND length(question) BETWEEN 1 AND 900 AND length(answer) BETWEEN 1 AND 24000)", name="ck_notebook_assistant_completed_pair"),
    )
