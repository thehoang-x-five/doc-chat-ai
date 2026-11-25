"""Repository-only constraints: real persistence, deterministic provider boundaries."""

import hashlib
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from pydantic import ValidationError
from sqlalchemy import delete, select

from app.db.models import AgentRun, Document, Message, MessageRole, User, Workspace, WorkspaceUser
from app.schemas.chat import ChatStreamRequest, MessageCreate
from app.services.agentic.contracts import (
    ClaimVerification, Evidence, ExecutionContext, RunBudget, ToolResult,
    VerificationResult, WorkflowResult, WorkflowVariant,
)
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.agentic.tool_registry import ToolDefinition
from app.services.agentic.workflow_engine import AgenticWorkflowExecution
from app.services.agents.critic_agent import CriticVerificationAgent
from app.services.conversation.chat_pipeline import ChatPipeline, StreamEventType


@pytest_asyncio.fixture
async def source_principal():
    from app.db.session import AsyncSessionLocal

    user_id, workspace_id = uuid4(), uuid4()
    async with AsyncSessionLocal() as db:
        db.add(User(id=user_id, email=f"source-scope-{user_id}@example.test", password_hash="unused"))
        await db.flush()
        db.add(Workspace(id=workspace_id, name="Source constraint test", owner_id=user_id))
        await db.flush()
        db.add(WorkspaceUser(workspace_id=workspace_id, user_id=user_id, role="OWNER"))
        await db.commit()
    try:
        yield user_id, workspace_id
    finally:
        async with AsyncSessionLocal() as db:
            await db.execute(delete(Workspace).where(Workspace.id == workspace_id))
            await db.execute(delete(User).where(User.id == user_id))
            await db.commit()


@pytest_asyncio.fixture
async def user_id(source_principal):
    return source_principal[0]


@pytest_asyncio.fixture
async def workspace_id(source_principal):
    return source_principal[1]


@pytest_asyncio.fixture
async def source_run_cleanup(db_session, conversation_id):
    document_ids = []
    yield document_ids
    await db_session.rollback()
    await db_session.execute(delete(AgentRun).where(AgentRun.conversation_id == conversation_id))
    if document_ids:
        await db_session.execute(delete(Document).where(Document.id.in_(document_ids)))
    await db_session.commit()


def _request(schema, **kwargs):
    fields = {"content": "Explain alpha"} if schema is MessageCreate else {
        "question": "Explain alpha", "workspace_id": uuid4(), "conversation_id": uuid4(),
    }
    return schema(**fields, **kwargs)


@pytest.mark.parametrize("schema", [MessageCreate, ChatStreamRequest])
def test_constraint_is_optional_and_does_not_restore_source_modes(schema):
    assert _request(schema).source_constraint is None
    assert _request(schema, source_constraint="source_only").source_constraint == "source_only"
    for value in ["web", "general", "hybrid", True, ""]:
        with pytest.raises(ValidationError):
            _request(schema, source_constraint=value)


@pytest.mark.parametrize("schema", [MessageCreate, ChatStreamRequest])
@pytest.mark.parametrize("fields", [
    {"has_image": True}, {"image_data": "anything"}, {"image_generation_mode": True},
    {"agent_variant": "p0", "max_agent_steps": 3},
])
def test_source_only_rejects_unsupported_image_and_unverified_budget(schema, fields):
    with pytest.raises(ValidationError, match="source_only"):
        _request(schema, source_constraint="source_only", **fields)


def test_source_constraint_separates_cache_and_persists_typed_recovery_scope():
    pipeline = ChatPipeline(AsyncMock())
    fields = dict(query="private question", conversation_id=uuid4(), model="chosen-model",
                  document_ids=[uuid4()], has_image=False, image_generation_mode=False)
    general = pipeline._build_dedup_cache_query(**fields, image_hash="none")
    constrained = pipeline._build_dedup_cache_query(**fields, image_hash="none", source_constraint="source_only")
    assert general != constrained
    assert "private question" not in constrained
    metadata = pipeline._build_request_metadata(
        **fields, image_data=None, image_mime_type=None, request_source="edit_reprocess",
        source_constraint="source_only",
    )
    assert metadata["cache_key_parts"]["source_constraint"] == "source_only"
    context = ExecutionContext(
        user_id=uuid4(), workspace_id=uuid4(), document_ids=fields["document_ids"],
        source_constraint="source_only", workflow_variant=WorkflowVariant.P3,
    )
    restored = ExecutionContext.model_validate_json(context.model_dump_json())
    assert restored.source_constraint == "source_only"
    assert restored.evidence_scope == "selected_documents"
    assert restored.policy_version == "source-constraint:v1"
    for changes in [{"workflow_variant": "p0"}, {"has_image": True}, {"evidence_scope": "learner_only"},
                    {"policy_version": "unknown-future-policy"}]:
        with pytest.raises(ValidationError):
            ExecutionContext.model_validate({**context.model_dump(), **changes})


