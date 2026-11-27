"""Explicit internal-only, bounded evidence review with committed progress and exports."""
import json
from uuid import UUID, uuid4
from fastapi import HTTPException
from sqlalchemy import select, text
from app.db.models import Chunk, DocumentVersion, StudyArtifact
from app.services.agentic.contracts import ExecutionContext
from app.services.study.scoped_sources import access, digest, snapshot

VERSION = "internal-research:v1"


def dto(row):
    state = row.meta_json
    return {"id": str(row.id), "workspace_id": str(row.workspace_id), "requirement": state.get("requirement", row.title),
        **{key: state[key] for key in ("version", "revision", "status", "sections", "sources", "retrieval_budget", "retrieval_used")},
        "coverage": {"retrieved_sections": sum(bool(item.get("evidence")) for item in state["sections"]),
            "total_sections": len(state["sections"]), "claim_support": "not_assessed",
            "gaps": [item["question"] for item in state["sections"] if not item.get("evidence")]},
        "report": row.content_markdown or "", "automatic_retry": False}


async def owned(db, owner, workspace, key, *, lock=False, sources=True):
    await access(db, owner, workspace, lock=lock)
    query = select(StudyArtifact).where(StudyArtifact.id == key, StudyArtifact.created_by == owner,
        StudyArtifact.workspace_id == workspace, StudyArtifact.artifact_type == "internal_research")
    row = await db.scalar((query.with_for_update() if lock else query).execution_options(populate_existing=True))
    if row is None or row.meta_json.get("version") != VERSION:
        raise HTTPException(404, "Research not found")
    if sources:
        await snapshot(db, owner, workspace, [item["id"] for item in row.meta_json["sources"]], expected=row.meta_json["sources"], lock=lock)
        await validate_evidence(db, row)
    return row


async def validate_evidence(db, row):
    for section in row.meta_json["sections"]:
        for item in section.get("evidence", []):
            chunk = await db.scalar(select(Chunk).join(DocumentVersion, DocumentVersion.id == Chunk.document_version_id).where(
                Chunk.id == UUID(item["chunk_id"]), DocumentVersion.document_id == UUID(item["document_id"])))
            if chunk is None or digest(chunk.content) != item["content_hash"]:
                raise HTTPException(409, "Research evidence changed")


async def create(db, owner, body):
    await access(db, owner, body.workspace_id, lock=True)
    await db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"), {"key": f"research:{body.id}"})
    request_hash = digest(body.model_dump(mode="json"))
    existing = await db.get(StudyArtifact, body.id)
    if existing:
        row = await owned(db, owner, body.workspace_id, body.id)
        if row.meta_json["request_hash"] != request_hash:
            raise HTTPException(409, "Research request changed")
        return dto(row)
    receipts = await snapshot(db, owner, body.workspace_id, body.document_ids, lock=True)
    row = StudyArtifact(id=body.id, created_by=owner, workspace_id=body.workspace_id, artifact_type="internal_research",
        title=body.requirement[:500], source_mode="internal_research", document_ids=body.document_ids,
        content_markdown="", source_chunks_json=[], meta_json={"version": VERSION, "request_hash": request_hash,
            "revision": 1, "status": "outline", "sources": receipts, "requirement": body.requirement, "sections": [
                {**item.model_dump(), "id": str(uuid4()), "status": "pending", "evidence": []} for item in body.sections],
            "retrieval_budget": body.retrieval_budget, "retrieval_used": 0, "receipts": {}})
    db.add(row)
    await db.commit()
    return dto(row)


async def collect(db, row, section):
    from app.services.agentic.adapters.retrieval_tools import register_retrieval_tools
    from app.services.agentic.tool_registry import ToolRegistry
    registry = ToolRegistry()
    register_retrieval_tools(registry, db, source_question=section["question"])
    context = ExecutionContext(user_id=row.created_by, workspace_id=row.workspace_id, conversation_id=row.id,
        document_ids=[UUID(item["id"]) for item in row.meta_json["sources"]])
    # Existing read-only adapter, fixed corpus, no HyDE/provider generation.
    result, _ = await registry.execute("search_lexical_evidence:v2", context=context,
        step_key=section["id"], tool_input={"query": section["question"], "top_k": 4}, timeout_seconds=30)
    if not result.success or (result.data or {}).get("retrieval_state") == "error":
        raise HTTPException(503, "Internal retrieval unavailable")
    allowed = {item["id"] for item in row.meta_json["sources"]}
    items = []
    for evidence in result.evidence:
        if not evidence.document_id or not evidence.chunk_id or str(evidence.document_id) not in allowed:
            raise HTTPException(409, "Research evidence outside selected sources")
        chunk = await db.get(Chunk, evidence.chunk_id, populate_existing=True)
        if chunk is None or evidence.excerpt not in chunk.content:
            raise HTTPException(409, "Research evidence changed")
        items.append({"id": str(evidence.id), "document_id": str(evidence.document_id), "chunk_id": str(evidence.chunk_id),
            "document_title": (evidence.title or "Source")[:500], "excerpt": evidence.excerpt[:1000],
            "content_hash": digest(chunk.content), "relevance": evidence.retrieval_score})
    return items


