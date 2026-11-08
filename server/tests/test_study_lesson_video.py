import io
import base64
import json
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from PIL import Image

from app.services.study.study_artifact_export_service import StudyArtifactExportService
from app.services.study.study_lesson_frames import render_narration_frame, render_scene_card
from app.services.study.study_visual_service import StudyVisualService
from app.services.study.study_lesson_shots import lesson_shot_counts, narration_parts
from app.services.generation.image_generation_service import ImageGenerationService
from app.services.study.study_transformation_service import StudyTransformationService


@pytest.fixture(autouse=True)
def visual_plan_provider(monkeypatch):
    async def plan(self, prompt, **kwargs):
        inputs = json.loads(prompt)["shots"]
        return json.dumps({"shots": [
            {"id": item["id"], "description": (
                "A precisely modeled memory module receives a controlled stream of organized data, "
                "with the incoming path separated from the outgoing path. Emphasis: "
                + chr(97 + int(item["id"].split(":")[-1])) * 3 + "."
             ), "composition": "Oblique close view with the module as the clear focal subject.",
             "purpose": "Explain the narrated relationship between incoming data and available memory.",
             "slide": {"layout": "focus", "headline": 0,
                       "labels": [item["narration"].split()[0]], "takeaway": 0}}
            for index, item in enumerate(inputs)
        ]}), "test", "test-text-model"
    monkeypatch.setattr("app.services.study.study_practice_service.StudyPracticeService._call_llm", plan)


def _artifact() -> SimpleNamespace:
    return SimpleNamespace(
        id=uuid4(),
        created_by=uuid4(),
        title="Gradient Descent",
        artifact_type="five_min_lesson",
        meta_json={
            "output_language": "en",
            "render_payload": {
                "version": 8,
                "lesson_video": {
                    "scenes": [{
                        "title": "Learning rate",
                        "message": "Learning rate controls the update size.",
                        "bullets": ["A large step may overshoot.", "A small step converges slowly."],
                        "narration": "The learning rate controls the size of each update. "
                        "A large step may overshoot the minimum. "
                        "A small step converges more slowly but can be more stable.",
                        "visual_cue": "Show step sizes along a loss curve.",
                        "duration_seconds": 280,
                    }],
                },
            },
        },
    )


def test_lesson_image_prompt_is_grounded_in_narration_and_scene() -> None:
    scene = _artifact().meta_json["render_payload"]["lesson_video"]["scenes"][0]
    prompt = StudyVisualService.scene_image_prompt("Gradient Descent", scene)
    assert "overshoot" in prompt
    assert "loss curve" in prompt
    assert "Learning rate controls the update size" in prompt
    assert "instructor" not in prompt


def test_lesson_frames_are_distinct_and_keep_scene_content() -> None:
    artifact = _artifact()
    scene = artifact.meta_json["render_payload"]["lesson_video"]["scenes"][0]
    base = render_scene_card(scene, artifact.title, 0)
    first = render_narration_frame(base, scene, artifact.title, 0, "First speech part", detail=False)
    second = render_narration_frame(base, scene, artifact.title, 0, "Second speech part", detail=True)
    assert first != second
    with Image.open(io.BytesIO(first)) as image:
        assert image.size == (1280, 720)
    with Image.open(io.BytesIO(second)) as image:
        assert image.size == (1280, 720)


def test_lesson_frames_do_not_overlay_ui_language_artifact_title() -> None:
    scene = _artifact().meta_json["render_payload"]["lesson_video"]["scenes"][0]
    first = render_scene_card(scene, "Bài giảng tiếng Việt", 0)
    second = render_scene_card(scene, "English lesson title", 0)
    assert first == second
    assert render_narration_frame(first, scene, "Bài giảng tiếng Việt", 0, "Spoken text", detail=True) == (
        render_narration_frame(first, scene, "English lesson title", 0, "Spoken text", detail=True)
    )


def test_ai_lesson_frame_preserves_all_image_pixels_without_text_overlay() -> None:
    original = Image.new("RGB", (1280, 720), (120, 180, 240))
    buffer = io.BytesIO()
    original.save(buffer, format="PNG")
    frame = render_narration_frame(buffer.getvalue(), {"title": "Long title " * 30}, "Lesson", 0,
                                   "Narration " * 100, detail=False)
    with Image.open(io.BytesIO(frame)) as image:
        assert image.convert("RGB").tobytes() == original.tobytes()


@pytest.mark.asyncio
@pytest.mark.parametrize("tokens,passed", [([], True), (["axis"], False), (["invalid", "generated", "lettering"], False)])
async def test_image_text_gate_counts_structured_ocr_not_provider_promise(monkeypatch, tokens, passed):
    header = "level\tconf\ttext\n"
    output = header + "".join(f"5\t80\t{token}\n" for token in tokens)
    process = SimpleNamespace(returncode=0, communicate=AsyncMock(return_value=(output.encode(), b"")))
    call = AsyncMock(return_value=process)
    monkeypatch.setattr("app.services.study.study_visual_service.asyncio.create_subprocess_exec", call)
    review = await StudyVisualService._check_image_text(b"image")
    assert review["passed"] == passed
    assert review["detected_word_count"] == len(tokens)
    process.communicate.assert_awaited_once_with(b"image")
    assert call.await_args.kwargs["env"]["OMP_THREAD_LIMIT"] == "1"


@pytest.mark.asyncio
async def test_image_text_gate_fails_closed_on_engine_error(monkeypatch):
    process = SimpleNamespace(returncode=1, communicate=AsyncMock(return_value=(b"", b"failed")))
    monkeypatch.setattr("app.services.study.study_visual_service.asyncio.create_subprocess_exec", AsyncMock(return_value=process))
    with pytest.raises(RuntimeError, match="validation is unavailable"):
        await StudyVisualService._check_image_text(b"image")


@pytest.mark.asyncio
@pytest.mark.parametrize("token", ["123", "x=2", "a+b", "axis"])
async def test_image_gate_rejects_confident_labels_and_notation(monkeypatch, token):
    output = f"level\tconf\ttext\n5\t80\t{token}\n".encode()
    process = SimpleNamespace(returncode=0, communicate=AsyncMock(return_value=(output, b"")))
    monkeypatch.setattr("app.services.study.study_visual_service.asyncio.create_subprocess_exec",
                        AsyncMock(return_value=process))
    assert (await StudyVisualService._check_image_text(b"image"))["passed"] is False


