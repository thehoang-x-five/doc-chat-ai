"""Actual actor publication and request-level wait, with provider doubles only."""
import pytest

from app.db.models import AgentRun
from app.schemas.run_contract import stored_run_contract
from app.services.agentic.finalizer import AgenticResultFinalizer
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_independent_actors import actors, provider, run


@pytest.mark.asyncio
@pytest.mark.parametrize("action,outcome", [("wait", "needs_input"), ("finish", "answer")])
async def test_real_root_wait_and_finish_have_correct_committed_contract(agent_scope, db_session, monkeypatch, action, outcome):
    _, context = await actors(agent_scope, db_session)
    provider(monkeypatch, [{"action": action, "content": "Choose a topic, then practice one short exercise."}])
    execution, _ = await run(db_session, context)
    assert execution.result.status == "completed", execution.result
    assert execution.result.waiting_for_input == (action == "wait")
    saved = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=agent_scope.conversation, requested_model=None)
    published = saved.metadata["run_contract"]
    assert published["outcome"] == outcome and published["publication"] == "committed"
    assert published["terminal"] and published["continuation"] == ("new_turn" if action == "wait" else "none")
    root = await db_session.get(AgentRun, context.run_id)
    assert stored_run_contract(root).model_dump(mode="json") == published
    assert not any(key in published for key in ("history", "execution_context", "config", "skills"))
