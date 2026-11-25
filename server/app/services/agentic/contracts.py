"""Typed, versioned contracts shared by the P0/P1 agentic runtime."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, model_validator
from app.schemas.agents import AgentAppearance, AgentConfig, AgentGroupConfig


P0_P1_WORKFLOW_VERSION = "evidence-critic-p1:v6"
P3_WORKFLOW_VERSION = "supervisor-dag-p3:v14"
WORKFLOW_VERSION = "autonomous-learning-p2:v6"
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
    P3 = "p3"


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


class ClaimKind(str, Enum):
    FACTUAL = "factual"
    RECOMMENDATION = "recommendation"
    LIMITATION = "limitation"
    PROCEDURAL = "procedural"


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


class LearnerChatRequest(BaseModel):
    kind: Literal["examples", "step_by_step", "concise", "visual", "teach_first", "practice_first"]
    preferred: bool
    message_id: UUID
    conversation_id: UUID
    observed_at: datetime


class LearnerRecentActivity(BaseModel):
    kind: Literal["artifact", "task"]
    source_id: UUID
    title: str
    observed_at: datetime


class LearnerContext(BaseModel):
    window_days: int = 30
    messages_scanned: int = 0
    messages_limit: int = 100
    chat_truncated: bool = False
    # Scoped recent requests are context, never assessed mastery or permanent memory.
    chat_requests: list[LearnerChatRequest] = Field(default_factory=list)
    recent_activity: list[LearnerRecentActivity] = Field(default_factory=list)


class LearnerQuizTrend(BaseModel):
    quiz_id: UUID
    title: str
    previous_percent: float
    latest_percent: float
    previous_at: datetime
    latest_at: datetime


class LearnerSuggestedStep(BaseModel):
    action_type: LearningActionType
    concept_key: str | None = None
    topic: str | None = None
    estimated_minutes: int
    rationale: str


class LearnerProfile(BaseModel):
    user_id: UUID
    workspace_id: UUID
    concepts: list[LearnerConceptState] = Field(default_factory=list)
    goals: list[LearnerGoalState] = Field(default_factory=list)
    signals: list[LearningSignal] = Field(default_factory=list)
    context: LearnerContext = Field(default_factory=LearnerContext)
    quiz_trends: list[LearnerQuizTrend] = Field(default_factory=list)
    suggested_step: LearnerSuggestedStep | None = None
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
    score_semantics: Literal["heuristic_not_probability"] = "heuristic_not_probability"


class Claim(BaseModel):
    id: str
    text: str
    claim_type: ClaimKind = ClaimKind.FACTUAL
    evidence_ids: list[UUID] = Field(default_factory=list)


class ClaimVerification(BaseModel):
    claim_id: str
    claim_text: str = ""
    claim_type: ClaimKind = ClaimKind.FACTUAL
    status: VerificationStatus
    confidence: float = Field(ge=0.0, le=1.0)
    evidence_ids: list[UUID] = Field(default_factory=list)
    reason_summary: str = ""
    source_quote: str = Field(default="", max_length=500)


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
    task_type: str = "generic"
    requested_tools: list[str] = Field(default_factory=list)
    risk: Literal["read_only", "write", "destructive", "expensive", "external"] = "read_only"
    parallel_group: str | None = None
    timeout_seconds: float | None = Field(default=None, gt=0.0, le=600.0)


class TypedExecutionPlan(BaseModel):
    goal: str
    workflow_version: str
    tasks: list[AgentStepPlan]
    max_parallel_tasks: int = Field(default=1, ge=1, le=8)


class RunBudget(BaseModel):
    max_steps: int = Field(default=8, ge=3, le=20)
    max_replans: int = Field(default=1, ge=0, le=2)
    max_tool_calls: int = Field(default=4, ge=1, le=12)
    timeout_seconds: float = Field(default=180.0, ge=15.0, le=600.0)
    max_input_tokens: int = Field(default=16000, ge=1000, le=200000)
    max_output_tokens: int = Field(default=5000, ge=128, le=16000)
    max_cost_usd: float = Field(default=1.0, ge=0.0, le=100.0)


class AgentExecutionSnapshot(BaseModel):
    """Server-resolved private configuration; never serialize into public events."""

    model_config = {"extra": "forbid"}
    agent_id: UUID
    revision: int = Field(ge=1)
    membership_version: int = Field(ge=1)
    name: str = Field(min_length=1, max_length=100)
    icon: str
    appearance: AgentAppearance = Field(default_factory=AgentAppearance)
    config: AgentConfig
    skills: list[dict[str, Any]] = Field(default_factory=list)

    def public_identity(self, *, include_appearance: bool = True) -> dict[str, Any]:
        identity = {"id": str(self.agent_id), "revision": self.revision, "name": self.name, "icon": self.icon}
        if include_appearance:
            identity["appearance"] = self.appearance.model_dump(mode="json")
        return identity


class GroupExecutionSnapshot(BaseModel):
    revision: int = Field(ge=1)
    config: AgentGroupConfig
    members: list[AgentExecutionSnapshot] = Field(min_length=1, max_length=8)
    skills: list[dict[str, Any]] = Field(default_factory=list)


class WorkspaceReadReceipt(BaseModel):
    """Server-produced dependencies of an actor workspace read, without text."""

    model_config = {"extra": "forbid"}
    kind: Literal["source", "chunk", "file", "image"]
    id: UUID
    digest: str = Field(pattern=r"^[a-f0-9]{64}$")


class ExecutionContext(BaseModel):
    surface: Literal["chat", "agent", "group", "notebook", "study"] = "chat"
    run_id: UUID = Field(default_factory=uuid4)
    # Actor deliveries share the root's durable cancellation fence.
    parent_run_id: UUID | None = None
    team_task_id: UUID | None = None
    team_lease_token: UUID | None = None
    actor_generation: int = Field(default=0, ge=0, le=3)
    actor_resume_token: UUID | None = None
    actor_reply_message_id: UUID | None = None
    user_id: UUID
    workspace_id: UUID
    conversation_id: UUID | None = None
    request_message_id: UUID | None = None
    chat_mode: Literal["hybrid"] = "hybrid"
    source_constraint: Literal["source_only"] | None = None
    web_research_id: UUID | None = None
    web_research_claim: str | None = None
    model_requested: str | None = None
    agent_snapshot: AgentExecutionSnapshot | None = None
    group_snapshot: GroupExecutionSnapshot | None = None
    memory_read_revisions: dict[UUID, int] = Field(default_factory=dict)
    personal_memori_read_hashes: dict[int, str] = Field(default_factory=dict)
    context_reads: list[dict[str, Any]] = Field(default_factory=list)
    workspace_reads: list[WorkspaceReadReceipt] = Field(default_factory=list, max_length=256)
    # None means every accessible workspace document; an empty list is reserved
    # for an explicit learner-only run. Do not collapse these states.
    document_ids: list[UUID] | None = None
    evidence_scope: Literal[
        "auto", "all_documents", "selected_documents", "learner_only"
    ] = "auto"
    policy_version: str = "agentic-policy:v1"
    workflow_variant: WorkflowVariant = WorkflowVariant.P1
    approval_mode: Literal["auto", "manual"] = "manual"
    has_image: bool = False
    attachment_hash: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    image_generation_mode: bool = False
    image_model_requested: str | None = Field(default=None, max_length=200)
    request_idempotency_key: str | None = Field(default=None, max_length=200)
    request_source: Literal["new_message", "edit_reprocess", "recovery"] = "new_message"
    edit_target_message_id: UUID | None = None

    @model_validator(mode="after")
    def validate_source_constraint(self):
        if self.web_research_id and (self.source_constraint or self.has_image or self.image_generation_mode or self.request_source == "edit_reprocess"):
            raise ValueError("Research consent cannot override source-only, image or Edit constraints")
        if self.source_constraint == "source_only":
            if self.workflow_variant != WorkflowVariant.P3 or self.has_image or self.image_generation_mode:
                raise ValueError("source_only requires verified P3 execution without attached images")
            if self.evidence_scope == "learner_only":
                raise ValueError("source_only requires repository-document evidence")
            if "policy_version" in self.model_fields_set and self.policy_version != "source-constraint:v1":
                raise ValueError("Unsupported source_only policy version")
            self.evidence_scope = "selected_documents" if self.document_ids else "all_documents"
            self.policy_version = "source-constraint:v1"
        return self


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
        "resume_queued",
        "run_resumed",
        "step_started",
        "agent_message",
        "agent_activity",
        "evidence_found",
        "learning_decision",
        "approval_required",
        "approval_resolved",
        "verification",
        "replanned",
        "completed",
        "failed",
    ]
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    payload: dict[str, Any] = Field(default_factory=dict)


BUDGET_HANDOFF_NOTICE = ("Nhóm đã lưu phần các thành viên vừa hoàn tất. Lượt này đã chạm giới hạn xử lý; "
    "phần việc còn lại chưa xong. Bạn nhắn tiếp tục để nhóm làm tiếp từ các kết quả trên.")


class BudgetContinuation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: Literal["user-turn-continuation:v1"] = "user-turn-continuation:v1"
    reason: Literal["input_budget"] = "input_budget"
    requires_user_turn: Literal[True] = True
    source_user_message_id: UUID | None = None
    goal_message_id: UUID | None = None
    completed_exchange_ids: list[UUID] = Field(min_length=1, max_length=100)


class WorkflowResult(BaseModel):
    waiting_for_input: bool = False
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
    usage: dict[str, int | float] = Field(default_factory=dict)
    models_used: dict[str, str] = Field(default_factory=dict)
    deferred_events: list[AgentEventEnvelope] = Field(default_factory=list)
    error_code: str | None = None
    latency_ms: int = 0
    collaboration: list[dict[str, Any]] = Field(default_factory=list)
    context_usage: dict[str, Any] = Field(default_factory=dict)
    responding_agent_metrics: dict[str, Any] = Field(default_factory=dict)
    source_policy: dict[str, Any] = Field(default_factory=dict)
    continuation: BudgetContinuation | None = None
    study_requests: list[dict[str, Any]] = Field(default_factory=list, max_length=4)
    generated_images: list[str] = Field(default_factory=list, max_length=1)
    image_generation: dict[str, Any] = Field(default_factory=dict)
