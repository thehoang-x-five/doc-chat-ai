"""Public Chat context and branch boundaries, never private actor traces."""
from fastapi import HTTPException
from sqlalchemy import select, tuple_

from app.db.models import Message, MessageRole
from app.services.agentic.citation_markers import strip_citation_markers


def blocked_history(message):
    metadata = message.message_metadata if isinstance(message.message_metadata, dict) else {}
    quality = metadata.get("quality") if isinstance(metadata.get("quality"), dict) else {}
    return bool(metadata.get("input_blocked") or quality.get("input_blocked") or metadata.get("edit_staged"))


def before_message(anchor):
    return tuple_(Message.created_at, Message.id) < tuple_(anchor.created_at, anchor.id)


async def history_anchor(session, context):
    target = context.edit_target_message_id if context.request_source == "edit_reprocess" else context.request_message_id
    if target is None:
        if context.request_source == "edit_reprocess":
            raise HTTPException(409, "Edit history boundary is missing")
        return None
    anchor = await session.scalar(select(Message).where(Message.id == target,
        Message.conversation_id == context.conversation_id, Message.created_by == context.user_id,
        Message.role == MessageRole.USER))
    if anchor is None:
        raise HTTPException(409, "Chat history boundary is no longer available")
    return anchor


async def public_chat_context(session, context, anchor):
    query = select(Message).where(Message.conversation_id == context.conversation_id,
        Message.created_by == context.user_id, Message.role.in_([MessageRole.USER, MessageRole.ASSISTANT]))
    if anchor is not None:
        query = query.where(before_message(anchor))
    rows = list(await session.scalars(query.order_by(Message.created_at.desc(), Message.id.desc()).limit(6)))
    return "\n".join(f"{row.role.value if isinstance(row.role, MessageRole) else row.role}: "
        f"{strip_citation_markers(row.content or '')[:1000]}" for row in reversed(rows) if not blocked_history(row))
