"""Add workspace-scoped LightRAG to canonical chunk mappings.

Revision ID: add_graph_chunk_mappings
Revises: add_citation_position
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "add_graph_chunk_mappings"
down_revision = "add_citation_position"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "graph_chunk_mappings",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_version_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("chunk_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("lightrag_chunk_id", sa.String(length=255), nullable=False),
        sa.Column("source_path", sa.String(length=500), nullable=True),
        sa.Column("match_score", sa.Float(), server_default="0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_id"], ["documents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["document_version_id"], ["document_versions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["chunk_id"], ["chunks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "workspace_id",
            "lightrag_chunk_id",
            name="uq_graph_chunk_mapping_workspace_chunk",
        ),
    )
    op.create_index(
        "idx_graph_chunk_mapping_document",
        "graph_chunk_mappings",
        ["document_id"],
    )
    op.create_index(
        "idx_graph_chunk_mapping_chunk",
        "graph_chunk_mappings",
        ["chunk_id"],
    )


def downgrade() -> None:
    op.drop_index("idx_graph_chunk_mapping_chunk", table_name="graph_chunk_mappings")
    op.drop_index("idx_graph_chunk_mapping_document", table_name="graph_chunk_mappings")
    op.drop_table("graph_chunk_mappings")
