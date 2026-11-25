"""Agent Skills do not grant these tools; proposals always require owner review."""
import hashlib
from uuid import uuid5

from app.services.agentic.contracts import ToolResult
from app.services.agentic.memory_repository import AgentMemoryRepository
from app.services.agentic.tool_registry import ToolDefinition


def register_actor_memory_tools(registry, session, question, parent_run_id):
    def repository(context, scope):
        if scope == "group" and context.group_snapshot is None:
            return None
        if scope == "agent" and context.group_snapshot is not None:
            return None
        return AgentMemoryRepository(session, context.user_id, context.workspace_id,
            **({"conversation_id": context.conversation_id} if scope == "group" else {"agent_id": context.agent_snapshot.agent_id}))

    async def read(context, values):
        scope = values.get("scope", "group" if context.group_snapshot else "agent")
        repo = repository(context, scope)
        if repo is None:
            return ToolResult(success=False, error_code="AGENT_MEMORY_SCOPE_DENIED")
        query = values.get("query", "")
        if query:
            from app.services.agentic.memory_index import recall_candidates
            from app.services.conversation.context_ranking import ranked
            candidates, semantic, method = await recall_candidates(repo, query, allow_reviewed_legacy=True)
            selected = ranked(candidates, query, semantic)[:values.get("limit", 8)]
            from uuid import UUID
            rows = {"items": [{"id": UUID(item.source_id), "revision": item.revision, "content": item.content}
                for item in selected], "total": len(selected), "method": method}
        else:
            rows = await repo.list("approved", "", values.get("limit", 8), for_actor=True)
            from app.services.agentic.memory_lineage import memory_source_valid
            rows["items"] = [row for row in rows["items"] if not row["provenance"].get("source_message_id")
                or await memory_source_valid(session, context.user_id, context.workspace_id, row)]
        for row in rows["items"]:
            context.memory_read_revisions[row["id"]] = row["revision"]
        # Public provenance quotes and private metadata are not needed for recall.
        return ToolResult(success=True, data={"items": [{"id": str(row["id"]), "revision": row["revision"],
            "content": row["content"]} for row in rows["items"]], "total": rows["total"],
            "scope": scope, "untrusted_context": True})

    async def propose(context, values):
        scope, content = values.get("scope", "group" if context.group_snapshot else "agent"), values["content"].strip()
        repo = repository(context, scope)
        if repo is None:
            return ToolResult(success=False, error_code="AGENT_MEMORY_SCOPE_DENIED")
        # Prevent private peer/config/tool data from being promoted into shared memory.
        if not content or content not in question:
            return ToolResult(success=False, error_code="AGENT_MEMORY_EXPLICIT_USER_QUOTE_REQUIRED")
        provenance = {"actor_id": str(context.agent_snapshot.agent_id), "actor_run_id": str(context.run_id),
            "parent_run_id": str(parent_run_id), "conversation_id": str(context.conversation_id),
            "source_quote": content, "source_hash": hashlib.sha256(question.encode()).hexdigest()}
        if context.request_message_id is not None:
            from app.db.models import Message, MessageRole
            from app.services.conversation.context_service import message_digest
            source = await session.get(Message, context.request_message_id, populate_existing=True)
            if (source is None or source.created_by != context.user_id or source.conversation_id != context.conversation_id or source.role != MessageRole.USER
                    or content not in source.content or context.request_source == "edit_reprocess"):
                return ToolResult(success=False, error_code="AGENT_MEMORY_SOURCE_CHANGED")
            provenance.update(source_message_id=str(source.id), source_message_hash=message_digest(source))
        entry = await repo.create(uuid5(context.run_id, f"memory:{scope}:{content}"), content,
            expiry_days=values.get("expiry_days", 90), context=context,
            provenance=provenance)
        return ToolResult(success=True, data={"id": str(entry["id"]), "revision": entry["revision"],
            "status": entry["status"], "review_required": entry["status"] == "pending"})

    scope_schema = {"type": "string", "enum": ["agent", "group"]}
    for name in ("memory_read", "memory_search"):
        properties = {"scope": scope_schema, "limit": {"type": "integer", "minimum": 1, "maximum": 20}}
        if name == "memory_search":
            properties["query"] = {"type": "string", "minLength": 1, "maxLength": 200}
        registry.register(ToolDefinition(name=name, version="v1", risk="read_only", timeout_seconds=10,
            input_schema={"type": "object", "additionalProperties": False,
                "required": ["query"] if name == "memory_search" else [], "properties": properties},
            output_schema={"type": "object", "required": ["items", "total", "scope", "untrusted_context"]}, handler=read))
    registry.register(ToolDefinition(name="memory_propose", version="v1", risk="write", timeout_seconds=15,
        input_schema={"type": "object", "additionalProperties": False, "required": ["content"],
            "properties": {"scope": scope_schema, "content": {"type": "string", "minLength": 1, "maxLength": 2000},
                "expiry_days": {"type": "integer", "minimum": 1, "maximum": 3650}}},
        output_schema={"type": "object", "required": ["id", "revision", "status", "review_required"]}, handler=propose))