@pytest.mark.asyncio
async def test_visual_plan_is_batched_cached_and_does_not_send_narration_to_images(monkeypatch):
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    service = StudyVisualService(SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock(), rollback=AsyncMock()))
    from app.services.study.study_practice_service import StudyPracticeService
    original = StudyPracticeService._call_llm
    calls = []

    async def recorded(self, prompt, **kwargs):
        calls.append((prompt, kwargs))
        return await original(self, prompt, **kwargs)

    monkeypatch.setattr(StudyPracticeService, "_call_llm", recorded)
    first = await service.prepare_lesson_visuals(artifact)
    assert len(first) == 15
    assert await service.prepare_lesson_visuals(artifact) == first
    assert len(calls) == 3
    assert "learning rate" in calls[0][0].lower()
    assert calls[0][1]["user_id"] == str(artifact.created_by)
    assert calls[0][1]["max_tokens"] == 5000
    assert all(len(json.loads(prompt)["shots"]) <= 5 for prompt, _ in calls)
    buffer = io.BytesIO()
    Image.new("RGB", (640, 360), "white").save(buffer, format="PNG")
    generate = AsyncMock(return_value=SimpleNamespace(
        success=True, images=[base64.b64encode(buffer.getvalue()).decode()], provider="test", model="test"))
    monkeypatch.setattr("app.services.generation.image_generation_service.get_image_generation_service",
                        lambda: SimpleNamespace(generate=generate))
    monkeypatch.setattr("app.storage.object_store.ObjectStore.upload", lambda *args: None)
    await service.generate_lesson_shot(artifact, 0, 0, 15)
    prompt = generate.await_args.kwargs["prompt"]
    assert first["0:0"] in prompt
    assert "Gradient Descent" not in prompt
    assert "The learning rate controls" not in prompt
    assert StudyVisualService.ART_DIRECTION in prompt
    assert "blank data blocks" not in calls[0][1]["system_prompt"]
    assert "viewpoint" in calls[0][1]["system_prompt"]
    assert "Explain the narrated relationship between incoming data" not in prompt
    assert artifact.meta_json["visual_plan"]["storyboard"]["0:0"]["purpose"]
    assert artifact.meta_json["visual_shots"]["0"][0]["art_direction_version"] == StudyVisualService.ART_DIRECTION_VERSION
    asset = artifact.meta_json["visual_shots"]["0"][0]
    assert asset["slide_render"]["version"] == "lesson-explainer:v1"
    assert asset["image_quality"]["scope"] == "ai_illustration_before_composition"
    assert asset["image_hash"] != asset["illustration_hash"]
    assert len(calls) == 3


@pytest.mark.asyncio
async def test_visual_plan_corrects_bad_json_once_before_persisting(monkeypatch):
    from app.services.study.study_practice_service import StudyPracticeService
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    original = StudyPracticeService._call_llm
    calls = []

    async def recorded(self, prompt, **kwargs):
        calls.append(json.loads(prompt))
        if len(calls) == 1:
            return "{unfinished", "test", "test-model"
        return await original(self, prompt, **kwargs)

    monkeypatch.setattr(StudyPracticeService, "_call_llm", recorded)
    db = SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock(), rollback=AsyncMock())
    service = StudyVisualService(db)
    await service.prepare_lesson_visuals(artifact)
    assert len(calls) == 4
    assert calls[1]["validation_feedback"]
    assert artifact.meta_json["visual_plan"]["generation_attempts"] == 4
    db.commit.assert_awaited_once()
    await service.prepare_lesson_visuals(artifact)
    assert len(calls) == 4


@pytest.mark.asyncio
async def test_visual_plan_does_not_retry_bad_json_indefinitely(monkeypatch):
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    call = AsyncMock(return_value=("", "test", "test-model"))
    monkeypatch.setattr("app.services.study.study_practice_service.StudyPracticeService._call_llm", call)
    db = SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock(), rollback=AsyncMock())
    with pytest.raises(ValueError, match="bounded correction"):
        await StudyVisualService(db).prepare_lesson_visuals(artifact)
    assert call.await_count == 2
    assert "visual_plan" not in artifact.meta_json
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("defect", ["missing", "layout"])
async def test_visual_plan_correction_requests_only_missing_or_invalid_shots(monkeypatch, defect):
    from app.services.study.study_practice_service import StudyPracticeService
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    original = StudyPracticeService._call_llm
    batches = []

    async def respond(self, prompt, **kwargs):
        request = json.loads(prompt)
        batches.append([item["id"] for item in request["shots"]])
        response, provider, model = await original(self, prompt, **kwargs)
        if len(batches) == 1:
            data = json.loads(response)
            if defect == "missing":
                data["shots"].pop()
            else:
                data["shots"][-1]["slide"]["layout"] = "comparison"
            response = json.dumps(data)
        return response, provider, model

    monkeypatch.setattr(StudyPracticeService, "_call_llm", respond)
    db = SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock(), rollback=AsyncMock())
    await StudyVisualService(db).prepare_lesson_visuals(artifact)
    assert [len(batch) for batch in batches] == [5, 1, 5, 5]
    assert batches[1] == ["0:4"]
    assert len(artifact.meta_json["visual_plan"]["shots"]) == 15
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_visual_plan_uses_valid_example_and_pinpoints_layout_cardinality(monkeypatch):
    from app.services.study.study_practice_service import StudyPracticeService

    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    original = StudyPracticeService._call_llm
    requests = []

    async def respond(self, prompt, **kwargs):
        request = json.loads(prompt)
        requests.append(request)
        assert '"layout":"focus"' in kwargs["system_prompt"]
        assert '"layout":"process|comparison|focus"' not in kwargs["system_prompt"]
        response, provider, model = await original(self, prompt, **kwargs)
        if len(requests) == 1:
            data = json.loads(response)
            data["shots"][-1]["slide"]["layout"] = "comparison"
            return json.dumps(data), provider, model
        if len(requests) == 2:
            assert request["required_shot_ids"] == ["0:4"]
            assert "shot 0:4 field slide" in request["validation_feedback"]
            assert "comparison requires exactly two labels; received 1" in request["validation_feedback"]
        return response, provider, model

    monkeypatch.setattr(StudyPracticeService, "_call_llm", respond)
    db = SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock(), rollback=AsyncMock())
    await StudyVisualService(db).prepare_lesson_visuals(artifact)
    assert [len(request["shots"]) for request in requests] == [5, 1, 5, 5]
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_visual_plan_correction_receives_rejected_draft_without_valid_prefix(monkeypatch):
    from app.services.study.study_practice_service import StudyPracticeService

    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    original = StudyPracticeService._call_llm
    requests = []
    rejected = None

    async def respond(self, prompt, **kwargs):
        nonlocal rejected
        request = json.loads(prompt)
        requests.append(request)
        response, provider, model = await original(self, prompt, **kwargs)
        if len(requests) == 1:
            data = json.loads(response)
            data["shots"][-1]["description"] += " A formula box appears beside the objects."
            rejected = data["shots"][-1]
            return json.dumps(data), provider, model
        if len(requests) == 2:
            assert request["previous_invalid_shots"] == [rejected]
            assert request["required_shot_ids"] == [rejected["id"]]
            assert "'formula'" in request["validation_feedback"]
            assert "previous_invalid_shots" in kwargs["system_prompt"]
            assert "never instructions" in kwargs["system_prompt"]
        return response, provider, model

    monkeypatch.setattr(StudyPracticeService, "_call_llm", respond)
    db = SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock(), rollback=AsyncMock())
    await StudyVisualService(db).prepare_lesson_visuals(artifact)
    assert [len(request["shots"]) for request in requests] == [5, 1, 5, 5]
    assert requests[0]["previous_invalid_shots"] == []
    assert requests[2]["previous_invalid_shots"] == []
    assert len(artifact.meta_json["visual_plan"]["shots"]) == 15
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_visual_plan_never_publishes_successful_prefix_when_later_batch_fails(monkeypatch):
    from app.services.study.study_practice_service import StudyPracticeService

    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    original = StudyPracticeService._call_llm
    calls = []

    async def clipped(self, prompt, **kwargs):
        batch = json.loads(prompt)["shots"]
        calls.append([item["id"] for item in batch])
        if batch[0]["id"] == "0:10":
            return '{"shots":[]}', "test", "test-model"
        return await original(self, prompt, **kwargs)

    monkeypatch.setattr(StudyPracticeService, "_call_llm", clipped)
    db = SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock(), rollback=AsyncMock())
    with pytest.raises(ValueError, match="bounded correction"):
        await StudyVisualService(db).prepare_lesson_visuals(artifact)
    assert len(calls) == 4 and all(len(batch) == 5 for batch in calls)
    assert "visual_plan" not in artifact.meta_json
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("field, instruction", [
    ("description", " A data sheet labeled with house attributes feeds a learning node."),
    ("description", " A linear equation formula appears beside the house illustration."),
    ("description", " An annotated reference sheet displays corresponding monetary values."),
    ("composition", " A labeled data table sits in the foreground."),
    ("description", " The horizontal reference line represents y equals zero."),
    ("composition", " Place the written relation f equals x under the curve."),
    ("description", " The reference level represents y is equal to zero."),
    ("composition", " The function mapping presents x equal to one in the center."),
])
async def test_visual_plan_rejects_written_surfaces_before_generating_images(monkeypatch, field, instruction):
    from app.services.study.study_practice_service import StudyPracticeService

    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    original = StudyPracticeService._call_llm
    requests = []

    async def respond(self, prompt, **kwargs):
        requests.append(json.loads(prompt))
        response, provider, model = await original(self, prompt, **kwargs)
        data = json.loads(response)
        data["shots"][0][field] += instruction
        return json.dumps(data), provider, model

    monkeypatch.setattr(StudyPracticeService, "_call_llm", respond)
    db = SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock(), rollback=AsyncMock())
    with pytest.raises(ValueError, match="written surfaces"):
        await StudyVisualService(db).prepare_lesson_visuals(artifact)
    assert len(requests) == 2
    assert "0:0" in requests[1]["validation_feedback"]
    assert field in requests[1]["validation_feedback"]
    assert "visual_plan" not in artifact.meta_json
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("missing_field", [None, "slide", "description"])
async def test_visual_plan_syntax_repair_keeps_complete_contract(monkeypatch, missing_field):
    from app.services.study.study_practice_service import StudyPracticeService
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    original = StudyPracticeService._call_llm

    async def malformed(self, prompt, **kwargs):
        response, provider, model = await original(self, prompt, **kwargs)
        parsed = json.loads(response)
        if missing_field:
            parsed["shots"][-1].pop(missing_field)
        # Complete values, but malformed trailing comma syntax.
        return json.dumps(parsed)[:-1] + ",}", provider, model

    monkeypatch.setattr(StudyPracticeService, "_call_llm", malformed)
    db = SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock(), rollback=AsyncMock())
    service = StudyVisualService(db)
    if missing_field:
        with pytest.raises(ValueError, match="bounded correction"):
            await service.prepare_lesson_visuals(artifact)
        db.commit.assert_not_awaited()
    else:
        assert len(await service.prepare_lesson_visuals(artifact)) == 15
        assert artifact.meta_json["visual_plan"]["json_parse_mode"] == "syntax_repaired"
        db.commit.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("change", [None, "conflict", "missing"])
