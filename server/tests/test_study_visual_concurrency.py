"""Deterministic request interleavings; no database, storage, or provider I/O."""

import asyncio
import base64
from copy import deepcopy
import io
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

from PIL import Image
import pytest

from app.services.study.study_visual_service import StudyVisualService
from app.services.study.study_lesson_shots import narration_parts


def verified_asset(key, image_hash):
    return {"key": key, "image_hash": image_hash, "image_quality": {
        "version": StudyVisualService.IMAGE_POLICY_VERSION, "passed": True,
    }}


class _Session:
    """Separate identity maps sharing a row and a transaction-scoped row lock."""

    def __init__(self, harness, artifact):
        self.harness = harness
        self.artifact = artifact
        self.locked = False
        self.owner = None
        self.lock_refreshes = 0
        self.rollbacks = 0

    async def refresh(self, artifact, *, with_for_update=False):
        if with_for_update:
            await self.harness.lock.acquire()
            self.locked = True
            self.owner = asyncio.current_task()
            self.lock_refreshes += 1
        artifact.__dict__.update(deepcopy(vars(self.harness.row)))

    async def commit(self):
        assert self.locked, "Manifest writes must hold the row lock"
        await asyncio.sleep(0)
        self.harness.row.__dict__.update(deepcopy(vars(self.artifact)))
        self.locked = False
        self.harness.lock.release()

    async def rollback(self):
        self.rollbacks += 1
        if self.locked:
            self.locked = False
            self.harness.lock.release()


class _Harness:
    def __init__(self):
        self.lock = asyncio.Lock()
        self.started = asyncio.Queue()
        self.calls = []
        self.sessions = []
        self.blobs = {}
        self.deleted = []
        self.row = SimpleNamespace(
            id=uuid4(), created_by=uuid4(), artifact_type="five_min_lesson",
            title="Learning rates", content_markdown="Original lesson script",
            meta_json={
                "output_language": "en",
                "render_payload": {"version": 8, "lesson_video": {
                    "scenes": [
                        {"title": "Large steps", "narration": "Large steps may overshoot the minimum."},
                        {"title": "Small steps", "narration": "Small steps converge slowly but remain stable."},
                    ],
                    "shot_counts": [2, 2],
                }},
                "visual_shots": {"1": [None, verified_asset("untouched", "original")]},
                "visual_assets": {"legacy": {"key": "legacy"}},
                "visual_target": 4, "visual_count": 1, "visual_status": "partial",
                "quality": {"status": "pass"},
                "export_assets": {"mp3": {"key": "keep-audio"}, "mp4": {"key": "old-video"}},
                "export_jobs": {"mp3": {"status": "completed"}, "mp4": {"status": "queued"}},
            },
        )
        self.row.meta_json["visual_plan"] = {
            "version": StudyVisualService.VISUAL_PLAN_VERSION,
            "art_direction_version": StudyVisualService.ART_DIRECTION_VERSION,
            "revision": StudyVisualService._shot_revision(self.row),
            "shots": {f"{scene}:{shot}": "Blank colored blocks and connected open containers."
                      for scene in range(2) for shot in range(2)},
            "storyboard": {
                f"{index}:{shot}": {"slide": {"layout": "focus", "headline": scene["title"],
                    "labels": [speech], "takeaway": speech}}
                for index, scene in enumerate(self.row.meta_json["render_payload"]["lesson_video"]["scenes"])
                for shot, speech in enumerate(narration_parts(scene, 2))
            },
        }

    async def generate(self, **kwargs):
        self._assert_unlocked()
        call = SimpleNamespace(release=asyncio.Event(), color=len(self.calls) + 1, kwargs=kwargs)
        self.calls.append(call)
        await self.started.put(call)
        await call.release.wait()
        data = io.BytesIO()
        Image.new("RGB", (640, 360), (call.color, 0, 0)).save(data, format="PNG")
        return SimpleNamespace(
            success=True, images=[base64.b64encode(data.getvalue()).decode()],
            provider="test-provider", model=f"test-model-{call.color}",
        )

    def upload(self, key, data, content_type):
        self._assert_unlocked()
        self.blobs[key] = data

    def delete(self, key):
        self._assert_unlocked()
        self.deleted.append(key)
        self.blobs.pop(key, None)

    def _assert_unlocked(self):
        assert not any(
            session.locked and session.owner is asyncio.current_task()
            for session in self.sessions
        ), "Provider/storage I/O must not hold the request's row lock"

    async def start(self, scene_index, shot_index, *, force=False):
        artifact = deepcopy(self.row)
        session = _Session(self, artifact)
        self.sessions.append(session)
        task = asyncio.create_task(StudyVisualService(session).generate_lesson_shot(
            artifact, scene_index, shot_index, 2, model="test-provider", force=force,
        ))
        call = await asyncio.wait_for(self.started.get(), timeout=5)
        return task, call

    async def finish(self, request):
        task, call = request
        call.release.set()
        return await asyncio.wait_for(task, timeout=5)


