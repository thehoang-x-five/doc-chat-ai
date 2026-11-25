"""Execution telemetry contracts; no provider calls or model-quality assertions."""
import asyncio
import json
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi import FastAPI, HTTPException

from app.services.conversation import turn_observability as telemetry
from app.services.conversation.turn_runtime import TurnRuntime, TurnScope
from app.services.agentic.budget import BudgetExceeded
from app.services.agentic.contracts import ExecutionContext, ToolResult
from app.services.agentic.tool_registry import ToolDefinition, ToolRegistry


@pytest.fixture
def metrics(monkeypatch, caplog):
    instance = telemetry.ExecutionMetrics()
    monkeypatch.setattr(telemetry, "execution_metrics", instance)
    caplog.set_level(logging.INFO, logger=telemetry.__name__)
    return instance


def events(caplog, *, finished=True):
    return [value for record in caplog.records if record.name == telemetry.__name__
            and (value := json.loads(record.message))["event"] ==
            ("execution_finished" if finished else "execution_started")]


def runtime(surface="chat", **kwargs):
    scope = TurnScope(user_id=uuid4(), workspace_id=uuid4(), surface=surface,
                      resource_key="private-page-key" if surface == "notebook" else None)
    return TurnRuntime(scope, **kwargs)


@pytest.mark.asyncio
@pytest.mark.parametrize("surface", sorted(telemetry.SURFACES))
async def test_completion_is_one_execution_not_duplicate_adapter(surface, metrics, caplog):
    manager = SimpleNamespace(generate_completion=AsyncMock(return_value=("PRIVATE-ANSWER", "test", "selected")))
    executor = runtime(surface, manager=manager)
    assert await executor.completion([{"role": "user", "content": "PRIVATE-PROMPT"}], model="selected") == ("PRIVATE-ANSWER", "test", "selected")
    result, = events(caplog)
    assert result["schema_version"] == "turn-execution:v1"
    assert result["surface"] == surface and result["operation"] == "completion"
    assert result["status"] == "succeeded" and result["error_code"] == "none"
    assert result["trace_id"] == executor.trace_id and result["duration_ms"] >= 0
    assert len(events(caplog, finished=False)) == 1
    text = metrics.prometheus()
    assert 'status="succeeded",error="none"} 1' in text
    assert 'operation="completion"} 0' in text
    assert "PRIVATE-" not in caplog.text + text and "private-page-key" not in caplog.text + text
    assert str(executor.scope.user_id) not in caplog.text + text
    assert "provider=" not in text and "model=" not in text and "trace_id=" not in text


@pytest.mark.asyncio
@pytest.mark.parametrize("error,code,status", [
    (asyncio.CancelledError(), "cancelled", "cancelled"),
    (TimeoutError("SECRET-timeout"), "timeout", "failed"),
    (PermissionError("SECRET-source"), "access_denied", "failed"),
    (HTTPException(403, "SECRET-grant"), "access_denied", "failed"),
    (HTTPException(409, "AGENT_RUN_STOPPED"), "cancelled", "cancelled"),
    (HTTPException(409, "SECRET-conflict"), "access_denied", "failed"),
    (ValueError("TURN_MODEL_MISMATCH"), "model_mismatch", "failed"),
    (ValueError(["SECRET-unhashable"]), "invalid_request", "failed"),
    (BudgetExceeded("SECRET-budget"), "budget_exceeded", "failed"),
    (RuntimeError("SECRET-api-key"), "execution_failed", "failed"),
])
async def test_failures_keep_original_error_without_logging_raw_detail(error, code, status, metrics, caplog):
    original = AsyncMock(side_effect=error)
    with pytest.raises(type(error)) as caught:
        await runtime().invoke(original, timeout_seconds=1)
    assert original.await_count == 1
    if not isinstance(error, asyncio.CancelledError):
        assert caught.value is error
    result, = events(caplog)
    assert (result["error_code"], result["status"]) == (code, status)
    assert "SECRET" not in caplog.text + metrics.prometheus()
    assert all(record.exc_info is None for record in caplog.records if record.name == telemetry.__name__)
    assert 'operation="adapter"} 0' in metrics.prometheus()


