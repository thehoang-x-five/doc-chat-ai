import asyncio
from uuid import uuid4

from jsonschema.exceptions import SchemaError
import pytest

from app.services.agentic.contracts import ExecutionContext, ToolResult
from app.services.agentic.tool_registry import ToolDefinition, ToolRegistry


def context():
    return ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), chat_mode="hybrid")


def tools(handler, *, input_schema=None, output_schema=None, timeout=1):
    registry = ToolRegistry()
    registry.register(ToolDefinition(name="read", version="v1", risk="read_only", timeout_seconds=timeout,
        input_schema=input_schema or {"type": "object"}, output_schema=output_schema or {"type": "object"}, handler=handler))
    return registry


async def execute(registry, ctx=None, data=None, **kwargs):
    return await registry.execute("read:v1", context=ctx or context(), step_key="same", tool_input=data or {}, **kwargs)


@pytest.mark.asyncio
@pytest.mark.parametrize("data", [{}, {"query": 3}, {"query": ""}, {"query": "okay", "owner_id": "foreign"}])
async def test_tool_input_schema_rejects_before_handler(data):
    calls = []

    async def handler(ctx, body):
        calls.append(body)
        return ToolResult(success=True)

    registry = tools(handler, input_schema={"type": "object", "required": ["query"], "additionalProperties": False,
                                          "properties": {"query": {"type": "string", "minLength": 1}}})
    result, _ = await execute(registry, data=data)
    assert result.error_code == "TOOL_INPUT_INVALID" and not result.retryable
    assert calls == []


@pytest.mark.asyncio
async def test_tool_output_validation_and_success_only_cache():
    count = 0

    async def handler(ctx, body):
        nonlocal count
        count += 1
        return ToolResult(success=True, data={"answer": "bad" if count == 1 else 42})

    registry = tools(handler, output_schema={"type": "object", "required": ["answer"],
                                           "properties": {"answer": {"type": "integer"}}})
    ctx = context()
    first, _ = await execute(registry, ctx)
    assert first.error_code == "TOOL_OUTPUT_INVALID" and not first.success
    second, _ = await execute(registry, ctx)
    second.data["answer"] = 0
    third, _ = await execute(registry, ctx)
    assert third.data == {"answer": 42} and count == 2


@pytest.mark.asyncio
async def test_evidence_only_output_accepts_empty_schema_but_not_required_data():
    async def handler(ctx, body):
        return ToolResult(success=True, evidence=[])

    generic, _ = await execute(tools(handler))
    required, _ = await execute(tools(handler, output_schema={"type": "object", "required": ["answer"]}))
    assert generic.success and generic.evidence == []
    assert not required.success and required.error_code == "TOOL_OUTPUT_INVALID"


@pytest.mark.asyncio
async def test_parallel_duplicate_calls_reuse_one_successful_handler():
    calls = 0

    async def handler(ctx, body):
        nonlocal calls
        calls += 1
        await asyncio.sleep(.02)
        return ToolResult(success=True, data={"calls": calls})

    registry, ctx = tools(handler), context()
    results = await asyncio.gather(*(execute(registry, ctx) for _ in range(8)))
    assert calls == 1 and len({key for _, key in results}) == 1
    assert all(result.success and result.data == {"calls": 1} for result, _ in results)


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["user_id", "workspace_id", "document_ids"])
async def test_idempotency_cache_is_scoped_to_execution_context(change):
    calls = 0

    async def handler(ctx, body):
        nonlocal calls
        calls += 1
        return ToolResult(success=True, data={"calls": calls})

    registry, ctx = tools(handler), context()
    values = {"user_id": uuid4(), "workspace_id": uuid4(), "document_ids": [uuid4()]}
    first, key = await execute(registry, ctx)
    second, other_key = await execute(registry, ctx.model_copy(update={change: values[change]}))
    assert key != other_key and first.data != second.data and calls == 2


@pytest.mark.asyncio
async def test_retryable_tool_failure_is_not_cached():
    calls = 0

    async def handler(ctx, body):
        nonlocal calls
        calls += 1
        return ToolResult(success=calls > 1, retryable=calls == 1)

    registry, ctx = tools(handler), context()
    first, _ = await execute(registry, ctx)
    second, _ = await execute(registry, ctx)
    assert not first.success and second.success and calls == 2


@pytest.mark.asyncio
async def test_tool_timeout_cancels_handler_and_allows_bounded_retry():
    cancelled = asyncio.Event()

    async def handler(ctx, body):
        try:
            await asyncio.sleep(5)
        finally:
            cancelled.set()

    result, _ = await execute(tools(handler), timeout_seconds=.01)
    assert result.error_code == "TOOL_TIMEOUT" and result.retryable and cancelled.is_set()


@pytest.mark.asyncio
async def test_tool_exception_message_cannot_leak_input_secrets():
    async def handler(ctx, body):
        raise ValueError("labelled-private-key-and-query")

    result, _ = await execute(tools(handler))
    assert result.error_code == "TOOL_FAILED" and result.retryable
    assert "labelled-private" not in result.error_message


@pytest.mark.asyncio
async def test_provider_tool_budget_exhaustion_remains_a_workflow_budget_error():
    from app.services.agentic.budget import BudgetExceeded

    async def handler(ctx, body):
        raise BudgetExceeded("MAX_INPUT_TOKENS")

    with pytest.raises(BudgetExceeded) as caught:
        await execute(tools(handler))
    assert caught.value.code == "MAX_INPUT_TOKENS"


@pytest.mark.parametrize("timeout", [0, -1, float("inf"), float("nan")])
def test_tool_registration_rejects_unbounded_timeout(timeout):
    with pytest.raises(ValueError):
        tools(lambda *_: None, timeout=timeout)


def test_tool_registration_checks_schema_before_publication():
    with pytest.raises(SchemaError):
        tools(lambda *_: None, input_schema={"type": "not-a-json-type"})
