"""Notebook adapters retain Markdown facts and use dedicated Chat conversations."""
from datetime import datetime
from uuid import UUID as PyUUID, uuid4

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class NotebookPageState(Base):
    __tablename__ = "notebook_page_states"
    page_id: Mapped[int] = mapped_column(ForeignKey("memori_entity_facts.id", ondelete="CASCADE"), primary_key=True)
    revision: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    blocks_json: Mapped[list] = mapped_column(JSONB, default=list, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    __table_args__ = (CheckConstraint("revision >= 1", name="ck_notebook_page_revision"),)


class NotebookThread(Base):
    __tablename__ = "notebook_threads"
    id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    workspace_id: Mapped[PyUUID] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False)
    owner_id: Mapped[PyUUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    # Keep the binding after page deletion: its private conversation must stay
    # excluded from ordinary Chat, while every read/send fails closed.
    page_id: Mapped[int | None] = mapped_column(ForeignKey("memori_entity_facts.id", ondelete="SET NULL"))
    conversation_id: Mapped[PyUUID] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"), unique=True, nullable=False)
    agent_id: Mapped[PyUUID] = mapped_column(ForeignKey("agent_definitions.id", ondelete="CASCADE"), nullable=False)
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    initial_page_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    anchor_json: Mapped[dict] = mapped_column(JSONB, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (Index("ix_notebook_threads_page_owner", "workspace_id", "owner_id", "page_id", "created_at"),)


class NotebookProposal(Base):
    __tablename__ = "notebook_proposals"
    id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    thread_id: Mapped[PyUUID] = mapped_column(ForeignKey("notebook_threads.id", ondelete="CASCADE"), nullable=False)
    creator_run_id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    creator_agent_id: Mapped[PyUUID] = mapped_column(UUID(as_uuid=True), nullable=False)
    base_revision: Mapped[int] = mapped_column(Integer, nullable=False)
    base_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    block_id: Mapped[str | None] = mapped_column(String(36))
    operation: Mapped[str] = mapped_column(String(16), nullable=False)
    markdown: Mapped[str] = mapped_column(Text, default="", nullable=False)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="pending", nullable=False)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (
        CheckConstraint("operation IN ('insert', 'replace', 'delete', 'comment')", name="ck_notebook_proposal_operation"),
        CheckConstraint("status IN ('pending', 'accepted', 'rejected')", name="ck_notebook_proposal_status"),
        Index("ix_notebook_proposals_thread", "thread_id", "created_at"),
    )
