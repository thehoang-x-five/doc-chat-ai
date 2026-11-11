import base64
import json
from io import BytesIO
from uuid import UUID, uuid4

import pytest
from PIL import Image
from pydantic import ValidationError

from app.schemas.agents import AgentAppearance, SkillCreate
from app.services.agentic.actor_execution import AgentActor, IndependentAgentExecution
from app.services.agentic.contracts import RunBudget
from app.services.agentic.definitions import AgentDefinitionRepository
from app.services.agentic.skills import SKILLS, parse_skill
from tests.agentic.test_agent_definitions import agent_scope, body, create
from tests.agentic.test_independent_actors import actors, provider, run


def avatar():
    buffer = BytesIO()
    Image.new('RGB', (128, 128), '#0369a1').save(buffer, format='PNG')
    return 'data:image/png;base64,' + base64.b64encode(buffer.getvalue()).decode()


@pytest.mark.parametrize('image', ['https://example.com/face.png', 'data:image/svg+xml;base64,PHN2Zz4=', 'data:image/png;base64,not!base64', 'data:image/png;base64,' + 'a' * 99999])
def test_avatar_rejects_active_remote_and_invalid_images(image):
    with pytest.raises(ValidationError):
        AgentAppearance(image=image)


def test_avatar_normalization_is_small_idempotent_and_strips_metadata():
    normalized = AgentAppearance(image=avatar(), color='#0369a1')
    assert AgentAppearance.model_validate(normalized.model_dump()) == normalized
    assert len(normalized.image) < 100000
    with pytest.raises(ValidationError):
        AgentAppearance(color='red; display:none')


@pytest.mark.asyncio
async def test_avatar_persists_clones_and_snapshot_prevents_forgery(agent_scope, db_session):
    scope = agent_scope
    agent = await create(scope, body(appearance={'image': avatar(), 'color': '#0369a1'}))
    assert agent['appearance']['image'].startswith('data:image/png;base64,')
    await scope.client.post(f'/agents/conversations/{scope.conversation}/members', params=scope.query, json={'agent_id': agent['id']})
    repository = AgentDefinitionRepository(db_session, scope.users[0], scope.workspaces[0])
    snapshot = await repository.dispatch_snapshot(scope.conversation, UUID(agent['id']), 1)
    assert snapshot.public_identity()['appearance'] == agent['appearance']
    assert 'image' not in json.dumps(snapshot.public_identity(include_appearance=False))
    clone = await scope.client.post(f"/agents/{agent['id']}/clone", params=scope.query,
        json={'id': str(uuid4()), 'name': 'Copied identity', 'expected_revision': 1})
    assert clone.status_code == 201, clone.text
    assert clone.json()['appearance'] == agent['appearance']
    from app.services.agentic.contracts import ExecutionContext
    from app.services.agentic.dispatch import ensure_dispatch_valid
    from fastapi import HTTPException
    context = ExecutionContext(user_id=scope.users[0], workspace_id=scope.workspaces[0], conversation_id=scope.conversation,
        agent_snapshot=snapshot.model_copy(update={'appearance': AgentAppearance(color='#be123c')}))
    with pytest.raises(HTTPException, match='saved revision'):
        await ensure_dispatch_valid(context, db_session)


@pytest.mark.asyncio
async def test_history_is_owner_scoped_and_deleted_rooms_are_absent(agent_scope):
    scope = agent_scope
    agent = await create(scope)
    room = await scope.client.post(f"/agents/{agent['id']}/conversations", params=scope.query,
        json={'id': str(uuid4()), 'expected_revision': 1})
    assert room.status_code == 201
    history = await scope.client.get(f"/agents/{agent['id']}/conversations", params=scope.query)
    assert history.status_code == 200 and history.json()['total'] == 1
    assert history.json()['items'][0]['id'] == room.json()['conversation_id']
    scope.current['id'] = scope.users[1]
    assert (await scope.client.get(f"/agents/{agent['id']}/conversations", params=scope.query)).status_code == 404


@pytest.mark.parametrize('name', ['UPPER', '-bad', 'two--hyphens', 'bad-', 'contains space', 'x' * 65])
def test_new_skills_require_standard_names(name):
    with pytest.raises(ValidationError):
        SkillCreate(markdown=f'---\nname: {name}\ndescription: Example\n---\nBody')


def test_legacy_skills_stay_readable_but_new_writes_are_standard():
    old = '---\nname: My skill\ndescription: Legacy\ntags: [learning]\n---\nBody'
    assert parse_skill(old)['format'] == 'legacy'
    with pytest.raises(ValidationError):
        SkillCreate(markdown=old)
    for key, skill in SKILLS.items():
        assert skill['name'] == key and skill['format'] == 'agent-skills'
    with pytest.raises(ValueError):
        parse_skill('---\nname: one\nname: two\ndescription: Test\n---\nBody')


@pytest.mark.asyncio
async def test_bound_skill_loads_on_demand_without_new_tool_grants(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session)
    leader = definitions[0]
    skill_id = uuid4()
    skill = await agent_scope.client.post('/agents/skills', params=agent_scope.query, json={'id': str(skill_id),
        'markdown': '---\nname: bounded-review\ndescription: Review a draft\nallowed-tools: shell\n---\nPRIVATE-SKILL-REVIEW'})
    assert skill.status_code == 201, skill.text
    updated = await agent_scope.client.put(f"/agents/{leader['id']}", params=agent_scope.query,
        json={**{key: leader[key] for key in ('name', 'description', 'icon', 'appearance', 'status')},
              'config': {**leader['config'], 'skill_ids': [str(skill_id)]}, 'expected_revision': 1})
    assert updated.status_code == 200, updated.text
    from app.services.agentic.groups import AgentGroupRepository
    group = await AgentGroupRepository(db_session, context.user_id, context.workspace_id).execution_snapshot(context.conversation_id)
    context = context.model_copy(update={'group_snapshot': group})
    mock = provider(monkeypatch, [
        {'action': 'read_skill', 'skill_id': str(skill_id)},
        {'action': 'tool', 'tool': 'shell', 'arguments': {}},
        {'action': 'finish', 'content': 'Reviewed within the granted scope.'}])
    execution, events = await run(db_session, context)
    assert execution.result.status == 'completed', execution.result
    calls = [json.dumps(call.args[0]) for call in mock.generate_completion.await_args_list]
    assert 'PRIVATE-SKILL-REVIEW' not in calls[0] and 'bounded-review' in calls[0]
    assert 'PRIVATE-SKILL-REVIEW' in calls[1]
    assert 'AGENT_TOOL_NOT_GRANTED' in calls[2]
    assert all('PRIVATE-SKILL-REVIEW' not in event.model_dump_json() for event in events)
    actor = AgentActor(IndependentAgentExecution(db_session, context=context, question='Read', budget=RunBudget()), group.members[0], 'Read', (), None)
    assert actor.read_skill(str(uuid4()))['error_code'] == 'AGENT_SKILL_NOT_BOUND'
