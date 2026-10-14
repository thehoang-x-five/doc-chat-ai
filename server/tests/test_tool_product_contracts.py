"""Tool intent, presentation, authorization and API contracts."""
import asyncio
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI

from app.services.tools.function_calling_service import FunctionCallingService
from app.services.tools.tool_presentation import format_tool_answer, format_tool_batch_answer
from app.services.tools.study_tool_routes import tool_request_language


@pytest.mark.parametrize("question", [
    "Quiz là gì?", "What are flashcards?", "Đừng tạo flashcard, chỉ giải thích thôi",
    "Do not create a quiz", "Cách tạo quiz?", "Ví dụ câu lệnh tạo quiz",
    "Có bao nhiêu loại mạng neural?", "Trong tài liệu có bao nhiêu loại mạng neural?",
    "Liệt kê các khái niệm trong tài liệu", "Explain how to generate flashcards",
    "Dựa trên lịch sử quiz thực tế của tôi và học liệu Iris đã chọn, hãy nêu điểm yếu cần ôn tiếp và đề xuất một hành động học 30 phút. Nếu chưa đủ bài làm để biết điểm yếu, hãy nói rõ và đề xuất bài chẩn đoán thay vì giả vờ cá nhân hóa.",
    "Bài làm quiz của tôi cho thấy điểm yếu nào?",
    "Cho tôi biết quiz nào phù hợp để học tiếp.",
])
def test_non_commands_do_not_call_tools(question):
    assert FunctionCallingService(None, uuid4())._select_tool_calls(question) == []


@pytest.mark.parametrize("question", [
    "Bạn có thể tạo quiz 10 câu cho tôi không?",
    "Could you create 10 quiz questions for me?",
])
def test_polite_creation_requests_call_tools(question):
    calls = FunctionCallingService(None, uuid4())._select_tool_calls(question)
    assert len(calls) == 1
    assert calls[0]["tool_name"] == "create_study_artifact"
    assert calls[0]["arguments"]["artifact_type"] == "quiz"
    assert calls[0]["arguments"]["count"] == 10


@pytest.mark.parametrize(("question", "expected"), [
    ("Tạo quiz 8 câu và flashcard 12 thẻ từ tài liệu", ["quiz", "flashcards"]),
    ("Create flashcards and a quiz from my documents", ["flashcards", "quiz"]),
    ("Tạo quiz về flashcard", ["quiz"]),
])
def test_multiple_tasks_preserve_mention_order(question, expected):
    calls = FunctionCallingService(None, uuid4())._select_tool_calls(question)
    assert [call["arguments"]["artifact_type"] for call in calls] == expected


def test_valid_negative_constraint_does_not_cancel_creation():
    calls = FunctionCallingService(None, uuid4())._select_tool_calls("Tạo quiz không có câu tự luận")
    assert [call["arguments"]["artifact_type"] for call in calls] == ["quiz"]


def test_natural_content_search_routes_to_context_tool():
    call = FunctionCallingService(None, uuid4())._select_tool_call(
        "Tìm trong tài liệu đoạn nói về fallback ladder"
    )
    assert call == {"tool_name": "search_document_content", "arguments": {"query": "fallback ladder", "limit": 10}}


@pytest.mark.parametrize("question", [
    "Liệt kê 10 tài liệu trong kho.",
    "Cho tôi danh sách 10 học liệu trong workspace.",
    "List 10 documents in my library.",
    "Show the top 10 files in my workspace.",
])
def test_numbered_document_list_commands_route_to_list_tool(question):
    call = FunctionCallingService(None, uuid4())._select_tool_call(question)
    assert call == {"tool_name": "list_documents", "arguments": {"limit": 10}}


def test_compound_document_count_and_list_request_routes_both_tools():
    calls = FunctionCallingService(None, uuid4())._select_tool_calls(
        "Workspace này có bao nhiêu tài liệu? Liệt kê đầy đủ tên của chúng."
    )

    assert calls == [
        {"tool_name": "count_documents", "arguments": {}},
        {"tool_name": "list_documents", "arguments": {"limit": 50}},
    ]


