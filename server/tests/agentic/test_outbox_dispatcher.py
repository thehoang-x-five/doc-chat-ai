import json
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from sqlalchemy import delete, select, update

from app.db.models import AgentRun, WorkflowOutbox
from app.db.session import AsyncSessionLocal
from app.services.agentic.contracts import (
    AgentStepPlan,
    ExecutionContext,
    RunBudget,
    RunProvenance,
)
from app.services.agentic.outbox_dispatcher import WorkflowOutboxDispatcher
from app.services.agentic.persistence import AgentRunRepository


class _RedisStream:
    def __init__(self, *, fail: bool = False):
        self.fail = fail
        self.events = []

    async def xadd(self, stream, values, **kwargs):
        if self.fail:
            raise RuntimeError("redis unavailable")
        self.events.append((stream, json.loads(values["event"]), kwargs))
        return "1-0"


class _DispatcherClock(datetime):
    """Keep test events invisible to a concurrently running app dispatcher."""

    @classmethod
    def now(cls, tz=None):
        return datetime.now(tz) + timedelta(days=1)


def _isolate_dispatcher_clock(monkeypatch) -> None:
    original_new_event = AgentRunRepository._new_event

    def _future_event(*args, **kwargs):
        envelope, outbox = original_new_event(*args, **kwargs)
        outbox.available_at = datetime.now(timezone.utc) + timedelta(hours=1)
        return envelope, outbox

    monkeypatch.setattr(
        AgentRunRepository,
        "_new_event",
        staticmethod(_future_event),
    )
    monkeypatch.setattr(
        "app.services.agentic.outbox_dispatcher.datetime",
        _DispatcherClock,
    )


def _provenance() -> RunProvenance:
    return RunProvenance(
        agent_versions={},
        prompt_versions={},
        prompt_hashes={},
        tool_versions={},
        policy_version="test",
        retrieval_config_version="test",
        retrieval_config_hash="test",
        code_commit_sha="test",
    )


@pytest.mark.asyncio
async def test_outbox_publishes_and_marks_event(monkeypatch, workspace_id, user_id, conversation_id):
    _isolate_dispatcher_clock(monkeypatch)
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
    )
    async with AsyncSessionLocal() as session:
        await AgentRunRepository(session).create_run(
            context=context,
            goal="test outbox",
            plan=[AgentStepPlan(
                step_key="evidence",
                sequence=1,
                agent="MultimodalEvidenceAgent",
                objective="collect",
            )],
            budget=RunBudget(),
            provenance=_provenance(),
            trace_id="outbox-test",
        )
        await session.execute(
            update(WorkflowOutbox)
            .where(WorkflowOutbox.run_id == context.run_id)
            .values(available_at=datetime.now(timezone.utc) + timedelta(hours=1))
        )
        await session.commit()
    fake = _RedisStream()
    monkeypatch.setattr("app.services.agentic.outbox_dispatcher.settings.AGENTIC_OUTBOX_BATCH_SIZE", 1000)
    try:
        count = await WorkflowOutboxDispatcher().dispatch_once(
            fake,
            run_id=context.run_id,
        )
        assert count == 1
        matching = [event for _, event, _ in fake.events if event["run_id"] == str(context.run_id)]
        assert matching and matching[0]["event_type"] == "run_started"
        async with AsyncSessionLocal() as session:
            row = await session.scalar(select(WorkflowOutbox).where(
                WorkflowOutbox.run_id == context.run_id
            ))
            assert row.status == "published"
            assert row.published_at is not None
    finally:
        async with AsyncSessionLocal() as session:
            await session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
            await session.commit()


@pytest.mark.asyncio
async def test_outbox_dead_letters_after_bounded_failures(
    monkeypatch, workspace_id, user_id, conversation_id,
):
    _isolate_dispatcher_clock(monkeypatch)
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
    )
    async with AsyncSessionLocal() as session:
        repository = AgentRunRepository(session)
        plan = AgentStepPlan(
            step_key="evidence",
            sequence=1,
            agent="MultimodalEvidenceAgent",
            objective="collect",
        )
        await repository.create_run(
            context=context,
            goal="test dead letter",
            plan=[plan],
            budget=RunBudget(),
            provenance=_provenance(),
            trace_id=f"outbox-test-{uuid4()}",
        )
        await repository.start_step(context.run_id, plan)
        await session.execute(
            update(WorkflowOutbox)
            .where(WorkflowOutbox.run_id == context.run_id)
            .values(available_at=datetime.now(timezone.utc) + timedelta(hours=1))
        )
        await session.commit()
    monkeypatch.setattr("app.services.agentic.outbox_dispatcher.settings.AGENTIC_OUTBOX_MAX_ATTEMPTS", 1)
    monkeypatch.setattr("app.services.agentic.outbox_dispatcher.settings.AGENTIC_OUTBOX_BATCH_SIZE", 1000)
    try:
        await WorkflowOutboxDispatcher().dispatch_once(
            _RedisStream(fail=True),
            run_id=context.run_id,
        )
        async with AsyncSessionLocal() as session:
            rows = list((await session.scalars(
                select(WorkflowOutbox)
                .where(WorkflowOutbox.run_id == context.run_id)
                .order_by(WorkflowOutbox.sequence)
            )).all())
            assert [row.status for row in rows] == ["dead_letter", "dead_letter"]
            assert rows[0].attempts == 1
            assert "redis unavailable" in rows[0].last_error
            assert rows[1].attempts == 0
            assert rows[1].last_error == f"BLOCKED_BY_DEAD_LETTER:{rows[0].event_id}"
    finally:
        async with AsyncSessionLocal() as session:
            await session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
            await session.commit()


@pytest.mark.asyncio
async def test_outbox_publishes_only_next_sequence_per_run(
    monkeypatch, workspace_id, user_id, conversation_id,
):
    _isolate_dispatcher_clock(monkeypatch)
    context = ExecutionContext(
        user_id=user_id,
        workspace_id=workspace_id,
        conversation_id=conversation_id,
        chat_mode="hybrid",
    )
    plan = AgentStepPlan(
        step_key="evidence",
        sequence=1,
        agent="MultimodalEvidenceAgent",
        objective="collect",
    )
    async with AsyncSessionLocal() as session:
        repository = AgentRunRepository(session)
        await repository.create_run(
            context=context,
            goal="ordered outbox",
            plan=[plan],
            budget=RunBudget(),
            provenance=_provenance(),
            trace_id=f"ordered-outbox-{uuid4()}",
        )
        await repository.start_step(context.run_id, plan)
        await session.execute(
            update(WorkflowOutbox)
            .where(WorkflowOutbox.run_id == context.run_id)
            .values(available_at=datetime.now(timezone.utc) + timedelta(hours=1))
        )
        await session.commit()

    fake = _RedisStream()
    monkeypatch.setattr(
        "app.services.agentic.outbox_dispatcher.settings.AGENTIC_OUTBOX_BATCH_SIZE", 1000
    )
    try:
        dispatcher = WorkflowOutboxDispatcher()
        assert await dispatcher.dispatch_once(fake, run_id=context.run_id) == 1
        assert [event[1]["sequence"] for event in fake.events] == [1]
        assert await dispatcher.dispatch_once(fake, run_id=context.run_id) == 1
        assert [event[1]["sequence"] for event in fake.events] == [1, 2]
    finally:
        async with AsyncSessionLocal() as session:
            await session.execute(delete(AgentRun).where(AgentRun.id == context.run_id))
            await session.commit()
