"""Notebook-only fixtures. Use --confcutdir=tests/notebook_assistant.

DB tests require an explicitly supplied, migrated isolated PostgreSQL database.
They never use DATABASE_URL or a default database, and own all seeded rows.
"""
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
import pytest_asyncio

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ["DEBUG"] = "false"


@pytest.fixture(autouse=True)
def isolated_import_storage(tmp_path, monkeypatch):
    # API package imports initialize the credential store; never open a shared store in these tests.
    from app.core.config import settings
    monkeypatch.setattr(settings, "STORAGE_DIR", str(tmp_path))


class ProviderDouble:
    def __init__(self):
        self.calls = []
        self.answer = "A completed notebook answer."
        self.model = "notebook-test-model"
        self.hook = None

    async def generate_completion(self, messages, **kwargs):
        self.calls.append({"messages": messages, **kwargs})
        if self.hook is not None:
            await self.hook()
        return self.answer, "notebook-test-provider", self.model


@pytest.fixture
def provider():
    return ProviderDouble()


@pytest.fixture
def no_provider_scope(monkeypatch):
    from app.services.study import notebook_assistant_service as module

    @asynccontextmanager
    async def scope(db, user):
        yield

    monkeypatch.setattr(module, "study_user_ai_scope", scope)


@pytest.fixture
def guard(monkeypatch):
    from app.services.study.notebook_assistant_service import NotebookAssistantService

    result = SimpleNamespace(passed=True, violations=[], sanitized_text=None)
    value = SimpleNamespace(config={"input_rails": [], "output_rails": []},
        check_input=AsyncMock(return_value=result), check_output=AsyncMock(return_value=result))
    monkeypatch.setattr(NotebookAssistantService, "_guardrails", staticmethod(lambda: value))
    return value


@pytest_asyncio.fixture
async def isolated_scope(no_provider_scope, guard):
    from sqlalchemy import delete, text
    from sqlalchemy.engine import make_url
    from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
    from sqlalchemy.pool import NullPool
    from app.db.models import MemoriEntity, MemoriEntityFact, RefreshToken, User, Workspace, WorkspaceUser

    url = os.environ.get("NOTEBOOK_ASSISTANT_TEST_DATABASE_URL") or os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set NOTEBOOK_ASSISTANT_TEST_DATABASE_URL explicitly; no database default is permitted")
    parsed = make_url(url)
    if parsed.drivername != "postgresql+asyncpg" or not (parsed.database or "").startswith(("agent_review_", "notebook_assistant_test_")):
        pytest.fail("Notebook tests require an explicitly isolated agent_review_* or notebook_assistant_test_* PostgreSQL database")
    engine = create_async_engine(url, poolclass=NullPool)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    user_id, other_id, workspace_id, second_workspace_id, session_id, other_session_id = [uuid4() for _ in range(6)]
    seeded = False
    try:
        async with sessions() as db:
            assert await db.scalar(text("SELECT to_regclass('notebook_assistant_turns') IS NOT NULL")), "Apply notebook_assistant_v1 to the isolated DB before running"
            db.add_all([User(id=user_id, email=f"notebook-{user_id}@example.invalid", password_hash="not-a-password", is_active=True),
                        User(id=other_id, email=f"notebook-{other_id}@example.invalid", password_hash="not-a-password", is_active=True)])
            await db.flush()
            db.add_all([Workspace(id=workspace_id, name="Notebook isolated fixture", owner_id=user_id),
                        Workspace(id=second_workspace_id, name="Notebook second fixture", owner_id=user_id)])
            await db.flush()
            db.add_all([WorkspaceUser(workspace_id=workspace_id, user_id=user_id, role="OWNER"),
                        WorkspaceUser(workspace_id=workspace_id, user_id=other_id, role="VIEWER"),
                        WorkspaceUser(workspace_id=second_workspace_id, user_id=user_id, role="OWNER"),
                        RefreshToken(id=session_id, user_id=user_id, token_hash=str(uuid4()), expires_at=datetime.now(timezone.utc) + timedelta(hours=1)),
                        RefreshToken(id=other_session_id, user_id=other_id, token_hash=str(uuid4()), expires_at=datetime.now(timezone.utc) + timedelta(hours=1))])
            entity = MemoriEntity(external_id=str(user_id), workspace_id=workspace_id)
            other_entity = MemoriEntity(external_id=str(other_id), workspace_id=workspace_id)
            db.add_all([entity, other_entity])
            await db.flush()
            note = MemoriEntityFact(entity_id=entity.id, content="Owned saved notebook", memory_type="study", source_type="manual")
            other_note = MemoriEntityFact(entity_id=other_entity.id, content="Private other notebook", memory_type="study", source_type="manual")
            memory = MemoriEntityFact(entity_id=entity.id, content="Not a study page", memory_type="memory", source_type="manual")
            db.add_all([note, other_note, memory])
            await db.commit()
            seeded = True
            value = SimpleNamespace(sessions=sessions, user_id=user_id, other_id=other_id, workspace_id=workspace_id,
                second_workspace_id=second_workspace_id, session_id=session_id, other_session_id=other_session_id,
                note_id=note.id, other_note_id=other_note.id, memory_id=memory.id, entity_id=entity.id,
                draft_key=f"draft-{uuid4()}")
        yield value
    finally:
        if seeded:
            async with sessions() as db:
                await db.execute(delete(Workspace).where(Workspace.id.in_([workspace_id, second_workspace_id])))
                await db.execute(delete(User).where(User.id.in_([user_id, other_id])))
                await db.commit()
        await engine.dispose()
