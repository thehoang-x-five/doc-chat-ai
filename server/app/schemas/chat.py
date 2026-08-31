"""
Pydantic schemas for chat/conversation endpoints.
"""
from datetime import datetime
from typing import Any, List, Optional, Dict
from uuid import UUID

from pydantic import BaseModel, Field


# =============================================================================
# CONVERSATION SCHEMAS
# =============================================================================

class ConversationCreate(BaseModel):
    """Request to create a conversation."""
    title: Optional[str] = Field(None, max_length=500)
    scope_tags: Optional[List[str]] = Field(
        None, 
        description="Tags to filter documents for RAG. Empty = search all documents in workspace"
    )


class ConversationUpdate(BaseModel):
    """Request to update a conversation."""
    title: Optional[str] = Field(None, max_length=500)
    scope_tags: Optional[List[str]] = Field(
        None,
        description="Tags to filter documents for RAG. Empty = search all documents in workspace"
    )


class ConversationResponse(BaseModel):
    """Conversation response."""
    id: UUID
    workspace_id: UUID
    title: Optional[str]
    scope_tags: Optional[List[str]] = []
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
    id: UUID
    chunk_id: UUID
    document_id: Optional[UUID] = None
    document_title: Optional[str] = None
    score: float
    quote: Optional[str]
    page: Optional[int]
    display_index: Optional[int] = None
    
    model_config = {"from_attributes": True}


# =============================================================================
# MESSAGE SCHEMAS
# =============================================================================

class MessageCreate(BaseModel):
    """Request to send a message."""
    content: str = Field(..., min_length=1, max_length=10000)
    document_ids: Optional[List[UUID]] = Field(None, description="Filter by document IDs")
    tags: Optional[List[str]] = Field(None, description="Filter by document tags (overrides conversation scope_tags)")
    model: Optional[str] = Field(None, description="Specific model to use (e.g., 'claude-sonnet-4-6')")
    has_image: bool = Field(False, description="Whether the request contains an image")
    rag_only: bool = Field(False, description="If true, only answer from documents, no LLM fallback")
    llm_only: bool = Field(False, description="If true, skip RAG entirely and use direct LLM response")
    image_data: Optional[str] = Field(None, description="Base64 encoded image data")
    image_mime_type: Optional[str] = Field("image/jpeg", description="MIME type of the image")
    image_generation_mode: bool = Field(False, description="If true, image-generation requests may create images")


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
    created_by: Optional[UUID] = None
    created_at: datetime
    
    model_config = {"from_attributes": True}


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
    question: str = Field(..., min_length=1, max_length=10000)
    workspace_id: UUID
    document_ids: Optional[List[UUID]] = Field(None, description="Filter by document IDs")
    tags: Optional[List[str]] = Field(None, description="Filter by document tags")
    top_k: int = Field(5, ge=1, le=20)
    model: Optional[str] = Field(None, description="Specific model to use (e.g., 'claude-sonnet-4-6')")
    has_image: bool = Field(False, description="Whether the request contains an image")
    rag_only: bool = Field(False, description="If true, only answer from documents, no LLM fallback")
    llm_only: bool = Field(False, description="If true, skip RAG entirely and use direct LLM response")
    # Image input support
    image_data: Optional[str] = Field(None, description="Base64 encoded image data")
    image_mime_type: Optional[str] = Field("image/jpeg", description="MIME type of the image")
    image_generation_mode: bool = Field(False, description="If true, image-generation requests may create images")
    # Contextual streaming support
    conversation_id: UUID = Field(..., description="Conversation ID for contextual streaming")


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
