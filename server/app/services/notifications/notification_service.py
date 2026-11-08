"""Atomic, idempotent in-app notifications for durable user work."""

from datetime import datetime, timedelta, timezone
from uuid import NAMESPACE_URL, UUID, uuid5
from zoneinfo import ZoneInfo

from sqlalchemy import distinct, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import Session

from app.db.models import (
    Document, DocumentVersion, HumanApproval, Job, JobStatus, JobType, LearnerMastery,
    Notification, WorkspaceUser, LearningGoal, StudyArtifact, StudyFlashcardDeck,
)


def _insert_notification(*, key: str, recipient: UUID, title: str, message: str,
                         kind: str, severity: str, action_url: str):
    return pg_insert(Notification).values(
        id=uuid5(NAMESPACE_URL, f"thedocai:notification:{recipient}:{key}"),
        recipient_user_id=recipient,
        title=title,
        message=message,
        type=kind,
        severity=severity,
        action_url=action_url,
        is_read=False,
    ).on_conflict_do_nothing(index_elements=[Notification.id])


def _job_notification(job: Job, recipient: UUID | None = None):
    recipient = recipient or job.created_by
    if recipient is None:
        return None
    if job.type == JobType.TRANSFORMATION:
        if job.status == JobStatus.DONE:
            title, message, severity = (
                "Tác vụ học tập đã sẵn sàng",
                "Mở Xưởng học tập để xem kết quả.", "success",
            )
        elif job.status == JobStatus.ERROR:
            title, message, severity = (
                "Tác vụ học tập chưa hoàn tất",
                "Mở Xưởng học tập để kiểm tra và thử lại.", "error",
            )
        else:
            return None
        action_url = f"/transformations?run={job.id}"
    elif job.type == JobType.INDEX and job.status == JobStatus.DONE:
        title, message, severity = (
            "Tài liệu đã sẵn sàng", "Bạn có thể tìm kiếm và hỏi đáp từ tài liệu.", "success",
        )
        action_url = "/knowledge"
    elif job.type in (JobType.OCR, JobType.INDEX) and job.status == JobStatus.ERROR:
        title, message, severity = (
            "Xử lý tài liệu thất bại", "Mở Kho học liệu để kiểm tra tài liệu.", "error",
        )
        action_url = "/knowledge"
    else:
        return None
    return _insert_notification(
        key=f"job:{job.id}:{job.status}", recipient=recipient,
        title=title, message=message, kind="job", severity=severity,
        action_url=action_url,
    )


def notify_terminal_job_sync(session: Session, job: Job) -> None:
    recipient = job.created_by
    if recipient is None and job.document_version_id is not None:
        recipient = session.scalar(
            select(Document.created_by)
            .join(DocumentVersion, DocumentVersion.document_id == Document.id)
            .where(DocumentVersion.id == job.document_version_id)
        )
    if recipient is None or session.scalar(
        select(WorkspaceUser.user_id).where(
            WorkspaceUser.user_id == recipient,
            WorkspaceUser.workspace_id == job.workspace_id,
        )
    ) is None:
        return
    statement = _job_notification(job, recipient)
    if statement is not None:
        session.execute(statement)


async def notify_terminal_job(session: AsyncSession, job: Job) -> None:
    recipient = job.created_by
    if recipient is None and job.document_version_id is not None:
        recipient = await session.scalar(
            select(Document.created_by)
            .join(DocumentVersion, DocumentVersion.document_id == Document.id)
            .where(DocumentVersion.id == job.document_version_id)
        )
    if recipient is None or await session.scalar(
        select(WorkspaceUser.user_id).where(
            WorkspaceUser.user_id == recipient,
            WorkspaceUser.workspace_id == job.workspace_id,
        )
    ) is None:
        return
    statement = _job_notification(job, recipient)
    if statement is not None:
        await session.execute(statement)


async def notify_pending_approvals(
    session: AsyncSession, *, run_id: UUID, user_id: UUID,
    conversation_id: UUID, workspace_id: UUID,
) -> None:
    approvals = await session.scalars(
        select(HumanApproval.id).where(
            HumanApproval.run_id == run_id,
            HumanApproval.status == "pending",
        )
    )
    for approval_id in approvals:
        await session.execute(_insert_notification(
            key=f"approval:{approval_id}", recipient=user_id,
            title="Đề xuất học tập cần duyệt",
            message="Mở cuộc hội thoại để xem và quyết định.",
            kind="approval", severity="info",
            action_url=f"/chat?workspace_id={workspace_id}&conversation_id={conversation_id}",
        ))


