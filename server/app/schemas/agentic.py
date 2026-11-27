"""Public API schemas for persistent P0/P1 run inspection."""

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, Field


class AgentRunResponse(BaseModel):
    id: UUID
    workspace_id: UUID
    user_id: UUID
    conversation_id: UUID | None
    request_message_id: UUID | None
    goal: str
    route: str
    variant: str
    status: str
    workflow_version: str
    state_version: int
    state: dict[str, Any] = Field(validation_alias="state_json")
    plan: list[dict[str, Any]] = Field(validation_alias="plan_json")
    budget: dict[str, Any] = Field(validation_alias="budget_json")
    provenance: dict[str, Any] = Field(validation_alias="provenance_json")
    trace_id: str | None
    error_code: str | None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True, "populate_by_name": True}


class AgentRunControlResponse(BaseModel):
    """Public lifecycle metadata, never private actor configuration/history."""
    id: UUID
    conversation_id: UUID
    request_message_id: UUID | None
    response_message_id: UUID | None
    request_source: Literal["new_message", "edit_reprocess"] | None = None
    status: str
    state_version: int
    event_sequence: int
    error_code: str | None
    created_at: datetime
    updated_at: datetime
    model_config = {"from_attributes": True}


class AgentStepResponse(BaseModel):
    id: UUID
    run_id: UUID
    step_key: str
    sequence: int
    agent: str
    objective: str
    status: str
    attempt: int
    input_summary: str | None
    output_summary: str | None
    confidence: float | None
    provider_used: str | None
    model_used: str | None
    input_tokens: int
    output_tokens: int
    cost_usd: float
    error_code: str | None
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None

    model_config = {"from_attributes": True}


class AgentEventResponse(BaseModel):
    event_id: UUID
    schema_version: str
    run_id: UUID
    sequence: int
    event_type: str
    occurred_at: datetime = Field(validation_alias="created_at")
    payload: dict[str, Any] = Field(validation_alias="payload_json")

    model_config = {"from_attributes": True, "populate_by_name": True}


class AgentEventListResponse(BaseModel):
    items: list[AgentEventResponse]
    next_sequence: int


class AgentDecisionResponse(BaseModel):
    id: UUID
    run_id: UUID
    step_id: UUID | None
    decision_type: str
    options_json: list[Any]
    selected_option: str
    rationale_summary: str
    confidence: float
    evidence_ids: list[UUID]
    approval_required: bool
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class HumanApprovalResponse(BaseModel):
    contract_version: str | None = None
    payload_hash: str | None = None
    expires_at: datetime | None = None
    id: UUID
    run_id: UUID
    decision_id: UUID
    requested_action: str
    status: str
    resolved_by: UUID | None
    execution_job_id: UUID | None
    comment: str | None
    requested_at: datetime
    resolved_at: datetime | None

    model_config = {"from_attributes": True}


class ResolveApprovalRequest(BaseModel):
    model_config = {"extra": "forbid"}
    action: str = Field(pattern="^(approve|reject)$")
    comment: str | None = Field(default=None, max_length=1000)


class StudyRecommendationResponse(BaseModel):
    id: UUID
    run_id: UUID | None
    decision_id: UUID | None
    action_type: str
    title: str
    rationale_summary: str
    confidence: float
    priority_score: float
    expected_benefit: float
    estimated_minutes: int
    difficulty: str
    evidence_ids: list[UUID]
    alternatives_json: list[dict[str, Any]]
    approval_required: bool
    status: str
    algorithm_version: str
    created_at: datetime

    model_config = {"from_attributes": True}
