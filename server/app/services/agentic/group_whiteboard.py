"""Curated public answers, not private Agent memory or factual evidence.

Pattern: DeepTutor WhiteboardMemory; storage and authorization stay in TheDocAI.
"""
import hashlib
import json
from datetime import datetime, timezone
from uuid import UUID, uuid5
from types import SimpleNamespace

from fastapi import HTTPException
from sqlalchemy import select

from app.db.models import AgentRun, Conversation, Message, WorkflowOutbox
from app.schemas.agents import GroupWhiteboardEntry


def public_answer(message, exchange_id=None):
    metadata = message.message_metadata if isinstance(message.message_metadata, dict) else {}
    content = message.content
    author = metadata.get("responding_agent")
    if exchange_id is not None:
        exchanges = metadata.get("collaboration")
        matches = [item for item in exchanges if isinstance(item, dict)
            and item.get("id") == str(exchange_id)
            and item.get("kind") in {"response", "question"}] if isinstance(exchanges, list) else []
        if len(matches) != 1:
            raise HTTPException(404, "Agent answer not found")
        content, author = matches[0].get("content"), matches[0].get("author")
    if not isinstance(content, str) or not content.strip():
        raise HTTPException(409, "The shared answer is no longer available in this conversation")
    author = author if isinstance(author, dict) else {}
    try:
        author_id = UUID(str(author.get("id")))
    except (ValueError, TypeError, AttributeError):
        author_id = None
    author_name = str(author.get("name") or "Assistant").strip()[:100] or "Assistant"
    fingerprint = hashlib.sha256(json.dumps([content, str(author_id), author_name],
        ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    return content, author_id, author_name, fingerprint


async def source_answer(db, conversation_id, message_id, *, run_id=None, exchange_id=None, lock=False):
    if run_id is not None:
        # Public outbox is committed before SSE delivery; no private checkpoint reads.
        statement = select(WorkflowOutbox, AgentRun).join(AgentRun, AgentRun.id == WorkflowOutbox.run_id).join(
            Conversation, Conversation.id == AgentRun.conversation_id).where(
                AgentRun.id == run_id, AgentRun.conversation_id == conversation_id,
                AgentRun.user_id == Conversation.created_by, AgentRun.workspace_id == Conversation.workspace_id,
                AgentRun.state_json["parent_run_id"].astext.is_(None), AgentRun.workflow_version.like("independent-agents:%"),
                Conversation.deleted_at.is_(None), WorkflowOutbox.event_type == "agent_message",
                WorkflowOutbox.payload_json["id"].astext == str(exchange_id))
        if lock:
            statement = statement.with_for_update(of=WorkflowOutbox)
        rows = list((await db.execute(statement.execution_options(populate_existing=True))).all())
        if len(rows) != 1:
            raise HTTPException(404, "Agent answer not found")
        event, run = rows[0]
        if run.status == "completed":
            if not run.response_message_id:
                raise HTTPException(409, "The published answer is no longer in this branch")
            return await source_answer(db, conversation_id, run.response_message_id, exchange_id=exchange_id, lock=lock)
        execution = (run.state_json or {}).get("execution_context") or {}
        if execution.get("request_source") == "edit_reprocess":
            raise HTTPException(409, "Wait for the edited branch to be published")
        anchor = run.request_message_id or execution.get("request_message_id")
        if anchor and not await db.scalar(select(Message.id).where(
                Message.id == UUID(str(anchor)), Message.conversation_id == conversation_id, Message.role == "user")):
            raise HTTPException(409, "The source turn is no longer in this branch")
        return public_answer(SimpleNamespace(content="", message_metadata={"collaboration": [event.payload_json]}), exchange_id)
    statement = select(Message).where(Message.id == message_id,
        Message.conversation_id == conversation_id, Message.role == "assistant")
    if lock:
        statement = statement.with_for_update()
    message = await db.scalar(statement.execution_options(populate_existing=True))
    if message is None:
        raise HTTPException(409, "The shared answer is no longer available in this conversation")
    return public_answer(message, exchange_id)


async def make_entry(db, conversation_id, body):
    content, author_id, author_name, fingerprint = await source_answer(
        db, conversation_id, body.source_message_id, run_id=body.source_run_id, exchange_id=body.source_exchange_id, lock=True)
    quote = body.quote if body.quote is not None else content.strip()
    if not quote.strip() or quote not in content:
        raise HTTPException(422, "Choose an exact passage from this answer")
    if len(quote) > 4000:
        raise HTTPException(422, "Select a passage of at most 4000 characters before pinning")
    identity = f"{body.source_message_id}:{quote}" if body.source_exchange_id is None else f"{body.source_message_id}:{body.source_exchange_id}:{quote}"
    if body.source_run_id:
        identity = f"run:{body.source_run_id}:{body.source_exchange_id}:{quote}"
    return GroupWhiteboardEntry(id=uuid5(conversation_id, identity),
        source_message_id=body.source_message_id, source_hash=fingerprint,
        source_exchange_id=body.source_exchange_id,
        source_run_id=body.source_run_id,
        author_id=author_id, author_name=author_name, quote=quote,
        pinned_at=datetime.now(timezone.utc))


async def validate_entries(db, conversation_id, entries, *, lock=False):
    for entry in sorted(entries, key=lambda item: (str(item.source_run_id or item.source_message_id), str(item.source_exchange_id))):
        content, author_id, author_name, fingerprint = await source_answer(
            db, conversation_id, entry.source_message_id, run_id=entry.source_run_id, exchange_id=entry.source_exchange_id, lock=lock)
        if (fingerprint != entry.source_hash or entry.quote not in content
                or entry.author_id != author_id or entry.author_name != author_name):
            raise HTTPException(409, "A whiteboard source changed. Remove it and pin the current answer again.")
