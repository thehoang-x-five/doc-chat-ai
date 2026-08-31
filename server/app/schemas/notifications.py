"""Notification schemas."""
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class NotificationCreateRequest(BaseModel):
    title: str = Field(..., max_length=255)
    message: str
    type: str = Field(default="system", max_length=50)
    severity: str = Field(default="info", pattern="^(info|success|warning|error)$")
    action_url: Optional[str] = Field(default=None, max_length=500)
    recipient_user_ids: Optional[List[UUID]] = None
    broadcast: bool = False


class NotificationResponse(BaseModel):
    id: UUID
    recipient_user_id: UUID
    sender_user_id: Optional[UUID] = None
    title: str
    message: str
    type: str
    severity: str
    action_url: Optional[str] = None
    is_read: bool
    read_at: Optional[datetime] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class NotificationListResponse(BaseModel):
    items: List[NotificationResponse]
    total: int
    unread_count: int
    limit: int
    offset: int
