"""Add review queue for conversation-derived memory facts.

Revision ID: add_memori_pending_facts
Revises: add_graph_chunk_mappings
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "add_memori_pending_facts"
down_revision = "add_graph_chunk_mappings"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "memori_pending_facts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("entity_id", sa.Integer(), nullable=False),
        sa.Column("conversation_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("importance_score", sa.Float(), server_default="5.0", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["entity_id"], ["memori_entities.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["conversation_id"], ["conversations.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "entity_id",
            "content_hash",
            name="uq_memori_pending_fact_entity_content",
        ),
    )
    op.create_index(
        "idx_memori_pending_facts_entity",
        "memori_pending_facts",
        ["entity_id"],
    )
    op.create_index(
        "idx_memori_pending_facts_created",
        "memori_pending_facts",
        ["created_at"],
    )


def downgrade() -> None:
    op.drop_index("idx_memori_pending_facts_created", table_name="memori_pending_facts")
    op.drop_index("idx_memori_pending_facts_entity", table_name="memori_pending_facts")
    op.drop_table("memori_pending_facts")
