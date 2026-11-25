"""Exact-user-quote memory suggestions staged with a successful public answer."""
import hashlib
import re
import unicodedata
from uuid import uuid5

from fastapi import HTTPException
from sqlalchemy import select

from app.db.models import Message, MessageRole
from app.services.agentic.memory_repository import AgentMemoryRepository
from app.services.conversation.context_service import message_digest


def durable_memory_request(text):
    folded = "".join(char for char in unicodedata.normalize("NFD", text.casefold().replace("đ", "d"))
        if unicodedata.category(char) != "Mn")
    if re.search(r"\b(?:dung|khong|do not|don't|never)\s+(?:ghi nho|nho|remember|save)\b", folded):
        return False
    return bool(re.search(r"\b(?:hay ghi nho|hay nho|ghi nho rang|nho giup|remember that|please remember|"
        r"toi thich|toi uu tien|muc tieu cua toi|nhom thong nhat|nhom chung ta thong nhat|"
        r"i prefer|my goal is|our team agreed)\b", folded))


async def stage_memory_proposal(session, context, result):
    if (result.status != "completed" or result.continuation is not None or context.request_source != "new_message"
            or context.request_message_id is None or context.source_constraint):
        return []
    group = context.group_snapshot
    actor = context.agent_snapshot
    if actor is None and group:
        actor = next((member for member in group.members if member.agent_id == group.config.coordinator_id), None)
    if actor is None or "memory_propose:v1" not in actor.config.tool_ids:
        return []
    source = await session.scalar(select(Message).where(Message.id == context.request_message_id,
        Message.conversation_id == context.conversation_id, Message.created_by == context.user_id,
        Message.role == MessageRole.USER).with_for_update().execution_options(populate_existing=True))
    if not source or not source.content or not durable_memory_request(source.content):
        return []
    content = source.content.strip()
    if len(content) > 2000:
        return []
    from app.services.quality.output_safety import sanitize_output_content
    from app.services.quality.safety_checker import SafetyChecker
    safe, warnings = sanitize_output_content(content)
    try:
        pii = SafetyChecker().check_pii(content, redact=True).has_pii
    except Exception:
        return []
    if warnings or safe != content or pii:
        return []
    repo = AgentMemoryRepository(session, context.user_id, context.workspace_id,
        **({"conversation_id": context.conversation_id} if group else {"agent_id": actor.agent_id}))
    try:
        proposal = await repo.create(uuid5(context.run_id, "automatic-user-memory"), content, expiry_days=90, commit=False,
            provenance={"actor_id": str(actor.agent_id), "actor_run_id": result.responding_agent_metrics.get("actor_run_id"),
                "parent_run_id": str(context.run_id), "conversation_id": str(context.conversation_id),
                "source_quote": content, "source_hash": hashlib.sha256(source.content.encode()).hexdigest(),
                "source_message_id": str(source.id), "source_message_hash": message_digest(source),
                "extraction_method": "explicit_user_quote:v1"})
    except HTTPException as exc:
        # Capacity is optional memory work, not a failure of the public answer.
        if exc.status_code == 409 and exc.detail == "Memory scope limit reached; remove old entries first":
            return []
        raise
    return [{"id": str(proposal["id"]), "status": proposal["status"],
        "scope": "group" if group else "agent", "review_required": proposal["status"] == "pending"}]
