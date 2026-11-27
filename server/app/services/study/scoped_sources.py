"""Shared immutable internal-document receipts for explicit learning workflows."""
import hashlib
import json
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import select
from app.db.models import Document, DocumentVersion, User, WorkspaceUser


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str, allow_nan=False).encode()).hexdigest()


async def access(db, owner, workspace, *, lock=False):
    query = select(User.id).join(WorkspaceUser, WorkspaceUser.user_id == User.id).where(
        User.id == owner, User.is_active.is_(True), WorkspaceUser.workspace_id == workspace)
    if lock:
        query = query.with_for_update(read=True, of=(User, WorkspaceUser))
    if await db.scalar(query) is None:
        raise HTTPException(404, "Workspace unavailable")


async def snapshot(db, owner, workspace, ids, *, expected=None, lock=False):
    await access(db, owner, workspace, lock=lock)
    if len(ids) > 50 or len(ids) != len(set(map(str, ids))):
        raise HTTPException(422, "Invalid source selection")
    query = select(Document).where(Document.id.in_([UUID(str(key)) for key in ids]),
        Document.workspace_id == workspace, Document.status.in_(["READY", "READY_BASIC", "READY_ENRICHED", "INDEXED"])).order_by(Document.id)
    if lock:
        query = query.with_for_update(read=True)
    rows = list(await db.scalars(query.execution_options(populate_existing=True)))
    if len(rows) != len(ids):
        raise HTTPException(409, "Sources unavailable")
    receipts = []
    for row in rows:
        version = await db.scalar(select(DocumentVersion.id).where(DocumentVersion.document_id == row.id)
            .order_by(DocumentVersion.version.desc(), DocumentVersion.id).limit(1))
        receipts.append({"id": str(row.id), "title": row.title, "version_id": str(version) if version else None,
            "hash": digest([row.id, row.title, row.status, version])})
    if expected is not None and receipts != expected:
        raise HTTPException(409, "Source versions changed")
    return receipts
