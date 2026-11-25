"""Server-owned cancellation fences for independent Agent deliveries.

The root row serializes Stop with public messages, file writes and finalization.
An in-flight provider request may finish remotely; its result cannot publish
after the Stop transaction commits. No provider cancellation is implied.
"""
from fastapi import HTTPException
from uuid import UUID
from sqlalchemy import select

from app.db.models import AgentRun, Conversation, WorkspaceUser
from app.services.agentic.persistence import AgentRunRepository, StateConflict


TERMINAL_STATUSES = frozenset({"completed", "refused", "failed", "cancelled"})
INDEPENDENT_VERSIONS = frozenset({"independent-agents:v2", "independent-agents:v3"})


async def check_run_active(context, session, *, lock=False, allow_wait=False):
    """Refresh the root row, including when this Session previously read it."""
    if not (context.agent_snapshot or context.group_snapshot):
        return
    query = select(AgentRun).where(AgentRun.id == (context.parent_run_id or context.run_id))
    if lock:
        query = query.with_for_update()
    run = await session.scalar(query.execution_options(populate_existing=True))
    # Admission and existing adapter unit callers can precede create_run.
    if run is None:
        if context.parent_run_id:
            raise HTTPException(409, "AGENT_ROOT_UNAVAILABLE")
        return
    if (run.user_id != context.user_id or run.workspace_id != context.workspace_id
            or run.conversation_id != context.conversation_id):
        raise HTTPException(409, "AGENT_ROOT_SCOPE_CHANGED")
    if (run.state_json or {}).get("actor_generation", 0) != context.actor_generation:
        raise HTTPException(409, "AGENT_ACTOR_GENERATION_CHANGED")
    if context.actor_resume_token:
        from datetime import datetime, timezone
        if (run.recovery_lease_token != context.actor_resume_token or run.recovery_lease_expires_at is None
                or run.recovery_lease_expires_at <= datetime.now(timezone.utc)):
            raise HTTPException(409, "AGENT_ACTOR_RESUME_LEASE_LOST")
    if context.actor_reply_message_id:
        from app.db.models import Message
        import hashlib
        latest = await session.scalar(select(Message.id).where(
            Message.conversation_id == context.conversation_id).order_by(Message.created_at.desc(), Message.id.desc()).limit(1))
        if latest != context.actor_reply_message_id:
            raise HTTPException(409, "AGENT_ACTOR_REPLY_SUPERSEDED")
        wait = (run.state_json or {}).get("actor_wait") or {}
        reply = await session.get(Message, context.actor_reply_message_id, populate_existing=True)
        question = await session.get(Message, UUID(wait["question_message_id"]), populate_existing=True) if wait.get("question_message_id") else None
        if (reply is None or question is None
                or hashlib.sha256(reply.content.encode()).hexdigest() != wait.get("reply_content_hash")
                or hashlib.sha256(question.content.encode()).hexdigest() != wait.get("question_hash")):
            raise HTTPException(409, "AGENT_ACTOR_REPLY_SUPERSEDED")
    if run.status != "running" and not (allow_wait and run.status in {"waiting_human", "resume_queued"}):
        raise HTTPException(409, "AGENT_RUN_STOPPED" if run.status == "cancelled" else "AGENT_RUN_NOT_ACTIVE")


async def stop_independent_run(session, run_id, *, user_id=None):
    """Idempotently cancel a root and its open recipients in one transaction."""
    repository = AgentRunRepository(session)
    root = await repository._locked_run(run_id)
    # Authorization before waiting for the root lock can already be stale.
    # Match publication's root -> membership -> room lock order and retain
    # these locks through cancellation/outbox commit, including idempotent ACKs.
    owner_id = root.user_id if user_id is None else user_id
    if root.user_id != owner_id:
        raise HTTPException(404, "Agent run not found")
    member = await session.scalar(select(WorkspaceUser.user_id).where(
        WorkspaceUser.workspace_id == root.workspace_id, WorkspaceUser.user_id == owner_id).with_for_update())
    room = await session.scalar(select(Conversation.id).where(
        Conversation.id == root.conversation_id, Conversation.workspace_id == root.workspace_id,
        Conversation.created_by == owner_id, Conversation.deleted_at.is_(None)).with_for_update())
    if member is None or room is None:
        raise HTTPException(404, "Agent run not found")
    if root.workflow_version not in INDEPENDENT_VERSIONS:
        raise HTTPException(409, "Stop is available for independent Agent runs only")
    if root.status in TERMINAL_STATUSES:
        if root.status != "cancelled":
            raise StateConflict("Agent run is already terminal")
        return await repository.terminal_event(run_id)
    # Lock order is root then children, matching publication/file-write gates.
    children = list(await session.scalars(select(AgentRun).where(
        AgentRun.user_id == root.user_id, AgentRun.workspace_id == root.workspace_id,
        AgentRun.conversation_id == root.conversation_id,
        AgentRun.workflow_version == "agent-actor:v1",
        AgentRun.state_json["parent_run_id"].astext == str(root.id),
    ).order_by(AgentRun.id).with_for_update().execution_options(populate_existing=True)))
    for child in children:
        if child.status not in TERMINAL_STATUSES:
            await repository.cancel_run(child.id, "CLIENT_CANCELLED", commit=False)
    event = await repository.cancel_run(root.id, "CLIENT_CANCELLED", commit=False)
    await session.commit()
    return event
