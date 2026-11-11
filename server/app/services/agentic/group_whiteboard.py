"""Curated public answers, not private Agent memory or factual evidence.

Pattern: DeepTutor WhiteboardMemory; storage and authorization stay in TheDocAI.
"""
import hashlib
import json
from datetime import datetime, timezone
from uuid import UUID, uuid5

from fastapi import HTTPException
from sqlalchemy import select

from app.db.models import Message
from app.schemas.agents import GroupWhiteboardEntry


async def source_answer(db, conversation_id, message_id, *, lock=False):
    statement = select(Message).where(Message.id == message_id,
        Message.conversation_id == conversation_id, Message.role == "assistant")
    if lock:
        statement = statement.with_for_update()
    message = await db.scalar(statement.execution_options(populate_existing=True))
    if message is None or not message.content or not message.content.strip():
        raise HTTPException(409, "The shared answer is no longer available in this conversation")
    metadata = message.message_metadata if isinstance(message.message_metadata, dict) else {}
    author = metadata.get("responding_agent")
    author = author if isinstance(author, dict) else {}
    try:
        author_id = UUID(str(author.get("id")))
    except (ValueError, TypeError, AttributeError):
        author_id = None
    author_name = str(author.get("name") or "Assistant").strip()[:100] or "Assistant"
    fingerprint = hashlib.sha256(json.dumps([message.content, str(author_id), author_name],
        ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    return message.content, author_id, author_name, fingerprint


async def make_entry(db, conversation_id, body):
    content, author_id, author_name, fingerprint = await source_answer(
        db, conversation_id, body.source_message_id, lock=True)
    quote = body.quote if body.quote is not None else content.strip()
    if not quote.strip() or quote not in content:
        raise HTTPException(422, "Choose an exact passage from this answer")
    if len(quote) > 4000:
        raise HTTPException(422, "Select a passage of at most 4000 characters before pinning")
    return GroupWhiteboardEntry(id=uuid5(conversation_id, f"{body.source_message_id}:{quote}"),
        source_message_id=body.source_message_id, source_hash=fingerprint,
        author_id=author_id, author_name=author_name, quote=quote,
        pinned_at=datetime.now(timezone.utc))


async def validate_entries(db, conversation_id, entries, *, lock=False):
    for entry in sorted(entries, key=lambda item: str(item.source_message_id)):
        content, author_id, author_name, fingerprint = await source_answer(
            db, conversation_id, entry.source_message_id, lock=lock)
        if (fingerprint != entry.source_hash or entry.quote not in content
                or entry.author_id != author_id or entry.author_name != author_name):
            raise HTTPException(409, "A whiteboard source changed. Remove it and pin the current answer again.")
