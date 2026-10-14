import hashlib
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import delete, select

from app.api.deps import get_current_user, get_db
from app.api.v1.agent_runs import router
from app.db.models import AgentRun, Job, StudyRecommendation, User, WorkspaceUser
from app.services.study.study_transformation_service import StudyTransformationService
from app.services.agentic.contracts import (
    AgentStepPlan,
    ExecutionContext,
    LearningActionCandidate,
    LearningActionType,
    LearningDecision,
    RunBudget,
    RunProvenance,
)
from app.services.agentic.persistence import AgentRunRepository


@pytest_asyncio.fixture
async def workspace_membership(db_session, workspace_id, user_id):
    membership = await db_session.scalar(
        select(WorkspaceUser).where(
            WorkspaceUser.workspace_id == workspace_id,
            WorkspaceUser.user_id == user_id,
        )
    )
    created = membership is None
    if created:
        db_session.add(WorkspaceUser(workspace_id=workspace_id, user_id=user_id, role="EDITOR"))
        await db_session.commit()
    yield
    if created:
        await db_session.execute(
            delete(WorkspaceUser).where(
                WorkspaceUser.workspace_id == workspace_id,
                WorkspaceUser.user_id == user_id,
            )
        )
        await db_session.commit()


def _provenance() -> RunProvenance:
    digest = hashlib.sha256(b"api-test").hexdigest()
    return RunProvenance(
        agent_versions={"coordinator": "test"},
        prompt_versions={"draft": "test"},
        prompt_hashes={"draft": digest},
        tool_versions={"search": "v1"},
        policy_version="test",
        retrieval_config_version="test",
        retrieval_config_hash=digest,
        code_commit_sha="test",
    )


