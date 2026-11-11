"""Keep independently developed Agent/preferences branches upgradeable together."""

from pathlib import Path
import os
import runpy
import subprocess

import pytest


ROOT = Path(__file__).resolve().parents[1]


def alembic(*args):
    # The migration directory is also named alembic; invoke the installed CLI
    # instead of importing the local migration package as the library.
    env = dict(os.environ)
    env.pop("PYTHONPATH", None)
    result = subprocess.run(["alembic", *args], cwd=ROOT, env=env, capture_output=True, text=True, check=True)
    return result.stdout


def test_migrations_have_one_head():
    assert len(alembic("heads").splitlines()) == 1


def test_agent_preferences_merge_preserves_both_parent_revisions():
    revision = runpy.run_path(str(ROOT / "alembic/versions/merge_agents_personal_preferences.py"))
    assert set(revision["down_revision"]) == {"dynamic_agent_definitions_v1", "personal_preferences_v1"}


@pytest.mark.parametrize("parent", ["dynamic_agent_definitions_v1", "personal_preferences_v1"])
def test_current_head_is_reachable_from_either_feature_branch(parent):
    assert "agents_preferences_merge_v1" in alembic("history", "-r", f"{parent}:head")
