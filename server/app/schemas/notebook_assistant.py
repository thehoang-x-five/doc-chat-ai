"""Notebook assistant wire contracts. No client history or authority is accepted."""
from datetime import datetime
import re
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


def validate_page_key(value: str) -> str:
    if re.fullmatch(r"note-[1-9][0-9]{0,9}", value):
        if int(value[5:]) <= 2147483647:
            return value
    if value.startswith("draft-"):
        try:
            if str(UUID(value[6:])) == value[6:]:
                return value
        except ValueError:
            pass
    raise ValueError("Expected note-{positive integer} or draft-{canonical UUID}")


class NotebookAssistantSend(BaseModel):
    model_config = ConfigDict(extra="forbid")

    workspace_id: UUID
    question: str = Field(min_length=1, max_length=900)
    page_content: str = Field(default="", max_length=60000)
    selection: str = Field(default="", max_length=20000)
    model: str | None = Field(default=None, max_length=200)
    output_language: Literal["vi", "en"] = "vi"
    expected_revision: int = Field(ge=0, le=9223372036854775806, strict=True)
    idempotency_key: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]*$")

    @field_validator("question")
    @classmethod
    def nonempty_question(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Question cannot be blank")
        return value.strip()

    @field_validator("model")
    @classmethod
    def clean_model(cls, value: str | None) -> str | None:
        return value.strip() or None if value is not None else None


class NotebookAssistantMessage(BaseModel):
    id: UUID
    role: Literal["user", "assistant"]
    content: str
    model: str | None = None
    provider: str | None = None
    page_hash: str
    created_at: datetime


class NotebookAssistantHistory(BaseModel):
    page_key: str
    revision: int
    messages: list[NotebookAssistantMessage]
