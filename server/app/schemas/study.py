"""Schemas for quiz and flashcard study practice."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StrictInt, model_validator


class QuizQuestion(BaseModel):
    id: str
    question: str
    options: list[str] = Field(default_factory=list)
    correct_index: int = Field(ge=0, le=3)
    explanation: str = ""
    difficulty: Literal["easy", "medium", "hard"] = "medium"
    skill: str = "Hiểu"
    source_hint: str = ""


class FlashcardItem(BaseModel):
    id: str
    front: str
    back: str
    source: str = ""
    status: Optional[Literal["known", "review"]] = None
    review_count: int = Field(default=0, ge=0)
    interval_days: int = Field(default=0, ge=0)
    last_reviewed_at: Optional[datetime] = None
    next_review_at: Optional[datetime] = None


class StudySourceChunk(BaseModel):
    chunk_id: str
    document_id: str
    document_title: str
    content: str
    page: Optional[int] = None
    chunk_index: Optional[int] = None
    score: Optional[float] = None
    score_source: Optional[str] = None


class CreateQuizRequest(BaseModel):
    workspace_id: str
    title: Optional[str] = None
    source_text: Optional[str] = None
    topic: Optional[str] = None
    instruction: Optional[str] = Field(default=None, max_length=4000)
    count: int = Field(default=8, ge=3, le=20)
    document_ids: Optional[list[UUID]] = None
    model: Optional[str] = None
    output_language: Literal["vi", "en"] = "vi"


class CreateFlashcardDeckRequest(BaseModel):
    workspace_id: str
    title: Optional[str] = None
    source_text: Optional[str] = None
    topic: Optional[str] = None
    instruction: Optional[str] = Field(default=None, max_length=4000)
    count: int = Field(default=10, ge=3, le=30)
    document_ids: Optional[list[UUID]] = None
    model: Optional[str] = None
    output_language: Literal["vi", "en"] = "vi"


class StudyAIEditRequest(BaseModel):
    workspace_id: str
    instruction: str = Field(min_length=2, max_length=1200)
    selected_text: str = Field(min_length=1, max_length=20000)
    full_text: Optional[str] = Field(default=None, max_length=60000)
    mode: Literal["rewrite", "expand", "summarize", "insert_after"] = "rewrite"
    model: Optional[str] = None


class StudyAIEditResponse(BaseModel):
    edited_text: str
    provider: str
    model_used: str
    mode: str


class CreateStudyArtifactRequest(BaseModel):
    workspace_id: str
    artifact_type: str = Field(min_length=2, max_length=80)
    title: str = Field(min_length=1, max_length=500)
    content_markdown: str = Field(min_length=1, max_length=120000)
    source_mode: str = Field(default="manual", max_length=50)
    document_ids: Optional[list[UUID]] = None
    source_chunks: list[StudySourceChunk] = Field(default_factory=list)
    meta: dict[str, Any] = Field(default_factory=dict)


class GenerateStudyArtifactRequest(BaseModel):
    workspace_id: str
    artifact_type: str = Field(min_length=2, max_length=80)
    title: str = Field(min_length=1, max_length=500)
    instruction: str = Field(min_length=2, max_length=4000)
    source_text: Optional[str] = Field(default=None, max_length=60000)
    document_ids: Optional[list[UUID]] = None
    model: Optional[str] = None
    output_language: Literal["vi", "en"] = "vi"


class CreateStudyTransformationRunRequest(BaseModel):
    workspace_id: str
    artifact_type: str = Field(min_length=2, max_length=80)
    title: str = Field(min_length=1, max_length=500)
    instruction: str = Field(min_length=2, max_length=4000)
    source_text: Optional[str] = Field(default=None, max_length=60000)
    document_ids: Optional[list[UUID]] = Field(default=None, max_length=100)
    model: Optional[str] = None
    count: int = Field(default=8, ge=3, le=30)
    output_language: Literal["vi", "en"] = "vi"
    multiple_choice_count: Optional[int] = Field(default=None, ge=1, le=30)
    essay_count: Optional[int] = Field(default=None, ge=1, le=30)
    summary_level: Optional[Literal["short", "standard", "detailed"]] = None
    idempotency_key: str = Field(min_length=8, max_length=100)


class StudyTransformationRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    created_by: Optional[UUID] = None
    artifact_type: str
    title: str
    status: str
    stage: str
    progress: int = Field(ge=0, le=100)
    error: Optional[str] = None
    trace_id: str
    attempt: int = 0
    max_attempts: int = 2
    result: dict[str, Any] = Field(default_factory=dict)
    quality: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: Optional[datetime] = None
    started_at: Optional[datetime] = None
    finished_at: Optional[datetime] = None


class StudyTransformationRunListResponse(BaseModel):
    items: list[StudyTransformationRunResponse]
    total: int


class SaveStudyOutputToNotebookRequest(BaseModel):
    workspace_id: str
    output_kind: Literal["artifact", "quiz", "flashcards"]
    output_id: UUID
    title: str = Field(min_length=1, max_length=500)
    content: str = Field(min_length=1, max_length=120000)


class SaveStudyOutputToNotebookResponse(BaseModel):
    saved: bool
    already_saved: bool = False


class QuizAttemptRequest(BaseModel):
    answers: list[StrictInt | None] = Field(min_length=1, max_length=100)
    # Old clients may include summaries, but the server never grades from them.
    score: Optional[int] = Field(default=None, ge=0)
    total: Optional[int] = Field(default=None, gt=0)
    duration_seconds: Optional[int] = Field(default=None, ge=0, le=86400)
    idempotency_key: str = Field(min_length=8, max_length=100)

    @model_validator(mode="after")
    def validate_score(self):
        if self.score is not None and self.total is not None and self.score > self.total:
            raise ValueError("Quiz score cannot exceed the total")
        return self


class StudyArtifactProgressRequest(BaseModel):
    progress: dict[str, Any] = Field(default_factory=dict)
    study_status: Literal["in_progress", "completed"] | None = None


class GenerateStudyArtifactVisualRequest(BaseModel):
    model: Optional[str] = None


class StudyArtifactVisualResponse(BaseModel):
    scene_index: int = Field(ge=0)
    provider: str
    model: str
    image_path: str


class FlashcardStatusRequest(BaseModel):
    status: Literal["known", "review"]
    idempotency_key: str = Field(min_length=8, max_length=100)


class StudyQuizSetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    created_by: Optional[UUID] = None
    title: str
    source_mode: str
    document_ids: list[UUID] = Field(default_factory=list)
    questions: list[QuizQuestion] = Field(default_factory=list)
    source_chunks: list[StudySourceChunk] = Field(default_factory=list)
    best_score: Optional[int] = None
    last_score: Optional[int] = None
    last_total: Optional[int] = None
    meta: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: Optional[datetime] = None


class StudyQuizListResponse(BaseModel):
    items: list[StudyQuizSetResponse]
    total: int


class StudyFlashcardDeckResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    created_by: Optional[UUID] = None
    title: str
    source_mode: str
    document_ids: list[UUID] = Field(default_factory=list)
    cards: list[FlashcardItem] = Field(default_factory=list)
    source_chunks: list[StudySourceChunk] = Field(default_factory=list)
    meta: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: Optional[datetime] = None


class StudyFlashcardListResponse(BaseModel):
    items: list[StudyFlashcardDeckResponse]
    total: int


class StudyArtifactResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    workspace_id: UUID
    created_by: Optional[UUID] = None
    artifact_type: str
    title: str
    content_markdown: str
    source_mode: str
    document_ids: list[UUID] = Field(default_factory=list)
    source_chunks: list[StudySourceChunk] = Field(default_factory=list)
    meta: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: Optional[datetime] = None


class StudyArtifactExportStatusResponse(BaseModel):
    artifact_id: UUID
    extension: Literal["md", "mp3", "mp4", "txt", "csv", "json", "docx", "xlsx", "pdf", "pptx"]
    status: Literal["queued", "processing", "completed", "failed"]
    progress: int = Field(default=0, ge=0, le=100)
    stage: str = "queued"
    error: Optional[str] = None
    download_ready: bool = False


class StudyArtifactListResponse(BaseModel):
    items: list[StudyArtifactResponse]
    total: int


class StudyArtifactSummary(BaseModel):
    id: UUID
    workspace_id: UUID
    artifact_type: str
    title: str
    created_at: datetime
    updated_at: Optional[datetime] = None
    learning_progress: dict[str, Any] = Field(default_factory=dict)
    progress_updated_at: str | None = None
    study_status: dict[str, Any] = Field(default_factory=dict)


class StudyArtifactSummaryListResponse(BaseModel):
    items: list[StudyArtifactSummary]
    total: int


class StudyResultBulkDeleteItem(BaseModel):
    kind: Literal["run", "artifact", "quiz", "flashcards"]
    id: UUID


class StudyResultBulkDeleteRequest(BaseModel):
    workspace_id: str
    items: list[StudyResultBulkDeleteItem] = Field(min_length=1, max_length=100)


class StudyResultBulkDeleteResponse(BaseModel):
    deleted_ids: list[str]
    deleted_count: int
