"""Real PostgreSQL settings, ownership and per-object reminder regressions."""
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI, HTTPException
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
from sqlalchemy import delete, select
from app.api.v1 import preferences, notifications
from app.db.models import (User, Workspace, WorkspaceUser, UserPreference, Notification,
                           LearningCalendarEvent, LearningGoal, LearningTask, StudyArtifact, StudyFlashcardDeck)
from app.schemas.preferences import PreferenceUpdate, ReminderPreferences, PersonalPreferences
from app.services.notifications.notification_service import sync_personal_reminders, _progress_started


@pytest.mark.parametrize("payload", [{"reminders": {"hour": 24}}, {"reminders": {"timezone": "Not/AZone"}}, {"display": {"text_size": 99}}, {"display": {"api_key": "forbidden"}}, {"user_id": str(uuid4())}])
def test_preferences_reject_unbounded_unknown_or_foreign_fields(payload):
    with pytest.raises(ValidationError):
        PersonalPreferences.model_validate(payload)


@pytest.mark.parametrize("meta,expected", [({}, False), ({"learning_progress": {"response": ""}}, False), ({"learning_progress": {"answers": {"a": "answer"}}}, True), ({"learning_progress": {"completed_tasks": {"a": False}}}, False), ({"learning_progress": {"response": "answer", "submitted": True}}, False), ({"learning_progress": {"response": "answer"}, "study_status": {"status": "completed"}}, False)])
def test_progress_requires_actual_unfinished_response(meta, expected):
    assert bool(_progress_started(meta)) is expected


@pytest.mark.asyncio
async def test_disabled_reminders_make_no_queries():
    db = SimpleNamespace(execute=AsyncMock())
    assert await sync_personal_reminders(db, uuid4(), ReminderPreferences()) == 0
    db.execute.assert_not_awaited()


@pytest.mark.asyncio
async def test_settings_api_persistence_revision_validation_and_principal_scope(db_session):
    ids = [uuid4(), uuid4()]
    users = [User(id=id, email=f"settings-{id}@example.invalid", password_hash="not-a-login-hash", role_global="USER") for id in ids]
    db_session.add_all(users)
    await db_session.commit()
    current = users[0]
    app = FastAPI()
    app.include_router(preferences.router)
    app.dependency_overrides[preferences.get_db] = lambda: db_session
    app.dependency_overrides[preferences.get_current_user] = lambda: current
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            initial = await client.get('/preferences')
            assert initial.status_code == 200 and initial.json()['revision'] == 0
            payload = initial.json()
            payload['display']['text_size'] = 16
            payload['reminders'].update(enabled=True, hour=20, timezone='Asia/Bangkok')
            saved = await client.put('/preferences', json=payload)
            assert saved.status_code == 200 and saved.json()['revision'] == 1
            assert (await client.put('/preferences', json=payload)).status_code == 409
            assert (await client.get('/preferences')).json()['display']['text_size'] == 16
            current = users[1]
            own = await client.get('/preferences')
            assert own.json()['revision'] == 0 and own.json()['display']['text_size'] == 14
            assert (await client.put('/preferences', json={**payload, 'user_id': str(ids[0])})).status_code == 422
            assert (await client.put('/preferences', json={**payload, 'reminders': {'timezone': 'bad'}})).status_code == 422
    finally:
        await db_session.rollback()
        await db_session.execute(delete(User).where(User.id.in_(ids)))
        await db_session.commit()


@pytest.mark.asyncio
async def test_specific_reminders_own_data_deadlines_replay_and_preference_categories(db_session):
    uid, other, ws, forbidden_ws = uuid4(), uuid4(), uuid4(), uuid4()
    now = datetime(2026, 11, 9, 13, tzinfo=timezone.utc)
    db_session.add_all([User(id=id, email=f"reminder-{id}@example.invalid", password_hash="fixture", role_global="USER") for id in [uid, other]])
    await db_session.flush()
    db_session.add_all([Workspace(id=id, name=f"Workspace {id}", owner_id=other) for id in [ws, forbidden_ws]])
    await db_session.flush()
    db_session.add(WorkspaceUser(workspace_id=ws, user_id=uid, role='VIEWER'))
    goals = [LearningGoal(id=uuid4(), user_id=uid, workspace_id=ws, title=f"Mục tiêu {i}", target_at=now + timedelta(days=1)) for i in range(2)]
    deck = StudyFlashcardDeck(id=uuid4(), workspace_id=ws, created_by=uid, title='Ôn Python', cards_json=[{'status': 'review'}])
    task = LearningTask(id=uuid4(), user_id=uid, workspace_id=ws, title='Việc học cụ thể', notes='', due_date=now.date(), status='doing')
    artifact = StudyArtifact(id=uuid4(), workspace_id=ws, created_by=uid, title='Bài đã làm dở', artifact_type='case_study', content_markdown='fixture', updated_at=now - timedelta(days=2), meta_json={'learning_progress': {'response': 'PRIVATE ANSWER'}})
    db_session.add_all(goals + [deck, task, artifact,
        LearningGoal(user_id=other, workspace_id=ws, title='FOREIGN_GOAL', target_at=now),
        LearningGoal(user_id=uid, workspace_id=forbidden_ws, title='REVOKED_WORKSPACE', target_at=now),
        StudyArtifact(workspace_id=ws, created_by=uid, title='NEVER_STARTED', artifact_type='summary', content_markdown='fixture', updated_at=now-timedelta(days=2)),
        LearningTask(user_id=uid, workspace_id=ws, title='FINISHED_TASK', notes='', due_date=now.date(), status='done'),
    ])
    await db_session.flush()
    prefs = ReminderPreferences(enabled=True, calendar=False)
    assert await sync_personal_reminders(db_session, uid, prefs, now=now) == 5
    rows = (await db_session.scalars(select(Notification).where(Notification.recipient_user_id == uid))).all()
    assert len(rows) == 5
    assert sum(row.type == 'learning_goal' for row in rows) == 2  # one unread goal cannot suppress another
    assert all('Workspace:' in row.message and str(ws) in row.action_url for row in rows)
    assert not any(token in row.message + row.title for row in rows for token in ['PRIVATE ANSWER', 'FOREIGN_GOAL', 'REVOKED_WORKSPACE', 'NEVER_STARTED', 'FINISHED_TASK'])
    assert any('Ôn Python' in row.title and '1 thẻ' in row.message for row in rows)
    assert any('Việc học cụ thể' in row.title and '09/11/2026' in row.message for row in rows)
    assert await sync_personal_reminders(db_session, uid, prefs, now=now) == 0
    for row in rows:
        row.is_read = True
    await db_session.flush()
    assert await sync_personal_reminders(db_session, uid, prefs, now=now+timedelta(days=1)) == 0
    task.version += 1
    task.due_date = now.date() + timedelta(days=1)
    await db_session.flush()
    only_review = ReminderPreferences(enabled=True, calendar=False, reviews=True, tasks=False, goals=False, unfinished=False)
    assert await sync_personal_reminders(db_session, uid, only_review, now=now) == 0
    assert await sync_personal_reminders(db_session, uid, prefs, now=now) == 1
    await db_session.rollback()


