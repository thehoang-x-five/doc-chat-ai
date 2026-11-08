"""Notebook ownership, transaction rollback and concurrent-save contracts."""
import asyncio
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import Mock

import pytest
import pytest_asyncio
from fastapi import HTTPException
from sqlalchemy import delete, select

from app.api.v1 import study
from app.db.models import MemoriEntityFact, StudyArtifact, StudyFlashcardDeck, StudyQuizSet
from app.db.session import AsyncSessionLocal
from app.schemas.study import SaveStudyOutputToNotebookRequest
from app.services.memori.manager_service import MemoriManager


@pytest_asyncio.fixture(params=["artifact", "quiz", "flashcards"])
async def notebook_output(request, db_session, workspace_id, user_id, monkeypatch):
    kind = request.param
    model = {"artifact": StudyArtifact, "quiz": StudyQuizSet, "flashcards": StudyFlashcardDeck}[kind]
    prefix = "Notebook atomic fixture " + str(uuid4())
    extra = {"artifact_type": "summary", "content_markdown": "Owned original"} if kind == "artifact" else {
        "questions_json" if kind == "quiz" else "cards_json": []}
    row = model(workspace_id=workspace_id, created_by=user_id, title=prefix,
                meta_json={"retained_marker": prefix}, **extra)
    db_session.add(row)
    # Preexisting entity avoids conflating entity creation with output ownership.
    entity_id = await MemoriManager(db_session).get_or_create_entity(str(user_id), workspace_id)
    await db_session.commit()
    queue = Mock()
    monkeypatch.setattr("app.queue.tasks.memori_tasks.queue_memori_fact_enrichment", queue)
    value = SimpleNamespace(kind=kind, model=model, id=row.id, user=SimpleNamespace(id=user_id),
                            workspace_id=workspace_id, prefix=prefix, entity_id=entity_id, queue=queue)
    try:
        yield value
    finally:
        await db_session.rollback()
        await db_session.execute(delete(MemoriEntityFact).where(
            MemoriEntityFact.entity_id == entity_id, MemoriEntityFact.content.contains(prefix)))
        await db_session.execute(delete(model).where(model.id == value.id))
        await db_session.commit()


def payload(value, suffix="first"):
    return SaveStudyOutputToNotebookRequest(workspace_id=str(value.workspace_id), output_kind=value.kind,
        output_id=value.id, title=value.prefix, content=value.prefix + " " + suffix)


@pytest.mark.asyncio
async def test_concurrent_notebook_saves_refresh_locked_output_and_create_one_note(notebook_output, monkeypatch):
    value = notebook_output
    entered, release = asyncio.Event(), asyncio.Event()
    original = MemoriManager.add_facts
    calls = []

    async def delayed(manager, *args, **kwargs):
        calls.append(kwargs["facts"])
        if len(calls) == 1:
            entered.set()
            await asyncio.wait_for(release.wait(), timeout=5)
        return await original(manager, *args, **kwargs)

    monkeypatch.setattr(MemoriManager, "add_facts", delayed)
    async with AsyncSessionLocal() as first, AsyncSessionLocal() as second:
        # Hold a stale identity-map row: locking must also refresh its metadata.
        stale = await second.get(value.model, value.id)
        assert not stale.meta_json.get("notebook_saved")
        winner = asyncio.create_task(study.save_output_to_notebook(payload(value), first, value.user))
        await asyncio.wait_for(entered.wait(), timeout=5)
        follower = asyncio.create_task(study.save_output_to_notebook(payload(value, "changed draft"), second, value.user))
        try:
            await asyncio.sleep(0.15)
        finally:
            release.set()
        results = await asyncio.gather(winner, follower)
    assert sorted(result.already_saved for result in results) == [False, True]
    assert len(calls) == 1
    value.queue.assert_called_once()
    async with AsyncSessionLocal() as db:
        row = await db.get(value.model, value.id)
        assert row.meta_json == {"retained_marker": value.prefix, "notebook_saved": True}
        facts = list((await db.scalars(select(MemoriEntityFact).where(
            MemoriEntityFact.entity_id == value.entity_id, MemoriEntityFact.content.contains(value.prefix)))).all())
        assert len(facts) == 1 and facts[0].content == f"# {value.prefix}\n\n{value.prefix} first"
        assert facts[0].memory_type == "study" and facts[0].source_type == "study_artifact"


@pytest.mark.asyncio
async def test_notebook_failure_rolls_back_fact_and_saved_marker_together(notebook_output, monkeypatch):
    value = notebook_output
    original = MemoriManager.add_facts

    async def fail_after_flush(manager, *args, **kwargs):
        await original(manager, *args, **kwargs)
        raise RuntimeError("labelled failure before commit")

    monkeypatch.setattr(MemoriManager, "add_facts", fail_after_flush)
    async with AsyncSessionLocal() as db:
        with pytest.raises(RuntimeError, match="labelled failure"):
            await study.save_output_to_notebook(payload(value), db, value.user)
        await db.rollback()
    async with AsyncSessionLocal() as db:
        row = await db.get(value.model, value.id)
        assert row.meta_json == {"retained_marker": value.prefix}
        assert await db.scalar(select(MemoriEntityFact.id).where(
            MemoriEntityFact.entity_id == value.entity_id, MemoriEntityFact.content.contains(value.prefix))) is None
    value.queue.assert_not_called()


@pytest.mark.asyncio
async def test_notebook_unknown_output_id_never_calls_memory_writer(notebook_output):
    value = notebook_output
    missing = payload(value).model_copy(update={"output_id": uuid4()})
    async with AsyncSessionLocal() as db:
        with pytest.raises(HTTPException) as exc:
            await study.save_output_to_notebook(missing, db, value.user)
        assert exc.value.status_code == 404
    value.queue.assert_not_called()
