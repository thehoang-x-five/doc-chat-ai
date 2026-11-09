"""Strict configuration DTOs for persisted, owner-private Agents."""

from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.services.agentic.agent_registry import build_product_agent_registry


AgentIcon = Literal["bot", "book", "search", "graduation-cap", "shield"]
AGENT_ICONS = ["bot", "book", "search", "graduation-cap", "shield"]


class StrictAgentModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class AgentConfig(StrictAgentModel):
    capability: Literal[
        "CoordinatorAgent", "MultimodalEvidenceAgent", "LearningDecisionAgent", "CriticVerificationAgent"
    ] = "CoordinatorAgent"
    instructions: str = Field(default="", max_length=12000)
    model: str | None = Field(default=None, min_length=1, max_length=160)
    temperature: float = Field(default=0.1, ge=0, le=2, allow_inf_nan=False)
    max_output_tokens: int = Field(default=3200, ge=128, le=8000, strict=True)
    tool_ids: list[str] = Field(default_factory=list, max_length=16)

    @model_validator(mode="after")
    def registered_tools_only(self):
        capability = build_product_agent_registry().get(self.capability)
        if len(set(self.tool_ids)) != len(self.tool_ids):
            raise ValueError("Tool grants must not contain duplicate IDs")
        if set(self.tool_ids) - capability.allowed_tools:
            raise ValueError("Tool grants must belong to the selected server-owned capability")
        self.tool_ids = sorted(self.tool_ids)
        return self


class AgentWrite(StrictAgentModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(default="", max_length=1000)
    icon: AgentIcon = "bot"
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
    status: Literal["active", "removed"]
    version: int
    agent_status: Literal["enabled", "disabled", "deleted"]
    added_at: datetime
    updated_at: datetime


class AgentMemberListResponse(BaseModel):
    items: list[AgentMemberResponse]
    total: int