@pytest.mark.parametrize(("question", "tool_name"), [
    ("Trong kho có bao nhiêu tài liệu?", "count_documents"),
    ("Liệt kê tài liệu trong kho.", "list_documents"),
    ('Tìm tài liệu "hoc ml" trong kho.', "search_documents"),
    ('Thông tin chi tiết tài liệu "hoc ml".', "get_document_info"),
    ("Liệt kê tài liệu mới nhất trong kho.", "get_recent_documents"),
    ("Thống kê tài liệu trong workspace.", "get_document_stats"),
    ('Mở tài liệu "hoc ml".', "get_document_chunks"),
    ("Tìm trong tài liệu đoạn nói về dữ liệu.", "search_document_content"),
])
def test_every_document_tool_has_a_natural_chat_route(question, tool_name):
    call = FunctionCallingService(None, uuid4())._select_tool_call(question)
    assert call is not None and call["tool_name"] == tool_name


@pytest.mark.parametrize(("question", "artifact_type"), [
    ("Tóm tắt học liệu đang chọn.", "summary"),
    ("Tạo sổ tay học tập.", "study_guide"),
    ("Tạo bảng khái niệm chính.", "key_concepts"),
    ("Tạo FAQ từ tài liệu.", "faq"),
    ("Tạo quiz 10 câu.", "quiz"),
    ("Tạo 15 flashcards.", "flashcards"),
    ("So sánh tài liệu đang chọn.", "compare_sources"),
    ("Tạo sơ đồ tư duy.", "mind_map"),
    ("Tạo podcast học tập.", "audio_script"),
    ("Tạo đề thi thử.", "mock_exam"),
    ("Tạo kế hoạch học tập.", "study_plan"),
    ("Tạo bản đọc và chú thích.", "annotated_reading"),
    ("Tạo bảng vẽ học tập.", "canvas_board"),
    ("Tạo case study.", "case_study"),
    ("Tạo đề cương thi.", "exam_outline"),
    ("Tạo bài giảng 5 phút.", "five_min_lesson"),
])
def test_every_study_artifact_has_a_natural_chat_route(question, artifact_type):
    call = FunctionCallingService(None, uuid4())._select_tool_call(question)
    assert call is not None
    assert call["tool_name"] == "create_study_artifact"
    assert call["arguments"]["artifact_type"] == artifact_type


@pytest.mark.parametrize(("question", "language"), [
    ("Create a quiz from my documents", "en"),
    ("Tạo quiz bằng tiếng Anh", "en"), ("Tạo quiz về machine learning", "vi"),
    ("Create a quiz in Vietnamese", "vi"),
])
def test_tool_language(question, language):
    assert tool_request_language(question) == language


@pytest.mark.asyncio
async def test_partial_failure_reports_each_task_and_keeps_context():
    session = AsyncMock()
    policy_result = MagicMock()
    policy_result.scalar_one_or_none.return_value = True
    session.execute.return_value = policy_result
    session.in_transaction = MagicMock(return_value=True)
    router = FunctionCallingService(session, uuid4())
    calls = []

    async def execute(**kwargs):
        calls.append(kwargs)
        if len(calls) == 2:
            raise asyncio.TimeoutError()
        args = kwargs["arguments"]
        return {"run_id": "run-1", "status": "QUEUED", "title": args["title"], "url": "/transformations?run=run-1"}

    with patch("app.services.tools.function_calling_service.execute_tool", side_effect=execute):
        result = await router.process_question(
            "Create 8 questions for a quiz and 12 flashcards", user_id=uuid4(),
            document_ids=[uuid4()], conversation_id=uuid4(), model="test-model",
        )
    assert len(result["tool_calls"]) == 2
    assert result["tool_calls"][0]["result"]["run_id"] == "run-1"
    assert result["tool_calls"][1]["result"]["error_code"] == "TOOL_TIMEOUT"
    assert "I've started" in result["answer"] and "couldn't start" in result["answer"]
    assert calls[0]["arguments"]["count"] == 8
    assert calls[1]["arguments"]["count"] == 12
    assert calls[0]["arguments"]["idempotency_key"] != calls[1]["arguments"]["idempotency_key"]
    assert all(call["arguments"]["output_language"] == "en" for call in calls)
    session.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_two_successful_study_tasks_return_one_combined_answer():
    session = AsyncMock()
    policy_result = MagicMock()
    policy_result.scalar_one_or_none.return_value = True
    session.execute.return_value = policy_result
    session.in_transaction = MagicMock(return_value=False)
    router = FunctionCallingService(session, uuid4())
    calls = []

    async def execute(**kwargs):
        calls.append(kwargs)
        artifact_type = kwargs["arguments"]["artifact_type"]
        return {
            "run_id": f"run-{artifact_type}",
            "artifact_type": artifact_type,
            "status": "QUEUED",
            "title": kwargs["arguments"]["title"],
            "url": f"/transformations?run=run-{artifact_type}",
        }

    with patch("app.services.tools.function_calling_service.execute_tool", side_effect=execute):
        result = await router.process_question(
            "Tạo quiz và flashcard cho tôi",
            user_id=uuid4(), document_ids=[uuid4()], conversation_id=uuid4(),
        )

    assert [call["arguments"]["artifact_type"] for call in calls] == ["quiz", "flashcards"]
    assert result["short_circuit"] is True
    assert len(result["tool_calls"]) == 2
    assert "2 nội dung học tập" in result["answer"]
    assert result["answer"].count("Quiz ôn tập") == 1
    assert result["answer"].count("Flashcard ôn tập") == 1
    assert result["answer"].count("Công cụ học tập") == 1


