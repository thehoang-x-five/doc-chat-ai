"""Real scoped PostgreSQL sources; retrieval/model doubles are labelled as such."""
import hashlib
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select, update

from app.db.models import Document, DocumentVersion, Chunk, NotebookAssistantTurn, NotebookAssistantThread
from app.schemas.notebook_assistant import NotebookAssistantSend
from app.services.agentic.contracts import VerificationResult
from app.services.agents.critic_agent import CriticVerificationAgent
from app.services.study.notebook_assistant_service import NotebookAssistantService, NotebookAssistantError, request_hash


async def source(scope, db, *, foreign=False):
    doc = Document(workspace_id=scope.second_workspace_id if foreign else scope.workspace_id,
        title="fixture.json", doc_type="json", source="upload", status="READY_ENRICHED")
    db.add(doc)
    await db.flush()
    version = DocumentVersion(document_id=doc.id, version=1, original_file_key="isolated-fixture")
    db.add(version)
    await db.flush()
    chunk = Chunk(document_version_id=version.id, chunk_index=0, content="The Iris dataset contains 150 instances.")
    db.add(chunk)
    await db.commit()
    return doc, chunk


def request(scope, ids=(), **changes):
    return NotebookAssistantSend(workspace_id=scope.workspace_id, question="According to the document, how many Iris instances?",
        page_content="Draft: Iris has 999 instances. This page is not verified.", document_ids=list(ids),
        expected_revision=0, idempotency_key=str(uuid4()), **changes)


def service(scope, db, provider):
    return NotebookAssistantService(db, user_id=scope.user_id, workspace_id=scope.workspace_id,
        session_id=scope.session_id, page_key=scope.draft_key, manager=provider)


@pytest.mark.asyncio
async def test_empty_selection_never_retrieves_and_legacy_hash_is_stable(isolated_scope, provider, monkeypatch):
    scope = isolated_scope
    retrieve = AsyncMock(side_effect=AssertionError("No workspace-wide retrieval"))
    from app.services.agentic.adapters.retrieval_tools import HybridRetriever
    monkeypatch.setattr(HybridRetriever, "retrieve", retrieve)
    data = request(scope).model_copy(update={"question": "Explain this page"})
    assert data.thread_id is None
    legacy = data.model_dump(mode="json", exclude={"idempotency_key", "document_ids", "has_image", "image_data", "image_mime_type", "thread_id"})
    assert request_hash(data) == hashlib.sha256(json.dumps(legacy, sort_keys=True,
        ensure_ascii=True, separators=(",", ":")).encode()).hexdigest()
    async with scope.sessions() as db:
        saved = await service(scope, db, provider).send(data)
        assert saved.messages[1].quality["basis"] == "background"
        assert saved.messages[1].quality["context_basis"] == "user_page_unverified"
        assert saved.messages[1].citations == []
    retrieve.assert_not_awaited()


@pytest.mark.asyncio
async def test_requested_document_receipt_survives_reload_and_reset_purges_copy(isolated_scope, provider, no_provider_scope, guard):
    from app.db.models import StudyArtifact
    scope = isolated_scope
    provider.answer = '# Practice\n\nStart by checking your result.'
    data = request(scope).model_copy(update={'question': 'Create report.docx'})
    async with scope.sessions() as db:
        saved = await service(scope, db, provider).send(data)
        file = saved.messages[1].document_files[0]
        turn = await db.get(NotebookAssistantTurn, saved.messages[1].id)
        await db.refresh(turn)
        assert turn.evidence_json['document_files'][0] == file
        assert await db.get(StudyArtifact, UUID(file['artifact_id']))
        await service(scope, db, provider).reset(saved.revision)
        assert await db.get(StudyArtifact, UUID(file['artifact_id'])) is None


@pytest.mark.asyncio
@pytest.mark.parametrize('state', ['error', 'unavailable'])
async def test_unavailable_review_does_not_package_a_notebook_error_as_a_file(isolated_scope, provider, monkeypatch, state):
    from app.db.models import StudyArtifact
    from app.services.agentic.adapters.retrieval_tools import HybridRetriever
    from app.services.conversation.evidence_policy import publish_answer
    scope = isolated_scope
    async with scope.sessions() as db:
        doc, chunk = await source(scope, db)
        monkeypatch.setattr(HybridRetriever, 'retrieve', AsyncMock(return_value=[SimpleNamespace(
            document_id=doc.id, chunk_id=chunk.id, document_title=doc.title, content=chunk.content, score=.9)]))
        async def unavailable_review(**kwargs):
            value = publish_answer(question=kwargs['question'], draft=kwargs['draft'], evidence=kwargs['evidence'],
                verification_failed=state == 'error', retrieval_state='unavailable' if state == 'unavailable' else 'ok')
            return value, None, {}
        monkeypatch.setattr('app.services.conversation.evidence_review.review_answer', unavailable_review)
        provider.answer = 'The Iris dataset contains 150 instances [1].'
        saved = await service(scope, db, provider).send(request(scope, [doc.id]).model_copy(
            update={'question': 'Create report.docx according to the document'}))
        assert saved.messages[1].document_files == []
        assert saved.messages[1].document_file_error == 'FILE_ANSWER_UNAVAILABLE'
        assert await db.scalar(select(StudyArtifact.id).where(StudyArtifact.workspace_id == scope.workspace_id)) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("case", ["foreign", "missing", "archived"])
