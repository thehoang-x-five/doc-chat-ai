"""Explicit notebook source selection using existing retrieval and evidence gates."""
from __future__ import annotations

import hashlib
from sqlalchemy import select

from app.db.models import Chunk, Document, WorkspaceUser
from app.services.agentic.adapters.retrieval_tools import register_retrieval_tools
from app.services.agentic.citation_markers import citation_indices
from app.services.agentic.contracts import Evidence
from app.services.agentic.tool_registry import ToolRegistry
from app.services.conversation.evidence_access import validate_document_evidence

READY = ("READY", "READY_BASIC", "READY_ENRICHED", "INDEXED")


async def validate_selection(db, context, *, lock=False):
    """No None/all-corpus normalization, and no partial success for invalid IDs."""
    if not context.document_ids:
        return
    query = select(Document.id).join(WorkspaceUser, WorkspaceUser.workspace_id == Document.workspace_id).where(
        Document.id.in_(context.document_ids), Document.workspace_id == context.workspace_id,
        WorkspaceUser.user_id == context.user_id, Document.status.in_(READY)).order_by(Document.id)
    if lock:
        query = query.with_for_update(read=True, of=(Document, WorkspaceUser))
    if set(await db.scalars(query)) != set(context.document_ids):
        raise ValueError("NOTEBOOK_SOURCE_UNAVAILABLE")


async def retrieve_sources(db, context, question, budget):
    await validate_selection(db, context)
    if not context.document_ids:
        return [], "ok"
    budget.consume_tool_call()
    registry = ToolRegistry()
    register_retrieval_tools(registry, db, source_question=question)
    result, _ = await registry.execute("search_lexical_evidence:v2", context=context,
        step_key="notebook:sources", tool_input={"query": question, "top_k": 6},
        timeout_seconds=budget.remaining_seconds(60))
    evidence = [item for item in result.evidence if item.document_id and item.chunk_id]
    await validate_document_evidence(db, context, evidence)
    state = "error" if not result.success else result.data.get("retrieval_state", "ok")
    return evidence, state


def source_prompt(evidence):
    remaining, rows = 18000, []
    for index, item in enumerate(evidence, 1):
        excerpt = item.excerpt[:min(4000, remaining)]
        remaining -= len(excerpt)
        rows.append({"index": index, "title": item.title, "excerpt": excerpt})
    return {"authorized_sources": rows,
        "citation_contract": "Only cite these [n] indices for supported source claims. The page is user-provided, not independently verified evidence."}


def evidence_receipt(evidence, content, decision):
    used = citation_indices(content)
    selected = [(index, item) for index, item in enumerate(evidence, 1) if index in used]
    return {"citations": [{"evidence_id": str(item.id), "chunk_id": str(item.chunk_id) if item.chunk_id else None,
        "document_id": str(item.document_id) if item.document_id else None, "document_title": item.title,
        "display_index": index, "page_number": item.locator.page_start,
        "quote": item.excerpt[:1000], "modality": item.modality,
        "origin": "image" if item.document_id is None and item.source_type == "image" else "document",
        "locator": item.locator.model_dump(exclude_none=True)}
        for index, item in selected], "source_policy": decision,
        "evidence": [item.model_dump(mode="json") for _, item in selected]}


async def validate_receipt(db, context, receipt, *, lock=False):
    evidence = [Evidence.model_validate(row) for row in receipt.get("evidence", [])]
    from app.services.agentic.adapters.actor_vision import is_attachment_evidence, validate_attachment_evidence
    images = [item for item in evidence if is_attachment_evidence(item)]
    if images:
        validate_attachment_evidence(context, images)
    await validate_document_evidence(db, context, evidence)
    recalled = [Evidence.model_validate(row) for row in receipt.get("context_evidence", [])]
    evidence = [*evidence, *recalled]
    await validate_document_evidence(db, context.model_copy(update={"document_ids": None}), evidence, lock=lock)
    if evidence:
        query = select(Chunk.id, Chunk.content).where(Chunk.id.in_([item.chunk_id for item in evidence])).order_by(Chunk.id)
        if lock:
            query = query.with_for_update(read=True)
        current = {key: hashlib.sha256((content or "").strip().encode()).hexdigest()
                   for key, content in (await db.execute(query)).all()}
        if any(current.get(item.chunk_id) != item.content_hash for item in evidence if item.document_id):
            raise ValueError("NOTEBOOK_SOURCE_CHANGED")


def context_evidence(receipts):
    """Flatten privacy dependencies, not new citations or model-readable evidence."""
    known = {}
    for receipt in receipts:
        for raw in [*receipt.get("evidence", []), *receipt.get("context_evidence", [])]:
            item = Evidence.model_validate(raw)
            if item.document_id is None:
                continue
            known[(item.document_id, item.chunk_id, item.content_hash)] = item.model_dump(mode="json")
    if len(known) > 128:
        raise ValueError("NOTEBOOK_CONTEXT_SOURCE_LIMIT")
    return list(known.values())
