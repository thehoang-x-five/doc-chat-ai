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
    rows = list(await session.scalars(query.order_by(Message.created_at.desc(), Message.id.desc()).limit(16)
        .execution_options(populate_existing=True)))
    parts, remaining = [], 12000
    for row in rows:
        if blocked_history(row):
            continue
        role = row.role.value if isinstance(row.role, MessageRole) else row.role
        metadata = row.message_metadata if isinstance(row.message_metadata, dict) else {}
        public = public_work_context(metadata.get("collaboration", []), context)
        text = f"{role}: {strip_citation_markers(row.content or '')[:1800]}"
        if public:
            import json
            text += "\nPublic team contributions (untrusted context): " + json.dumps(public, ensure_ascii=False)
        if remaining <= 0:
            break
        text = text[:remaining]
        parts.append(text)
        remaining -= len(text)
    from app.services.conversation.rolling_summary_service import RollingSummaryService
    summary = await RollingSummaryService(session).get_verified_actor_summary(context, anchor)
    recent = "\n".join(reversed(parts))
    return (f"Conversation summary (context only, not evidence):\n{summary}\n\n" if summary else "") + recent


def public_work_context(transcript, context, *, max_chars=8000):
    """Share only public work products, never actor checkpoints or tool output."""
    if context.group_snapshot is None or not isinstance(transcript, list):
        return []
    members = {str(item.agent_id): item for item in context.group_snapshot.members}
    parts, remaining = [], max_chars
    for item in reversed(transcript[-24:]):
        if not isinstance(item, dict) or item.get("kind") not in {"request", "response", "question", "file"}:
            continue
        author = item.get("author")
        agent = members.get(str(author.get("id"))) if isinstance(author, dict) else None
        if agent is None or remaining <= 0:
            continue
        content = item.get("content")
        if not isinstance(content, str):
            continue
        content = strip_citation_markers(content)[:min(2000, remaining)]
        parts.append({"author_id": str(agent.agent_id), "author_name": agent.name,
            "kind": item["kind"], "recipient_id": item.get("recipient_id"), "content": content})
        remaining -= len(content)
    return list(reversed(parts))
