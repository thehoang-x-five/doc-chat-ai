"""Source-linked proposals become unusable after their original message changes."""
from uuid import UUID

from sqlalchemy import select

from app.db.models import Conversation, Message, MessageRole
from app.services.conversation.context_service import message_digest


async def memory_source_valid(session, user_id, workspace_id, entry):
    provenance = entry["provenance"] if isinstance(entry, dict) else entry.provenance_json
    if provenance.get("superseded_by"):
        return False
    if provenance.get("source") != "agent_proposal":
        return True
    message_id, digest = provenance.get("source_message_id"), provenance.get("source_message_hash")
    # Old proposals without a source message remain manually reviewable but
    # cannot silently become source-linked automatic recall.
    if not message_id or not digest:
        return False
    try:
        source_id = UUID(str(message_id))
    except (ValueError, TypeError):
        return False
    query = select(Message).join(Conversation, Conversation.id == Message.conversation_id).where(
        Message.id == source_id, Message.created_by == user_id, Message.role == MessageRole.USER,
        Conversation.workspace_id == workspace_id, Conversation.deleted_at.is_(None))
    row = await session.scalar(query.execution_options(populate_existing=True))
    return row is not None and message_digest(row) == digest