@pytest.mark.asyncio
async def test_metadata_failure_never_becomes_rag_noop():
    session = AsyncMock()
    policy_result = MagicMock()
    policy_result.scalar_one_or_none.return_value = True
    session.execute.return_value = policy_result
    session.in_transaction = MagicMock(return_value=True)
    with patch("app.services.tools.function_calling_service.execute_tool", side_effect=RuntimeError("secret-db-host")):
        result = await FunctionCallingService(session, uuid4()).process_question("How many documents are in my library?")
    assert result["used_function_calling"] and result["short_circuit"]
    assert "couldn't retrieve" in result["answer"]
    assert "secret-db-host" not in result["answer"]


def test_list_presentation_is_localized_and_reports_truncation():
    result = {"total": 28, "documents": [{"title": "[Click](https://example.com)", "status": "READY_ENRICHED", "doc_type": "pdf"}]}
    vi = format_tool_answer("list_documents", result, "vi")
    en = format_tool_answer("list_documents", result, "en")
    assert "28 tài liệu" in vi and "Đã làm giàu" in vi and "PDF" in vi
    assert "28 documents" in en and "Enriched" in en and "PDF" in en
    assert "READY_ENRICHED" not in vi
    assert "[Click](https://example.com)" not in vi
    assert "No matching" in format_tool_answer("search_documents", {"documents": [], "total": 0}, "en")


def test_multiple_study_tools_render_as_one_natural_response():
    outcomes = [
        {
            "tool": "create_study_artifact",
            "outcome": "success",
            "result": {"artifact_type": "quiz", "title": "Quiz ôn tập", "status": "QUEUED"},
        },
        {
            "tool": "create_study_artifact",
            "outcome": "success",
            "result": {"artifact_type": "flashcards", "title": "Flashcard ôn tập", "status": "QUEUED"},
        },
    ]

    answer = format_tool_batch_answer(outcomes, "vi")

    assert "2 nội dung học tập" in answer
    assert answer.count("Quiz ôn tập") == 1
    assert answer.count("Flashcard ôn tập") == 1
    assert answer.count("Công cụ học tập") == 1
    assert "Mình đang tạo" not in answer


def test_partial_study_batch_summarizes_success_and_failure_once():
    outcomes = [
        {
            "tool": "create_study_artifact",
            "outcome": "success",
            "result": {"artifact_type": "quiz", "title": "Practice quiz", "status": "QUEUED"},
        },
        {
            "tool": "create_study_artifact",
            "outcome": "error",
            "result": {"artifact_type": "flashcards", "title": "Flashcards", "error_code": "TOOL_TIMEOUT"},
        },
    ]

    answer = format_tool_batch_answer(outcomes, "en")

    assert "1 learning activity" in answer
    assert "couldn't start **Flashcards**" in answer
    assert answer.count("Study Tools") == 1


def test_sse_metadata_serializes_database_decimals():
    from app.services.conversation.chat_pipeline import StreamEvent, StreamEventType

    payload = StreamEvent(
        type=StreamEventType.METADATA,
        data={"tool_calls": [{"result": {"total_size_mb": Decimal("12.5")}}]},
    ).to_sse()
    assert '"total_size_mb": 12.5' in payload