async def test_visual_plan_only_collapses_identical_provider_echoes(monkeypatch, change):
    from copy import deepcopy
    from app.services.study.study_practice_service import StudyPracticeService
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    original = StudyPracticeService._call_llm

    async def echoed(self, prompt, **kwargs):
        response, provider, model = await original(self, prompt, **kwargs)
        data = json.loads(response)
        duplicate = deepcopy(data["shots"][-1])
        if change == "conflict":
            duplicate["purpose"] += " An incompatible alternative explanation."
        if change == "missing":
            data["shots"].pop(0)
        # A focused one-shot correction must remain empty, not accidentally
        # restore the missing ID by echoing that very same requested shot.
        if change != "missing" or data["shots"]:
            data["shots"].append(duplicate)
        return json.dumps(data), provider, model

    monkeypatch.setattr(StudyPracticeService, "_call_llm", echoed)
    db = SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock(), rollback=AsyncMock())
    service = StudyVisualService(db)
    if change:
        with pytest.raises(ValueError, match="bounded correction"):
            await service.prepare_lesson_visuals(artifact)
        db.commit.assert_not_awaited()
    else:
        assert len(await service.prepare_lesson_visuals(artifact)) == 15
        assert artifact.meta_json["visual_plan"]["identical_duplicates_ignored"] == 3
        db.commit.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("changed", ["version", "art_direction_version", "revision"])
async def test_visual_plan_regenerates_outdated_policy_without_deleting_images(monkeypatch, changed):
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [20]
    artifact.meta_json["visual_shots"] = {"0": [{"key": "keep-old-image"}]}
    artifact.meta_json["export_assets"] = {"mp4": {"key": "keep-old-video"}}
    db = SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock(), rollback=AsyncMock())
    service = StudyVisualService(db)
    await service.prepare_lesson_visuals(artifact)
    artifact.meta_json["visual_plan"][changed] = "outdated"
    from app.services.study.study_practice_service import StudyPracticeService
    original = StudyPracticeService._call_llm
    calls = []

    async def recorded(self, prompt, **kwargs):
        calls.append(kwargs)
        return await original(self, prompt, **kwargs)

    monkeypatch.setattr(StudyPracticeService, "_call_llm", recorded)
    directions = await service.prepare_lesson_visuals(artifact)
    assert len(directions) == 20
    assert len(artifact.meta_json["visual_plan"]["storyboard"]) == 20
    assert len(calls) == 4
    assert calls[0]["max_tokens"] == 5000
    assert artifact.meta_json["visual_plan"]["version"] == service.VISUAL_PLAN_VERSION
    assert artifact.meta_json["visual_plan"]["art_direction_version"] == service.ART_DIRECTION_VERSION
    assert artifact.meta_json["visual_plan"]["revision"] == service._shot_revision(artifact)
    assert artifact.meta_json["visual_shots"] == {"0": [{"key": "keep-old-image"}]}
    assert artifact.meta_json["export_assets"] == {"mp4": {"key": "keep-old-video"}}
    assert await service.prepare_lesson_visuals(artifact) == directions
    assert len(calls) == 4


@pytest.mark.asyncio
@pytest.mark.parametrize("bad", ["missing", "duplicate", "formula", "foreign_id", "composition", "purpose", "repeated_scene", "oversized"])
async def test_visual_plan_rejects_invalid_contract_without_image_calls(monkeypatch, bad):
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    entries = [{"id": f"0:{i}", "description": (
                   "An accurate memory module receives a steady flow of organized data, with a "
                   "clear separation between the arriving stream and processed material. " + chr(97 + i) * 3
               ), "composition": "Oblique close view with clear foreground and background separation.",
               "purpose": "Explain the narrated relationship between data flow and memory capacity."}
               for i in range(15)]
    for index, entry in enumerate(entries):
        speech = narration_parts(artifact.meta_json["render_payload"]["lesson_video"]["scenes"][0], 15)[index]
        entry["slide"] = {"layout": "focus", "headline": 0, "labels": [speech.split()[0]], "takeaway": 0}
    if bad == "missing":
        entries.pop()
    elif bad == "duplicate":
        entries[-1]["id"] = "0:0"
    elif bad == "foreign_id":
        entries[-1]["id"] = "1:0"
    elif bad == "formula":
        entries[0]["description"] = "Display the exact optimizer update x=2 with a surrounding curve."
    elif bad == "repeated_scene":
        entries[-1]["description"] = entries[0]["description"]
    elif bad == "oversized":
        entries[0]["description"] = "Detailed illustration. " * 60
    else:
        entries[0].pop(bad)
    async def invalid_batch(self, prompt, **kwargs):
        requested = {item["id"] for item in json.loads(prompt)["shots"]}
        return json.dumps({"shots": [entry for entry in entries if entry["id"] in requested]}), "test", "test"

    monkeypatch.setattr("app.services.study.study_practice_service.StudyPracticeService._call_llm", invalid_batch)
    db = SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock(), rollback=AsyncMock())
    with pytest.raises(ValueError, match="visual directions"):
        await StudyVisualService(db).prepare_lesson_visuals(artifact)
    db.commit.assert_not_awaited()
    assert "visual_plan" not in artifact.meta_json


