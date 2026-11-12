"""Explicit direct-Chat access to existing personal Memori, not another store."""
import hashlib

from fastapi import HTTPException
from sqlalchemy import select

from app.db.models import MemoriEntity, MemoriEntityFact
from app.services.agentic.contracts import ToolResult
from app.services.agentic.tool_registry import ToolDefinition


def fact_digest(fact):
    return hashlib.sha256(fact.content.encode("utf-8")).hexdigest()


def scoped_facts(context):
    return select(MemoriEntityFact).join(MemoriEntity).where(
        MemoriEntity.external_id == str(context.user_id), MemoriEntity.workspace_id == context.workspace_id,
        MemoriEntityFact.memory_type == "memory")


async def validate_personal_memori_reads(context, session, *, lock=False):
    if not context.personal_memori_read_hashes:
        return
    if context.group_snapshot is not None:
        raise HTTPException(409, "Personal Memori cannot be used in a group run")
    query = scoped_facts(context).where(MemoriEntityFact.id.in_(context.personal_memori_read_hashes)).order_by(MemoriEntityFact.id)
    if lock:
        query = query.with_for_update(of=[MemoriEntityFact, MemoriEntity])
    rows = list(await session.scalars(query.execution_options(populate_existing=True)))
    if {row.id: fact_digest(row) for row in rows} != context.personal_memori_read_hashes:
        raise HTTPException(409, "Personal Memori changed during execution")


def register_personal_memori_tool(registry, session):
    async def search(context, values):
        # A persisted personal grant is not consent to publish it in a group.
        if context.group_snapshot is not None:
            return ToolResult(success=False, error_code="PERSONAL_MEMORI_DIRECT_CHAT_ONLY")
        if context.agent_snapshot is None or "personal_memori_search:v1" not in context.agent_snapshot.config.tool_ids:
            return ToolResult(success=False, error_code="AGENT_TOOL_NOT_GRANTED")
        if context.request_source == "edit_reprocess":
            return ToolResult(success=False, error_code="PERSONAL_MEMORI_SKIPPED_FOR_EDIT")
        from app.services.memori import MemoriConfig, MemoriManager

        manager = MemoriManager(session, MemoriConfig(entity_id=str(context.user_id), workspace_id=context.workspace_id))
        recalled = await manager.recall_for_query(query=values["query"], entity_id=str(context.user_id),
            limit=values.get("limit", 5), memory_type="memory")
        candidates = {item.id: item.content for item in recalled}
        rows = list(await session.scalars(scoped_facts(context).where(MemoriEntityFact.id.in_(candidates))
            .execution_options(populate_existing=True))) if candidates else []
        current = {row.id: row for row in rows if row.content == candidates[row.id]}
        items = []
        for item in recalled:
            if item.id in current:
                row = current[item.id]
                digest = fact_digest(row)
                prior = context.personal_memori_read_hashes.get(row.id)
                if prior is not None and prior != digest:
                    raise HTTPException(409, "Personal Memori changed during execution")
                context.personal_memori_read_hashes[row.id] = digest
                items.append({"id": row.id, "content": row.content[:2000]})
        return ToolResult(success=True, data={"items": items, "scope": "personal", "untrusted_context": True})

    registry.register(ToolDefinition(name="personal_memori_search", version="v1", risk="read_only", timeout_seconds=10,
        input_schema={"type": "object", "additionalProperties": False, "required": ["query"], "properties": {
            "query": {"type": "string", "minLength": 1, "maxLength": 200},
            "limit": {"type": "integer", "minimum": 1, "maximum": 8}}},
        output_schema={"type": "object", "required": ["items", "scope", "untrusted_context"]}, handler=search))
