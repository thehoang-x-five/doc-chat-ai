"""add explicit memori pin state

Revision ID: add_memori_pin_state
Revises: add_study_artifacts
Create Date: 2026-07-28
"""
from alembic import op
import sqlalchemy as sa


revision = "add_memori_pin_state"
down_revision = "add_study_artifacts"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "memori_entity_facts",
        sa.Column("is_pinned", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.add_column(
        "memori_entity_facts",
        sa.Column("importance_before_pin", sa.Float(), nullable=True),
    )
    op.create_index(
        "idx_memori_entity_facts_pinned",
        "memori_entity_facts",
        ["is_pinned"],
    )
    # Preserve the state previously represented by the 10-point convention.
    op.execute(
        """
        UPDATE memori_entity_facts
        SET is_pinned = TRUE, importance_before_pin = 1.0
        WHERE importance_score >= 9.5
        """
    )


def downgrade() -> None:
    op.drop_index("idx_memori_entity_facts_pinned", table_name="memori_entity_facts")
    op.drop_column("memori_entity_facts", "importance_before_pin")
    op.drop_column("memori_entity_facts", "is_pinned")
