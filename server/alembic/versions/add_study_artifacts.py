"""add generic study artifacts table

Revision ID: add_study_artifacts
Revises: add_memori_type_fields
Create Date: 2026-07-25
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "add_study_artifacts"
down_revision = "add_memori_type_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DROP TABLE IF EXISTS study_composer_versions CASCADE")
    op.create_table(
        "study_artifacts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("workspaces.id", ondelete="CASCADE"), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("artifact_type", sa.String(length=80), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("content_markdown", sa.Text(), nullable=False),
        sa.Column("source_mode", sa.String(length=50), nullable=False, server_default="manual"),
        sa.Column("document_ids", postgresql.ARRAY(postgresql.UUID(as_uuid=True)), nullable=True, server_default="{}"),
        sa.Column("tags", postgresql.ARRAY(sa.String()), nullable=True, server_default="{}"),
        sa.Column("source_chunks_json", postgresql.JSONB(), nullable=True, server_default="[]"),
        sa.Column("meta_json", postgresql.JSONB(), nullable=True, server_default="{}"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("idx_study_artifacts_workspace_created", "study_artifacts", ["workspace_id", "created_at"])
    op.create_index("idx_study_artifacts_created_by", "study_artifacts", ["created_by"])
    op.create_index("idx_study_artifacts_type", "study_artifacts", ["artifact_type"])


def downgrade() -> None:
    op.drop_index("idx_study_artifacts_type", table_name="study_artifacts")
    op.drop_index("idx_study_artifacts_created_by", table_name="study_artifacts")
    op.drop_index("idx_study_artifacts_workspace_created", table_name="study_artifacts")
    op.drop_table("study_artifacts")
