"""Validated personal planner writes; client scores are never accepted."""
from datetime import date, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from app.services.learner.calendar_recurrence import Timing, normalize_rule, parse_date, parse_instant, zone


class GoalWrite(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=500)
    target_at: datetime | None = None
    available_minutes_per_day: int | None = Field(default=None, ge=1, le=1440, strict=True)

    @field_validator("target_at")
    @classmethod
    def aware_target(cls, value):
        if value is not None and (value.utcoffset() is None or not 2000 <= value.year <= 2100):
            raise ValueError("Target must include a timezone and be within 2000..2100")
        return value


class GoalCreate(GoalWrite):
    id: UUID = Field(default_factory=uuid4)


class GoalUpdate(GoalWrite):
    revision: datetime

    @field_validator("revision")
    @classmethod
    def aware_revision(cls, value):
        if value.utcoffset() is None:
            raise ValueError("Revision must include a timezone")
        return value


class TaskWrite(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=300)
    notes: str = Field(default="", max_length=8000)
    status: Literal["todo", "doing", "done"] = "todo"
    due_date: date | None = None
    archived: bool = False
    link_kind: Literal["quiz", "flashcards", "artifact", "conversation", "goal"] | None = None
    link_id: UUID | None = None

    @model_validator(mode="after")
    def link_pair(self):
        if bool(self.link_kind) != bool(self.link_id):
            raise ValueError("Link type and ID must be supplied together")
        return self


class TaskCreate(TaskWrite):
    id: UUID = Field(default_factory=uuid4)


class TaskUpdate(TaskWrite):
    version: int = Field(ge=1)


class EventWrite(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=300)
    notes: str = Field(default="", max_length=8000)
    start: str = Field(max_length=40)
    end: str = Field(max_length=40)
    tzid: str = Field(default="Asia/Bangkok", max_length=80)
    all_day: bool = False
    rrule: str | None = Field(default=None, max_length=500)
    reminders: list[int] = Field(default_factory=list, max_length=5)
    task_id: UUID | None = None

    @field_validator("reminders")
    @classmethod
    def valid_reminders(cls, values):
        if any(value < 0 or value > 10080 for value in values):
            raise ValueError("Reminder must be 0..10080 minutes before the event")
        return sorted(set(values))

    @model_validator(mode="after")
    def validate_timing(self):
        zone(self.tzid)
        first, last = (parse_date(self.start), parse_date(self.end)) if self.all_day else (parse_instant(self.start), parse_instant(self.end))
        if first.year < 2000 or last.year > 2100:
            raise ValueError("Study sessions must be within 2000..2100")
        if last <= first or last - first > timedelta(days=31):
            raise ValueError("Event duration must be positive and at most 31 days")
        if not self.all_day:
            self.start, self.end = first.isoformat(), last.isoformat()
        if self.rrule:
            # Daily-or-slower with no combinatorial BY filters: bound recurrence CPU.
            from app.services.learner.calendar_recurrence import parse_rule
            parts = parse_rule(self.rrule)
            if parts["FREQ"] not in {"DAILY", "WEEKLY", "MONTHLY"} or set(parts) - {"FREQ", "COUNT", "UNTIL", "INTERVAL"}:
                raise ValueError("Only daily, weekly or monthly study recurrence is supported")
            self.rrule = normalize_rule(self.rrule, Timing.from_api(all_day=self.all_day, start=self.start, end=self.end, tzid=self.tzid, rrule=None))
        return self


class EventCreate(EventWrite):
    id: UUID = Field(default_factory=uuid4)


class EventUpdate(EventWrite):
    version: int = Field(ge=1)
