"""Prepare explicit Study requests; create durable Jobs only at root publication."""
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import select

from app.db.models import AgentRun, Document
from app.services.agentic.adapters.actor_workspace import source_query, source_receipt, remember_reads
from app.services.agentic.contracts import ToolResult
from app.services.agentic.tool_registry import ToolDefinition
from app.services.study.study_transformation_service import StudyTransformationService
from app.services.tools.study_tool_routes import match_study_artifact_requests, tool_request_language

STUDY_TOOL = "create_study_artifact:v1"


def prepared_acknowledgement(requests, question):
    """A server receipt, not model-authored claims about an ungenerated artifact."""
    from app.services.tools.study_tool_routes import STUDY_ARTIFACT_ROUTES
    vi = tool_request_language(question) == "vi"
    labels = {kind: title for kind, title, _ in STUDY_ARTIFACT_ROUTES}
    names = ", ".join(labels[row["config"]["artifact_type"]] if vi else row["config"]["artifact_type"].replace("_", " ")
        for row in requests)
    return (f"Tôi đã chuẩn bị tác vụ {names}. Tác vụ sẽ được xếp hàng khi câu trả lời được lưu; bạn có thể theo dõi tiến độ bên dưới."
        if vi else f"I prepared the {names} task. It will be queued when this reply is saved; its progress is shown below.")


def register_actor_study_tool(registry, actor):
    async def prepare(context, values):
        from app.services.agentic.definitions import AgentDefinitionRepository
        from app.services.agentic.dispatch import ensure_dispatch_valid
        from app.services.quality.output_safety import sanitize_output_content
        runtime = actor.runtime
        requested = {kind for kind, _ in match_study_artifact_requests(runtime.question)}
        if context.source_constraint or values["artifact_type"] not in requested:
            return ToolResult(success=False, error_code="AGENT_STUDY_EXPLICIT_REQUEST_REQUIRED")
        if context.document_ids == []:
            return ToolResult(success=False, error_code="AGENT_STUDY_SOURCE_REQUIRED")
        await ensure_dispatch_valid(context, runtime.session, lock=True)
        await AgentDefinitionRepository(runtime.session, context.user_id, context.workspace_id).access(write=True)
        approved = getattr(runtime, "action_decisions", {}).get(STUDY_TOOL)
        read_context = context.model_copy(update={"document_ids": [UUID(row["id"]) for row in approved["sources"]]}) if approved else context
        rows = (await runtime.session.execute(source_query(read_context).order_by(Document.id).limit(51))).all()
        if not rows or len(rows) > 50:
            return ToolResult(success=False, error_code="AGENT_STUDY_SOURCE_REQUIRED_OR_TOO_MANY")
        title, title_warnings = sanitize_output_content(values["title"])
        instruction, warnings = sanitize_output_content(values.get("instruction", ""))
        if warnings or title_warnings:
            return ToolResult(success=False, error_code="AGENT_STUDY_UNSAFE_INPUT")
        config = {"artifact_type": values["artifact_type"], "title": title,
            "instruction": instruction, "source_text": None, "document_ids": [str(row[0].id) for row in rows],
            "model": actor.agent.config.model, "count": int(values.get("count", 8)),
            "output_language": tool_request_language(runtime.question), "origin": "agent",
            "conversation_id": str(context.conversation_id), "parent_trace_id": runtime.trace_id}
        previous = next((row for row in runtime.study_requests if row["config"]["artifact_type"] == config["artifact_type"]), None)
        if previous:
            if previous["config"] != config:
                return ToolResult(success=False, error_code="AGENT_STUDY_REQUEST_ALREADY_PREPARED")
            return ToolResult(success=True, data={"request_id": previous["id"], "status": "prepared",
                "job_created": False, "dispatch_after_publication": True})
        if len(runtime.study_requests) >= 4:
            return ToolResult(success=False, error_code="AGENT_STUDY_REQUEST_LIMIT")
        remember_reads(context, [source_receipt(*row) for row in rows])
        identity = context.request_idempotency_key or str(context.request_message_id or runtime.context.run_id)
        request = {"id": str(uuid5(NAMESPACE_URL,
            f"agent-study:{context.user_id}:{context.workspace_id}:{context.conversation_id}:{identity}:{config['artifact_type']}")),
            "actor_run_id": str(context.run_id), "agent_id": str(actor.agent.agent_id), "config": config}
        runtime.study_requests.append(request)
        await runtime.repository.merge_checkpoint(runtime.context.run_id, phase="study_prepared",
            payload={"study_requests": runtime.study_requests})
        return ToolResult(success=True, data={"request_id": request["id"], "status": "prepared",
            "job_created": False, "dispatch_after_publication": True})

    registry.register(ToolDefinition(name="create_study_artifact", version="v1", risk="write", timeout_seconds=15,
        input_schema={"type": "object", "additionalProperties": False, "required": ["artifact_type", "title"],
            "properties": {"artifact_type": {"enum": sorted(StudyTransformationService.SUPPORTED_TYPES)},
                "title": {"type": "string", "minLength": 1, "maxLength": 160},
                "instruction": {"type": "string", "maxLength": 3000},
                "count": {"type": "integer", "minimum": 1, "maximum": 40}}},
        output_schema={"type": "object", "required": ["request_id", "status", "job_created", "dispatch_after_publication"]},
        handler=prepare))


async def stage_study_jobs(session, context, result, run):
    """No commit/broker dispatch here: caller owns Message + branch transaction."""
    requests = result.study_requests
    if not requests:
        return []
    if (result.status != "completed" or result.continuation is not None
            or requests != (run.state_json or {}).get("study_requests")):
        raise ValueError("AGENT_STUDY_REQUEST_INVALID")
    calls = []
    members = context.group_snapshot.members if context.group_snapshot else [context.agent_snapshot]
    members = {str(member.agent_id): member for member in members if member}
    for request in requests:
        actor = members.get(request["agent_id"])
        config = request["config"]
        child = await session.get(AgentRun, UUID(request["actor_run_id"]))
        if (not actor or STUDY_TOOL not in actor.config.tool_ids or config["model"] != actor.config.model
                or config["conversation_id"] != str(context.conversation_id)
                or not child or child.status != "completed" or child.user_id != context.user_id
                or child.workspace_id != context.workspace_id or child.conversation_id != context.conversation_id
                or child.state_json.get("parent_run_id") != str(context.run_id)
                or child.state_json.get("actor_id") != request["agent_id"]):
            raise ValueError("AGENT_STUDY_ACTOR_INVALID")
        job, created = await StudyTransformationService(session).create_run(workspace_id=context.workspace_id,
            user_id=context.user_id, config=config, idempotency_key="agent-study-" + request["id"], commit=False)
        calls.append({"tool": "create_study_artifact", "agent_id": request["agent_id"],
            "actor_run_id": request["actor_run_id"], "result": {"run_id": str(job.id),
                "artifact_type": config["artifact_type"], "title": config["title"], "status": str(job.status),
                "stage": job.step, "progress": int(job.progress or 0), "created": created,
                "dispatch_deferred": True, "url": f"/transformations?tab={config['artifact_type']}&run={job.id}"}})
    return calls
