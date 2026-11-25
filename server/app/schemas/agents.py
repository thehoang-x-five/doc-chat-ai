"""Strict configuration DTOs for persisted, owner-private Agents."""

from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator



AgentIcon = Literal["bot", "book", "search", "graduation-cap", "shield"]
AGENT_ICONS = ["bot", "book", "search", "graduation-cap", "shield"]


class StrictAgentModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class AgentConfig(StrictAgentModel):
    capability: Literal[
        "AssistantAgent", "CoordinatorAgent", "MultimodalEvidenceAgent", "LearningDecisionAgent", "CriticVerificationAgent"
    ] = "CoordinatorAgent"
    instructions: str = Field(default="", max_length=12000)
    reply_language: Literal["auto", "vi", "en", "zh", "ja", "ko"] = "auto"
    response_style: Literal["default", "concise", "step_by_step", "socratic"] = "default"
    model: str | None = Field(default=None, min_length=1, max_length=160)
    temperature: float = Field(default=0.1, ge=0, le=2, allow_inf_nan=False)
    max_output_tokens: int = Field(default=3200, ge=128, le=8000, strict=True)
    tool_ids: list[str] = Field(default_factory=list, max_length=16)
    skill_ids: list[str] = Field(default_factory=list, max_length=16)
    document_ids: list[UUID] = Field(default_factory=list, max_length=50)
    memory: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def registered_tools_only(self):
        from app.services.agentic.agent_registry import build_product_agent_registry
        from app.services.agentic.skills import validate_skill_ids
        validate_skill_ids(self.skill_ids)
        if any(not item.strip() or len(item) > 2000 for item in self.memory):
            raise ValueError("Memory entries must contain 1 to 2000 characters")
        if len(set(self.document_ids)) != len(self.document_ids):
            raise ValueError("Duplicate documents")
        capability = build_product_agent_registry().get(self.capability)
        if len(set(self.tool_ids)) != len(self.tool_ids):
            raise ValueError("Tool grants must not contain duplicate IDs")
        if set(self.tool_ids) - capability.allowed_tools:
            raise ValueError("Tool grants must belong to the selected server-owned capability")
        self.tool_ids = sorted(self.tool_ids)
        return self


class AgentAppearance(StrictAgentModel):
    color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    image: str | None = Field(default=None, max_length=100000)

    @field_validator("image")
    @classmethod
    def raster_avatar(cls, value):
        from app.services.agentic.avatar import normalize_avatar
        return normalize_avatar(value)


class AgentWrite(StrictAgentModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=1000)
    icon: AgentIcon = "bot"
    appearance: AgentAppearance = Field(default_factory=AgentAppearance)
    status: Literal["enabled", "disabled"] = "enabled"
    config: AgentConfig = Field(default_factory=AgentConfig)


class AgentCreate(AgentWrite):
    id: UUID = Field(default_factory=uuid4)


class AgentUpdate(AgentWrite):
    expected_revision: int = Field(ge=1, strict=True)


class AgentClone(StrictAgentModel):
    id: UUID = Field(default_factory=uuid4)
    name: str = Field(min_length=1, max_length=100)
    expected_revision: int = Field(ge=1, strict=True)


class AgentChatStart(StrictAgentModel):
    id: UUID = Field(default_factory=uuid4)
    expected_revision: int = Field(ge=1, strict=True)


class AgentResponse(AgentWrite):
    id: UUID
    workspace_id: UUID
    owner_id: UUID
    current_revision: int
    created_at: datetime
    updated_at: datetime


class AgentListResponse(BaseModel):
    items: list[AgentResponse]
    total: int


class AgentRevisionResponse(BaseModel):
    id: UUID
    revision: int
    snapshot: dict
    created_by: UUID | None
    created_at: datetime


class AgentRevisionListResponse(BaseModel):
    items: list[AgentRevisionResponse]
    total: int


class AgentMemberCreate(StrictAgentModel):
    agent_id: UUID


class AgentMemberUpdate(StrictAgentModel):
    expected_version: int = Field(ge=1, strict=True)
    status: Literal["active", "removed"]


class AgentMemberResponse(BaseModel):
    agent_id: UUID
    name: str
    description: str
    icon: AgentIcon
    appearance: AgentAppearance = Field(default_factory=AgentAppearance)
    status: Literal["active", "removed"]
    version: int
    agent_status: Literal["enabled", "disabled", "deleted"]
    added_at: datetime
    updated_at: datetime


class AgentMemberListResponse(BaseModel):
    items: list[AgentMemberResponse]
    total: int


class GroupWhiteboardEntry(StrictAgentModel):
    id: UUID
    source_message_id: UUID | None = None
    source_run_id: UUID | None = None
    source_exchange_id: UUID | None = None
    source_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    author_id: UUID | None = None
    author_name: str = Field(min_length=1, max_length=100)
    quote: str = Field(min_length=1, max_length=4000)
    pinned_at: datetime

    @model_validator(mode="after")
    def validate_source(self):
        if (self.source_message_id is None) == (self.source_run_id is None) or (self.source_run_id and not self.source_exchange_id):
            raise ValueError("Choose one saved Message or public run exchange")
        return self


