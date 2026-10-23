import asyncio
import hashlib
import json
import os
import re
import subprocess
import shutil
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import UUID

import edge_tts
import httpx
import pytest
from aiohttp import ClientConnectionError, ClientResponseError, WSServerHandshakeError
from edge_tts.exceptions import NoAudioReceived

from app.services.study.study_artifact_export_service import StudyArtifactExportService


@pytest.fixture
def tts_service():
    return StudyArtifactExportService(store=SimpleNamespace())


@pytest.mark.parametrize("prompt,expected", [
    ("Podcast 5-7 phút", (300.0, 420.0)),
    ("A 5 minute dialogue", (300.0, 300.0)),
    ("Two speakers, 3 minutes", (180.0, 180.0)),
    ("Podcast 0-7 minutes", None),
    ("Podcast 7-5 minutes", None),
    ("A short podcast", None),
])
def test_requested_podcast_duration_is_explicit_and_bounded(prompt, expected):
    assert StudyArtifactExportService._podcast_duration_range(prompt) == expected


@pytest.mark.asyncio
@pytest.mark.parametrize("actual,target", [(149.0, 300.0), (400.0, 300.0), (0.0, 300.0), (30.0, 0.0)])
async def test_pacing_rejects_silence_padding_or_extreme_stretch(monkeypatch, tts_service, actual, target):
    monkeypatch.setattr(tts_service, "_audio_seconds", AsyncMock(return_value=actual))
    ffmpeg = AsyncMock()
    monkeypatch.setattr(tts_service, "_run_ffmpeg", ffmpeg)
    with pytest.raises(ValueError):
        await tts_service._pace_audio([Path("voice.mp3")], target)
    ffmpeg.assert_not_awaited()


@pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="FFmpeg required")
@pytest.mark.asyncio
async def test_measured_audio_pacing_matches_target_without_padding(tmp_path, tts_service):
    output = tmp_path / "voice.mp3"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi",
                    "-i", "sine=frequency=440:duration=4.2", str(output)], check=True)
    await tts_service._pace_audio([output], 5.0)
    measured = await tts_service._audio_seconds(output)
    assert 4.9 <= measured <= 5.15
    assert not output.with_name("voice-paced.mp3").exists()


