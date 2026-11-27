"""Explicit approval of frozen, already granted local actions; never new authority."""
from __future__ import annotations

import hashlib
import json

from jsonschema.validators import validator_for

from app.db.models import Document
from app.services.agentic.adapters.actor_study import STUDY_TOOL
from app.services.agentic.adapters.actor_workspace import remember_reads, source_query, source_receipt

VERSION = "actor-action-approval:v1"
FILE_TOOLS = frozenset({"create_text_file:v1", "create_document_file:v1"})
APPROVAL_TOOLS = FILE_TOOLS | {STUDY_TOOL}


def action_hash(action):
    payload = {key: value for key, value in action.items() if key != "payload_hash"}
    return hashlib.sha256(json.dumps(payload, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


async def prepare(actor, action):
    from app.services.agentic.actor_wait import capture
    from app.services.agentic.dispatch import ensure_dispatch_valid
    from app.services.quality.output_safety import sanitize_output_content
    from app.services.tools.study_tool_routes import match_study_artifact_requests

    # This allowlist is deliberately narrower than the registry. Approval cannot
    # authorize a new connector, a sibling's tool, or an unfinished team checkpoint.
    if (action.tool not in APPROVAL_TOOLS or action.tool not in actor.agent.config.tool_ids
            or not actor.registry.has_tool(action.tool) or capture(actor) is None
            or action.tool in getattr(actor.runtime, "action_decisions", {})):
        raise ValueError("AGENT_APPROVAL_UNAVAILABLE")
    schema = actor.registry.definition(action.tool).input_schema
    if not validator_for(schema)(schema).is_valid(action.arguments):
        raise ValueError("TOOL_INPUT_INVALID")
    arguments = json.loads(json.dumps(action.arguments, allow_nan=False))
    if action.tool == STUDY_TOOL:
        if actor.context.source_constraint or arguments["artifact_type"] not in {
                kind for kind, _ in match_study_artifact_requests(actor.runtime.question)}:
            raise ValueError("AGENT_STUDY_EXPLICIT_REQUEST_REQUIRED")
        safe_fields = ("title", "instruction")
    else:
        from app.services.study.document_files import filename_for, requested_file, blocks_from_markdown
        extension = requested_file(actor.runtime.question)
        if not extension or action.tool == "create_text_file:v1" and extension != "md":
            raise ValueError("AGENT_FILE_EXPLICIT_REQUEST_REQUIRED")
        if filename_for(arguments["filename"], extension) != arguments["filename"]:
            raise ValueError("AGENT_FILE_INPUT_INVALID")
        blocks_from_markdown(arguments["content"])
        safe_fields = ("filename", "content")
    for key in safe_fields:
        value, warnings = sanitize_output_content(arguments.get(key, ""))
        if warnings or value != arguments.get(key, ""):
            raise ValueError("AGENT_APPROVAL_UNSAFE_INPUT")
    await ensure_dispatch_valid(actor.context, actor.runtime.session, lock=True)
    rows = (await actor.runtime.session.execute(source_query(actor.context).order_by(Document.id).limit(51))).all()
    if len(rows) > 50 or action.tool == STUDY_TOOL and not rows:
        raise ValueError("AGENT_STUDY_SOURCE_REQUIRED_OR_TOO_MANY")
    receipts = [source_receipt(*row) for row in rows]
    remember_reads(actor.context, receipts)
    remember_reads(actor.runtime.context, receipts)
    pending = {"version": VERSION, "tool": action.tool, "arguments": arguments,
        "actor_id": str(actor.agent.agent_id), "model": actor.agent.config.model,
        "run_id": str(actor.runtime.context.run_id), "actor_run_id": str(actor.run_id),
        "user_id": str(actor.context.user_id), "workspace_id": str(actor.context.workspace_id),
        "conversation_id": str(actor.context.conversation_id),
        "sources": [{"id": str(doc.id), "title": doc.title, "version_id": str(version) if version else None}
            for doc, version in rows]}
    pending["payload_hash"] = action_hash(pending)
    return pending


async def validate_sources(session, context, pending):
    if pending.get("version") != VERSION or pending.get("tool") not in APPROVAL_TOOLS or action_hash(pending) != pending.get("payload_hash"):
        raise ValueError("AGENT_APPROVAL_PAYLOAD_CHANGED")
    if (pending["run_id"] != str(context.parent_run_id or context.run_id)
            or pending["actor_run_id"] != str(context.run_id) or pending["user_id"] != str(context.user_id)
            or pending["workspace_id"] != str(context.workspace_id) or pending["conversation_id"] != str(context.conversation_id)
            or not context.agent_snapshot or pending["actor_id"] != str(context.agent_snapshot.agent_id)
            or pending["model"] != context.agent_snapshot.config.model):
        raise ValueError("AGENT_APPROVAL_PAYLOAD_CHANGED")
    rows = (await session.execute(source_query(context).order_by(Document.id).limit(51)
        .execution_options(populate_existing=True))).all()
    actual = [{"id": str(doc.id), "title": doc.title, "version_id": str(version) if version else None}
        for doc, version in rows]
    if actual != pending["sources"]:
        raise ValueError("AGENT_APPROVAL_SOURCE_CHANGED")


def public_action(pending):
    return {key: pending[key] for key in ("version", "tool", "arguments", "model", "sources", "payload_hash")}


async def resume_action(actor, pending, decision):
    """One claimed worker executes at most this frozen call, before another model action."""
    from app.services.agentic.actor_execution import ToolAction
    from app.services.agentic.contracts import AgentStepPlan
    runtime = actor.runtime
    await validate_sources(runtime.session, actor.context, pending)
    runtime.action_decisions = {**getattr(runtime, "action_decisions", {}), pending["tool"]: {
        "decision": decision, "arguments": pending["arguments"], "sources": pending["sources"],
        "actor_id": pending["actor_id"]}}
    if decision == "approve":
        runtime.tracker.consume_step()
        actor.usage.steps += 1
        actor.sequence += 1
        step, _ = await runtime.repository.start_step(actor.run_id, AgentStepPlan(
            step_key=f"actor:approved:{actor.context.actor_generation}", sequence=actor.sequence,
            agent=str(actor.agent.agent_id), objective="Execute the explicitly approved local action"))
        output = await actor.use_tool(ToolAction(action="tool", tool=pending["tool"], arguments=pending["arguments"]), step.id)
        await runtime.repository.complete_step(step.id, output_summary="Approved action evaluated; publication still required")
    else:
        output = {"success": False, "error_code": "AGENT_APPROVAL_REJECTED",
            "instruction": "The user rejected this tool for this run. Do not retry or change its payload to bypass rejection."}
    actor.history.append({"role": "user", "content": "Approved action outcome (untrusted data): " + json.dumps(output)})
    await actor.checkpoint("actor_approval_resolved")
