from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException

from app.api.v1 import study
from app.schemas.study import CreateStudyArtifactRequest
from app.services.study.study_asset_policy import owns_artifact_asset


def artifact():
    return SimpleNamespace(id=uuid4(), created_by=uuid4(), workspace_id=uuid4(),
                           artifact_type="summary", title="Owned note", content_markdown="Owned text", meta_json={})


@pytest.mark.parametrize("suffix", ["exports/artifact.md", "scene-0.png", "shots/scene-0-1.webp"])
def test_asset_policy_accepts_own_canonical_namespace(suffix):
    row = artifact()
    assert owns_artifact_asset(row, f"study-artifacts/{row.created_by}/{row.id}/{suffix}")


@pytest.mark.parametrize("kind", ["owner", "artifact", "traversal", "backslash", "absolute", "empty", "null", "dot", "double_slash"])
def test_asset_policy_rejects_foreign_or_noncanonical_keys(kind):
    row = artifact()
    own = f"study-artifacts/{row.created_by}/{row.id}"
    keys = {"owner": f"study-artifacts/{uuid4()}/{row.id}/a.png",
            "artifact": f"study-artifacts/{row.created_by}/{uuid4()}/a.png",
            "traversal": own + "/../a.png", "backslash": own + "/..\\a.png",
            "absolute": "/" + own + "/a.png", "empty": "", "null": None,
            "dot": own + "/./a.png", "double_slash": own + "//a.png"}
    assert not owns_artifact_asset(row, keys[kind])


@pytest.mark.asyncio
@pytest.mark.parametrize("field", ["export_assets", "export_jobs", "visual_assets", "visual_shots"])
async def test_manual_create_rejects_server_asset_fields_before_write(monkeypatch, field):
    row = artifact()
    db = MagicMock(commit=AsyncMock())
    monkeypatch.setattr(study, "resolve_workspace_id", AsyncMock(return_value=row.workspace_id))
    monkeypatch.setattr(study, "_ensure_workspace_access", AsyncMock())
    payload = CreateStudyArtifactRequest(workspace_id=str(row.workspace_id), artifact_type="summary",
        title="Owned", content_markdown="Note", meta={field: {"md": {"key": "foreign/key"}}})
    with pytest.raises(HTTPException) as exc:
        await study.create_artifact(payload, db, SimpleNamespace(id=row.created_by))
    assert exc.value.status_code == 422
    db.add.assert_not_called()
    db.commit.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("route", ["scene", "shot"])
async def test_legacy_foreign_visual_metadata_is_denied_before_object_read(monkeypatch, route):
    row = artifact()
    foreign = f"study-artifacts/{uuid4()}/{uuid4()}/scene.png"
    row.meta_json = {"visual_assets": {"0": {"key": foreign}}, "visual_shots": {"0": [{"key": foreign}]}}
    db = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: row)))
    monkeypatch.setattr(study, "_ensure_workspace_access", AsyncMock())
    store = MagicMock()
    monkeypatch.setattr("app.storage.object_store.ObjectStore", lambda: store)
    with pytest.raises(HTTPException) as exc:
        if route == "scene":
            await study.get_artifact_visual(row.id, 0, db, SimpleNamespace(id=row.created_by))
        else:
            await study.get_artifact_shot(row.id, 0, 0, db, SimpleNamespace(id=row.created_by))
    assert exc.value.status_code == 404
    store.download.assert_not_called()


@pytest.mark.asyncio
async def test_legacy_foreign_export_metadata_cannot_download_or_delete(monkeypatch):
    row = artifact()
    own = f"study-artifacts/{row.created_by}/{row.id}/exports/artifact.md"
    foreign = f"study-artifacts/{uuid4()}/{uuid4()}/exports/artifact.md"
    row.meta_json = {"export_assets": {"md": {"key": foreign}},
                     "visual_assets": {"0": {"key": foreign}},
                     "visual_shots": {"0": [{"key": foreign}]}}
    db = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: row)),
                         commit=AsyncMock(), delete=AsyncMock())
    monkeypatch.setattr(study, "_ensure_workspace_access", AsyncMock())
    store = MagicMock()
    monkeypatch.setattr("app.storage.object_store.ObjectStore", lambda: store)
    monkeypatch.setattr("app.services.study.study_artifact_export_service.ObjectStore", lambda: store)
    response = await study.download_artifact(row.id, db, SimpleNamespace(id=row.created_by))
    assert response.body == b"Owned text"
    store.download.assert_not_called()
    assert row.meta_json["export_assets"]["md"]["key"] == own
    await study._delete_artifact_with_visuals(db, row)
    assert [call.args[0] for call in store.delete.call_args_list] == [own]


def test_export_status_does_not_advertise_foreign_media():
    row = artifact()
    row.artifact_type = "audio_script"
    row.meta_json = {"export_assets": {"mp3": {"key": f"study-artifacts/{uuid4()}/{uuid4()}/a.mp3"}}}
    assert study._artifact_export_status(row).download_ready is False