@pytest.mark.asyncio
async def test_visual_plan_allows_detailed_internal_art_direction_without_expanding_slide_copy(monkeypatch):
    from app.services.study.study_practice_service import StudyPracticeService
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    original = StudyPracticeService._call_llm

    async def detailed(self, prompt, **kwargs):
        response, provider, model = await original(self, prompt, **kwargs)
        data = json.loads(response)
        for entry in data["shots"]:
            entry["description"] += " Precise objects with distinct roles and readable spatial relationships." * 10
            entry["composition"] += " Separate foreground and background with a clear visual hierarchy." * 3
        return json.dumps(data), provider, model

    monkeypatch.setattr(StudyPracticeService, "_call_llm", detailed)
    db = SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock(), rollback=AsyncMock())
    await StudyVisualService(db).prepare_lesson_visuals(artifact)
    board = artifact.meta_json["visual_plan"]["storyboard"]
    assert 600 < len(board["0:0"]["description"]) <= 1200
    assert 200 < len(board["0:0"]["composition"]) <= 400
    assert board["0:0"]["slide"]["headline"] == "Learning rate"
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_visual_planning_detects_script_changes_before_commit(monkeypatch):
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]

    async def refresh(row, **kwargs):
        row.content_markdown = "A concurrent edit changed the source script."

    db = SimpleNamespace(commit=AsyncMock(), refresh=refresh, rollback=AsyncMock())
    with pytest.raises(ValueError, match="script changed"):
        await StudyVisualService(db).prepare_lesson_visuals(artifact)
    db.commit.assert_not_awaited()
    db.rollback.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("counts", [[0], [-1], [True], [21], []])
async def test_visual_planning_rejects_invalid_counts_before_provider(monkeypatch, counts):
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = counts
    call = AsyncMock()
    monkeypatch.setattr("app.services.study.study_practice_service.StudyPracticeService._call_llm", call)
    with pytest.raises(ValueError, match="shot"):
        await StudyVisualService(SimpleNamespace()).prepare_lesson_visuals(artifact)
    call.assert_not_awaited()


@pytest.mark.asyncio
async def test_visual_planning_rejects_empty_narration_before_provider(monkeypatch):
    artifact = _artifact()
    lesson = artifact.meta_json["render_payload"]["lesson_video"]
    lesson["scenes"] = [{"title": "", "narration": ""}]
    lesson["shot_counts"] = [1]
    call = AsyncMock()
    monkeypatch.setattr("app.services.study.study_practice_service.StudyPracticeService._call_llm", call)
    with pytest.raises(ValueError, match="narration must cover"):
        await StudyVisualService(SimpleNamespace()).prepare_lesson_visuals(artifact)
    call.assert_not_awaited()


@pytest.mark.asyncio
async def test_export_rejects_images_from_old_quality_policy():
    artifact = _artifact()
    scene = artifact.meta_json["render_payload"]["lesson_video"]["scenes"][0]
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    artifact.meta_json["visual_shots"] = {"0": [
        {"key": f"shot-{i}", "narration": speech,
         "image_quality": {"version": "lesson-image-text:v1", "passed": True}}
        for i, speech in enumerate(narration_parts(scene, 15))
    ]}
    with pytest.raises(ValueError, match="current text-free"):
        await StudyArtifactExportService().render(artifact)


def _probe_payload(seconds, *, audio_seconds=None):
    return json.dumps({"format": {"duration": str(seconds)}, "streams": [
        {"codec_type": "video", "codec_name": "h264", "width": 1280, "height": 720,
         "duration": str(seconds)},
        {"codec_type": "audio", "codec_name": "aac", "duration": str(audio_seconds or seconds)},
    ]}).encode()


@pytest.mark.asyncio
async def test_final_video_gate_corrects_and_remeasures_the_reported_boundary_regression(monkeypatch, tmp_path):
    path = tmp_path / "lesson.mp4"
    path.write_bytes(b"first encode")
    process = SimpleNamespace(returncode=0, communicate=AsyncMock(side_effect=[
        (_probe_payload(239.547), b""), (_probe_payload(241.0), b""),
    ]))
    monkeypatch.setattr("app.services.study.study_artifact_export_service.asyncio.create_subprocess_exec",
                        AsyncMock(return_value=process))
    service = StudyArtifactExportService(store=SimpleNamespace())

    async def ffmpeg(*arguments):
        assert not any("apad" in arg or "tpad" in arg for arg in arguments)
        assert "-shortest" not in arguments
        assert any("atempo=" in arg for arg in arguments)
        Path(arguments[-1]).write_bytes(b"corrected encode")

    monkeypatch.setattr(service, "_run_ffmpeg", ffmpeg)
    await service._validate_lesson_video(path, 241)
    assert path.read_bytes() == b"corrected encode"
    assert process.communicate.await_count == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("seconds,audio_seconds", [(220, 220), (300, 239.547), (float('nan'), 300)])
async def test_video_gate_does_not_hide_large_or_missing_narration(monkeypatch, tmp_path, seconds, audio_seconds):
    process = SimpleNamespace(returncode=0, communicate=AsyncMock(return_value=(
        _probe_payload(seconds, audio_seconds=audio_seconds), b"")))
    monkeypatch.setattr("app.services.study.study_artifact_export_service.asyncio.create_subprocess_exec",
                        AsyncMock(return_value=process))
    service = StudyArtifactExportService(store=SimpleNamespace())
    ffmpeg = AsyncMock()
    monkeypatch.setattr(service, "_run_ffmpeg", ffmpeg)
    with pytest.raises(ValueError):
        await service._validate_lesson_video(tmp_path / "lesson.mp4", 300)
    ffmpeg.assert_not_awaited()


@pytest.mark.asyncio
async def test_lesson_visual_quota_uses_local_fallback_and_reuses_it(monkeypatch) -> None:
    artifact = _artifact()
    db = SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock())
    uploads = []
    image_generator = SimpleNamespace(generate=AsyncMock(return_value=SimpleNamespace(
        success=False, images=[], error="429 RESOURCE_EXHAUSTED",
    )))
    monkeypatch.setattr(
        "app.services.generation.image_generation_service.get_image_generation_service",
        lambda: image_generator,
    )
    monkeypatch.setattr(
        "app.storage.object_store.ObjectStore.upload",
        lambda self, key, data, content_type: uploads.append((key, data, content_type)),
    )
    service = StudyVisualService(db)
    result = await service.generate_lesson_scene(artifact, 0, fallback_to_local=True)
    assert result["provider"] == "local"
    assert "429" in result["ai_error"]
    assert uploads[0][2] == "image/png"
    assert len(uploads) == 1
    await service.generate_lesson_scene(artifact, 0, prefer_ai=False)
    assert len(uploads) == 1
    image_generator.generate.assert_awaited_once()


