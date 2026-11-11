"""Persist conversation collaboration configuration.

Revision ID: conversation_agent_groups_v1
Revises: agents_preferences_merge_v1
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "conversation_agent_groups_v1"
down_revision = "agents_preferences_merge_v1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "conversation_agent_groups",
        sa.Column("conversation_id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("owner_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("revision", sa.Integer(), nullable=False),
        sa.Column("config_json", postgresql.JSONB(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["conversation_id", "workspace_id"], ["conversations.id", "conversations.workspace_id"], name="fk_agent_group_conversation_scope", ondelete="CASCADE"),
        sa.CheckConstraint("revision >= 1", name="ck_agent_group_revision"),
    )
    op.create_index("idx_agent_groups_owner", "conversation_agent_groups", ["workspace_id", "owner_id"])


def downgrade():
    op.drop_table("conversation_agent_groups")
