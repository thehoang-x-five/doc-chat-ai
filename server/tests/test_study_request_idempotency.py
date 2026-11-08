"""A durable Study key identifies requested work, not just a reusable job ID."""
import asyncio
from uuid import uuid4

import pytest
from sqlalchemy import delete, select

from app.db.models import Document, Job
from app.db.session import AsyncSessionLocal
from app.services.study.study_transformation_service import StudyTransformationService


def config(**updates):
    return dict(artifact_type="summary", title="Idempotent request", instruction="Summarize",
                source_text="Source facts", document_ids=[], model="fixture-model", count=8,
                output_language="vi", **updates)


@pytest.mark.asyncio
@pytest.mark.parametrize("field,value", [("instruction", "Different task"), ("count", 12),
    ("model", "another-model"), ("source_text", "Different facts"),
    ("document_ids", [str(uuid4())]), ("artifact_type", "flashcards"), ("output_language", "en")])
async def test_reused_key_rejects_different_work(db_session, workspace_id, user_id, field, value):
    service = StudyTransformationService(db_session)
    key, original = uuid4().hex, config()
    job, _ = await service.create_run(workspace_id=workspace_id, user_id=user_id, config=original, idempotency_key=key)
    job_id = job.id
    try:
        with pytest.raises(ValueError, match="Idempotency key"):
            await service.create_run(workspace_id=workspace_id, user_id=user_id, config={**original, field: value}, idempotency_key=key)
        await db_session.refresh(job)
        assert job.config_json == original
        assert list(await db_session.scalars(select(Job.id).where(Job.idempotency_key == key))) == [job_id]
    finally:
        await db_session.rollback()
        await db_session.execute(delete(Job).where(Job.id == job_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_replay_keeps_original_work_when_trace_changes(db_session, workspace_id, user_id):
    service = StudyTransformationService(db_session)
    key, original = uuid4().hex, {**config(), "parent_trace_id": "first-trace"}
    job, _ = await service.create_run(workspace_id=workspace_id, user_id=user_id, config=original, idempotency_key=key)
    job_id = job.id
    try:
        replay, created = await service.create_run(workspace_id=workspace_id, user_id=user_id,
            config={**original, "parent_trace_id": "retry-trace"}, idempotency_key=key)
        assert not created and replay.id == job_id and replay.config_json == original
    finally:
        await db_session.execute(delete(Job).where(Job.id == job_id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_all_ready_retry_uses_original_source_snapshot(db_session, workspace_id, user_id):
    service = StudyTransformationService(db_session)
    document_ids = [uuid4(), uuid4()]
    documents = [Document(id=did, workspace_id=workspace_id, created_by=user_id, title="Snapshot fixture",
                          source="upload", doc_type="txt", status="READY") for did in document_ids]
    db_session.add(documents[0])
    await db_session.commit()
    original, key = {**config(), "source_text": None}, uuid4().hex
    job, _ = await service.create_run(workspace_id=workspace_id, user_id=user_id, config=original, idempotency_key=key)
    job_id, snapshot = job.id, list(job.config_json["document_ids"])
    try:
        db_session.add(documents[1])
        await db_session.commit()
        replay, created = await service.create_run(workspace_id=workspace_id, user_id=user_id, config=original, idempotency_key=key)
        assert not created and replay.id == job_id and replay.config_json["document_ids"] == snapshot
        assert str(documents[1].id) not in snapshot
        documents[0].status = "DELETED"
        await db_session.commit()
        with pytest.raises(ValueError, match="unavailable"):
            await service.create_run(workspace_id=workspace_id, user_id=user_id, config=original, idempotency_key=key)
    finally:
        await db_session.rollback()
        await db_session.execute(delete(Job).where(Job.id == job_id))
        await db_session.execute(delete(Document).where(Document.id.in_(document_ids)))
        await db_session.commit()


@pytest.mark.asyncio
async def test_concurrent_different_payloads_have_one_winner(db_session, workspace_id, user_id):
    key = uuid4().hex

    async def submit(instruction):
        async with AsyncSessionLocal() as db:
            return await StudyTransformationService(db).create_run(workspace_id=workspace_id, user_id=user_id,
                config={**config(), "instruction": instruction}, idempotency_key=key)

    try:
        outcomes = await asyncio.gather(submit("First request"), submit("Second request"), return_exceptions=True)
        assert sum(isinstance(item, ValueError) for item in outcomes) == 1
        rows = list(await db_session.scalars(select(Job).where(Job.idempotency_key == key)))
        assert len(rows) == 1 and rows[0].config_json["instruction"] in {"First request", "Second request"}
    finally:
        await db_session.rollback()
        await db_session.execute(delete(Job).where(Job.idempotency_key == key))
        await db_session.commit()


def test_legacy_job_cannot_silently_change_payload():
    from types import SimpleNamespace
    original = config()
    legacy = SimpleNamespace(runtime_metadata_json={}, config_json=original)
    service = StudyTransformationService
    service._check_replayed_request(legacy, service._request_fingerprint(original))
    with pytest.raises(ValueError, match="Idempotency key"):
        service._check_replayed_request(legacy, service._request_fingerprint({**original, "count": 12}))
