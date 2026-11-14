"""Strict, reviewable Notebook requests. Agent text never controls scope."""
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictNotebookModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NotebookPageSave(StrictNotebookModel):
    expected_revision: int = Field(ge=1, strict=True)
    expected_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    content: str = Field(min_length=1, max_length=120000)


class NotebookThreadCreate(StrictNotebookModel):
    id: UUID
    agent_id: UUID
    agent_revision: int = Field(ge=1, strict=True)
    expected_content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    title: str = Field(default="Notebook conversation", min_length=1, max_length=160)
    selection: str = Field(default="", max_length=4000)


class NotebookSuggestion(StrictNotebookModel):
    operation: Literal["insert", "replace", "delete", "comment"]
    revision: int = Field(ge=1, strict=True)
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    block_id: str | None = Field(default=None, max_length=36)
    markdown: str = Field(default="", max_length=20000)
    explanation: str = Field(default="", max_length=2000)

    @model_validator(mode="after")
    def meaningful(self):
        if self.operation in {"replace", "delete"} and not self.block_id:
            raise ValueError("Replace and delete require a current block ID")
        if self.operation in {"insert", "replace"} and not self.markdown.strip():
            raise ValueError("Insertion and replacement require Markdown")
        if self.operation == "comment" and not (self.markdown.strip() or self.explanation.strip()):
            raise ValueError("A comment requires feedback")
        return self
