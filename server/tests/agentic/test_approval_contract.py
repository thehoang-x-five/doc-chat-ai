"""Owned PostgreSQL approvals; no real model, worker dispatch or business data."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4
import asyncio
import copy
import hashlib

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import func, select

from app.api.deps import get_current_user, get_db
from app.api.v1.agent_runs import router
from app.db.models import AgentRun, HumanApproval, Job, StudyRecommendation, Conversation, Document, DocumentVersion, Chunk, AgentEvidence
from app.db.session import AsyncSessionLocal
from app.services.agentic.contracts import (ExecutionContext, AgentStepPlan, LearningDecision,
    LearningActionCandidate, LearningActionType, RunBudget)
from app.services.agentic.persistence import AgentRunRepository
from app.services.study.study_transformation_service import StudyTransformationService
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_agent_runs_api import _provenance


@pytest_asyncio.fixture
async def proposal(agent_scope, db_session, monkeypatch, request):
    ctx = ExecutionContext(user_id=agent_scope.users[0], workspace_id=agent_scope.workspaces[0],
                           conversation_id=agent_scope.conversation)
    repo = AgentRunRepository(db_session)
    plan = AgentStepPlan(step_key="recommend", sequence=1, agent="LearningDecisionAgent", objective="Recommend practice")
    await repo.create_run(context=ctx, goal="Practice", plan=[plan], budget=RunBudget(), provenance=_provenance(), trace_id="test")
    step, _ = await repo.start_step(ctx.run_id, plan)
    document_id = chunk_id = None
    if getattr(request, "param", False):
        doc = Document(workspace_id=ctx.workspace_id, created_by=ctx.user_id, title="Owned evidence",
            doc_type="text", source="text", status="READY")
        db_session.add(doc)
        await db_session.flush()
        version = DocumentVersion(document_id=doc.id, version=1, original_file_key="isolated-test")
        db_session.add(version)
        await db_session.flush()
        chunk = Chunk(document_version_id=version.id, chunk_index=0, content="Original source evidence")
        db_session.add(chunk)
        await db_session.flush()
        document_id, chunk_id = doc.id, chunk.id
        db_session.add(AgentEvidence(id=uuid4(), run_id=ctx.run_id, source_type="document", modality="text",
            document_id=doc.id, chunk_id=chunk.id, title=doc.title, excerpt=chunk.content,
            content_hash=hashlib.sha256(chunk.content.encode()).hexdigest(), access_scope=f"workspace:{ctx.workspace_id}",
            tool_name="search", tool_version="fixture"))
        await db_session.flush()
    primary = LearningActionCandidate(action_type=LearningActionType.CREATE_STUDY_PLAN, title="Practice plan",
        priority_score=.8, expected_benefit=.7, estimated_minutes=20, rationale_summary="Review first", approval_required=True)
    decision = LearningDecision(primary_action=primary, confidence=.8, rationale_summary="Review first",
        profile_confidence=.5, algorithm_version="fixture:v1", approval_required=True)
    events = await repo.record_learning_decision(ctx.run_id, step.id, ctx, decision)
    approval_id = UUID(events[-1].payload["approval_id"])
    await repo.complete_run(ctx.run_id, status="completed", answer_summary="Proposed", evidence_count=0, usage={})
    calls = []
    async def dispatch(service, *, run_ids=None, **kwargs):
        calls.extend(run_ids or [])
        return len(run_ids or [])
    monkeypatch.setattr(StudyTransformationService, "dispatch_pending", dispatch)
    app = FastAPI()
    app.include_router(router)
    async def database():
        async with AsyncSessionLocal() as session:
            yield session
    app.dependency_overrides[get_db] = database
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=ctx.user_id)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://fixture") as client:
        yield SimpleNamespace(context=ctx, id=approval_id, client=client, app=app, calls=calls,
            document_id=document_id, chunk_id=chunk_id,
            path=f"/agent-runs/{ctx.run_id}/approvals/{approval_id}")


async def assert_no_job(db, proposal):
    await db.rollback()
    assert await db.scalar(select(func.count()).select_from(Job).where(
        Job.idempotency_key == f"agent-approval:{proposal.id}")) == 0
    assert (await db.get(HumanApproval, proposal.id)).status == "pending"
    assert proposal.calls == []


@pytest.mark.asyncio
async def test_bound_approval_is_public_expiring_and_execute_once_under_concurrency(proposal, db_session):
    response = await proposal.client.get(f"/agent-runs/{proposal.context.run_id}/approvals")
    assert response.status_code == 200
    info, = response.json()
    assert info["contract_version"] == "action-approval:v1" and len(info["payload_hash"]) == 64
    assert datetime.fromisoformat(info["expires_at"].replace("Z", "+00:00")) > datetime.now(timezone.utc)
    results = await asyncio.gather(*(proposal.client.post(proposal.path, json={"action": "approve"}) for _ in range(3)))
    assert [r.status_code for r in results] == [200, 200, 200], [r.text for r in results]
    assert len({r.json()["execution_job_id"] for r in results}) == 1 and len(proposal.calls) == 1
    assert (await proposal.client.post(proposal.path, json={"action": "reject"})).status_code == 409


@pytest.mark.asyncio
@pytest.mark.parametrize("mutation", ["title", "instruction", "minutes", "action", "requested_title", "model", "workflow"])
async def test_payload_change_requires_new_approval(proposal, db_session, mutation):
    run = await db_session.get(AgentRun, proposal.context.run_id)
    rec = await db_session.scalar(select(StudyRecommendation).where(StudyRecommendation.run_id == run.id))
    approval = await db_session.get(HumanApproval, proposal.id)
    if mutation == "title": rec.title = "Changed title"
    elif mutation == "instruction": rec.rationale_summary = "Changed instruction"
    elif mutation == "minutes": rec.estimated_minutes += 1
    elif mutation == "action": rec.action_type = "practice_quiz"
    elif mutation == "requested_title": approval.requested_action = "Changed approval"
    elif mutation == "model": run.provenance_json = {**run.provenance_json, "model_requested": "different"}
    else: run.workflow_version = "different"
    await db_session.commit()
    response = await proposal.client.post(proposal.path, json={"action": "approve"})
    assert response.status_code == 409 and "APPROVAL_ACTION_CHANGED" in response.text
    await assert_no_job(db_session, proposal)


@pytest.mark.asyncio
@pytest.mark.parametrize("mutation", ["expired", "naive", "invalid", "legacy", "hash"])
async def test_invalid_or_legacy_binding_never_executes(proposal, db_session, mutation):
    run = await db_session.get(AgentRun, proposal.context.run_id)
    state = copy.deepcopy(run.state_json)
    binding = state["approval_bindings"][str(proposal.id)]
    if mutation == "expired": binding["expires_at"] = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
    elif mutation == "naive": binding["expires_at"] = datetime.now().isoformat()
    elif mutation == "invalid": binding["expires_at"] = "invalid"
    elif mutation == "hash": binding["payload_hash"] = "0" * 64
    else: state.pop("approval_bindings")
    run.state_json = state
    await db_session.commit()
    response = await proposal.client.post(proposal.path, json={"action": "approve"})
    assert response.status_code == 409
    await assert_no_job(db_session, proposal)
    assert (await proposal.client.post(proposal.path, json={"action": "reject"})).status_code == 200
    assert proposal.calls == []


@pytest.mark.asyncio
async def test_deleted_conversation_cannot_apply_approval(proposal, db_session):
    room = await db_session.get(Conversation, proposal.context.conversation_id)
    room.deleted_at = datetime.now(timezone.utc)
    await db_session.commit()
    assert (await proposal.client.post(proposal.path, json={"action": "approve"})).status_code == 404
    await assert_no_job(db_session, proposal)


@pytest.mark.asyncio
@pytest.mark.parametrize("proposal", [True], indirect=True)
@pytest.mark.parametrize("change", ["content", "archive", "version", "deleted_chunk"])
async def test_source_changes_require_fresh_approval(proposal, db_session, change):
    if change == "content": (await db_session.get(Chunk, proposal.chunk_id)).content = "Changed source"
    elif change == "archive": (await db_session.get(Document, proposal.document_id)).status = "ARCHIVED"
    elif change == "version": db_session.add(DocumentVersion(document_id=proposal.document_id, version=2, original_file_key="changed"))
    else: await db_session.delete(await db_session.get(Chunk, proposal.chunk_id))
    await db_session.commit()
    response = await proposal.client.post(proposal.path, json={"action": "approve"})
    assert response.status_code == 409
    await assert_no_job(db_session, proposal)


@pytest.mark.asyncio
async def test_binding_is_idempotent_and_cannot_extend_expiry(proposal, db_session):
    from app.services.agentic.approval_policy import bind_study_approval
    run = await AgentRunRepository(db_session)._locked_run(proposal.context.run_id)
    approval = await db_session.get(HumanApproval, proposal.id)
    rec = await db_session.scalar(select(StudyRecommendation).where(StudyRecommendation.run_id == run.id))
    original = copy.deepcopy(run.state_json["approval_bindings"][str(approval.id)])
    assert await bind_study_approval(db_session, run, approval, rec) == original
    rec.title = "Changed"
    with pytest.raises(ValueError, match="IMMUTABLE"):
        await bind_study_approval(db_session, run, approval, rec)
    await db_session.rollback()


@pytest.mark.asyncio
async def test_approval_cannot_be_rebound_by_request_or_another_member(proposal, agent_scope, db_session):
    response = await proposal.client.post(proposal.path, json={"action": "approve", "payload_hash": "0" * 64})
    assert response.status_code == 422
    proposal.app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=agent_scope.users[1])
    assert (await proposal.client.post(proposal.path, json={"action": "approve"})).status_code == 404
    await assert_no_job(db_session, proposal)


@pytest.mark.asyncio
async def test_public_run_projection_enforces_owner_and_hides_private_state(proposal, agent_scope):
    response = await proposal.client.get(f"/agent-runs/{proposal.context.run_id}/contract")
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    data = response.json()
    assert data["schema_version"] == "public-run:v1" and data["terminal"] and data["status"] == "completed"
    assert data["publication"] == "none" and data["cancellation"] == "unavailable"
    assert not any(key in data for key in ("state", "execution_context", "approval_bindings", "goal", "budget"))
    proposal.app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=agent_scope.users[1])
    assert (await proposal.client.get(f"/agent-runs/{proposal.context.run_id}/contract")).status_code == 404