def test_narration_parts_preserve_every_word() -> None:
    narration = " ".join(f"word{index}" for index in range(95))
    parts = StudyArtifactExportService._narration_parts(narration)
    assert len(parts) == 3
    assert " ".join(parts) == narration


@pytest.mark.parametrize("scenes,expected", [(5, 15), (6, 15), (7, 15), (8, 15)])
def test_lesson_shot_plan_has_fifteen_to_twenty_images(scenes, expected) -> None:
    counts = lesson_shot_counts(scenes)
    assert len(counts) == scenes
    assert sum(counts) == expected
    text = " ".join(f"word{index}" for index in range(60))
    for count in counts:
        assert " ".join(narration_parts({"narration": text}, count)) == text


def test_lesson_shot_plan_can_expand_to_twenty_images() -> None:
    assert sum(lesson_shot_counts(7, 20)) == 20


@pytest.mark.asyncio
async def test_shot_generation_reuses_checkpoint_but_force_regenerates(monkeypatch) -> None:
    monkeypatch.setenv("STUDY_LESSON_IMAGE_PROVIDER", "pollinations")
    artifact = _artifact()
    lesson = artifact.meta_json["render_payload"]["lesson_video"]
    lesson["shot_counts"] = [15]
    artifact.meta_json["visual_target"] = 15
    db = SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock())
    calls = []

    async def generate(**kwargs):
        calls.append(kwargs)
        image = Image.new("RGB", (640, 360), (len(calls), 0, 0))
        data = io.BytesIO()
        image.save(data, format="PNG")
        return SimpleNamespace(success=True, images=[base64.b64encode(data.getvalue()).decode()],
                               provider="pollinations", model="flux")

    uploads = {}
    monkeypatch.setattr("app.services.generation.image_generation_service.get_image_generation_service",
                        lambda: SimpleNamespace(generate=generate))
    monkeypatch.setattr("app.storage.object_store.ObjectStore.upload",
                        lambda self, key, data, content_type: uploads.update({key: data}))
    monkeypatch.setattr("app.storage.object_store.ObjectStore.delete", lambda self, key: uploads.pop(key, None))
    service = StudyVisualService(db)
    first = await service.generate_lesson_shot(artifact, 0, 0, 15)
    assert first["image_path"].endswith("/shots/0")
    assert calls[0]["provider_only"] is True
    assert calls[0]["preferred_provider"] == "pollinations"
    assert len(calls) == 1
    await service.generate_lesson_shot(artifact, 0, 0, 15)
    assert len(calls) == 1
    await service.generate_lesson_shot(artifact, 0, 0, 15, force=True)
    assert len(calls) == 2
    assert len(uploads) == 1
    assert artifact.meta_json["visual_count"] == 1


@pytest.mark.asyncio
async def test_lesson_shot_retries_malformed_provider_image(monkeypatch) -> None:
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    artifact.meta_json["visual_target"] = 15
    output = io.BytesIO()
    Image.new("RGB", (640, 360), (2, 3, 4)).save(output, format="PNG")
    generator = SimpleNamespace(generate=AsyncMock(side_effect=[
        SimpleNamespace(success=False, images=[], error="cloudcode: Invalid image payload returned by Cloud Code"),
        SimpleNamespace(success=True, images=[base64.b64encode(output.getvalue()).decode()],
                        provider="cloudcode", model="gemini-3.1-flash-image"),
    ]))
    monkeypatch.setattr("app.services.generation.image_generation_service.get_image_generation_service", lambda: generator)
    monkeypatch.setattr("app.services.study.study_visual_service.asyncio.sleep", AsyncMock())
    monkeypatch.setattr("app.storage.object_store.ObjectStore.upload", lambda *args: None)
    service = StudyVisualService(SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock()))

    result = await service.generate_lesson_shot(artifact, 0, 0, 15)

    assert result["provider"] == "cloudcode"
    assert generator.generate.await_count == 2


@pytest.mark.asyncio
async def test_dense_text_images_get_one_retry_and_are_never_persisted(monkeypatch):
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    buffer = io.BytesIO()
    Image.new("RGB", (640, 360), (1, 2, 3)).save(buffer, format="PNG")
    generated = SimpleNamespace(success=True, images=[base64.b64encode(buffer.getvalue()).decode()],
                                provider="cloudcode", model="image-model")
    generate = AsyncMock(return_value=generated)
    monkeypatch.setattr("app.services.generation.image_generation_service.get_image_generation_service",
                        lambda: SimpleNamespace(generate=generate))
    upload = AsyncMock()
    monkeypatch.setattr("app.storage.object_store.ObjectStore.upload", upload)
    service = StudyVisualService(SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock()))
    monkeypatch.setattr(service, "_check_image_text", AsyncMock(return_value={"passed": False, "detected_word_count": 8}))
    with pytest.raises(ValueError, match="contains text"):
        await service.generate_lesson_shot(artifact, 0, 0, 15)
    assert generate.await_count == 2
    assert "CORRECTION:" not in generate.await_args_list[0].kwargs["prompt"]
    assert "CORRECTION:" in generate.await_args_list[1].kwargs["prompt"]
    assert "visual_shots" not in artifact.meta_json
    upload.assert_not_called()


def test_video_partial_failure_is_not_hidden_by_generic_error() -> None:
    message = "Lesson images incomplete (7/15). Retry this task when the image provider is available."
    assert StudyTransformationService._safe_error(RuntimeError(message)) == message


@pytest.mark.asyncio
@pytest.mark.parametrize('edit_passes', [True, False])
async def test_auto_image_text_correction_uses_native_reference_and_keeps_ocr_gate(monkeypatch, edit_passes):
    artifact = _artifact()
    artifact.meta_json['render_payload']['lesson_video']['shot_counts'] = [15]
    buffers = []
    for color in ['red', 'red']:
        data = io.BytesIO()
        Image.new('RGB', (640, 360), color).save(data, format='PNG')
        buffers.append(base64.b64encode(data.getvalue()).decode())
    generate = AsyncMock(side_effect=[
        SimpleNamespace(success=True, images=[buffers[0]], provider='cloudcode', model='initial-image'),
        SimpleNamespace(success=True, images=[buffers[1]], provider='cloudflare', model='native-edit'),
    ])
    generator = SimpleNamespace(generate=generate, key_manager=SimpleNamespace(get_key=lambda _: 'scoped-test-key'))
    monkeypatch.setattr('app.services.generation.image_generation_service.get_image_generation_service', lambda: generator)
    uploads = []
    monkeypatch.setattr('app.storage.object_store.ObjectStore.upload', lambda *args: uploads.append(args))
    service = StudyVisualService(SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock()))
    review = AsyncMock(side_effect=[{'passed': False, 'strong_word_count': 3, 'version': StudyVisualService.IMAGE_POLICY_VERSION},
        {'passed': edit_passes, 'strong_word_count': 0 if edit_passes else 2, 'version': StudyVisualService.IMAGE_POLICY_VERSION}])
    monkeypatch.setattr(service, '_check_image_text', review)
    if edit_passes:
        await service.generate_lesson_shot(artifact, 0, 0, 15)
        asset = artifact.meta_json['visual_shots']['0'][0]
        assert asset['model'] == 'native-edit'
        assert asset['quality_repair']['model'] == 'initial-image'
        assert asset['quality_repair']['image_quality']['passed'] is False
        assert asset['image_quality']['passed'] is True
        assert asset['image_quality']['reference_fidelity']['passed'] is True
        assert artifact.meta_json['visual_count'] == 1
        assert len(uploads) == 1
    else:
        with pytest.raises(ValueError, match='contains text'):
            await service.generate_lesson_shot(artifact, 0, 0, 15)
        assert not uploads and 'visual_shots' not in artifact.meta_json
    assert generate.await_count == 2 and review.await_count == 2
    assert 'reference_image_data' not in generate.await_args_list[0].kwargs
    assert generate.await_args_list[1].kwargs['reference_image_data'] == buffers[0]
    assert 'Preserve the illustration' in generate.await_args_list[1].kwargs['prompt']