@pytest.fixture
def visuals(monkeypatch):
    harness = _Harness()
    monkeypatch.setattr(
        "app.services.generation.image_generation_service.get_image_generation_service",
        lambda: SimpleNamespace(generate=harness.generate),
    )
    monkeypatch.setattr("app.storage.object_store.ObjectStore", lambda: harness)
    # OCR has separate fail-closed contract tests; these cases isolate row-lock interleavings.
    monkeypatch.setattr(
        StudyVisualService, "_check_image_text", AsyncMock(return_value={
            "passed": True, "version": StudyVisualService.IMAGE_POLICY_VERSION,
            "detected_word_count": 0,
        }),
    )
    return harness


@pytest.mark.asyncio
@pytest.mark.parametrize("second_slot", [(0, 1), (1, 0)])
@pytest.mark.parametrize("order", ["first", "second", "together"])
async def test_distinct_shots_merge_fresh_locked_metadata(visuals, second_slot, order):
    first = await visuals.start(0, 0)
    second = await visuals.start(*second_slot)
    # Other metadata and exports may also complete while generation is in flight.
    visuals.row.meta_json["quality"] = {"status": "reviewed"}
    video_key = f"study-artifacts/{visuals.row.created_by}/{visuals.row.id}/fresh-video"
    visuals.row.meta_json["export_assets"]["mp4"] = {"key": video_key}
    visuals.row.meta_json["export_jobs"]["mp4"] = {"status": "completed"}
    if order == "together":
        first[1].release.set()
        second[1].release.set()
        await asyncio.wait_for(asyncio.gather(first[0], second[0]), timeout=5)
    else:
        await visuals.finish(first if order == "first" else second)
        await visuals.finish(second if order == "first" else first)

    meta = visuals.row.meta_json
    assert meta["visual_shots"]["0"][0]["model"] == "test-model-1"
    assert meta["visual_shots"][str(second_slot[0])][second_slot[1]]["model"] == "test-model-2"
    assert meta["visual_shots"]["1"][1] == verified_asset("untouched", "original")
    assert meta["visual_assets"]["0"] == meta["visual_shots"]["0"][0]
    if second_slot[1] == 0:
        assert meta["visual_assets"]["1"] == meta["visual_shots"]["1"][0]
    assert meta["visual_assets"]["legacy"] == {"key": "legacy"}
    assert (meta["visual_count"], meta["visual_status"]) == (3, "partial")
    assert meta["quality"] == {"status": "reviewed"}
    assert meta["export_assets"] == {"mp3": {"key": "keep-audio"}}
    assert meta["export_jobs"] == {"mp3": {"status": "completed"}}
    assert visuals.deleted == [video_key]
    assert len(visuals.blobs) == 2
    assert all(session.lock_refreshes == 1 for session in visuals.sessions)
    assert not visuals.lock.locked()


@pytest.mark.asyncio
@pytest.mark.parametrize("force", [False, True])
@pytest.mark.parametrize("same_image", [False, True])
async def test_same_slot_reuses_concurrent_winner_without_erasing_others(visuals, force, same_image):
    replaced_key = f"study-artifacts/{visuals.row.created_by}/{visuals.row.id}/replaced"
    if force:
        visuals.row.meta_json["visual_shots"]["0"] = [{"key": replaced_key, "prompt_hash": "old"}]
    first = await visuals.start(0, 0, force=force)
    second = await visuals.start(0, 0, force=force)
    if same_image:
        second[1].color = first[1].color
    winner_response = await visuals.finish(first)
    winner = deepcopy(visuals.row.meta_json["visual_shots"]["0"][0])
    # An export completed after the winner must survive an idempotent loser.
    visuals.row.meta_json["export_assets"]["mp4"] = {"key": "winner-video"}
    visuals.row.meta_json["export_jobs"]["mp4"] = {"status": "completed"}
    expected = deepcopy(visuals.row.meta_json)

    assert await visuals.finish(second) == winner_response
    assert visuals.row.meta_json == expected
    assert set(visuals.blobs) == {winner["key"]}
    assert winner["key"] not in visuals.deleted
    assert "winner-video" not in visuals.deleted
    assert (replaced_key in visuals.deleted) is force
    assert not visuals.lock.locked()