@pytest.mark.asyncio
async def test_synthesis_preserves_long_text_and_publishes_only_completed_output(monkeypatch, tmp_path, tts_service):
    text = "Long narration. " * 1000
    output = tmp_path / "voice.mp3"
    output.write_bytes(b"previous export")

    async def save(path):
        assert Path(path) != output
        assert output.read_bytes() == b"previous export"
        Path(path).write_bytes(b"mock provider output")

    communicate = Mock(return_value=SimpleNamespace(save=AsyncMock(side_effect=save)))
    monkeypatch.setattr(edge_tts, "Communicate", communicate)
    await tts_service._synthesize(text=text, voice="vi-VN-HoaiMyNeural", output_path=output)
    communicate.assert_called_once_with(text=text, voice="vi-VN-HoaiMyNeural", rate="+8%")
    assert output.read_bytes() == b"mock provider output"
    assert not output.with_suffix(".mp3.part").exists()


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", [
    ClientConnectionError("connection lost"),
    asyncio.TimeoutError(),
    NoAudioReceived("no audio"),
    ClientResponseError(None, (), status=429),
    ClientResponseError(None, (), status=503),
])
async def test_synthesis_retries_transient_errors_with_fresh_client(monkeypatch, tmp_path, tts_service, failure):
    output = tmp_path / "voice.mp3"

    async def fail(path):
        Path(path).write_bytes(b"incomplete")
        raise failure

    async def succeed(path):
        assert not Path(path).exists()
        Path(path).write_bytes(b"mock provider output")

    communicate = Mock(side_effect=[
        SimpleNamespace(save=AsyncMock(side_effect=fail)),
        SimpleNamespace(save=AsyncMock(side_effect=succeed)),
    ])
    sleep = AsyncMock()
    monkeypatch.setattr(edge_tts, "Communicate", communicate)
    monkeypatch.setattr(asyncio, "sleep", sleep)
    await tts_service._synthesize(text="Narration", voice="vi-VN-HoaiMyNeural", output_path=output)
    assert communicate.call_count == 2
    sleep.assert_awaited_once_with(1)
    assert output.read_bytes() == b"mock provider output"


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["empty", "missing", "connection", "timeout"])
async def test_synthesis_bounds_retries_and_cleans_partial_output(monkeypatch, tmp_path, tts_service, failure):
    output = tmp_path / "voice.mp3"
    output.write_bytes(b"previous export")

    async def save(path):
        if failure == "empty":
            Path(path).touch()
        elif failure == "connection":
            Path(path).write_bytes(b"incomplete")
            raise ClientConnectionError("connection lost")
        elif failure == "timeout":
            Path(path).write_bytes(b"incomplete")
            await asyncio.Event().wait()

    communicate = Mock(side_effect=lambda **kwargs: SimpleNamespace(save=AsyncMock(side_effect=save)))
    monkeypatch.setattr(edge_tts, "Communicate", communicate)
    monkeypatch.setattr(asyncio, "sleep", AsyncMock())
    monkeypatch.setattr(tts_service, "TTS_ATTEMPT_TIMEOUT_SECONDS", 0.01)
    expected = {"connection": ClientConnectionError, "timeout": asyncio.TimeoutError}.get(failure, NoAudioReceived)
    with pytest.raises(expected):
        await tts_service._synthesize(text="Narration", voice="vi-VN-HoaiMyNeural", output_path=output)
    assert communicate.call_count == tts_service.TTS_MAX_ATTEMPTS
    assert output.read_bytes() == b"previous export"
    assert not output.with_suffix(".mp3.part").exists()


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [400, 401, 403, 404])
async def test_synthesis_does_not_retry_permanent_http_errors(monkeypatch, tmp_path, tts_service, status):
    failure = WSServerHandshakeError(None, (), status=status)
    communicate = Mock(return_value=SimpleNamespace(save=AsyncMock(side_effect=failure)))
    monkeypatch.setattr(edge_tts, "Communicate", communicate)
    expected = RuntimeError if status == 403 else ClientResponseError
    with pytest.raises(expected) as caught:
        await tts_service._synthesize(text="Narration", voice="vi-VN-HoaiMyNeural", output_path=tmp_path / "voice.mp3")
    if status == 403:
        assert "edge-tts>=7.3.1" in str(caught.value)
        assert caught.value.__cause__ is failure
    communicate.assert_called_once()


@pytest.mark.asyncio
async def test_synthesis_propagates_cancellation_without_retry(monkeypatch, tmp_path, tts_service):
    output = tmp_path / "voice.mp3"

    async def save(path):
        Path(path).write_bytes(b"incomplete")
        raise asyncio.CancelledError()

    communicate = Mock(return_value=SimpleNamespace(save=AsyncMock(side_effect=save)))
    monkeypatch.setattr(edge_tts, "Communicate", communicate)
    with pytest.raises(asyncio.CancelledError):
        await tts_service._synthesize(text="Narration", voice="vi-VN-HoaiMyNeural", output_path=output)
    communicate.assert_called_once()
    assert not output.exists()
    assert not output.with_suffix(".mp3.part").exists()


