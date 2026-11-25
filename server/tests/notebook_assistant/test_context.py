"""Page-scoped old-episode recall with actual storage and labelled provider doubles."""
import asyncio
import hashlib
import json
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import select, update

from app.db.models import NotebookAssistantThread, NotebookAssistantTurn, Document
from app.schemas.notebook_assistant import NotebookAssistantSend
from app.services.study.notebook_assistant_service import NotebookAssistantError
from tests.notebook_assistant.test_sources import service, source


@pytest.mark.asyncio
async def test_200_page_turns_recall_old_decision_without_other_page_or_personal_memory(isolated_scope, provider):
    scope = isolated_scope
    async with scope.sessions() as db:
        thread = NotebookAssistantThread(owner_id=scope.user_id, workspace_id=scope.workspace_id,
            page_key=scope.draft_key, revision=200, reset_revision=0)
        other = NotebookAssistantThread(owner_id=scope.user_id, workspace_id=scope.workspace_id,
            page_key=f"draft-{uuid4()}", revision=1, reset_revision=0)
        db.add_all([thread, other])
        await db.flush()
        for index in range(200):
            db.add(NotebookAssistantTurn(thread_id=thread.id, revision=index + 1,
                idempotency_hash=f"{index:064x}", request_hash="a" * 64, page_hash="b" * 64,
                question="ORCHID project decision" if index == 5 else f"Unrelated practice {index}",
                answer="ORCHID uses SQLite offline." if index == 5 else "A completed exercise.",
                model="fixture", provider="fixture", evidence_json={}))
        db.add(NotebookAssistantTurn(thread_id=other.id, revision=1, idempotency_hash="c" * 64,
            request_hash="d" * 64, page_hash="b" * 64, question="ORCHID project decision",
            answer="FOREIGN-PAGE-SECRET", model="fixture", provider="fixture", evidence_json={}))
        await db.commit()
        api = service(scope, db, provider)
        data = NotebookAssistantSend(workspace_id=scope.workspace_id, question="What was the ORCHID project decision?",
            page_content="Current writing page", expected_revision=200, idempotency_key=str(uuid4()))
        result = await api.send(data)
        prompt = json.dumps(provider.calls[0]["messages"])
        assert "ORCHID uses SQLite offline" in prompt and "FOREIGN-PAGE-SECRET" not in prompt
        assert len(provider.calls[0]["messages"]) <= 26
        context = result.messages[1].quality["context_usage"]
        assert context["candidates"] == 200 and any(item["kind"] == "episode" for item in context["items"])
        assert len(context["items"]) <= 12 and context["page_key"] == scope.draft_key
        await api.reset(201)
        provider.calls.clear()
        await api.send(data.model_copy(update={"expected_revision": 202, "idempotency_key": str(uuid4())}))
        assert "ORCHID uses SQLite offline" not in json.dumps(provider.calls[0]["messages"])


@pytest.mark.asyncio
async def test_recalled_source_revoked_during_model_blocks_commit_and_is_never_a_new_citation(isolated_scope, provider):
    from app.services.agentic.contracts import Evidence
    scope = isolated_scope
    async with scope.sessions() as db:
        doc, chunk = await source(scope, db)
        evidence = Evidence(document_id=doc.id, chunk_id=chunk.id, title=doc.title, excerpt=chunk.content,
            content_hash=hashlib.sha256(chunk.content.encode()).hexdigest(), access_scope="fixture",
            tool_name="fixture", tool_version="v1").model_dump(mode="json")
        thread = NotebookAssistantThread(owner_id=scope.user_id, workspace_id=scope.workspace_id,
            page_key=scope.draft_key, revision=1, reset_revision=0)
        db.add(thread)
        await db.flush()
        db.add(NotebookAssistantTurn(thread_id=thread.id, revision=1, idempotency_hash="a" * 64,
            request_hash="b" * 64, page_hash="c" * 64, question="Source summary", answer="There are 150 instances [1].",
            model="fixture", provider="fixture", evidence_json={"context_evidence": [evidence]}))
        await db.commit()
        thread_id = thread.id

        async def revoke():
            assert "[1]" not in json.dumps(provider.calls[-1]["messages"])
            async with scope.sessions() as other:
                await other.execute(update(Document).where(Document.id == doc.id).values(status="ARCHIVED"))
                await other.commit()

        provider.hook = revoke
        with pytest.raises(NotebookAssistantError) as caught:
            await service(scope, db, provider).send(NotebookAssistantSend(workspace_id=scope.workspace_id,
                question="Explain that summary", expected_revision=1, idempotency_key=str(uuid4())))
        assert caught.value.code == "SOURCE_UNAVAILABLE"
        assert len(list(await db.scalars(select(NotebookAssistantTurn).where(NotebookAssistantTurn.thread_id == thread_id)))) == 1


@pytest.mark.asyncio
async def test_shared_source_dependencies_allow_two_pages_to_read_without_lock_upgrade_deadlock(isolated_scope):
    from app.services.agentic.contracts import Evidence, ExecutionContext
    from app.services.study.notebook_evidence import validate_receipt
    scope = isolated_scope
    async with scope.sessions() as db:
        pairs = [await source(scope, db), await source(scope, db)]
    rows = [Evidence(document_id=doc.id, chunk_id=chunk.id, title=doc.title, excerpt=chunk.content,
        content_hash=hashlib.sha256(chunk.content.encode()).hexdigest(), access_scope="fixture",
        tool_name="fixture", tool_version="v1").model_dump(mode="json") for doc, chunk in pairs]
    ready, count = asyncio.Event(), 0

    async def reader(index):
        nonlocal count
        async with scope.sessions() as db:
            context = ExecutionContext(user_id=scope.user_id, workspace_id=scope.workspace_id, surface="notebook",
                document_ids=[pairs[index][0].id])
            await validate_receipt(db, context, {"evidence": [rows[index]], "context_evidence": [rows[1 - index]]}, lock=True)
            count += 1
            if count == 2:
                ready.set()
            await ready.wait()
            await db.commit()
    await asyncio.wait_for(asyncio.gather(reader(0), reader(1)), timeout=5)