@pytest.mark.asyncio
async def test_concurrent_duplicate_image_rejected_without_erasing_winner(visuals):
    first = await visuals.start(0, 0)
    second = await visuals.start(0, 1)
    second[1].color = first[1].color
    await visuals.finish(first)
    expected = deepcopy(visuals.row.meta_json)
    with pytest.raises(RuntimeError, match="duplicate lesson shot"):
        await visuals.finish(second)

    assert visuals.row.meta_json == expected
    winner = expected["visual_shots"]["0"][0]
    assert set(visuals.blobs) == {winner["key"]}
    assert winner["key"] not in visuals.deleted
    assert visuals.sessions[1].rollbacks == 1
    assert not visuals.lock.locked()


@pytest.mark.asyncio
@pytest.mark.parametrize("change", ["narration", "script", "title", "plan", "other_scene_plan", "removed_scene"])
async def test_stale_script_or_plan_rejected_without_mutating_fresh_manifest(visuals, change):
    request = await visuals.start(0, 0)
    lesson = visuals.row.meta_json["render_payload"]["lesson_video"]
    if change == "narration":
        lesson["scenes"][0]["narration"] = "A new narration with entirely different meaning."
    elif change == "script":
        visuals.row.content_markdown = "Updated script before the render payload is rebuilt"
    elif change == "title":
        visuals.row.title = "Updated lesson"
    elif change == "plan":
        lesson["shot_counts"] = [3, 2]
    elif change == "other_scene_plan":
        lesson["shot_counts"] = [2, 3]
    else:
        lesson["scenes"] = []
    expected = deepcopy(visuals.row)

    with pytest.raises(ValueError, match="script or image shot plan changed"):
        await visuals.finish(request)

    assert vars(visuals.row) == vars(expected)
    assert not visuals.blobs
    assert visuals.deleted and "old-video" not in visuals.deleted
    assert visuals.sessions[0].rollbacks == 1
    assert not visuals.lock.locked()


@pytest.mark.asyncio
async def test_concurrent_final_shots_recompute_ready_count(visuals):
    visuals.row.meta_json["visual_shots"]["1"][0] = verified_asset("also-untouched", "another")
    first = await visuals.start(0, 0)
    second = await visuals.start(0, 1)
    await visuals.finish(second)
    await visuals.finish(first)
    meta = visuals.row.meta_json
    assert (meta["visual_count"], meta["visual_status"]) == (4, "ready")
    assert meta["visual_shots"]["1"][0]["key"] == "also-untouched"


@pytest.mark.asyncio
@pytest.mark.parametrize("quality", [None, {"version": "lesson-image-text:v2", "passed": True}])
async def test_legacy_image_preserved_but_not_counted_ready(visuals, quality):
    legacy = {"key": "untouched", "image_hash": "original"}
    if quality is not None:
        legacy["image_quality"] = quality
    visuals.row.meta_json["visual_shots"]["1"][1] = deepcopy(legacy)
    request = await visuals.start(0, 0)
    await visuals.finish(request)
    meta = visuals.row.meta_json
    assert meta["visual_shots"]["1"][1] == legacy
    assert (meta["visual_count"], meta["visual_status"]) == (1, "partial")
    assert "untouched" not in visuals.deleted


@pytest.mark.asyncio
async def test_force_replaces_existing_slot_and_cleans_only_previous_assets(visuals):
    first = await visuals.start(0, 0)
    await visuals.finish(first)
    old_key = visuals.row.meta_json["visual_shots"]["0"][0]["key"]
    request = await visuals.start(0, 0, force=True)
    await visuals.finish(request)
    meta = visuals.row.meta_json
    new_key = meta["visual_shots"]["0"][0]["key"]
    assert new_key != old_key
    assert old_key in visuals.deleted
    assert set(visuals.blobs) == {new_key}
    assert meta["visual_shots"]["1"][1]["key"] == "untouched"
    assert meta["visual_count"] == 2


@pytest.mark.asyncio
async def test_failed_commit_keeps_manifest_and_cleans_unattached_upload(visuals):
    expected = deepcopy(visuals.row.meta_json)
    request = await visuals.start(0, 0)

    async def fail_commit():
        raise RuntimeError("simulated commit failure")

    visuals.sessions[0].commit = fail_commit
    with pytest.raises(RuntimeError, match="simulated commit failure"):
        await visuals.finish(request)

    assert visuals.row.meta_json == expected
    assert not visuals.blobs
    assert visuals.deleted and "old-video" not in visuals.deleted
    assert visuals.sessions[0].rollbacks == 1
    assert not visuals.lock.locked()