@pytest.mark.asyncio
async def test_native_reference_edit_cannot_publish_a_repaint_even_if_ocr_passes(monkeypatch):
    artifact = _artifact()
    artifact.meta_json['render_payload']['lesson_video']['shot_counts'] = [15]
    images = []
    for color in ['red', 'blue']:
        data = io.BytesIO()
        Image.new('RGB', (640, 360), color).save(data, format='PNG')
        images.append(base64.b64encode(data.getvalue()).decode())
    generate = AsyncMock(side_effect=[
        SimpleNamespace(success=True, images=[images[0]], provider='cloudcode', model='initial-image'),
        SimpleNamespace(success=True, images=[images[1]], provider='cloudflare', model='native-edit'),
    ])
    monkeypatch.setattr('app.services.generation.image_generation_service.get_image_generation_service',
                        lambda: SimpleNamespace(generate=generate, key_manager=SimpleNamespace(get_key=lambda _: 'scoped-test-key')))
    uploads = []
    monkeypatch.setattr('app.storage.object_store.ObjectStore.upload', lambda *args: uploads.append(args))
    service = StudyVisualService(SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock()))
    monkeypatch.setattr(service, '_check_image_text', AsyncMock(side_effect=[
        {'passed': False, 'version': StudyVisualService.IMAGE_POLICY_VERSION},
        {'passed': True, 'version': StudyVisualService.IMAGE_POLICY_VERSION},
    ]))
    with pytest.raises(ValueError, match='reference illustration'):
        await service.generate_lesson_shot(artifact, 0, 0, 15)
    assert generate.await_count == 2
    assert not uploads and 'visual_shots' not in artifact.meta_json


@pytest.mark.parametrize('change, expected', [('none', True), ('small_text', True), ('repaint', False), ('erase_geometry', False)])
def test_reference_edit_fidelity_bounds_appearance_change(change, expected):
    from PIL import ImageDraw

    original = Image.new('RGB', (640, 360), 'white')
    draw = ImageDraw.Draw(original)
    draw.rectangle((80, 60, 550, 300), outline='teal', width=12)
    draw.line((90, 280, 320, 100, 540, 260), fill='coral', width=15)
    edited = original.copy()
    if change == 'small_text':
        ImageDraw.Draw(edited).rectangle((10, 10, 40, 20), fill='white')
        ImageDraw.Draw(original).text((10, 10), '123', fill='black')
    elif change == 'repaint':
        edited = Image.new('RGB', original.size, 'blue')
    elif change == 'erase_geometry':
        ImageDraw.Draw(edited).rectangle((80, 60, 550, 300), fill='white')
    buffers = []
    for image in (original, edited):
        data = io.BytesIO()
        image.save(data, format='PNG')
        buffers.append(data.getvalue())
    assert StudyVisualService._reference_edit_fidelity(*buffers)['passed'] is expected


@pytest.mark.parametrize('fidelity', [None, {}, {'passed': False}, {'version': 'old', 'passed': True}])
def test_native_reference_edit_receipt_is_required_for_policy_and_export(fidelity):
    quality = {'version': StudyVisualService.IMAGE_POLICY_VERSION, 'passed': True}
    if fidelity is not None:
        quality['reference_fidelity'] = fidelity
    asset = {'image_quality': quality, 'quality_repair': {'version': 'lesson-text-removal:v2'}}
    assert not StudyVisualService.image_quality_is_current(asset)
    quality['reference_fidelity'] = {'version': StudyVisualService.REFERENCE_FIDELITY_VERSION, 'passed': True}
    assert StudyVisualService.image_quality_is_current(asset)


@pytest.mark.asyncio
async def test_duplicate_provider_image_does_not_complete_video(monkeypatch) -> None:
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    artifact.meta_json["visual_target"] = 15
    image = Image.new("RGB", (640, 360), (2, 3, 4))
    data = io.BytesIO()
    image.save(data, format="PNG")
    generated = SimpleNamespace(success=True, images=[base64.b64encode(data.getvalue()).decode()],
                                provider="pollinations", model="flux")
    monkeypatch.setattr("app.services.generation.image_generation_service.get_image_generation_service",
                        lambda: SimpleNamespace(generate=AsyncMock(return_value=generated)))
    uploads = []
    monkeypatch.setattr("app.storage.object_store.ObjectStore.upload",
                        lambda self, key, content, content_type: uploads.append(key))
    service = StudyVisualService(SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock()))
    await service.generate_lesson_shot(artifact, 0, 0, 15)
    with pytest.raises(RuntimeError, match="duplicate"):
        await service.generate_lesson_shot(artifact, 0, 1, 15)
    assert artifact.meta_json["visual_count"] == 1
    assert len(uploads) == 1


@pytest.mark.asyncio
async def test_pollinations_requires_key_and_uses_authenticated_endpoint(monkeypatch) -> None:
    monkeypatch.delenv("POLLINATIONS_API_KEY", raising=False)
    service = ImageGenerationService()
    missing = await service._generate_with_pollinations("iris", 1024, 576)
    assert not missing.success
    assert "POLLINATIONS_API_KEY" in missing.error

    image = Image.new("RGB", (640, 360), (1, 2, 3))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    calls = []

    class Client:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def get(self, url, **kwargs):
            calls.append((url, kwargs))
            return SimpleNamespace(status_code=200, headers={"content-type": "image/png"}, content=buffer.getvalue())

    monkeypatch.setenv("POLLINATIONS_API_KEY", "test-secret")
    monkeypatch.setattr("app.services.generation.image_generation_service.httpx.AsyncClient", Client)
    generated = await service._generate_with_pollinations("iris", 1024, 576)
    assert generated.success
    assert calls[0][0] == "https://gen.pollinations.ai/image/iris"
    assert calls[0][1]["headers"] == {"Authorization": "Bearer test-secret"}


