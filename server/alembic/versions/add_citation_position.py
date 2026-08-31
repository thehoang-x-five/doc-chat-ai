"""Persist citation display order per assistant message.

Revision ID: add_citation_position
Revises: add_message_updated_at
"""

from alembic import op
import sqlalchemy as sa


revision = "add_citation_position"
down_revision = "add_message_updated_at"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "citations",
        sa.Column("position", sa.Integer(), server_default="0", nullable=False),
    )
    op.execute(
        """
        WITH ranked AS (
            SELECT id,
                   ROW_NUMBER() OVER (
                       PARTITION BY message_id
                       ORDER BY created_at ASC, id ASC
                   ) AS source_position
            FROM citations
        )
        UPDATE citations
        SET position = ranked.source_position
        FROM ranked
        WHERE citations.id = ranked.id
        """
    )


def downgrade() -> None:
    op.drop_column("citations", "position")