async def test_invalid_selection_denied_before_provider(isolated_scope, provider, case):
    scope = isolated_scope
    async with scope.sessions() as db:
        doc, _ = await source(scope, db, foreign=case == "foreign")
        if case == "archived":
            doc.status = "ARCHIVED"
            await db.commit()
        with pytest.raises(NotebookAssistantError) as error:
            await service(scope, db, provider).send(request(scope, [uuid4() if case == "missing" else doc.id]))
        assert error.value.code == "SOURCE_UNAVAILABLE"
        assert provider.calls == []


@pytest.mark.asyncio
@pytest.mark.parametrize("revoke", [False, True, "chunk_changed"])
async def test_shared_retrieval_review_citations_replay_reset_and_revocation(isolated_scope, provider, monkeypatch, revoke):
    from app.services.agentic.adapters.retrieval_tools import HybridRetriever
    scope = isolated_scope
    async with scope.sessions() as db:
        doc, chunk = await source(scope, db)
        retrieve = AsyncMock(return_value=[SimpleNamespace(document_id=doc.id, chunk_id=chunk.id,
            document_title=doc.title, content=chunk.content, score=.9)])
        monkeypatch.setattr(HybridRetriever, "retrieve", retrieve)
        reviewed = []

        async def verify(self, **kwargs):
            reviewed.append(kwargs)
            claims = CriticVerificationAgent.draft_claims(kwargs["draft"], kwargs["evidence"])
            if revoke:
                async with scope.sessions() as other:
                    if revoke == "chunk_changed":
                        await other.execute(update(Chunk).where(Chunk.id == chunk.id).values(content="Changed source: 999 instances"))
                    else:
                        await other.execute(update(Document).where(Document.id == doc.id).values(status="ARCHIVED"))
                    await other.commit()
            return VerificationResult(action="accept", claims=[{"claim_id": claim.id,
                "status": "supported", "confidence": .9, "evidence_ids": [kwargs["evidence"][0].id]}
                for claim in claims]), "notebook-test-provider", provider.model

        monkeypatch.setattr(CriticVerificationAgent, "verify", verify)
        provider.answer = "The Iris dataset contains 150 instances [1]."
        data = request(scope, [doc.id], model=provider.model)
        api = service(scope, db, provider)
        if revoke:
            with pytest.raises(NotebookAssistantError) as caught:
                await api.send(data)
            assert caught.value.code == "SOURCE_UNAVAILABLE"
            assert await db.scalar(select(NotebookAssistantTurn.id).join(NotebookAssistantThread).where(
                NotebookAssistantThread.owner_id == scope.user_id, NotebookAssistantThread.page_key == scope.draft_key)) is None
            return
        saved = await api.send(data)
        assert reviewed and saved.messages[1].content == provider.answer
        assert saved.messages[1].citations[0]["chunk_id"] == str(chunk.id)
        assert "999" not in reviewed[0]["evidence"][0].excerpt
        assert retrieve.await_args.kwargs["document_ids"] == [doc.id]
        assert (await api.send(data)).replayed
        assert len(provider.calls) == 1
        assert (await api.history()).messages[-1].citations == saved.messages[1].citations
        assert "authorized_sources" in provider.calls[0]["messages"][-1]["content"]
        await db.rollback()
        doc.status = "ARCHIVED"
        await db.commit()
        unavailable = await api.history()
        assert unavailable.revision == 1
        assert unavailable.messages[-1].content == "" and unavailable.messages[-1].citations == []
        assert unavailable.messages[-1].quality["source_unavailable"] is True
        await db.rollback()
        provider.answer = "A fresh page-only explanation."
        await api.send(data.model_copy(update={"question": "Explain paragraph clarity", "page_content": "A new page",
            "document_ids": [], "expected_revision": 1, "idempotency_key": str(uuid4())}))
        assert "150" not in json.dumps(provider.calls[-1]["messages"])
        await api.reset(2)
        assert (await db.get(NotebookAssistantTurn, saved.messages[1].id)).evidence_json == {}
