from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.dialects import postgresql

from app.api.v1 import study
from app.schemas.study import StudyArtifactProgressRequest


@pytest.mark.asyncio
async def test_profile_uses_authenticated_user_and_workspace_acl(monkeypatch):
    user_id, workspace_id = uuid4(), uuid4()
    db = MagicMock()
    acl = AsyncMock()
    load = AsyncMock(return_value="personal-profile")
    monkeypatch.setattr(study, "resolve_workspace_id", AsyncMock(return_value=workspace_id))
    monkeypatch.setattr(study, "_ensure_workspace_access", acl)
    monkeypatch.setattr(study, "LearnerProfileService", lambda session: SimpleNamespace(load=load))
    assert await study.get_learner_profile(str(workspace_id), db, SimpleNamespace(id=user_id)) == "personal-profile"
    acl.assert_awaited_once_with(db, user_id, workspace_id)
    load.assert_awaited_once_with(user_id=user_id, workspace_id=workspace_id)


@pytest.mark.asyncio
async def test_profile_denies_nonmember_before_read(monkeypatch):
    load = AsyncMock()
    monkeypatch.setattr(study, "resolve_workspace_id", AsyncMock(return_value=uuid4()))
    monkeypatch.setattr(study, "_ensure_workspace_access", AsyncMock(side_effect=HTTPException(403)))
    monkeypatch.setattr(study, "LearnerProfileService", lambda session: SimpleNamespace(load=load))
    with pytest.raises(HTTPException) as exc:
        await study.get_learner_profile("foreign", MagicMock(), SimpleNamespace(id=uuid4()))
    assert exc.value.status_code == 403
    load.assert_not_awaited()


@pytest.mark.asyncio
async def test_summary_pagination_is_personal_and_excludes_document_bodies(monkeypatch):
    user_id, workspace_id = uuid4(), uuid4()
    mapping = dict(id=uuid4(), workspace_id=workspace_id, title="Practice", artifact_type="case_study",
                   created_at=datetime.now(timezone.utc), updated_at=None,
                   learning_progress={"response": "Saved response"}, progress_updated_at=None, study_status=None)
    row = SimpleNamespace(_mapping=mapping, **mapping)
    db = SimpleNamespace(scalar=AsyncMock(return_value=105), execute=AsyncMock(return_value=SimpleNamespace(all=lambda: [row])))
    monkeypatch.setattr(study, "resolve_workspace_id", AsyncMock(return_value=workspace_id))
    monkeypatch.setattr(study, "_ensure_workspace_access", AsyncMock())
    response = await study.list_artifact_summaries(str(workspace_id), 100, 100, db, SimpleNamespace(id=user_id))
    assert response.total == 105
    assert response.items[0].learning_progress == {"response": "Saved response"}
    assert response.items[0].study_status == {}
    compiled = db.execute.await_args.args[0].compile(dialect=postgresql.dialect())
    assert user_id in compiled.params.values() and workspace_id in compiled.params.values()
    assert "OFFSET" in str(compiled) and "created_by" in str(compiled)
    assert "content_markdown" not in str(compiled) and "export_assets" not in str(compiled)


@pytest.mark.asyncio
@pytest.mark.parametrize("status", ["completed", "in_progress"])
async def test_study_confirmation_preserves_answers_and_does_not_create_mastery(monkeypatch, status):
    user_id, workspace_id = uuid4(), uuid4()
    original = {"answers": {"q1": "My answer"}, "submitted": True}
    row = SimpleNamespace(id=uuid4(), created_by=user_id, workspace_id=workspace_id,
                          meta_json={"learning_progress": original, "render_payload": {"faq": []}})
    db = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: row)), commit=AsyncMock(), refresh=AsyncMock())
    monkeypatch.setattr(study, "_ensure_workspace_access", AsyncMock())
    monkeypatch.setattr(study, "_artifact_response", lambda artifact: artifact)
    await study.update_artifact_progress(row.id, StudyArtifactProgressRequest(study_status=status), db, SimpleNamespace(id=user_id))
    assert row.meta_json["learning_progress"] == original
    assert row.meta_json["study_status"]["status"] == status
    assert "progress_updated_at" not in row.meta_json
    assert not hasattr(db, "add")
    compiled = db.execute.await_args.args[0].compile(dialect=postgresql.dialect())
    assert user_id in compiled.params.values() and "FOR UPDATE" in str(compiled)


@pytest.mark.asyncio
async def test_existing_progress_save_keeps_manual_completion(monkeypatch):
    row = SimpleNamespace(id=uuid4(), workspace_id=uuid4(), meta_json={"study_status": {"status": "completed"}})
    db = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: row)), commit=AsyncMock(), refresh=AsyncMock())
    monkeypatch.setattr(study, "_ensure_workspace_access", AsyncMock())
    monkeypatch.setattr(study, "_artifact_response", lambda artifact: artifact)
    await study.update_artifact_progress(row.id, StudyArtifactProgressRequest(progress={"answers": {"q1": "New"}}), db, SimpleNamespace(id=uuid4()))
    assert row.meta_json["learning_progress"]["answers"]["q1"] == "New"
    assert row.meta_json["study_status"]["status"] == "completed"


@pytest.mark.asyncio
async def test_foreign_artifact_returns_404_without_write():
    db = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: None)), commit=AsyncMock())
    with pytest.raises(HTTPException) as exc:
        await study.update_artifact_progress(uuid4(), StudyArtifactProgressRequest(study_status="completed"), db, SimpleNamespace(id=uuid4()))
    assert exc.value.status_code == 404
    db.commit.assert_not_awaited()


def test_completion_cannot_be_a_client_grade():
    with pytest.raises(ValidationError):
        StudyArtifactProgressRequest(study_status="100% mastered")


@pytest.mark.asyncio
async def test_postgres_summary_and_profile_queries_execute_without_writes(db_session, monkeypatch):
    user_id, workspace_id = uuid4(), uuid4()
    monkeypatch.setattr(study, "resolve_workspace_id", AsyncMock(return_value=workspace_id))
    monkeypatch.setattr(study, "_ensure_workspace_access", AsyncMock())
    response = await study.list_artifact_summaries(str(workspace_id), 100, 0, db_session, SimpleNamespace(id=user_id))
    assert response.total == 0 and response.items == []
    profile = await study.get_learner_profile(str(workspace_id), db_session, SimpleNamespace(id=user_id))
    assert profile.user_id == user_id and profile.workspace_id == workspace_id
    assert not profile.concepts and not profile.goals
