import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest

from evaluation import study_all_types_e2e
from evaluation import study_media_export_e2e


def test_source_fingerprint_tracks_application_and_runner_content(tmp_path, monkeypatch):
    runner = tmp_path / "evaluation" / "study_all_types_e2e.py"
    runner.parent.mkdir()
    runner.write_text("runner", encoding="utf-8")
    application = tmp_path / "app" / "study.py"
    application.parent.mkdir()
    application.write_text("initial", encoding="utf-8")
    monkeypatch.setattr(study_all_types_e2e, "__file__", str(runner))
    first = study_all_types_e2e.source_fingerprint()
    assert len(first) == 64 and first == study_all_types_e2e.source_fingerprint()
    application.write_text("changed", encoding="utf-8")
    assert first != study_all_types_e2e.source_fingerprint()
    application.write_text("initial", encoding="utf-8")
    assert first == study_all_types_e2e.source_fingerprint()
    runner.write_text("runner changed", encoding="utf-8")
    assert first != study_all_types_e2e.source_fingerprint()


@pytest.mark.asyncio
async def test_study_resume_rejects_changed_model_or_instruction(tmp_path, monkeypatch):
    workspace, user = str(uuid4()), str(uuid4())
    output = tmp_path / "study.json"
    output.write_text(json.dumps({
        "workspace_id": workspace, "document_ids": ["source"], "run_label": "locked",
        "instruction": "original", "model_requested": "fixed-model", "output_language": "vi",
        "instructions_sha256": None, "source_fingerprint_start": "frozen", "results": {},
    }))
    monkeypatch.setattr(study_all_types_e2e, "_auth", AsyncMock(return_value="token"))
    with pytest.raises(ValueError, match="Resume configuration changed"):
        await study_all_types_e2e.run(SimpleNamespace(
            workspace_id=workspace, user_id=user, artifact_type=["summary"],
            document_id=["source"], output=str(output), run_label="locked",
            instruction="changed", model="fixed-model", output_language="vi",
        ))


@pytest.mark.asyncio
async def test_study_prompt_snapshot_requires_correct_language_and_all_tasks(tmp_path):
    snapshot = tmp_path / "prompts.json"
    args = SimpleNamespace(artifact_type=["summary"], instructions_file=str(snapshot), output_language="vi")
    snapshot.write_text(json.dumps({"language": "en", "instructions": {"summary": "Prompt"}}))
    with pytest.raises(ValueError, match="language"):
        await study_all_types_e2e.run(args)
    snapshot.write_text(json.dumps({"language": "vi", "instructions": {}}))
    with pytest.raises(ValueError, match="every requested task"):
        await study_all_types_e2e.run(args)


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["audio_script", "summary"])
async def test_media_probe_preserves_download_evidence_and_rejects_non_media(tmp_path, monkeypatch, kind):
    artifact_id = str(uuid4())
    requests = []

    def handler(request):
        requests.append(request.url.path)
        if request.url.path.endswith("/export"):
            return httpx.Response(202, json={"status": "completed", "download_ready": True})
        if request.url.path.endswith("/download"):
            return httpx.Response(200, content=b"example-mp3", headers={"content-type": "audio/mpeg"})
        return httpx.Response(200, json={"artifact_type": kind, "meta": {}})

    client_type = httpx.AsyncClient
    monkeypatch.setattr(study_media_export_e2e, "_auth", AsyncMock(return_value="sensitive-token"))
    monkeypatch.setattr(study_media_export_e2e.httpx, "AsyncClient", lambda **kwargs: client_type(
        **kwargs, transport=httpx.MockTransport(handler),
    ))

    def inspect_media(command, **kwargs):
        if command[0] == "ffprobe":
            return SimpleNamespace(stdout=json.dumps({"streams": [{"codec_type": "audio"}], "format": {"duration": "90"}}))
        return SimpleNamespace(returncode=0, stderr="mean_volume: -18.8 dB")

    monkeypatch.setattr(study_media_export_e2e.subprocess, "run", inspect_media)
    result = await study_media_export_e2e.run(SimpleNamespace(
        user_id=str(uuid4()), artifact_id=artifact_id, output_dir=str(tmp_path),
        base_url="http://example.test", timeout_seconds=10,
    ))
    assert "sensitive-token" not in (tmp_path / "evidence.json").read_text(encoding="utf-8")
    if kind == "audio_script":
        assert result["passed"] and result["checks"]["audible"]
        assert (tmp_path / f"{artifact_id}.mp3").read_bytes() == b"example-mp3"
    else:
        assert not result["passed"] and result["error_type"] == "ValueError"
        assert len(requests) == 1
