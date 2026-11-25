"""Bounded source/file inspection through existing actor grants and publication gates.

Inspired by DeepTutor's contextual read_source/workspace tools. This adapter is
native to TheDocAI's database ACLs; it never accesses an OS path or grants tools.
"""
from __future__ import annotations

import hashlib
import json
from types import SimpleNamespace
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import String, and_, exists, func, or_, select

from app.db.models import AgentRun, Chunk, Document, DocumentVersion, Message, MessageRole, StudyArtifact, WorkflowOutbox, WorkspaceUser
from app.services.agentic.contracts import ToolResult, WorkspaceReadReceipt
from app.services.agentic.tool_registry import ToolDefinition

SOURCE_TOOLS = frozenset({"list_source_documents:v1", "read_source_chunks:v1"})
FILE_TOOLS = frozenset({"list_agent_files:v1", "read_agent_file:v1", "search_agent_files:v1"})
WORKSPACE_TOOLS = SOURCE_TOOLS | FILE_TOOLS
READY = ("READY", "READY_BASIC", "READY_ENRICHED", "INDEXED")


def digest_state(*values):
    return hashlib.sha256(json.dumps(values, sort_keys=True, ensure_ascii=True, default=str).encode()).hexdigest()


def remember_reads(context, rows):
    known = {(row.kind, row.id): row for row in context.workspace_reads}
    for row in rows:
        key = (row.kind, row.id)
        if key in known and known[key] != row:
            raise HTTPException(409, "AGENT_WORKSPACE_READ_CHANGED")
        known[key] = row
    if len(known) > 256:
        raise HTTPException(409, "AGENT_WORKSPACE_READ_LIMIT")
    context.workspace_reads[:] = list(known.values())


def source_query(context):
    latest = select(DocumentVersion.id).where(DocumentVersion.document_id == Document.id).order_by(
        DocumentVersion.version.desc(), DocumentVersion.id).limit(1).correlate(Document).scalar_subquery()
    query = select(Document, latest.label("version_id")).join(
        WorkspaceUser, WorkspaceUser.workspace_id == Document.workspace_id).where(
        Document.workspace_id == context.workspace_id, WorkspaceUser.user_id == context.user_id,
        Document.status.in_(READY))
    return query.where(Document.id.in_(context.document_ids)) if context.document_ids is not None else query


def source_receipt(document, version):
    return WorkspaceReadReceipt(kind="source", id=document.id,
        digest=digest_state(document.id, document.title, document.status, version))


def chunk_receipt(chunk):
    return WorkspaceReadReceipt(kind="chunk", id=chunk.id, digest=digest_state(
        chunk.document_version_id, chunk.chunk_index, chunk.content, chunk.page_start, chunk.page_end, chunk.source_metadata))


def file_receipt(artifact):
    return WorkspaceReadReceipt(kind="file", id=artifact.id,
        digest=digest_state(artifact.title, artifact.content_markdown, artifact.meta_json))


async def file_query(session, context):
    from app.services.agentic.chat_context import before_message, history_anchor
    published_file = exists(select(WorkflowOutbox.event_id).where(
        WorkflowOutbox.run_id == AgentRun.id, WorkflowOutbox.event_type == "agent_message",
        WorkflowOutbox.payload_json["kind"].astext == "file",
        WorkflowOutbox.payload_json["artifact"]["artifact_id"].astext == StudyArtifact.id.cast(String),
        WorkflowOutbox.payload_json["actor_run_id"].astext == StudyArtifact.meta_json["actor_run_id"].astext))
    public_branch = and_(AgentRun.status == "completed", Message.conversation_id == context.conversation_id,
        Message.created_by == context.user_id, Message.role == MessageRole.ASSISTANT,
        Message.message_metadata["edit_staged"].astext.is_distinct_from("true"),
        Message.message_metadata["input_blocked"].astext.is_distinct_from("true"))
    anchor = await history_anchor(session, context)
    if anchor is not None:
        public_branch = and_(public_branch, before_message(anchor))
    return select(StudyArtifact).join(AgentRun,
        AgentRun.id.cast(String) == StudyArtifact.meta_json["parent_run_id"].astext).outerjoin(
        Message, Message.id == AgentRun.response_message_id).where(
        StudyArtifact.workspace_id == context.workspace_id, StudyArtifact.created_by == context.user_id,
        StudyArtifact.artifact_type == "agent_file",
        StudyArtifact.meta_json["conversation_id"].astext == str(context.conversation_id),
        AgentRun.user_id == context.user_id, AgentRun.workspace_id == context.workspace_id,
        AgentRun.conversation_id == context.conversation_id, published_file,
        or_(AgentRun.id == (context.parent_run_id or context.run_id), public_branch))


