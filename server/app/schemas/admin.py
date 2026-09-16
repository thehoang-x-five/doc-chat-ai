"""Schemas for admin user management."""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator


class AdminUserResponse(BaseModel):
    id: UUID
    email: str
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    role_global: str
    is_active: bool = True
    email_verified_at: Optional[datetime] = None
    created_by: Optional[UUID] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    last_login_at: Optional[datetime] = None
    workspace_count: int = 0
    conversation_count: int = 0

    model_config = {"from_attributes": True}


class AdminUserListResponse(BaseModel):
    users: List[AdminUserResponse]
    total: int
    limit: int
    offset: int
    active_count: int = 0
    admin_count: int = 0
    inactive_count: int = 0


class AdminCreateUserRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=64)
    full_name: Optional[str] = Field(None, max_length=255)
    role: str = Field("USER", pattern="^(ADMIN|USER|admin|user)$")
    is_active: bool = True

    @field_validator("role")
    @classmethod
    def normalize_role(cls, value: str) -> str:
        return value.upper()


class AdminUpdateUserRequest(BaseModel):
    full_name: Optional[str] = Field(None, max_length=255)
    is_active: Optional[bool] = None


class AdminUpdateRoleRequest(BaseModel):
    role: str = Field(..., pattern="^(ADMIN|USER|admin|user)$")

    @field_validator("role")
    @classmethod
    def normalize_role(cls, value: str) -> str:
        return value.upper()


class AdminResetPasswordRequest(BaseModel):
    new_password: str = Field(..., min_length=8, max_length=64)


class AdminWorkspaceResponse(BaseModel):
    id: UUID
    name: str
    owner_id: UUID
    owner_email: str
    member_role: str
    member_count: int = 0
    document_count: int = 0
    ready_document_count: int = 0
    processing_document_count: int = 0
    conversation_count: int = 0
    memory_count: int = 0
    artifact_count: int = 0
    created_at: datetime


class AdminWorkspaceListResponse(BaseModel):
    user_id: UUID
    workspaces: List[AdminWorkspaceResponse]
    total: int


class AdminCreateWorkspaceRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Workspace name cannot be empty")
        return value


class AdminUpdateWorkspaceRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Workspace name cannot be empty")
        return value


class AdminUpdateWorkspaceMembershipRequest(BaseModel):
    role: str = Field(..., pattern="^(EDITOR|VIEWER|editor|viewer)$")

    @field_validator("role")
    @classmethod
    def normalize_role(cls, value: str) -> str:
        return value.upper()


class AdminTransferWorkspaceOwnerRequest(BaseModel):
    new_owner_id: UUID