class AgentMemoryCreate(StrictAgentModel):
    id: UUID = Field(default_factory=uuid4)
    content: str = Field(min_length=1, max_length=2000)
    expiry_days: int | None = Field(default=None, ge=1, le=3650, strict=True)


class AgentMemoryResolve(StrictAgentModel):
    expected_revision: int = Field(ge=1, strict=True)
    action: Literal["approve", "reject", "delete"]


class AgentMemoryUpdate(StrictAgentModel):
    expected_revision: int = Field(ge=1, strict=True)
    content: str = Field(min_length=1, max_length=2000)
    expiry_days: int | None = Field(default=None, ge=1, le=3650, strict=True)


class AgentMemoryRestore(StrictAgentModel):
    expected_revision: int = Field(ge=1, strict=True)
    target_revision: int = Field(ge=1, strict=True)


class AgentMemoryUndoMerge(StrictAgentModel):
    expected_revision: int = Field(ge=1, strict=True)


class AgentMemoryMergeSource(StrictAgentModel):
    id: UUID
    expected_revision: int = Field(ge=1, strict=True)


class AgentMemoryMerge(AgentMemoryCreate):
    sources: list[AgentMemoryMergeSource] = Field(min_length=2, max_length=10)

    @model_validator(mode="after")
    def distinct_sources(self):
        if len({row.id for row in self.sources}) != len(self.sources) or self.id in {row.id for row in self.sources}:
            raise ValueError("Choose distinct source memories and a new merge ID")
        return self


class GroupWhiteboardPin(StrictAgentModel):
    expected_revision: int = Field(ge=1, strict=True)
    source_message_id: UUID | None = None
    source_run_id: UUID | None = None
    source_exchange_id: UUID | None = None
    quote: str | None = Field(default=None, min_length=1, max_length=4000)

    @model_validator(mode="after")
    def validate_source(self):
        if (self.source_message_id is None) == (self.source_run_id is None) or (self.source_run_id and not self.source_exchange_id):
            raise ValueError("Choose one saved Message or public run exchange")
        return self


class AgentGroupConfig(StrictAgentModel):
    name: str = Field(default="", max_length=100)
    description: str = Field(default="", max_length=1000)
    appearance: AgentAppearance = Field(default_factory=AgentAppearance)
    enabled: bool = False
    coordinator_id: UUID | None = None
    skill_ids: list[str] = Field(default_factory=list, max_length=16)
    document_ids: list[UUID] = Field(default_factory=list, max_length=50)
    memory: list[str] = Field(default_factory=list, max_length=20)
    member_instructions: dict[UUID, str] = Field(default_factory=dict, max_length=8)
    whiteboard: list[GroupWhiteboardEntry] = Field(default_factory=list, max_length=16)
    max_rounds: int = Field(default=2, ge=1, le=12, strict=True)

    @model_validator(mode="after")
    def valid_group(self):
        from app.services.agentic.skills import validate_skill_ids
        if self.enabled and self.coordinator_id is None:
            raise ValueError("A group requires a coordinator")
        validate_skill_ids(self.skill_ids)
        if len(set(self.document_ids)) != len(self.document_ids):
            raise ValueError("Duplicate group documents")
        if any(not item.strip() or len(item) > 2000 for item in self.memory):
            raise ValueError("Memory entries must contain 1 to 2000 characters")
        if any(not text.strip() or len(text) > 3000 for text in self.member_instructions.values()):
            raise ValueError("Member instructions must contain 1 to 3000 characters")
        if len({entry.id for entry in self.whiteboard}) != len(self.whiteboard):
            raise ValueError("Duplicate whiteboard entries")
        if sum(len(entry.quote) for entry in self.whiteboard) > 16000:
            raise ValueError("Whiteboard context must not exceed 16000 characters")
        return self


class AgentGroupUpdate(AgentGroupConfig):
    expected_revision: int = Field(ge=0, strict=True)


class AgentGroupCreate(AgentGroupConfig):
    id: UUID = Field(default_factory=uuid4)
    name: str = Field(min_length=1, max_length=100)
    enabled: bool = True
    max_rounds: int = Field(default=7, ge=1, le=12, strict=True)
    member_ids: list[UUID] = Field(min_length=2, max_length=8)

    @model_validator(mode="after")
    def distinct_members(self):
        if len(set(self.member_ids)) != len(self.member_ids) or self.coordinator_id not in self.member_ids:
            raise ValueError("Choose distinct members including the coordinator")
        return self


class SkillCreate(StrictAgentModel):
    id: UUID = Field(default_factory=uuid4)
    markdown: str = Field(min_length=1, max_length=32768)

    @model_validator(mode="after")
    def markdown_package(self):
        from app.services.agentic.skills import parse_skill
        parse_skill(self.markdown, allow_legacy=False)
        return self


class SkillUpdate(SkillCreate):
    expected_revision: int = Field(ge=1, strict=True)