def _register_result(result, observations):
    def register(registry, _session, *, source_question=None):
        async def handler(context, tool_input):
            observations.append((context.model_copy(deep=True), tool_input))
            return result
        registry.register(ToolDefinition(
            name="search_multimodal_evidence", version="v2", risk="read_only",
            timeout_seconds=5, input_schema={"type": "object"}, output_schema={"type": "object"},
            handler=handler,
        ))
    return register


@pytest.mark.asyncio
@pytest.mark.parametrize(("mode", "variant", "question", "selection"), [
    ("fast", "p0", "Hello", None), ("rag", "p1", "Explain alpha", []),
    ("multi_agent", "p2", "Recommend my next learning step", [uuid4()]),
    ("auto", "p3", "Hãy giải thích alpha trong tài liệu", None),
])
async def test_real_pipeline_source_only_uses_p3_and_saves_truthful_no_evidence(
    monkeypatch, db_session, workspace_id, user_id, conversation_id, source_run_cleanup, mode, variant, question, selection,
):
    observations = []
    provider = SimpleNamespace(generate_completion=AsyncMock(side_effect=AssertionError("No evidence must not call a provider")))
    monkeypatch.setattr("app.services.agentic.workflow_engine.register_retrieval_tools",
                        _register_result(ToolResult(success=True, evidence=[]), observations))
    monkeypatch.setattr("app.services.agentic.workflow_engine.get_ai_provider_manager", lambda: provider)
    monkeypatch.setattr("app.services.quality.guardrails_service.GuardrailsService.check_input",
                        AsyncMock(return_value=SimpleNamespace(passed=True)))
    pipeline = ChatPipeline(db_session)
    events = [event async for event in pipeline.stream_response(
        query=question, conversation_id=conversation_id, workspace_id=workspace_id,
        request_user_id=user_id, source_constraint="source_only", model="chosen-model",
        execution_mode=mode, agent_variant=variant, evaluation_mode=True,
        document_ids=selection,
    )]
    errors = [event.data for event in events if event.type == StreamEventType.ERROR]
    assert not errors, errors
    assert events[-1].type == StreamEventType.DONE
    assert len(observations) == 1
    context, _ = observations[0]
    assert context.workflow_variant == WorkflowVariant.P3
    assert context.evidence_scope == ("selected_documents" if selection else "all_documents")
    assert context.document_ids == (selection or None)
    assert context.model_requested == "chosen-model"
    assert provider.generate_completion.await_count == 0
    metadata = next(event.data for event in events if event.type == StreamEventType.METADATA)
    assert metadata["source_constraint"] == "source_only"
    assert metadata["agent_variant"] == "p3"
    assert metadata["agent_status"] == "refused"
    assert metadata["citations"] == []
    assert metadata["learning_decision"] is None
    assert metadata["quality"]["source_policy"]["evidence_unavailable"] is True
    saved = next(event for event in events if event.type == StreamEventType.SAVED)
    assistant = await db_session.get(Message, UUID(saved.data["message_id"]))
    assert assistant.message_metadata["source_constraint"] == "source_only"
    assert "[1]" not in assistant.content
    assert ("chưa có đủ bằng chứng" in assistant.content if "Hãy" in question else "not have enough verifiable evidence" in assistant.content)
    run = await db_session.get(AgentRun, UUID(metadata["agent_run_id"]))
    assert run.state_json["execution_context"]["source_constraint"] == "source_only"
    assert run.state_json["execution_context"]["model_requested"] == "chosen-model"
    assert pipeline._current_request_metadata["execution_mode_requested"] == mode
    assert pipeline._current_request_metadata["agent_variant_requested"] == variant


