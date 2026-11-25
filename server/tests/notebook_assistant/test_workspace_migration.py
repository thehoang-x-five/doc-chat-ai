"""Transactional migration roundtrip on a uniquely owned isolated schema only."""
import importlib.util
import os
from pathlib import Path
from uuid import uuid4

import pytest
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID


@pytest.mark.asyncio
async def test_workspace_migration_preserves_legacy_and_refuses_lossy_downgrade():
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
    schema = 'notebook_workspace_' + uuid4().hex
    def check(connection):
        connection.execute(sa.schema.CreateSchema(schema))
        connection.execute(sa.text(f'SET LOCAL search_path TO "{schema}", public'))
        metadata = sa.MetaData()
        threads = sa.Table('notebook_assistant_threads', metadata,
            sa.Column('id', UUID(as_uuid=True), primary_key=True), sa.Column('owner_id', UUID(as_uuid=True), nullable=False),
            sa.Column('workspace_id', UUID(as_uuid=True), nullable=False), sa.Column('page_key', sa.String(42), nullable=False),
            sa.Column('revision', sa.BigInteger(), nullable=False), sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
            sa.UniqueConstraint('owner_id', 'workspace_id', 'page_key', name='uq_notebook_assistant_scope'))
        turns = sa.Table('notebook_assistant_turns', metadata, sa.Column('id', UUID(as_uuid=True), primary_key=True),
            sa.Column('thread_id', UUID(as_uuid=True), sa.ForeignKey('notebook_assistant_threads.id'), nullable=False),
            sa.Column('answer', sa.Text(), nullable=False))
        metadata.create_all(connection)
        legacy, turn_id, owner, workspace = [uuid4() for _ in range(4)]
        connection.execute(threads.insert().values(id=legacy, owner_id=owner, workspace_id=workspace, page_key='note-42', revision=7))
        connection.execute(turns.insert().values(id=turn_id, thread_id=legacy, answer='Historical exact answer'))
        file = Path(__file__).resolve().parents[2] / 'alembic/versions/add_notebook_threads_proposals.py'
        spec = importlib.util.spec_from_file_location('notebook_workspace_migration_under_test', file)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.op = Operations(MigrationContext.configure(connection))
        module.upgrade()
        updated = sa.Table('notebook_assistant_threads', sa.MetaData(), autoload_with=connection)
        assert connection.scalar(sa.select(updated.c.is_default).where(updated.c.id == legacy)) is True
        assert connection.scalar(sa.select(updated.c.revision).where(updated.c.id == legacy)) == 7
        assert connection.scalar(sa.select(turns.c.answer)) == 'Historical exact answer'
        extra = uuid4()
        connection.execute(updated.insert().values(id=extra, owner_id=owner, workspace_id=workspace, page_key='note-42', revision=0, is_default=False))
        with pytest.raises(RuntimeError, match='extra notebook threads'):
            module.downgrade()
        assert connection.scalar(sa.select(sa.func.count()).select_from(updated)) == 2
        with pytest.raises(sa.exc.DBAPIError):
            with connection.begin_nested():
                connection.execute(updated.insert().values(id=uuid4(), owner_id=owner, workspace_id=workspace, page_key='note-42', revision=0, is_default=True))
        connection.execute(updated.delete().where(updated.c.id == extra))
        proposals = sa.Table('notebook_edit_proposals', sa.MetaData(), autoload_with=connection)
        connection.execute(proposals.insert().values(id=uuid4(), thread_id=legacy, turn_id=turn_id, request_key='a'*64,
            request_hash='b'*64, operation='replace', base_hash='c'*64, start=0, end=3, original='old', replacement='new'))
        with pytest.raises(RuntimeError, match='proposals'):
            module.downgrade()
        connection.execute(proposals.delete())
        module.downgrade()
        assert 'is_default' not in {row['name'] for row in sa.inspect(connection).get_columns('notebook_assistant_threads', schema=schema)}
        assert connection.scalar(sa.select(turns.c.answer)) == 'Historical exact answer'
        assert connection.scalar(sa.select(threads.c.revision).where(threads.c.id == legacy)) == 7
    try:
        async with engine.connect() as connection:
            transaction = await connection.begin()
            try:
                await connection.run_sync(check)
            finally:
                await transaction.rollback()
    finally:
        await engine.dispose()