@pytest.mark.asyncio
async def test_inbox_filters_and_read_boundary_are_scoped(db_session):
    uid, other = uuid4(), uuid4()
    db_session.add_all([User(id=id, email=f"inbox-{id}@example.invalid", password_hash='fixture') for id in [uid, other]])
    await db_session.flush()
    foreign = Notification(recipient_user_id=other, title='PRIVATE', message='PRIVATE', type='job', severity='info', is_read=False)
    db_session.add_all([foreign, Notification(recipient_user_id=uid, title='Goal', message='own', type='learning_goal', severity='info', is_read=False)])
    await db_session.flush()
    inbox = await notifications.get_inbox(False, 20, 0, 'learning', SimpleNamespace(id=uid), db_session)
    assert inbox.total == 1 and inbox.unread_count == 1 and inbox.items[0].title == 'Goal'
    with pytest.raises(HTTPException) as exc:
        await notifications.mark_read(foreign.id, SimpleNamespace(id=uid), db_session)
    assert exc.value.status_code == 404
    await db_session.rollback()


@pytest.mark.asyncio
async def test_calendar_reminders_across_authorized_workspaces_before_digest_hour(db_session):
    uid, other = uuid4(), uuid4()
    spaces = [uuid4() for _ in range(3)]
    now = datetime(2026, 11, 9, 1, tzinfo=timezone.utc)
    db_session.add_all([User(id=id, email=f'calendar-{id}@example.invalid', password_hash='fixture') for id in [uid, other]])
    await db_session.flush()
    db_session.add_all([Workspace(id=id, name=f'Calendar {id}', owner_id=other) for id in spaces])
    await db_session.flush()
    db_session.add_all([WorkspaceUser(workspace_id=id, user_id=uid, role='VIEWER') for id in spaces[:2]])
    db_session.add_all([LearningCalendarEvent(id=uuid4(), workspace_id=ws, user_id=user,
        title=f'Calendar session {index}', notes='', start=(now+timedelta(minutes=5)).isoformat(),
        end=(now+timedelta(minutes=35)).isoformat(), tzid='Asia/Bangkok', reminders=[10], excluded_keys=[])
        for index, (ws, user) in enumerate([(spaces[0], uid), (spaces[1], uid), (spaces[2], uid), (spaces[0], other)])])
    await db_session.flush()
    prefs = ReminderPreferences(enabled=True, hour=23)
    assert await sync_personal_reminders(db_session, uid, prefs, now=now) == 2
    rows = (await db_session.scalars(select(Notification).where(Notification.recipient_user_id == uid))).all()
    assert len(rows) == 2 and all(row.type == 'learning_schedule' for row in rows)
    assert all('08:05' in row.message and 'Asia/Bangkok' in row.message for row in rows)
    assert all('date=2026-11-09' in row.action_url for row in rows)
    assert not any('session 2' in row.title or 'session 3' in row.title for row in rows)
    assert await sync_personal_reminders(db_session, uid, prefs, now=now) == 0
    assert await sync_personal_reminders(db_session, uid, prefs.model_copy(update={'calendar': False}), now=now) == 0
    await db_session.rollback()


@pytest.mark.asyncio
async def test_inbox_pagination_is_stable_for_equal_creation_times(db_session):
    uid = uuid4()
    db_session.add(User(id=uid, email=f'pagination-{uid}@example.invalid', password_hash='fixture'))
    await db_session.flush()
    stamp = datetime(2026, 11, 9, tzinfo=timezone.utc)
    rows = [Notification(id=uuid4(), recipient_user_id=uid, title='Same timestamp', message='fixture', type='job', severity='info', is_read=False, created_at=stamp) for _ in range(5)]
    db_session.add_all(rows)
    await db_session.flush()
    first = await notifications.get_inbox(False, 2, 0, 'jobs', SimpleNamespace(id=uid), db_session)
    second = await notifications.get_inbox(False, 2, 2, 'jobs', SimpleNamespace(id=uid), db_session)
    expected = sorted([row.id for row in rows], reverse=True)
    assert [row.id for row in first.items + second.items] == expected[:4]
    assert first.total == second.total == 5
    await db_session.rollback()
