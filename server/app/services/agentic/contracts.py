"""Typed, versioned contracts shared by the P0/P1 agentic runtime."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, model_validator


WORKFLOW_VERSION = "autonomous-learning-p2:v1"
EVENT_SCHEMA_VERSION = "agent-event:v1"


class ExecutionMode(str, Enum):
    AUTO = "auto"
    FAST = "fast"
    RAG = "rag"
    MULTI_AGENT = "multi_agent"


class WorkflowVariant(str, Enum):
    P0 = "p0"
    P1 = "p1"
    P2 = "p2"


class VerificationStatus(str, Enum):
    SUPPORTED = "supported"
    CONTRADICTED = "contradicted"
    INSUFFICIENT = "insufficient"
    UNVERIFIABLE = "unverifiable"


class VerificationAction(str, Enum):
    ACCEPT = "accept"
    RETRIEVE_MORE = "retrieve_more"
    REVISE = "revise"
    REFUSE = "refuse"


class LearningActionType(str, Enum):
    DIAGNOSTIC_QUIZ = "diagnostic_quiz"
    REVIEW_CONCEPT = "review_concept"
    PRACTICE_QUIZ = "practice_quiz"
    REVIEW_FLASHCARDS = "review_flashcards"
    CREATE_STUDY_PLAN = "create_study_plan"


class EvidenceLocator(BaseModel):
    page_start: int | None = None
    page_end: int | None = None
    paragraph: str | None = None
    paragraph_index: int | None = None
    slide_index: int | None = None
    bbox: dict[str, Any] | list[float] | None = None
    sheet_name: str | None = None
    row_start: int | None = None
    row_end: int | None = None
    columns: list[str] = Field(default_factory=list)
    cell_range: str | None = None
    timestamp_start_ms: int | None = None
    timestamp_end_ms: int | None = None
    source_url: str | None = None
    span_start: int | None = None
    span_end: int | None = None


class Evidence(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    source_type: Literal[
        "document", "web", "image", "audio", "video", "table", "memory", "assessment"
    ] = "document"
    modality: Literal["text", "image", "audio", "video", "table", "mixed"] = "text"
    document_id: UUID | None = None
    chunk_id: UUID | None = None
    artifact_id: UUID | None = None
    title: str = ""
    excerpt: str
    locator: EvidenceLocator = Field(default_factory=EvidenceLocator)
    retrieval_score: float = Field(default=0.0, ge=0.0)
    rerank_score: float | None = Field(default=None, ge=0.0)
    provenance: list[dict[str, Any]] = Field(default_factory=list)
    content_hash: str
    access_scope: str
    tool_name: str
    tool_version: str


class EvidenceBundle(BaseModel):
    query: str
    evidence: list[Evidence] = Field(default_factory=list)
    coverage_score: float = Field(default=0.0, ge=0.0, le=1.0)
    conflicts: list[dict[str, Any]] = Field(default_factory=list)
    retrieval_queries: list[str] = Field(default_factory=list)
    exhausted: bool = False


class LearningSignal(BaseModel):
    source_type: Literal["quiz", "flashcard", "artifact", "observation"]
    source_id: UUID
    concept_key: str
    title: str
    score: float = Field(ge=0.0, le=1.0)
    weight: float = Field(default=1.0, gt=0.0, le=10.0)
    observed_at: datetime


class LearnerConceptState(BaseModel):
    concept_key: str
    title: str
    mastery: float = Field(ge=0.0, le=1.0)
    confidence: float = Field(ge=0.0, le=1.0)
    attempts: int = Field(default=0, ge=0)
    last_observed_at: datetime | None = None
    next_review_at: datetime | None = None
    source_ids: list[UUID] = Field(default_factory=list)


class LearnerGoalState(BaseModel):
    id: UUID
    title: str
    target_date: datetime | None = None
    available_minutes_per_day: int | None = Field(default=None, ge=1, le=1440)
    constraints: dict[str, Any] = Field(default_factory=dict)


class LearnerProfile(BaseModel):
    user_id: UUID
    workspace_id: UUID
    concepts: list[LearnerConceptState] = Field(default_factory=list)
    goals: list[LearnerGoalState] = Field(default_factory=list)
    signals: list[LearningSignal] = Field(default_factory=list)
    profile_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    generated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class LearningActionCandidate(BaseModel):
    action_type: LearningActionType
    title: str
    concept_key: str | None = None
    priority_score: float = Field(ge=0.0, le=1.0)
    expected_benefit: float = Field(ge=0.0, le=1.0)
    estimated_minutes: int = Field(ge=1, le=1440)
    difficulty: Literal["foundation", "standard", "advanced"] = "standard"
    rationale_summary: str
    evidence_ids: list[UUID] = Field(default_factory=list)
    approval_required: bool = False


class LearningDecision(BaseModel):
    primary_action: LearningActionCandidate
    alternatives: list[LearningActionCandidate] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    rationale_summary: str
    profile_confidence: float = Field(ge=0.0, le=1.0)
    algorithm_version: str
    approval_required: bool = False


class Claim(BaseModel):
    id: str
    text: str
    evidence_ids: list[UUID] = Field(default_factory=list)


class ClaimVerification(BaseModel):
    claim_id: str
    claim_text: str = ""
    status: VerificationStatus
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_ids: list[UUID] = Field(default_factory=list)
    reason_summary: str = ""


class VerificationResult(BaseModel):
    action: VerificationAction
    claims: list[ClaimVerification] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    summary: str = ""
    follow_up_queries: list[str] = Field(default_factory=list)
    revised_answer: str | None = None
    decision_status: VerificationStatus | None = None
    decision_issues: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_action_payload(self) -> "VerificationResult":
        if self.action == VerificationAction.RETRIEVE_MORE and not self.follow_up_queries:
            raise ValueError("retrieve_more requires at least one follow-up query")
        if self.action == VerificationAction.REVISE and not self.revised_answer:
            raise ValueError("revise requires revised_answer")
        return self


class AgentAction(BaseModel):
    action: str
    input_summary: str
    evidence_ids: list[UUID] = Field(default_factory=list)
    decision: str | None = None
    latency_ms: int = Field(default=0, ge=0)
    error_code: str | None = None


class ToolResult(BaseModel):
    success: bool
    data: dict[str, Any] | list[Any] | None = None
    evidence: list[Evidence] = Field(default_factory=list)
    error_code: str | None = None
    error_message: str | None = None
    retryable: bool = False
    latency_ms: int = Field(default=0, ge=0)


class AgentStepPlan(BaseModel):
    step_key: str
    sequence: int = Field(ge=1)
    agent: str
    objective: str
    depends_on: list[str] = Field(default_factory=list)


class RunBudget(BaseModel):
    max_steps: int = Field(default=8, ge=3, le=20)
    max_replans: int = Field(default=1, ge=0, le=2)
    max_tool_calls: int = Field(default=4, ge=1, le=12)
    timeout_seconds: float = Field(default=180.0, ge=15.0, le=600.0)
    max_input_tokens: int = Field(default=16000, ge=1000, le=200000)
    max_output_tokens: int = Field(default=2400, ge=128, le=16000)
    max_cost_usd: float = Field(default=1.0, ge=0.0, le=100.0)


class ExecutionContext(BaseModel):
    run_id: UUID = Field(default_factory=uuid4)
    user_id: UUID
    workspace_id: UUID
    conversation_id: UUID | None = None
    request_message_id: UUID | None = None
    chat_mode: Literal["rag_only", "hybrid", "llm_only"]
    model_requested: str | None = None
    document_ids: list[UUID] = Field(default_factory=list)
    policy_version: str = "agentic-policy:v1"
    workflow_variant: WorkflowVariant = WorkflowVariant.P1
    approval_mode: Literal["auto", "manual"] = "manual"


class RunProvenance(BaseModel):
    workflow_version: str = WORKFLOW_VERSION
    agent_versions: dict[str, str]
    prompt_versions: dict[str, str]
    prompt_hashes: dict[str, str]
    tool_versions: dict[str, str]
    policy_version: str
    model_requested: str | None = None
    model_used: dict[str, str] = Field(default_factory=dict)
    retrieval_config_version: str
    retrieval_config_hash: str
    decision_algorithm_version: str | None = None
    dataset_version: str | None = None
    code_commit_sha: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AgentEventEnvelope(BaseModel):
    event_id: UUID = Field(default_factory=uuid4)
    schema_version: str = EVENT_SCHEMA_VERSION
    run_id: UUID
    sequence: int = Field(ge=1)
    event_type: Literal[
        "run_started",
        "step_started",
        "evidence_found",
        "learning_decision",
        "approval_required",
        "verification",
        "replanned",
        "completed",
        "failed",
    ]
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    payload: dict[str, Any] = Field(default_factory=dict)


class WorkflowResult(BaseModel):
    run_id: UUID
    route: str
    variant: WorkflowVariant
    status: Literal["completed", "refused", "failed", "cancelled"]
    answer: str
    evidence: list[Evidence] = Field(default_factory=list)
    verification: VerificationResult | None = None
    learning_decision: LearningDecision | None = None
    trace: list[AgentAction] = Field(default_factory=list)
    provider: str | None = None
    model: str | None = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_ms: int = 0
