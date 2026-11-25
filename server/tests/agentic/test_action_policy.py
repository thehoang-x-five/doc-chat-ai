"""Execution ceilings use server-resolved identities, not readiness or peer grants."""
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services.agentic.contracts import ExecutionContext
from app.services.agentic.tool_registry import ToolDefinition, ToolRegistry
from app.services.conversation.action_policy import tool_policy_error


def tool(name="search_lexical_evidence", risk="read_only"):
    async def handler(*args):
        pytest.fail("A denied action must not call its handler")
    return ToolDefinition(name=name, version="v2", risk=risk, timeout_seconds=1,
        input_schema={"type": "object"}, output_schema={"type": "object"}, handler=handler)


@pytest.mark.parametrize("risk", ["write", "destructive", "external", "expensive"])
@pytest.mark.asyncio
async def test_notebook_cannot_execute_side_effects_even_if_a_tool_is_registered(risk):
    registry = ToolRegistry()
    definition = tool(risk=risk)
    registry.register(definition)
    context = ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), surface="notebook")
    result, _ = await registry.execute(definition.versioned_name, context=context,
        step_key="test", tool_input={})
    assert not result.success and result.error_code == "TOOL_ACTION_NOT_ALLOWED"


def test_group_never_unions_peer_grants_or_accepts_a_client_surface_override():
    definition = tool()
    actor = SimpleNamespace(config=SimpleNamespace(tool_ids=[]))
    context = SimpleNamespace(surface="chat", group_snapshot=object(), agent_snapshot=actor)
    assert tool_policy_error(context, definition) == "AGENT_TOOL_NOT_GRANTED"
    context.agent_snapshot = None
    assert tool_policy_error(context, definition) == "AGENT_IDENTITY_REQUIRED"
    actor.config.tool_ids = [definition.versioned_name]
    context.agent_snapshot = actor
    assert tool_policy_error(context, definition) is None


def test_notebook_only_the_explicit_source_adapter_is_allowed():
    context = SimpleNamespace(surface="notebook", group_snapshot=None, agent_snapshot=None)
    assert tool_policy_error(context, tool()) is None
    assert tool_policy_error(context, tool("personal_memori_search")) == "TOOL_ACTION_NOT_ALLOWED"
    assert tool_policy_error(context, tool("call_agent")) == "TOOL_ACTION_NOT_ALLOWED"