@pytest.mark.asyncio
async def test_scope_validation_failure_and_model_mismatch_are_inside_completion_span(metrics, caplog):
    manager = SimpleNamespace(generate_completion=AsyncMock(return_value=("answer", "test", "other")))
    with pytest.raises(PermissionError):
        await runtime(manager=manager, validate=AsyncMock(side_effect=PermissionError("private"))).completion([])
    assert manager.generate_completion.await_count == 0
    with pytest.raises(ValueError, match="TURN_MODEL_MISMATCH"):
        await runtime(manager=manager).completion([], model="chosen")
    assert [row["error_code"] for row in events(caplog)] == ["access_denied", "model_mismatch"]
    assert manager.generate_completion.await_count == 1


def test_classification_never_compares_arbitrary_provider_objects(metrics):
    class PrivatePayload:
        def __eq__(self, other):
            raise RuntimeError("Do not inspect private error payloads")

    error = ValueError(PrivatePayload())
    with pytest.raises(ValueError) as caught:
        with telemetry.execution_span("chat", "adapter"):
            raise error
    assert caught.value is error


@pytest.mark.asyncio
async def test_parallel_nested_spans_have_distinct_parents_and_no_cross_request_context(metrics, caplog):
    roots = [uuid4().hex for _ in range(5)]
    barrier = asyncio.Event()
    ready = 0

    async def work(trace):
        nonlocal ready
        with telemetry.execution_span("group", "adapter", trace_id=trace) as parent:
            ready += 1
            if ready == len(roots):
                barrier.set()
            await barrier.wait()
            await asyncio.sleep(0)
            with telemetry.execution_span("group", "tool") as child:
                assert child.parent_span_id == parent.span_id and child.trace_id == trace
                await asyncio.sleep(0)

    await asyncio.wait_for(asyncio.gather(*(work(trace) for trace in roots)), 3)
    rows = events(caplog)
    assert len(rows) == 10 and len({row["span_id"] for row in rows}) == 10
    for trace in roots:
        pair = [row for row in rows if row["trace_id"] == trace]
        assert len(pair) == 2
        assert pair[0]["parent_span_id"] == pair[1]["span_id"]
    with telemetry.execution_span("chat", "tool") as fresh:
        assert fresh.parent_span_id is None and fresh.trace_id not in roots
    active = [line for line in metrics.prometheus().splitlines()
              if line.startswith("thedocai_ai_executions_active{")]
    assert len(active) == 3 and all(line.endswith(" 0") for line in active)


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["normal", "closed", "timeout", "failure", "cancel"])
async def test_stream_has_one_terminal_event_and_closes_provider(kind, metrics, caplog):
    closed = asyncio.Event()
    entered = asyncio.Event()

    async def generate(**kwargs):
        try:
            entered.set()
            if kind in {"timeout", "cancel"}:
                await asyncio.sleep(10)
            yield "PRIVATE-first"
            if kind == "failure":
                raise RuntimeError("PRIVATE-error")
            yield "PRIVATE-second"
        finally:
            closed.set()

    executor = runtime("notebook", manager=SimpleNamespace(stream_chat_completion=generate))
    stream = executor.completion_stream([], first_token_seconds=.01 if kind == "timeout" else 2)
    if kind == "closed":
        assert await anext(stream) == "PRIVATE-first"
        # Closing in a different task must not reset another context's token.
        await asyncio.create_task(stream.aclose())
    elif kind == "cancel":
        task = asyncio.create_task(anext(stream))
        await entered.wait()
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
    elif kind in {"timeout", "failure"}:
        with pytest.raises(asyncio.TimeoutError if kind == "timeout" else RuntimeError):
            _ = [item async for item in stream]
    else:
        assert len([item async for item in stream]) == 2
    assert closed.is_set()
    result, = events(caplog)
    assert result["operation"] == "stream"
    assert result["error_code"] == {"normal": "none", "closed": "interrupted", "timeout": "timeout",
                                    "failure": "execution_failed", "cancel": "cancelled"}[kind]
    assert "PRIVATE" not in caplog.text + metrics.prometheus()
    assert 'operation="stream"} 0' in metrics.prometheus()


@pytest.mark.asyncio
async def test_stream_factory_failure_before_iterator_creation_is_counted(metrics, caplog):
    def fail(**kwargs):
        raise RuntimeError("PRIVATE-factory")
    with pytest.raises(RuntimeError):
        _ = [item async for item in runtime(manager=SimpleNamespace(stream_chat_completion=fail)).completion_stream([])]
    assert events(caplog)[0]["error_code"] == "execution_failed"


