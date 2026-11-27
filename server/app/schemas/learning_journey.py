from typing import Literal
from uuid import UUID, uuid4
from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator


class Objective(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: UUID = Field(default_factory=uuid4)
    title: str = Field(min_length=1, max_length=300)
    document_ids: list[UUID] = Field(default_factory=list, max_length=20)
    prerequisites: list[UUID] = Field(default_factory=list, max_length=20)


class Module(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    id: UUID = Field(default_factory=uuid4)
    title: str = Field(min_length=1, max_length=200)
    objectives: list[Objective] = Field(min_length=1, max_length=10)


class DeclaredProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    background: str = Field(default="", max_length=2000)
    preferences: str = Field(default="", max_length=1000)
    minutes: int = Field(default=25, ge=1, le=180, strict=True)


class JourneyOutline(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workspace_id: UUID
    expected_revision: int = Field(ge=0, strict=True)
    idempotency_key: UUID
    profile: DeclaredProfile = Field(default_factory=DeclaredProfile)
    modules: list[Module] = Field(min_length=1, max_length=8)

    @model_validator(mode="after")
    def dependencies(self):
        items = [item for module in self.modules for item in module.objectives]
        keys = {item.id for item in items}
        if len(keys) != len(items) or len({module.id for module in self.modules}) != len(self.modules):
            raise ValueError("IDs must be unique")
        graph = {item.id: item.prerequisites for item in items}
        visiting, done = set(), set()
        def visit(key):
            if key in visiting or key not in keys:
                return False
            if key in done:
                return True
            visiting.add(key)
            if not all(visit(dep) for dep in graph[key]):
                return False
            visiting.remove(key)
            done.add(key)
            return True
        if not all(visit(key) for key in keys):
            raise ValueError("Objective prerequisites must form an acyclic path")
        return self


class JourneyAction(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workspace_id: UUID
    expected_revision: int = Field(ge=1, strict=True)
    idempotency_key: UUID
    action: Literal["commit", "start", "pause", "resume", "hint", "question", "finish", "archive"]
    objective_id: UUID | None = None
    resource_kind: Literal["quiz", "flashcards", "artifact"] | None = None
    resource_id: UUID | None = None
    text: str = Field(default="", max_length=2000)
    override: bool = False


class JourneyAttempt(BaseModel):
    model_config = ConfigDict(extra="forbid")
    workspace_id: UUID
    expected_revision: int = Field(ge=1, strict=True)
    idempotency_key: UUID
    answers: list[StrictInt | None] = Field(min_length=1, max_length=100)
