"""Notification inbox API."""
from datetime import datetime, timezone
from uuid import UUID
from zoneinfo import ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, require_admin
from app.db.models import Notification, User
from app.db.session import get_db
from app.schemas.common import SuccessResponse
from app.schemas.notifications import (
    NotificationCreateRequest,
    NotificationListResponse,
    NotificationResponse,
)
from app.services.notifications.notification_service import create_learning_reminders, sync_personal_reminders
from app.api.v1.preferences import read_preferences


router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.post("/sync")
async def sync_inbox(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    preferences = await read_preferences(db, current_user.id)
    created = await sync_personal_reminders(db, current_user.id, preferences.reminders)
    await db.commit()
    return {"created": created}


@router.post("/review-reminder", response_model=dict[str, bool])
async def review_reminder(
    timezone_name: str = Query("UTC", max_length=64),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create opted-in evening reminders, once per category/day and unread item."""
    try:
        created = await create_learning_reminders(db, current_user.id, timezone_name)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise HTTPException(status_code=400, detail="Invalid timezone") from exc
    if created:
        await db.commit()
    return {"created": created}


@router.get("/inbox", response_model=NotificationListResponse)
async def get_inbox(
    unread_only: bool = Query(False),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    category: str = Query("all", pattern="^(all|learning|jobs|approval|system)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    filters = [Notification.recipient_user_id == current_user.id]
    if category == "learning":
        filters.append(Notification.type.in_(["study_review", "learning_goal", "learning_task", "learning_continue", "learning_schedule"]))
    elif category == "jobs":
        filters.append(Notification.type == "job")
    elif category == "approval":
        filters.append(Notification.type.in_(["approval", "agent_memory"]))
    elif category == "system":
        filters.append(Notification.type.not_in(["study_review", "learning_goal", "learning_task", "learning_continue", "learning_schedule", "job", "approval", "agent_memory"]))
    if unread_only:
        filters.append(Notification.is_read.is_(False))

    total = await db.scalar(select(func.count(Notification.id)).where(*filters)) or 0
    unread_count = await db.scalar(
        select(func.count(Notification.id)).where(
            Notification.recipient_user_id == current_user.id,
            Notification.is_read.is_(False),
        )
    ) or 0
    result = await db.execute(
        select(Notification)
        .where(*filters)
        .order_by(Notification.created_at.desc(), Notification.id.desc())
        .offset(offset)
        .limit(limit)
    )

    return NotificationListResponse(
        items=[NotificationResponse.model_validate(item) for item in result.scalars().all()],
        total=total,
        unread_count=unread_count,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=list[NotificationResponse], status_code=status.HTTP_201_CREATED)
async def create_notification(
    data: NotificationCreateRequest,
    admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    if not data.broadcast and not data.recipient_user_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="recipient_user_ids is required unless broadcast=true",
        )

    if data.broadcast:
        user_result = await db.execute(select(User.id).where(User.is_active.is_(True)))
        recipient_ids = [row[0] for row in user_result.all()]
    else:
        recipient_ids = list(dict.fromkeys(data.recipient_user_ids or []))

    if not recipient_ids:
        raise HTTPException(status_code=400, detail="No recipients found")

    notifications = [
        Notification(
            recipient_user_id=recipient_id,
            sender_user_id=admin.id,
            title=data.title,
            message=data.message,
            type=data.type,
            severity=data.severity,
            action_url=data.action_url,
        )
        for recipient_id in recipient_ids
    ]
    db.add_all(notifications)
    await db.flush()
    for item in notifications:
        await db.refresh(item)

    return [NotificationResponse.model_validate(item) for item in notifications]


@router.put("/{notification_id}/read", response_model=NotificationResponse)
async def mark_read(
    notification_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.recipient_user_id == current_user.id,
        )
    )
    notification = result.scalar_one_or_none()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")

    if not notification.is_read:
        notification.is_read = True
        notification.read_at = datetime.now(timezone.utc)
        await db.flush()
        await db.refresh(notification)

    return NotificationResponse.model_validate(notification)


@router.put("/read-all", response_model=SuccessResponse)
async def mark_all_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await db.execute(
        update(Notification)
        .where(
            Notification.recipient_user_id == current_user.id,
            Notification.is_read.is_(False),
        )
        .values(is_read=True, read_at=datetime.now(timezone.utc))
    )
    await db.flush()
    return SuccessResponse(message="All notifications marked as read")
