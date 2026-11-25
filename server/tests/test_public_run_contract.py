from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.schemas.run_contract import make_run_contract, message_run_contract, stored_run_contract
from app.services.agentic.tool_registry import ToolDefinition, ToolRegistry
from app.services.agentic.contracts import ExecutionContext


@pytest.mark.parametrize("surface", ["chat", "agent", "group", "notebook"])
@pytest.mark.parametrize("status", ["running", "completed", "refused", "failed", "cancelled"])
def test_all_surfaces_share_outcome_and_cancellation_contract(surface, status):
    contract = make_run_contract(surface=surface, status=status, independent=surface in {"agent", "group"},
        publication="committed" if status == "completed" else "none", error_code="PRIVATE-error" if status == "failed" else None)
    assert contract.terminal == (status != "running") and not contract.automatic_retry
    assert contract.cancellation == ("root_and_children" if surface in {"agent", "group"} else "disconnect") if status == "running" else contract.cancellation == "unavailable"
    assert "PRIVATE" not in contract.model_dump_json()


def test_handoff_is_terminal_but_not_task_completion_or_durable_resume():
    handoff = make_run_contract(surface="group", status="completed", handoff=True, publication="committed")
    assert handoff.terminal and handoff.outcome == "budget_handoff" and handoff.continuation == "new_turn"
    waiting = make_run_contract(surface="agent", status="completed", needs_input=True, publication="committed")
    assert waiting.terminal and waiting.outcome == "needs_input" and waiting.continuation == "new_turn"
    unknown = make_run_contract(surface="chat", status={"bad": "private"}, publication="committed")
    assert unknown.status == "unknown" and unknown.publication == "none"


def test_message_uses_actual_author_surface_and_never_private_config():
    identity = uuid4()
    for metadata, surface in [({}, "chat"), ({"responding_agent": {"id": str(identity)}}, "agent"),
        ({"group_revision": 3}, "group")]:
        result = message_run_contract(uuid4(), {**metadata, "agent_run_id": str(identity), "private": "CANARY"})
        assert result.surface == surface and result.run_id == identity
        assert "CANARY" not in result.model_dump_json()
    assert message_run_contract(uuid4(), {"agent_run_id": "legacy-invalid"}).run_id is None
    assert message_run_contract(uuid4(), {"quality": {"generation": {"failed": True}}}).status == "failed"


def test_only_fixed_p3_recovery_may_advertise_recovery():
    row = SimpleNamespace(id=uuid4(), state_json={}, status="resume_queued", response_message_id=None,
        error_code=None, workflow_version="supervisor-dag-p3:v14")
    assert stored_run_contract(row).continuation == "p3_recovery"
    row.workflow_version = "independent-agents:v3"
    assert stored_run_contract(row).continuation == "none"


def test_explicit_actor_wait_queue_is_not_p3_recovery():
    row = SimpleNamespace(id=uuid4(), state_json={"actor_wait": {"version": "actor-wait:v1", "status": "queued"}},
        status="resume_queued", response_message_id=None, error_code=None, workflow_version="independent-agents:v3")
    result = stored_run_contract(row)
    assert result.status == "queued" and result.continuation == "actor_reply" and not result.terminal
    assert result.publication == "none" and result.cancellation == "root_and_children"
    row.state_json["actor_wait"]["version"] = "unknown"
    assert stored_run_contract(row).status == "unknown"


def test_peer_question_is_not_inferred_as_root_wait_and_staged_is_not_committed():
    metadata = {"collaboration": [{"kind": "question"}], "group_revision": 1}
    assert message_run_contract(uuid4(), metadata).outcome == "answer"
    assert message_run_contract(uuid4(), {**metadata, "waiting_for_input": True}).outcome == "needs_input"
    assert message_run_contract(uuid4(), {}, publication="staged").publication == "staged"


def test_history_schema_projects_committed_contract_without_mutating_saved_metadata():
    from datetime import datetime, timezone
    from app.schemas.chat import MessageResponse
    original = {"run_contract": {"publication": "staged"}}
    message = MessageResponse(id=uuid4(), conversation_id=uuid4(), role="assistant", content="Saved answer",
        provider=None, model=None, prompt_tokens=None, completion_tokens=None, latency_ms=None,
        policy_mode=None, best_retrieval_score=None, created_at=datetime.now(timezone.utc), message_metadata=original)
    assert message.run_contract.publication == "committed"
    assert message.message_metadata["run_contract"] == message.run_contract.model_dump(mode="json")
    assert original == {"run_contract": {"publication": "staged"}}


@pytest.mark.asyncio
@pytest.mark.parametrize("surface", ["chat", "study"])
@pytest.mark.parametrize("risk", ["write", "destructive", "expensive", "external"])
async def test_unknown_side_effect_requires_approval_before_any_handler(surface, risk):
    async def unsafe(*args):
        pytest.fail("An unreviewed side-effect handler must not execute")
    registry = ToolRegistry()
    registry.register(ToolDefinition(name="new_side_effect", version="v1", risk=risk, timeout_seconds=1,
        input_schema={"type": "object"}, output_schema={"type": "object"}, handler=unsafe))
    result, _ = await registry.execute("new_side_effect:v1", context=ExecutionContext(
        user_id=uuid4(), workspace_id=uuid4(), surface=surface), step_key="once", tool_input={})
    assert not result.success and result.error_code == "TOOL_APPROVAL_REQUIRED"


@pytest.mark.parametrize("wait_status,expected,error", [
    ("cancelled", "cancelled", "cancelled"), ("superseded", "cancelled", "cancelled"),
    ("failed", "failed", "execution_failed"), ("expired", "failed", "timeout"),
])
def test_closed_actor_question_does_not_advertise_waiting_or_new_turn(wait_status, expected, error):
    from app.schemas.run_contract import public_error_code
    result = message_run_contract(uuid4(), {"agent_status": "completed", "waiting_for_input": True,
        "responding_agent": {"id": str(uuid4())}, "actor_wait": {"version": "actor-wait:v1", "status": wait_status}})
    assert result.status == expected and result.error_code == error
    assert public_error_code(result.error_code) == result.error_code
    assert result.terminal and result.continuation == "none" and result.publication == "committed"
