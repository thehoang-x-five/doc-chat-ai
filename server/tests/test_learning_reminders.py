from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql

from app.services.notifications import notification_service as service


def evening(monkeypatch, hour=19):
    class Clock:
        @staticmethod
        def now(tz):
            return datetime(2026, 11, 4, hour, tzinfo=tz)

        fromisoformat = datetime.fromisoformat
    monkeypatch.setattr(service, "datetime", Clock)


def test_card_due_never_counts_new_known_future_or_corrupt_card():
    now = datetime(2026, 11, 4, tzinfo=timezone.utc)
    assert service._card_due({"status": "review"}, now)
    assert service._card_due({"status": "known", "next_review_at": "2026-11-03T00:00:00Z"}, now)
    for card in [None, {}, {"status": "known"}, {"next_review_at": "invalid"}, {"next_review_at": "2999-01-01"}]:
        assert not service._card_due(card, now)


@pytest.mark.asyncio
async def test_no_background_queries_before_opted_in_evening_check(monkeypatch):
    evening(monkeypatch, 10)
    db = SimpleNamespace(scalar=AsyncMock(), scalars=AsyncMock(), execute=AsyncMock())
    assert not await service.create_learning_reminders(db, uuid4(), "UTC")
    db.scalar.assert_not_awaited()
    db.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_learning_reminders_scoped_idempotent_and_do_not_expose_answers(monkeypatch):
    evening(monkeypatch)
    user_id, workspace_id = uuid4(), uuid4()
    deck = SimpleNamespace(id=uuid4(), workspace_id=workspace_id, cards_json=[{"status": "review"}])
    activity = SimpleNamespace(id=uuid4(), workspace_id=workspace_id, artifact_type="case_study", meta_json={"learning_progress": {"response": "PRIVATE STUDENT ANSWER"}})
    goal = SimpleNamespace(workspace_id=workspace_id)
    monkeypatch.setattr(service, "create_review_reminder", AsyncMock(return_value=False))
    db = SimpleNamespace(scalar=AsyncMock(side_effect=[None, goal, None, None]), scalars=AsyncMock(side_effect=[SimpleNamespace(all=lambda: [deck]), SimpleNamespace(all=lambda: [activity])]), execute=AsyncMock(return_value=SimpleNamespace(rowcount=1)))
    assert await service.create_learning_reminders(db, user_id, "UTC")
    values = [call.args[0].compile(dialect=postgresql.dialect()).params for call in db.execute.await_args_list]
    assert {item["type"] for item in values} == {"study_review", "learning_goal", "learning_continue"}
    for item in values:
        assert item["recipient_user_id"] == user_id
        assert "PRIVATE STUDENT ANSWER" not in item["message"]
        assert str(workspace_id) in item["action_url"]
    for call in db.scalars.await_args_list:
        compiled = call.args[0].compile(dialect=postgresql.dialect())
        assert "workspace_users" in str(compiled) and "created_by" in str(compiled)
        assert user_id in compiled.params.values()
    goal_query = db.scalar.await_args_list[1].args[0].compile(dialect=postgresql.dialect())
    assert "learning_goals.user_id" in str(goal_query) and user_id in goal_query.params.values()
    replay = service._insert_notification(key="learning_goal:2026-11-04", recipient=user_id, title="", message="", kind="learning_goal", severity="info", action_url="/").compile(dialect=postgresql.dialect()).params
    assert next(item for item in values if item["type"] == "learning_goal")["id"] == replay["id"]


@pytest.mark.asyncio
async def test_unread_items_suppress_repeated_reminders(monkeypatch):
    evening(monkeypatch)
    deck = SimpleNamespace(id=uuid4(), workspace_id=uuid4(), cards_json=[{"status": "review"}])
    monkeypatch.setattr(service, "create_review_reminder", AsyncMock(return_value=False))
    db = SimpleNamespace(scalar=AsyncMock(side_effect=[uuid4(), None]), scalars=AsyncMock(side_effect=[SimpleNamespace(all=lambda: [deck]), SimpleNamespace(all=lambda: [])]), execute=AsyncMock())
    assert not await service.create_learning_reminders(db, uuid4(), "UTC")
    db.execute.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("meta", [{}, {"learning_progress": {}}, {"learning_progress": {"completed_tasks": {"one": False}}}, {"learning_progress": {"response": "Work", "submitted": True}}, {"learning_progress": {"response": "Work"}, "study_status": {"status": "completed"}}])
async def test_finished_or_never_started_artifacts_are_not_unfinished_work(monkeypatch, meta):
    evening(monkeypatch)
    monkeypatch.setattr(service, "create_review_reminder", AsyncMock(return_value=False))
    activity = SimpleNamespace(meta_json=meta)
    db = SimpleNamespace(scalar=AsyncMock(return_value=None), scalars=AsyncMock(side_effect=[SimpleNamespace(all=lambda: []), SimpleNamespace(all=lambda: [activity])]), execute=AsyncMock())
    assert not await service.create_learning_reminders(db, uuid4(), "UTC")
    db.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_reminder_queries_execute_on_postgres_without_unscoped_matches(monkeypatch, db_session):
    evening(monkeypatch)
    assert not await service.create_learning_reminders(db_session, uuid4(), "UTC")


@pytest.mark.asyncio
@pytest.mark.parametrize("created", [True, False])
async def test_reminder_api_uses_authenticated_user_and_commits_only_new_notifications(monkeypatch, created):
    from app.api.v1 import notifications
    user_id = uuid4()
    generate = AsyncMock(return_value=created)
    monkeypatch.setattr(notifications, "create_learning_reminders", generate)
    db = SimpleNamespace(commit=AsyncMock())
    result = await notifications.review_reminder("Asia/Bangkok", SimpleNamespace(id=user_id), db)
    assert result == {"created": created}
    generate.assert_awaited_once_with(db, user_id, "Asia/Bangkok")
    assert db.commit.await_count == int(created)


@pytest.mark.asyncio
async def test_reminder_api_rejects_invalid_timezone_before_notifications(db_session):
    from app.api.v1 import notifications
    from fastapi import HTTPException
    with pytest.raises(HTTPException) as exc:
        await notifications.review_reminder("Invalid/Zone", SimpleNamespace(id=uuid4()), db_session)
    assert exc.value.status_code == 400