@pytest.mark.asyncio
async def test_agent_run_trace_api_enforces_acl_and_event_cursor(
    db_session,
    workspace_id,
    user_id,
    conversation_id,
    workspace_membership,
):
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
    )
    plan = [
        AgentStepPlan(
            step_key="collect",
            sequence=1,
            agent="MultimodalEvidenceAgent",
            objective="Collect evidence.",
        )
    ]
    repository = AgentRunRepository(db_session)
    other_user_id = None
    try:
        await repository.create_run(
            context=context,
            goal="API trace test",
            plan=plan,
            budget=RunBudget(),
            provenance=_provenance(),
            trace_id="api-trace",
        )
        await repository.start_step(context.run_id, plan[0])

        app = FastAPI()
        app.include_router(router)

        async def database():
            yield db_session

        app.dependency_overrides[get_db] = database
        app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=user_id)
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            run_response = await client.get(f"/agent-runs/{context.run_id}")
            assert run_response.status_code == 200
            assert run_response.json()["provenance"]["code_commit_sha"] == "test"

            steps_response = await client.get(f"/agent-runs/{context.run_id}/steps")
            assert steps_response.status_code == 200
            assert [item["step_key"] for item in steps_response.json()] == ["collect"]

            first_page = await client.get(
                f"/agent-runs/{context.run_id}/events",
                params={"after_sequence": 0, "limit": 1},
            )
            assert first_page.status_code == 200
            assert first_page.json()["next_sequence"] == 1
            second_page = await client.get(
                f"/agent-runs/{context.run_id}/events",
                params={"after_sequence": 1},
            )
            assert [item["sequence"] for item in second_page.json()["items"]] == [2]

            other_user = User(
                email=f"agent-run-member-{uuid4()}@example.test",
                password_hash="not-used",
            )
            db_session.add(other_user)
            await db_session.flush()
            other_user_id = other_user.id
            db_session.add(
                WorkspaceUser(
                    workspace_id=workspace_id,
                    user_id=other_user.id,
                    role="VIEWER",
                )
            )
            await db_session.commit()
            app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=other_user.id)
            denied = await client.get(f"/agent-runs/{context.run_id}")
            assert denied.status_code == 404
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        if other_user_id is not None:
            await db_session.execute(
                delete(WorkspaceUser).where(WorkspaceUser.user_id == other_user_id)
            )
            await db_session.execute(delete(User).where(User.id == other_user_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_run_owner_can_resolve_learning_decision_approval(
    db_session,
    workspace_id,
    user_id,
    conversation_id,
    workspace_membership,
    monkeypatch,
):
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
    )
    plan = [
        AgentStepPlan(
            step_key="decide",
            sequence=1,
            agent="LearningDecisionAgent",
            objective="Rank learning actions.",
        )
    ]
    repository = AgentRunRepository(db_session)
    dispatched_run_ids = []

    async def fake_dispatch(_service, *, run_ids=None, **_kwargs):
        dispatched_run_ids.extend(run_ids or [])
        return len(run_ids or [])

    monkeypatch.setattr(
        StudyTransformationService,
        "dispatch_pending",
        fake_dispatch,
    )
    try:
        await repository.create_run(
            context=context,
            goal="Create my study plan",
            plan=plan,
            budget=RunBudget(),
            provenance=_provenance(),
            trace_id="approval-test",
        )
        step, _ = await repository.start_step(context.run_id, plan[0])
        decision = LearningDecision(
            primary_action=LearningActionCandidate(
                action_type=LearningActionType.CREATE_STUDY_PLAN,
                title="Create a five-day study plan",
                concept_key="calculus",
                priority_score=0.9,
                expected_benefit=0.8,
                estimated_minutes=30,
                rationale_summary="Low mastery from a recent quiz.",
                evidence_ids=[uuid4()],
                approval_required=True,
            ),
            confidence=0.8,
            rationale_summary="Low mastery from a recent quiz.",
            profile_confidence=0.8,
            algorithm_version="test:v1",
            approval_required=True,
        )
        events = await repository.record_learning_decision(
            context.run_id, step.id, context, decision
        )
        approval_id = events[-1].payload["approval_id"]
        await repository.complete_run(
            context.run_id,
            status="completed",
            answer_summary="Study plan ready.",
            evidence_count=1,
            usage={},
        )

        app = FastAPI()
        app.include_router(router)

        async def database():
            yield db_session

        app.dependency_overrides[get_db] = database
        app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=user_id)
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
            approvals = await client.get(f"/agent-runs/{context.run_id}/approvals")
            assert approvals.status_code == 200
            assert approvals.json()[0]["status"] == "pending"

            membership = await db_session.scalar(
                select(WorkspaceUser).where(
                    WorkspaceUser.workspace_id == workspace_id,
                    WorkspaceUser.user_id == user_id,
                )
            )
            assert membership is not None
            membership_role = membership.role
            await db_session.delete(membership)
            await db_session.commit()
            denied = await client.post(
                f"/agent-runs/{context.run_id}/approvals/{approval_id}",
                json={"action": "approve"},
            )
            assert denied.status_code == 404
            assert await db_session.scalar(
                select(Job).where(Job.idempotency_key == f"agent-approval:{approval_id}")
            ) is None
            db_session.add(
                WorkspaceUser(
                    workspace_id=workspace_id,
                    user_id=user_id,
                    role=membership_role,
                )
            )
            await db_session.commit()

            resolved = await client.post(
                f"/agent-runs/{context.run_id}/approvals/{approval_id}",
                json={"action": "approve"},
            )
            assert resolved.status_code == 200
            assert resolved.json()["status"] == "approved"
            execution_job_id = resolved.json()["execution_job_id"]
            assert execution_job_id is not None

            replay = await client.post(
                f"/agent-runs/{context.run_id}/approvals/{approval_id}",
                json={"action": "approve"},
            )
            assert replay.status_code == 200
            assert replay.json()["execution_job_id"] == execution_job_id

        recommendations = await db_session.execute(
            select(StudyRecommendation).where(
                StudyRecommendation.run_id == context.run_id
            )
        )
        assert recommendations.scalar_one().status == "approved"
        jobs = list((await db_session.execute(
            select(Job).where(Job.idempotency_key == f"agent-approval:{approval_id}")
        )).scalars().all())
        assert len(jobs) == 1
        assert jobs[0].config_json["artifact_type"] == "study_plan"
        assert dispatched_run_ids == [jobs[0].id]
    finally:
        await db_session.rollback()
        if "approval_id" in locals():
            await db_session.execute(
                delete(Job).where(
                    Job.idempotency_key == f"agent-approval:{approval_id}"
                )
            )
        await db_session.execute(
            delete(StudyRecommendation).where(StudyRecommendation.run_id == context.run_id)
        )
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()
