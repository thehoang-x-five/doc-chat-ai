"""Merge independently developed Agent and personal-preference migrations."""

revision = "agents_preferences_merge_v1"
down_revision = ("dynamic_agent_definitions_v1", "personal_preferences_v1")
branch_labels = None
depends_on = None


def upgrade():
    pass


def downgrade():
    pass
