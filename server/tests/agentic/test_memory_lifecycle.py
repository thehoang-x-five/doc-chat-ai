"""Real scoped HTTP/pgvector storage; local encoder doubles never prove semantic quality."""
import json
from types import SimpleNamespace
from unittest.mock import Mock
from uuid import UUID, uuid4

import pytest
from sqlalchemy import select, update
from sqlalchemy.exc import DBAPIError

from app.db.models import AgentMemoryAudit, AgentMemoryEmbedding
from app.services.agentic.memory_index import recall_candidates
from app.services.agentic.memory_repository import AgentMemoryRepository
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_independent_actors import actors
from tests.agentic.test_reviewed_agent_memory import add, endpoint


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["agent", "group"])
async def test_owner_update_restore_cas_delete_purges_all_text(agent_scope, db_session, kind):
    definitions, _ = await actors(agent_scope, db_session)
    target = definitions[0]["id"] if kind == "agent" else str(agent_scope.conversation)
    item = await add(agent_scope, kind, target, "Original ORCHID setting", expiry_days=30)
    url = endpoint(kind, target) + '/' + item['id']
    changed = await agent_scope.client.put(url, params=agent_scope.query,
        json={"expected_revision": 1, "content": "Corrected ORCHID setting"})
    assert changed.status_code == 200, changed.text
    body = {"expected_revision": 2, "target_revision": 1}
    restored = await agent_scope.client.post(url + '/restore', params=agent_scope.query, json=body)
    assert restored.status_code == 200 and restored.json()["content"] == item["content"], restored.text
    assert restored.json()["expires_at"] == item["expires_at"]
    assert (await agent_scope.client.post(url + '/restore', params=agent_scope.query, json=body)).json() == restored.json()
    stale = await agent_scope.client.put(url, params=agent_scope.query, json={"expected_revision": 1, "content": "stale"})
    assert stale.status_code == 409
    removed = await agent_scope.client.post(url + '/review', params=agent_scope.query,
        json={"expected_revision": 3, "action": "delete"})
    assert removed.status_code == 200, removed.text
    history = await agent_scope.client.get(url + '/history', params=agent_scope.query)
    assert "ORCHID" not in history.text and all(not row["restorable"] for row in history.json()["items"])
    assert all(not row.snapshot_json for row in await db_session.scalars(select(AgentMemoryAudit).where(
        AgentMemoryAudit.entry_id == UUID(item["id"]))))
    assert (await agent_scope.client.post(url + '/restore', params=agent_scope.query,
        json={"expected_revision": 4, "target_revision": 1})).status_code == 404


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["agent", "group"])
async def test_merge_hides_sources_retry_is_idempotent_undo_restores_originals(agent_scope, db_session, kind):
    definitions, _ = await actors(agent_scope, db_session)
    target = definitions[0]["id"] if kind == "agent" else str(agent_scope.conversation)
    sources = [await add(agent_scope, kind, target, text) for text in ["ORCHID uses Python", "ORCHID uses SQLite"]]
    url = endpoint(kind, target)
    body = {"id": str(uuid4()), "content": "ORCHID uses Python and SQLite", "sources": [
        {"id": item["id"], "expected_revision": item["revision"]} for item in sources]}
    response = await agent_scope.client.post(url + '/merge', params=agent_scope.query, json=body)
    assert response.status_code == 201, response.text
    assert (await agent_scope.client.post(url + '/merge', params=agent_scope.query, json=body)).json() == response.json()
    listed = (await agent_scope.client.get(url, params=agent_scope.query)).json()
    assert listed["total"] == 1 and listed["items"][0]["id"] == body["id"]
    undo_url = url + '/' + body["id"] + '/undo-merge'
    undone = await agent_scope.client.post(undo_url, params=agent_scope.query, json={"expected_revision": 1})
    assert undone.status_code == 200, undone.text
    assert (await agent_scope.client.post(undo_url, params=agent_scope.query, json={"expected_revision": 1})).json() == undone.json()
    listed = (await agent_scope.client.get(url, params=agent_scope.query)).json()
    assert {item["content"] for item in listed["items"]} == {item["content"] for item in sources}
    audits = list(await db_session.scalars(select(AgentMemoryAudit).where(AgentMemoryAudit.entry_id == UUID(body["id"]))))
    assert all(not row.snapshot_json for row in audits)


@pytest.mark.asyncio
async def test_merge_rejects_foreign_scope_and_concurrent_source_without_partial_write(agent_scope, db_session):
    definitions, _ = await actors(agent_scope, db_session)
    alpha, beta = [item['id'] for item in definitions]
    first = await add(agent_scope, 'agent', alpha, 'Private first')
    second = await add(agent_scope, 'agent', beta, 'Foreign second')
    body = {"id": str(uuid4()), "content": "Merged", "sources": [
        {"id": item['id'], "expected_revision": 1} for item in [first, second]]}
    response = await agent_scope.client.post(endpoint('agent', alpha) + '/merge', params=agent_scope.query, json=body)
    assert response.status_code == 404
    second = await add(agent_scope, 'agent', alpha, 'Same-scope second')
    body['sources'][1]['id'] = second['id']
    body['sources'][0]['expected_revision'] = 99
    response = await agent_scope.client.post(endpoint('agent', alpha) + '/merge', params=agent_scope.query, json=body)
    assert response.status_code == 409
    assert (await agent_scope.client.get(endpoint('agent', alpha), params=agent_scope.query)).json()['total'] == 2