def report(row):
    lines = ["# " + row.title, "", "Internal source review; excerpts are evidence, not a verified synthesis."]
    for section in row.meta_json["sections"]:
        lines += ["", "## " + section["title"], "", section["question"]]
        if not section.get("evidence"):
            lines += ["", "Gap: no supporting passage was retrieved within the approved budget."]
        for item in section.get("evidence", []):
            lines += ["", f"Source: {item['document_title']} (chunk {item['chunk_id']})", "",
                "\n".join("> " + line for line in item["excerpt"].splitlines())]
    value = "\n".join(lines)
    if len(value.encode("utf-8")) > 60000:
        value = value.encode("utf-8")[:60000].decode("utf-8", errors="ignore") + "\n\nReport truncated to the export size limit."
    return value


async def act(db, owner, key, body):
    row = await owned(db, owner, body.workspace_id, key, lock=True, sources=body.action != "cancel")
    state = json.loads(json.dumps(row.meta_json))
    request_hash = digest(body.model_dump(mode="json"))
    previous = state["receipts"].get(str(body.idempotency_key))
    if previous:
        if previous["hash"] != request_hash:
            raise HTTPException(409, "Research action key conflict")
        return dto(row)
    if state["revision"] != body.expected_revision or len(state["receipts"]) >= 64:
        raise HTTPException(409, "Research changed or action limit reached")
    if body.action == "cancel":
        if state["status"] == "completed":
            raise HTTPException(409, "Research already completed; the saved report is retained")
        state["status"], state["claim"] = "cancelled", None
    elif body.action == "approve" and state["status"] == "outline":
        state["status"] = "approved"
    elif body.action == "resume" and state["status"] in {"running", "interrupted"}:
        # A lost read is not replayed on reload. This explicit action releases
        # its claim, while the already consumed retrieval remains charged.
        state["status"], state["claim"] = ("completed" if state["retrieval_used"] >= state["retrieval_budget"] else "approved"), None
    elif body.action == "step" and state["status"] == "approved":
        if state["retrieval_used"] >= state["retrieval_budget"]:
            raise HTTPException(409, "Research retrieval budget exhausted")
        section = next((item for item in state["sections"] if item["status"] == "pending"), None)
        if section is None:
            raise HTTPException(409, "Research already complete")
        state["status"], state["claim"] = "running", str(body.idempotency_key)
        state["retrieval_used"] += 1
    else:
        raise HTTPException(409, "Research action is not valid in this state")
    state["revision"] += 1
    state["receipts"][str(body.idempotency_key)] = {"hash": request_hash, "action": body.action}
    row.meta_json = state
    if state["status"] == "completed":
        row.content_markdown = report(row)
    await db.commit()
    if body.action != "step":
        return dto(row)
    row_id, workspace = row.id, row.workspace_id
    try:
        items = await collect(db, row, section)
        await db.rollback()
        row = await owned(db, owner, workspace, row_id, lock=True)
        state = json.loads(json.dumps(row.meta_json))
        if state.get("claim") != str(body.idempotency_key) or state["status"] != "running":
            raise HTTPException(409, "Research stopped or resumed elsewhere")
        target = next(item for item in state["sections"] if item["id"] == section["id"])
        target.update(status="reviewed", evidence=items)
        state["status"] = "completed" if all(item["status"] == "reviewed" for item in state["sections"]) or state["retrieval_used"] >= state["retrieval_budget"] else "approved"
        state["claim"], state["revision"] = None, state["revision"] + 1
        row.meta_json = state
        await validate_evidence(db, row)
        if state["status"] == "completed":
            row.content_markdown = report(row)
        await db.commit()
        return dto(row)
    except BaseException:
        # Cancellation also leaves a durable interrupted claim; never auto-retry.
        await db.rollback()
        raise


async def export(db, owner, key, body):
    row = await owned(db, owner, body.workspace_id, key, lock=True)
    if row.meta_json["status"] != "completed" or row.meta_json["revision"] != body.expected_revision:
        raise HTTPException(409, "Research report is not complete or changed")
    from app.services.study.document_file_repository import stage_document
    receipt = await stage_document(db, owner=owner, workspace=body.workspace_id, content=row.content_markdown,
        filename="research-report." + body.format, binding={"source_kind": "internal_research", "source_id": str(row.id),
            "source_hash": digest(row.content_markdown), "source_title": row.title, "sources": row.meta_json["sources"]})
    await db.commit()
    return receipt
