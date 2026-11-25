"""Current document authorization at public answer boundaries, not relevance."""
from sqlalchemy import select

from app.db.models import Chunk, Document, DocumentVersion, WorkspaceUser


async def validate_document_evidence(db, context, evidence, *, lock=False):
    documents = {item.document_id for item in evidence if item.document_id is not None}
    if not documents:
        return
    if context.document_ids is not None and not documents.issubset(context.document_ids):
        raise ValueError("AGENT_EVIDENCE_SCOPE_INVALID")
    query = select(Document.id).join(WorkspaceUser, WorkspaceUser.workspace_id == Document.workspace_id).where(
        Document.id.in_(documents), Document.workspace_id == context.workspace_id,
        WorkspaceUser.user_id == context.user_id, Document.status.not_in(["DELETED", "ARCHIVED"])).order_by(Document.id)
    if lock:
        query = query.with_for_update(read=context.surface == "notebook", of=[Document, WorkspaceUser])
    if set(await db.scalars(query)) != documents:
        raise ValueError("AGENT_EVIDENCE_ACCESS_CHANGED")
    chunks = {item.chunk_id for item in evidence if item.document_id is not None and item.chunk_id is not None}
    if chunks:
        query = select(Chunk.id, DocumentVersion.document_id).join(
            DocumentVersion, DocumentVersion.id == Chunk.document_version_id).where(Chunk.id.in_(chunks)).order_by(Chunk.id)
        if lock:
            query = query.with_for_update(read=context.surface == "notebook", of=[Chunk, DocumentVersion])
        pairs = set((await db.execute(query)).all())
        if any((item.chunk_id, item.document_id) not in pairs for item in evidence
               if item.document_id is not None and item.chunk_id is not None):
            raise ValueError("AGENT_EVIDENCE_SOURCE_CHANGED")
