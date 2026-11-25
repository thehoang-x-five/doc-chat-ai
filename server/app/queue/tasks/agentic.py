"""Durable P3 Agent workflow recovery tasks."""

from __future__ import annotations

import asyncio
from uuid import UUID

from celery import shared_task
from celery.utils.log import get_task_logger
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import settings
from app.db.models import AgentRun, Message, MessageRole, User
from app.services.agentic.contracts import ExecutionContext, RunBudget
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.agentic.persistence import AgentRunRepository
from app.services.agentic.workflow_engine import AgenticWorkflowExecution
from app.services.infrastructure.ai_providers.user_scope import user_ai_provider_scope


logger = get_task_logger(__name__)


def _session_factory():
    url = settings.database_url.replace("postgresql://", "postgresql+asyncpg://")
    engine = create_async_engine(url, pool_pre_ping=True, poolclass=NullPool)
    return engine, async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autocommit=False,
        autoflush=False,
    )


@shared_task(
    bind=True,
    name="app.queue.tasks.agentic.resume_agent_run",
    queue="agentic",
    acks_late=True,
    reject_on_worker_lost=True,
    max_retries=2,
    default_retry_delay=15,
)
def resume_agent_run(self, run_id: str) -> dict:
    try:
        return asyncio.run(
            _resume_agent_run(UUID(run_id), delivery_id=str(self.request.id))
        )
    except Exception as exc:
        if self.request.retries < self.max_retries:
            raise self.retry(exc=exc, countdown=15 * (self.request.retries + 1))
        asyncio.run(_fail_exhausted_run(UUID(run_id), type(exc).__name__))
        raise


async def _resume_agent_run(run_id: UUID, *, delivery_id: str) -> dict:
    engine, sessions = _session_factory()
    try:
        async with sessions() as session:
            repository = AgentRunRepository(session)
            lease_seconds = max(120, int(settings.AGENTIC_TIMEOUT_SECONDS) + 60)
            lease_token = await repository.claim_recovery_run(
                run_id,
                owner=f"celery:{delivery_id}",
                lease_seconds=lease_seconds,
            )
            if lease_token is None:
                run = await session.get(AgentRun, run_id)
                if run is None:
                    raise LookupError(f"Agent run not found: {run_id}")
                return {
                    "status": run.status,
                    "run_id": str(run_id),
                    "message_id": (
                        str(run.response_message_id)
                        if run.response_message_id
                        else None
                    ),
                    "already_claimed": run.status == "running",
                    "already_finalized": run.response_message_id is not None,
                }

            run = await session.get(AgentRun, run_id)
            try:
                if run is None:
                    raise LookupError(f"Agent run not found: {run_id}")
                if run.conversation_id is None:
                    raise ValueError("P3 chat recovery requires a conversation")

                context_payload = dict((run.state_json or {}).get("execution_context") or {})
                context_payload["run_id"] = str(run.id)
                context = ExecutionContext.model_validate(context_payload)
                if context.group_snapshot or run.workflow_version.startswith(("agent-group:", "independent-agents:", "agent-actor:")):
                    # Never replay a dynamic public conversation as the fixed DAG.
                    # Keep the interrupted transcript for inspection and explicit retry.
                    await repository.fail_run(run_id, "GROUP_PROCESS_INTERRUPTED_RETRY_REQUIRED")
                    return {"status": "failed", "run_id": str(run_id), "message_id": None}
                if context.request_source == "edit_reprocess":
                    await repository.fail_run(run_id, "EDIT_REPROCESS_ABORTED")
                    return {
                        "status": "failed",
                        "run_id": str(run_id),
                        "message_id": None,
                        "edit_reprocess_recovery_blocked": True,
                    }
                budget = RunBudget.model_validate(run.budget_json)
                top_k = int((run.state_json or {}).get("top_k") or 5)
                user = await session.get(User, run.user_id)
                if user is None or not user.is_active:
                    raise RuntimeError("Agent run owner is unavailable")

                history = list((await session.execute(
                    select(Message)
                    .where(
                        Message.conversation_id == run.conversation_id,
                        Message.created_by == run.user_id,
                        Message.id != run.request_message_id,
                    )
                    .order_by(Message.created_at.desc(), Message.id.desc())
                    .limit(6)
                )).scalars().all())
                conversation_context = "\n".join(
                    f"{item.role}: {(item.content or '')[:1000]}"
                    for item in reversed(history)
                    if item.role in {MessageRole.USER, MessageRole.ASSISTANT, "user", "assistant"}
                )
                request_message = (
                    await session.get(Message, run.request_message_id)
                    if run.request_message_id
                    else None
                )
                attached_image = request_message.attached_image if request_message else None
                image_data = attached_image
                image_mime_type = "image/jpeg"
                if attached_image and attached_image.startswith("data:"):
                    header, _, encoded = attached_image.partition(",")
                    image_data = encoded
                    image_mime_type = header[5:].split(";", 1)[0] or image_mime_type

                async with user_ai_provider_scope(session, user):
                    execution = AgenticWorkflowExecution(
                        session,
                        context=context,
                        question=run.goal,
                        budget=budget,
                        top_k=top_k,
                        trace_id=run.trace_id,
                        conversation_context=conversation_context,
                        attached_image_data=image_data,
                        attached_image_mime_type=image_mime_type,
                        defer_finalization=True,
                        resume=True,
                        recovery_lease_token=lease_token,
                        session_factory=sessions,
                    )
                    async for _event in execution.stream():
                        pass

                result = execution.result
                if result is None or result.status in {"failed", "cancelled"}:
                    raise RuntimeError(
                        (result.error_code if result else None) or "AGENT_RESUME_NO_RESULT"
                    )
                finalized = await AgenticResultFinalizer(session).finalize(
                    result=result,
                    context=context,
                    conversation_id=run.conversation_id,
                    requested_model=context.model_requested,
                )
                return {
                    "status": result.status,
                    "run_id": str(run_id),
                    "message_id": str(finalized.message.id),
                    "already_finalized": finalized.already_finalized,
                }
            except Exception:
                await session.rollback()
                await repository.release_recovery_lease(
                    run_id,
                    lease_token,
                    requeue=True,
                )
                raise
    finally:
        await engine.dispose()


