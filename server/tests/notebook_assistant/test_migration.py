"""Offline head plus opt-in additive migration roundtrip in a separate database."""
import ast
import importlib.util
import os
from pathlib import Path
from uuid import uuid4

import pytest


def test_single_additive_migration_head():
    directory = Path(__file__).resolve().parents[2] / "alembic/versions"
    revisions, referenced = {}, set()
    for path in directory.glob("*.py"):
        values = {}
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
            for target in targets:
                if isinstance(target, ast.Name) and target.id in {"revision", "down_revision"}:
                    values[target.id] = ast.literal_eval(node.value)
        if "revision" in values:
            parents = values.get("down_revision")
            revisions[values["revision"]] = parents
            referenced.update([parents] if isinstance(parents, str) else parents or [])
    assert set(revisions) - referenced == {"team_task_store_v1"}
    assert revisions["team_task_store_v1"] == "execution_store_v1"
    assert revisions["execution_store_v1"] == "notebook_workspace_v1"
    assert revisions["notebook_workspace_v1"] == "scoped_context_v2"
    assert revisions["scoped_context_v2"] == "notebook_evidence_v1"
    assert revisions["notebook_evidence_v1"] == "notebook_assistant_v1"
    assert revisions["notebook_assistant_v1"] == "reviewed_agent_memory_v1"


@pytest.mark.asyncio
async def test_additive_upgrade_downgrade_in_separate_migration_database(monkeypatch):
    import sqlalchemy as sa
    from sqlalchemy.dialects.postgresql import UUID
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy.schema import CreateSchema

    url = os.environ.get("NOTEBOOK_ASSISTANT_MIGRATION_DATABASE_URL")
    if not url:
        pytest.skip("Set NOTEBOOK_ASSISTANT_MIGRATION_DATABASE_URL to a separate notebook_assistant_migration_* database")
    parsed = sa.engine.make_url(url)
    if parsed.drivername != "postgresql+asyncpg" or not (parsed.database or "").startswith("notebook_assistant_migration_"):
        pytest.fail("Migration roundtrip requires a separate notebook_assistant_migration_* database")
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    engine = create_async_engine(url)
    schema = "notebook_migration_" + uuid4().hex
    def roundtrip(connection):
        connection.execute(CreateSchema(schema))
        quoted = connection.dialect.identifier_preparer.quote(schema)
        connection.execute(sa.text(f"SET LOCAL search_path TO {quoted}"))
        baseline = sa.MetaData()
        sa.Table("users", baseline, sa.Column("id", UUID(as_uuid=True), primary_key=True))
        sa.Table("workspaces", baseline, sa.Column("id", UUID(as_uuid=True), primary_key=True))
        marker = sa.Table("legacy_marker", baseline, sa.Column("id", sa.Integer(), primary_key=True))
        baseline.create_all(connection)
        connection.execute(marker.insert().values(id=7))
        before = set(sa.inspect(connection).get_table_names(schema=schema))
        path = Path(__file__).resolve().parents[2] / "alembic/versions/add_notebook_assistant.py"
        spec = importlib.util.spec_from_file_location("notebook_migration_under_test", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        monkeypatch.setattr(module, "op", Operations(MigrationContext.configure(connection)))
        module.upgrade()
        assert set(sa.inspect(connection).get_table_names(schema=schema)) == before | {"notebook_assistant_threads", "notebook_assistant_turns"}
        assert connection.scalar(sa.select(marker.c.id)) == 7
        evidence_path = Path(__file__).resolve().parents[2] / "alembic/versions/add_notebook_evidence.py"
        evidence_spec = importlib.util.spec_from_file_location("notebook_evidence_migration_under_test", evidence_path)
        evidence_module = importlib.util.module_from_spec(evidence_spec)
        evidence_spec.loader.exec_module(evidence_module)
        monkeypatch.setattr(evidence_module, "op", Operations(MigrationContext.configure(connection)))
        evidence_module.upgrade()
        columns = {column["name"]: column for column in sa.inspect(connection).get_columns("notebook_assistant_turns", schema=schema)}
        assert columns["evidence_json"]["nullable"] is False
        assert connection.scalar(sa.select(marker.c.id)) == 7
        evidence_module.downgrade()
        assert "evidence_json" not in {column["name"] for column in sa.inspect(connection).get_columns("notebook_assistant_turns", schema=schema)}
        module.downgrade()
        assert set(sa.inspect(connection).get_table_names(schema=schema)) == before
        assert connection.scalar(sa.select(marker.c.id)) == 7
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            try:
                await connection.run_sync(roundtrip)
            finally:
                await transaction.rollback()
    finally:
        await engine.dispose()
