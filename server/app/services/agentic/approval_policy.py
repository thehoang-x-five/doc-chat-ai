"""Bind Study approval to one immutable action; grants never replace consent."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import secrets

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select

from app.core.config import settings
from app.db.models import AgentEvidence, Chunk, DocumentVersion
from app.services.agentic.contracts import ExecutionContext
from app.services.conversation.evidence_access import validate_document_evidence

APPROVAL_CONTRACT = "action-approval:v1"


async def _evidence(db, run, *, validate=False):
    rows = list(await db.scalars(select(AgentEvidence).where(AgentEvidence.run_id == run.id).order_by(AgentEvidence.id)))
    if validate:
        await validate_document_evidence(db, ExecutionContext(user_id=run.user_id,
            workspace_id=run.workspace_id), rows, lock=True)
    ids = {row.chunk_id for row in rows if row.document_id and row.chunk_id}
    query = select(Chunk.id, Chunk.content).where(Chunk.id.in_(ids)).order_by(Chunk.id)
    if validate:
        query = query.with_for_update()
    hashes = {key: hashlib.sha256((content or "").strip().encode()).hexdigest() for key, content in (await db.execute(query)).all()}
    if validate and any(hashes.get(row.chunk_id) != row.content_hash for row in rows if row.document_id and row.chunk_id):
        raise ValueError("APPROVAL_SOURCE_CHANGED")
    documents = {row.document_id for row in rows if row.document_id}
    versions = (await db.execute(select(DocumentVersion.document_id, DocumentVersion.id).where(
        DocumentVersion.document_id.in_(documents)).order_by(DocumentVersion.document_id, DocumentVersion.id))).all()
    return {"evidence": [{"id": str(row.id), "document": str(row.document_id), "chunk": str(row.chunk_id),
        "content_hash": row.content_hash} for row in rows],
        "versions": [[str(doc), str(version)] for doc, version in versions],
        "chunks": {str(key): value for key, value in hashes.items()}}


async def _payload_hash(db, run, approval, recommendation, *, validate=False):
    payload = {"contract": APPROVAL_CONTRACT, "run": run.id, "owner": run.user_id,
        "workspace": run.workspace_id, "room": run.conversation_id,
        "request": run.request_message_id, "workflow": run.workflow_version,
        "approval": approval.id, "decision": approval.decision_id, "title": approval.requested_action,
        "model": (run.provenance_json or {}).get("model_requested"),
        "recommendation": {key: getattr(recommendation, key) for key in (
            "id", "user_id", "workspace_id", "action_type", "title", "rationale_summary",
            "estimated_minutes", "difficulty", "evidence_ids")},
        "sources": await _evidence(db, run, validate=validate)}
    raw = json.dumps(jsonable_encoder(payload), sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


async def bind_study_approval(db, run, approval, recommendation):
    if recommendation.user_id != run.user_id or recommendation.workspace_id != run.workspace_id:
        raise ValueError("APPROVAL_SCOPE_MISMATCH")
    bindings = dict((run.state_json or {}).get("approval_bindings") or {})
    current_hash = await _payload_hash(db, run, approval, recommendation, validate=True)
    existing = bindings.get(str(approval.id))
    if existing is not None:
        if (isinstance(existing, dict) and existing.get("schema_version") == APPROVAL_CONTRACT
                and existing.get("payload_hash") == current_hash):
            return existing
        raise ValueError("APPROVAL_BINDING_IMMUTABLE")
    if approval.status != "pending":
        raise ValueError("APPROVAL_ALREADY_RESOLVED")
    now = datetime.now(timezone.utc)
    binding = {"schema_version": APPROVAL_CONTRACT,
        "payload_hash": current_hash,
        "expires_at": (now + timedelta(seconds=settings.AGENTIC_APPROVAL_TTL_SECONDS)).isoformat()}
    bindings[str(approval.id)] = binding
    run.state_json = {**(run.state_json or {}), "approval_bindings": bindings}
    return binding


async def verify_study_approval(db, run, approval, recommendation):
    binding = ((run.state_json or {}).get("approval_bindings") or {}).get(str(approval.id))
    if not isinstance(binding, dict) or binding.get("schema_version") != APPROVAL_CONTRACT or recommendation is None:
        raise HTTPException(409, "APPROVAL_REVIEW_REQUIRED")
    try:
        expiry = datetime.fromisoformat(binding["expires_at"])
        if expiry.tzinfo is None or expiry <= datetime.now(timezone.utc):
            raise ValueError("expired")
    except (KeyError, TypeError, ValueError):
        raise HTTPException(409, "APPROVAL_EXPIRED") from None
    if recommendation.user_id != run.user_id or recommendation.workspace_id != run.workspace_id:
        raise HTTPException(409, "APPROVAL_SCOPE_CHANGED")
    try:
        current = await _payload_hash(db, run, approval, recommendation, validate=True)
    except ValueError:
        raise HTTPException(409, "APPROVAL_SOURCE_CHANGED") from None
    expected = binding.get("payload_hash")
    if not isinstance(expected, str) or not secrets.compare_digest(current, expected):
        raise HTTPException(409, "APPROVAL_ACTION_CHANGED")


def public_approval(approval, run):
    from app.schemas.agentic import HumanApprovalResponse
    payload = HumanApprovalResponse.model_validate(approval).model_dump()
    binding = ((run.state_json or {}).get("approval_bindings") or {}).get(str(approval.id))
    if isinstance(binding, dict):
        try:
            expiry = datetime.fromisoformat(binding.get("expires_at", ""))
            expiry = expiry if expiry.tzinfo is not None else None
        except (ValueError, TypeError):
            expiry = None
        payload.update(contract_version=binding.get("schema_version"),
            payload_hash=binding.get("payload_hash"), expires_at=expiry)
    return payload
