"""Notebook assistant wire contracts. No client history or authority is accepted."""
from datetime import datetime
import re
from typing import Literal
from uuid import UUID
from app.schemas.run_contract import PublicRunContract

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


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
    thread_id: UUID | None = None
    question: str = Field(min_length=1, max_length=900)
    page_content: str = Field(default="", max_length=60000)
    selection: str = Field(default="", max_length=20000)
    model: str | None = Field(default=None, max_length=200)
    output_language: Literal["vi", "en"] = "vi"
    expected_revision: int = Field(ge=0, le=9223372036854775806, strict=True)
    idempotency_key: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]*$")
    document_ids: list[UUID] = Field(default_factory=list, max_length=20)
    has_image: bool = Field(default=False, strict=True)
    image_data: str | None = None
    image_mime_type: str | None = None

    @model_validator(mode="after")
    def validate_image(self):
        from app.schemas.chat import _validate_chat_image
        if self.has_image != bool(self.image_data) or (not self.has_image and self.image_mime_type):
            raise ValueError("Image flag, data and MIME must be provided together")
        if self.has_image:
            _validate_chat_image(self.image_data, self.image_mime_type)
        return self

    @field_validator("document_ids")
    @classmethod
    def distinct_documents(cls, value: list[UUID]) -> list[UUID]:
        if len(set(value)) != len(value):
            raise ValueError("Duplicate document selection")
        return value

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
    run_contract: PublicRunContract | None = None
    id: UUID
    role: Literal["user", "assistant"]
    content: str
    model: str | None = None
    provider: str | None = None
    page_hash: str
    created_at: datetime
    citations: list[dict] = Field(default_factory=list)
    quality: dict = Field(default_factory=dict)
    attached_image: str | None = None
    document_files: list[dict] = Field(default_factory=list)
    document_file_error: str | None = None


class NotebookAssistantHistory(BaseModel):
    page_key: str
    thread_id: UUID | None = None
    revision: int
    messages: list[NotebookAssistantMessage]


class NotebookThreadCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workspace_id: UUID
    idempotency_key: UUID
    title: str = Field(default="", max_length=120)


class NotebookProposalCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workspace_id: UUID
    thread_id: UUID | None = None
    message_id: UUID
    operation: Literal["insert", "replace", "delete", "comment"]
    page_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    start: int = Field(ge=0, le=60000, strict=True)
    end: int = Field(ge=0, le=60000, strict=True)
    idempotency_key: UUID
    artifact_id: UUID | None = None
    artifact_kind: Literal["quiz", "flashcards", "artifact"] | None = None

    @model_validator(mode="after")
    def anchor_order(self):
        if bool(self.artifact_id) != bool(self.artifact_kind) or self.artifact_id and self.operation != "insert":
            raise ValueError("A learning reference needs a kind and ID with an explicit insert proposal")
        if self.end < self.start or (self.operation in {"replace", "delete", "comment"} and self.end == self.start):
            raise ValueError("Select a nonempty exact passage for this operation")
        if self.operation == "insert" and self.end != self.start:
            raise ValueError("Insert needs one exact position")
        return self


class NotebookProposalResolve(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workspace_id: UUID
    decision: Literal["accept", "reject"]
    expected_page_hash: str = Field(pattern=r"^[a-f0-9]{64}$")


class NotebookPromote(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workspace_id: UUID
    idempotency_key: UUID
    expected_revision: int = Field(ge=0)
    page_content: str = Field(min_length=1, max_length=60000)
    expected_page_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    confirmed: Literal[True]


class NotebookAnchorWrite(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workspace_id: UUID
    thread_id: UUID
    expected_revision: int = Field(ge=0)
    page_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    block_id: UUID
    start: int = Field(ge=0, le=60000, strict=True)
    end: int = Field(ge=1, le=60000, strict=True)
    text: str = Field(min_length=1, max_length=12000)
