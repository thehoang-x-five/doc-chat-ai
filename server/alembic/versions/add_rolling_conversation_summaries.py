"""Add rolling conversation summary fields.

Revision ID: roll_conv_sum
Revises: add_temporal_fields
Create Date: 2026-05-24
"""
from alembic import op
import sqlalchemy as sa


revision = "roll_conv_sum"
down_revision = "add_temporal_fields"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "conversation_summaries",
        sa.Column("version", sa.Integer(), nullable=False, server_default="1"),
    )
    op.add_column(
        "conversation_summaries",
        sa.Column("parent_version", sa.Integer(), nullable=True),
    )
    op.add_column(
        "conversation_summaries",
        sa.Column("is_latest", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "conversation_summaries",
        sa.Column("summary_type", sa.String(length=50), nullable=False, server_default="rolling"),
    )
    op.add_column(
        "conversation_summaries",
        sa.Column("token_count", sa.Integer(), nullable=True),
    )
    op.add_column(
        "conversation_summaries",
        sa.Column("meta_json", sa.JSON(), nullable=True, server_default=sa.text("'{}'::json")),
    )

    op.execute(
        """
        WITH ranked AS (
            SELECT id,
                   row_number() OVER (
                       PARTITION BY conversation_id
                       ORDER BY created_at ASC, id ASC
                   ) AS rn,
                   count(*) OVER (PARTITION BY conversation_id) AS total
            FROM conversation_summaries
        )
        UPDATE conversation_summaries cs
        SET version = ranked.rn,
            parent_version = CASE WHEN ranked.rn > 1 THEN ranked.rn - 1 ELSE NULL END,
            is_latest = ranked.rn = ranked.total
        FROM ranked
        WHERE cs.id = ranked.id
        """
    )

    op.create_index(
        "idx_conversation_summaries_latest",
        "conversation_summaries",
        ["conversation_id", "is_latest"],
    )
    op.create_unique_constraint(
        "uq_conversation_summary_version",
        "conversation_summaries",
        ["conversation_id", "version"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_conversation_summary_version",
        "conversation_summaries",
        type_="unique",
    )
    op.drop_index("idx_conversation_summaries_latest", table_name="conversation_summaries")
    op.drop_column("conversation_summaries", "meta_json")
    op.drop_column("conversation_summaries", "token_count")
    op.drop_column("conversation_summaries", "summary_type")
    op.drop_column("conversation_summaries", "is_latest")
    op.drop_column("conversation_summaries", "parent_version")
    op.drop_column("conversation_summaries", "version")
