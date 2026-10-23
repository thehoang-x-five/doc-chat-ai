from uuid import uuid4

import pytest
from sqlalchemy import delete

from app.db.models import Chunk, Document, DocumentVersion
from app.services.conversation.chat_pipeline import ChatPipeline


@pytest.mark.asyncio
async def test_structured_overview_uses_only_selected_source_version(db_session, workspace_id):
    document = Document(id=uuid4(), workspace_id=workspace_id, title="measurements.json", doc_type="json", source="upload", status="READY")
    db_session.add(document)
    await db_session.flush()
    version = DocumentVersion(id=uuid4(), document_id=document.id, version=1, original_file_key="test/schema.json")
    db_session.add(version)
    await db_session.flush()
    chunks = [Chunk(id=uuid4(), document_version_id=version.id, chunk_index=i, content=text)
              for i, text in enumerate(['{"name":"Measurements"}', '"records":240,"dimensions":7', '"target":"label"', '"details":"description"', '"role":"Target", "description":"categories: red, green, blue"'])]
    db_session.add_all(chunks)
    await db_session.flush()
    pipeline = ChatPipeline(db_session)
    pipeline._current_workspace_id = workspace_id
    pipeline._current_request_metadata = {"document_ids": [str(document.id)]}
    candidates = [{"chunk_id": str(chunks[3].id), "document_id": str(document.id), "document_title": document.title, "score": 0.7}]
    try:
        result = await pipeline._structured_overview_citations("How many features and records?", candidates, 6)
        assert [row["chunk_id"] for row in result] == [str(chunk.id) for chunk in chunks[:3]]
        assert any('"dimensions":7' in row["content"] for row in result)
        assert all(row["score"] == 0.7 for row in result)
        target_result = await pipeline._structured_overview_citations("How many features and which classes?", candidates, 6)
        assert [row["chunk_id"] for row in target_result] == [str(chunk.id) for chunk in chunks[:3] + chunks[4:]]
        assert "red, green, blue" in target_result[-1]["content"]
        pipeline._current_request_metadata = {"document_ids": [str(uuid4())]}
        assert await pipeline._structured_overview_citations("How many features?", candidates, 6) == []
        pipeline._current_request_metadata = {"document_ids": [str(document.id)]}
        pipeline._current_workspace_id = uuid4()
        assert await pipeline._structured_overview_citations("How many features?", candidates, 6) == []
        pipeline._current_workspace_id = workspace_id
        assert await pipeline._structured_overview_citations("Explain the process", candidates, 6) == []
    finally:
        await db_session.rollback()
        await db_session.execute(delete(Document).where(Document.id == document.id))
        await db_session.commit()
