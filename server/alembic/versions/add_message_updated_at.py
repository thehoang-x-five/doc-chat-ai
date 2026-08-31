"""add message update timestamp

Revision ID: add_message_updated_at
Revises: add_transform_job_runtime
Create Date: 2026-08-17
"""

from alembic import op
import sqlalchemy as sa


revision = "add_message_updated_at"
down_revision = "add_transform_job_runtime"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "messages",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=True,
            server_default=sa.text("now()"),
        ),
    )


def downgrade() -> None:
    op.drop_column("messages", "updated_at")
