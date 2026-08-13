"""add google auth user fields

Revision ID: add_google_auth_user_fields
Revises: add_user_admin_and_message_audit
Create Date: 2026-07-02
"""
from alembic import op
import sqlalchemy as sa


revision = "add_google_auth_user_fields"
down_revision = "add_user_admin_and_message_audit"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("google_id", sa.String(length=255), nullable=True))
    op.add_column("users", sa.Column("avatar_url", sa.String(length=500), nullable=True))
    op.create_index("ix_users_google_id", "users", ["google_id"], unique=True)


def downgrade() -> None:
    op.drop_index("ix_users_google_id", table_name="users")
    op.drop_column("users", "avatar_url")
    op.drop_column("users", "google_id")
