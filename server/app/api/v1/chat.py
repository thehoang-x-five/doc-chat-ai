"""
Chat API endpoints for conversations and RAG queries.
"""
import asyncio
import anyio
import hashlib
import json
import logging
import time
from typing import Any, List, Optional
from uuid import UUID
from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, get_current_user
from app.db.models import (
    AgentRun,
    Conversation,
    ConversationSummary,
    Message,
    MessageRole,
    User,
    WorkspaceUser,
)
from app.services.conversation.conversation_service import ConversationService as ChatService
from app.services.infrastructure.ai_providers.manager import current_user_id
from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
    current_cloudcode_account_ids,
    current_cloudcode_user,
    get_cloudcode_manager,
)
from app.schemas.chat import (
    BulkDeleteResponse,
    ConversationBulkDeleteRequest,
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
from sqlalchemy import select, func, delete, update, text, or_

from app.db.session import AsyncSessionLocal, async_engine

router = APIRouter(prefix="/chat", tags=["chat"])
logger = logging.getLogger(__name__)


@router.get("/capabilities")
async def surface_capabilities(user: User = Depends(get_current_user)):
    """Read-only wiring catalog; does not disclose private config or grant tools."""
    from fastapi.responses import JSONResponse
    from app.services.conversation.surface_capabilities import capability_catalog
    return JSONResponse(capability_catalog(), headers={"Cache-Control": "no-store"})


def _conversation_write_lock_key(conversation_id: UUID) -> int:
    """Return the shared PostgreSQL lock key for every chat branch writer."""
    digest = hashlib.sha256(f"chat-write:{conversation_id}".encode()).digest()
    return int.from_bytes(digest[:8], byteorder="big", signed=True)


async def _acquire_conversation_write_lock(conversation_id: UUID):
    """Acquire a session lock held by a dedicated connection for the full request."""
    lock_key = _conversation_write_lock_key(conversation_id)
    connection = await async_engine.connect()
    try:
        acquired = bool(await connection.scalar(
            text("SELECT pg_try_advisory_lock(:lock_key)"),
            {"lock_key": lock_key},
        ))
    except Exception:
        await connection.close()
        raise
    if not acquired:
        await connection.close()
        return None
    return connection


async def _release_conversation_write_lock(connection, conversation_id: UUID) -> None:
    if connection is None:
        return
    try:
        await connection.execute(
            text("SELECT pg_advisory_unlock(:lock_key)"),
            {"lock_key": _conversation_write_lock_key(conversation_id)},
        )
    except Exception:
        logger.warning(
            "Could not explicitly release chat write lock for conversation %s",
            conversation_id,
            exc_info=True,
        )
    finally:
        await connection.close()


async def _get_cloudcode_account_scope(db: AsyncSession, user: User) -> frozenset[str]:
    """Resolve CloudCode accounts visible to this user, including linked Google identities."""
    from app.services.infrastructure.ai_providers.user_scope import visible_cloudcode_accounts

    manager = get_cloudcode_manager()
    if not manager.list_accounts():
        await manager.load_accounts()
    visible_accounts, _, _ = await visible_cloudcode_accounts(
        manager.list_accounts(),
        user,
        db,
    )
    return frozenset(account.id for account in visible_accounts)


def _optional_uuid(value: Any) -> Optional[UUID]:
    if not value:
        return None
    try:
        return value if isinstance(value, UUID) else UUID(str(value))
    except (TypeError, ValueError):
        return None


def _metadata_agent_citations(
    message: Message,
    existing_positions: set[int] | None = None,
) -> List[CitationResponse]:
    """Restore non-relational agent evidence such as web or graph citations."""
    metadata = message.message_metadata or {}
    raw_citations = metadata.get("agent_citations") or []
    if not isinstance(raw_citations, list):
        return []

    occupied = existing_positions or set()
    restored: List[CitationResponse] = []
    for fallback_position, raw in enumerate(raw_citations, start=1):
        if not isinstance(raw, dict):
            continue
        position = raw.get("display_index") or fallback_position
        try:
            position = int(position)
        except (TypeError, ValueError):
            position = fallback_position
        if position in occupied:
            continue

        locator = raw.get("locator") if isinstance(raw.get("locator"), dict) else {}
        page = raw.get("page")
        if page is None:
            page = locator.get("page_start")
        page_end = raw.get("page_end")
        if page_end is None:
            page_end = locator.get("page_end")
        score = raw.get("score") or 0.0
        try:
            score = float(score)
        except (TypeError, ValueError):
            score = 0.0
        evidence_id = _optional_uuid(raw.get("evidence_id"))
        restored.append(CitationResponse(
            id=evidence_id,
            chunk_id=_optional_uuid(raw.get("chunk_id") or raw.get("chunkId")),
            evidence_id=evidence_id,
            document_id=_optional_uuid(raw.get("document_id") or raw.get("documentId")),
            document_title=raw.get("document_title") or raw.get("documentTitle"),
            score=score,
            quote=raw.get("quote") or raw.get("content"),
            page=page,
            page_end=page_end,
            provenance=raw.get("provenance") if isinstance(raw.get("provenance"), list) else [],
            display_index=position,
            modality=raw.get("modality"),
            locator=locator,
        ))
    return restored


# =============================================================================
# RATE LIMITER — in-memory, no external deps
# =============================================================================
import collections  # noqa: E402
import threading  # noqa: E402

_rate_lock = threading.Lock()
_active_streams: dict = {}      # user_id -> count of active SSE streams
_request_log: dict = {}         # workspace_id -> deque of timestamps
_ip_request_log: dict = {}      # ip_address -> deque of timestamps

MAX_CONCURRENT_STREAMS_PER_USER = 3
MAX_REQUESTS_PER_MINUTE_PER_WORKSPACE = 20
MAX_REQUESTS_PER_MINUTE_PER_IP = 30


def _check_rate_limit_local(
    user_id: UUID, workspace_id: UUID, ip_address: str = ""
) -> tuple[bool, str]:
    """Single-process fallback used only when Redis is unavailable."""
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


def _release_stream_local(user_id: UUID):
    with _rate_lock:
        key = str(user_id)
        _active_streams[key] = max(0, _active_streams.get(key, 1) - 1)


_RATE_INCREMENT_SCRIPT = """
local current = tonumber(redis.call('GET', KEYS[1]) or '0')
if current >= tonumber(ARGV[1]) then return 0 end
current = redis.call('INCR', KEYS[1])
if current == 1 then redis.call('EXPIRE', KEYS[1], ARGV[2]) end
return 1
"""

_RATE_RELEASE_SCRIPT = """
local current = tonumber(redis.call('GET', KEYS[1]) or '0')
if current <= 1 then redis.call('DEL', KEYS[1]); return 0 end
return redis.call('DECR', KEYS[1])
"""


async def _check_rate_limit(
    user_id: UUID, workspace_id: UUID, ip_address: str = ""
) -> tuple[bool, str]:
    """Apply distributed request and concurrent-stream limits through Redis."""
    redis = None
    user_key = f"chat:active:{user_id}"
    user_slot_reserved = False
    try:
        from app.services.infrastructure.redis_manager import get_redis

        redis = await get_redis()
        if redis is None:
            return _check_rate_limit_local(user_id, workspace_id, ip_address)

        reserved = bool(await redis.eval(
            _RATE_INCREMENT_SCRIPT, 1, user_key,
            MAX_CONCURRENT_STREAMS_PER_USER, 900,
        ))
        if not reserved:
            return False, "Bạn đang có quá nhiều stream đang chạy. Chờ kết thúc trước."
        user_slot_reserved = True

        workspace_allowed = bool(await redis.eval(
            _RATE_INCREMENT_SCRIPT, 1, f"chat:rate:workspace:{workspace_id}",
            MAX_REQUESTS_PER_MINUTE_PER_WORKSPACE, 60,
        ))
        if not workspace_allowed:
            await redis.eval(_RATE_RELEASE_SCRIPT, 1, user_key)
            return False, f"Workspace đã đạt {MAX_REQUESTS_PER_MINUTE_PER_WORKSPACE} req/phút. Vui lòng chờ."

        if ip_address:
            ip_allowed = bool(await redis.eval(
                _RATE_INCREMENT_SCRIPT, 1, f"chat:rate:ip:{ip_address}",
                MAX_REQUESTS_PER_MINUTE_PER_IP, 60,
            ))
            if not ip_allowed:
                await redis.eval(_RATE_RELEASE_SCRIPT, 1, user_key)
                await redis.eval(
                    _RATE_RELEASE_SCRIPT,
                    1,
                    f"chat:rate:workspace:{workspace_id}",
                )
                return False, f"IP đã đạt {MAX_REQUESTS_PER_MINUTE_PER_IP} req/phút."
        return True, ""
    except Exception as exc:
        logger.warning("Distributed chat rate limiter unavailable; using local fallback: %s", exc)
        if redis is not None and user_slot_reserved:
            try:
                await redis.eval(_RATE_RELEASE_SCRIPT, 1, user_key)
            except Exception:
                pass
        return _check_rate_limit_local(user_id, workspace_id, ip_address)


async def _release_stream(user_id: UUID):
    try:
        from app.services.infrastructure.redis_manager import get_redis

        redis = await get_redis()
        if redis is not None:
            await redis.eval(_RATE_RELEASE_SCRIPT, 1, f"chat:active:{user_id}")
    except Exception as exc:
        logger.warning("Distributed stream release failed: %s", exc)
    _release_stream_local(user_id)


def _reset_context_token(variable: Any, token: Any) -> None:
    """Reset request context safely when an SSE generator is closed elsewhere."""
    try:
        variable.reset(token)
    except ValueError:
        # Starlette may finalize a disconnected streaming generator from a
        # copied context. Clear that copy instead of raising an orphan task.
        variable.set(None)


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
    )
    
    return ConversationResponse(
        id=conversation.id,
        workspace_id=conversation.workspace_id,
        title=conversation.title,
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

    total = await chat_service.count_conversations(
        workspace_id=workspace_id,
        include_archived=include_archived,
    )
    conversation_ids = [conversation.id for conversation in conversations]
    message_counts: dict[UUID, int] = {}
    if conversation_ids:
        count_result = await db.execute(
            select(Message.conversation_id, func.count(Message.id))
            .where(Message.conversation_id.in_(conversation_ids))
            .group_by(Message.conversation_id)
        )
        message_counts = {
            conversation_id: int(message_count)
            for conversation_id, message_count in count_result.all()
        }

    items = []
    for conv in conversations:
        items.append(ConversationResponse(
            id=conv.id,
            workspace_id=conv.workspace_id,
            title=conv.title,
            created_by=conv.created_by,
            created_at=conv.created_at,
            updated_at=conv.updated_at,
            message_count=message_counts.get(conv.id, 0),
            is_pinned=conv.is_pinned,
            is_archived=conv.is_archived,
            note=conv.note,
        ))
    
    return ConversationListResponse(
        items=items,
        total=total,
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
    
    updated = await chat_service.update_conversation(conversation_id, title=data.title)
    
    msg_count = await get_conversation_message_count(db, conversation_id)
    
    return ConversationResponse(
        id=updated.id,
        workspace_id=updated.workspace_id,
        title=updated.title,
        created_by=updated.created_by,
        created_at=updated.created_at,
        updated_at=updated.updated_at,
        message_count=msg_count,
        is_pinned=updated.is_pinned,
        is_archived=updated.is_archived,
        note=updated.note,
    )


def _build_send_message_response(user_msg: Message, assistant_msg: Message) -> SendMessageResponse:
    """Materialize a buffered response while the conversation writer lock is held."""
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
    user_role = user_msg.role.value if hasattr(user_msg.role, "value") else user_msg.role
    assistant_role = (
        assistant_msg.role.value if hasattr(assistant_msg.role, "value") else assistant_msg.role
    )
    assistant_images = None
    assistant_is_image_response = False
    if assistant_role == "assistant" and assistant_msg.attached_image:
        assistant_is_image_response = True
        if assistant_msg.attached_image.startswith("["):
            try:
                assistant_images = json.loads(assistant_msg.attached_image)
            except Exception:
                assistant_images = [assistant_msg.attached_image]
        else:
            assistant_images = [assistant_msg.attached_image]

    return SendMessageResponse(
        user_message=MessageResponse(
            id=user_msg.id,
            conversation_id=user_msg.conversation_id,
            role=user_role,
            content=user_msg.content,
            provider=user_msg.provider,
            model=user_msg.model,
            prompt_tokens=user_msg.prompt_tokens,
            completion_tokens=user_msg.completion_tokens,
            latency_ms=user_msg.latency_ms,
            policy_mode=user_msg.policy_mode,
            best_retrieval_score=user_msg.best_retrieval_score,
            fallback_used=user_msg.fallback_used,
            citations=[],
            created_at=user_msg.created_at,
            attached_image=user_msg.attached_image if user_role == "user" else None,
            message_metadata=user_msg.message_metadata or {},
            created_by=user_msg.created_by,
        ),
        assistant_message=MessageResponse(
            id=assistant_msg.id,
            conversation_id=assistant_msg.conversation_id,
            role=assistant_role,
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
            context_stats=getattr(assistant_msg, "context_stats", None),
            created_at=assistant_msg.created_at,
            images=assistant_images,
            is_image_response=assistant_is_image_response,
            message_metadata=assistant_msg.message_metadata or {},
            created_by=assistant_msg.created_by,
        ),
    )


@router.post(
    "/conversations/bulk-delete",
    response_model=BulkDeleteResponse,
)
async def bulk_delete_conversations(
    payload: ConversationBulkDeleteRequest,
    hard_delete: bool = Query(False),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete up to 100 conversations after validating every requested item."""
    conversation_ids = list(dict.fromkeys(payload.conversation_ids))
    result = await db.execute(
        select(Conversation).where(
            Conversation.id.in_(conversation_ids),
            Conversation.deleted_at.is_(None),
        )
    )
    conversations = list(result.scalars().all())
    if len(conversations) != len(conversation_ids):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or more conversations were not found",
        )

    for workspace_id in {conversation.workspace_id for conversation in conversations}:
        if not await check_workspace_access(db, current_user.id, workspace_id):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No access to one or more conversations",
            )

    deleted_ids = await ChatService(db).delete_conversations(
        conversation_ids,
        hard_delete=hard_delete,
    )
    return BulkDeleteResponse(
        deleted_ids=deleted_ids,
        deleted_count=len(deleted_ids),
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
    
    items = []
    if include_citations:
        from app.services.core.retriever_service import resolve_chunk_provenance

    for msg in messages:
        # Only build citations if they were loaded
        citations = []
        if include_citations and msg.citations:
            for position, citation in enumerate(msg.citations, start=1):
                _, provenance, page_start, page_end = resolve_chunk_provenance(
                    citation.chunk.source_metadata if citation.chunk else {},
                    citation.chunk.page_start if citation.chunk else citation.page,
                    citation.chunk.page_end if citation.chunk else citation.page,
                )
                citations.append(CitationResponse(
                    id=citation.id,
                    chunk_id=citation.chunk_id,
                    document_id=citation.chunk.document_version.document_id if citation.chunk and citation.chunk.document_version else None,
                    document_title=(
                        citation.chunk.document_version.document.title
                        if citation.chunk and citation.chunk.document_version and citation.chunk.document_version.document
                        else "Tài liệu không xác định"
                    ),
                    score=citation.score,
                    quote=citation.quote,
                    page=page_start or citation.page,
                    page_end=page_end,
                    provenance=provenance,
                    display_index=citation.position or position,
                ))
        if include_citations:
            citations.extend(_metadata_agent_citations(
                msg,
                {item.display_index for item in citations if item.display_index is not None},
            ))
            citations.sort(key=lambda item: item.display_index or 0)
        
        # Determine if this is an AI image response
        images = None
        is_image_response = False
        role_str = msg.role.value if hasattr(msg.role, 'value') else msg.role
        if role_str == "assistant" and msg.attached_image:
            is_image_response = True
            if msg.attached_image.startswith("["):
                try:
                    images = json.loads(msg.attached_image)
                except Exception:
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
    from app.services.core.retriever_service import resolve_chunk_provenance
    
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
    citations = []
    for position, citation in enumerate((message.citations or []), start=1):
        _, provenance, page_start, page_end = resolve_chunk_provenance(
            citation.chunk.source_metadata if citation.chunk else {},
            citation.chunk.page_start if citation.chunk else citation.page,
            citation.chunk.page_end if citation.chunk else citation.page,
        )
        citations.append(CitationResponse(
            id=citation.id,
            chunk_id=citation.chunk_id,
            document_id=citation.chunk.document_version.document_id if citation.chunk and citation.chunk.document_version else None,
            document_title=(
                citation.chunk.document_version.document.title
                if citation.chunk and citation.chunk.document_version and citation.chunk.document_version.document
                else "Tài liệu không xác định"
            ),
            score=citation.score,
            quote=citation.quote,
            page=page_start or citation.page,
            page_end=page_end,
            provenance=provenance,
            display_index=citation.position or position,
        ))
    citations.extend(_metadata_agent_citations(
        message,
        {item.display_index for item in citations if item.display_index is not None},
    ))
    citations.sort(key=lambda item: item.display_index or 0)
    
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
    authenticated_user_id = current_user.id
    chat_service = ChatService(db)
    conversation = await chat_service.get_conversation(conversation_id, include_messages=False)
    if not conversation:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")
    workspace_id = conversation.workspace_id

    if not await check_workspace_access(db, authenticated_user_id, workspace_id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No access to this conversation")

    client_ip = request.client.host if request.client else ""
    allowed, reason = await _check_rate_limit(
        authenticated_user_id,
        workspace_id,
        client_ip,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=reason,
            headers={"Retry-After": "10"},
        )

    write_lock_connection = None

    async def release_write_lock() -> None:
        nonlocal write_lock_connection
        if write_lock_connection is None:
            return
        connection = write_lock_connection
        write_lock_connection = None
        await _release_conversation_write_lock(connection, conversation_id)

    try:
        write_lock_connection = await _acquire_conversation_write_lock(conversation_id)
    except Exception:
        await release_write_lock()
        await db.rollback()
        await _release_stream(authenticated_user_id)
        raise

    if write_lock_connection is None:
        await db.rollback()
        await _release_stream(authenticated_user_id)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Another message operation is already running for this conversation",
        )

    try:
        target_result = await db.execute(
            select(Message)
            .where(
                Message.id == message_id,
                Message.conversation_id == conversation_id,
            )
            .execution_options(populate_existing=True)
        )
        target_message = target_result.scalar_one_or_none()
        if not target_message:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Message not found",
            )
        if target_message.role != MessageRole.USER:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only user messages can be edited",
            )
        ordered_messages_result = await db.execute(
            select(Message.id)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc(), Message.id.asc())
        )
        ordered_ids = list(ordered_messages_result.scalars().all())
        target_index = ordered_ids.index(target_message.id)
        cloudcode_scope = await _get_cloudcode_account_scope(db, current_user)
    except ValueError:
        await release_write_lock()
        await db.rollback()
        await _release_stream(authenticated_user_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")
    except Exception:
        await db.rollback()
        await release_write_lock()
        await _release_stream(authenticated_user_id)
        raise

    ids_to_delete = ordered_ids[target_index + 1:]
    original_target_content = target_message.content
    original_target_model = target_message.model
    original_target_metadata = dict(target_message.message_metadata or {})

    async def finalize_edit(
        edit_db: AsyncSession,
        staged_message_id: UUID,
        request_metadata: dict,
    ) -> None:
        """Atomically publish the staged edit after generation succeeds."""
        current_ids_result = await edit_db.execute(
            select(Message.id)
            .where(
                Message.conversation_id == conversation_id,
                Message.id != staged_message_id,
            )
            .order_by(Message.created_at.asc(), Message.id.asc())
        )
        current_ids = list(current_ids_result.scalars().all())
        try:
            current_target_index = current_ids.index(message_id)
        except ValueError as exc:
            raise RuntimeError("Edited message disappeared before commit") from exc
        if current_ids[current_target_index + 1:] != ids_to_delete:
            raise RuntimeError("Conversation branch changed while edit was running")

        staged_target_result = await edit_db.execute(
            select(Message)
            .where(
                Message.id == message_id,
                Message.conversation_id == conversation_id,
            )
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        staged_target = staged_target_result.scalar_one_or_none()
        if not staged_target or staged_target.conversation_id != conversation_id:
            raise RuntimeError("Edited message disappeared before commit")

        staged_target.content = data.content
        staged_target.attached_image = (
            data.image_data if data.image_data.startswith("data:")
            else f"data:{data.image_mime_type or 'image/jpeg'};base64,{data.image_data}"
        ) if data.has_image and data.image_data else None
        staged_target.message_metadata = request_metadata
        if not staged_target.created_by:
            staged_target.created_by = authenticated_user_id
        if data.model:
            staged_target.model = data.model
        if ids_to_delete:
            await edit_db.execute(delete(Message).where(Message.id.in_(ids_to_delete)))
        staged_assistant = await edit_db.get(Message, staged_message_id)
        if not staged_assistant or staged_assistant.conversation_id != conversation_id:
            raise RuntimeError("Staged assistant message disappeared before commit")
        staged_metadata = dict(staged_assistant.message_metadata or {})
        staged_metadata["edit_staged"] = False
        staged_assistant.message_metadata = staged_metadata

        remaining_count = await edit_db.scalar(
            select(func.count(Message.id)).where(Message.conversation_id == conversation_id)
        )
        remaining_count = remaining_count or 0
        await edit_db.execute(
            delete(ConversationSummary).where(
                ConversationSummary.conversation_id == conversation_id,
                ConversationSummary.messages_summarized > remaining_count,
            )
        )
        await edit_db.execute(
            update(ConversationSummary)
            .where(ConversationSummary.conversation_id == conversation_id)
            .values(is_latest=False)
        )
        latest_summary_result = await edit_db.execute(
            select(ConversationSummary)
            .where(ConversationSummary.conversation_id == conversation_id)
            .order_by(ConversationSummary.version.desc(), ConversationSummary.created_at.desc())
            .limit(1)
        )
        latest_summary = latest_summary_result.scalar_one_or_none()
        if latest_summary:
            latest_summary.is_latest = True
        await edit_db.commit()

    def queue_edit_background_tasks() -> None:
        """Queue memory work only after the edited branch is committed."""
        from app.services.conversation.chat_pipeline import has_memory_signal

        try:
            from app.queue.tasks.memori_tasks import (
                auto_title_conversation_task,
                create_rolling_summary_task,
                extract_memori_facts_task,
            )
        except Exception as exc:
            logger.warning("Edited conversation background tasks could not be imported: %s", exc)
            return

        jobs = [
            (
                "rolling summary",
                lambda: create_rolling_summary_task.delay(
                    str(conversation_id),
                    str(authenticated_user_id),
                ),
            ),
            (
                "auto title",
                lambda: auto_title_conversation_task.delay(
                    str(conversation_id),
                    str(authenticated_user_id),
                ),
            ),
        ]
        if has_memory_signal(data.content):
            jobs.append(
                (
                    "memory extraction",
                    lambda: extract_memori_facts_task.delay(
                        conversation_id=str(conversation_id),
                        workspace_id=str(workspace_id),
                        user_id=str(authenticated_user_id),
                        trigger_message_id=str(message_id),
                    ),
                )
            )
        for label, enqueue in jobs:
            try:
                enqueue()
            except Exception as exc:
                logger.warning("Edited conversation %s could not be queued: %s", label, exc)

    async def dispatch_staged_study_runs(run_ids: set[UUID]) -> None:
        """Publish Study jobs only after the edited branch transaction commits."""
        if not run_ids:
            return
        from app.db.session import AsyncSessionLocal
        from app.services.study.study_transformation_service import StudyTransformationService

        try:
            async with AsyncSessionLocal() as dispatch_db:
                await StudyTransformationService(dispatch_db).dispatch_pending(
                    run_ids=list(run_ids),
                    limit=len(run_ids),
                )
        except Exception:
            # The database row is the durable outbox. The application reconciler
            # retries pending dispatches after broker or process failures.
            logger.warning(
                "Staged Study jobs for edited conversation %s remain pending",
                conversation_id,
                exc_info=True,
            )

    async def event_generator():
        from app.services.conversation.chat_pipeline import ChatPipeline, StreamEventType
        user_context_token = current_user_id.set(str(authenticated_user_id))
        cloudcode_context_token = current_cloudcode_account_ids.set(cloudcode_scope)
        cloudcode_principal_token = current_cloudcode_user.set(current_user)
        pending_saved_event = None
        pending_terminal_event = None
        generated_message_id = None
        agent_run_id = None
        saw_error = False
        edit_finalized = False
        edit_db = AsyncSessionLocal()
        pipeline = None

        try:
            pipeline = ChatPipeline(edit_db)
            async for event in pipeline.stream_response(
                query=data.content,
                workspace_id=workspace_id,
                document_ids=data.document_ids,
                top_k=data.top_k,
                model=data.model,
                conversation_id=conversation_id,
                has_image=data.has_image,
                image_data=data.image_data,
                image_mime_type=data.image_mime_type,
                image_generation_mode=data.image_generation_mode,
                user_message_id=message_id,
                request_user_id=authenticated_user_id,
                idempotency_key=data.idempotency_key,
                execution_mode=data.execution_mode,
                source_constraint=data.source_constraint,
                web_research_id=data.web_research_id,
                agent_id=data.agent_id,
                agent_revision=data.agent_revision,
                agent_variant=data.agent_variant,
                max_agent_steps=data.max_agent_steps,
                max_replans=data.max_replans,
                approval_mode=data.approval_mode,
            ):
                if event.type in {StreamEventType.ERROR, StreamEventType.FAILED}:
                    saw_error = True
                if event.type == StreamEventType.RUN_STARTED:
                    raw_run_id = (event.data or {}).get("run_id")
                    agent_run_id = UUID(raw_run_id) if raw_run_id else None
                if event.type == StreamEventType.COMPLETED:
                    pending_terminal_event = event
                    continue
                if event.type == StreamEventType.SAVED:
                    pending_saved_event = event
                    saved_id = (event.data or {}).get("message_id")
                    generated_message_id = UUID(saved_id) if saved_id else None
                    continue
                if event.type == StreamEventType.DONE and pending_saved_event and not saw_error:
                    if not generated_message_id:
                        raise RuntimeError("Edit completed without a staged assistant message")
                    await finalize_edit(
                        edit_db,
                        generated_message_id,
                        dict(getattr(pipeline, "_current_request_metadata", {}) or {}),
                    )
                    edit_finalized = True
                    await dispatch_staged_study_runs(pipeline._staged_study_run_ids)
                    queue_edit_background_tasks()
                    if pending_terminal_event:
                        yield pending_terminal_event.to_sse()
                    yield pending_saved_event.to_sse()
                yield event.to_sse()
        except Exception as exc:
            saw_error = True
            logger.error("Edit/reprocess stream failed: %s", exc, exc_info=True)
            yield f"event: error\ndata: {json.dumps({'message': 'Không thể xử lý lại tin nhắn. Vui lòng thử lại.', 'code': 'EDIT_ERROR'}, ensure_ascii=False)}\n\n"
        finally:
            with anyio.CancelScope(shield=True):
                persistence_started = bool(
                    pipeline is not None
                    and (
                        pipeline._current_user_message_id
                        or generated_message_id
                        or agent_run_id
                    )
                )
                if not edit_finalized and persistence_started:
                    try:
                        await edit_db.rollback()
                        restored_target = await edit_db.get(Message, message_id)
                        if restored_target:
                            restored_target.content = original_target_content
                            restored_target.model = original_target_model
                            restored_target.message_metadata = original_target_metadata
                        staged_filters = [
                            Message.message_metadata.contains({
                                "edit_staged": True,
                                "edit_target_message_id": str(message_id),
                            })
                        ]
                        if generated_message_id:
                            staged_filters.append(Message.id == generated_message_id)
                        await edit_db.execute(
                            delete(Message).where(
                                Message.conversation_id == conversation_id,
                                Message.role == MessageRole.ASSISTANT,
                                or_(*staged_filters),
                            )
                        )
                        await edit_db.commit()
                        if agent_run_id:
                            from app.services.agentic.persistence import AgentRunRepository

                            run = await edit_db.get(AgentRun, agent_run_id)
                            if run and run.status not in {
                                "completed", "refused", "failed", "cancelled"
                            }:
                                await AgentRunRepository(edit_db).cancel_run(
                                    agent_run_id,
                                    "EDIT_REPROCESS_ABORTED",
                                )
                    except Exception as cleanup_exc:
                        await edit_db.rollback()
                        logger.error(
                            "Could not discard failed staged edit response %s: %s",
                            generated_message_id,
                            cleanup_exc,
                            exc_info=True,
                        )
                await edit_db.close()
                _reset_context_token(current_cloudcode_account_ids, cloudcode_context_token)
                _reset_context_token(current_cloudcode_user, cloudcode_principal_token)
                _reset_context_token(current_user_id, user_context_token)
                await release_write_lock()
                await _release_stream(authenticated_user_id)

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
    request: Request,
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

    client_ip = request.client.host if request.client else ""
    allowed, reason = await _check_rate_limit(
        current_user.id,
        conversation.workspace_id,
        client_ip,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=reason,
            headers={"Retry-After": "10"},
        )
    rate_slot_reserved = True
    try:
        write_lock_connection = await _acquire_conversation_write_lock(conversation_id)
    except Exception:
        await _release_stream(current_user.id)
        raise
    if write_lock_connection is None:
        await _release_stream(current_user.id)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Another message operation is already running for this conversation",
        )

    try:
        # Use ChatPipeline (buffered mode) instead of removed ChatService.send_message()
        from app.services.conversation.chat_pipeline import ChatPipeline
        cloudcode_scope = await _get_cloudcode_account_scope(db, current_user)
        user_context_token = current_user_id.set(str(current_user.id))
        cloudcode_context_token = current_cloudcode_account_ids.set(cloudcode_scope)
        cloudcode_principal_token = current_cloudcode_user.set(current_user)
        
        pipeline = ChatPipeline(db)
        
        # Collect streaming events into buffered response
        answer_parts = []
        metadata = {}
        saved_assistant_id: Optional[UUID] = None
        saved_user_id: Optional[UUID] = None
        terminal_error: Optional[dict[str, Any]] = None
        completed = False
        
        try:
            async for event in pipeline.stream_response(
                query=data.content,
                workspace_id=conversation.workspace_id,
                document_ids=data.document_ids,
                top_k=data.top_k,
                model=data.model,
                conversation_id=conversation_id,
                has_image=data.has_image,
                image_data=data.image_data,
                image_mime_type=data.image_mime_type,
                image_generation_mode=data.image_generation_mode,
                request_user_id=current_user.id,
                idempotency_key=data.idempotency_key,
                execution_mode=data.execution_mode,
                source_constraint=data.source_constraint,
                web_research_id=data.web_research_id,
                agent_id=data.agent_id,
                agent_revision=data.agent_revision,
                agent_variant=data.agent_variant,
                max_agent_steps=data.max_agent_steps,
                max_replans=data.max_replans,
                approval_mode=data.approval_mode,
            ):
                if event.type.value == "token" and event.data:
                    answer_parts.append(event.data.get("content", ""))
                elif event.type.value == "metadata" and event.data:
                    metadata = event.data
                elif event.type.value == "saved" and event.data:
                    if event.data.get("message_id"):
                        saved_assistant_id = UUID(str(event.data["message_id"]))
                    if event.data.get("user_message_id"):
                        saved_user_id = UUID(str(event.data["user_message_id"]))
                elif event.type.value == "error" and event.data:
                    terminal_error = dict(event.data)
                elif event.type.value == "done" and event.data:
                    metadata["total_time_ms"] = event.data.get("total_time_ms", 0)
                    completed = True
        finally:
            _reset_context_token(current_cloudcode_account_ids, cloudcode_context_token)
            _reset_context_token(current_cloudcode_user, cloudcode_principal_token)
            _reset_context_token(current_user_id, user_context_token)

        await _release_stream(current_user.id)
        rate_slot_reserved = False

        if terminal_error:
            error_code = str(terminal_error.get("code") or "CHAT_FAILED")
            status_code = (
                status.HTTP_409_CONFLICT
                if error_code == "DUPLICATE_IN_FLIGHT"
                else status.HTTP_503_SERVICE_UNAVAILABLE
            )
            if error_code == "AGENT_DISPATCH_REJECTED" and terminal_error.get("status") in {403, 404, 409, 422}:
                status_code = terminal_error["status"]
            raise HTTPException(
                status_code=status_code,
                detail={
                    "code": error_code,
                    "message": terminal_error.get("message") or "Failed to process message",
                },
            )
        if not completed or not saved_assistant_id or not saved_user_id:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={"code": "CHAT_NOT_PERSISTED", "message": "Chat response was not persisted"},
            )

        # Retrieve and verify the exact turn confirmed by the SAVED event.
        conv_service = ChatService(db)
        messages = await conv_service.get_messages(conversation_id, limit=20)
        user_msg = next((msg for msg in messages if msg.id == saved_user_id), None)
        assistant_msg = next((msg for msg in messages if msg.id == saved_assistant_id), None)
        
        if not user_msg or not assistant_msg:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to save messages",
            )
        return _build_send_message_response(user_msg, assistant_msg)
    except HTTPException:
        if rate_slot_reserved:
            await _release_stream(current_user.id)
        raise
    except Exception as e:
        if rate_slot_reserved:
            await _release_stream(current_user.id)
        logger.error("Buffered chat request failed: %s", e, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process message",
        )
    finally:
        await _release_conversation_write_lock(write_lock_connection, conversation_id)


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
    allowed, reason = await _check_rate_limit(current_user.id, data.workspace_id, ip_address=client_ip)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=reason,
            headers={"Retry-After": "10"},
        )

    try:
        write_lock_connection = await _acquire_conversation_write_lock(data.conversation_id)
    except Exception:
        await _release_stream(current_user.id)
        raise
    if write_lock_connection is None:
        await _release_stream(current_user.id)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Another message operation is already running for this conversation",
        )

    from app.services.conversation.chat_pipeline import ChatPipeline
    try:
        cloudcode_scope = await _get_cloudcode_account_scope(db, current_user)
    except Exception as exc:
        await _release_conversation_write_lock(
            write_lock_connection,
            data.conversation_id,
        )
        await _release_stream(current_user.id)
        logger.error("Could not initialize provider scope: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI provider configuration is temporarily unavailable",
        )

    async def event_generator():
        user_context_token = current_user_id.set(str(current_user.id))
        cloudcode_context_token = current_cloudcode_account_ids.set(cloudcode_scope)
        cloudcode_principal_token = current_cloudcode_user.set(current_user)
        pipeline = None
        try:
            # A streaming response can outlive the request dependency context.
            # Own the database session inside the generator so every terminal
            # path returns its checked-out connection to the pool.
            async with AsyncSessionLocal() as stream_db:
                pipeline = ChatPipeline(stream_db)
                try:
                    async for event in pipeline.stream_response(
                        query=data.question,
                        workspace_id=data.workspace_id,
                        document_ids=data.document_ids,
                        top_k=data.top_k,
                        model=data.model,
                        conversation_id=data.conversation_id,
                        has_image=data.has_image,
                        image_data=data.image_data,
                        image_mime_type=data.image_mime_type,
                        image_generation_mode=data.image_generation_mode,
                        request_user_id=current_user.id,
                        idempotency_key=data.idempotency_key,
                        execution_mode=data.execution_mode,
                        source_constraint=data.source_constraint,
                        web_research_id=data.web_research_id,
                        agent_id=data.agent_id,
                        agent_revision=data.agent_revision,
                        agent_variant=data.agent_variant,
                        max_agent_steps=data.max_agent_steps,
                        max_replans=data.max_replans,
                        approval_mode=data.approval_mode,
                    ):
                        yield event.to_sse()
                except asyncio.CancelledError:
                    await stream_db.rollback()
                    if (
                        pipeline._current_user_message_id
                        and not pipeline._assistant_saved
                    ):
                        cancelled_message = Message(
                            conversation_id=data.conversation_id,
                            role=MessageRole.ASSISTANT,
                            content="Đã dừng tạo phản hồi.",
                            model="cancelled",
                            provider="system",
                            created_by=current_user.id,
                            message_metadata={
                                "status": "cancelled",
                                "trace_id": pipeline._current_trace_id,
                                "user_message_id": str(
                                    pipeline._current_user_message_id
                                ),
                            },
                        )
                        stream_db.add(cancelled_message)
                        await stream_db.commit()
                    raise
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.error("Stream error: %s", e, exc_info=True)
            yield f"event: error\ndata: {json.dumps({'message': 'Không thể xử lý tin nhắn. Vui lòng thử lại.', 'code': 'STREAM_ERROR'}, ensure_ascii=False)}\n\n"
        finally:
            with anyio.CancelScope(shield=True):
                _reset_context_token(current_cloudcode_account_ids, cloudcode_context_token)
                _reset_context_token(current_cloudcode_user, cloudcode_principal_token)
                _reset_context_token(current_user_id, user_context_token)
                await _release_conversation_write_lock(
                    write_lock_connection,
                    data.conversation_id,
                )
                await _release_stream(current_user.id)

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
    conversation_id: UUID | None = None,
    agent_id: UUID | None = None,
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
                Conversation.created_by == current_user.id,
                Conversation.deleted_at.is_(None),
                Message.message_metadata['edit_staged'].astext.is_distinct_from('true'),
                or_(
                    Message.attached_image.isnot(None),
                    Message.content.like("%![Attached Image]%")
                )
            )
        )
        .order_by(Message.created_at.desc())
    )
    
    if conversation_id is not None:
        stmt = stmt.where(Conversation.id == conversation_id)
    if agent_id is not None:
        from app.services.agentic.definitions import AgentDefinitionRepository
        await AgentDefinitionRepository(db, current_user.id, workspace_id).agent(agent_id)
        stmt = stmt.where(Message.role == 'assistant',
            Message.message_metadata['responding_agent']['id'].astext == str(agent_id))
    result = await db.execute(stmt)
    rows = result.all()
    
    images = []
    for msg, conv_title in rows:
        if msg.attached_image:
            img_list = []
            if msg.attached_image.startswith("[") and msg.attached_image.endswith("]"):
                try:
                    img_list = json.loads(msg.attached_image)
                except Exception:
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

