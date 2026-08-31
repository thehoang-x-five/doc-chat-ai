"""add durable transformation job runtime fields

Revision ID: add_transform_job_runtime
Revises: scope_memori_workspace
Create Date: 2026-08-15
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "add_transform_job_runtime"
down_revision = "scope_memori_workspace"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "jobs",
        sa.Column(
            "created_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.add_column(
        "jobs",
        sa.Column("result_json", postgresql.JSONB(), nullable=True, server_default="{}"),
    )
    op.add_column(
        "jobs",
        sa.Column("runtime_metadata_json", postgresql.JSONB(), nullable=True, server_default="{}"),
    )
    op.add_column("jobs", sa.Column("idempotency_key", sa.String(length=100), nullable=True))
    op.add_column("jobs", sa.Column("celery_task_id", sa.String(length=100), nullable=True))
    op.add_column("jobs", sa.Column("attempt", sa.Integer(), nullable=False, server_default="0"))
    op.add_column("jobs", sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="2"))
    op.add_column(
        "jobs",
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=True,
            server_default=sa.text("now()"),
        ),
    )
    op.create_index("idx_jobs_created_by", "jobs", ["created_by"])
    op.create_index("idx_jobs_type_created", "jobs", ["type", "created_at"])
    op.create_unique_constraint(
        "uq_jobs_workspace_user_idempotency",
        "jobs",
        ["workspace_id", "created_by", "idempotency_key"],
    )


def downgrade() -> None:
    op.drop_constraint("uq_jobs_workspace_user_idempotency", "jobs", type_="unique")
    op.drop_index("idx_jobs_type_created", table_name="jobs")
    op.drop_index("idx_jobs_created_by", table_name="jobs")
    op.drop_column("jobs", "updated_at")
    op.drop_column("jobs", "max_attempts")
    op.drop_column("jobs", "attempt")
    op.drop_column("jobs", "celery_task_id")
    op.drop_column("jobs", "idempotency_key")
    op.drop_column("jobs", "runtime_metadata_json")
    op.drop_column("jobs", "result_json")
    op.drop_column("jobs", "created_by")
