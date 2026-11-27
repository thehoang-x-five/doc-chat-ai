"""Server-owned learning references, not executable Markdown or duplicated scores."""
from urllib.parse import urlencode
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select

from app.db.models import Chunk, DocumentVersion, StudyArtifact, StudyFlashcardDeck, StudyQuizSet
from app.services.learner.journey_service import LEARNING_ARTIFACTS
from app.services.study.notebook_assistant_service import NotebookAssistantError
from app.services.study.scoped_sources import digest, snapshot


async def reference(db, *, owner, workspace, kind, key, expected=None):
    model = {"quiz": StudyQuizSet, "flashcards": StudyFlashcardDeck, "artifact": StudyArtifact}.get(kind)
    if model is None:
        raise NotebookAssistantError(422, "ARTIFACT_UNAVAILABLE", "Choose a learning activity")
    row = await db.scalar(select(model).where(model.id == key, model.workspace_id == workspace,
        model.created_by == owner).with_for_update(read=True).execution_options(populate_existing=True))
    if row is None or isinstance(row, StudyArtifact) and row.artifact_type not in LEARNING_ARTIFACTS:
        raise NotebookAssistantError(404, "ARTIFACT_UNAVAILABLE", "Learning activity not found")
    try:
        sources = await snapshot(db, owner, workspace, list(row.document_ids or []), lock=True)
    except HTTPException as exc:
        raise NotebookAssistantError(409, "ARTIFACT_UNAVAILABLE", "Learning sources changed or are unavailable") from exc
    chunks = []
    for item in row.source_chunks_json or []:
        try:
            chunk_id, document_id = UUID(str(item.get("chunk_id", item.get("chunkId")))), UUID(str(item.get("document_id", item.get("documentId"))))
        except (ValueError, TypeError, AttributeError) as exc:
            raise NotebookAssistantError(409, "ARTIFACT_UNAVAILABLE", "Learning source receipt is invalid") from exc
        if str(document_id) not in {item["id"] for item in sources}:
            raise NotebookAssistantError(409, "ARTIFACT_UNAVAILABLE", "Learning source is outside its scope")
        chunk = await db.scalar(select(Chunk).join(DocumentVersion, DocumentVersion.id == Chunk.document_version_id).where(
            Chunk.id == chunk_id, DocumentVersion.document_id == document_id).with_for_update(read=True, of=(Chunk, DocumentVersion)))
        if chunk is None:
            raise NotebookAssistantError(409, "ARTIFACT_UNAVAILABLE", "Learning source no longer exists")
        chunks.append({"id": str(chunk.id), "hash": digest(chunk.content)})
    if isinstance(row, StudyQuizSet):
        payload = row.questions_json
    elif isinstance(row, StudyFlashcardDeck):
        payload = [{key: value for key, value in item.items() if key not in {"status", "review_count", "interval_days", "last_reviewed_at", "next_review_at"}} for item in row.cards_json]
    else:
        payload = [row.artifact_type, row.content_markdown]
    parameter = "quiz" if kind == "quiz" else "deck" if kind == "flashcards" else "artifact"
    result = {"version": "notebook-artifact-ref:v1", "kind": kind, "id": str(row.id), "title": row.title,
        "resource_hash": digest([row.title, payload, row.document_ids, row.source_chunks_json]), "sources": sources,
        "chunks": chunks, "href": "/learning?" + urlencode({"workspace_id": str(workspace), parameter: str(row.id)})}
    if expected is not None and result != expected:
        raise NotebookAssistantError(409, "ARTIFACT_UNAVAILABLE", "Learning activity or its sources changed")
    return result


def markdown(value):
    title = " ".join(value["title"].split())
    for character in ("\\", "[", "]"):
        title = title.replace(character, "\\" + character)
    return f"[{title}]({value['href']})"
