"""Explicit personal display and notification preferences.

Revision ID: personal_preferences_v1
Revises: learning_planner_v1
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as pg

revision = "personal_preferences_v1"
down_revision = "learning_planner_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table("user_preferences",
        sa.Column("user_id", pg.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("settings_json", pg.JSONB(), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade():
    op.drop_table("user_preferences")
