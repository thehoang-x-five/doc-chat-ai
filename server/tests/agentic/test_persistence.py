import hashlib
import asyncio
import pytest
from sqlalchemy import delete, select, update

from app.db.models import AgentDecision, AgentEvidence, AgentRun, WorkflowOutbox
from app.db.session import AsyncSessionLocal
from app.services.agentic.contracts import (
    AgentStepPlan,
    ClaimVerification,
    Evidence,
    ExecutionContext,
    RunBudget,
    RunProvenance,
    VerificationAction,
    VerificationResult,
    VerificationStatus,
)
from app.services.agentic.persistence import AgentRunRepository, LeaseConflict, StateConflict


def _provenance() -> RunProvenance:
    digest = hashlib.sha256(b"test").hexdigest()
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
async def test_run_outbox_checkpoint_and_lease_are_persistent(
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
    )
    repository = AgentRunRepository(db_session)
    plan = [
        AgentStepPlan(
            step_key="collect",
            sequence=1,
            agent="MultimodalEvidenceAgent",
            objective="Collect evidence.",
        )
    ]
    try:
        event = await repository.create_run(
            context=context,
            goal="test goal",
            plan=plan,
            budget=RunBudget(),
            provenance=_provenance(),
            trace_id="test-trace",
        )
        assert event.sequence == 1
        outbox = (
            await db_session.execute(
                select(WorkflowOutbox).where(WorkflowOutbox.run_id == context.run_id)
            )
        ).scalar_one()
        assert outbox.event_type == "run_started"

        version = await repository.checkpoint(context.run_id, 1, {"status": "running"})
        assert version == 2
        with pytest.raises(StateConflict):
            await repository.checkpoint(context.run_id, 1, {"status": "stale"})

        step, step_event = await repository.start_step(context.run_id, plan[0])
        assert step_event.sequence == 2
        step_id = step.id
        token = await repository.acquire_step_lease(step_id, owner="worker-a")
        with pytest.raises(LeaseConflict):
            await repository.acquire_step_lease(step_id, owner="worker-b")
        await repository.heartbeat_step_lease(step_id, token)
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_failed_finalization_emits_only_failed_terminal_event(
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
    )
    repository = AgentRunRepository(db_session)
    plan = [AgentStepPlan(
        step_key="collect",
        sequence=1,
        agent="MultimodalEvidenceAgent",
        objective="Collect evidence.",
    )]
    try:
        await repository.create_run(
            context=context,
            goal="fail safely",
            plan=plan,
            budget=RunBudget(),
            provenance=_provenance(),
            trace_id="failed-terminal-test",
        )
        event = await repository.complete_run(
            context.run_id,
            status="failed",
            answer_summary="Internal failure",
            evidence_count=0,
            usage={"steps": 1, "replans": 0, "tool_calls": 0, "cost_usd": 0.1},
            models_used={"critic_model": "test-critic"},
            error_code="TEST_FAILURE",
        )

        rows = list((await db_session.execute(
            select(WorkflowOutbox)
            .where(WorkflowOutbox.run_id == context.run_id)
            .order_by(WorkflowOutbox.sequence)
        )).scalars().all())
        run = await db_session.get(AgentRun, context.run_id)

        assert event.event_type == "failed"
        assert [row.event_type for row in rows].count("failed") == 1
        assert "completed" not in [row.event_type for row in rows]
        assert run.status == "failed"
        assert run.error_code == "TEST_FAILURE"
        assert run.state_json["usage"]["cost_usd"] == 0.1
        assert run.provenance_json["model_used"]["critic_model"] == "test-critic"
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_recovery_claim_is_exclusive_across_concurrent_deliveries(
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant="p3",
    )
    repository = AgentRunRepository(db_session)
    plan = [AgentStepPlan(
        step_key="collect",
        sequence=1,
        agent="MultimodalEvidenceAgent",
        objective="Collect evidence.",
    )]
    try:
        await repository.create_run(
            context=context,
            goal="exclusive recovery",
            plan=plan,
            budget=RunBudget(),
            provenance=_provenance(),
            trace_id="exclusive-recovery",
        )
        await db_session.execute(
            update(AgentRun)
            .where(AgentRun.id == context.run_id)
            .values(status="resume_queued")
        )
        await db_session.commit()

        async def claim(owner: str):
            async with AsyncSessionLocal() as session:
                return await AgentRunRepository(session).claim_recovery_run(
                    context.run_id,
                    owner=owner,
                    lease_seconds=90,
                )

        claims = await asyncio.gather(claim("worker-a"), claim("worker-b"))
        assert sum(token is not None for token in claims) == 1
        await db_session.refresh(await db_session.get(AgentRun, context.run_id))
        run = await db_session.get(AgentRun, context.run_id)
        assert run.status == "running"
        assert run.recovery_lease_owner in {"worker-a", "worker-b"}
        assert run.recovery_lease_token in claims
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_exhausted_delivery_cannot_fail_a_newly_claimed_run(
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant="p3",
    )
    repository = AgentRunRepository(db_session)
    plan = [AgentStepPlan(
        step_key="collect",
        sequence=1,
        agent="MultimodalEvidenceAgent",
        objective="Collect evidence.",
    )]
    try:
        await repository.create_run(
            context=context,
            goal="recovery CAS",
            plan=plan,
            budget=RunBudget(),
            provenance=_provenance(),
            trace_id="recovery-cas",
        )
        await db_session.execute(
            update(AgentRun)
            .where(AgentRun.id == context.run_id)
            .values(status="resume_queued")
        )
        await db_session.commit()

        async with AsyncSessionLocal() as claiming_session:
            token = await AgentRunRepository(claiming_session).claim_recovery_run(
                context.run_id,
                owner="new-delivery",
                lease_seconds=90,
            )
        assert token is not None

        failed = await repository.fail_queued_recovery(
            context.run_id,
            "AGENT_RESUME_EXHAUSTED_TEST",
        )

        db_session.expire_all()
        run = await db_session.get(AgentRun, context.run_id)
        assert failed is False
        assert run.status == "running"
        assert run.recovery_lease_token == token
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_replayed_evidence_and_verification_are_idempotent(
    db_session,
    workspace_id,
    user_id,
    conversation_id,
):
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
        workflow_variant="p3",
    )
    repository = AgentRunRepository(db_session)
    plan = [AgentStepPlan(
        step_key="verify",
        sequence=1,
        agent="CriticVerificationAgent",
        objective="Verify one claim.",
    )]
    try:
        await repository.create_run(
            context=context,
            goal="idempotent replay",
            plan=plan,
            budget=RunBudget(),
            provenance=_provenance(),
            trace_id="idempotent-replay",
        )
        step, _ = await repository.start_step(context.run_id, plan[0])
        evidence = Evidence(
            source_type="document",
            excerpt="Stable evidence.",
            retrieval_score=0.9,
            content_hash="a" * 64,
            access_scope=f"workspace:{workspace_id}",
            tool_name="search",
            tool_version="v1",
        )
        first_evidence = await repository.persist_evidence(
            context.run_id, step.id, [evidence]
        )
        replayed_evidence = await repository.persist_evidence(
            context.run_id, step.id, [evidence]
        )
        verification = VerificationResult(
            claims=[ClaimVerification(
                claim_id="c1",
                claim_text="Stable claim.",
                status=VerificationStatus.SUPPORTED,
                confidence=0.9,
                evidence_ids=[evidence.id],
            )],
            action=VerificationAction.ACCEPT,
            confidence=0.9,
            summary="Supported.",
        )
        first_verification = await repository.record_verification(
            context.run_id, step.id, verification
        )
        replayed_verification = await repository.record_verification(
            context.run_id, step.id, verification
        )

        assert replayed_evidence.event_id == first_evidence.event_id
        assert replayed_verification.event_id == first_verification.event_id
        assert len(list((await db_session.execute(
            select(AgentEvidence).where(AgentEvidence.run_id == context.run_id)
        )).scalars().all())) == 1
        assert len(list((await db_session.execute(
            select(AgentDecision).where(AgentDecision.run_id == context.run_id)
        )).scalars().all())) == 1
        outbox_types = list((await db_session.execute(
            select(WorkflowOutbox.event_type).where(
                WorkflowOutbox.run_id == context.run_id
            )
        )).scalars().all())
        assert outbox_types.count("evidence_found") == 1
        assert outbox_types.count("verification") == 1
    finally:
        await db_session.rollback()
        await db_session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
        await db_session.commit()
