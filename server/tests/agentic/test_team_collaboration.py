"""Bounded continuation repair and linked public tasks, never private-history union."""
import json

import pytest

from app.services.agentic.group_context import assemble_group_context
from app.services.agentic.team_collaboration import repeated_public_reply
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_independent_actors import actors, provider, run

WORK = ('Practice by writing a small Python function, running it on an ordinary input and on an empty input, '
    'then compare the printed result with what you expected. Keep a note of any mismatch before moving to the next exercise.')


def test_duplicate_detector_preserves_requested_recap_and_short_confirmations():
    assert repeated_public_reply(WORK, [{'content': WORK}], 'Continue the assigned work')
    assert not repeated_public_reply(WORK, [{'content': WORK}], 'Tổng hợp đầy đủ kết quả')
    assert not repeated_public_reply('I checked this result.', [{'content': 'I checked this result.'}], 'Continue')


@pytest.mark.asyncio
async def test_group_revises_near_verbatim_peer_copy_once_within_same_budget(agent_scope, db_session, monkeypatch):
    definitions, context = await actors(agent_scope, db_session)
    fresh = 'Next, compare the two test outcomes and fix any mismatch before extending the function.'
    model = provider(monkeypatch, [
        {'action': 'call_agent', 'agent_id': definitions[1]['id'], 'task': 'Suggest a practice exercise'},
        {'action': 'finish', 'content': WORK}, {'action': 'finish', 'content': WORK},
        {'action': 'finish', 'content': fresh}])
    runtime, _ = await run(db_session, context, question='Build a practice guide.', max_input_tokens=32000)
    assert runtime.result.status == 'completed', runtime.result
    assert model.generate_completion.await_count == 4 and runtime.result.answer == fresh
    assert 'nearly repeats completed public teammate work' in json.dumps(model.generate_completion.await_args_list[-1].args[0])
    assert runtime.tracker.usage.input_tokens <= 32000
    assert all('MEMORY-Beta' not in json.dumps(call.args[0]) for call in model.generate_completion.await_args_list[2:])
    state = assemble_group_context(context, runtime.transcript)
    requested = [item for item in state['work_status'] if 'assignee_id' in item]
    assert requested and requested[0]['status'] == 'response_published' and requested[0]['result_exchange_id']
