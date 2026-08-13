"""scope memori entities by workspace

Revision ID: scope_memori_workspace
Revises: add_memori_pin_state
Create Date: 2026-07-28
"""
from alembic import op


revision = "scope_memori_workspace"
down_revision = "add_memori_pin_state"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_index(
        "ix_memori_entities_external_id",
        "memori_entities",
    )
    op.create_index(
        "ix_memori_entities_external_id",
        "memori_entities",
        ["external_id"],
        unique=False,
    )
    op.create_unique_constraint(
        "uq_memori_entities_external_workspace",
        "memori_entities",
        ["external_id", "workspace_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_memori_entities_external_workspace",
        "memori_entities",
        type_="unique",
    )
    op.drop_index(
        "ix_memori_entities_external_id",
        "memori_entities",
    )
    op.create_index(
        "ix_memori_entities_external_id",
        "memori_entities",
        ["external_id"],
        unique=True,
    )
