"""Versioned display identity for independent Agent speakers."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "agent_appearance_v1"
down_revision = "agent_markdown_skills_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("agent_definitions", sa.Column("appearance_json", postgresql.JSONB(),
        nullable=False, server_default=sa.text("'{}'::jsonb")))


def downgrade():
    op.drop_column("agent_definitions", "appearance_json")
