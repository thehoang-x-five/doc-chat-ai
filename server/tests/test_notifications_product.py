"""Regression contracts for user-scoped, idempotent in-app notifications."""

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from sqlalchemy.dialects import postgresql

from app.db.models import JobStatus, JobType
from app.services.notifications import notification_service as notifications


def test_terminal_job_notifications_are_stable_and_hide_internal_errors() -> None:
    owner, job_id = uuid4(), uuid4()
    job = SimpleNamespace(
        id=job_id, created_by=owner, type=JobType.TRANSFORMATION,
        status=JobStatus.ERROR, error_message="private provider token",
    )
    first = notifications._job_notification(job).compile(dialect=postgresql.dialect()).params
    second = notifications._job_notification(job).compile(dialect=postgresql.dialect()).params
    assert first["id"] == second["id"]
    assert first["recipient_user_id"] == owner
    assert first["action_url"] == f"/transformations?run={job_id}"
    assert "private provider token" not in first["message"]

    job.status = JobStatus.RETRYING
    assert notifications._job_notification(job) is None


def test_document_job_uses_document_author_and_requires_current_membership() -> None:
    owner, job_id, version_id, workspace_id = uuid4(), uuid4(), uuid4(), uuid4()
    job = SimpleNamespace(
        id=job_id, created_by=None, document_version_id=version_id,
        workspace_id=workspace_id, type=JobType.INDEX, status=JobStatus.DONE,
    )
    db = SimpleNamespace(scalar=MagicMock(side_effect=[owner, owner]), execute=MagicMock())
    notifications.notify_terminal_job_sync(db, job)
    assert "documents.created_by" in str(db.scalar.call_args_list[0].args[0])
    assert "workspace_users" in str(db.scalar.call_args_list[1].args[0])
    assert db.execute.call_args.args[0].compile(dialect=postgresql.dialect()).params["recipient_user_id"] == owner

    revoked = SimpleNamespace(scalar=MagicMock(side_effect=[owner, None]), execute=MagicMock())
    notifications.notify_terminal_job_sync(revoked, job)
    revoked.execute.assert_not_called()
    job.created_by = None
    job.status = JobStatus.DONE
    assert notifications._job_notification(job) is None


@pytest.mark.asyncio
async def test_approval_notification_is_scoped_to_run_owner() -> None:
    run_id, owner, approval_id, conversation_id, workspace_id = (
        uuid4(), uuid4(), uuid4(), uuid4(), uuid4()
    )
    db = SimpleNamespace(scalars=AsyncMock(return_value=[approval_id]), execute=AsyncMock())
    await notifications.notify_pending_approvals(
        db, run_id=run_id, user_id=owner,
        conversation_id=conversation_id, workspace_id=workspace_id,
    )
    query = str(db.scalars.await_args.args[0])
    assert "human_approvals.run_id" in query
    assert "human_approvals.status" in query
    values = db.execute.await_args.args[0].compile(dialect=postgresql.dialect()).params
    assert values["recipient_user_id"] == owner
    assert values["action_url"] == f"/chat?workspace_id={workspace_id}&conversation_id={conversation_id}"


@pytest.mark.asyncio
async def test_review_reminder_requires_due_scoped_mastery_and_deduplicates(monkeypatch) -> None:
    class Evening:
        @staticmethod
        def now(tz):
            return datetime(2026, 10, 12, 19, tzinfo=tz)

    monkeypatch.setattr(notifications, "datetime", Evening)
    user_id = uuid4()
    db = SimpleNamespace(
        scalar=AsyncMock(side_effect=[None, 3]),
        execute=AsyncMock(return_value=SimpleNamespace(rowcount=1)),
    )
    assert await notifications.create_review_reminder(db, user_id, "UTC") is True
    due_query = str(db.scalar.await_args_list[1].args[0])
    assert "workspace_users" in due_query
    assert "learner_mastery.next_review_at" in due_query
    values = db.execute.await_args.args[0].compile(dialect=postgresql.dialect()).params
    assert values["recipient_user_id"] == user_id
    assert "3" in values["message"]

    duplicate = SimpleNamespace(scalar=AsyncMock(return_value=uuid4()), execute=AsyncMock())
    assert await notifications.create_review_reminder(duplicate, user_id, "UTC") is False
    duplicate.execute.assert_not_awaited()
