"""
Chat API endpoints for conversations and RAG queries.
"""
import asyncio
import json
import logging
import time
from typing import List, Optional
from uuid import UUID
from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException, status, Query, Response, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.db.models import User, WorkspaceUser, Message, MessageRole, ConversationSummary, Conversation
from app.services.conversation.conversation_service import ConversationService as ChatService
from app.services.infrastructure.ai_providers.manager import current_user_id
from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
    current_cloudcode_account_ids,
    get_cloudcode_manager,
)
from app.schemas.chat import (
    ConversationCreate,
    ConversationUpdate,
    ConversationNoteUpdate,
    ConversationResponse,
    ConversationListResponse,
    MessageCreate,
    MessageResponse,
    MessageListResponse,
    SendMessageResponse,
    ChatStreamRequest,
    ConversationStatsResponse,
    CitationResponse,
)
from sqlalchemy import select, func, delete, update

router = APIRouter(prefix="/chat", tags=["chat"])
logger = logging.getLogger(__name__)


async def _get_cloudcode_account_scope(db: AsyncSession, user: User) -> frozenset[str]:
    """Resolve CloudCode accounts visible to this user, including linked Google identities."""
    from app.api.v1.cloudcode import _visible_cloudcode_accounts

    manager = get_cloudcode_manager()
    visible_accounts, _, _ = await _visible_cloudcode_accounts(manager.list_accounts(), user, db)
    return frozenset(account.id for account in visible_accounts)


# =============================================================================
# RATE LIMITER — in-memory, no external deps
# =============================================================================
import collections
import threading

_rate_lock = threading.Lock()
_active_streams: dict = {}      # user_id -> count of active SSE streams
_request_log: dict = {}         # workspace_id -> deque of timestamps
_ip_request_log: dict = {}      # ip_address -> deque of timestamps

MAX_CONCURRENT_STREAMS_PER_USER = 3
MAX_REQUESTS_PER_MINUTE_PER_WORKSPACE = 20
MAX_REQUESTS_PER_MINUTE_PER_IP = 30


def _check_rate_limit(
    user_id: UUID, workspace_id: UUID, ip_address: str = ""
) -> tuple[bool, str]:
    """Return (allowed, reason). Thread-safe. Checks user, workspace, and IP."""
    now = time.time()
    with _rate_lock:
        # 1) concurrent stream check
        active = _active_streams.get(str(user_id), 0)
        if active >= MAX_CONCURRENT_STREAMS_PER_USER:
            return False, f"Bạn đang có {active} stream đang chạy. Chờ kết thúc trước."

        # 2) per-workspace request rate
        ws_key = str(workspace_id)
        if ws_key not in _request_log:
            _request_log[ws_key] = collections.deque()
        dq = _request_log[ws_key]
        while dq and now - dq[0] > 60:
            dq.popleft()
        if len(dq) >= MAX_REQUESTS_PER_MINUTE_PER_WORKSPACE:
            return False, f"Workspace đã đạt {MAX_REQUESTS_PER_MINUTE_PER_WORKSPACE} req/phút. Vui lòng chờ."

        # 3) per-IP request rate
        if ip_address:
            if ip_address not in _ip_request_log:
                _ip_request_log[ip_address] = collections.deque()
            ip_dq = _ip_request_log[ip_address]
            while ip_dq and now - ip_dq[0] > 60:
                ip_dq.popleft()
            if len(ip_dq) >= MAX_REQUESTS_PER_MINUTE_PER_IP:
                return False, f"IP {ip_address} đã đạt {MAX_REQUESTS_PER_MINUTE_PER_IP} req/phút."
            ip_dq.append(now)

        # Accept — record
        dq.append(now)
        _active_streams[str(user_id)] = active + 1
        return True, ""


def _release_stream(user_id: UUID):
    with _rate_lock:
        key = str(user_id)
        _active_streams[key] = max(0, _active_streams.get(key, 1) - 1)


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

