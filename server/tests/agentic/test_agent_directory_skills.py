"""Directory and Markdown package admission, using isolated DB fixtures."""
from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.db.models import Conversation, ConversationAgentMembership
from app.services.agentic.skills import parse_skill, SKILLS, check_skill_snapshot, resolve_skills
from app.services.agentic.contracts import ExecutionContext
from tests.agentic.test_agent_definitions import agent_scope, body, create

MARKDOWN = "---\nname: practice-reviewer\ndescription: Review explicit practice evidence\nmetadata:\n  tags: learning\n---\n# Review\nNever infer mastery from a conversation."


@pytest.mark.parametrize("markdown", ["# No metadata", "---\nname: x\n---\nBody", "---\nname: x\ndescription: y\nallowed-tools: [shell]\n---\nBody", "---\nname: x\ndescription: y\ntags: [1]\n---\nBody", "---\nname: x\ndescription: y\n---\n", "x" * 32769])
def test_skill_package_rejects_invalid_or_executable_metadata(markdown):
    with pytest.raises(ValueError):
        parse_skill(markdown)


def test_builtins_are_real_markdown_packages_with_content_hashes():
    assert set(SKILLS) == {"explain", "research", "plan", "review"}
    for skill in SKILLS.values():
        assert skill["markdown"].startswith("---\n")
        assert len(skill["version"]) == 64
        assert parse_skill(skill["markdown"]) == skill


@pytest.mark.asyncio
async def test_skill_crud_revision_acl_retry_catalog_and_snapshot(agent_scope, db_session):
    scope = agent_scope
    value = {"id": str(uuid4()), "markdown": MARKDOWN}
    result = await scope.client.post('/agents/skills', params=scope.query, json=value)
    assert result.status_code == 201, result.text
    assert result.json()['markdown'] == MARKDOWN
    assert (await scope.client.post('/agents/skills', params=scope.query, json=value)).json() == result.json()
    metadata = (await scope.client.get('/agents/catalog', params=scope.query)).json()['skills']
    assert any(item['id'] == value['id'] for item in metadata)
    assert all('markdown' not in item for item in metadata)
    context = ExecutionContext(user_id=scope.users[0], workspace_id=scope.workspaces[0])
    snapshots = await resolve_skills(db_session, context.user_id, context.workspace_id, [value['id']])
    await check_skill_snapshot(db_session, context, [value['id']], snapshots)
    scope.current['id'] = scope.users[1]
    assert (await scope.client.get('/agents/skills', params=scope.query)).json()['total'] == 4
    assert (await scope.client.get(f"/agents/skills/{value['id']}", params=scope.query)).status_code == 409
    scope.current['id'] = scope.users[2]
    assert (await scope.client.post('/agents/skills', params=scope.query, json=value)).status_code == 403
    scope.current['id'] = scope.users[0]
    updated = await scope.client.put(f"/agents/skills/{value['id']}", params=scope.query, json={**value, 'expected_revision': 1, 'markdown': MARKDOWN + '\nCheck units.'})
    assert updated.status_code == 200, updated.text
    assert updated.json()['revision'] == 2
    assert (await scope.client.put(f"/agents/skills/{value['id']}", params=scope.query, json={**value, 'expected_revision': 1})).status_code == 409
    with pytest.raises(HTTPException):
        await check_skill_snapshot(db_session, context, [value['id']], snapshots)
    await db_session.rollback()
    response = await scope.client.delete(f"/agents/skills/{value['id']}", params={**scope.query, 'expected_revision': 2})
    assert response.status_code == 204
    response = await scope.client.post('/agents', params=scope.query, json=body(config={'skill_ids': [value['id']]}))
    assert response.status_code == 409


