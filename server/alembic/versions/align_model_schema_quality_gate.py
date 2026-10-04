"""Align long-standing model/schema drift.

Revision ID: model_schema_quality_v1
Revises: graph_publication_fence_v1
"""

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector
from sqlalchemy.dialects import postgresql


revision = "model_schema_quality_v1"
down_revision = "graph_publication_fence_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The versioned embedding registry was created before its vector payload
    # column. Backfill any existing registry rows from their canonical chunk.
    op.add_column(
        "chunk_embeddings",
        sa.Column("embedding", Vector(768), nullable=True),
    )
    op.execute(
        """
        UPDATE chunk_embeddings AS ce
        SET embedding = c.embedding
        FROM chunks AS c
        WHERE c.id = ce.chunk_id
          AND c.embedding IS NOT NULL
        """
    )
    op.execute(
        """
        DO $$
        BEGIN
          IF EXISTS (SELECT 1 FROM chunk_embeddings WHERE embedding IS NULL) THEN
            RAISE EXCEPTION
              'Cannot backfill chunk_embeddings.embedding from canonical chunks';
          END IF;
        END $$
        """
    )
    op.alter_column(
        "chunk_embeddings",
        "embedding",
        existing_type=Vector(768),
        nullable=False,
    )
    op.alter_column(
        "conversation_summaries",
        "meta_json",
        existing_type=sa.JSON(),
        type_=postgresql.JSONB(astext_type=sa.Text()),
        existing_nullable=True,
        postgresql_using="meta_json::jsonb",
    )

    conversation_columns = {
        column["name"] for column in sa.inspect(op.get_bind()).get_columns("conversations")
    }
    if "is_pinned" not in conversation_columns:
        op.add_column(
            "conversations",
            sa.Column(
                "is_pinned",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            ),
        )
        op.alter_column(
            "conversations",
            "is_pinned",
            existing_type=sa.Boolean(),
            server_default=None,
        )
    else:
        op.execute("UPDATE conversations SET is_pinned = FALSE WHERE is_pinned IS NULL")
        op.alter_column(
            "conversations", "is_pinned", existing_type=sa.Boolean(), nullable=False
        )
    if "is_archived" not in conversation_columns:
        op.add_column(
            "conversations",
            sa.Column(
                "is_archived",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            ),
        )
        op.alter_column(
            "conversations",
            "is_archived",
            existing_type=sa.Boolean(),
            server_default=None,
        )
    else:
        op.execute("UPDATE conversations SET is_archived = FALSE WHERE is_archived IS NULL")
        op.alter_column(
            "conversations", "is_archived", existing_type=sa.Boolean(), nullable=False
        )
    if "note" not in conversation_columns:
        op.add_column("conversations", sa.Column("note", sa.Text(), nullable=True))

    message_columns = {
        column["name"] for column in sa.inspect(op.get_bind()).get_columns("messages")
    }
    if "attached_image" not in message_columns:
        op.add_column("messages", sa.Column("attached_image", sa.Text(), nullable=True))
    op.execute("UPDATE users SET is_active = TRUE WHERE is_active IS NULL")
    op.alter_column("users", "is_active", existing_type=sa.Boolean(), nullable=False)
    op.create_index(
        "idx_routing_adjustments_status",
        "routing_adjustments",
        ["status"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("idx_routing_adjustments_status", table_name="routing_adjustments")
    op.alter_column("users", "is_active", existing_type=sa.Boolean(), nullable=True)
    op.drop_column("messages", "attached_image")
    op.drop_column("conversations", "note")
    op.drop_column("conversations", "is_archived")
    op.drop_column("conversations", "is_pinned")
    op.alter_column(
        "conversation_summaries",
        "meta_json",
        existing_type=postgresql.JSONB(astext_type=sa.Text()),
        type_=sa.JSON(),
        existing_nullable=True,
        postgresql_using="meta_json::json",
    )
    op.drop_column("chunk_embeddings", "embedding")
