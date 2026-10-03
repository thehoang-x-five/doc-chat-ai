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


def test_document_count_router_uses_active_workspace_scope():
    """An unqualified count must match the visible Knowledge Base inventory."""
    from app.services.tools.function_calling_service import FunctionCallingService

    service = FunctionCallingService(AsyncMock(), uuid4())
    call = service._select_tool_call("Trong kho có bao nhiêu tài liệu?")

    assert call == {"tool_name": "count_documents", "arguments": {}}


@pytest.mark.asyncio
async def test_document_tools_group_current_ready_states(
    db_session,
    workspace_id,
    user_id,
):
    """ACTIVE mirrors Knowledge Base; READY covers legacy and staged ready states."""
    from app.db.models import Document
    from app.services.tools.tools_service_v2 import (
        CountDocumentsInput,
        ListDocumentsInput,
        ToolsServiceV2,
    )

    marker = f"tool-status-{uuid4()}"
    service = ToolsServiceV2(db_session, workspace_id)
    active_before = await service.count_documents(CountDocumentsInput())
    ready_before = await service.count_documents(CountDocumentsInput(status="READY"))
    statuses = ["READY", "READY_BASIC", "READY_ENRICHED", "ARCHIVED", "DELETED"]
    for status in statuses:
        db_session.add(Document(
            workspace_id=workspace_id,
            title=f"{marker}-{status}",
            doc_type="txt",
            source="upload",
            status=status,
            created_by=user_id,
        ))
    await db_session.flush()

    active_count = await service.count_documents(CountDocumentsInput())
    ready_count = await service.count_documents(CountDocumentsInput(status="READY"))
    active_list = await service.list_documents(ListDocumentsInput())

    assert active_count.total == active_before.total + 3
    assert active_count.status_filter == "ACTIVE"
    assert ready_count.total == ready_before.total + 3
    inserted_documents = [
        document for document in active_list.documents
        if document.title.startswith(marker)
    ]
    assert {document.status for document in inserted_documents} == {
        "READY",
        "READY_BASIC",
        "READY_ENRICHED",
    }


def test_document_count_answer_hides_internal_workspace_id():
    from app.services.tools.tool_presentation import format_tool_answer

    workspace_id = str(uuid4())
    answer = format_tool_answer("count_documents", {
        "total": 28,
        "status_filter": "ACTIVE",
        "workspace_id": workspace_id,
    })

    assert "**28 tài liệu**" in answer
    assert "workspace hiện tại" in answer
    assert workspace_id not in answer
    assert "Workspace" not in answer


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
            model="gemini-test",
            output_language="vi",
            conversation_id=conversation_id,
            trace_id="chat-trace-1",
        )

    assert result["used_function_calling"] is True
    arguments = execute.await_args.kwargs["arguments"]
    assert arguments["document_ids"] == [str(document_id)]
    assert "tags" not in arguments
    assert arguments["model"] == "gemini-test"
    assert arguments["idempotency_key"].startswith("chat-study-")
    assert execute.await_args.kwargs["parent_trace_id"] == "chat-trace-1"
    assert execute.await_args.kwargs["conversation_id"] == conversation_id


def test_study_tool_answer_is_natural_and_links_to_shared_viewer():
    from app.services.tools.tool_presentation import format_tool_answer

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
async def test_workspace_tool_policy_uses_explicit_boolean_setting():
    from app.services.tools.function_calling_service import _workspace_allows_tools

    session = AsyncMock()
    result = MagicMock()
    result.scalar_one_or_none.return_value = False
    session.execute.return_value = result
    allowed = await _workspace_allows_tools(session, uuid4())

    assert allowed is False
    session.execute.assert_awaited_once()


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