@pytest.mark.asyncio
async def test_snapshots_cannot_be_rewritten_to_forge_undo(agent_scope, db_session):
    definitions, _ = await actors(agent_scope, db_session)
    item = await add(agent_scope, 'agent', definitions[0]['id'], 'Unchanged private memory')
    with pytest.raises(DBAPIError):
        await db_session.execute(update(AgentMemoryAudit).where(AgentMemoryAudit.entry_id == UUID(item['id']))
            .values(snapshot_json={"content": "forged"}))
    await db_session.rollback()


@pytest.mark.asyncio
async def test_persistent_pgvector_recall_reuses_rows_and_delete_purges_index(agent_scope, db_session, monkeypatch):
    from app.services.core import embedding_service
    definitions, _ = await actors(agent_scope, db_session)
    alpha, beta = [UUID(item['id']) for item in definitions]
    first = await add(agent_scope, 'agent', alpha, 'ORCHID offline storage')
    await add(agent_scope, 'agent', beta, 'FOREIGN SECRET storage')
    def encode(texts, **_):
        return [[1.0, *([0.0] * 767)] for _ in texts]
    encoder = Mock(side_effect=encode)
    monkeypatch.setattr(embedding_service, '_embedding_service_instance', SimpleNamespace(provider='sentence-transformers',
        model_name='fixture-local', _st_model=SimpleNamespace(encode=encoder)))
    repo = AgentMemoryRepository(db_session, agent_scope.users[0], agent_scope.workspaces[0], agent_id=alpha)
    candidates, scores, method = await recall_candidates(repo, 'disk persistence synonym')
    assert len(candidates) == 1 and scores[candidates[0].id] > 0.99 and method == 'persistent_local_pgvector'
    await db_session.commit()
    await recall_candidates(repo, 'second synonym query')
    assert len(encoder.call_args.args[0]) == 1
    assert 'FOREIGN' not in json.dumps(encoder.call_args_list, default=str)
    await db_session.commit()
    assert await db_session.get(AgentMemoryEmbedding, UUID(first['id']))
    await agent_scope.client.post(endpoint('agent', alpha) + '/' + first['id'] + '/review', params=agent_scope.query,
        json={'expected_revision': 1, 'action': 'delete'})
    db_session.expire_all()
    assert await db_session.get(AgentMemoryEmbedding, UUID(first['id'])) is None


@pytest.mark.asyncio
async def test_entity_graph_expands_only_approved_same_scope_related_context(agent_scope, db_session, monkeypatch):
    from app.services.core import embedding_service
    monkeypatch.setattr(embedding_service, '_embedding_service_instance', None)
    definitions, _ = await actors(agent_scope, db_session)
    alpha, beta = [UUID(item['id']) for item in definitions]
    await add(agent_scope, 'agent', alpha, 'ORCHID project architecture uses SQLite offline')
    related = await add(agent_scope, 'agent', alpha, 'ORCHID project deadline Friday')
    await add(agent_scope, 'agent', beta, 'ORCHID project FOREIGN PRIVATE')
    repo = AgentMemoryRepository(db_session, agent_scope.users[0], agent_scope.workspaces[0], agent_id=alpha)
    candidates, scores, method = await recall_candidates(repo, 'SQLite offline architecture')
    assert 'scoped_entity_graph' in method and scores['memory:' + related['id']] == 0.42
    assert all('FOREIGN' not in item.content for item in candidates)


@pytest.mark.asyncio
@pytest.mark.parametrize('nested', [False, True])
async def test_deleting_merged_memory_purges_originals_and_all_snapshots(agent_scope, db_session, nested):
    from app.db.models import AgentMemoryEntry
    definitions, _ = await actors(agent_scope, db_session)
    target = definitions[0]['id']
    sources = [await add(agent_scope, 'agent', target, text) for text in ['PRIVATE ORIGINAL ONE', 'PRIVATE ORIGINAL TWO']]
    url = endpoint('agent', target)
    body = {'id': str(uuid4()), 'content': 'PRIVATE MERGED', 'sources': [{'id': item['id'], 'expected_revision': 1} for item in sources]}
    merged = await agent_scope.client.post(url + '/merge', params=agent_scope.query, json=body)
    assert merged.status_code == 201
    if nested:
        extra = await add(agent_scope, 'agent', target, 'PRIVATE ORIGINAL THREE')
        body = {'id': str(uuid4()), 'content': 'PRIVATE NESTED MERGED', 'sources': [
            {'id': merged.json()['id'], 'expected_revision': 1}, {'id': extra['id'], 'expected_revision': 1}]}
        merged = await agent_scope.client.post(url + '/merge', params=agent_scope.query, json=body)
        assert merged.status_code == 201, merged.text
    response = await agent_scope.client.post(url + '/' + body['id'] + '/review', params=agent_scope.query,
        json={'expected_revision': 1, 'action': 'delete'})
    assert response.status_code == 200, response.text
    rows = list(await db_session.scalars(select(AgentMemoryEntry).where(AgentMemoryEntry.workspace_id == agent_scope.workspaces[0])))
    assert len(rows) == (5 if nested else 3) and all(row.status == 'deleted' and row.content == '' for row in rows)
    assert all(not row.snapshot_json for row in await db_session.scalars(select(AgentMemoryAudit).where(
        AgentMemoryAudit.entry_id.in_([row.id for row in rows]))))