@pytest.mark.asyncio
@pytest.mark.parametrize(("failure", "error_code"), [("tool", "TOOL_TIMEOUT"), ("provider", "AGENT_RUNTIME_RUNTIMEERROR")])
async def test_real_pipeline_source_only_failure_is_an_error_not_missing_evidence(
    monkeypatch, db_session, workspace_id, user_id, conversation_id, source_run_cleanup, failure, error_code,
):
    result = ToolResult(success=False, error_code="TOOL_TIMEOUT")
    if failure == "provider":
        source = Document(workspace_id=workspace_id, created_by=user_id, title="Synthetic failing-provider source",
                          doc_type="text", source="text", status="READY")
        db_session.add(source)
        await db_session.commit()
        source_run_cleanup.append(source.id)
        result = ToolResult(success=True, evidence=[Evidence(
            document_id=source.id, excerpt="Alpha is supported.", retrieval_score=0.9,
            content_hash=hashlib.sha256(b"alpha").hexdigest(), access_scope=f"workspace:{workspace_id}",
            tool_name="search_multimodal_evidence", tool_version="v2",
        )])
        provider = SimpleNamespace(generate_completion=AsyncMock(side_effect=RuntimeError("Provider unavailable")))
        monkeypatch.setattr("app.services.agentic.workflow_engine.get_ai_provider_manager", lambda: provider)
    monkeypatch.setattr("app.services.agentic.workflow_engine.register_retrieval_tools",
                        _register_result(result, []))
    monkeypatch.setattr("app.services.quality.guardrails_service.GuardrailsService.check_input",
                        AsyncMock(return_value=SimpleNamespace(passed=True)))
    events = [event async for event in ChatPipeline(db_session).stream_response(
        query="Explain alpha", conversation_id=conversation_id, workspace_id=workspace_id,
        request_user_id=user_id, source_constraint="source_only", evaluation_mode=True,
    )]
    assert any(event.type == StreamEventType.ERROR and event.data["code"] == error_code for event in events)
    assert not any(event.type == StreamEventType.SAVED for event in events)
    assert not list((await db_session.execute(select(Message).where(
        Message.conversation_id == conversation_id, Message.role == MessageRole.ASSISTANT,
    ))).scalars())


@pytest.mark.asyncio
async def test_source_only_draft_prompt_and_provenance_are_actual_and_model_is_preserved(monkeypatch):
    provider = SimpleNamespace(generate_completion=AsyncMock(return_value=("Alpha is supported [1].", "fake", "chosen-model")))
    monkeypatch.setattr("app.services.agentic.workflow_engine.get_ai_provider_manager", lambda: provider)
    context = ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), source_constraint="source_only",
                               workflow_variant=WorkflowVariant.P3, model_requested="chosen-model")
    budget = RunBudget()
    execution = AgenticWorkflowExecution(None, context=context, question="Explain alpha", budget=budget, top_k=3)
    from app.services.agentic.budget import BudgetTracker
    execution._tracker = BudgetTracker(budget)
    await execution._draft([])
    prompt = provider.generate_completion.await_args.args[0][0]["content"]
    assert "General model knowledge is not allowed" in prompt
    assert provider.generate_completion.await_args.kwargs["model"] == "chosen-model"
    assert execution._provenance().prompt_hashes["draft"] == hashlib.sha256(prompt.encode()).hexdigest()


@pytest.mark.asyncio
async def test_source_only_checkpoint_recovers_without_policy_downgrade_or_duplicate_publication(
    monkeypatch, db_session, workspace_id, user_id, conversation_id, source_run_cleanup,
):
    from sqlalchemy import update
    from app.services.agentic.persistence import AgentRunRepository
    monkeypatch.setattr("app.services.agentic.workflow_engine.register_retrieval_tools",
                        _register_result(ToolResult(success=True, evidence=[]), []))
    context = ExecutionContext(user_id=user_id, workspace_id=workspace_id, conversation_id=conversation_id,
                               source_constraint="source_only", workflow_variant=WorkflowVariant.P3)
    first = AgenticWorkflowExecution(db_session, context=context, question="Explain alpha",
                                    budget=RunBudget(), top_k=3, defer_finalization=True)
    _ = [event async for event in first.stream()]
    assert first.result.status == "refused"
    await db_session.execute(update(AgentRun).where(AgentRun.id == context.run_id).values(status="resume_queued"))
    await db_session.commit()
    lease = await AgentRunRepository(db_session).claim_recovery_run(context.run_id, owner="constraint-test", lease_seconds=90)
    resumed_context = ExecutionContext.model_validate((await db_session.get(AgentRun, context.run_id)).state_json["execution_context"])
    resumed = AgenticWorkflowExecution(db_session, context=resumed_context, question="Explain alpha",
                                      budget=RunBudget(), top_k=3, defer_finalization=True, resume=True,
                                      recovery_lease_token=lease)
    _ = [event async for event in resumed.stream()]
    finalizer = AgenticResultFinalizer(db_session)
    finalized = await finalizer.finalize(result=resumed.result, context=resumed_context,
                                         conversation_id=conversation_id, requested_model=None)
    replay = await finalizer.finalize(result=resumed.result, context=resumed_context,
                                      conversation_id=conversation_id, requested_model=None)
    assert replay.already_finalized
    assert replay.message.id == finalized.message.id
    assert replay.metadata["source_constraint"] == "source_only"
    with pytest.raises(ValueError, match="source constraint"):
        await finalizer.finalize(result=resumed.result,
                                 context=ExecutionContext.model_validate({**resumed_context.model_dump(), "source_constraint": None}),
                                 conversation_id=conversation_id, requested_model=None)


