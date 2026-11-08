"""
Workspace Pydantic schemas.
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# =============================================================================
# REQUEST SCHEMAS
# =============================================================================

class CreateWorkspaceRequest(BaseModel):
    """Create workspace request."""
    name: str = Field(..., min_length=1, max_length=255)
    plan: str = Field(default="free", pattern="^(free|pro|enterprise)$")
    answer_policy: str = Field(default="balanced", pattern="^(strict|balanced|open)$")
    evidence_threshold: float = Field(default=0.7, ge=0.0, le=1.0)
    allow_function_calling: bool = True

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Workspace name cannot be empty")
        return value


class UpdateWorkspaceRequest(BaseModel):
    """Update workspace request."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    answer_policy: Optional[str] = Field(None, pattern="^(strict|balanced|open)$")
    evidence_threshold: Optional[float] = Field(None, ge=0.0, le=1.0)
    allow_function_calling: Optional[bool] = None

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Workspace name cannot be empty")
        return value


class AddMemberRequest(BaseModel):
    """Add member to workspace request."""
    email: EmailStr
    role: str = Field(default="VIEWER", pattern="^(EDITOR|VIEWER)$")

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value):
        return value.strip().lower() if isinstance(value, str) else value


class UpdateMemberRoleRequest(BaseModel):
    """Update member role request."""
    role: str = Field(..., pattern="^(EDITOR|VIEWER)$")


# =============================================================================
# RESPONSE SCHEMAS
# =============================================================================

class MemberResponse(BaseModel):
    """Workspace member response."""
    user_id: UUID
    email: str
    full_name: Optional[str]
    role: str
    joined_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class WorkspaceResponse(BaseModel):
    """Workspace response."""
    id: UUID
    name: str
    owner_id: UUID
    plan: str
    answer_policy: str
    evidence_threshold: float
    allow_function_calling: bool = True
    created_at: datetime
    member_count: int = 0
    
    model_config = ConfigDict(from_attributes=True)


class WorkspaceDetailResponse(WorkspaceResponse):
    """Workspace detail response with members."""
    members: List[MemberResponse] = []


class WorkspaceListResponse(BaseModel):
    """List of workspaces response."""
    workspaces: List[WorkspaceResponse]
    total: int


class WorkspaceOverviewResponse(BaseModel):
    """Workspace-scoped counts used by the workspace management dashboard."""

    document_count: int = 0
    ready_document_count: int = 0
    processing_document_count: int = 0
    conversation_count: int = 0
    memory_count: int = 0
    artifact_count: int = 0
    member_count: int = 0
