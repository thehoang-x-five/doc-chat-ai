"""Expose only a current, explicitly approved research pack to an actor."""
from app.services.agentic.contracts import ToolResult
from app.services.agentic.tool_registry import ToolDefinition
from app.services.conversation.web_research import load_pack


def register_web_research_tool(registry, session, root_context):
    async def read(context, tool_input):
        if not root_context.web_research_id:
            return ToolResult(success=False, error_code="WEB_CONSENT_REQUIRED",
                error_message="Ask the user to approve a public search query; never send private context automatically")
        evidence = await load_pack(session, pack_id=root_context.web_research_id,
            owner=context.user_id, workspace=context.workspace_id, conversation=context.conversation_id,
            agent=root_context.agent_snapshot, group=root_context.group_snapshot)
        return ToolResult(success=True, data={"source_count": len(evidence)}, evidence=evidence)
    registry.register(ToolDefinition(name="web_research", version="v1", risk="external",
        timeout_seconds=8, input_schema={"type": "object", "properties": {}, "additionalProperties": False},
        output_schema={"type": "object", "required": ["source_count"]}, handler=read))
