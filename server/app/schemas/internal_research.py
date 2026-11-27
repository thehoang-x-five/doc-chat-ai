from typing import Literal
from uuid import UUID, uuid4
from pydantic import BaseModel, ConfigDict, Field


class ResearchSection(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    title: str = Field(min_length=1, max_length=200)
    question: str = Field(min_length=1, max_length=900)


class ResearchCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: UUID = Field(default_factory=uuid4)
    workspace_id: UUID
    requirement: str = Field(min_length=1, max_length=2000)
    sections: list[ResearchSection] = Field(min_length=1, max_length=6)
    document_ids: list[UUID] = Field(min_length=1, max_length=20)
    retrieval_budget: int = Field(default=6, ge=1, le=12, strict=True)


class ResearchAction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workspace_id: UUID
    expected_revision: int = Field(ge=1, strict=True)
    idempotency_key: UUID
    action: Literal["approve", "step", "cancel", "resume"]


class ResearchExport(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workspace_id: UUID
    expected_revision: int = Field(ge=1, strict=True)
    format: Literal["md", "txt", "csv", "json", "docx", "xlsx", "pdf", "pptx"]
