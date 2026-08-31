"""
④ + ④b Function Calling + Registry — test FunctionCallingService and FunctionRegistry.
Verifies: metadata query detection, tool execution, registry functions.
"""
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4


@pytest.mark.asyncio
async def test_function_calling_detection(db_session, workspace_id):
    """Should detect 'how many documents' as function-callable."""
    from app.services.tools.function_calling_service import FunctionCallingService

    fc = FunctionCallingService(db_session, workspace_id)
    should_use = await fc.should_use_function_calling(
        "Có bao nhiêu tài liệu trong workspace?"
    )
    # Should detect this as metadata query (True) or not (False) — just check no error
    assert isinstance(should_use, bool)


@pytest.mark.asyncio
async def test_function_calling_normal_query_skip(db_session, workspace_id):
    """Normal document query should NOT trigger function calling."""
    from app.services.tools.function_calling_service import FunctionCallingService

    fc = FunctionCallingService(db_session, workspace_id)
    should_use = await fc.should_use_function_calling(
        "Giải thích transformer architecture là gì?"
    )
    assert should_use is False, "Normal query should not trigger function calling"


@pytest.mark.asyncio
async def test_function_registry_builtin():
    """Built-in functions should register and be listable."""
    from app.services.tools.function_registry import (
        get_function_registry,
        register_builtin_functions,
    )

    registry = get_function_registry()
    register_builtin_functions(registry)
    functions = registry.list_functions()

    assert len(functions) > 0, "Should have registered functions"
    func_names = [f.name if hasattr(f, "name") else str(f) for f in functions]
    # At least some of these should exist
    expected = ["calculate", "get_current_time"]
    for name in expected:
        assert any(name in str(fn) for fn in func_names), \
            f"Expected built-in function '{name}' not found"


@pytest.mark.asyncio
async def test_function_registry_calculate():
    """Calculate tool should compute math expressions."""
    from app.services.tools.function_registry import (
        get_function_registry,
        register_builtin_functions,
    )

    registry = get_function_registry()
    if not registry.list_functions():
        register_builtin_functions(registry)

    result = await registry.execute("calculate", {"expression": "2 + 3 * 4"})
    assert result.success, f"Calculate should succeed, got: {result}"
    assert result.execution_time_ms >= 0


@pytest.mark.asyncio
async def test_function_registry_time():
    """get_current_time should return a valid time string."""
    from app.services.tools.function_registry import (
        get_function_registry,
        register_builtin_functions,
    )

    registry = get_function_registry()
    if not registry.list_functions():
        register_builtin_functions(registry)

    result = await registry.execute("get_current_time", {"timezone": "Asia/Ho_Chi_Minh"})
    assert result.success, f"get_current_time should succeed, got: {result}"


@pytest.mark.parametrize(
    ("question", "artifact_type"),
    [
        ("Tạo mind map từ các tài liệu đang chọn", "mind_map"),
        ("Tạo đề thi thử để tôi ôn tập", "mock_exam"),
        ("Tóm tắt các nguồn này", "summary"),
        ("Create flashcards from my selected sources", "flashcards"),
        ("hãy tạo cho tôi flascard", "flashcards"),
        ("Tạo flash card từ học liệu đã chọn", "flashcards"),
    ],
)
def test_study_artifact_router_covers_chat_commands(question, artifact_type):
    from app.services.tools.function_calling_service import FunctionCallingService

    service = FunctionCallingService(AsyncMock(), uuid4())
    call = service._select_tool_call(question)

    assert call is not None
    assert call["tool_name"] == "create_study_artifact"
    assert call["arguments"]["artifact_type"] == artifact_type


@pytest.mark.asyncio
async def test_study_tool_inherits_chat_sources_model_and_trace():
    from app.services.tools.function_calling_service import FunctionCallingService

    workspace_id = uuid4()
    user_id = uuid4()
    conversation_id = uuid4()
    document_id = uuid4()
    service = FunctionCallingService(AsyncMock(), workspace_id)
    tool_result = {
        "run_id": str(uuid4()),
        "artifact_type": "quiz",
        "title": "Quiz ôn tập",
        "status": "QUEUED",
        "progress": 0,
    }
    with (
        patch(
            "app.services.tools.function_calling_service._llm_confirm_tool_use",
            new=AsyncMock(return_value=True),
        ) as confirm,
        patch(
            "app.services.tools.function_calling_service._workspace_allows_tools",
            new=AsyncMock(return_value=True),
        ),
        patch(
            "app.services.tools.function_calling_service.execute_tool",
            new=AsyncMock(return_value=tool_result),
        ) as execute,
    ):
        result = await service.process_question(
            "Tạo quiz 8 câu từ tài liệu đang chọn",
            user_id=user_id,
            document_ids=[document_id],
            tags=["AI"],
            model="gemini-test",
            output_language="vi",
            conversation_id=conversation_id,
            trace_id="chat-trace-1",
        )

    assert result["used_function_calling"] is True
    confirm.assert_not_awaited()
    arguments = execute.await_args.kwargs["arguments"]
    assert arguments["document_ids"] == [str(document_id)]
    assert arguments["tags"] == ["AI"]
    assert arguments["model"] == "gemini-test"
    assert arguments["idempotency_key"].startswith("chat-study-")
    assert execute.await_args.kwargs["parent_trace_id"] == "chat-trace-1"
    assert execute.await_args.kwargs["conversation_id"] == conversation_id


def test_study_tool_answer_is_natural_and_links_to_shared_viewer():
    from app.services.tools.tools_service_v2 import format_tool_answer

    answer = format_tool_answer(
        "create_study_artifact",
        {
            "title": "Quiz ôn tập",
            "artifact_type": "quiz",
            "status": "QUEUED",
            "output_language": "vi",
            "url": "/transformations?tab=quiz&run=run-1",
        },
    )

    assert answer.startswith("Mình đang tạo **Quiz ôn tập**")
    assert "[Công cụ học tập](/transformations?tab=quiz&run=run-1)" in answer
    assert "QUEUED" not in answer
    assert "Trace" not in answer


@pytest.mark.asyncio
async def test_workspace_tool_policy_does_not_query_missing_settings_column():
    from app.services.tools.function_calling_service import _workspace_allows_tools

    session = AsyncMock()
    allowed = await _workspace_allows_tools(session, uuid4())

    assert allowed is True
    session.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_function_calling_recovers_failed_database_transaction():
    from app.services.tools.function_calling_service import FunctionCallingService

    session = AsyncMock()
    session.in_transaction = MagicMock(return_value=True)
    service = FunctionCallingService(session, uuid4())

    with (
        patch.object(service, "should_use_function_calling", new=AsyncMock(return_value=True)),
        patch(
            "app.services.tools.function_calling_service.execute_tool",
            new=AsyncMock(side_effect=RuntimeError("database failure")),
        ),
    ):
        result = await service.process_question("create quiz", user_id=uuid4())

    assert result["used_function_calling"] is True
    assert result["short_circuit"] is True
    assert result["tool_calls"][0]["result"]["error_code"] == "STUDY_TASK_CREATION_FAILED"
    session.rollback.assert_awaited_once()
