"""JSONL contracts for benchmark examples, predictions and run provenance."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, model_validator


class GoldEvidenceLocator(BaseModel):
    source_id: str
    document_id: UUID | None = None
    modality: Literal["text", "image", "audio", "video", "table", "web", "mixed"] = "text"
    page_start: int | None = None
    page_end: int | None = None
    paragraph: str | None = None
    paragraph_index: int | None = None
    slide_index: int | None = None
    bbox: dict[str, Any] | list[float] | None = None
    sheet_name: str | None = None
    cell_range: str | None = None
    row_start: int | None = None
    row_end: int | None = None
    columns: list[str] = Field(default_factory=list)
    source_url: str | None = None
    span_start: int | None = None
    span_end: int | None = None
    timestamp_start_ms: int | None = None
    timestamp_end_ms: int | None = None
    evidence_text: str | None = None


class BenchmarkCase(BaseModel):
    case_id: str
    question: str
    reference_answer: str
    answerable: bool
    question_type: str
    required_evidence: list[GoldEvidenceLocator] = Field(default_factory=list)
    split: Literal["train", "dev", "test"]
    dataset: str
    dataset_version: str
    workspace_id: UUID | None = None
    user_id: UUID | None = None
    conversation_id: UUID | None = None
    document_ids: list[UUID] = Field(default_factory=list)
    difficulty: str | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_answerability(self) -> "BenchmarkCase":
        if self.answerable and not self.reference_answer.strip():
            raise ValueError("Answerable cases require a reference_answer")
        if self.answerable and not self.required_evidence:
            raise ValueError("Answerable benchmark cases require evidence ground truth")
        return self


class PredictionCitation(BaseModel):
    evidence_id: UUID | None = None
    document_id: UUID | None = None
    chunk_id: UUID | None = None
    modality: str = "text"
    locator: dict[str, Any] = Field(default_factory=dict)
    score: float = 0.0


class BenchmarkPrediction(BaseModel):
    run_id: UUID
    case_id: str
    configuration: Literal["B0", "B1", "B2", "B3", "P0", "P1", "P2", "P3"]
    answer: str
    refused: bool
    citations: list[PredictionCitation] = Field(default_factory=list)
    verification: dict[str, Any] | None = None
    trace: list[dict[str, Any]] = Field(default_factory=list)
    latency_ms: int
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    provider: str | None = None
    model: str | None = None
    error_code: str | None = None


class EvaluationRunProvenance(BaseModel):
    run_id: UUID = Field(default_factory=uuid4)
    dataset: str
    dataset_version: str
    split: str
    dataset_checksum: str
    configuration: str
    seed: int
    model_requested: str | None = None
    workflow_version: str
    tool_versions: dict[str, str]
    retrieval_version: str
    prompt_hashes: dict[str, str]
    config: dict[str, Any]
    config_hash: str
    commit_hash: str
    environment: dict[str, Any]
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: datetime | None = None


class EvaluationMetrics(BaseModel):
    sample_count: int
    answerable_count: int
    citation_evaluable_count: int
    verification_claim_count: int
    exact_match: float
    token_f1: float
    citation_precision: float
    citation_recall: float
    citation_f1: float
    refusal_accuracy: float
    faithfulness: float | None = None
    hallucination_rate: float | None = None
    latency_p50_ms: float
    latency_p95_ms: float
    average_prompt_tokens: float
    average_completion_tokens: float
    average_cost_usd: float
