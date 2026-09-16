import hashlib
from uuid import uuid4

import pytest
from sqlalchemy import delete, select

from app.db.models import AgentRun, WorkflowOutbox
from app.services.agentic.contracts import (
    AgentStepPlan,
    ExecutionContext,
    RunBudget,
    RunProvenance,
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
