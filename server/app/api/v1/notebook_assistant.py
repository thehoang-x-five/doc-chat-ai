"""Notebook assistant SSE is request-bound, not a durable Agent run."""
from __future__ import annotations

import asyncio
import json
import time
from uuid import UUID

import anyio
from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user, get_db
from app.api.v1.chat import _check_rate_limit, _release_stream
from app.db.models import User
from app.db.session import AsyncSessionLocal
from app.schemas.notebook_assistant import NotebookAssistantHistory, NotebookAssistantSend, NotebookThreadCreate, NotebookProposalCreate, NotebookProposalResolve, NotebookPromote, NotebookAnchorWrite
from app.services.study.notebook_workspace import NotebookWorkspaceService
from app.services.infrastructure.ai_providers.base_provider import QuotaExceededException, RateLimitException
from app.services.study.notebook_assistant_service import NotebookAssistantError, NotebookAssistantService
from app.services.agentic.budget import BudgetExceeded

router = APIRouter(prefix="/study/notebook-assistant", tags=["Notebook Assistant"])


@router.post("/{page_key}/promote")
async def promote(page_key: str, request: Request, response: Response,
                  data: NotebookPromote,
                  db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.study.notebook_page_state import NotebookPageService
    response.headers["Cache-Control"] = "no-store"
    return await NotebookPageService(db, user_id=user.id, workspace_id=data.workspace_id,
        page_key=page_key, session_id=_session_id(request)).promote(data)


@router.get("/{page_key}/anchors")
async def anchors(page_key: str, request: Request, response: Response, workspace_id: UUID,
                  db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.study.notebook_page_state import NotebookPageService
    response.headers["Cache-Control"] = "no-store"
    return await NotebookPageService(db, user_id=user.id, workspace_id=workspace_id,
        page_key=page_key, session_id=_session_id(request)).anchors()


@router.put("/{page_key}/anchors")
async def save_anchor(page_key: str, request: Request, response: Response,
                      data: NotebookAnchorWrite,
                      db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.services.study.notebook_page_state import NotebookPageService
    response.headers["Cache-Control"] = "no-store"
    return await NotebookPageService(db, user_id=user.id, workspace_id=data.workspace_id,
        page_key=page_key, session_id=_session_id(request)).anchor(data)


def _session_id(request: Request) -> UUID:
    value = getattr(request.state, "auth_session_id", None)
    if not isinstance(value, UUID):
        raise HTTPException(status_code=401, detail="Invalid session")
    return value


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=True)}\n\n"


class _NotebookStream(StreamingResponse):
    """Observe disconnects even with ASGI 2.4, before cancelling provider work."""
    def __init__(self, content, cancelled: asyncio.Event):
        self.cancelled = cancelled
        super().__init__(content, media_type="text/event-stream", headers={
            "Cache-Control": "no-store", "X-Accel-Buffering": "no",
        })

    async def __call__(self, scope, receive, send):
        async with anyio.create_task_group() as group:
            async def stream():
                try:
                    await self.stream_response(send)
                finally:
                    self.cancelled.set()
                    with anyio.CancelScope(shield=True):
                        await self.body_iterator.aclose()
                    group.cancel_scope.cancel()

            group.start_soon(stream)
            try:
                await self.listen_for_disconnect(receive)
            finally:
                self.cancelled.set()
                group.cancel_scope.cancel()
        if self.background is not None:
            await self.background()


def _service(db, user_id, workspace_id, page_key, session_id, **kwargs):
    return NotebookAssistantService(db, user_id=user_id, workspace_id=workspace_id,
                                    page_key=page_key, session_id=session_id, **kwargs)


def _workspace(db, user_id, workspace_id, page_key, request, **kwargs):
    return NotebookWorkspaceService(db, user_id=user_id, workspace_id=workspace_id,
        page_key=page_key, session_id=_session_id(request), **kwargs)


@router.get("/{page_key}/threads")
async def threads(page_key: str, request: Request, response: Response, workspace_id: UUID = Query(...),
                  offset: int = Query(0, ge=0, le=1000), limit: int = Query(50, ge=1, le=50),
                  db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "no-store"
    return await _workspace(db, current_user.id, workspace_id, page_key, request).threads(offset=offset, limit=limit)


@router.post("/{page_key}/threads")
async def create_thread(page_key: str, request: Request, data: NotebookThreadCreate, response: Response,
                        db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "no-store"
    return await _workspace(db, current_user.id, data.workspace_id, page_key, request).create_thread(data)


@router.get("/{page_key}/proposals")
async def proposals(page_key: str, request: Request, response: Response, workspace_id: UUID = Query(...), thread_id: UUID | None = Query(None),
                    offset: int = Query(0, ge=0, le=1000), limit: int = Query(20, ge=1, le=50),
                    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "no-store"
    return await _workspace(db, current_user.id, workspace_id, page_key, request, thread_id=thread_id).proposals(offset=offset, limit=limit)


@router.post("/{page_key}/proposals")
async def suggest(page_key: str, request: Request, data: NotebookProposalCreate, response: Response,
                  db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "no-store"
    return await _workspace(db, current_user.id, data.workspace_id, page_key, request, thread_id=data.thread_id).suggest(data)


@router.post("/{page_key}/proposals/{proposal_id}/resolve")
async def resolve(page_key: str, proposal_id: UUID, request: Request, data: NotebookProposalResolve, response: Response,
                  db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user)):
    response.headers["Cache-Control"] = "no-store"
    return await _workspace(db, current_user.id, data.workspace_id, page_key, request).resolve(proposal_id, data)


@router.get("/{page_key}", response_model=NotebookAssistantHistory)
async def history(
    page_key: str, request: Request, workspace_id: UUID = Query(...),
    thread_id: UUID | None = Query(None),
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    return await _service(db, current_user.id, workspace_id, page_key, _session_id(request), thread_id=thread_id).history()


@router.delete("/{page_key}", response_model=NotebookAssistantHistory)
async def reset(
    page_key: str, request: Request, workspace_id: UUID = Query(...),
    expected_revision: int = Query(..., ge=0, le=9223372036854775806),
    thread_id: UUID | None = Query(None),
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    return await _service(db, current_user.id, workspace_id, page_key, _session_id(request), thread_id=thread_id).reset(expected_revision)


@router.post("/{page_key}/stream")
async def send(
    page_key: str, data: NotebookAssistantSend, request: Request,
    db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_user),
):
    user_id, workspace_id, session_id = current_user.id, data.workspace_id, _session_id(request)
    # Admission errors retain HTTP status; the generator repeats all checks under its own lock/session.
    await _service(db, user_id, workspace_id, page_key, session_id, thread_id=data.thread_id).admit(data)
    await db.rollback()
    cancelled = asyncio.Event()
    ip_address = request.client.host if request.client else ""

    async def events():
        reserved = False
        started = time.monotonic()
        try:
            # Own the rate reservation inside the iterator so even header-send failure cannot leak a slot.
            with anyio.CancelScope(shield=True):
                allowed, _ = await _check_rate_limit(user_id, workspace_id, ip_address=ip_address)
                reserved = allowed
            if not allowed:
                raise NotebookAssistantError(429, "RATE_LIMITED", "Chat rate limit reached; retry later")
            if cancelled.is_set():
                raise asyncio.CancelledError()
            yield _sse("progress", {"step": "notebook", "progress": 0, "message": "Processing"})
            async with AsyncSessionLocal() as stream_db:
                result = await _service(stream_db, user_id, workspace_id, page_key, session_id,
                                        cancelled=cancelled.is_set, thread_id=data.thread_id).send(data)
            if cancelled.is_set():
                raise asyncio.CancelledError()
            yield _sse("metadata", result.metadata())
            answer = result.messages[1].content
            for offset in range(0, len(answer), 512):
                if cancelled.is_set():
                    raise asyncio.CancelledError()
                yield _sse("token", {"content": answer[offset:offset + 512], "index": offset})
            yield _sse("saved", result.saved_event())
            yield _sse("done", {"total_time_ms": int((time.monotonic() - started) * 1000)})
        except asyncio.CancelledError:
            cancelled.set()
            raise
        except NotebookAssistantError as exc:
            yield _sse("error", {"code": exc.code, "message": exc.detail, "status": exc.status_code})
        except BudgetExceeded as exc:
            yield _sse("error", {"code": exc.code, "message": "Notebook request reached its processing limit", "status": 422})
        except (QuotaExceededException, RateLimitException):
            yield _sse("error", {"code": "MODEL_RATE_LIMITED", "message": "Selected model is unavailable; retry later", "status": 429})
        except (TimeoutError, asyncio.TimeoutError):
            yield _sse("error", {"code": "MODEL_TIMEOUT", "message": "AI request timed out", "status": 504})
        except ValueError as exc:
            code = "MODEL_MISMATCH" if str(exc) == "TURN_MODEL_MISMATCH" else "MODEL_ERROR"
            yield _sse("error", {"code": code, "message": "Selected model could not complete the request", "status": 502})
        except Exception:
            yield _sse("error", {"code": "NOTEBOOK_ASSISTANT_ERROR", "message": "Notebook assistant could not complete the request", "status": 502})
        finally:
            cancelled.set()
            if reserved:
                with anyio.CancelScope(shield=True):
                    await _release_stream(user_id)

    return _NotebookStream(events(), cancelled)
