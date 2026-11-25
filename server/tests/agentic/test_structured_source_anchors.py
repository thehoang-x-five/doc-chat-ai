"""Source-order recall and bounded actor prompt contracts; no live provider."""
from types import SimpleNamespace
from uuid import uuid4
import json

import pytest

from app.db.models import Document, DocumentVersion, Chunk
from app.services.agentic.adapters.retrieval_tools import structured_source_prefix
from app.services.agentic.actor_execution import AgentActor, IndependentAgentExecution
from app.services.agentic.contracts import Evidence, ExecutionContext, RunBudget
from app.services.conversation.evidence_policy import unaudited_absence
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_independent_actors import actors


async def source(db, scope, title="rows.csv", status="READY_ENRICHED"):
    document = Document(id=uuid4(), workspace_id=scope.workspaces[0], title=title,
        doc_type=title.rsplit(".", 1)[-1], source="upload", status=status)
    db.add(document)
    await db.flush()
    versions = []
    for number in (1, 2):
        version = DocumentVersion(id=uuid4(), document_id=document.id, version=number,
            original_file_key="synthetic")
        db.add(version)
        await db.flush()
        for index in range(7):
            db.add(Chunk(id=uuid4(), document_version_id=version.id, chunk_index=index,
                content=f"version={number}; chunk={index}; source data"))
        versions.append(version.id)
    await db.commit()
    return document, versions


@pytest.mark.asyncio
@pytest.mark.parametrize("query", ["first data row", "Dòng dữ liệu đầu tiên", "hàng đầu tiên"])
async def test_first_row_anchor_is_source_prefix_not_ranked_chunk(agent_scope, db_session, query):
    document, versions = await source(db_session, agent_scope)
    context = ExecutionContext(user_id=agent_scope.users[0], workspace_id=agent_scope.workspaces[0],
        document_ids=[document.id])
    ranked = [SimpleNamespace(document_id=document.id, content="wrong ranked row")]
    result = await structured_source_prefix(db_session, context, query, ranked, 8)
    assert len(result) == 1 and "version=2; chunk=0" in result[0].content
    assert result[0].provenance[0]["document_version_id"] == str(versions[1])


@pytest.mark.asyncio
async def test_json_overview_prefix_is_bounded_and_selected(agent_scope, db_session):
    document, _ = await source(db_session, agent_scope, "metadata.json")
    context = ExecutionContext(user_id=agent_scope.users[0], workspace_id=agent_scope.workspaces[0],
        document_ids=[document.id])
    result = await structured_source_prefix(db_session, context, "bao nhiêu mẫu và đặc trưng", [], 8)
    assert len(result) == 3 and all("version=2" in row.content for row in result)
    for selection, workspace in [([], agent_scope.workspaces[0]), ([uuid4()], agent_scope.workspaces[0]),
        ([document.id], agent_scope.workspaces[1])]:
        blocked = context.model_copy(update={"document_ids": selection, "workspace_id": workspace})
        assert await structured_source_prefix(db_session, blocked, "number of features", [], 8) == []


@pytest.mark.asyncio
async def test_csv_tool_does_not_return_ranked_noninitial_rows_as_first_row(agent_scope, db_session, monkeypatch):
    from app.services.agentic.adapters.retrieval_tools import register_retrieval_tools
    from app.services.agentic.tool_registry import ToolRegistry
    document, versions = await source(db_session, agent_scope)

    class RankedRetriever:
        diagnostics = {}

        def __init__(self, **kwargs):
            pass

        async def retrieve(self, **kwargs):
            return [SimpleNamespace(chunk_id=uuid4(), document_id=document.id,
                document_title=document.title, content="version=2; chunk=6; wrong position", score=.9)]

    monkeypatch.setattr("app.services.agentic.adapters.retrieval_tools.HybridRetriever", RankedRetriever)
    registry = ToolRegistry()
    register_retrieval_tools(registry, db_session, source_question="first data row")
    context = ExecutionContext(user_id=agent_scope.users[0], workspace_id=agent_scope.workspaces[0], document_ids=[document.id])
    result, _ = await registry.execute("search_multimodal_evidence:v2", context=context,
        step_key="first-row", tool_input={"query": "Iris table measurements", "top_k": 8})
    assert result.success and len(result.evidence) == 1
    assert "chunk=0" in result.evidence[0].excerpt and "chunk=6" not in result.evidence[0].excerpt


@pytest.mark.asyncio
async def test_chat_uses_same_scoped_first_row_anchor(agent_scope, db_session):
    from app.services.conversation.chat_pipeline import ChatPipeline
    document, _ = await source(db_session, agent_scope)
    pipeline = ChatPipeline(db_session)
    pipeline._current_workspace_id = agent_scope.workspaces[0]
    pipeline._current_request_metadata = {"document_ids": [str(document.id)]}
    result = await pipeline._structured_overview_citations("Dòng dữ liệu đầu tiên", [], 4)
    assert len(result) == 1 and "chunk=0" in result[0]["content"]


@pytest.mark.asyncio
async def test_workspace_scope_does_not_scan_unretrieved_files(agent_scope, db_session):
    document, _ = await source(db_session, agent_scope)
    context = ExecutionContext(user_id=agent_scope.users[0], workspace_id=agent_scope.workspaces[0])
    assert await structured_source_prefix(db_session, context, "first row", [], 8) == []
    context = context.model_copy(update={"document_ids": [document.id]})
    assert await structured_source_prefix(db_session, context, "last row", [], 8) == []


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["DELETED", "ARCHIVED"])
async def test_inactive_document_never_provides_anchor(agent_scope, db_session, status):
    document, _ = await source(db_session, agent_scope, status=status)
    context = ExecutionContext(user_id=agent_scope.users[0], workspace_id=agent_scope.workspaces[0], document_ids=[document.id])
    assert await structured_source_prefix(db_session, context, "first row", [], 8) == []


@pytest.mark.asyncio
@pytest.mark.parametrize("count", [20, 32])
async def test_actor_bounds_source_text_without_changing_indices_or_evidence(agent_scope, db_session, count):
    _, context = await actors(agent_scope, db_session)
    execution = IndependentAgentExecution(db_session, context=context, question="Review sources", budget=RunBudget())
    execution.evidence = [Evidence(excerpt="x" * 3000, content_hash=str(i), access_scope="test",
        tool_name="test", tool_version="v1") for i in range(count)]
    actor = AgentActor(execution, execution.leader, "Review sources", (), None)
    actor.visible_evidence = set(range(1, count + 1))
    inbox = json.loads(actor.messages()[1]["content"])
    assert [row["index"] for row in inbox["evidence"]] == list(range(1, count + 1))
    assert sum(len(row["excerpt"]) for row in inbox["evidence"]) <= 7200
    assert all(len(item.excerpt) == 3000 for item in execution.evidence)


def test_learning_material_exclusivity_is_not_authorized_by_silent_excerpts():
    assert unaudited_absence("Học liệu hiện tại chỉ chứa thông tin về Iris, hoàn toàn không chứa cú pháp Python.", [])
