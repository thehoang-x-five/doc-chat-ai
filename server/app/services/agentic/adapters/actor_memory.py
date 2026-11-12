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
        return AgentMemoryRepository(session, context.user_id, context.workspace_id,
            **({"conversation_id": context.conversation_id} if scope == "group" else {"agent_id": context.agent_snapshot.agent_id}))

    async def read(context, values):
        repo = repository(context, values.get("scope", "agent"))
        if repo is None:
            return ToolResult(success=False, error_code="AGENT_MEMORY_GROUP_REQUIRED")
        rows = await repo.list("approved", values.get("query", ""), values.get("limit", 8), for_actor=True)
        for row in rows["items"]:
            context.memory_read_revisions[row["id"]] = row["revision"]
        # Public provenance quotes and private metadata are not needed for recall.
        return ToolResult(success=True, data={"items": [{"id": str(row["id"]), "revision": row["revision"],
            "content": row["content"]} for row in rows["items"]], "total": rows["total"],
            "scope": values.get("scope", "agent"), "untrusted_context": True})

    async def propose(context, values):
        scope, content = values.get("scope", "agent"), values["content"].strip()
        repo = repository(context, scope)
        if repo is None:
            return ToolResult(success=False, error_code="AGENT_MEMORY_GROUP_REQUIRED")
        # Prevent private peer/config/tool data from being promoted into shared memory.
        if not content or content not in question:
            return ToolResult(success=False, error_code="AGENT_MEMORY_EXPLICIT_USER_QUOTE_REQUIRED")
        entry = await repo.create(uuid5(context.run_id, f"memory:{scope}:{content}"), content,
            expiry_days=values.get("expiry_days", 90), context=context,
            provenance={"actor_id": str(context.agent_snapshot.agent_id), "actor_run_id": str(context.run_id),
                "parent_run_id": str(parent_run_id), "conversation_id": str(context.conversation_id),
                "source_quote": content, "source_hash": hashlib.sha256(question.encode()).hexdigest()})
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
