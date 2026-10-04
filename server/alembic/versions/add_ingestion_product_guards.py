"""Add atomic active-document checksum deduplication.

Revision ID: ingestion_product_guards_v1
Revises: chunk_fts_index_v1
"""

from alembic import op
import sqlalchemy as sa


revision = "ingestion_product_guards_v1"
down_revision = "chunk_fts_index_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "documents",
        sa.Column("content_checksum_sha256", sa.String(length=64), nullable=True),
    )
    op.execute(
        """
        WITH ranked AS (
            SELECT d.id,
                   dv.checksum_sha256,
                   row_number() OVER (
                       PARTITION BY d.workspace_id, dv.checksum_sha256
                       ORDER BY d.created_at, d.id
                   ) AS duplicate_rank
            FROM documents d
            JOIN LATERAL (
                SELECT checksum_sha256
                FROM document_versions
                WHERE document_id = d.id AND checksum_sha256 IS NOT NULL
                ORDER BY version DESC
                LIMIT 1
            ) dv ON TRUE
            WHERE d.status NOT IN ('DELETED', 'ARCHIVED', 'FAILED')
        )
        UPDATE documents d
        SET content_checksum_sha256 = ranked.checksum_sha256
        FROM ranked
        WHERE d.id = ranked.id AND ranked.duplicate_rank = 1
        """
    )
    op.create_index(
        "uq_documents_active_workspace_checksum",
        "documents",
        ["workspace_id", "content_checksum_sha256"],
        unique=True,
        postgresql_where=sa.text(
            "content_checksum_sha256 IS NOT NULL AND "
            "status NOT IN ('DELETED', 'ARCHIVED', 'FAILED')"
        ),
    )
    op.add_column(
        "human_approvals",
        sa.Column("execution_job_id", sa.UUID(), nullable=True),
    )
    op.create_foreign_key(
        "fk_human_approvals_execution_job",
        "human_approvals",
        "jobs",
        ["execution_job_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_human_approvals_execution_job",
        "human_approvals",
        type_="foreignkey",
    )
    op.drop_column("human_approvals", "execution_job_id")
    op.drop_index("uq_documents_active_workspace_checksum", table_name="documents")
    op.drop_column("documents", "content_checksum_sha256")
