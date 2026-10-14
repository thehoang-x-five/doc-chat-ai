"""Recent account activity is factual, bounded, and scoped to the caller."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.services.auth.account_activity_service import AccountActivityService


@pytest.mark.asyncio
async def test_recent_activity_uses_persisted_event_times_and_limits_results() -> None:
    now = datetime.now(timezone.utc)
    user_id, workspace_id = uuid4(), uuid4()
    rows = [
        [(workspace_id, "Course", now - timedelta(days=3))],
        [(uuid4(), "Notice", "Message", now - timedelta(minutes=2))],
        [(uuid4(), "Lecture.pdf", now - timedelta(hours=1))],
        [(uuid4(), "Quiz", now - timedelta(minutes=1))],
        [(uuid4(), "Cards", now - timedelta(hours=2))],
        [(uuid4(), "Discussion", now - timedelta(minutes=3))],
    ]
    session = SimpleNamespace(execute=AsyncMock(side_effect=[
        SimpleNamespace(all=lambda result=result: result) for result in rows
    ]))
    user = SimpleNamespace(id=user_id, last_login_at=now)

    response = await AccountActivityService(session).list_recent(user, limit=3)

    assert [item.type for item in response.items] == [
        "last_login", "quiz_created", "notification_received",
    ]
    assert response.items[1].title == "Quiz"
    assert response.limit == 3
    assert session.execute.await_count == 6


@pytest.mark.asyncio
async def test_recent_activity_queries_use_owner_and_current_membership() -> None:
    user_id = uuid4()
    session = SimpleNamespace(execute=AsyncMock(return_value=SimpleNamespace(all=lambda: [])))
    await AccountActivityService(session).list_recent(
        SimpleNamespace(id=user_id, last_login_at=None), limit=20
    )

    queries = [str(call.args[0]) for call in session.execute.await_args_list]
    assert len(queries) == 6
    assert "workspace_users.user_id" in queries[0]
    assert "notifications.recipient_user_id" in queries[1]
    for query in queries[2:]:
        assert "created_by" in query
        assert "workspace_users.user_id" in query
    assert "messages.role" in queries[-1]
    assert "conversations.deleted_at IS NULL" in queries[-1]
