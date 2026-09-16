"""Remove the retired document-tag scoping mechanism.

Revision ID: remove_document_tags_v1
Revises: agentic_workflow_v1
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "remove_document_tags_v1"
down_revision = "agentic_workflow_v1"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_column("study_artifacts", "tags")
    op.drop_column("study_flashcard_decks", "tags")
    op.drop_column("study_quiz_sets", "tags")
    op.drop_column("conversations", "scope_tags")
    op.drop_column("documents", "tags")


def downgrade() -> None:
    op.add_column(
        "documents",
        sa.Column("tags", postgresql.ARRAY(sa.String()), nullable=True, server_default="{}"),
    )
    op.add_column(
        "conversations",
        sa.Column("scope_tags", postgresql.ARRAY(sa.String()), nullable=True, server_default="{}"),
    )
    for table_name in ("study_quiz_sets", "study_flashcard_decks", "study_artifacts"):
        op.add_column(
            table_name,
            sa.Column("tags", postgresql.ARRAY(sa.String()), nullable=True, server_default="{}"),
        )
