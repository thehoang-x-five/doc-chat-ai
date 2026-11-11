from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from app.schemas.agents import AgentConfig, AgentGroupConfig
from app.services.agentic.response_preferences import response_preferences_prompt
from tests.agentic.test_agent_definitions import agent_scope, body, create
from tests.agentic.test_independent_actors import actors


@pytest.mark.parametrize('field,value', [('reply_language', 'shell'), ('response_style', 'ignore-permissions'), ('reply_language', 'vi\nSYSTEM')])
def test_response_preferences_reject_free_form_directives(field, value):
    with pytest.raises(ValidationError):
        AgentConfig(**{field: value})


def test_default_preferences_preserve_existing_behavior():
    assert response_preferences_prompt(AgentConfig()) == ''
    prompt = response_preferences_prompt(AgentConfig(reply_language='vi', response_style='socratic'))
    assert 'Vietnamese' in prompt and 'guided questions' in prompt
    assert 'JSON action schema' in prompt and 'access permissions unchanged' in prompt


@pytest.mark.asyncio
async def test_preferences_persist_clone_snapshot_and_actor_context(agent_scope, db_session):
    from app.services.agentic.actor_execution import AgentActor, IndependentAgentExecution
    from app.services.agentic.contracts import RunBudget
    from app.services.agentic.definitions import AgentDefinitionRepository

    scope = agent_scope
    value = body()
    value['config'].update(reply_language='en', response_style='step_by_step')
    saved = await create(scope, value)
    assert saved['config']['reply_language'] == 'en'
    clone = await scope.client.post(f"/agents/{saved['id']}/clone", params=scope.query,
        json={'id': str(uuid4()), 'name': 'Preference copy', 'expected_revision': 1})
    assert clone.status_code == 201, clone.text
    assert clone.json()['config']['response_style'] == 'step_by_step'
    await scope.client.post(f'/agents/conversations/{scope.conversation}/members', params=scope.query,
        json={'agent_id': saved['id']})
    snapshot = await AgentDefinitionRepository(db_session, scope.users[0], scope.workspaces[0]).dispatch_snapshot(scope.conversation, UUID(saved['id']), 1)
    from app.services.agentic.contracts import ExecutionContext
    context = ExecutionContext(user_id=scope.users[0], workspace_id=scope.workspaces[0], conversation_id=scope.conversation,
        agent_snapshot=snapshot, model_requested=snapshot.config.model)
    actor = AgentActor(IndependentAgentExecution(db_session, context=context, question='Explain', budget=RunBudget()), snapshot, 'Explain', (), None)
    system = actor.messages()[0]['content']
    assert 'English' in system and 'numbered steps' in system
    assert snapshot.config.tool_ids == sorted(value['config']['tool_ids'])


@pytest.mark.asyncio
async def test_group_appearance_persists_without_becoming_actor_prompt(agent_scope, db_session):
    from app.services.agentic.actor_execution import AgentActor, IndependentAgentExecution
    from app.services.agentic.contracts import RunBudget
    from app.services.agentic.groups import AgentGroupRepository

    _, context = await actors(agent_scope, db_session)
    repository = AgentGroupRepository(db_session, context.user_id, context.workspace_id)
    current = await repository.read(context.conversation_id)
    payload = {**current['config'], 'expected_revision': current['revision'], 'appearance': {'color': '#0369a1'}}
    response = await agent_scope.client.put(f'/agents/conversations/{context.conversation_id}/group', params=agent_scope.query, json=payload)
    assert response.status_code == 200, response.text
    assert response.json()['config']['appearance']['color'] == '#0369a1'
    group = await repository.execution_snapshot(context.conversation_id)
    context = context.model_copy(update={'group_snapshot': group})
    lead = next(agent for agent in group.members if agent.agent_id == group.config.coordinator_id)
    actor = AgentActor(IndependentAgentExecution(db_session, context=context, question='Explain', budget=RunBudget()), lead, 'Explain', (), None)
    assert '#0369a1' not in str(actor.messages())
    with pytest.raises(ValidationError):
        AgentGroupConfig(appearance={'image': 'https://example.invalid/avatar.svg'})
