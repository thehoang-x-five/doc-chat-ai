"""Authenticated personal learning board and calendar (PostgreSQL authority)."""
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid5

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import delete, func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.db.models import (Conversation, LearnerMastery, LearningConcept, LearningCalendarEvent, LearningGoal, LearningTask,
                           StudyArtifact, StudyFlashcardDeck, StudyQuizSet, User, WorkspaceUser)
from app.schemas.learning_planner import TaskCreate, TaskUpdate, EventCreate, EventUpdate, GoalCreate, GoalUpdate
from app.services.learner.calendar_recurrence import Timing, expand, parse_instant, zone

router = APIRouter(prefix="/learning/planner", tags=["Personal Learning Planner"])


async def access(db, user_id, workspace_id):
    member = await db.scalar(select(WorkspaceUser.user_id).where(WorkspaceUser.workspace_id == workspace_id, WorkspaceUser.user_id == user_id))
    if member is None:
        raise HTTPException(403, "Workspace access denied")


def scoped(model, user_id, workspace_id):
    return select(model).where(model.user_id == user_id, model.workspace_id == workspace_id)


async def row(db, model, item_id, user_id, workspace_id, version=None):
    item = await db.scalar(scoped(model, user_id, workspace_id).where(model.id == item_id).with_for_update())
    if item is None:
        raise HTTPException(404, "Planner item not found")
    if version is not None and item.version != version:
        raise HTTPException(409, "This item changed. Reload before saving.")
    return item


def payload(item):
    return {column.name: getattr(item, column.name) for column in item.__table__.columns if column.name != "user_id"}


async def validate_link(db, kind, item_id, user_id, workspace_id):
    if not kind:
        return
    model = {"quiz": StudyQuizSet, "flashcards": StudyFlashcardDeck, "artifact": StudyArtifact,
             "conversation": Conversation, "goal": LearningGoal}[kind]
    owner = model.user_id if kind == "goal" else model.created_by
    statement = select(model.id).where(model.id == item_id, model.workspace_id == workspace_id, owner == user_id)
    if kind == "conversation":
        statement = statement.where(model.deleted_at.is_(None))
    if await db.scalar(statement) is None:
        raise HTTPException(404, "Linked learning item not found")


async def create_once(db, model, item_id, user_id, workspace_id):
    # Serialize retried POSTs by ID without permitting a foreign ID takeover.
    await db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"), {"key": f"planner:{model.__tablename__}:{item_id}"})
    existing = await db.scalar(select(model).where(model.id == item_id))
    if existing and (existing.user_id != user_id or existing.workspace_id != workspace_id):
        raise HTTPException(409, "Request identifier unavailable")
    return existing