@pytest.mark.asyncio
async def test_group_directory_creation_is_atomic_private_and_retryable(agent_scope, db_session):
    scope = agent_scope
    leader = await create(scope, body(name='Leader', config={'capability': 'CoordinatorAgent'}))
    peer = await create(scope)
    value = {'id': str(uuid4()), 'name': 'Learning group', 'description': 'Shared scope', 'enabled': True,
             'coordinator_id': leader['id'], 'member_ids': [leader['id'], peer['id']], 'skill_ids': ['plan'], 'memory': ['Shared only']}
    response = await scope.client.post('/agents/groups', params=scope.query, json=value)
    assert response.status_code == 201, response.text
    assert (await scope.client.post('/agents/groups', params=scope.query, json=value)).json() == response.json()
    directory = (await scope.client.get('/agents/groups', params=scope.query)).json()
    assert directory['total'] == 1 and directory['items'][0]['name'] == value['name']
    room = await db_session.get(Conversation, value['id'])
    room.is_archived = True
    await db_session.commit()
    archived_directory = (await scope.client.get('/agents/groups', params=scope.query)).json()
    assert archived_directory['total'] == 0 and not archived_directory['items']
    # Archiving hides the directory entry, not group membership or saved history.
    assert await db_session.get(Conversation, value['id']) is not None
    room.is_archived = False
    await db_session.commit()
    assert (await scope.client.get('/agents/groups', params=scope.query)).json()['total'] == 1
    members = list(await db_session.scalars(select(ConversationAgentMembership).where(ConversationAgentMembership.conversation_id == value['id'])))
    assert len(members) == 2
    scope.current['id'] = scope.users[1]
    assert (await scope.client.get('/agents/groups', params=scope.query)).json()['total'] == 0
    invalid_id = str(uuid4())
    assert (await scope.client.post('/agents/groups', params=scope.query, json={**value, 'id': invalid_id})).status_code == 404
    assert await db_session.get(Conversation, invalid_id) is None
    scope.current['id'] = scope.users[0]
    invalid_id = str(uuid4())
    assert (await scope.client.post('/agents/groups', params=scope.query, json={**value, 'id': invalid_id, 'coordinator_id': peer['id']})).status_code == 422
    assert await db_session.get(Conversation, invalid_id) is None


@pytest.mark.asyncio
async def test_personal_chat_targets_exact_owned_agent_without_group(agent_scope, db_session):
    scope = agent_scope
    agent = await create(scope)
    value = {'id': str(uuid4()), 'expected_revision': agent['current_revision']}
    response = await scope.client.post(f"/agents/{agent['id']}/conversations", params=scope.query, json=value)
    assert response.status_code == 201, response.text
    assert response.json()['agent_id'] == agent['id']
    assert (await scope.client.post(f"/agents/{agent['id']}/conversations", params=scope.query, json=value)).json() == response.json()
    scope.current['id'] = scope.users[1]
    assert (await scope.client.post(f"/agents/{agent['id']}/conversations", params=scope.query, json=value)).status_code == 404
    scope.current['id'] = scope.users[0]
    assert (await scope.client.post(f"/agents/{agent['id']}/conversations", params=scope.query, json={**value, 'expected_revision': 99})).status_code == 409


@pytest.mark.asyncio
async def test_custom_markdown_reaches_runtime_not_public_metadata(agent_scope, db_session, monkeypatch):
    from app.services.agentic.contracts import RunBudget
    from app.services.agentic.definitions import AgentDefinitionRepository
    from app.services.agentic.group_execution import GroupExecution
    from tests.agentic.test_agent_groups import fake_provider
    scope = agent_scope
    skill = await scope.client.post('/agents/skills', params=scope.query, json={'id': str(uuid4()), 'markdown': MARKDOWN + '\nPRIVATE-SKILL-CONTENT'})
    agent = await create(scope, body(config={'capability': 'CoordinatorAgent', 'skill_ids': [skill.json()['id']]}))
    await scope.client.post(f'/agents/conversations/{scope.conversation}/members', params=scope.query, json={'agent_id': agent['id']})
    snapshot = await AgentDefinitionRepository(db_session, scope.users[0], scope.workspaces[0]).dispatch_snapshot(scope.conversation, agent['id'], 1)
    context = ExecutionContext(user_id=scope.users[0], workspace_id=scope.workspaces[0], conversation_id=scope.conversation, agent_snapshot=snapshot)
    provider = fake_provider(monkeypatch, ['Practice one observable exercise.'])
    execution = GroupExecution(db_session, context=context, question='Help me practice', budget=RunBudget())
    events = [event async for event in execution.stream()]
    assert execution.result.status == 'completed', execution.result
    assert all('PRIVATE-SKILL-CONTENT' in call.args[0][0]['content'] for call in provider.generate_completion.await_args_list)
    assert all('PRIVATE-SKILL-CONTENT' not in event.model_dump_json() for event in events)
    assert 'PRIVATE-SKILL-CONTENT' not in str(execution.result.collaboration)
