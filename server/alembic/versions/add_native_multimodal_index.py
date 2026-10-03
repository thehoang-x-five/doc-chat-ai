"""Add native multimodal assets, embeddings and capability state.

Revision ID: native_multimodal_index_v1
Revises: agent_recovery_lease_v1
"""

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql


revision = "native_multimodal_index_v1"
down_revision = "agent_recovery_lease_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "multimodal_assets",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_version_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("parent_chunk_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("asset_key", sa.String(160), nullable=False),
        sa.Column("modality", sa.String(20), nullable=False),
        sa.Column("object_key", sa.String(500)),
        sa.Column("mime_type", sa.String(100)),
        sa.Column("search_text", sa.Text(), nullable=False, server_default=""),
        sa.Column("locator_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("source_metadata", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="ready"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["document_version_id"], ["document_versions.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["parent_chunk_id"], ["chunks.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "document_version_id", "asset_key", name="uq_multimodal_asset_version_key"
        ),
    )
    op.create_index(
        "idx_multimodal_assets_version_modality",
        "multimodal_assets",
        ["document_version_id", "modality"],
    )
    op.create_index(
        "idx_multimodal_assets_parent_chunk", "multimodal_assets", ["parent_chunk_id"]
    )

    op.create_table(
        "multimodal_asset_embeddings",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("asset_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("model_name", sa.String(255), nullable=False),
        sa.Column("native_dimension", sa.Integer(), nullable=False),
        sa.Column("storage_dimension", sa.Integer(), nullable=False, server_default="768"),
        sa.Column("embedding", Vector(768), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(["asset_id"], ["multimodal_assets.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "asset_id", "model_name", name="uq_multimodal_asset_embedding_model"
        ),
    )
    op.create_index(
        "idx_multimodal_asset_embeddings_model",
        "multimodal_asset_embeddings",
        ["model_name"],
    )
    op.execute(
        "CREATE INDEX idx_multimodal_asset_embeddings_cosine "
        "ON multimodal_asset_embeddings USING hnsw (embedding vector_cosine_ops)"
    )

    op.create_table(
        "document_index_capabilities",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("document_version_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("capability", sa.String(30), nullable=False),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("model_name", sa.String(255)),
        sa.Column("item_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("error_code", sa.String(100)),
        sa.Column("details_json", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.ForeignKeyConstraint(
            ["document_version_id"], ["document_versions.id"], ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "document_version_id", "capability", name="uq_document_index_capability"
        ),
    )
    op.create_index(
        "idx_document_index_capabilities_status",
        "document_index_capabilities",
        ["capability", "status"],
    )


def downgrade() -> None:
    op.drop_index(
        "idx_document_index_capabilities_status",
        table_name="document_index_capabilities",
    )
    op.drop_table("document_index_capabilities")
    op.execute("DROP INDEX IF EXISTS idx_multimodal_asset_embeddings_cosine")
    op.drop_index(
        "idx_multimodal_asset_embeddings_model",
        table_name="multimodal_asset_embeddings",
    )
    op.drop_table("multimodal_asset_embeddings")
    op.drop_index("idx_multimodal_assets_parent_chunk", table_name="multimodal_assets")
    op.drop_index(
        "idx_multimodal_assets_version_modality", table_name="multimodal_assets"
    )
    op.drop_table("multimodal_assets")