@pytest.mark.asyncio
async def test_tool_evidence_is_persisted_in_assistant_runtime_metadata():
    from app.services.conversation.chat_pipeline import ChatPipeline, StreamEventType

    session = AsyncMock()
    assistant = SimpleNamespace(
        id=uuid4(), provider="direct-execution", model="function-calling",
        latency_ms=24, message_metadata={},
    )
    pipeline = ChatPipeline(session)
    pipeline._current_trace_id = "tool-trace"
    pipeline._current_request_metadata = {
        "mode": "hybrid", "rag_only": False, "llm_only": False,
        "image_generation_mode": False, "model_requested": "auto",
        "cache_key_parts": {},
    }
    pipeline._current_runtime_metadata = {
        "tool_calls": [{
            "tool": "get_document_stats", "outcome": "success",
            "result": {
                "total_size_mb": Decimal("12.5"),
                "evidence": {"kind": "workspace_database", "citation_policy": "database_provenance"},
            },
        }],
        "stage_timings_ms": {"function_calling": 12},
        "cache": {"hit": False, "key_parts": {}},
    }

    with patch("app.queue.tasks.memori_tasks.create_rolling_summary_task.delay"), \
         patch("app.queue.tasks.memori_tasks.auto_title_conversation_task.delay"):
        event = await pipeline._emit_saved_and_schedule_summary(assistant, uuid4())

    assert event.type == StreamEventType.SAVED
    assert assistant.message_metadata["tool_calls"][0]["result"]["total_size_mb"] == 12.5
    assert assistant.message_metadata["tool_calls"][0]["result"]["evidence"]["citation_policy"] == "database_provenance"
    assert assistant.message_metadata["stage_timings_ms"] == {"function_calling": 12}
    session.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_study_bound_prevents_partial_execution():
    with patch("app.services.tools.function_calling_service.execute_tool", new=AsyncMock()) as execute:
        result = await FunctionCallingService(None, uuid4()).process_question("Create quiz, flashcards, mind map, study plan and podcast")
    execute.assert_not_awaited()
    assert result["short_circuit"] and "four" in result["answer"]


ROUTES = [
    ("/documents/count", {}), ("/documents/list", {"limit": 1}),
    ("/documents/stats", {}), ("/documents/search", {"query": "Active"}),
    ("/documents/recent", {}), ("/documents/largest", {}),
    ("/documents/by-type", {"file_type": "txt"}),
    ("/documents/by-date", {"days_ago": 7}),
    ("/analytics/chat-stats", {}), ("/analytics/most-cited", {}), ("/workspace/storage", {}),
]


@pytest.mark.asyncio
async def test_tools_api_all_routes_authorize_and_execute(db_session, user_id):
    from app.api.v1.tools import router
    from app.api.deps import get_db, get_current_user
    from app.db.models import Workspace, WorkspaceUser, Document, DocumentVersion, Chunk
    from app.services.tools.tools_service_v2 import execute_tool
    workspace = Workspace(id=uuid4(), name="Tool contract test", owner_id=user_id)
    foreign = Workspace(id=uuid4(), name="Other workspace", owner_id=user_id)
    db_session.add_all([workspace, foreign])
    await db_session.flush()
    db_session.add(WorkspaceUser(workspace_id=workspace.id, user_id=user_id, role="OWNER"))
    documents = []
    for index, status in enumerate(["READY", "READY_ENRICHED", "ARCHIVED"]):
        doc = Document(id=uuid4(), workspace_id=workspace.id, title=f"Active {index}", doc_type="txt", source="upload", status=status)
        documents.append(doc)
        db_session.add(doc)
        await db_session.flush()
        db_session.add(DocumentVersion(document_id=doc.id, version=1, original_file_key="test", size_bytes=10 * (index + 1), mime_type="text/plain"))
    await db_session.flush()

    app = FastAPI()
    app.include_router(router)
    async def database():
        yield db_session
    app.dependency_overrides[get_db] = database
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=user_id)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        for route, params in ROUTES:
            denied = await client.get("/tools" + route, params={**params, "workspace_id": str(foreign.id)})
            assert denied.status_code == 403, (route, denied.text)
            response = await client.get("/tools" + route, params={**params, "workspace_id": str(workspace.id)})
            assert response.status_code == 200, (route, response.text)
            data = response.json()
            if route == "/documents/count":
                assert data["total"] == 2
            if route == "/documents/list":
                assert data["total"] == 2 and len(data["documents"]) == 1
                assert data["documents"][0]["file_size"] is not None
            if route == "/documents/stats":
                assert data["total_documents"] == 2
                assert data["by_type"] == {"txt": 2}
            if route == "/workspace/storage":
                assert data["total_size_bytes"] == 30
        invalid = await client.get("/tools/documents/list", params={"workspace_id": str(workspace.id), "limit": 101})
        assert invalid.status_code == 422

    with pytest.raises(PermissionError):
        await execute_tool("count_documents", {}, db_session, foreign.id, user_id=user_id)
    foreign_doc = Document(id=uuid4(), workspace_id=foreign.id, title="Foreign", doc_type="txt", source="upload")
    db_session.add(foreign_doc)
    await db_session.flush()
    with pytest.raises(PermissionError):
        await execute_tool("get_document_chunks", {"document_ids": [str(foreign_doc.id)]}, db_session, workspace.id, user_id=user_id)
    latest = DocumentVersion(id=uuid4(), document_id=documents[0].id, version=2, original_file_key="test-latest", size_bytes=50)
    db_session.add(latest)
    await db_session.flush()
    db_session.add(Chunk(document_version_id=latest.id, chunk_index=0, content="unique regression evidence",
                         page_start=1, page_end=1, source_metadata={"provenance": [{"page_idx": 0}, {"page_idx": 4}]}))
    await db_session.flush()
    from app.services.tools.tools_service_v2 import ToolsServiceV2, SearchDocumentContentInput, DocumentStatsInput
    service = ToolsServiceV2(db_session, workspace.id)
    stats = await service.get_document_stats(DocumentStatsInput())
    assert stats["total_size_bytes"] == 70 and stats["total_chunks"] == 1
    assert (await service.get_storage_usage())["total_size_bytes"] == 80
    retrieved = await service.search_document_content(SearchDocumentContentInput(query="unique regression"))
    assert retrieved["citations"][0]["page_end"] == 5
    assert len(retrieved["citations"][0]["provenance"]) == 2
    empty = await service.search_document_content(SearchDocumentContentInput(query="unique regression", document_ids=[]))
    assert empty["total"] == 0
    # Fixture rolls back every test row; no background tasks are enqueued.


