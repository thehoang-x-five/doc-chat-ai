"""add study practice quiz and flashcard tables

Revision ID: add_study_practice_tables
Revises: add_notifications
Create Date: 2026-07-11
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "add_study_practice_tables"
down_revision = "add_notifications"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "study_quiz_sets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("source_mode", sa.String(length=50), nullable=False, server_default="manual"),
        sa.Column("document_ids", postgresql.ARRAY(postgresql.UUID(as_uuid=True)), nullable=True, server_default="{}"),
        sa.Column("tags", postgresql.ARRAY(sa.String()), nullable=True, server_default="{}"),
        sa.Column("questions_json", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("source_chunks_json", postgresql.JSONB(), nullable=True, server_default="[]"),
        sa.Column("best_score", sa.Integer(), nullable=True),
        sa.Column("last_score", sa.Integer(), nullable=True),
        sa.Column("last_total", sa.Integer(), nullable=True),
        sa.Column("meta_json", postgresql.JSONB(), nullable=True, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("idx_study_quiz_workspace_created", "study_quiz_sets", ["workspace_id", "created_at"])
    op.create_index("idx_study_quiz_created_by", "study_quiz_sets", ["created_by"])

    op.create_table(
        "study_flashcard_decks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("source_mode", sa.String(length=50), nullable=False, server_default="manual"),
        sa.Column("document_ids", postgresql.ARRAY(postgresql.UUID(as_uuid=True)), nullable=True, server_default="{}"),
        sa.Column("tags", postgresql.ARRAY(sa.String()), nullable=True, server_default="{}"),
        sa.Column("cards_json", postgresql.JSONB(), nullable=False, server_default="[]"),
        sa.Column("source_chunks_json", postgresql.JSONB(), nullable=True, server_default="[]"),
        sa.Column("meta_json", postgresql.JSONB(), nullable=True, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("idx_study_flashcards_workspace_created", "study_flashcard_decks", ["workspace_id", "created_at"])
    op.create_index("idx_study_flashcards_created_by", "study_flashcard_decks", ["created_by"])


def downgrade() -> None:
    op.drop_index("idx_study_flashcards_created_by", table_name="study_flashcard_decks")
    op.drop_index("idx_study_flashcards_workspace_created", table_name="study_flashcard_decks")
    op.drop_table("study_flashcard_decks")
    op.drop_index("idx_study_quiz_created_by", table_name="study_quiz_sets")
    op.drop_index("idx_study_quiz_workspace_created", table_name="study_quiz_sets")
    op.drop_table("study_quiz_sets")
