import io
import base64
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


def test_video_partial_failure_is_not_hidden_by_generic_error() -> None:
    message = "Lesson images incomplete (7/15). Retry this task when the image provider is available."
    assert StudyTransformationService._safe_error(RuntimeError(message)) == message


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
    service.key_manager = SimpleNamespace(get_key=lambda provider: "key" if provider == "huggingface" else None)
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
    service._generate_with_huggingface = AsyncMock(return_value=ImageGenerationResult(
        True, ["image"], "diagram", "sdxl", "huggingface",
    ))

    result = await service.generate("diagram", preferred_provider="auto-image")

    assert result.success and result.provider == "huggingface"
    service._generate_with_cloudcode.assert_awaited_once()
    service._generate_with_huggingface.assert_awaited_once()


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
        {"key": f"shot-{index}", "narration": "outdated script"} for index in range(15)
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
        key = f"shot-{index}"
        blobs[key] = data.getvalue()
        shots.append({"key": key, "narration": narration_parts(scene, 20)[index]})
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
    artifact.meta_json["visual_assets"] = {"0": {"key": "lesson/scene-0.png", "content_type": "image/png"}}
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
    result = await service.render(artifact)
    assert result.data == b"video"
    assert len(spoken) >= 2
    assert " ".join(spoken) == service._plain_speech_text(scene["narration"])
    assert set(voices) == {"vi-VN-HoaiMyNeural"}
    assert len(frames) == len(spoken)
    assert frames[0][0] != frames[1][0]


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