async def check_workspace_access(
    db: AsyncSession,
    user_id: UUID,
    workspace_id: UUID,
) -> bool:
    """Check if user has access to workspace."""
    query = select(WorkspaceUser).where(
        WorkspaceUser.workspace_id == workspace_id,
        WorkspaceUser.user_id == user_id,
    )
    result = await db.execute(query)
    return result.scalar_one_or_none() is not None


async def get_conversation_message_count(
    db: AsyncSession,
    conversation_id: UUID,
) -> int:
    """Get message count for a conversation."""
    from app.db.models import Message
    query = select(func.count(Message.id)).where(
        Message.conversation_id == conversation_id
    )
    result = await db.execute(query)
    return result.scalar() or 0


# =============================================================================
# CONVERSATION ENDPOINTS
# =============================================================================

@router.post(
    "/workspaces/{workspace_id}/conversations",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_conversation(
    workspace_id: UUID,
    data: ConversationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new conversation in a workspace."""
    # Check workspace access
    if not await check_workspace_access(db, current_user.id, workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this workspace",
        )
    
    chat_service = ChatService(db)
    conversation = await chat_service.create_conversation(
        workspace_id=workspace_id,
        user_id=current_user.id,
        title=data.title,
        scope_tags=data.scope_tags,
    )
    
    return ConversationResponse(
        id=conversation.id,
        workspace_id=conversation.workspace_id,
        title=conversation.title,
        scope_tags=conversation.scope_tags or [],
        created_by=conversation.created_by,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        message_count=0,
        is_pinned=conversation.is_pinned,
        is_archived=conversation.is_archived,
        note=conversation.note,
    )


@router.get(
    "/workspaces/{workspace_id}/conversations",
    response_model=ConversationListResponse,
)
async def list_conversations(
    workspace_id: UUID,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    include_archived: bool = Query(False, description="Include archived conversations"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List conversations in a workspace."""
    if not await check_workspace_access(db, current_user.id, workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this workspace",
        )
    
    chat_service = ChatService(db)
    conversations = await chat_service.list_conversations(
        workspace_id=workspace_id,
        limit=limit,
        offset=offset,
        include_archived=include_archived,
    )
    
    # Get message counts
    items = []
    for conv in conversations:
        msg_count = await get_conversation_message_count(db, conv.id)
        items.append(ConversationResponse(
            id=conv.id,
            workspace_id=conv.workspace_id,
            title=conv.title,
            scope_tags=conv.scope_tags or [],
            created_by=conv.created_by,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            message_count=msg_count,
            is_pinned=conv.is_pinned,
            is_archived=conv.is_archived,
            note=conv.note,
        ))
    
    return ConversationListResponse(
        items=items,
        total=len(items),  # TODO: Get actual total count
        limit=limit,
        offset=offset,
    )


@router.get(
    "/conversations/{conversation_id}",
    response_model=ConversationResponse,
)
async def get_conversation(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a conversation by ID."""
    chat_service = ChatService(db)
    conversation = await chat_service.get_conversation(
        conversation_id, include_messages=False
    )
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    
    # Check access
    if not await check_workspace_access(db, current_user.id, conversation.workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this conversation",
        )
    
    msg_count = await get_conversation_message_count(db, conversation_id)
    
    return ConversationResponse(
        id=conversation.id,
        workspace_id=conversation.workspace_id,
        title=conversation.title,
        scope_tags=conversation.scope_tags or [],
        created_by=conversation.created_by,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        message_count=msg_count,
        is_pinned=conversation.is_pinned,
        is_archived=conversation.is_archived,
        note=conversation.note,
    )


@router.put(
    "/conversations/{conversation_id}",
    response_model=ConversationResponse,
)
async def update_conversation(
    conversation_id: UUID,
    data: ConversationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a conversation."""
    chat_service = ChatService(db)
    conversation = await chat_service.get_conversation(
        conversation_id, include_messages=False
    )
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    
    if not await check_workspace_access(db, current_user.id, conversation.workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this conversation",
        )
    
    updated = await chat_service.update_conversation(
        conversation_id, title=data.title, scope_tags=data.scope_tags
    )
    
    msg_count = await get_conversation_message_count(db, conversation_id)
    
    return ConversationResponse(
        id=updated.id,
        workspace_id=updated.workspace_id,
        title=updated.title,
        scope_tags=updated.scope_tags or [],
        created_by=updated.created_by,
        created_at=updated.created_at,
        updated_at=updated.updated_at,
        message_count=msg_count,
        is_pinned=updated.is_pinned,
        is_archived=updated.is_archived,
        note=updated.note,
    )


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_conversation(
    conversation_id: UUID,
    hard_delete: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a conversation (soft delete by default)."""
    chat_service = ChatService(db)
    conversation = await chat_service.get_conversation(
        conversation_id, include_messages=False
    )
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    
    if not await check_workspace_access(db, current_user.id, conversation.workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this conversation",
        )
    
    await chat_service.delete_conversation(conversation_id, hard_delete=hard_delete)


@router.put(
    "/conversations/{conversation_id}/pin",
    response_model=ConversationResponse,
)
async def toggle_pin_conversation(
    conversation_id: UUID,
    is_pinned: bool = Query(..., description="Pin state to set"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Toggle the pin status of a conversation."""
    chat_service = ChatService(db)
    conversation = await chat_service.get_conversation(
        conversation_id, include_messages=False
    )
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    if not await check_workspace_access(db, current_user.id, conversation.workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this conversation",
        )
    
    updated = await chat_service.update_conversation(
        conversation_id, is_pinned=is_pinned
    )
    msg_count = await get_conversation_message_count(db, conversation_id)
    return ConversationResponse(
        id=updated.id,
        workspace_id=updated.workspace_id,
        title=updated.title,
        scope_tags=updated.scope_tags or [],
        created_by=updated.created_by,
        created_at=updated.created_at,
        updated_at=updated.updated_at,
        message_count=msg_count,
        is_pinned=updated.is_pinned,
        is_archived=updated.is_archived,
        note=updated.note,
    )


@router.put(
    "/conversations/{conversation_id}/archive",
    response_model=ConversationResponse,
)
async def toggle_archive_conversation(
    conversation_id: UUID,
    is_archived: bool = Query(..., description="Archive state to set"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Toggle the archive status of a conversation."""
    chat_service = ChatService(db)
    conversation = await chat_service.get_conversation(
        conversation_id, include_messages=False
    )
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    if not await check_workspace_access(db, current_user.id, conversation.workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this conversation",
        )
    
    updated = await chat_service.update_conversation(
        conversation_id, is_archived=is_archived
    )
    msg_count = await get_conversation_message_count(db, conversation_id)
    return ConversationResponse(
        id=updated.id,
        workspace_id=updated.workspace_id,
        title=updated.title,
        scope_tags=updated.scope_tags or [],
        created_by=updated.created_by,
        created_at=updated.created_at,
        updated_at=updated.updated_at,
        message_count=msg_count,
        is_pinned=updated.is_pinned,
        is_archived=updated.is_archived,
        note=updated.note,
    )


@router.put(
    "/conversations/{conversation_id}/note",
    response_model=ConversationResponse,
)
async def update_conversation_note(
    conversation_id: UUID,
    data: ConversationNoteUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update the note of a conversation."""
    chat_service = ChatService(db)
    conversation = await chat_service.get_conversation(
        conversation_id, include_messages=False
    )
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    if not await check_workspace_access(db, current_user.id, conversation.workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this conversation",
        )
    
    updated = await chat_service.update_conversation(
        conversation_id, note=data.note
    )
    msg_count = await get_conversation_message_count(db, conversation_id)
    return ConversationResponse(
        id=updated.id,
        workspace_id=updated.workspace_id,
        title=updated.title,
        scope_tags=updated.scope_tags or [],
        created_by=updated.created_by,
        created_at=updated.created_at,
        updated_at=updated.updated_at,
        message_count=msg_count,
        is_pinned=updated.is_pinned,
        is_archived=updated.is_archived,
        note=updated.note,
    )


# =============================================================================
# MESSAGE ENDPOINTS
# =============================================================================

@router.get(
    "/conversations/{conversation_id}/messages",
    response_model=MessageListResponse,
)
async def get_messages(
    conversation_id: UUID,
    limit: int = Query(100, ge=1, le=500),
    before_id: Optional[UUID] = None,
    include_citations: bool = Query(False, description="Include citations (slower) or skip for fast loading"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get messages in a conversation. Set include_citations=false for faster loading."""
    chat_service = ChatService(db)
    conversation = await chat_service.get_conversation(
        conversation_id, include_messages=False
    )
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    
    if not await check_workspace_access(db, current_user.id, conversation.workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this conversation",
        )
    
    start_time = time.time()
    messages = await chat_service.get_messages(
        conversation_id, limit=limit, before_id=before_id, include_citations=include_citations
    )
    db_time = (time.time() - start_time) * 1000
    logger.info(f"DB Fetch Time for messages: {db_time:.2f}ms (include_citations={include_citations})")
    
    process_start = time.time()
    
    items = []
    for msg in messages:
        # Only build citations if they were loaded
        citations = []
        if include_citations and msg.citations:
            citations = [
                CitationResponse(
                    id=c.id,
                    chunk_id=c.chunk_id,
                    document_id=c.chunk.document_version.document_id if c.chunk and c.chunk.document_version else None,
                    document_title=(
                        c.chunk.document_version.document.title 
                        if c.chunk and c.chunk.document_version and c.chunk.document_version.document 
                        else "Tài liệu không xác định"
                    ),
                    score=c.score,
                    quote=c.quote,
                    page=c.page,
                    display_index=c.position or position,
                )
                for position, c in enumerate(msg.citations, start=1)
            ]
        
        # Determine if this is an AI image response
        images = None
        is_image_response = False
        role_str = msg.role.value if hasattr(msg.role, 'value') else msg.role
        if role_str == "assistant" and msg.attached_image:
            is_image_response = True
            if msg.attached_image.startswith("["):
                try:
                    images = json.loads(msg.attached_image)
                except:
                    images = [msg.attached_image]
            else:
                images = [msg.attached_image]

        items.append(MessageResponse(
            id=msg.id,
            conversation_id=msg.conversation_id,
            role=role_str,
            content=msg.content,
            provider=msg.provider,
            model=msg.model,
            prompt_tokens=msg.prompt_tokens,
            completion_tokens=msg.completion_tokens,
            latency_ms=msg.latency_ms,
            policy_mode=msg.policy_mode,
            best_retrieval_score=msg.best_retrieval_score,
            fallback_used=msg.fallback_used,
            citations=citations,
            created_at=msg.created_at,
            attached_image=msg.attached_image if role_str == "user" else None,
            images=images,
            is_image_response=is_image_response,
            message_metadata=msg.message_metadata or {},
            created_by=msg.created_by,
        ))
    
    return MessageListResponse(
        items=items,
        conversation_id=conversation_id,
    )


@router.get(
    "/messages/{message_id}/citations",
    response_model=List[CitationResponse],
)
async def get_message_citations(
    message_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get citations for a specific message (lazy loading)."""
    from sqlalchemy.orm import selectinload, joinedload
    from app.db.models import Message, Citation, Chunk, DocumentVersion
    
    # Fetch message with citations
    query = select(Message).where(Message.id == message_id).options(
        selectinload(Message.citations).options(
            joinedload(Citation.chunk).joinedload(Chunk.document_version).joinedload(DocumentVersion.document)
        )
    )
    result = await db.execute(query)
    message = result.scalar_one_or_none()
    
    if not message:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Message not found",
        )
    
    # Check access via conversation
    chat_service = ChatService(db)
    conversation = await chat_service.get_conversation(message.conversation_id, include_messages=False)
    if not conversation or not await check_workspace_access(db, current_user.id, conversation.workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this message",
        )
    
    # Build citations response
    citations = [
        CitationResponse(
            id=c.id,
            chunk_id=c.chunk_id,
            document_id=c.chunk.document_version.document_id if c.chunk and c.chunk.document_version else None,
            document_title=(
                c.chunk.document_version.document.title 
                if c.chunk and c.chunk.document_version and c.chunk.document_version.document 
                else "Tài liệu không xác định"
            ),
            score=c.score,
            quote=c.quote,
            page=c.page,
            display_index=c.position or position,
        )
        for position, c in enumerate((message.citations or []), start=1)
    ]
    
    return citations


@router.put(
    "/conversations/{conversation_id}/messages/{message_id}/edit",
)
async def edit_message_and_reprocess(
    conversation_id: UUID,
    message_id: UUID,
    data: MessageCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Rollback from a user message and stream a fresh response."""
    chat_service = ChatService(db)
    conversation = await chat_service.get_conversation(conversation_id, include_messages=False)
    if not conversation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    if not await check_workspace_access(db, current_user.id, conversation.workspace_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No access to this conversation")

    target_result = await db.execute(
        select(Message).where(
            Message.id == message_id,
            Message.conversation_id == conversation_id,
        )
    )
    target_message = target_result.scalar_one_or_none()
    if not target_message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")
    if target_message.role != MessageRole.USER:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only user messages can be edited")

    ordered_messages_result = await db.execute(
        select(Message.id)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at.asc(), Message.id.asc())
    )
    ordered_ids = list(ordered_messages_result.scalars().all())
    try:
        target_index = ordered_ids.index(target_message.id)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")

    # Update user message content and other settings in-place
    target_message.content = data.content
    if not target_message.created_by:
        target_message.created_by = current_user.id
    if data.model:
        target_message.model = data.model

    # Only delete subsequent messages (strictly after the edited user message)
    ids_to_delete = ordered_ids[target_index + 1:]
    if ids_to_delete:
        await db.execute(delete(Message).where(Message.id.in_(ids_to_delete)))

    remaining_count = await db.scalar(
        select(func.count(Message.id)).where(Message.conversation_id == conversation_id)
    )
    remaining_count = remaining_count or 0
    await db.execute(
        delete(ConversationSummary).where(
            ConversationSummary.conversation_id == conversation_id,
            ConversationSummary.messages_summarized > remaining_count,
        )
    )
    await db.execute(
        update(ConversationSummary)
        .where(ConversationSummary.conversation_id == conversation_id)
        .values(is_latest=False)
    )
    latest_summary_result = await db.execute(
        select(ConversationSummary)
        .where(ConversationSummary.conversation_id == conversation_id)
        .order_by(ConversationSummary.version.desc(), ConversationSummary.created_at.desc())
        .limit(1)
    )
    latest_summary = latest_summary_result.scalar_one_or_none()
    if latest_summary:
        latest_summary.is_latest = True
    await db.commit()

    cloudcode_scope = await _get_cloudcode_account_scope(db, current_user)

    async def event_generator():
        from app.services.conversation.chat_pipeline import ChatPipeline
        user_context_token = current_user_id.set(str(current_user.id))
        cloudcode_context_token = current_cloudcode_account_ids.set(cloudcode_scope)

        allowed, reason = _check_rate_limit(
            current_user.id,
            conversation.workspace_id,
            request.client.host if request.client else "",
        )
        if not allowed:
            current_cloudcode_account_ids.reset(cloudcode_context_token)
            current_user_id.reset(user_context_token)
            yield f"event: error\ndata: {json.dumps({'message': reason, 'code': 'RATE_LIMIT'}, ensure_ascii=False)}\n\n"
            return

        try:
            pipeline = ChatPipeline(db)
            async for event in pipeline.stream_response(
                query=data.content,
                workspace_id=conversation.workspace_id,
                document_ids=data.document_ids,
                tags=data.tags,
                model=data.model,
                conversation_id=conversation_id,
                rag_only=data.rag_only,
                llm_only=data.llm_only,
                has_image=data.has_image,
                image_data=data.image_data,
                image_mime_type=data.image_mime_type,
                image_generation_mode=data.image_generation_mode,
                user_message_id=message_id,
            ):
                yield event.to_sse()
        except Exception as exc:
            logger.error("Edit/reprocess stream failed: %s", exc, exc_info=True)
            yield f"event: error\ndata: {json.dumps({'message': str(exc), 'code': 'EDIT_ERROR'}, ensure_ascii=False)}\n\n"
        finally:
            current_cloudcode_account_ids.reset(cloudcode_context_token)
            current_user_id.reset(user_context_token)
            _release_stream(current_user.id)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.post(
    "/conversations/{conversation_id}/messages",
    response_model=SendMessageResponse,
    status_code=status.HTTP_201_CREATED,
)
async def send_message(
    conversation_id: UUID,
    data: MessageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Send a message and get RAG response."""
    chat_service = ChatService(db)
    conversation = await chat_service.get_conversation(
        conversation_id, include_messages=False
    )
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    
    if not await check_workspace_access(db, current_user.id, conversation.workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this conversation",
        )
    
    try:
        # Use ChatPipeline (buffered mode) instead of removed ChatService.send_message()
        from app.services.conversation.chat_pipeline import ChatPipeline
        cloudcode_scope = await _get_cloudcode_account_scope(db, current_user)
        user_context_token = current_user_id.set(str(current_user.id))
        cloudcode_context_token = current_cloudcode_account_ids.set(cloudcode_scope)
        
        pipeline = ChatPipeline(db)
        
        # Collect streaming events into buffered response
        answer_parts = []
        metadata = {}
        
        try:
            async for event in pipeline.stream_response(
                query=data.content,
                workspace_id=conversation.workspace_id,
                document_ids=data.document_ids,
                tags=data.tags,
                model=data.model,
                conversation_id=conversation_id,
                rag_only=data.rag_only,
                llm_only=data.llm_only,
                has_image=data.has_image,
                image_data=data.image_data,
                image_mime_type=data.image_mime_type,
                image_generation_mode=data.image_generation_mode,
            ):
                if event.type.value == "token" and event.data:
                    answer_parts.append(event.data.get("content", ""))
                elif event.type.value == "metadata" and event.data:
                    metadata = event.data
                elif event.type.value == "done" and event.data:
                    metadata["total_time_ms"] = event.data.get("total_time_ms", 0)
        finally:
            current_cloudcode_account_ids.reset(cloudcode_context_token)
            current_user_id.reset(user_context_token)
        
        # Retrieve the saved messages from DB
        conv_service = ChatService(db)
        messages = await conv_service.get_messages(conversation_id, limit=2)
        
        # Find user and assistant messages (last 2)
        user_msg = None
        assistant_msg = None
        for msg in reversed(messages):
            if msg.role.value == "user" and user_msg is None:
                user_msg = msg
            elif msg.role.value == "assistant" and assistant_msg is None:
                assistant_msg = msg
        
        if not user_msg or not assistant_msg:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to save messages",
            )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process message: {str(e)}",
        )
    
    # Build response
    user_citations = []
    assistant_citations = [
        CitationResponse(
            id=c.id,
            chunk_id=c.chunk_id,
            document_id=c.chunk.document_version.document_id if c.chunk and c.chunk.document_version else None,
            document_title=(
                c.chunk.document_version.document.title 
                if c.chunk and c.chunk.document_version and c.chunk.document_version.document 
                else "Tài liệu không xác định"
            ),
            score=c.score,
            quote=c.quote,
            page=c.page,
            display_index=c.position or position,
        )
        for position, c in enumerate((assistant_msg.citations or []), start=1)
    ]
    
    user_role_str = user_msg.role.value if hasattr(user_msg.role, 'value') else user_msg.role
    assistant_role_str = assistant_msg.role.value if hasattr(assistant_msg.role, 'value') else assistant_msg.role

    # Determine if this is an AI image response
    assistant_images = None
    assistant_is_image_response = False
    if assistant_role_str == "assistant" and assistant_msg.attached_image:
        assistant_is_image_response = True
        if assistant_msg.attached_image.startswith("["):
            try:
                assistant_images = json.loads(assistant_msg.attached_image)
            except:
                assistant_images = [assistant_msg.attached_image]
        else:
            assistant_images = [assistant_msg.attached_image]

    return SendMessageResponse(
        user_message=MessageResponse(
            id=user_msg.id,
            conversation_id=user_msg.conversation_id,
            role=user_role_str,
            content=user_msg.content,
            provider=user_msg.provider,
            model=user_msg.model,
            prompt_tokens=user_msg.prompt_tokens,
            completion_tokens=user_msg.completion_tokens,
            latency_ms=user_msg.latency_ms,
            policy_mode=user_msg.policy_mode,
            best_retrieval_score=user_msg.best_retrieval_score,
            fallback_used=user_msg.fallback_used,
            citations=user_citations,
            created_at=user_msg.created_at,
            attached_image=user_msg.attached_image if user_role_str == "user" else None,
            message_metadata=user_msg.message_metadata or {},
            created_by=user_msg.created_by,
        ),
        assistant_message=MessageResponse(
            id=assistant_msg.id,
            conversation_id=assistant_msg.conversation_id,
            role=assistant_role_str,
            content=assistant_msg.content,
            provider=assistant_msg.provider,
            model=assistant_msg.model,
            prompt_tokens=assistant_msg.prompt_tokens,
            completion_tokens=assistant_msg.completion_tokens,
            latency_ms=assistant_msg.latency_ms,
            policy_mode=assistant_msg.policy_mode,
            best_retrieval_score=assistant_msg.best_retrieval_score,
            fallback_used=assistant_msg.fallback_used,
            citations=assistant_citations,
            context_stats=getattr(assistant_msg, 'context_stats', None),
            created_at=assistant_msg.created_at,
            images=assistant_images,
            is_image_response=assistant_is_image_response,
            message_metadata=assistant_msg.message_metadata or {},
            created_by=assistant_msg.created_by,
        ),
    )


# =============================================================================
# STREAMING QUERY ENDPOINT (SSE for real-time response)
# =============================================================================

@router.post(
    "/stream",
    summary="Streaming RAG query with SSE",
    description="Returns Server-Sent Events for real-time response streaming",
)
async def stream_query(
    data: ChatStreamRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Streaming RAG query with Server-Sent Events (SSE).

    Gate: Rate limit (3 concurrent streams/user, 20 req/min/workspace, 30/min/IP).

    Event Types:
    - progress: {step, progress, message}
    - token:    {content, index}
    - metadata: {citations, quality, model, ...}
    - quality_warning: {type, severity, message}
    - error:    {message, code}
    - done:     {total_time_ms}
    """
    # ── Auth + workspace access ─────────────────────────────────────────────
    if not await check_workspace_access(db, current_user.id, data.workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this workspace",
        )

    # ── Rate limit ──────────────────────────────────────────────────────────
    client_ip = request.client.host if request.client else ""
    allowed, reason = _check_rate_limit(current_user.id, data.workspace_id, ip_address=client_ip)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=reason,
            headers={"Retry-After": "10"},
        )

    from app.services.conversation.chat_pipeline import ChatPipeline

    pipeline = ChatPipeline(db)
    cloudcode_scope = await _get_cloudcode_account_scope(db, current_user)

    async def event_generator():
        user_context_token = current_user_id.set(str(current_user.id))
        cloudcode_context_token = current_cloudcode_account_ids.set(cloudcode_scope)
        try:
            async for event in pipeline.stream_response(
                query=data.question,
                workspace_id=data.workspace_id,
                document_ids=data.document_ids,
                tags=data.tags,
                model=data.model,
                conversation_id=data.conversation_id,
                rag_only=data.rag_only,
                llm_only=data.llm_only,
                has_image=data.has_image,
                image_data=data.image_data,
                image_mime_type=data.image_mime_type,
                image_generation_mode=data.image_generation_mode,
            ):
                yield event.to_sse()
        except Exception as e:
            logger.error(f"Stream error: {e}")
            yield f"event: error\ndata: {json.dumps({'message': str(e)})}\n\n"
        finally:
            current_cloudcode_account_ids.reset(cloudcode_context_token)
            current_user_id.reset(user_context_token)
            _release_stream(current_user.id)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


@router.get(
    "/workspace/{workspace_id}/images",
    summary="Get all images in a workspace",
)
async def get_workspace_images(
    workspace_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get all images (both attached user images and generated AI images) in a workspace sorted by time."""
    if not await check_workspace_access(db, current_user.id, workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this workspace",
        )
    
    from sqlalchemy import select, or_, and_
    from app.db.models import Message, Conversation
    
    stmt = (
        select(Message, Conversation.title)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(
            and_(
                Conversation.workspace_id == workspace_id,
                or_(
                    Message.attached_image.isnot(None),
                    Message.content.like("%![Attached Image]%")
                )
            )
        )
        .order_by(Message.created_at.desc())
    )
    
    result = await db.execute(stmt)
    rows = result.all()
    
    images = []
    for msg, conv_title in rows:
        if msg.attached_image:
            img_list = []
            if msg.attached_image.startswith("[") and msg.attached_image.endswith("]"):
                try:
                    img_list = json.loads(msg.attached_image)
                except:
                    img_list = [msg.attached_image]
            else:
                img_list = [msg.attached_image]
                
            for img_url in img_list:
                role_str = msg.role.value if hasattr(msg.role, 'value') else msg.role
                images.append({
                    "message_id": str(msg.id),
                    "conversation_id": str(msg.conversation_id),
                    "conversation_title": conv_title,
                    "url": img_url,
                    "role": role_str,
                    "created_at": msg.created_at.isoformat(),
                })
            
    return images


# =============================================================================
# STATS ENDPOINT
# =============================================================================

@router.get(
    "/conversations/{conversation_id}/stats",
    response_model=ConversationStatsResponse,
)
async def get_conversation_stats(
    conversation_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get statistics for a conversation."""
    chat_service = ChatService(db)
    conversation = await chat_service.get_conversation(
        conversation_id, include_messages=False
    )
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    
    if not await check_workspace_access(db, current_user.id, conversation.workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this conversation",
        )
    
    stats = await chat_service.get_conversation_stats(conversation_id)
    
    return ConversationStatsResponse(
        conversation_id=conversation_id,
        **stats,
    )


# =============================================================================
# CHAT HISTORY SEARCH
# =============================================================================

class MessageSearchResult(BaseModel):
    id: UUID
    conversation_id: UUID
    conversation_title: str
    role: str
    content: str
    created_at: str

@router.get(
    "/workspaces/{workspace_id}/search-messages",
    response_model=List[MessageSearchResult],
)
async def search_workspace_messages(
    workspace_id: UUID,
    query: str = Query(..., min_length=2, max_length=200),
    limit: int = Query(20, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Search messages across all conversations in a workspace."""
    # Check access to workspace
    if not await check_workspace_access(db, current_user.id, workspace_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No access to this workspace",
        )
        
    # Query to search messages
    search_query = (
        select(Message, Conversation)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .where(
            Conversation.workspace_id == workspace_id,
            Conversation.deleted_at.is_(None),
            Message.content.ilike(f"%{query}%")
        )
        .order_by(Message.created_at.desc())
        .limit(limit)
    )
    
    result = await db.execute(search_query)
    rows = result.all()
    
    return [
        MessageSearchResult(
            id=message.id,
            conversation_id=conversation.id,
            conversation_title=conversation.title or "Trò chuyện chưa đặt tên",
            role=message.role,
            content=message.content,
            created_at=message.created_at.isoformat(),
        )
        for message, conversation in rows
    ]

