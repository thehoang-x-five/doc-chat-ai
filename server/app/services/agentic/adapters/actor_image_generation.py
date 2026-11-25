"""Explicit image action with durable one-operation receipts and no private prompt forwarding."""
import base64
import hashlib
import json
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy import select, text

from app.db.models import StudyArtifact
from app.services.agentic.adapters.actor_workspace import digest_state, remember_reads
from app.services.agentic.contracts import ToolResult, WorkspaceReadReceipt
from app.services.agentic.tool_registry import ToolDefinition

IMAGE_TOOL = "generate_image:v1"


def image_receipt(row):
    return WorkspaceReadReceipt(kind="image", id=row.id,
        digest=digest_state(row.artifact_type, row.created_by, row.workspace_id, row.meta_json))


def image_query(context):
    return select(StudyArtifact).where(StudyArtifact.artifact_type == "agent_image",
        StudyArtifact.created_by == context.user_id, StudyArtifact.workspace_id == context.workspace_id,
        StudyArtifact.meta_json["conversation_id"].astext == str(context.conversation_id),
        StudyArtifact.meta_json["status"].astext == "completed")


def raster_url(value):
    from app.core.config import settings
    from app.schemas.chat import _validate_chat_image
    if not isinstance(value, str) or len(value) > int(settings.CHAT_MAX_IMAGE_BYTES) * 4 // 3 + 200:
        raise ValueError("Invalid image result size")
    if value.startswith("data:"):
        mime = value[5:].split(";", 1)[0]
        _validate_chat_image(value, mime)
        return value
    data = base64.b64decode(value, validate=True)
    mime = "image/png" if data.startswith(b"\x89PNG\r\n\x1a\n") else "image/jpeg" if data.startswith(b"\xff\xd8\xff") else (
        "image/gif" if data.startswith((b"GIF87a", b"GIF89a")) else "image/webp")
    _validate_chat_image(value, mime)
    return f"data:{mime};base64,{value}"


def register_actor_image_tool(registry, actor):
    async def generate(context, _values):
        from app.services.agentic.dispatch import ensure_dispatch_valid
        from app.services.agentic.definitions import AgentDefinitionRepository
        from app.services.conversation.turn_runtime import TurnRuntime, TurnScope
        from app.services.generation.image_generation_service import get_image_generation_service
        runtime = actor.runtime
        if (not runtime.image_generation_mode or context.source_constraint or actor.ancestors
                or context.web_research_id):
            return ToolResult(success=False, error_code="AGENT_IMAGE_EXPLICIT_ACTION_REQUIRED")
        if len(runtime.question) > 2000:
            return ToolResult(success=False, error_code="AGENT_IMAGE_PROMPT_TOO_LONG")
        await ensure_dispatch_valid(context, runtime.session, lock=True)
        await AgentDefinitionRepository(runtime.session, context.user_id, context.workspace_id).access(write=True)
        identity = context.request_idempotency_key or str(context.request_message_id or runtime.context.run_id)
        identifier = uuid5(NAMESPACE_URL, f"agent-image:{context.user_id}:{context.workspace_id}:{context.conversation_id}:{identity}")
        fingerprint = hashlib.sha256(json.dumps({"prompt": runtime.question, "model": runtime.image_model,
            "reference_hash": context.attachment_hash, "actor": str(actor.agent.agent_id),
            "documents": sorted(str(doc) for doc in context.document_ids) if context.document_ids is not None else None},
            sort_keys=True).encode()).hexdigest()
        await runtime.session.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"),
            {"key": "agent-image:" + str(identifier)})
        row = await runtime.session.scalar(select(StudyArtifact).where(StudyArtifact.id == identifier).with_for_update()
            .execution_options(populate_existing=True))
        cached = row is not None
        if row is not None:
            meta = row.meta_json or {}
            if (row.created_by != context.user_id or row.workspace_id != context.workspace_id
                    or row.artifact_type != "agent_image" or meta.get("fingerprint") != fingerprint):
                return ToolResult(success=False, error_code="AGENT_IMAGE_IDEMPOTENCY_CONFLICT")
            if meta.get("status") != "completed":
                return ToolResult(success=False, error_code="AGENT_IMAGE_OPERATION_NOT_REPLAYABLE")
        else:
            row = StudyArtifact(id=identifier, workspace_id=context.workspace_id, created_by=context.user_id,
                artifact_type="agent_image", title="Agent image", content_markdown="", source_mode="agent_generated_image",
                document_ids=[], source_chunks_json=[], meta_json={"status": "started", "fingerprint": fingerprint,
                    "conversation_id": str(context.conversation_id), "parent_run_id": str(runtime.context.run_id),
                    "creator_agent_id": str(actor.agent.agent_id), "actor_run_id": str(actor.run_id)})
            runtime.session.add(row)
            await runtime.session.commit()
            executor = TurnRuntime(TurnScope(user_id=context.user_id, workspace_id=context.workspace_id,
                conversation_id=context.conversation_id, actor_id=actor.agent.agent_id,
                surface="group" if runtime.group else "agent"),
                validate=lambda: ensure_dispatch_valid(context, runtime.session))
            try:
                output = await executor.invoke(lambda: get_image_generation_service().generate(prompt=runtime.question,
                    num_images=1, aspect_ratio="1:1", model=runtime.image_model,
                    reference_image_data=runtime.attached_image_data), timeout_seconds=runtime.tracker.remaining_seconds(90))
                if not output.success or len(output.images) != 1:
                    raise ValueError("Provider did not return one image")
                images = [raster_url(output.images[0])]
                await ensure_dispatch_valid(context, runtime.session, lock=True)
                row = await runtime.session.scalar(select(StudyArtifact).where(StudyArtifact.id == identifier)
                    .with_for_update().execution_options(populate_existing=True))
                row.meta_json = {**row.meta_json, "status": "completed", "images": images,
                    "model": output.model, "provider": output.provider,
                    "billing_reported": False, "input_basis": "user_prompt_and_optional_reference",
                    "private_context_forwarded": False}
                await runtime.session.commit()
            except BaseException:
                # A provider may have charged even on interruption. Never retry
                # a started receipt automatically or publish its uncertain result.
                await runtime.session.rollback()
                raise
        remember_reads(context, [image_receipt(row)])
        runtime.generated_images = [raster_url(value) for value in row.meta_json["images"]]
        runtime.image_generation = {"artifact_id": str(row.id), "cached": cached,
            "model": row.meta_json["model"], "provider": row.meta_json["provider"],
            "billing_reported": False, "image_operations": 0 if cached else 1,
            "input_basis": row.meta_json["input_basis"], "private_context_forwarded": False}
        actor.provider, actor.model = row.meta_json["provider"], row.meta_json["model"]
        actor.models["image_generation"] = actor.model
        runtime.models[f"{actor.run_id}:image_generation"] = actor.model
        return ToolResult(success=True, data=runtime.image_generation)

    registry.register(ToolDefinition(name="generate_image", version="v1", risk="expensive", timeout_seconds=90,
        input_schema={"type": "object", "additionalProperties": False},
        output_schema={"type": "object", "required": ["artifact_id", "model", "provider", "cached"]}, handler=generate))