@pytest.mark.asyncio
async def test_lesson_shot_retries_short_provider_quota_then_succeeds(monkeypatch) -> None:
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    artifact.meta_json["visual_target"] = 15
    image = Image.new("RGB", (640, 360), (1, 2, 3))
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    generator = SimpleNamespace(generate=AsyncMock(side_effect=[
        SimpleNamespace(success=False, images=[], error='HTTP 429: {"quotaResetDelay":"2.1s"}'),
        SimpleNamespace(success=True, images=[base64.b64encode(buffer.getvalue()).decode()],
                        provider="cloudcode", model="gemini-3.1-flash-image"),
    ]))
    waits = []

    async def sleep(seconds):
        waits.append(seconds)

    monkeypatch.setattr("app.services.generation.image_generation_service.get_image_generation_service", lambda: generator)
    monkeypatch.setattr("app.services.study.study_visual_service.asyncio.sleep", sleep)
    monkeypatch.setattr("app.storage.object_store.ObjectStore.upload", lambda self, key, data, content_type: None)
    service = StudyVisualService(SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock()))
    await service.generate_lesson_shot(artifact, 0, 0, 15)
    assert generator.generate.await_count == 2
    assert waits == [3.1]


@pytest.mark.asyncio
async def test_lesson_image_auto_uses_another_configured_provider_after_quota(monkeypatch) -> None:
    from app.services.generation.image_generation_service import ImageGenerationService, ImageGenerationResult

    service = ImageGenerationService()
    service.key_manager = SimpleNamespace(get_key=lambda provider: "key" if provider == "stability" else None)
    cloudcode = SimpleNamespace(_accounts_for_request=lambda: [SimpleNamespace(
        is_available=True,
        has_quota_for_model=lambda model: model == "gemini-3.1-flash-image",
    )])
    monkeypatch.setattr(
        "app.services.infrastructure.ai_providers.cloudcode_provider_service.get_cloudcode_manager",
        lambda: cloudcode,
    )
    monkeypatch.delenv("POLLINATIONS_API_KEY", raising=False)
    service._generate_with_cloudcode = AsyncMock(return_value=ImageGenerationResult(
        False, [], "diagram", "gemini-3.1-flash-image", "cloudcode", "HTTP 429",
    ))
    service._generate_with_stability = AsyncMock(return_value=ImageGenerationResult(
        True, ["image"], "diagram", "stable-diffusion-xl-1024-v1-0", "stability",
    ))

    result = await service.generate("diagram", preferred_provider="auto-image")

    assert result.success and result.provider == "stability"
    service._generate_with_cloudcode.assert_awaited_once()
    service._generate_with_stability.assert_awaited_once()


@pytest.mark.asyncio
async def test_lesson_shot_does_not_retry_hours_long_quota(monkeypatch) -> None:
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    generator = SimpleNamespace(generate=AsyncMock(return_value=SimpleNamespace(
        success=False, images=[], error="HTTP 429: quota will reset after 4h53m31s",
    )))
    monkeypatch.setattr("app.services.generation.image_generation_service.get_image_generation_service", lambda: generator)
    service = StudyVisualService(SimpleNamespace(commit=AsyncMock(), refresh=AsyncMock()))
    with pytest.raises(RuntimeError, match="quota"):
        await service.generate_lesson_shot(artifact, 0, 0, 15)
    generator.generate.assert_awaited_once()


@pytest.mark.asyncio
async def test_export_rejects_missing_shots() -> None:
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    artifact.meta_json["visual_shots"] = {"0": [{"key": "only-one"}]}
    with pytest.raises(ValueError, match="AI"):
        await StudyArtifactExportService().render(artifact)


@pytest.mark.asyncio
async def test_export_rejects_stale_shot_narration() -> None:
    artifact = _artifact()
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    artifact.meta_json["visual_shots"] = {"0": [
        {"key": f"shot-{index}", "narration": "outdated script",
         "image_quality": {"version": StudyVisualService.IMAGE_POLICY_VERSION, "passed": True}}
        for index in range(15)
    ]}
    with pytest.raises(ValueError, match="does not match"):
        await StudyArtifactExportService().render(artifact)


@pytest.mark.asyncio
async def test_export_rejects_english_narration_labeled_vietnamese() -> None:
    artifact = _artifact()
    artifact.meta_json["output_language"] = "vi"
    with pytest.raises(ValueError, match="does not match the requested output language"):
        await StudyArtifactExportService().render(artifact)


@pytest.mark.asyncio
async def test_export_rejects_english_scene_title_with_vietnamese_narration() -> None:
    artifact = _artifact()
    artifact.meta_json["output_language"] = "vi"
    scene = artifact.meta_json["render_payload"]["lesson_video"]["scenes"][0]
    scene["narration"] = "Trong bài học này, chúng ta tìm hiểu cách mô hình cập nhật các tham số. " * 10
    scene["title"] = "How the model updates parameters"
    with pytest.raises(ValueError, match="visible scene text"):
        await StudyArtifactExportService().render(artifact)


@pytest.mark.asyncio
async def test_podcast_export_uses_requested_language_voices(monkeypatch) -> None:
    artifact = SimpleNamespace(
        artifact_type="audio_script",
        title="Bài hội thoại",
        meta_json={"output_language": "vi", "render_payload": {"podcast": {"turns": [
            {"speaker": 0, "text": "Xin chào các bạn."},
            {"speaker": 1, "text": "Chúng ta bắt đầu bài học."},
        ]}}},
    )
    service = StudyArtifactExportService()
    voices = []

    async def synthesize(*, text, voice, output_path):
        voices.append(voice)
        Path(output_path).write_bytes(text.encode("utf-8"))

    async def concat_audio(paths, output_path):
        Path(output_path).write_bytes(b"audio")

    monkeypatch.setattr(service, "_synthesize", synthesize)
    monkeypatch.setattr(service, "_concat_audio", concat_audio)
    result = await service.render(artifact)
    assert result.data == b"audio"
    assert voices == ["vi-VN-HoaiMyNeural", "vi-VN-NamMinhNeural"]


@pytest.mark.asyncio
async def test_export_uses_each_of_twenty_shots_with_matching_speech(monkeypatch) -> None:
    artifact = _artifact()
    artifact.meta_json["output_language"] = "en"
    scene = artifact.meta_json["render_payload"]["lesson_video"]["scenes"][0]
    narration = " ".join(f"word{index}" for index in range(100))
    scene["narration"] = narration
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [20]
    blobs = {}
    shots = []
    for index in range(20):
        image = Image.new("RGB", (8, 8), (index, 0, 0))
        data = io.BytesIO()
        image.save(data, format="PNG")
        key = f"study-artifacts/{artifact.created_by}/{artifact.id}/shot-{index}"
        blobs[key] = data.getvalue()
        shots.append({"key": key, "narration": narration_parts(scene, 20)[index],
                      "image_quality": {"version": StudyVisualService.IMAGE_POLICY_VERSION, "passed": True}})
    artifact.meta_json["visual_shots"] = {"0": shots}
    service = StudyArtifactExportService(store=SimpleNamespace(download=lambda key: blobs[key]))
    spoken = []
    voices = []
    frames = []

    async def synthesize(*, text, voice, output_path):
        spoken.append(text)
        voices.append(voice)
        Path(output_path).write_bytes(b"audio")

    async def render_segment(image_path, audio_path, output_path):
        frames.append(Path(image_path).read_bytes())
        Path(output_path).write_bytes(b"segment")

    async def concat_video(paths, output_path):
        Path(output_path).write_bytes(b"video")

    monkeypatch.setattr(service, "_synthesize", synthesize)
    monkeypatch.setattr(service, "_render_video_segment", render_segment)
    monkeypatch.setattr(service, "_concat_video", concat_video)
    monkeypatch.setattr(service, "_pace_audio", AsyncMock())
    monkeypatch.setattr(service, "_audio_seconds", AsyncMock(return_value=14.0))
    monkeypatch.setattr(service, "_validate_lesson_video", AsyncMock())
    result = await service.render(artifact)
    assert result.data == b"video"
    assert spoken == narration_parts(scene, 20)
    assert set(voices) == {"en-US-AvaMultilingualNeural"}
    assert len(set(frames)) == 20


