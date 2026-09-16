"""
Tools API - Direct access to tools without chat/LLM.

Provides REST endpoints to call tools directly for:
- Dashboard widgets
- Admin panels
- Analytics pages
- Batch operations
- External integrations

No LLM needed - just direct database queries.
"""
import logging
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.db.models import User
from app.services.tools.tools_service_v2 import ToolsServiceV2, CountDocumentsInput, DocumentStatsInput

logger = logging.getLogger(__name__)



# =============================================================================
# REQUEST/RESPONSE SCHEMAS
# =============================================================================

class DocumentCountResponse(BaseModel):
    """Response for document count."""
    total: int
    status_filter: str
    workspace_id: str


class DocumentListItem(BaseModel):
    """Single document in list."""
    id: str
    title: str
    status: str
    doc_type: Optional[str] = None
    created_at: Optional[str]
    file_size: Optional[int]
    mime_type: Optional[str]


class DocumentListResponse(BaseModel):
    """Response for document list."""
    documents: List[DocumentListItem]
    total: int
    limit: int
    offset: int = 0


class DocumentStatsResponse(BaseModel):
    """Response for document statistics."""
    total_documents: int
    by_status: dict
    by_type: dict
    total_size_mb: float
    total_chunks: int


class StorageUsageResponse(BaseModel):
    """Response for storage usage."""
    total_documents: int
    total_size_bytes: int
    total_size_mb: float
    total_size_gb: float
    average_size_mb: float


class ChatStatsResponse(BaseModel):
    """Response for chat statistics."""
    total_conversations: int
    total_messages: int
    days: int
    period_start: str


class MostCitedDocument(BaseModel):
    """Most cited document item."""
    id: str
    title: str
    citation_count: int


class MostCitedResponse(BaseModel):
    """Response for most cited documents."""
    documents: List[MostCitedDocument]
    total: int
    days: int


# =============================================================================
# METADATA ENDPOINTS
# =============================================================================


async def require_tool_workspace(
    workspace_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> UUID:
    from sqlalchemy import select
    from app.db.models import WorkspaceUser
    membership = (await db.execute(select(WorkspaceUser.workspace_id).where(
        WorkspaceUser.workspace_id == workspace_id, WorkspaceUser.user_id == current_user.id,
    ))).scalar_one_or_none()
    if membership is None:
        raise HTTPException(status_code=403, detail="No access to this workspace")
    return workspace_id


router = APIRouter(prefix="/tools", tags=["tools"], dependencies=[Depends(require_tool_workspace)])


@router.get("/documents/count", response_model=DocumentCountResponse)
async def count_documents(
    workspace_id: UUID = Depends(require_tool_workspace), status: str = Query("ACTIVE"),
    db: AsyncSession = Depends(get_db),
):
    return await ToolsServiceV2(db, workspace_id).count_documents(CountDocumentsInput(status=status))


@router.get("/documents/list", response_model=DocumentListResponse)
async def list_documents(
    workspace_id: UUID = Depends(require_tool_workspace), limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0), status: str = Query("ACTIVE"),
    db: AsyncSession = Depends(get_db),
):
    return await ToolsServiceV2(db, workspace_id).list_document_records(limit=limit, offset=offset, status=status)


@router.get("/documents/stats", response_model=DocumentStatsResponse)
async def get_document_stats(workspace_id: UUID = Depends(require_tool_workspace), db: AsyncSession = Depends(get_db)):
    return await ToolsServiceV2(db, workspace_id).get_document_stats(DocumentStatsInput())


@router.get("/documents/search", response_model=DocumentListResponse)
async def search_documents_by_name(
    workspace_id: UUID = Depends(require_tool_workspace), query: str = Query(..., min_length=1, max_length=500),
    limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), db: AsyncSession = Depends(get_db),
):
    return await ToolsServiceV2(db, workspace_id).list_document_records(query=query, limit=limit, offset=offset)


@router.get("/documents/recent", response_model=DocumentListResponse)
async def get_recent_uploads(
    workspace_id: UUID = Depends(require_tool_workspace), days: int = Query(7, ge=1, le=90),
    limit: int = Query(10, ge=1, le=50), offset: int = Query(0, ge=0), db: AsyncSession = Depends(get_db),
):
    return await ToolsServiceV2(db, workspace_id).list_document_records(days=days, limit=limit, offset=offset)


@router.get("/documents/largest", response_model=DocumentListResponse)
async def get_largest_documents(
    workspace_id: UUID = Depends(require_tool_workspace), limit: int = Query(10, ge=1, le=50),
    offset: int = Query(0, ge=0), db: AsyncSession = Depends(get_db),
):
    return await ToolsServiceV2(db, workspace_id).list_document_records(largest=True, limit=limit, offset=offset)


@router.get("/documents/by-type", response_model=DocumentListResponse)
async def get_documents_by_type(
    workspace_id: UUID = Depends(require_tool_workspace), file_type: str = Query(..., min_length=1, max_length=50),
    limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), db: AsyncSession = Depends(get_db),
):
    return await ToolsServiceV2(db, workspace_id).list_document_records(file_type=file_type, limit=limit, offset=offset)


@router.get("/documents/by-date", response_model=DocumentListResponse)
async def search_by_date_range(
    workspace_id: UUID = Depends(require_tool_workspace), days_ago: int = Query(..., ge=1, le=3650),
    limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), db: AsyncSession = Depends(get_db),
):
    return await ToolsServiceV2(db, workspace_id).list_document_records(days=days_ago, limit=limit, offset=offset)


@router.get("/analytics/chat-stats", response_model=ChatStatsResponse)
async def get_chat_statistics(
    workspace_id: UUID = Depends(require_tool_workspace), days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
):
    return await ToolsServiceV2(db, workspace_id).get_chat_statistics(days=days)


@router.get("/analytics/most-cited", response_model=MostCitedResponse)
async def get_most_cited_documents(
    workspace_id: UUID = Depends(require_tool_workspace), limit: int = Query(10, ge=1, le=50),
    days: int = Query(30, ge=1, le=365), db: AsyncSession = Depends(get_db),
):
    return await ToolsServiceV2(db, workspace_id).get_most_cited_documents(limit=limit, days=days)


@router.get("/workspace/storage", response_model=StorageUsageResponse)
async def get_storage_usage(workspace_id: UUID = Depends(require_tool_workspace), db: AsyncSession = Depends(get_db)):
    return await ToolsServiceV2(db, workspace_id).get_storage_usage()