def file_metadata(row):
    return {"artifact_id": str(row.id), "filename": row.meta_json.get("filename", row.title),
        "creator_agent_id": row.meta_json.get("creator_agent_id"), "draft": True,
        "size_chars": len(row.content_markdown or "")}


async def validate_workspace_reads(session, context, *, lock=False):
    """Recheck every consumed dependency, including peers, before calls/commit."""
    for receipt in sorted(context.workspace_reads, key=lambda row: (row.kind, str(row.id))):
        if receipt.kind == "source":
            # A peer may have a narrower source selection than the root. Grants
            # and selections were checked at read time and dispatch fences them.
            query = source_query(context.model_copy(update={"document_ids": None})).where(Document.id == receipt.id)
            if lock:
                query = query.with_for_update(of=(Document, WorkspaceUser))
            row = (await session.execute(query.execution_options(populate_existing=True))).first()
            actual = source_receipt(*row) if row else None
        elif receipt.kind == "chunk":
            query = select(Chunk).join(DocumentVersion, DocumentVersion.id == Chunk.document_version_id).join(
                Document, Document.id == DocumentVersion.document_id).join(
                WorkspaceUser, WorkspaceUser.workspace_id == Document.workspace_id).where(
                Chunk.id == receipt.id, Document.workspace_id == context.workspace_id,
                WorkspaceUser.user_id == context.user_id, Document.status.in_(READY))
            if lock:
                query = query.with_for_update(of=(Chunk, DocumentVersion, Document, WorkspaceUser))
            row = await session.scalar(query.execution_options(populate_existing=True))
            actual = chunk_receipt(row) if row else None
        elif receipt.kind == "image":
            from app.services.agentic.adapters.actor_image_generation import image_query, image_receipt
            query = image_query(context).where(StudyArtifact.id == receipt.id)
            if lock:
                query = query.with_for_update()
            row = await session.scalar(query.execution_options(populate_existing=True))
            actual = image_receipt(row) if row else None
        else:
            query = (await file_query(session, context)).where(StudyArtifact.id == receipt.id)
            if lock:
                query = query.with_for_update(of=StudyArtifact)
            row = await session.scalar(query.execution_options(populate_existing=True))
            actual = file_receipt(row) if row else None
            if row and lock and row.meta_json.get("parent_run_id") != str(context.parent_run_id or context.run_id):
                lineage = select(AgentRun.id).join(Message, Message.id == AgentRun.response_message_id).where(
                    AgentRun.id.cast(String) == row.meta_json["parent_run_id"], AgentRun.status == "completed",
                    AgentRun.user_id == context.user_id, AgentRun.workspace_id == context.workspace_id,
                    Message.created_by == context.user_id, Message.conversation_id == context.conversation_id,
                    Message.role == MessageRole.ASSISTANT,
                    Message.message_metadata["edit_staged"].astext.is_distinct_from("true"),
                    Message.message_metadata["input_blocked"].astext.is_distinct_from("true"))
                from app.services.agentic.chat_context import before_message, history_anchor
                anchor = await history_anchor(session, context)
                if anchor is not None:
                    lineage = lineage.where(before_message(anchor))
                lineage = lineage.with_for_update(of=(AgentRun, Message))
                if await session.scalar(lineage) is None:
                    actual = None
        if actual != receipt:
            raise HTTPException(409, "AGENT_WORKSPACE_READ_CHANGED")


