"""Allowlisted, bounded personal settings; never provider secrets or ACL grants."""
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from pydantic import BaseModel, ConfigDict, Field, field_validator


class DisplayPreferences(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text_size: Literal[13, 14, 15, 16, 18] = 14
    line_spacing: Literal["compact", "normal", "relaxed"] = "normal"
    code_wrap: bool = False
    code_line_numbers: bool = False


class ReminderPreferences(BaseModel):
    model_config = ConfigDict(extra="forbid")
    enabled: bool = False
    hour: int = Field(18, ge=0, le=23)
    timezone: str = Field("Asia/Bangkok", max_length=64)
    reviews: bool = True
    goals: bool = True
    unfinished: bool = True
    tasks: bool = True
    calendar: bool = True

    @field_validator("timezone")
    @classmethod
    def valid_zone(cls, value):
        try:
            ZoneInfo(value)
        except (ValueError, ZoneInfoNotFoundError) as exc:
            raise ValueError("Invalid timezone") from exc
        return value


class PersonalPreferences(BaseModel):
    model_config = ConfigDict(extra="forbid")
    display: DisplayPreferences = Field(default_factory=DisplayPreferences)
    reminders: ReminderPreferences = Field(default_factory=ReminderPreferences)


class PreferenceUpdate(PersonalPreferences):
    revision: int = Field(ge=0)


class PreferenceResponse(PersonalPreferences):
    revision: int = 0
