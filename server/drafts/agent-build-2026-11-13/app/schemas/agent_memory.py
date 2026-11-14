"""Strict memory proposals and revision-checked human decisions."""
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator


class MemoryWrite(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: UUID = Field(default_factory=uuid4)
    content: str = Field(min_length=1, max_length=2000)
    retention_days: int = Field(default=365, ge=1, le=3650, strict=True)


class MemoryDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1, strict=True)
    action: Literal["approve", "reject", "delete", "restore"]


class MemoryConsolidation(MemoryWrite):
    kind: Literal["summary", "profile"] = "summary"
    source_ids: list[UUID] = Field(min_length=1, max_length=20)
    source_revisions: dict[UUID, int] = Field(min_length=1, max_length=20)

    @model_validator(mode="after")
    def matching_sources(self):
        if len(set(self.source_ids)) != len(self.source_ids) or set(self.source_ids) != set(self.source_revisions):
            raise ValueError("Distinct source IDs and one revision per source are required")
        if any(type(value) is not int or value < 1 for value in self.source_revisions.values()):
            raise ValueError("Source revisions must be positive integers")
        return self
