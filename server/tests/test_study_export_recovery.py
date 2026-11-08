"""Export recovery contracts; no broker, renderer, database or object-store I/O."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api.v1 import study as api
from app.queue.tasks import study as tasks


@pytest.fixture(autouse=True)
def cleanup_async_singletons():
    # These isolated tests never initialize the integration suite's singletons.
    yield


@pytest.fixture
def export_env(monkeypatch):
    user = SimpleNamespace(id=uuid4())
    artifact = SimpleNamespace(
        id=uuid4(), created_by=user.id, workspace_id=uuid4(),
        artifact_type="audio_script", title="Podcast", content_markdown="Script",
        meta_json={"render_payload": {"keep": True}},
    )
    db = AsyncMock()
    db.execute.return_value = SimpleNamespace(scalar_one_or_none=lambda: artifact)
    db.scalar.return_value = True
    service = SimpleNamespace(
        store=SimpleNamespace(
            exists=Mock(return_value=False),
            download=Mock(side_effect=FileNotFoundError("missing object")),
            upload=Mock(),
        ),
        render=AsyncMock(return_value=SimpleNamespace(
            data=b"mock audio", extension="mp3", media_type="audio/mpeg",
        )),
        cache_key=Mock(return_value="exports/new.mp3"),
    )
    enqueue = Mock()
    monkeypatch.setattr(api, "_ensure_workspace_access", AsyncMock())
    monkeypatch.setattr(api, "StudyArtifactExportService", Mock(return_value=service))
    monkeypatch.setattr(tasks, "StudyArtifactExportService", Mock(return_value=service))
    monkeypatch.setattr(tasks.render_study_artifact_export, "apply_async", enqueue)
    connection = AsyncMock()
    connection.scalar.return_value = True
    engine = AsyncMock()
    engine.connect.return_value = connection
    db.__aenter__.return_value = db
    db.__aexit__.return_value = False
    monkeypatch.setattr(tasks, "_task_session_factory", lambda: (engine, lambda: db))
    return SimpleNamespace(
        artifact=artifact, user=user, db=db, service=service, enqueue=enqueue,
        connection=connection, engine=engine,
    )


def set_job(env, status="queued", age=0, **extra):
    job = {
        "status": status, "task_id": "old-task", "attempt": 2,
        "updated_at": (datetime.now(timezone.utc) - timedelta(seconds=age)).isoformat(),
        **extra,
    }
    env.artifact.meta_json = {
        **env.artifact.meta_json,
        "export_jobs": {"mp3": job, "mp4": {"status": "failed"}},
    }
    return job


async def prepare(env):
    return await api.prepare_artifact_export(env.artifact.id, env.db, env.user)


def asset_key(env, name):
    return f"study-artifacts/{env.artifact.created_by}/{env.artifact.id}/{name}"


async def render(env, task_id="old-task", **kwargs):
    return await tasks._render_study_artifact_export(
        env.artifact.id, env.user.id, task_id, **kwargs,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("multi_shot", [False, True])
async def test_mutable_lesson_image_is_not_cached_after_regeneration(export_env, monkeypatch, multi_shot):
    env = export_env
    env.artifact.meta_json = {
        "visual_assets": {"0": {"key": asset_key(env, "old-frame"), "content_type": "image/png"}},
        "visual_shots": {"0": [{"key": asset_key(env, "old-frame"), "content_type": "image/png"}]},
    }
    store = SimpleNamespace(download=Mock(side_effect=lambda key: key.encode()))
    monkeypatch.setattr("app.storage.object_store.ObjectStore", lambda: store)

    async def get_frame():
        if multi_shot:
            return await api.get_artifact_shot(env.artifact.id, 0, 0, env.db, env.user)
        return await api.get_artifact_visual(env.artifact.id, 0, env.db, env.user)

    first = await get_frame()
    assert first.body == asset_key(env, "old-frame").encode()
    assert first.headers["cache-control"] == "private, no-store"
    env.artifact.meta_json["visual_assets"]["0"]["key"] = asset_key(env, "new-slide")
    env.artifact.meta_json["visual_shots"]["0"][0]["key"] = asset_key(env, "new-slide")
    second = await get_frame()
    assert second.body == asset_key(env, "new-slide").encode()
    assert second.headers["cache-control"] == "private, no-store"
    assert store.download.call_count == 2
    api._ensure_workspace_access.assert_awaited_with(env.db, env.user.id, env.artifact.workspace_id)


@pytest.mark.asyncio
@pytest.mark.parametrize("status,age", [
    ("queued", tasks.EXPORT_QUEUE_LEASE_SECONDS + 1),
    ("processing", tasks.EXPORT_RENDER_LEASE_SECONDS + 1),
])
async def test_expired_claim_recovers_once_with_prepublished_task_id(export_env, status, age):
    env = export_env
    set_job(env, status, age)

    def published(**kwargs):
        job = env.artifact.meta_json["export_jobs"]["mp3"]
        assert env.db.commit.await_count == 1
        assert kwargs == {
            "args": [str(env.artifact.id), str(env.user.id)],
            "queue": "study", "task_id": job["task_id"],
        }
        assert job["task_id"] != "old-task"

    env.enqueue.side_effect = published
    response = await prepare(env)
    assert response.status == "queued"
    assert response.download_ready is False
    job = env.artifact.meta_json["export_jobs"]["mp3"]
    assert job["attempt"] == 3
    assert env.artifact.meta_json["render_payload"] == {"keep": True}
    assert env.artifact.meta_json["export_jobs"]["mp4"] == {"status": "failed"}
    assert "pg_try_advisory_xact_lock" in str(env.db.scalar.call_args.args[0])
    assert env.db.scalar.call_args.args[1] == {"lock_key": tasks._export_lock_key(env.artifact.id)}
    await prepare(env)
    env.enqueue.assert_called_once()
    env.service.render.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("status,age", [("queued", 30), ("processing", 600)])
async def test_fresh_claim_does_not_enqueue(export_env, status, age):
    env = export_env
    before = dict(set_job(env, status, age))
    response = await prepare(env)
    assert response.status == status
    assert env.artifact.meta_json["export_jobs"]["mp3"] == before
    env.enqueue.assert_not_called()
    env.db.scalar.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("timestamp", [None, "invalid", "2020-01-01T00:00:00", "2999-01-01T00:00:00+00:00"])
async def test_unusable_timestamp_does_not_make_an_unbounded_claim(export_env, timestamp):
    env = export_env
    set_job(env, "processing", updated_at=timestamp)
    response = await prepare(env)
    assert response.status == "queued"
    env.enqueue.assert_called_once()


@pytest.mark.asyncio
async def test_expired_processing_claim_cannot_duplicate_active_render(export_env):
    env = export_env
    before = dict(set_job(env, "processing", tasks.EXPORT_RENDER_LEASE_SECONDS + 100))
    env.db.scalar.return_value = False
    response = await prepare(env)
    assert response.status == "processing"
    assert env.artifact.meta_json["export_jobs"]["mp3"] == before
    env.enqueue.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("artifact_type,extension", [("audio_script", "mp3"), ("five_min_lesson", "mp4")])
async def test_missing_cached_object_after_download_409_is_recoverable_by_post(export_env, artifact_type, extension):
    env = export_env
    env.artifact.artifact_type = artifact_type
    env.artifact.meta_json.update({
        "export_assets": {extension: {"key": asset_key(env, "exports/missing"), "content_type": "audio/mpeg",
                                     "policy_version": api.LESSON_VIDEO_EXPORT_VERSION}},
        "export_jobs": {extension: {"status": "completed", "task_id": "completed-task"}},
    })
    with pytest.raises(HTTPException) as error:
        await api.download_artifact(env.artifact.id, env.db, env.user)
    assert error.value.status_code == 409
    response = await prepare(env)
    assert response.status == "queued"
    assert response.download_ready is False
    assert extension not in env.artifact.meta_json["export_assets"]
    env.service.store.exists.assert_called_once_with(asset_key(env, "exports/missing"))
    env.service.render.assert_not_awaited()
    env.enqueue.assert_called_once()
    polled = await api.get_artifact_export_status(env.artifact.id, env.db, env.user)
    assert polled.status == "queued"
    assert polled.download_ready is False


@pytest.mark.asyncio
async def test_existing_cached_object_stays_idempotently_completed(export_env):
    env = export_env
    env.artifact.meta_json["export_assets"] = {"mp3": {"key": asset_key(env, "exports/existing")}}
    env.service.store.exists.return_value = True
    response = await prepare(env)
    assert response.status == "completed"
    assert response.download_ready is True
    env.enqueue.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("policy_version", [None, "lesson-mp4:v1", "lesson-mp4:v2"])
async def test_legacy_video_cache_is_not_reported_ready_or_downloaded(export_env, policy_version):
    env = export_env
    env.artifact.artifact_type = "five_min_lesson"
    env.artifact.meta_json.update({
        "export_assets": {"mp4": {"key": asset_key(env, "exports/legacy.mp4")}},
        "export_jobs": {"mp4": {"status": "completed", "progress": 100}},
    })
    if policy_version is not None:
        env.artifact.meta_json["export_assets"]["mp4"]["policy_version"] = policy_version
    env.service.store.exists.return_value = True
    status = api._artifact_export_status(env.artifact)
    assert status.download_ready is False
    assert status.status == "failed"
    with pytest.raises(HTTPException) as error:
        await api.download_artifact(env.artifact.id, env.db, env.user)
    assert error.value.status_code == 409
    env.service.store.download.assert_not_called()
    response = await prepare(env)
    assert response.status == "queued"
    assert "mp4" not in env.artifact.meta_json["export_assets"]
    env.enqueue.assert_called_once()


def test_current_video_cache_remains_ready(export_env):
    env = export_env
    env.artifact.artifact_type = "five_min_lesson"
    env.artifact.meta_json["export_assets"] = {"mp4": {
        "key": asset_key(env, "exports/current.mp4"), "policy_version": api.LESSON_VIDEO_EXPORT_VERSION,
    }}
    assert api._artifact_export_status(env.artifact).download_ready is True


@pytest.mark.asyncio
async def test_markdown_post_is_still_immediately_ready(export_env):
    env = export_env
    env.artifact.artifact_type = "faq"
    response = await prepare(env)
    assert response.extension == "md"
    assert response.download_ready is True
    env.enqueue.assert_not_called()
    env.service.store.exists.assert_not_called()


@pytest.mark.asyncio
async def test_fast_worker_completion_is_not_overwritten_after_publish(export_env):
    env = export_env

    def complete(**kwargs):
        env.artifact.meta_json["export_jobs"]["mp3"]["status"] = "completed"
        env.artifact.meta_json["export_assets"] = {"mp3": {"key": asset_key(env, "exports/ready")}}

    env.enqueue.side_effect = complete
    response = await prepare(env)
    assert response.status == "completed"
    assert response.download_ready is True
    assert env.db.commit.await_count == 1


@pytest.mark.asyncio
async def test_enqueue_failure_is_retryable(export_env):
    env = export_env
    env.enqueue.side_effect = RuntimeError("broker unavailable")
    with pytest.raises(HTTPException) as error:
        await prepare(env)
    assert error.value.status_code == 503
    assert env.artifact.meta_json["export_jobs"]["mp3"]["status"] == "failed"
    env.enqueue.side_effect = None
    response = await prepare(env)
    assert response.status == "queued"
    assert env.artifact.meta_json["export_jobs"]["mp3"]["attempt"] == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("replacement", ["processing", "completed", "retrying", "new-task"])
async def test_publish_error_cannot_clobber_worker_or_new_claim(export_env, replacement):
    env = export_env

    def ambiguous_publish(**kwargs):
        job = env.artifact.meta_json["export_jobs"]["mp3"]
        job["status"] = replacement if replacement in {"processing", "completed"} else "queued"
        if replacement == "retrying":
            job["stage"] = "retrying"
        if replacement == "new-task":
            job["task_id"] = replacement
        raise RuntimeError("publish response lost")

    env.enqueue.side_effect = ambiguous_publish
    with pytest.raises(HTTPException):
        await prepare(env)
    job = env.artifact.meta_json["export_jobs"]["mp3"]
    assert job["status"] == (replacement if replacement in {"processing", "completed"} else "queued")
    if replacement == "retrying":
        assert job["stage"] == "retrying"


@pytest.mark.asyncio
async def test_worker_does_not_render_when_lock_is_held(export_env):
    env = export_env
    env.connection.scalar.return_value = False
    response = await render(env)
    assert response["status"] == "already_running"
    env.service.render.assert_not_awaited()
    env.db.execute.assert_not_awaited()
    env.connection.close.assert_awaited_once()
    env.engine.dispose.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("job_status,task_id", [("queued", "new-task"), ("completed", "old-task"), ("failed", "old-task")])
async def test_duplicate_or_superseded_delivery_does_not_render(export_env, job_status, task_id):
    env = export_env
    before = dict(set_job(env, job_status, task_id=task_id))
    response = await render(env)
    assert response["status"] == ("superseded" if task_id != "old-task" else job_status)
    assert env.artifact.meta_json["export_jobs"]["mp3"] == before
    env.service.render.assert_not_awaited()
    env.db.commit.assert_not_awaited()
    env.connection.execute.assert_awaited_once()
    assert "pg_advisory_unlock" in str(env.connection.execute.call_args.args[0])


@pytest.mark.asyncio
async def test_worker_does_not_resurrect_invalidated_job(export_env):
    env = export_env
    response = await render(env)
    assert response["status"] == "superseded"
    env.service.render.assert_not_awaited()


@pytest.mark.asyncio
async def test_worker_completes_with_lock_held_and_preserves_metadata(export_env):
    env = export_env
    set_job(env)

    async def rendered(artifact):
        job = artifact.meta_json["export_jobs"]["mp3"]
        assert job["status"] == "processing"
        assert job["task_id"] == "old-task"
        env.connection.execute.assert_not_awaited()
        artifact.meta_json["concurrent_metadata"] = "preserved"
        return SimpleNamespace(data=b"audio", extension="mp3", media_type="audio/mpeg")

    env.service.render.side_effect = rendered
    response = await render(env)
    assert response["status"] == "completed"
    meta = env.artifact.meta_json
    assert meta["export_jobs"]["mp3"]["status"] == "completed"
    assert meta["export_assets"]["mp3"]["key"] == "exports/new.mp3"
    assert meta["concurrent_metadata"] == "preserved"
    assert meta["export_jobs"]["mp4"] == {"status": "failed"}
    env.service.store.upload.assert_called_once_with("exports/new.mp3", b"audio", "audio/mpeg")
    env.db.refresh.assert_awaited_once_with(env.artifact, with_for_update=True)
    env.connection.close.assert_awaited_once()
    env.engine.dispose.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("will_retry", [True, False])
async def test_worker_failure_has_bounded_retry_or_terminal_state(export_env, will_retry):
    env = export_env
    set_job(env)
    env.service.render.side_effect = RuntimeError("mock render failed")
    with pytest.raises(RuntimeError, match="mock render failed"):
        await render(env, will_retry=will_retry, retry_count=1)
    job = env.artifact.meta_json["export_jobs"]["mp3"]
    assert job["status"] == ("queued" if will_retry else "failed")
    assert job["stage"] == ("retrying" if will_retry else "failed")
    assert job["retry_count"] == (2 if will_retry else 1)
    assert job["task_id"] == "old-task"
    assert datetime.fromisoformat(job["updated_at"]).tzinfo is not None
    env.service.store.upload.assert_not_called()
    env.connection.execute.assert_awaited_once()
    env.engine.dispose.assert_awaited_once()


@pytest.mark.asyncio
async def test_media_contract_failure_is_terminal_and_preserves_the_actionable_reason(export_env):
    env = export_env
    set_job(env)
    message = "Lesson images must pass the current text-free image check; regenerate the shots"
    env.service.render.side_effect = ValueError(message)
    with pytest.raises(ValueError, match="current text-free"):
        await render(env, will_retry=True)
    job = env.artifact.meta_json["export_jobs"]["mp3"]
    assert job["status"] == "failed"
    assert job["stage"] == "failed"
    assert job["error"] == message
    env.service.store.upload.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize("fail", [False, True])
async def test_superseded_render_cannot_publish_or_fail_newer_claim(export_env, fail):
    env = export_env
    set_job(env)

    async def supersede(artifact):
        artifact.meta_json["export_jobs"]["mp3"] = {"status": "queued", "task_id": "new-task"}
        if fail:
            raise RuntimeError("old render failed")
        return SimpleNamespace(data=b"old", extension="mp3", media_type="audio/mpeg")

    env.service.render.side_effect = supersede
    if fail:
        with pytest.raises(RuntimeError, match="old render failed"):
            await render(env)
    else:
        assert (await render(env))["status"] == "superseded"
    assert env.artifact.meta_json["export_jobs"]["mp3"] == {"status": "queued", "task_id": "new-task"}
    env.service.store.upload.assert_not_called()
    assert env.db.commit.await_count == 1
    env.engine.dispose.assert_awaited_once()


@pytest.mark.asyncio
async def test_workspace_denial_precedes_recovery(export_env, monkeypatch):
    env = export_env
    monkeypatch.setattr(api, "_ensure_workspace_access", AsyncMock(side_effect=HTTPException(403)))
    with pytest.raises(HTTPException) as error:
        await prepare(env)
    assert error.value.status_code == 403
    env.enqueue.assert_not_called()
    env.db.commit.assert_not_awaited()