@pytest.mark.asyncio
async def test_document_tools_search_vietnamese_without_accents_and_keep_real_citations(db_session, user_id):
    from app.db.models import Chunk, Document, DocumentVersion, Workspace, WorkspaceUser

    workspace = Workspace(id=uuid4(), name="Accent search", owner_id=user_id)
    document = Document(
        id=uuid4(), workspace_id=workspace.id, title="học ml", doc_type="txt",
        source="upload", status="READY_ENRICHED",
    )
    db_session.add_all([workspace, document])
    await db_session.flush()
    db_session.add(WorkspaceUser(workspace_id=workspace.id, user_id=user_id, role="OWNER"))
    version = DocumentVersion(
        id=uuid4(), document_id=document.id, version=1,
        original_file_key="accent-search", size_bytes=128, mime_type="text/plain",
    )
    db_session.add(version)
    await db_session.flush()
    chunk = Chunk(
        document_version_id=version.id, chunk_index=0,
        content="Quy trình tiền xử lý dữ liệu trước khi huấn luyện.",
        page_start=2, page_end=2, importance_score=0.7,
    )
    db_session.add(chunk)
    await db_session.flush()

    router = FunctionCallingService(db_session, workspace.id)
    for prompt in ('Tìm tài liệu "hoc ml" trong kho.', 'Tìm tài liệu "Machine Learning" trong kho.'):
        result = await router.process_question(prompt, user_id=user_id)
        assert result["short_circuit"] is True
        assert result["tool_calls"][0]["result"]["documents"][0]["title"] == "học ml"
        assert result["tool_calls"][0]["result"]["evidence"]["citation_policy"] == "database_provenance"

    info = await router.process_question('Thông tin chi tiết tài liệu "hoc ml".', user_id=user_id)
    assert info["tool_calls"][0]["result"]["document"]["id"] == str(document.id)

    opened = await router.process_question('Mở tài liệu "hoc ml".', user_id=user_id)
    assert opened["short_circuit"] is False
    assert opened["citations"][0]["chunk_id"] == str(chunk.id)
    assert opened["citations"][0]["page"] == 2

    content = await router.process_question(
        "Tìm trong tài liệu đoạn nói về tien xu ly du lieu.", user_id=user_id,
    )
    assert content["short_circuit"] is False
    assert content["citations"][0]["chunk_id"] == str(chunk.id)
    assert content["tool_calls"][0]["result"]["evidence"]["citation_policy"] == "chunk_citations"
