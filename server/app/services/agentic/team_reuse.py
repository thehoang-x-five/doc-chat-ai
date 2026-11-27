"""Rehydrate committed Team sources without trusting prior replies or verdicts.

Only public, committed, chunk-backed document sources are reusable. Peer prose
and prior verification decisions never become evidence or authorization.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from types import SimpleNamespace
from uuid import UUID

from sqlalchemy import case, func, select

from app.db.models import AgentEvidence, AgentRun, Chunk, Document, Message, MessageRole, WorkflowOutbox
from app.services.agentic.adapters.actor_workspace import (
    chunk_receipt, remember_reads, source_query, source_receipt,
)
from app.services.agentic.adapters.retrieval_tools import _result_to_evidence
from app.services.agentic.chat_context import before_message, blocked_history
from app.services.agentic.citation_markers import citation_indices, strip_citation_markers
from app.services.conversation.context_service import message_digest
from app.services.conversation.evidence_access import validate_document_evidence

MAX_EXCHANGES = 3
MAX_EVIDENCE = 5
MAX_PUBLIC_CHARS = 4200
REUSE_KIND = "committed_team_source_reuse:v1"
ROOT_VERSIONS = {"independent-agents:v2", "independent-agents:v3"}


class TeamReuseError(ValueError):
    def __init__(self, reason):
        super().__init__("AGENT_TEAM_REUSE_" + reason)


@dataclass
class ReusableWork:
    work: list[dict] = field(default_factory=list)
    evidence: list = field(default_factory=list)
    reads: list = field(default_factory=list)


def _uuid(value):
    try:
        return UUID(str(value))
    except (TypeError, ValueError, AttributeError):
        raise TeamReuseError("REFERENCE_INVALID") from None


def _scope(context):
    return context.user_id, context.workspace_id, context.conversation_id


def _message_hashes(context):
    return {_uuid(row["source_id"]): row["source_hash"] for row in context.context_reads
            if row.get("kind") in {"recent", "episode"}}


def _assert_root(message, root, context, expected_hash, anchor):
    if (anchor is None or anchor.conversation_id != context.conversation_id
            or anchor.created_by != context.user_id
            or anchor.role != MessageRole.USER):
        raise TeamReuseError("ANCHOR_INVALID")
    if (message.conversation_id != context.conversation_id or message.created_by != context.user_id
            or message.role != MessageRole.ASSISTANT or blocked_history(message)
            or (message.created_at, message.id) >= (anchor.created_at, anchor.id)
            or message_digest(message) != expected_hash):
        raise TeamReuseError("MESSAGE_CHANGED")
    if (root is None or (root.user_id, root.workspace_id, root.conversation_id) != _scope(context)
            or root.response_message_id != message.id or root.status != "completed"
            or root.workflow_version not in ROOT_VERSIONS
            or (root.state_json or {}).get("parent_run_id")
            or not ((root.state_json or {}).get("execution_context") or {}).get("group_snapshot")):
        raise TeamReuseError("ROOT_SCOPE_INVALID")
    declared = (message.message_metadata or {}).get("agent_run_id")
    if declared and _uuid(declared) != root.id:
        raise TeamReuseError("ROOT_SCOPE_INVALID")


def _assert_exchange(payload, message, root, context, child):
    members = {str(member.agent_id) for member in context.group_snapshot.members}
    author = (payload.get("author") or {}).get("id")
    if payload.get("kind") != "response" or str(author) not in members:
        raise TeamReuseError("AUTHOR_NOT_CURRENT_MEMBER")
    public = (message.message_metadata or {}).get("collaboration") or []
    if not any(isinstance(row, dict) and row == payload for row in public):
        raise TeamReuseError("EXCHANGE_NOT_COMMITTED")
    state = (child.state_json or {}) if child else {}
    if (child is None or (child.user_id, child.workspace_id, child.conversation_id) != _scope(context)
            or child.id != _uuid(payload.get("actor_run_id")) or child.status != "completed"
            or state.get("parent_run_id") != str(root.id)
            or state.get("actor_id") != str(author)):
        raise TeamReuseError("ACTOR_SCOPE_INVALID")


def _cited_refs(payload):
    indices = citation_indices(payload.get("cited_content") or "")
    refs = {}
    for row in payload.get("citations") or []:
        if not isinstance(row, dict):
            raise TeamReuseError("CITATION_INVALID")
        index = row.get("display_index")
        if isinstance(index, bool) or not isinstance(index, int) or index not in indices:
            raise TeamReuseError("CITATION_INVALID")
        if index in refs and refs[index] != row:
            raise TeamReuseError("CITATION_INVALID")
        refs[index] = row
    if set(refs) != indices:
        raise TeamReuseError("CITATION_INVALID")
    return list(dict.fromkeys(_uuid(row.get("evidence_id")) for row in refs.values())), list(refs.values())


async def _public_root(session, context, source_id, source_hash, anchor, *, lock=False):
    query = select(Message).where(Message.id == source_id,
        Message.conversation_id == context.conversation_id, Message.created_by == context.user_id,
        Message.role == MessageRole.ASSISTANT)
    if anchor is not None:
        query = query.where(before_message(anchor))
    message = await session.scalar((query.with_for_update() if lock else query)
        .execution_options(populate_existing=True))
    if message is None:
        raise TeamReuseError("MESSAGE_CHANGED")
    query = select(AgentRun).where(AgentRun.response_message_id == source_id,
        AgentRun.user_id == context.user_id, AgentRun.workspace_id == context.workspace_id,
        AgentRun.conversation_id == context.conversation_id)
    root = await session.scalar((query.with_for_update() if lock else query)
        .execution_options(populate_existing=True))
    _assert_root(message, root, context, source_hash, anchor)
    return message, root


async def _exchange(session, context, message, root, exchange_id, *, lock=False):
    query = select(WorkflowOutbox).where(WorkflowOutbox.run_id == root.id,
        WorkflowOutbox.event_type == "agent_message",
        WorkflowOutbox.payload_json["id"].astext == str(exchange_id),
        WorkflowOutbox.payload_json["kind"].astext == "response")
    outbox = await session.scalar((query.with_for_update() if lock else query)
        .execution_options(populate_existing=True))
    if outbox is None or outbox.run_id != root.id or outbox.event_type != "agent_message":
        raise TeamReuseError("EXCHANGE_NOT_COMMITTED")
    payload = outbox.payload_json
    if payload.get("id") != str(exchange_id):
        raise TeamReuseError("EXCHANGE_NOT_COMMITTED")
    query = select(AgentRun).where(AgentRun.id == _uuid(payload.get("actor_run_id")),
        AgentRun.user_id == context.user_id, AgentRun.workspace_id == context.workspace_id,
        AgentRun.conversation_id == context.conversation_id)
    child = await session.scalar((query.with_for_update() if lock else query)
        .execution_options(populate_existing=True))
    _assert_exchange(payload, message, root, context, child)
    return payload


async def _hydrate(session, context, root, payload, evidence_id, source_id, source_hash, *, lock=False):
    ids, refs = _cited_refs(payload)
    if evidence_id not in ids:
        raise TeamReuseError("EVIDENCE_NOT_PUBLICLY_CITED")
    query = select(AgentEvidence).where(AgentEvidence.id == evidence_id, AgentEvidence.run_id == root.id)
    stored = await session.scalar((query.with_for_update() if lock else query)
        .execution_options(populate_existing=True))
    if stored is None or stored.id != evidence_id or stored.run_id != root.id:
        raise TeamReuseError("EVIDENCE_NOT_RECORDED")
    if stored.document_id is None or stored.chunk_id is None:
        raise TeamReuseError("CHUNK_BACKED_SOURCE_REQUIRED")
    if context.document_ids is not None and stored.document_id not in context.document_ids:
        raise TeamReuseError("DOCUMENT_SCOPE_INVALID")
    if any(_uuid(ref.get("document_id")) != stored.document_id
           or _uuid(ref.get("chunk_id")) != stored.chunk_id
           for ref in refs if _uuid(ref.get("evidence_id")) == evidence_id):
        raise TeamReuseError("CITATION_SOURCE_MISMATCH")
    await validate_document_evidence(session, context, [stored], lock=lock)
    query = source_query(context).where(Document.id == stored.document_id)
    if lock:
        query = query.with_for_update(of=Document)
    source = (await session.execute(query.execution_options(populate_existing=True))).first()
    if source is None:
        raise TeamReuseError("DOCUMENT_UNAVAILABLE")
    document, version_id = source
    query = select(Chunk).where(Chunk.id == stored.chunk_id, Chunk.document_version_id == version_id)
    chunk = await session.scalar((query.with_for_update() if lock else query)
        .execution_options(populate_existing=True))
    if (chunk is None or chunk.id != stored.chunk_id or chunk.document_version_id != version_id
            or document.id != stored.document_id or document.workspace_id != context.workspace_id):
        raise TeamReuseError("SOURCE_VERSION_CHANGED")
    current = (chunk.content or "").strip()
    digest = hashlib.sha256(current.encode("utf-8")).hexdigest()
    if (not current or digest != stored.content_hash or stored.excerpt != current):
        raise TeamReuseError("SOURCE_HASH_CHANGED")
    receipt = {"kind": REUSE_KIND, "source_message_id": str(source_id),
        "source_message_hash": source_hash, "source_root_run_id": str(root.id),
        "source_exchange_id": str(payload["id"]), "source_evidence_id": str(stored.id)}
    # The same canonical mapper as read_source_chunks; current Chunk content and
    # metadata own the excerpt/locator. The public quote and old verdict do not.
    item = _result_to_evidence(SimpleNamespace(document_id=document.id, chunk_id=chunk.id,
        document_title=document.title, content=current, source_metadata=chunk.source_metadata,
        page_start=chunk.page_start, page_end=chunk.page_end, modality=stored.modality,
        artifact_id=stored.artifact_id, provenance=[
            {"kind": "source_order_anchor", "chunk_index": chunk.chunk_index,
             "document_version_id": str(version_id)}, receipt]), context, tool_name="team_source_reuse")
    item = item.model_copy(update={"id": stored.id, "retrieval_score": 0.0, "tool_version": "v1"})
    if item.content_hash != stored.content_hash:
        raise TeamReuseError("SOURCE_HASH_CHANGED")
    return item, [source_receipt(document, version_id), chunk_receipt(chunk)]


async def load_reusable_public_work(session, context, *, anchor):
    """Optional reuse: decline stale receipts before exposing any exchange."""
    if context.group_snapshot is None:
        return ReusableWork()
    try:
        hashes = _message_hashes(context)
    except TeamReuseError:
        return ReusableWork()
    if not hashes:
        return ReusableWork()
    # Only the latest already-selected Team message, never a new history scan.
    query = select(Message.id).where(Message.id.in_(hashes),
        Message.conversation_id == context.conversation_id, Message.created_by == context.user_id,
        Message.role == MessageRole.ASSISTANT,
        case((func.jsonb_typeof(Message.message_metadata["collaboration"]) == "array",
              func.jsonb_array_length(Message.message_metadata["collaboration"])), else_=0) > 0)
    if anchor is not None:
        query = query.where(before_message(anchor))
    source_id = await session.scalar(query.order_by(Message.created_at.desc(), Message.id.desc()).limit(1))
    if source_id is None:
        return ReusableWork()
    if source_id not in hashes:
        return ReusableWork()
    try:
        message, root = await _public_root(session, context, source_id, hashes[source_id], anchor)
    except TeamReuseError:
        return ReusableWork()
    # Fetch at most three exchange IDs, then validate their complete outbox rows.
    rows = list(await session.scalars(select(WorkflowOutbox).where(WorkflowOutbox.run_id == root.id,
        WorkflowOutbox.event_type == "agent_message", WorkflowOutbox.payload_json["kind"].astext == "response")
        .order_by(WorkflowOutbox.sequence.desc()).limit(MAX_EXCHANGES)))
    result, seen, remaining = ReusableWork(), set(), MAX_PUBLIC_CHARS
    for outbox in reversed(rows):
        staged_evidence, staged_reads = [], []
        try:
            payload = await _exchange(session, context, message, root, outbox.payload_json.get("id"))
            ids, _ = _cited_refs(payload)
            if len(seen | set(ids)) > MAX_EVIDENCE:
                continue
            content = strip_citation_markers(str(payload.get("content") or ""))[:min(2000, remaining)]
            if not content:
                continue
            for evidence_id in ids:
                item, reads = await _hydrate(session, context, root, payload, evidence_id, source_id, hashes[source_id])
                if evidence_id not in seen:
                    staged_evidence.append(item)
                    staged_reads.extend(reads)
        except TeamReuseError:
            continue
        except ValueError as error:
            if str(error) not in {"AGENT_EVIDENCE_SCOPE_INVALID", "AGENT_EVIDENCE_ACCESS_CHANGED",
                                  "AGENT_EVIDENCE_SOURCE_CHANGED"}:
                raise
            continue
        # Commit only after every cited source validates, including shared IDs.
        result.evidence.extend(staged_evidence)
        result.reads.extend(staged_reads)
        seen.update(ids)
        result.work.append({"id": payload["id"], "kind": "response", "author": payload["author"],
            "content": content, "actor_run_id": payload["actor_run_id"],
            "reused_source_ids": [str(value) for value in ids]})
        remaining -= len(content)
    return result


async def seed_prior_team_work(actor, step_id):
    runtime = actor.runtime
    if runtime.team_worker or actor.ancestors:
        return
    loaded = await load_reusable_public_work(runtime.session, actor.context, anchor=runtime.anchor)
    if not loaded.work:
        return
    remember_reads(actor.context, loaded.reads)
    remember_reads(runtime.context, loaded.reads)
    if loaded.evidence:
        await runtime.add_evidence(actor, step_id, loaded.evidence)
    current = {}
    for old in loaded.evidence:
        key = (old.document_id, old.chunk_id, old.content_hash)
        current[str(old.id)] = next(index for index, item in enumerate(runtime.evidence, 1)
            if (item.document_id, item.chunk_id, item.content_hash) == key and index in actor.visible_evidence)
    runtime.prior_public_work = [{**row, "reused_source_indices": [current[value] for value in row["reused_source_ids"]]}
        for row in loaded.work]


async def validate_actor_reused_evidence(actor):
    await validate_reused_evidence(actor.runtime.session, actor.context,
        [item for index, item in enumerate(actor.runtime.evidence, 1) if index in actor.visible_evidence],
        anchor=actor.runtime.anchor)


async def validate_reused_evidence(session, context, evidence, *, anchor, lock=False):
    if context.group_snapshot is None:
        if any(p.get("kind") == REUSE_KIND for item in evidence for p in item.provenance):
            raise TeamReuseError("GROUP_REQUIRED")
        return
    hashes = _message_hashes(context)
    selected = [(item, p) for item in evidence for p in item.provenance if p.get("kind") == REUSE_KIND]
    if len(selected) > MAX_EVIDENCE:
        raise TeamReuseError("LIMIT")
    for item, receipt in selected:
        source_id = _uuid(receipt.get("source_message_id"))
        source_hash = hashes.get(source_id)
        if not source_hash or source_hash != receipt.get("source_message_hash"):
            raise TeamReuseError("MESSAGE_NOT_SELECTED")
        message, root = await _public_root(session, context, source_id, source_hash, anchor, lock=lock)
        if root.id != _uuid(receipt.get("source_root_run_id")):
            raise TeamReuseError("ROOT_SCOPE_INVALID")
        payload = await _exchange(session, context, message, root, receipt.get("source_exchange_id"), lock=lock)
        actual, _ = await _hydrate(session, context, root, payload, _uuid(receipt.get("source_evidence_id")),
            source_id, source_hash, lock=lock)
        if ((item.document_id, item.chunk_id, item.content_hash, item.excerpt, item.locator)
                != (actual.document_id, actual.chunk_id, actual.content_hash, actual.excerpt, actual.locator)):
            raise TeamReuseError("HYDRATED_EVIDENCE_CHANGED")
