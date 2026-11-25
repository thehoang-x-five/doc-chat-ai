"""Additive upgrade/erasure-guard/downgrade on an isolated temporary schema."""
import importlib.util
import os
from pathlib import Path
from uuid import uuid4

import pytest
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB


@pytest.mark.asyncio
async def test_scoped_context_upgrade_roundtrip_preserves_legacy_and_immutable_audit():
    import alembic
    from importlib.metadata import distribution
    package_path = str(distribution('alembic').locate_file('alembic'))
    if package_path not in alembic.__path__:
        alembic.__path__.append(package_path)
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy.ext.asyncio import create_async_engine
    url = os.environ.get('NOTEBOOK_ASSISTANT_MIGRATION_DATABASE_URL')
    if not url:
        pytest.skip('Explicit isolated migration database required')
    assert sa.engine.make_url(url).database.startswith('notebook_assistant_migration_')
    engine = create_async_engine(url)
    schema = 'scoped_upgrade_' + uuid4().hex
    def check(connection):
        connection.execute(sa.text('CREATE EXTENSION IF NOT EXISTS vector'))
        connection.execute(sa.schema.CreateSchema(schema))
        connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}", public'))
        metadata = sa.MetaData()
        entry = sa.Table('agent_memory_entries', metadata,
            sa.Column('id', UUID(as_uuid=True), primary_key=True), sa.Column('status', sa.String(20)),
            sa.Column('revision', sa.Integer), sa.Column('content_hash', sa.String(64)), sa.Column('content', sa.Text),
            sa.Column('provenance_json', JSONB), sa.Column('expires_at', sa.DateTime(timezone=True)))
        audit = sa.Table('agent_memory_audit', metadata,
            sa.Column('id', UUID(as_uuid=True), primary_key=True), sa.Column('entry_id', UUID(as_uuid=True)),
            sa.Column('revision', sa.Integer), sa.Column('action', sa.String(20)), sa.Column('content_hash', sa.String(64)))
        sa.Table('notebook_assistant_threads', metadata, sa.Column('id', UUID(as_uuid=True), primary_key=True))
        sa.Table('notebook_assistant_turns', metadata, sa.Column('id', UUID(as_uuid=True), primary_key=True))
        metadata.create_all(connection)
        connection.execute(sa.text("CREATE FUNCTION prevent_agent_memory_audit_update() RETURNS trigger AS $$ BEGIN RAISE EXCEPTION 'immutable'; END; $$ LANGUAGE plpgsql"))
        connection.execute(sa.text('CREATE TRIGGER immutable_agent_memory_audit BEFORE UPDATE ON agent_memory_audit FOR EACH ROW EXECUTE FUNCTION prevent_agent_memory_audit_update()'))
        key, audit_id = uuid4(), uuid4()
        connection.execute(entry.insert().values(id=key, revision=1, status='approved', content='Legacy setting',
            content_hash='a'*64, provenance_json={'source':'manual'}))
        connection.execute(audit.insert().values(id=audit_id, entry_id=key, revision=1, action='create', content_hash='a'*64))
        path = Path(__file__).resolve().parents[2] / 'alembic/versions/add_scoped_memory_notebook_context.py'
        spec = importlib.util.spec_from_file_location('scoped_upgrade_under_test', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.op = Operations(MigrationContext.configure(connection))
        module.upgrade()
        assert connection.scalar(sa.select(entry.c.content)) == 'Legacy setting'
        snapshot = {'content':'Legacy setting', 'content_hash':'a'*64, 'status':'approved', 'provenance':{'source':'manual'}, 'expires_at':None}
        table = sa.Table('agent_memory_audit', sa.MetaData(), autoload_with=connection)
        connection.execute(table.update().where(table.c.id == audit_id).values(snapshot_json=snapshot))
        with pytest.raises(sa.exc.DBAPIError):
            with connection.begin_nested():
                connection.execute(table.update().where(table.c.id == audit_id).values(action='forged'))
        with pytest.raises(sa.exc.DBAPIError):
            with connection.begin_nested():
                connection.execute(table.update().where(table.c.id == audit_id).values(snapshot_json={**snapshot,'content':'forged'}))
        connection.execute(entry.update().where(entry.c.id == key).values(status='deleted', content=''))
        connection.execute(table.update().where(table.c.id == audit_id).values(snapshot_json={}))
        assert connection.scalar(sa.select(table.c.snapshot_json)) == {}
        assert 'attachment_hash' in {row['name'] for row in sa.inspect(connection).get_columns('notebook_assistant_turns', schema=schema)}
        module.downgrade()
        assert 'snapshot_json' not in {row['name'] for row in sa.inspect(connection).get_columns('agent_memory_audit', schema=schema)}
        assert connection.scalar(sa.select(entry.c.status)) == 'deleted'
        assert 'agent_memory_embeddings' not in sa.inspect(connection).get_table_names(schema=schema)
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            try:
                await connection.run_sync(check)
            finally:
                await transaction.rollback()
    finally:
        await engine.dispose()
