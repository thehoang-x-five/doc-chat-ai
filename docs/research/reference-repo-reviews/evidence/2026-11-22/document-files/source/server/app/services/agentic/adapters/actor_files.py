"""Owner-scoped Markdown authoring; model text never selects a storage path."""
import hashlib
from uuid import uuid5

from sqlalchemy import select

from app.db.models import StudyArtifact
from app.services.agentic.contracts import ToolResult
from app.services.agentic.definitions import AgentDefinitionRepository
from app.services.agentic.tool_registry import ToolDefinition
from app.services.quality.output_safety import sanitize_output_content


def register_actor_file_tools(registry, session, parent_run_id):
    async def create(context, values):
        from app.services.agentic.dispatch import ensure_dispatch_valid
        # Hold the root fence until the artifact transaction commits.
        await ensure_dispatch_valid(context, session, lock=True)
        await AgentDefinitionRepository(session, context.user_id, context.workspace_id).access(write=True)
        filename, content = values["filename"], values["content"]
        if (not filename.endswith(".md") or any(c in filename for c in '/\\')
                or filename.startswith('.') or any(ord(c) < 32 for c in filename)
                or len(content.encode("utf-8")) > 65536):
            return ToolResult(success=False, error_code="AGENT_FILE_INPUT_INVALID")
        safe_filename, _ = sanitize_output_content(filename)
        if safe_filename != filename:
            return ToolResult(success=False, error_code="AGENT_FILE_SENSITIVE_NAME")
        content, warnings = sanitize_output_content(content)
        agent_id = context.agent_snapshot.agent_id
        digest = hashlib.sha256((filename + "\0" + content).encode()).hexdigest()
        artifact_id = uuid5(context.run_id, "file:" + digest)
        artifact = await session.get(StudyArtifact, artifact_id)
        if artifact is None:
            artifact = StudyArtifact(id=artifact_id, workspace_id=context.workspace_id, created_by=context.user_id,
                artifact_type="agent_file", title=filename[:-3], content_markdown=content, source_mode="agent_draft",
                document_ids=[], source_chunks_json=[], meta_json={"filename": filename, "draft": True,
                    "creator_agent_id": str(agent_id), "actor_run_id": str(context.run_id),
                    "parent_run_id": str(parent_run_id), "conversation_id": str(context.conversation_id),
                    "output_safety": warnings})
            session.add(artifact)
        await session.commit()
        return ToolResult(success=True, data={"artifact_id": str(artifact_id), "filename": filename,
            "download_path": f"/api/v1/study/artifacts/{artifact_id}/download", "draft": True})

    registry.register(ToolDefinition(name="create_text_file", version="v1", risk="write", timeout_seconds=20,
        input_schema={"type": "object", "additionalProperties": False, "required": ["filename", "content"],
            "properties": {"filename": {"type": "string", "minLength": 4, "maxLength": 100},
                           "content": {"type": "string", "minLength": 1, "maxLength": 65536}}},
        output_schema={"type": "object", "required": ["artifact_id", "filename", "download_path", "draft"]}, handler=create))

    async def create_document(context, values):
        from app.services.agentic.dispatch import ensure_dispatch_valid
        from app.services.study.document_file_repository import stage_document
        await ensure_dispatch_valid(context, session, lock=True)
        await AgentDefinitionRepository(session, context.user_id, context.workspace_id).access(write=True)
        content, warnings = sanitize_output_content(values['content'])
        if sanitize_output_content(values['filename'])[0] != values['filename']:
            return ToolResult(success=False, error_code='AGENT_FILE_SENSITIVE_NAME')
        try:
            result = await stage_document(session, owner=context.user_id, workspace=context.workspace_id,
                content=content, filename=values['filename'], agent_id=context.agent_snapshot.agent_id,
                actor_run_id=context.run_id, parent_run_id=parent_run_id,
                binding={'source_kind': 'actor', 'conversation_id': str(context.conversation_id)})
        except ValueError as exc:
            return ToolResult(success=False, error_code=str(exc))
        await ensure_dispatch_valid(context, session, lock=True)
        await session.commit()
        return ToolResult(success=True, data=result)

    registry.register(ToolDefinition(name='create_document_file', version='v1', risk='write', timeout_seconds=20,
        input_schema={'type': 'object', 'additionalProperties': False, 'required': ['filename', 'content'],
            'properties': {'filename': {'type': 'string', 'minLength': 4, 'maxLength': 100},
                'content': {'type': 'string', 'minLength': 1, 'maxLength': 65536}}},
        output_schema={'type': 'object', 'required': ['artifact_id', 'filename', 'download_path', 'draft']}, handler=create_document))


async def list_actor_files(session, user_id, workspace_id, conversation_id, limit=50, offset=0):
    from app.services.agentic.groups import AgentGroupRepository
    await AgentGroupRepository(session, user_id, workspace_id).read(conversation_id)
    from sqlalchemy import func
    query = select(StudyArtifact).where(StudyArtifact.workspace_id == workspace_id,
        StudyArtifact.created_by == user_id, StudyArtifact.artifact_type == "agent_file",
        StudyArtifact.meta_json["conversation_id"].astext == str(conversation_id))
    total = await session.scalar(select(func.count()).select_from(query.subquery()))
    rows = list(await session.scalars(query.order_by(StudyArtifact.created_at.desc(), StudyArtifact.id).limit(limit).offset(offset)))
    return {"total": total, "items": [{"id": str(row.id), "filename": row.meta_json["filename"],
        "creator_agent_id": row.meta_json["creator_agent_id"], "actor_run_id": row.meta_json["actor_run_id"],
        "size_bytes": len(row.content_markdown.encode("utf-8")), "created_at": row.created_at.isoformat(), "draft": True} for row in rows]}