@pytest.mark.asyncio
@pytest.mark.skipif(os.getenv("FULL55_LIVE_AUDIO_EXPORT") != "1", reason="Explicit live provider/DB export opt-in required")
async def test_live_existing_huhuhu_podcast_export_and_download():
    from app.db.models import StudyArtifact, Workspace
    from app.db.session import AsyncSessionLocal
    from evaluation.upload_chat_e2e import DEFAULT_USER_ID, _auth

    artifact_id = UUID("fe1b2b78-0fbe-45ac-b58b-4a6d539dfaf7")
    async with AsyncSessionLocal() as db:
        artifact = await db.get(StudyArtifact, artifact_id)
        assert artifact is not None and artifact.created_by == DEFAULT_USER_ID
        assert artifact.artifact_type == "audio_script"
        workspace = await db.get(Workspace, artifact.workspace_id)
        assert workspace.name == "huhuhu"
        original_content = artifact.content_markdown
        original_payload = artifact.meta_json["render_payload"]
        turns = original_payload["podcast"]["turns"]
        assert len(turns) == 34

    headers = {"Authorization": f"Bearer {await _auth(DEFAULT_USER_ID)}"}
    base_url = os.getenv("FULL55_AUDIO_BASE_URL", "http://localhost:8000")
    async with httpx.AsyncClient(base_url=base_url, headers=headers, timeout=60) as client:
        queued = await client.post(f"/api/v1/study/artifacts/{artifact_id}/export")
        queued.raise_for_status()
        assert queued.status_code == 202
        deadline = time.monotonic() + 900
        while True:
            status = await client.get(f"/api/v1/study/artifacts/{artifact_id}/export/status")
            status.raise_for_status()
            state = status.json()
            assert state["status"] != "failed", state
            if state["download_ready"]:
                assert state["status"] == "completed"
                break
            assert time.monotonic() < deadline, state
            await asyncio.sleep(2)
        response = await client.get(f"/api/v1/study/artifacts/{artifact_id}/download")
        response.raise_for_status()
        assert response.headers["content-type"].startswith("audio/mpeg")
        assert ".mp3" in response.headers["content-disposition"]

    output_dir = Path("/tmp/full55-audio-export-20261018")
    output_dir.mkdir(exist_ok=True)
    output_path = output_dir / f"{artifact_id}.mp3"
    output_path.write_bytes(response.content)
    probe = await asyncio.to_thread(subprocess.run, [
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(output_path),
    ], capture_output=True, text=True, check=True, timeout=30)
    media = json.loads(probe.stdout)
    assert media["streams"][0]["codec_name"] == "mp3"
    assert float(media["format"]["duration"]) > 60
    decoded = await asyncio.to_thread(subprocess.run, [
        "ffmpeg", "-hide_banner", "-v", "info", "-i", str(output_path),
        "-af", "volumedetect", "-f", "null", "-",
    ], capture_output=True, text=True, check=True, timeout=60)
    mean_volume = re.search(r"mean_volume: (-?[\d.]+) dB", decoded.stderr)
    assert mean_volume and -70 < float(mean_volume.group(1)) < 0
    async with AsyncSessionLocal() as db:
        artifact = await db.get(StudyArtifact, artifact_id)
        assert artifact.content_markdown == original_content
        assert artifact.meta_json["render_payload"] == original_payload
        assert artifact.meta_json["export_jobs"]["mp3"]["status"] == "completed"
        job = artifact.meta_json["export_jobs"]["mp3"]
        assert job["task_id"]
        asset = artifact.meta_json["export_assets"]["mp3"]
    evidence = {
        "artifact_id": str(artifact_id), "owner": str(DEFAULT_USER_ID), "workspace": workspace.name,
        "execution": "POST export API, Celery study worker, status polling, authenticated download",
        "post_http_status": queued.status_code, "queued": queued.json(), "job": job,
        "turns": len(turns), "status": status.json(), "download_http_status": response.status_code,
        "content_type": response.headers["content-type"], "bytes": len(response.content),
        "sha256": hashlib.sha256(response.content).hexdigest(), "asset": asset,
        "ffprobe": media, "mean_volume_db": float(mean_volume.group(1)),
    }
    (output_dir / "evidence.json").write_text(json.dumps(evidence, indent=2), encoding="utf-8")
    print(json.dumps(evidence), flush=True)
