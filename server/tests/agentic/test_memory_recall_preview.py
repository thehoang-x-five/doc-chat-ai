"""Owner-only UI recall is a preview, not a grant or model-consumption receipt."""
from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
from sqlalchemy import update

from app.db.models import AgentMemoryEntry
from app.services.agentic.memory_context import select_memory_context
from app.services.agentic.memory_repository import AgentMemoryRepository
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_independent_actors import actors
from tests.agentic.test_reviewed_agent_memory import add, endpoint


@pytest.fixture(autouse=True)
def local_index_unavailable(monkeypatch):
    from app.services.core import embedding_service
    monkeypatch.setattr(embedding_service, '_embedding_service_instance', None)


@pytest.mark.asyncio
@pytest.mark.parametrize('kind', ['agent', 'group'])
async def test_preview_matches_runtime_selection_without_model_or_grant_changes(agent_scope, db_session, kind):
    definitions, _ = await actors(agent_scope, db_session)
    target = definitions[0]['id'] if kind == 'agent' else str(agent_scope.conversation)
    expected = await add(agent_scope, kind, target, 'ORCHID Python examples')
    await add(agent_scope, 'agent', definitions[1]['id'], 'ORCHID FOREIGN SECRET')
    await add(agent_scope, kind, target, 'Unrelated preference')
    repository = AgentMemoryRepository(db_session, agent_scope.users[0], agent_scope.workspaces[0],
        **({'agent_id': UUID(target)} if kind == 'agent' else {'conversation_id': UUID(target)}))
    selected, _ = await select_memory_context(repository, 'ORCHID')
    response = await agent_scope.client.post(endpoint(kind, target) + '/recall', params=agent_scope.query,
        json={'query': 'ORCHID'})
    assert response.status_code == 200, response.text
    assert response.headers['cache-control'] == 'no-store'
    assert response.json()['items'] == [{'id': expected['id'], 'revision': 1, 'content': expected['content']}]
    assert [item.source_id for item in selected] == [expected['id']]
    assert 'FOREIGN' not in response.text and 'score' not in response.text
    definition = await agent_scope.client.get('/agents/' + definitions[0]['id'], params=agent_scope.query)
    assert definition.json()['config']['tool_ids'] == [] and definition.json()['current_revision'] == 1


@pytest.mark.asyncio
async def test_preview_denies_other_owner_workspace_and_removed_membership(agent_scope, db_session):
    definitions, _ = await actors(agent_scope, db_session)
    target = definitions[0]['id']
    await add(agent_scope, 'agent', target, 'ORCHID PRIVATE')
    url = endpoint('agent', target) + '/recall'
    for user in agent_scope.users[1:]:
        agent_scope.current['id'] = user
        response = await agent_scope.client.post(url, params=agent_scope.query, json={'query': 'ORCHID'})
        assert response.status_code in {403, 404} and 'PRIVATE' not in response.text
    agent_scope.current['id'] = agent_scope.users[0]
    response = await agent_scope.client.post(url, params={'workspace_id': str(agent_scope.workspaces[1])},
        json={'query': 'ORCHID'})
    assert response.status_code == 404
    from app.db.models import WorkspaceUser
    from sqlalchemy import delete
    await db_session.execute(delete(WorkspaceUser).where(WorkspaceUser.user_id == agent_scope.users[0],
        WorkspaceUser.workspace_id == agent_scope.workspaces[0]))
    await db_session.commit()
    assert (await agent_scope.client.post(url, params=agent_scope.query, json={'query': 'ORCHID'})).status_code in {403, 404}


@pytest.mark.asyncio
async def test_preview_excludes_pending_expired_deleted_superseded_and_invalid_lineage(agent_scope, db_session):
    definitions, _ = await actors(agent_scope, db_session)
    target = definitions[0]['id']
    entries = [await add(agent_scope, 'agent', target, f'ORCHID {suffix}')
        for suffix in ['valid', 'pending', 'expired', 'deleted', 'superseded', 'stale proposal']]
    for index, changes in [(1, {'status': 'pending'}), (2, {'expires_at': datetime.now(timezone.utc) - timedelta(days=1)}),
        (3, {'status': 'deleted', 'content': ''}), (4, {'provenance_json': {'source': 'manual', 'superseded_by': entries[0]['id']}}),
        (5, {'provenance_json': {'source': 'agent_proposal', 'source_quote': 'Missing original turn'}})]:
        await db_session.execute(update(AgentMemoryEntry).where(AgentMemoryEntry.id == UUID(entries[index]['id'])).values(**changes))
    await db_session.commit()
    response = await agent_scope.client.post(endpoint('agent', target) + '/recall', params=agent_scope.query,
        json={'query': 'ORCHID'})
    assert response.status_code == 200, response.text
    assert [row['id'] for row in response.json()['items']] == [entries[0]['id']]


@pytest.mark.asyncio
async def test_preview_bounds_request_and_matches_whole_memory_budget(agent_scope, db_session):
    definitions, _ = await actors(agent_scope, db_session)
    target = definitions[0]['id']
    for index in range(10):
        await add(agent_scope, 'agent', target, f'ORCHID {index} ' + 'x' * 900)
    url = endpoint('agent', target) + '/recall'
    for body in [{'query': ''}, {'query': 'x' * 1001}, {'query': 'ORCHID', 'scope': 'personal'}]:
        assert (await agent_scope.client.post(url, params=agent_scope.query, json=body)).status_code == 422
    response = await agent_scope.client.post(url, params=agent_scope.query, json={'query': 'ORCHID'})
    assert response.status_code == 200, response.text
    rows = response.json()['items']
    assert 0 < len(rows) <= 8 and sum(len(row['content'].encode()) + 128 for row in rows) <= 4000
    assert all(len(row['content']) > 900 for row in rows)