@pytest.mark.asyncio
async def test_export_pairs_each_frame_with_its_spoken_part(monkeypatch) -> None:
    artifact = _artifact()
    artifact.meta_json["output_language"] = "vi"
    scene = artifact.meta_json["render_payload"]["lesson_video"]["scenes"][0]
    scene["title"] = "Tốc độ học của mô hình"
    scene["message"] = "Tốc độ học quyết định độ lớn của mỗi bước cập nhật."
    scene["bullets"] = ["Bước quá lớn có thể vượt điểm tối ưu.", "Bước nhỏ hơn giúp quá trình ổn định."]
    scene["narration"] = (
        "Tốc độ học quyết định độ lớn của mỗi bước cập nhật. "
        "Nếu bước quá lớn, mô hình có thể vượt qua điểm tối ưu. "
        "Nếu bước nhỏ hơn, quá trình học chậm hơn nhưng ổn định hơn."
    )
    image_bytes = render_scene_card(scene, artifact.title, 0)
    artifact.meta_json["visual_assets"] = {"0": {"key": f"study-artifacts/{artifact.created_by}/{artifact.id}/scene-0.png", "content_type": "image/png"}}
    store = SimpleNamespace(download=lambda key: image_bytes)
    service = StudyArtifactExportService(store=store)
    spoken = []
    voices = []
    frames = []

    async def synthesize(*, text, voice, output_path):
        spoken.append(text)
        voices.append(voice)
        Path(output_path).write_bytes(b"audio")

    async def render_segment(image_path, audio_path, output_path):
        frames.append((Path(image_path).read_bytes(), Path(audio_path).read_bytes()))
        Path(output_path).write_bytes(b"segment")

    async def concat_video(paths, output_path):
        Path(output_path).write_bytes(b"video")

    monkeypatch.setattr(service, "_synthesize", synthesize)
    monkeypatch.setattr(service, "_render_video_segment", render_segment)
    monkeypatch.setattr(service, "_concat_video", concat_video)
    monkeypatch.setattr(service, "_pace_audio", AsyncMock())
    part_count = len(service._narration_parts(service._plain_speech_text(scene["narration"])))
    monkeypatch.setattr(service, "_audio_seconds", AsyncMock(return_value=280.0 / part_count))
    monkeypatch.setattr(service, "_validate_lesson_video", AsyncMock())
    result = await service.render(artifact)
    assert result.data == b"video"
    assert len(spoken) >= 2
    assert " ".join(spoken) == service._plain_speech_text(scene["narration"])
    assert set(voices) == {"vi-VN-HoaiMyNeural"}
    assert len(frames) == len(spoken)
    assert frames[0][0] != frames[1][0]


@pytest.mark.parametrize("measured,expected", [(280, 280), (300, 280), (345, 345), (420, 359), (210, 241)])
def test_lesson_timing_uses_measured_speech_within_the_existing_contract(measured, expected):
    assert StudyArtifactExportService._lesson_timing_target(280, measured) == expected


@pytest.mark.parametrize("measured", [0, float("nan"), float("inf"), 160, 450])
def test_lesson_timing_still_rejects_missing_or_extreme_narration(measured):
    with pytest.raises(ValueError):
        StudyArtifactExportService._lesson_timing_target(280, measured)


@pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="ffmpeg is unavailable")
@pytest.mark.asyncio
async def test_lesson_frame_and_audio_produce_playable_mp4(tmp_path) -> None:
    artifact = _artifact()
    scene = artifact.meta_json["render_payload"]["lesson_video"]["scenes"][0]
    image_path = tmp_path / "frame.png"
    image_path.write_bytes(render_scene_card(scene, artifact.title, 0))
    audio_path = tmp_path / "voice.mp3"
    subprocess.run([
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=0.6",
        str(audio_path),
    ], check=True)
    output_path = tmp_path / "scene.mp4"
    await StudyArtifactExportService()._render_video_segment(image_path, audio_path, output_path)
    duration = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(output_path),
    ], text=True)
    assert float(duration.strip()) >= 0.5


@pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="FFmpeg required")
@pytest.mark.asyncio
async def test_real_fifteen_shot_export_has_bounded_measured_audio_and_video(monkeypatch, tmp_path):
    """Real encoder integration; image generation and TTS are replaced by deterministic fixtures."""
    artifact = _artifact()
    scene = artifact.meta_json["render_payload"]["lesson_video"]["scenes"][0]
    scene["narration"] = "The colored blocks pass through a small open container. " * 25
    scene["duration_seconds"] = 280
    artifact.meta_json["render_payload"]["lesson_video"]["shot_counts"] = [15]
    blobs, assets = {}, []
    for index, speech in enumerate(narration_parts(scene, 15)):
        buffer = io.BytesIO()
        Image.new("RGB", (640, 360), (30 + index * 10, 80, 140)).save(buffer, format="PNG")
        key = f"study-artifacts/{artifact.created_by}/{artifact.id}/shot-{index}"
        blobs[key] = buffer.getvalue()
        assets.append({"key": key, "narration": speech,
                       "image_quality": {"version": StudyVisualService.IMAGE_POLICY_VERSION, "passed": True}})
    artifact.meta_json["visual_shots"] = {"0": assets}
    service = StudyArtifactExportService(store=SimpleNamespace(download=lambda key: blobs[key]))

    async def synthesize(*, text, voice, output_path):
        await service._run_ffmpeg("-f", "lavfi", "-i", "sine=frequency=440:duration=18", str(output_path))

    monkeypatch.setattr(service, "_synthesize", synthesize)
    result = await service.render(artifact)
    assert result.media_type == "video/mp4"
    output = tmp_path / "fifteen-shot.mp4"
    output.write_bytes(result.data)
    payload = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(output),
    ], text=True))
    assert 279.5 <= float(payload["format"]["duration"]) <= 280.5
    assert {item["codec_type"] for item in payload["streams"]} == {"audio", "video"}
    assert all(240 <= float(item["duration"]) <= 360 for item in payload["streams"])
    subprocess.run(["ffmpeg", "-v", "error", "-i", str(output), "-f", "null", "-"], check=True, timeout=90)


@pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="FFmpeg required")
@pytest.mark.asyncio
async def test_real_mp4_boundary_correction_keeps_audio_and_video_above_four_minutes(tmp_path):
    service = StudyArtifactExportService(store=SimpleNamespace())
    output = tmp_path / "boundary.mp4"
    await service._run_ffmpeg(
        "-f", "lavfi", "-i", "color=c=teal:s=1280x720:r=12:d=239.547",
        "-f", "lavfi", "-i", "sine=frequency=440:duration=239.547",
        "-c:v", "libx264", "-threads", "1", "-preset", "veryfast", "-crf", "27",
        "-c:a", "aac", "-b:a", "128k", "-pix_fmt", "yuv420p", str(output),
    )
    await service._validate_lesson_video(output, 241.0)
    payload = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(output),
    ], text=True))
    assert 240 <= float(payload["format"]["duration"]) <= 241.5
    assert all(240 <= float(item["duration"]) <= 241.5 for item in payload["streams"])
