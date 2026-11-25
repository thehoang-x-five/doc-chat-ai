"""
Pydantic schemas for chat/conversation endpoints.
"""
import base64
import binascii
from datetime import datetime
from typing import Any, List, Optional, Dict, Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator

from app.core.config import settings
from app.schemas.run_contract import PublicRunContract, message_run_contract


_CHAT_IMAGE_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif"}


def _validate_agent_dispatch(request) -> None:
    if request.web_research_id and (request.source_constraint or request.has_image or request.image_data or request.image_generation_mode):
        raise ValueError("Web research cannot override source-only or image requests")
    if (request.agent_id is None) != (request.agent_revision is None):
        raise ValueError("agent_id and agent_revision must be supplied together")
    if request.agent_id is not None:
        if bool(request.has_image) != bool(request.image_data):
            raise ValueError("Agent image input requires both has_image and image_data")
        if request.max_agent_steps is not None and request.max_agent_steps < 4:
            raise ValueError("Agent dispatch requires a budget of at least 4 workflow steps")


def _validate_chat_image(image_data: str | None, image_mime_type: str | None) -> None:
    if not image_data:
        return
    encoded = image_data.strip()
    mime_type = (image_mime_type or "image/jpeg").lower()
    if encoded.startswith("data:"):
        header, separator, encoded = encoded.partition(",")
        if not separator or ";base64" not in header.lower():
            raise ValueError("image_data must be a base64 data URL")
        declared_mime = header[5:].split(";", 1)[0].lower()
        if declared_mime != mime_type:
            raise ValueError("image_mime_type does not match the data URL")
    if mime_type not in _CHAT_IMAGE_MIME_TYPES:
        raise ValueError("Unsupported chat image MIME type")

    max_bytes = int(settings.CHAT_MAX_IMAGE_BYTES)
    if len(encoded) > ((max_bytes + 2) // 3) * 4 + 4:
        raise ValueError(f"Chat image exceeds the {max_bytes}-byte limit")
    try:
        decoded = base64.b64decode(encoded, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ValueError("image_data is not valid base64") from exc
    if len(decoded) > max_bytes:
        raise ValueError(f"Chat image exceeds the {max_bytes}-byte limit")

    signatures = {
        "image/jpeg": decoded.startswith(b"\xff\xd8\xff"),
        "image/png": decoded.startswith(b"\x89PNG\r\n\x1a\n"),
        "image/gif": decoded.startswith((b"GIF87a", b"GIF89a")),
        "image/webp": len(decoded) >= 12
        and decoded.startswith(b"RIFF")
        and decoded[8:12] == b"WEBP",
    }
    if not signatures[mime_type]:
        raise ValueError("image_data signature does not match image_mime_type")


# =============================================================================
# CONVERSATION SCHEMAS
# =============================================================================

class ConversationCreate(BaseModel):
    """Request to create a conversation."""
    title: Optional[str] = Field(None, max_length=500)


class ConversationUpdate(BaseModel):
    """Request to update a conversation."""
    title: Optional[str] = Field(None, max_length=500)


class ConversationResponse(BaseModel):
    """Conversation response."""
    id: UUID
    workspace_id: UUID
    title: Optional[str]
    created_by: Optional[UUID]
    created_at: datetime
    updated_at: Optional[datetime]
    message_count: int = 0
    is_pinned: bool = False
    is_archived: bool = False
    note: Optional[str] = None
    
    model_config = {"from_attributes": True}


class ConversationNoteUpdate(BaseModel):
    """Request to update a conversation note."""
    note: Optional[str] = Field(None, max_length=2000)


class ConversationBulkDeleteRequest(BaseModel):
    """Delete several conversations in one authorized operation."""
    conversation_ids: List[UUID] = Field(min_length=1, max_length=100)


class BulkDeleteResponse(BaseModel):
    """Stable response shared by bulk-delete chat operations."""
    deleted_ids: List[UUID]
    deleted_count: int



class ConversationListResponse(BaseModel):
    """List of conversations."""
    items: List[ConversationResponse]
    total: int
    limit: int
    offset: int


# =============================================================================
# CITATION SCHEMAS
# =============================================================================

class CitationResponse(BaseModel):
    """Citation in a message."""
    id: Optional[UUID] = None
    chunk_id: Optional[UUID] = None
    evidence_id: Optional[UUID] = None
    document_id: Optional[UUID] = None
    document_title: Optional[str] = None
    score: float
    quote: Optional[str]
    page: Optional[int]
    page_end: Optional[int] = None
    provenance: List[dict] = Field(default_factory=list)
    display_index: Optional[int] = None
    modality: Optional[str] = None
    locator: dict = Field(default_factory=dict)
    
    model_config = {"from_attributes": True}


# =============================================================================
# MESSAGE SCHEMAS
# =============================================================================

class MessageCreate(BaseModel):
    """Request to send a message."""
    model_config = {"extra": "forbid"}
    content: str = Field(..., min_length=1, max_length=10000)
    document_ids: Optional[List[UUID]] = Field(None, description="Filter by document IDs")
    source_constraint: Literal["source_only"] | None = Field(
        None, description="Require verified repository-document evidence; no model-knowledge or web fallback"
    )
    top_k: int = Field(5, ge=1, le=20)
    agent_id: UUID | None = None
    web_research_id: UUID | None = None
    agent_revision: int | None = Field(None, ge=1, strict=True)
    model: Optional[str] = Field(None, description="Specific model to use (e.g., 'claude-sonnet-4-6')")
    has_image: bool = Field(False, description="Whether the request contains an image")
    image_data: Optional[str] = Field(None, description="Base64 encoded image data")
    image_mime_type: Optional[str] = Field("image/jpeg", description="MIME type of the image")
    image_generation_mode: bool = Field(False, description="If true, image-generation requests may create images")
    idempotency_key: Optional[str] = Field(None, min_length=8, max_length=100)
    execution_mode: Literal["auto", "fast", "rag", "multi_agent"] = "auto"
    agent_variant: Literal["p0", "p1", "p2", "p3"] = "p3"
    max_agent_steps: Optional[int] = Field(None, ge=3, le=20)
    max_replans: Optional[int] = Field(None, ge=0, le=2)
    approval_mode: Literal["auto", "manual"] = "auto"

    @model_validator(mode="after")
    def validate_request(self):
        _validate_agent_dispatch(self)
        if self.source_constraint == "source_only":
            if self.has_image or self.image_data or self.image_generation_mode:
                raise ValueError("source_only currently supports repository-document answers without image attachments or image generation")
            if self.max_agent_steps is not None and self.max_agent_steps < 4:
                raise ValueError("source_only requires at least 4 agent steps for verified P3 execution")
        if self.agent_variant in {"p2", "p3"} and self.max_agent_steps is not None and self.max_agent_steps < 4:
            raise ValueError(f"{self.agent_variant.upper()} requires at least 4 agent steps")
        _validate_chat_image(self.image_data, self.image_mime_type)
        return self


class MessageResponse(BaseModel):
    """Message response."""
    id: UUID
    conversation_id: UUID
    role: str
    content: str
    provider: Optional[str]
    model: Optional[str]
    prompt_tokens: Optional[int]
    completion_tokens: Optional[int]
    latency_ms: Optional[int]
    policy_mode: Optional[str]
    best_retrieval_score: Optional[float]
    fallback_used: bool = False
    attached_image: Optional[str] = None
    images: Optional[List[str]] = None
    is_image_response: bool = False
    citations: List[CitationResponse] = []
    context_stats: Optional[Dict[str, int]] = None
    message_metadata: Optional[Dict[str, Any]] = None
    run_contract: PublicRunContract | None = None
    created_by: Optional[UUID] = None
    created_at: datetime
    
    model_config = {"from_attributes": True}

    @model_validator(mode="after")
    def project_public_run(self):
        self.run_contract = message_run_contract(self.id, self.message_metadata) if self.role == "assistant" else None
        if self.run_contract is not None:
            self.message_metadata = {**(self.message_metadata or {}),
                "run_contract": self.run_contract.model_dump(mode="json")}
        return self

class MessageListResponse(BaseModel):
    """List of messages."""
    items: List[MessageResponse]
    conversation_id: UUID


class SendMessageResponse(BaseModel):
    """Response after sending a message."""
    user_message: MessageResponse
    assistant_message: MessageResponse


# =============================================================================
# CHAT STREAM SCHEMAS
# =============================================================================

class ChatStreamRequest(BaseModel):
    """Request for the main conversation-backed chat stream."""
    model_config = {"extra": "forbid"}
    question: str = Field(..., min_length=1, max_length=10000)
    workspace_id: UUID
    document_ids: Optional[List[UUID]] = Field(None, description="Filter by document IDs")
    source_constraint: Literal["source_only"] | None = Field(
        None, description="Require verified repository-document evidence; no model-knowledge or web fallback"
    )
    top_k: int = Field(5, ge=1, le=20)
    agent_id: UUID | None = None
    web_research_id: UUID | None = None
    agent_revision: int | None = Field(None, ge=1, strict=True)
    model: Optional[str] = Field(None, description="Specific model to use (e.g., 'claude-sonnet-4-6')")
    has_image: bool = Field(False, description="Whether the request contains an image")
    # Image input support
    image_data: Optional[str] = Field(None, description="Base64 encoded image data")
    image_mime_type: Optional[str] = Field("image/jpeg", description="MIME type of the image")
    image_generation_mode: bool = Field(False, description="If true, image-generation requests may create images")
    # Contextual streaming support
    conversation_id: UUID = Field(..., description="Conversation ID for contextual streaming")
    idempotency_key: Optional[str] = Field(None, min_length=8, max_length=100)
    execution_mode: Literal["auto", "fast", "rag", "multi_agent"] = "auto"
    agent_variant: Literal["p0", "p1", "p2", "p3"] = "p3"
    max_agent_steps: Optional[int] = Field(None, ge=3, le=20)
    max_replans: Optional[int] = Field(None, ge=0, le=2)
    approval_mode: Literal["auto", "manual"] = "auto"

    @model_validator(mode="after")
    def validate_request(self):
        _validate_agent_dispatch(self)
        if self.source_constraint == "source_only":
            if self.has_image or self.image_data or self.image_generation_mode:
                raise ValueError("source_only currently supports repository-document answers without image attachments or image generation")
            if self.max_agent_steps is not None and self.max_agent_steps < 4:
                raise ValueError("source_only requires at least 4 agent steps for verified P3 execution")
        if self.agent_variant in {"p2", "p3"} and self.max_agent_steps is not None and self.max_agent_steps < 4:
            raise ValueError(f"{self.agent_variant.upper()} requires at least 4 agent steps")
        _validate_chat_image(self.image_data, self.image_mime_type)
        return self


# =============================================================================
# CONVERSATION STATS
# =============================================================================

class ConversationStatsResponse(BaseModel):
    """Statistics for a conversation."""
    conversation_id: UUID
    total_messages: int
    user_messages: int
    assistant_messages: int
    total_prompt_tokens: int
    total_completion_tokens: int
    total_tokens: int
    avg_latency_ms: int
    fallback_count: int