@shared_task(bind=True, name="app.queue.tasks.agentic.resume_independent_wait", queue="agentic",
    acks_late=True, reject_on_worker_lost=False, max_retries=0)
def resume_independent_wait(self, run_id: str) -> dict:
    return asyncio.run(_resume_independent_wait(UUID(run_id), delivery_id=str(self.request.id)))


async def _resume_independent_wait(run_id: UUID, *, delivery_id: str, sessions=None) -> dict:
    from app.services.agentic.actor_execution import IndependentAgentExecution
    from app.services.agentic.actor_wait import claim
    engine = None
    if sessions is None:
        engine, sessions = _session_factory()
    try:
        async with sessions() as session:
            token = await claim(session, run_id, f"actor-reply:{delivery_id}")
            if token is None:
                return {"run_id": str(run_id), "claimed": False}
            root = await session.get(AgentRun, run_id)
            try:
                user = await session.get(User, root.user_id)
                if user is None or not user.is_active:
                    raise ValueError("AGENT_ACTOR_OWNER_UNAVAILABLE")
                context = ExecutionContext.model_validate(root.state_json["execution_context"])
                execution = IndependentAgentExecution(session, context=context, question=root.goal,
                    budget=RunBudget.model_validate(root.budget_json), trace_id=root.trace_id, session_factory=sessions)
                execution.resume_token = token
                async with user_ai_provider_scope(session, user):
                    async for _ in execution.stream():
                        pass
                result = execution.result
                if result is None or result.status not in {"completed", "refused"}:
                    return {"run_id": str(run_id), "status": result.status if result else "failed"}
                finalized = await AgenticResultFinalizer(session).finalize(result=result, context=context,
                    conversation_id=root.conversation_id, requested_model=context.model_requested)
                return {"run_id": str(run_id), "status": result.status, "message_id": str(finalized.message.id)}
            except Exception:
                await session.rollback()
                await AgentRunRepository(session).fail_run(run_id, "AGENT_ACTOR_CONTINUATION_FAILED")
                raise
    finally:
        if engine is not None:
            await engine.dispose()


async def _fail_exhausted_run(run_id: UUID, reason: str) -> None:
    engine, sessions = _session_factory()
    try:
        async with sessions() as session:
            error_code = f"AGENT_RESUME_EXHAUSTED_{reason.upper()}"[:100]
            failed = await AgentRunRepository(session).fail_queued_recovery(
                run_id,
                error_code,
            )
            if not failed:
                logger.info(
                    "Skipped exhausted recovery failure for claimed/terminal run %s",
                    run_id,
                )
    finally:
        await engine.dispose()