@router.get("/goals/{item_id}")
async def get_goal(item_id: UUID, workspace_id: UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await access(db, user.id, workspace_id)
    item = await row(db, LearningGoal, item_id, user.id, workspace_id)
    return payload(item)


@router.post("/goals", status_code=201)
async def create_goal(body: GoalCreate, workspace_id: UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await access(db, user.id, workspace_id)
    existing = await create_once(db, LearningGoal, body.id, user.id, workspace_id)
    if existing:
        if any(getattr(existing, key) != value for key, value in body.model_dump(exclude={"id"}).items()):
            raise HTTPException(409, "Request identifier already used for a different goal")
        return payload(existing)
    item = LearningGoal(**body.model_dump(), user_id=user.id, workspace_id=workspace_id, status="active")
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return payload(item)


@router.put("/goals/{item_id}")
async def update_goal(item_id: UUID, body: GoalUpdate, workspace_id: UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await access(db, user.id, workspace_id)
    item = await row(db, LearningGoal, item_id, user.id, workspace_id)
    if (item.updated_at or item.created_at) != body.revision:
        raise HTTPException(409, "This goal changed. Reload before saving.")
    for key, value in body.model_dump(exclude={"revision"}).items():
        setattr(item, key, value)
    item.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(item)
    return payload(item)


@router.get("/tasks")
async def tasks(workspace_id: UUID, archived: bool = False, limit: int = Query(100, ge=1, le=200), offset: int = Query(0, ge=0), db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await access(db, user.id, workspace_id)
    statement = scoped(LearningTask, user.id, workspace_id).where(LearningTask.archived == archived)
    total = await db.scalar(select(func.count()).select_from(statement.subquery()))
    items = (await db.scalars(statement.order_by(LearningTask.updated_at.desc(), LearningTask.id).limit(limit).offset(offset))).all()
    return {"items": [payload(item) for item in items], "total": total}


@router.post("/tasks", status_code=201)
async def create_task(body: TaskCreate, workspace_id: UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await access(db, user.id, workspace_id)
    existing = await create_once(db, LearningTask, body.id, user.id, workspace_id)
    if existing:
        return payload(existing)
    await validate_link(db, body.link_kind, body.link_id, user.id, workspace_id)
    item = LearningTask(**body.model_dump(), user_id=user.id, workspace_id=workspace_id, version=1)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return payload(item)


@router.put("/tasks/{item_id}")
async def update_task(item_id: UUID, body: TaskUpdate, workspace_id: UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await access(db, user.id, workspace_id)
    item = await row(db, LearningTask, item_id, user.id, workspace_id, body.version)
    await validate_link(db, body.link_kind, body.link_id, user.id, workspace_id)
    for key, value in body.model_dump(exclude={"version"}).items():
        setattr(item, key, value)
    item.version += 1
    await db.commit()
    await db.refresh(item)
    return payload(item)


@router.delete("/tasks/{item_id}", status_code=204)
async def delete_task(item_id: UUID, workspace_id: UUID, version: int = Query(ge=1), db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await access(db, user.id, workspace_id)
    item = await row(db, LearningTask, item_id, user.id, workspace_id, version)
    await db.delete(item)
    await db.commit()
    return Response(status_code=204)


async def validate_task(db, task_id, user_id, workspace_id):
    if task_id:
        item = await row(db, LearningTask, task_id, user_id, workspace_id)
        if item.archived:
            raise HTTPException(422, "Archived work cannot be scheduled")


def timing(item):
    return Timing.from_api(all_day=item.all_day, start=item.start, end=item.end, tzid=item.tzid, rrule=item.rrule)


@router.post("/events", status_code=201)
async def create_event(body: EventCreate, workspace_id: UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await access(db, user.id, workspace_id)
    existing = await create_once(db, LearningCalendarEvent, body.id, user.id, workspace_id)
    if existing:
        return payload(existing)
    await validate_task(db, body.task_id, user.id, workspace_id)
    item = LearningCalendarEvent(**body.model_dump(), user_id=user.id, workspace_id=workspace_id, version=1, excluded_keys=[])
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return payload(item)


async def occurrence(db, item, key, user_id, workspace_id):
    if not key or not key[:4].isdigit() or not 2000 <= int(key[:4]) <= 2100:
        raise HTTPException(422, "Invalid recurring occurrence")
    if not item.rrule or not key or not timing(item).is_instance(key):
        raise HTTPException(422, "Invalid recurring occurrence")
    return await db.scalar(scoped(LearningCalendarEvent, user_id, workspace_id).where(LearningCalendarEvent.parent_id == item.id, LearningCalendarEvent.occurrence_key == key).with_for_update())


@router.put("/events/{item_id}")
async def update_event(item_id: UUID, body: EventUpdate, workspace_id: UUID, scope: str = Query("series", pattern="^(series|occurrence)$"), occurrence_key: str | None = Query(None, max_length=40), db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await access(db, user.id, workspace_id)
    item = await row(db, LearningCalendarEvent, item_id, user.id, workspace_id, body.version)
    if item.parent_id:
        raise HTTPException(422, "Edit via the parent series")
    await validate_task(db, body.task_id, user.id, workspace_id)
    target = item
    if scope == "occurrence":
        target = await occurrence(db, item, occurrence_key, user.id, workspace_id)
        if target is None:
            target = LearningCalendarEvent(id=uuid5(item.id, occurrence_key), user_id=user.id, workspace_id=workspace_id, parent_id=item.id, occurrence_key=occurrence_key, version=0, excluded_keys=[])
            db.add(target)
        item.excluded_keys = sorted(set([*(item.excluded_keys or []), occurrence_key]))
    else:
        await db.execute(delete(LearningCalendarEvent).where(LearningCalendarEvent.parent_id == item.id))
        item.excluded_keys = []
    for key, value in body.model_dump(exclude={"version"}).items():
        setattr(target, key, value)
    if scope == "occurrence":
        target.rrule = None
        target.version += 1
    item.version += 1
    await db.commit()
    await db.refresh(item)
    return payload(item)


@router.delete("/events/{item_id}", status_code=204)
async def delete_event(item_id: UUID, workspace_id: UUID, version: int = Query(ge=1), scope: str = Query("series", pattern="^(series|occurrence)$"), occurrence_key: str | None = Query(None, max_length=40), db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await access(db, user.id, workspace_id)
    item = await row(db, LearningCalendarEvent, item_id, user.id, workspace_id, version)
    if item.parent_id:
        raise HTTPException(422, "Delete via the parent series")
    if scope == "occurrence":
        override = await occurrence(db, item, occurrence_key, user.id, workspace_id)
        if override:
            await db.delete(override)
        item.excluded_keys = sorted(set([*(item.excluded_keys or []), occurrence_key]))
        item.version += 1
    else:
        await db.delete(item)
    await db.commit()
    return Response(status_code=204)


def bounds(start, end, tzid):
    try:
        first, last, tz = parse_instant(start), parse_instant(end), zone(tzid)
        if first.year < 2000 or last.year > 2100:
            raise ValueError("Choose dates within 2000..2100")
        if not timedelta(0) < last - first <= timedelta(days=93):
            raise ValueError("Choose at most 93 days")
        return first, last, tz
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc


async def calendar_items(db, user_id, workspace_id, first, last, tz):
    # Bound account data before expanding; reject rather than silently truncate.
    events = list((await db.scalars(scoped(LearningCalendarEvent, user_id, workspace_id).order_by(LearningCalendarEvent.id).limit(1001))).all())
    if len(events) > 1000:
        raise HTTPException(422, "Calendar capacity reached; remove unused events")
    masters = {item.id: item for item in events if item.parent_id is None}
    result = []
    for item in events:
        parent = masters.get(item.parent_id) if item.parent_id else item
        if parent is None:
            continue
        for instance in expand(timing(item), first, last, tz, exclude=set(item.excluded_keys or []), limit=1001):
            result.append({**payload(item), "event_id": str(parent.id), "occurrence_key": item.occurrence_key or instance.key,
                           "start": instance.start, "end": instance.end, "version": parent.version, "rrule": parent.rrule,
                           "series_start": parent.start, "series_end": parent.end})
        if len(result) > 5000:
            raise HTTPException(422, "Too many occurrences; choose a shorter range")
    return sorted(result, key=lambda item: (item["start"], str(item["id"])))


@router.get("/calendar")
async def calendar(workspace_id: UUID, start: str, end: str, tzid: str = "Asia/Bangkok", db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await access(db, user.id, workspace_id)
    first, last, tz = bounds(start, end, tzid)
    items = await calendar_items(db, user.id, workspace_id, first, last, tz)
    task_items = (await db.scalars(scoped(LearningTask, user.id, workspace_id).where(LearningTask.archived.is_(False), LearningTask.due_date >= first.astimezone(tz).date(), LearningTask.due_date <= (last - timedelta(microseconds=1)).astimezone(tz).date()).limit(1001))).all()
    if len(task_items) > 1000:
        raise HTTPException(422, "Too many due tasks in this range")
    goals = (await db.scalars(scoped(LearningGoal, user.id, workspace_id).where(LearningGoal.status == "active", LearningGoal.target_at >= first, LearningGoal.target_at < last))).all()
    reviews = (await db.execute(select(LearnerMastery, LearningConcept).join(LearningConcept, LearningConcept.id == LearnerMastery.concept_id).where(
        LearnerMastery.user_id == user.id, LearnerMastery.workspace_id == workspace_id, LearningConcept.workspace_id == workspace_id,
        LearnerMastery.next_review_at >= first, LearnerMastery.next_review_at < last))).all()
    return {"events": items, "tasks": [payload(item) for item in task_items], "timezone": tzid,
            "goals": [{"id": str(goal.id), "title": goal.title, "date": goal.target_at.astimezone(tz).date().isoformat()} for goal in goals],
            "reviews": [{"id": str(state.id), "title": concept.title, "date": state.next_review_at.astimezone(tz).date().isoformat()} for state, concept in reviews]}


@router.get("/export")
async def export_calendar(workspace_id: UUID, start: str, end: str, tzid: str = "Asia/Bangkok", db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    await access(db, user.id, workspace_id)
    first, last, tz = bounds(start, end, tzid)
    items = await calendar_items(db, user.id, workspace_id, first, last, tz)
    def escape(value):
        return value.replace("\\", "\\\\").replace("\r\n", "\n").replace("\r", "\n").replace("\n", "\\n").replace(";", "\\;").replace(",", "\\,")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//TheDocAI//Learning Planner//EN", "CALSCALE:GREGORIAN"]
    for item in items:
        lines += ["BEGIN:VEVENT", f"UID:{uuid5(UUID(item['event_id']), item['occurrence_key'])}@thedocai", f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}"]
        if item["all_day"]:
            lines += [f"DTSTART;VALUE=DATE:{item['start'].replace('-', '')}", f"DTEND;VALUE=DATE:{item['end'].replace('-', '')}"]
        else:
            lines += [f"DTSTART:{parse_instant(item['start']):%Y%m%dT%H%M%SZ}", f"DTEND:{parse_instant(item['end']):%Y%m%dT%H%M%SZ}"]
        lines += [f"SUMMARY:{escape(item['title'])}", f"DESCRIPTION:{escape(item['notes'])}", "END:VEVENT"]
    lines += ["END:VCALENDAR"]
    # RFC 5545 folding counts UTF-8 octets, not Python characters.
    folded = []
    for line in lines:
        current = ""
        for char in line:
            if len((current + char).encode("utf-8")) > 75:
                folded.append(current)
                current = " "
            current += char
        folded.append(current)
    return {"filename": "thedocai-study.ics", "content": "\r\n".join(folded) + "\r\n"}


@router.post("/reminders")
async def reminders(workspace_id: UUID, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    """Deliver explicitly configured reminders while the app is open; no push claim."""
    await access(db, user.id, workspace_id)
    count = await deliver_calendar_reminders(db, user.id, workspace_id, datetime.now(timezone.utc))
    await db.commit()
    return {"created": count}


async def deliver_calendar_reminders(db, user_id, workspace_id, now):
    from app.services.notifications.notification_service import _insert_notification
    items = await calendar_items(db, user_id, workspace_id, now - timedelta(minutes=15), now + timedelta(days=8), zone("UTC"))
    count = 0
    for item in items:
        instant = datetime.combine(datetime.fromisoformat(item["start"]).date(), datetime.min.time(), zone(item["tzid"])) if item["all_day"] else parse_instant(item["start"])
        for minutes in item["reminders"]:
            due = instant - timedelta(minutes=minutes)
            if due <= now < instant + timedelta(minutes=15):
                result = await db.execute(_insert_notification(key=f"study-event:{item['event_id']}:{item['occurrence_key']}:{minutes}", recipient=user_id,
                    title=f"Lịch học: {item['title']}"[:255], message=f"{'Bắt đầu lúc' if instant > now else 'Đã bắt đầu lúc'} {instant.astimezone(zone(item['tzid'])):%d/%m/%Y %H:%M} ({item['tzid']}). Nhắc trước {minutes} phút; mở lịch để xem buổi học.", kind="learning_schedule", severity="info",
                    action_url=f"/learning?panel=calendar&event={item['event_id']}&date={instant.astimezone(zone(item['tzid'])).date().isoformat()}&workspace_id={workspace_id}"))
                count += result.rowcount or 0
    return count
