"""
Document Pydantic schemas.
"""
from datetime import datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


# =============================================================================
# REQUEST SCHEMAS
# =============================================================================

class UploadFromUrlRequest(BaseModel):
    """Upload from URL request."""
    url: HttpUrl
    title: Optional[str] = None
    source_type: Literal["web", "youtube"] = "web"


class DocumentTitleUpdate(BaseModel):
    """Display title only; never changes storage keys or document identity."""
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=1, max_length=255)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        value = value.strip()
        if not value or any(ord(char) < 32 or ord(char) == 127 for char in value):
            raise ValueError("Title must be nonempty and contain no control characters")
        return value


class PresignedUploadRequest(BaseModel):
    """Request for direct browser presigned upload URL."""
    filename: str
    size: int
    mime_type: Optional[str] = None


class DocumentFilters(BaseModel):
    """Document list filters."""
    status: Optional[str] = None
    search: Optional[str] = None
    skip: int = Field(default=0, ge=0)
    limit: int = Field(default=50, ge=1, le=100)


# =============================================================================
# RESPONSE SCHEMAS
# =============================================================================

class PresignedUploadResponse(BaseModel):
    """Response with presigned URL for direct upload."""
    document_id: UUID
    upload_url: str


class IndexCapabilityResponse(BaseModel):
    """Readiness of one independently degradable retrieval channel."""

    capability: str
    status: str
    model_name: Optional[str] = None
    item_count: int = 0
    error_code: Optional[str] = None
    details_json: dict = Field(default_factory=dict)

    model_config = ConfigDict(from_attributes=True)


class DocumentVersionResponse(BaseModel):
    """Document version response."""
    id: UUID
    version: int
    mime_type: Optional[str]
    size_bytes: Optional[int]
    page_count: Optional[int]
    language_detected: Optional[str]
    created_at: datetime
    index_capabilities: List[IndexCapabilityResponse] = Field(default_factory=list)
    
    model_config = ConfigDict(from_attributes=True)


class ChunkResponse(BaseModel):
    """Chunk response."""
    id: UUID
    chunk_index: int
    content: Optional[str]
    token_count: Optional[int]
    page_start: Optional[int]
    page_end: Optional[int]
    bbox_json: Optional[dict] = None
    section_title: Optional[str]
    section_path: Optional[List[str]] = None
    timestamp_start: Optional[float] = None
    timestamp_end: Optional[float] = None
    parser: Optional[str] = None
    source_metadata: Optional[dict] = None
    chunk_type: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


class DocumentResponse(BaseModel):
    """Document response."""
    id: UUID
    workspace_id: UUID
    title: str
    doc_type: str
    source: str
    status: str
    category_id: Optional[UUID] = None
    content_summary: Optional[str] = None
    # Processing progress (0-100) for background processing UI
    processing_progress: int = 0
    # Current processing step description
    processing_step: Optional[str] = None
    created_by: Optional[UUID]
    created_at: datetime
    updated_at: Optional[datetime]
    # Fields from latest version
    size: int = 0
    mime_type: Optional[str] = None
    chunk_count: int = 0
    version: int = 1
    index_capabilities: dict[str, dict] = Field(default_factory=dict)
    
    model_config = ConfigDict(from_attributes=True)


class DocumentDetailResponse(DocumentResponse):
    """Document detail with versions."""
    versions: List[DocumentVersionResponse] = []
    latest_version: Optional[DocumentVersionResponse] = None


class DocumentListResponse(BaseModel):
    """Document list response."""
    documents: List[DocumentResponse]
    total: int