@pytest.mark.asyncio
async def test_source_only_publication_rejects_unverified_or_non_document_output(
    monkeypatch, db_session, workspace_id, user_id, conversation_id, source_run_cleanup,
):
    monkeypatch.setattr("app.services.agentic.workflow_engine.register_retrieval_tools",
                        _register_result(ToolResult(success=True, evidence=[]), []))
    context = ExecutionContext(user_id=user_id, workspace_id=workspace_id, conversation_id=conversation_id,
                               source_constraint="source_only", workflow_variant=WorkflowVariant.P3)
    execution = AgenticWorkflowExecution(db_session, context=context, question="Explain alpha",
                                        budget=RunBudget(), top_k=3, defer_finalization=True)
    _ = [event async for event in execution.stream()]
    forged = execution.result.model_copy(update={"status": "completed", "answer": "Invented claim."})
    with pytest.raises(ValueError, match="verified P3 document citations"):
        await AgenticResultFinalizer(db_session).finalize(result=forged, context=context,
                                                         conversation_id=conversation_id, requested_model=None)


@pytest.mark.asyncio
async def test_source_only_supported_answer_is_verified_and_rechecks_document_access(
    monkeypatch, db_session, workspace_id, user_id, conversation_id, source_run_cleanup,
):
    source = Document(workspace_id=workspace_id, title="Synthetic constraint source",
                      doc_type="text", source="text", status="READY", created_by=user_id)
    db_session.add(source)
    await db_session.commit()
    source_id = source.id
    excerpt = "Alpha is supported by the selected source."
    evidence = Evidence(document_id=source.id, title=source.title, excerpt=excerpt,
                        retrieval_score=0.9, content_hash=hashlib.sha256(excerpt.encode()).hexdigest(),
                        access_scope=f"workspace:{workspace_id}",
                        tool_name="search_multimodal_evidence", tool_version="v2")
    monkeypatch.setattr("app.services.agentic.workflow_engine.register_retrieval_tools",
                        _register_result(ToolResult(success=True, evidence=[evidence]), []))
    answer = "Alpha is supported by the selected source [1]."
    verdict = json.dumps({"claims": [{"claim_id": "c1", "claim": answer,
                          "claim_type": "factual", "status": "supported", "confidence": 0.98,
                          "evidence_indices": [1], "reason_summary": "Direct match."}],
                          "action": "accept", "confidence": 0.98, "summary": "Supported.",
                          "follow_up_queries": [], "revised_answer": None})
    provider = SimpleNamespace(generate_completion=AsyncMock(side_effect=[
        (answer, "fake", "chosen-model"), (verdict, "fake", "chosen-model"),
    ]))
    monkeypatch.setattr("app.services.agentic.workflow_engine.get_ai_provider_manager", lambda: provider)
    monkeypatch.setattr("app.services.agents.critic_agent.get_ai_provider_manager", lambda: provider)
    context = ExecutionContext(user_id=user_id, workspace_id=workspace_id, conversation_id=conversation_id,
                               source_constraint="source_only", workflow_variant=WorkflowVariant.P3,
                               document_ids=[source.id], model_requested="chosen-model")
    execution = AgenticWorkflowExecution(db_session, context=context, question="Explain alpha with evidence.",
                                        budget=RunBudget(), top_k=3, defer_finalization=True)
    try:
        _ = [event async for event in execution.stream()]
        assert execution.result.status == "completed", execution.result
        injected = execution.result.model_copy(update={"answer": answer + " Beta always wins [1]."})
        with pytest.raises(ValueError, match="unverified factual claim"):
            await AgenticResultFinalizer(db_session).finalize(result=injected, context=context,
                                                             conversation_id=conversation_id, requested_model="chosen-model")
        source.status = "ARCHIVED"
        await db_session.commit()
        with pytest.raises(ValueError, match="access changed"):
            await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
                                                             conversation_id=conversation_id, requested_model="chosen-model")
        source.status = "READY"
        await db_session.commit()
        finalized = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
                                                                     conversation_id=conversation_id, requested_model="chosen-model")
        assert finalized.message.content == answer
        assert finalized.citations[0]["document_id"] == str(source_id)
        assert finalized.metadata["source_constraint"] == "source_only"
        assert finalized.message.model == "chosen-model"
        assert provider.generate_completion.await_count == 2
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.execute(delete(Document).where(Document.id == source_id))
        await db_session.commit()