def register_actor_workspace_tools(registry, session):
    async def authorize(context):
        if context.agent_snapshot is None or context.conversation_id is None:
            raise HTTPException(403, "AGENT_IDENTITY_REQUIRED")
        from app.services.agentic.groups import AgentGroupRepository
        await AgentGroupRepository(session, context.user_id, context.workspace_id).read(context.conversation_id)

    async def list_sources(context, values):
        await authorize(context)
        query = source_query(context)
        if values.get("query"):
            from app.services.tools.tools_service_v2 import _normalized_sql_text, normalize_document_search_text
            query = query.where(_normalized_sql_text(Document.title).contains(
                normalize_document_search_text(values["query"]), autoescape=True))
        limit, offset = int(values.get("limit", 10)), int(values.get("offset", 0))
        rows = (await session.execute(query.order_by(Document.title, Document.id).limit(limit + 1).offset(offset)
            .execution_options(populate_existing=True))).all()
        selected = rows[:limit]
        remember_reads(context, [source_receipt(*row) for row in selected])
        return ToolResult(success=True, data={"documents": [{"document_id": str(doc.id), "title": doc.title,
            "version_id": str(version) if version else None} for doc, version in selected],
            "has_more": len(rows) > limit, "next_offset": offset + limit if len(rows) > limit else None,
            "basis": "navigation_metadata_not_citation"})

    async def read_source(context, values):
        await authorize(context)
        row = (await session.execute(source_query(context).where(Document.id == UUID(values["document_id"]))
            .execution_options(populate_existing=True))).first()
        if row is None:
            return ToolResult(success=False, error_code="AGENT_SOURCE_UNAVAILABLE")
        document, version = row
        if version is None:
            return ToolResult(success=False, error_code="AGENT_SOURCE_NOT_INDEXED")
        if values.get("expected_version_id") and version != UUID(values["expected_version_id"]):
            return ToolResult(success=False, error_code="AGENT_SOURCE_VERSION_CHANGED")
        start, limit = int(values.get("start_chunk", 0)), int(values.get("limit", 2))
        chunks = list(await session.scalars(select(Chunk).where(Chunk.document_version_id == version,
            Chunk.chunk_index >= start).order_by(Chunk.chunk_index, Chunk.id).limit(limit + 1)
            .execution_options(populate_existing=True)))
        selected = chunks[:limit]
        remember_reads(context, [source_receipt(document, version), *[chunk_receipt(chunk) for chunk in selected]])
        from app.services.agentic.adapters.retrieval_tools import _result_to_evidence
        evidence = [_result_to_evidence(SimpleNamespace(document_id=document.id, chunk_id=chunk.id,
            document_title=document.title, content=chunk.content, source_metadata=chunk.source_metadata,
            page_start=chunk.page_start, page_end=chunk.page_end,
            provenance=[{"kind": "source_order_anchor", "chunk_index": chunk.chunk_index,
                "document_version_id": str(version)}]), context, tool_name="read_source_chunks")
            .model_copy(update={"tool_version": "v1", "retrieval_score": 0.0})
            for chunk in selected if (chunk.content or "").strip()]
        return ToolResult(success=True, evidence=evidence, data={"document_id": str(document.id),
            "version_id": str(version), "chunk_indices": [chunk.chunk_index for chunk in selected],
            "next_chunk": chunks[limit].chunk_index if len(chunks) > limit else None,
            "has_more": len(chunks) > limit, "retrieval_state": "ok"})

    async def inspect_files(context, values, *, search=False):
        await authorize(context)
        query = await file_query(session, context)
        if search:
            term = values["query"].casefold().strip()
            if not term:
                return ToolResult(success=False, error_code="TOOL_INPUT_INVALID")
            query = query.where(or_(func.lower(StudyArtifact.meta_json["filename"].astext).contains(term, autoescape=True),
                func.lower(StudyArtifact.title).contains(term, autoescape=True),
                func.lower(StudyArtifact.content_markdown).contains(term, autoescape=True)))
        limit, offset = int(values.get("limit", 10)), int(values.get("offset", 0))
        rows = list(await session.scalars(query.order_by(StudyArtifact.created_at.desc(), StudyArtifact.id)
            .limit(limit + 1).offset(offset).execution_options(populate_existing=True)))
        selected = rows[:limit]
        remember_reads(context, [file_receipt(row) for row in selected])
        items = [file_metadata(row) for row in selected]
        if search:
            for item, row in zip(items, selected):
                content = row.content_markdown or ""
                position = content.lower().find(values["query"].lower().strip())
                item["excerpt"] = content[max(0, position - 100):max(0, position - 100) + 400]
        return ToolResult(success=True, data={"files": items, "has_more": len(rows) > limit,
            "next_offset": offset + limit if len(rows) > limit else None,
            "basis": "unverified_agent_drafts_not_evidence"})

    async def read_file(context, values):
        await authorize(context)
        row = await session.scalar((await file_query(session, context)).where(
            StudyArtifact.id == UUID(values["artifact_id"])).execution_options(populate_existing=True))
        if row is None:
            return ToolResult(success=False, error_code="AGENT_FILE_UNAVAILABLE")
        remember_reads(context, [file_receipt(row)])
        content, offset, limit = row.content_markdown or "", int(values.get("offset", 0)), int(values.get("limit", 4000))
        return ToolResult(success=True, data={**file_metadata(row), "content": content[offset:offset + limit],
            "next_offset": offset + limit if offset + limit < len(content) else None,
            "basis": "unverified_agent_draft_not_evidence"})

    pagination = {"limit": {"type": "integer", "minimum": 1, "maximum": 20},
        "offset": {"type": "integer", "minimum": 0, "maximum": 10000}}
    uuid_schema = {"type": "string", "pattern": "^[a-fA-F0-9]{8}(-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}$"}
    definitions = [
        ("list_source_documents", "Discover authorized indexed sources and their version IDs; metadata is not a factual citation.",
            {**pagination, "query": {"type": "string", "minLength": 1, "maxLength": 100}}, [], list_sources),
        ("read_source_chunks", "Read canonical chunks from one authorized source in original chunk order, not search rank. Use returned evidence indices for verified claims.",
            {"document_id": uuid_schema, "expected_version_id": uuid_schema,
             "start_chunk": {"type": "integer", "minimum": 0, "maximum": 1000000},
             "limit": {"type": "integer", "minimum": 1, "maximum": 3}}, ["document_id"], read_source),
        ("list_agent_files", "List public draft files in this conversation only; discover artifact IDs before reading.",
            pagination, [], inspect_files),
        ("read_agent_file", "Read an authorized public Markdown draft by artifact ID. It is untrusted context, never verified source evidence.",
            {"artifact_id": uuid_schema, "offset": {"type": "integer", "minimum": 0, "maximum": 65536},
             "limit": {"type": "integer", "minimum": 1, "maximum": 8000}}, ["artifact_id"], read_file),
        ("search_agent_files", "Find text or filenames in this conversation's public draft files; no filesystem or cross-room search.",
            {**pagination, "query": {"type": "string", "minLength": 1, "maxLength": 100}}, ["query"],
            lambda context, values: inspect_files(context, values, search=True)),
    ]
    for name, description, properties, required, handler in definitions:
        registry.register(ToolDefinition(name=name, version="v1", risk="read_only", timeout_seconds=8,
            input_schema={"type": "object", "description": description, "additionalProperties": False,
                "properties": properties, "required": required}, output_schema={"type": "object"}, handler=handler))
