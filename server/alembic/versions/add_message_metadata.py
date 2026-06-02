"""add_message_metadata

Revision ID: add_message_metadata
Revises: 29309ad81fea, roll_conv_sum
Create Date: 2026-06-02
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = "add_message_metadata"
down_revision = ("29309ad81fea", "roll_conv_sum")
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "messages",
        sa.Column(
            "metadata",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
            server_default=sa.text("'{}'::jsonb"),
        ),
    )
    op.alter_column("messages", "metadata", server_default=None)


def downgrade():
    op.drop_column("messages", "metadata")
