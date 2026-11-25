"""Automatic bounded recall uses existing explicit memory-read grants and ACLs."""
from uuid import UUID

from app.services.agentic.memory_repository import AgentMemoryRepository
from app.services.conversation.context_ranking import pack, ranked


async def select_memory_context(repository, query):
    from app.services.agentic.memory_index import recall_candidates
    candidates, semantic, method = await recall_candidates(repository, query)
    return pack(ranked(candidates, query, semantic)[:8], {"memory": 4000}), method


async def preview_memory_context(repository, query):
    """Owner-only preview, not a tool grant or a receipt of model consumption."""
    from datetime import datetime, timezone
    from app.db.models import AgentMemoryEntry
    from app.services.agentic.memory_lineage import memory_source_valid

    selected, method = await select_memory_context(repository, query)
    await repository.access()
    current = {str(row.id): row for row in await repository.db.scalars(repository.query()
        .where(AgentMemoryEntry.id.in_([UUID(item.source_id) for item in selected]))
        .order_by(AgentMemoryEntry.id).with_for_update(read=True).execution_options(populate_existing=True))}
    items = []
    for item in selected:
        row = current.get(item.source_id)
        if (row and row.status == "approved" and row.revision == item.revision
                and row.content_hash == item.source_hash and not row.provenance_json.get("superseded_by")
                and (row.expires_at is None or row.expires_at > datetime.now(timezone.utc))
                and await memory_source_valid(repository.db, repository.user_id, repository.workspace_id,
                    {"provenance": row.provenance_json})):
            items.append({"id": str(row.id), "revision": row.revision, "content": row.content})
    return {"items": items, "method": method}


async def recall_actor_memory(session, context, query):
    snapshot, group = context.agent_snapshot, context.group_snapshot
    if snapshot is None or not {"memory_read:v1", "memory_search:v1"}.intersection(snapshot.config.tool_ids):
        return (), "not_granted"
    if context.request_source == "edit_reprocess":
        return (), "edit_skipped"
    repository = AgentMemoryRepository(session, context.user_id, context.workspace_id,
        **({"conversation_id": context.conversation_id} if group else {"agent_id": snapshot.agent_id}))
    selected, method = await select_memory_context(repository, query)
    for item in selected:
        context.memory_read_revisions[UUID(item.source_id)] = item.revision
    return selected, method
