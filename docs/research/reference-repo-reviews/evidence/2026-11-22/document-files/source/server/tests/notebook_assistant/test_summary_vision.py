"""Real page-scoped summary/image persistence, provider/Critic doubles explicitly labelled."""
import json
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.db.models import NotebookAssistantThread, NotebookAssistantTurn
from app.schemas.notebook_assistant import NotebookAssistantSend
from app.services.agentic.contracts import VerificationResult
from app.services.agents.critic_agent import CriticVerificationAgent
from app.services.study.notebook_context import advance_summary
from tests.notebook_assistant.test_sources import service

PNG = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aKz8AAAAASUVORK5CYII="


@pytest.mark.asyncio
async def test_420_turn_summary_recalls_old_constraint_outside_episode_window_and_reset_erases(isolated_scope, provider):
    scope = isolated_scope
    async with scope.sessions() as db:
        thread = NotebookAssistantThread(owner_id=scope.user_id, workspace_id=scope.workspace_id,
            page_key=scope.draft_key, revision=420, reset_revision=0, summary_json={})
        db.add(thread)
        await db.flush()
        for index in range(420):
            turn = NotebookAssistantTurn(id=uuid4(), thread_id=thread.id, revision=index + 1,
                idempotency_hash=f"{index:064x}", request_hash='a' * 64, page_hash='b' * 64,
                question='Remember the ORCHID project constraint' if index == 3 else f'Practice topic {index}',
                answer='ORCHID must run offline with SQLite.' if index == 3 else 'A practice exercise.',
                model='fixture', provider='fixture', evidence_json={}, created_at=datetime.now(timezone.utc))
            db.add(turn)
            advance_summary(thread, turn)
        await db.commit()
        assert len(thread.summary_json['items']) <= 64 and PNG not in json.dumps(thread.summary_json)
        data = NotebookAssistantSend(workspace_id=scope.workspace_id, question='What is the ORCHID project constraint?',
            expected_revision=420, idempotency_key=str(uuid4()))
        api = service(scope, db, provider)
        saved = await api.send(data)
        prompt = json.dumps(provider.calls[0]['messages'])
        assert 'ORCHID must run offline with SQLite.' in prompt
        assert any(item['kind'] == 'summary' and item['revision'] == 4 for item in saved.messages[1].quality['context_usage']['items'])
        await api.reset(421)
        assert (await db.get(NotebookAssistantThread, thread.id)).summary_json == {}
        provider.calls.clear()
        await api.send(data.model_copy(update={'expected_revision': 422, 'idempotency_key': str(uuid4())}))
        assert 'ORCHID must run offline with SQLite.' not in json.dumps(provider.calls[0]['messages'])


@pytest.mark.parametrize('changes', [{'image_data': 'https://example.test/a.png', 'has_image': True},
    {'image_data': PNG, 'has_image': False, 'image_mime_type': 'image/png'},
    {'image_data': PNG, 'has_image': True, 'image_mime_type': 'image/jpeg'}, {'has_image': True}])
def test_notebook_images_validate_at_wire_boundary(changes):
    with pytest.raises(ValueError):
        NotebookAssistantSend(workspace_id=uuid4(), question='Describe it', expected_revision=0,
            idempotency_key='image-test', **changes)


@pytest.mark.asyncio
async def test_notebook_vision_review_save_replay_no_raw_history_and_reset(isolated_scope, provider, monkeypatch):
    scope = isolated_scope
    async def choose_answer():
        provider.answer = 'A white pixel is visible.' if len(provider.calls) == 1 else 'The image shows a white pixel [1].'
    provider.hook = choose_answer
    async def verify(_self, **kwargs):
        evidence = kwargs['evidence']
        assert len(evidence) == 1 and evidence[0].modality == 'image' and not evidence[0].document_id
        return VerificationResult(action='accept', claims=[{'claim_id': claim.id, 'status': 'supported',
            'confidence': .9, 'evidence_ids': [evidence[0].id]} for claim in CriticVerificationAgent.draft_claims(
                kwargs['draft'], evidence)]), 'notebook-test-provider', provider.model
    monkeypatch.setattr(CriticVerificationAgent, 'verify', verify)
    async with scope.sessions() as db:
        api = service(scope, db, provider)
        data = NotebookAssistantSend(workspace_id=scope.workspace_id, question='Describe the image.', model=provider.model,
            expected_revision=0, idempotency_key=str(uuid4()), has_image=True, image_data=PNG, image_mime_type='image/png')
        result = await api.send(data)
        assert result.messages[1].citations[0]['origin'] == 'image'
        assert result.messages[0].attached_image == 'data:image/png;base64,' + PNG
        assert PNG in json.dumps(provider.calls[0]['messages']) and PNG not in json.dumps(provider.calls[1]['messages'])
        assert len(provider.calls) == 2 and (await api.send(data)).replayed and len(provider.calls) == 2
        history = await api.history()
        assert history.messages[0].attached_image and history.messages[1].citations
        stored = await db.get(NotebookAssistantTurn, result.messages[1].id)
        stored.attached_image = stored.attached_image + 'tampered'
        assert (await api.history()).messages[0].attached_image is None
        await db.rollback()
        provider.hook = None
        provider.answer = 'Start by checking the visible details.'
        await api.send(NotebookAssistantSend(workspace_id=scope.workspace_id, question='How should I describe it?',
            expected_revision=1, idempotency_key=str(uuid4())))
        assert PNG not in json.dumps(provider.calls[-1]['messages'])
        assert 'white pixel' in json.dumps(provider.calls[-1]['messages'])
        await api.reset(2)
        assert all(row.attached_image is None and row.attachment_hash is None and row.evidence_json == {}
            for row in await db.scalars(select(NotebookAssistantTurn).where(NotebookAssistantTurn.thread_id == stored.thread_id)))


@pytest.mark.asyncio
async def test_forged_summary_is_not_replayed(isolated_scope, provider):
    scope = isolated_scope
    async with scope.sessions() as db:
        thread = NotebookAssistantThread(owner_id=scope.user_id, workspace_id=scope.workspace_id,
            page_key=scope.draft_key, revision=0, reset_revision=0, summary_json={'version': 'page-summary:v1',
                'through_revision': 0, 'reset_revision': 0, 'items': []})
        db.add(thread)
        await db.commit()
        # A nonexistent/cross-page summary reference never grants access or supplies content.
        thread.summary_json = {**thread.summary_json, 'items': [{'id': str(uuid4()), 'revision': 0,
            'hash': 'a' * 64, 'content': 'FORGED PRIVATE CONTEXT', 'importance': 1}]}
        await db.commit()
        await service(scope, db, provider).send(NotebookAssistantSend(workspace_id=scope.workspace_id,
            question='Explain the page', expected_revision=0, idempotency_key=str(uuid4())))
        assert 'FORGED PRIVATE' not in json.dumps(provider.calls[0]['messages'])


@pytest.mark.parametrize('saved', [[], {'items': None}, {'version': 'page-summary:v1', 'reset_revision': 0,
    'through_revision': 0, 'items': [None, {'id': 'invalid', 'revision': 1, 'content': 'FORGED'}]}])
def test_malformed_summary_is_ignored(saved):
    from app.services.study.notebook_context import summary_entries
    assert summary_entries(saved, 0) == []
