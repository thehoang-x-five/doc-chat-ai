"""add user admin fields and message audit

Revision ID: add_user_admin_and_message_audit
Revises: add_message_metadata
Create Date: 2026-06-26
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "add_user_admin_and_message_audit"
down_revision = "add_message_metadata"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("is_active", sa.Boolean(), nullable=True, server_default=sa.text("true")))
    op.add_column("users", sa.Column("email_verified_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("users", sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True))
    op.create_foreign_key("fk_users_created_by_users", "users", "users", ["created_by"], ["id"], ondelete="SET NULL")

    op.add_column("messages", sa.Column("created_by", postgresql.UUID(as_uuid=True), nullable=True))
    op.create_foreign_key("fk_messages_created_by_users", "messages", "users", ["created_by"], ["id"], ondelete="SET NULL")
    op.create_index("idx_messages_created_by", "messages", ["created_by"])


def downgrade() -> None:
    op.drop_index("idx_messages_created_by", table_name="messages")
    op.drop_constraint("fk_messages_created_by_users", "messages", type_="foreignkey")
    op.drop_column("messages", "created_by")

    op.drop_constraint("fk_users_created_by_users", "users", type_="foreignkey")
    op.drop_column("users", "created_by")
    op.drop_column("users", "email_verified_at")
    op.drop_column("users", "is_active")