async def create_review_reminder(session: AsyncSession, user_id: UUID, timezone_name: str) -> bool:
    local_now = datetime.now(ZoneInfo(timezone_name))
    if local_now.hour < 18:
        return False
    already_unread = await session.scalar(
        select(Notification.id).where(
            Notification.recipient_user_id == user_id,
            Notification.type == "study_review",
            Notification.is_read.is_(False),
        ).limit(1)
    )
    if already_unread is not None:
        return False
    due_count = await session.scalar(
        select(func.count(distinct(LearnerMastery.id)))
        .join(WorkspaceUser, (
            WorkspaceUser.workspace_id == LearnerMastery.workspace_id
        ) & (
            WorkspaceUser.user_id == LearnerMastery.user_id
        ))
        .where(
            LearnerMastery.user_id == user_id,
            LearnerMastery.next_review_at <= datetime.now(timezone.utc),
        )
    ) or 0
    if not due_count:
        return False
    result = await session.execute(_insert_notification(
        key=f"review:{local_now.date().isoformat()}", recipient=user_id,
        title="Đến giờ ôn tập",
        message=f"Có {due_count} nội dung đến hạn ôn. Mở Xưởng học tập để bắt đầu.",
        kind="study_review", severity="info", action_url="/analytics?focus=review",
    ))
    return bool(result.rowcount)


def _card_due(card: object, now: datetime) -> bool:
    if not isinstance(card, dict):
        return False
    raw = card.get("next_review_at")
    if not raw:
        return card.get("status") == "review"
    try:
        due = datetime.fromisoformat(str(raw).replace("Z", "+00:00"))
        return (due if due.tzinfo else due.replace(tzinfo=timezone.utc)) <= now
    except ValueError:
        return False


async def create_learning_reminders(session: AsyncSession, user_id: UUID, timezone_name: str) -> bool:
    """Opt-in evening inbox digest; never infer grades from completion."""
    local_now = datetime.now(ZoneInfo(timezone_name))
    if local_now.hour < 18:
        return False
    created = await create_review_reminder(session, user_id, timezone_name)
    now = datetime.now(timezone.utc)
    day = local_now.date().isoformat()
    membership = select(WorkspaceUser.workspace_id).where(WorkspaceUser.user_id == user_id)

    async def notify(kind: str, title: str, message: str, url: str) -> bool:
        unread = await session.scalar(select(Notification.id).where(
            Notification.recipient_user_id == user_id, Notification.type == kind,
            Notification.is_read.is_(False),
        ).limit(1))
        if unread is not None:
            return False
        result = await session.execute(_insert_notification(
            key=f"{kind}:{day}", recipient=user_id, title=title, message=message,
            kind=kind, severity="info", action_url=url,
        ))
        return bool(result.rowcount)

    decks = (await session.scalars(select(StudyFlashcardDeck).where(
        StudyFlashcardDeck.created_by == user_id,
        StudyFlashcardDeck.workspace_id.in_(membership),
    ).order_by(StudyFlashcardDeck.updated_at.desc().nullslast(), StudyFlashcardDeck.id).limit(100))).all()
    for deck in decks:
        if any(_card_due(card, now) for card in deck.cards_json or []):
            created = await notify("study_review", "Thẻ ghi nhớ đến lịch ôn",
                "Có thẻ cần ôn lại. Tiếp tục luyện tập theo lịch của bạn.",
                f"/analytics?workspace_id={deck.workspace_id}&view=practice&type=flashcards&deck={deck.id}") or created
            break

    goal = await session.scalar(select(LearningGoal).where(
        LearningGoal.user_id == user_id, LearningGoal.workspace_id.in_(membership),
        LearningGoal.status == "active", LearningGoal.target_at >= now - timedelta(days=7),
        LearningGoal.target_at <= now + timedelta(days=3),
    ).order_by(LearningGoal.target_at, LearningGoal.id).limit(1))
    if goal is not None:
        created = await notify("learning_goal", "Xem lại mục tiêu học tập",
            "Một mục tiêu đang gần hạn hoặc vừa quá hạn. Kiểm tra tiến độ và điều chỉnh nếu cần.",
            f"/analytics?workspace_id={goal.workspace_id}&view=profile") or created

    activities = (await session.scalars(select(StudyArtifact).where(
        StudyArtifact.created_by == user_id, StudyArtifact.workspace_id.in_(membership),
        StudyArtifact.updated_at >= now - timedelta(days=30),
        StudyArtifact.updated_at <= now - timedelta(days=1),
        StudyArtifact.meta_json["learning_progress"].is_not(None),
    ).order_by(StudyArtifact.updated_at.desc(), StudyArtifact.id).limit(100))).all()
    for artifact in activities:
        meta = artifact.meta_json or {}
        progress = meta.get("learning_progress")
        status = meta.get("study_status") or {}
        if not isinstance(progress, dict) or not progress or progress.get("submitted") is True or (isinstance(status, dict) and status.get("status") == "completed"):
            continue
        has_response = isinstance(progress.get("response"), str) and bool(progress["response"].strip())
        has_items = any(isinstance(progress.get(key), dict) and any(
            value is True or (isinstance(value, str) and value.strip()) for value in progress[key].values()
        ) for key in ("answers", "completed_tasks", "mastered_topics", "checked_criteria"))
        if has_response or has_items:
            created = await notify("learning_continue", "Tiếp tục bài học đang làm",
                "Một bài học còn tiến độ chưa hoàn tất. Mở lại để tiếp tục từ phần đã lưu.",
                f"/analytics?workspace_id={artifact.workspace_id}&view=practice&type={artifact.artifact_type}&artifact={artifact.id}") or created
            break
    return created