@pytest.mark.asyncio
@pytest.mark.parametrize("kind,code", [("success", "none"), ("schema", "invalid_request"),
    ("policy", "access_denied"), ("returned_failure", "execution_failed"), ("timeout", "timeout")])
async def test_tool_returned_failures_and_policy_denial_not_misreported_success(kind, code, metrics, caplog):
    handler = AsyncMock(return_value=ToolResult(success=kind != "returned_failure", error_code="PRIVATE-code"))
    if kind == "timeout":
        async def slow(*args):
            await asyncio.sleep(10)
        handler.side_effect = slow
    registry = ToolRegistry()
    ctx = ExecutionContext(user_id=uuid4(), workspace_id=uuid4(),
        surface="notebook" if kind == "policy" else "chat")
    registry.register(ToolDefinition(name="fixture", version="v1", risk="read_only", timeout_seconds=.01,
        input_schema={"type": "object", "required": ["query"]}, output_schema={"type": "object"}, handler=handler))
    result, _ = await registry.execute("fixture:v1", context=ctx, step_key="PRIVATE-step",
        tool_input={} if kind == "schema" else {"query": "PRIVATE-query"})
    assert result.success == (kind == "success")
    row, = events(caplog)
    assert row["operation"] == "tool" and row["error_code"] == code
    assert row["trace_id"] == str(ctx.run_id)
    assert handler.await_count == (0 if kind in {"schema", "policy"} else 1)
    assert "PRIVATE" not in caplog.text + metrics.prometheus()


def test_histogram_buckets_are_cumulative_and_labels_bounded(metrics):
    span = telemetry.ExecutionSpan(uuid4().hex, uuid4().hex, None, "chat", "tool")
    for seconds in (.05, 2, 200):
        metrics.start("chat", "tool")
        metrics.finish(span, "succeeded", seconds)
    text = metrics.prometheus()
    for limit, count in [("0.1", 1), ("1.0", 1), ("5.0", 2), ("180.0", 2), ("+Inf", 3)]:
        assert f'operation="tool",le="{limit}"}} {count}' in text
    assert 'operation="tool"} 3' in text and 'operation="tool"} 202.050000000' in text
    with pytest.raises(ValueError):
        with telemetry.execution_span("PRIVATE-tenant", "tool"):
            pytest.fail("Invalid labels must be rejected")


def test_correlation_ids_cannot_log_arbitrary_client_text(metrics, caplog):
    with telemetry.execution_span("chat", "tool", trace_id="SECRET\nInjected") as span:
        UUID(span.trace_id)
    assert "SECRET" not in caplog.text
    assert telemetry.correlation_id("abcdef12-345") == "abcdef12-345"


@pytest.mark.asyncio
async def test_broken_optional_logger_does_not_replay_or_fail_operation(monkeypatch, metrics):
    monkeypatch.setattr(telemetry.logger, "info", lambda *args, **kwargs: (_ for _ in ()).throw(OSError("disk")))
    operation = AsyncMock(return_value="once")
    assert await runtime().invoke(operation, timeout_seconds=1) == "once"
    assert operation.await_count == 1 and 'status="succeeded",error="none"} 1' in metrics.prometheus()


@pytest.mark.asyncio
@pytest.mark.parametrize("role,expected", [(None, 401), ("USER", 403), ("ADMIN", 200)])
async def test_metrics_api_uses_existing_admin_auth_and_no_store(role, expected, metrics):
    from app.api.deps import get_current_user
    from app.api.v1.admin import router
    app = FastAPI()
    app.include_router(router)

    async def principal():
        if role is None:
            raise HTTPException(401, "Authentication required")
        return SimpleNamespace(role_global=role, is_active=True)

    app.dependency_overrides[get_current_user] = principal
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        response = await client.get("/admin/ai-execution/metrics")
    assert response.status_code == expected
    if expected == 200:
        assert response.headers["cache-control"] == "no-store"
        assert response.headers["x-ai-metrics-scope"] == "process"
        assert response.headers["x-ai-metrics-instance"] == metrics.instance_id
        assert response.headers["content-type"].startswith("text/plain; version=0.0.4")
        assert "# TYPE thedocai_ai_executions_total counter" in response.text
    else:
        assert "# TYPE" not in response.text and "x-ai-metrics-instance" not in response.headers