@pytest.mark.parametrize(("answer", "expected"), [
    ("Alpha has 5 examples [1].", True),
    ("Alpha has 5 examples [1]. Beta always wins [1].", False),
    ("Alpha has 6 examples [1].", False),
    ("Alpha has 5 examples [2].", False),
    ("Alpha does not have 5 examples [1].", False),
])
def test_source_only_rechecks_each_retained_fact_without_borrowing_support(answer, expected):
    evidence = [Evidence(document_id=uuid4(), excerpt="Alpha has 5 examples.", retrieval_score=0.9,
                         content_hash="alpha", access_scope="synthetic", tool_name="fixture", tool_version="v1"),
                Evidence(document_id=uuid4(), excerpt="Unrelated source.", retrieval_score=0.9,
                         content_hash="beta", access_scope="synthetic", tool_name="fixture", tool_version="v1")]
    verification = VerificationResult(action="refuse", claims=[
        ClaimVerification(claim_id="original-c2", claim_text="Alpha has 5 examples [1].", status="supported",
                          confidence=0.9, evidence_ids=[evidence[0].id]),
        ClaimVerification(claim_id="original-c3", claim_text="Beta always wins [1].", status="insufficient",
                          confidence=0.1, evidence_ids=[]),
    ])
    result = WorkflowResult(run_id=uuid4(), route="multi_agent", variant="p3", status="completed",
                            answer=answer, evidence=evidence, verification=verification)
    assert AgenticResultFinalizer._source_only_claim_contract_ok(result) is expected


@pytest.mark.parametrize("table", [False, True])
def test_source_only_allows_existing_verified_partial_builders(table):
    evidence = [Evidence(document_id=uuid4(), excerpt="Alpha has 5 examples.", retrieval_score=0.9,
                         content_hash="alpha", access_scope="synthetic", tool_name="fixture", tool_version="v1")]
    draft = "| Item | Detail |\n|---|---|\n| Alpha | Has 5 examples [1]. |\n| Beta | Always wins [1]. |"
    if table:
        claims = CriticVerificationAgent.draft_claims(draft, evidence)
        verification = VerificationResult(action="refuse", claims=[
            ClaimVerification(claim_id=claim.id, claim_text=claim.text, claim_type=claim.claim_type,
                              status="supported" if "Alpha" in claim.text else "insufficient",
                              confidence=0.9, evidence_ids=[evidence[0].id] if "Alpha" in claim.text else [])
            for claim in claims
        ])
        answer = AgenticWorkflowExecution._build_verified_table_partial(
            draft=draft, question="Explain as a table", evidence=evidence, verification=verification,
        )
    else:
        verification = VerificationResult(action="refuse", claims=[
            ClaimVerification(claim_id="old-c2", claim_text="Alpha has 5 examples [1].", status="supported",
                              confidence=0.9, evidence_ids=[evidence[0].id]),
            ClaimVerification(claim_id="old-c3", claim_text="I cannot conclude whether Beta wins.",
                              claim_type="limitation", status="insufficient", confidence=0.1),
        ])
        answer = AgenticWorkflowExecution._build_verified_partial_answer(
            question="Explain alpha", evidence=evidence, verification=verification, include_procedural=False,
        )
    assert answer
    result = WorkflowResult(run_id=uuid4(), route="multi_agent", variant="p3", status="completed",
                            answer=answer, evidence=evidence, verification=verification)
    assert AgenticResultFinalizer._source_only_claim_contract_ok(result)
