"""Security, tenancy and streaming regression contracts for product-critical flows."""

import asyncio
import base64
import contextvars
import inspect
import io
from urllib.parse import parse_qs, urlparse
import zipfile
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from pydantic import ValidationError
from sqlalchemy import delete, select

from app.models.enums import ProviderName
from app.schemas.chat import ChatStreamRequest, MessageCreate
from app.services.infrastructure.ai_providers.base_provider import ProviderException
from app.utils.time import utc_now


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("body_token", "cookie_token", "expected_token"),
    [
        ("browser-refresh", "stale-cookie", "browser-refresh"),
        (None, "cookie-refresh", "cookie-refresh"),
    ],
)
async def test_logout_revokes_current_refresh_token_from_body_or_cookie(
    monkeypatch, body_token, cookie_token, expected_token
) -> None:
    from fastapi import Response
    from app.api.v1 import auth

    user_id = uuid4()
    service = SimpleNamespace(logout=AsyncMock())
    monkeypatch.setattr(auth, "AuthService", lambda db: service)
    response = Response()

    db = SimpleNamespace(commit=AsyncMock())
    await auth.logout(
        request=SimpleNamespace(cookies={"refresh_token": cookie_token}),
        response=response,
        data=auth.RefreshRequest(refresh_token=body_token) if body_token else None,
        current_user=SimpleNamespace(id=user_id),
        db=db,
    )

    service.logout.assert_awaited_once_with(user_id, expected_token, session_id=None)
    db.commit.assert_awaited_once()
    assert "refresh_token=" in response.headers["set-cookie"]


@pytest.mark.asyncio
async def test_logout_revokes_authenticated_session_without_refresh_body(monkeypatch) -> None:
    from fastapi import Response
    from app.api.v1 import auth

    user_id, session_id = uuid4(), uuid4()
    service = SimpleNamespace(logout=AsyncMock())
    monkeypatch.setattr(auth, "AuthService", lambda db: service)
    db = SimpleNamespace(commit=AsyncMock())
    await auth.logout(
        request=SimpleNamespace(cookies={}, state=SimpleNamespace(auth_session_id=session_id)),
        response=Response(),
        data=None,
        current_user=SimpleNamespace(id=user_id),
        db=db,
    )
    service.logout.assert_awaited_once_with(user_id, None, session_id=session_id)
    db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_access_token_requires_live_matching_refresh_session() -> None:
    from fastapi import HTTPException
    from fastapi.security import HTTPAuthorizationCredentials
    from starlette.requests import Request
    from app.api.deps import get_current_user
    from app.core.security import create_access_token

    user_id, session_id = uuid4(), uuid4()
    db = SimpleNamespace(
        execute=AsyncMock(return_value=SimpleNamespace(
            scalar_one_or_none=lambda: SimpleNamespace(id=user_id, is_active=True),
        )),
        scalar=AsyncMock(return_value=session_id),
    )
    request = Request({"type": "http", "headers": []})
    token = create_access_token(str(user_id), "USER", str(session_id))
    credentials = HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)

    assert (await get_current_user(request, credentials, db)).id == user_id
    assert request.state.auth_session_id == session_id
    db.scalar.return_value = None
    with pytest.raises(HTTPException) as revoked:
        await get_current_user(request, credentials, db)
    assert revoked.value.status_code == 401

    from jose import jwt
    from app.core.config import settings
    legacy = jwt.encode(
        {"sub": str(user_id), "role": "USER", "type": "access",
         "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
        settings.jwt_secret_key, algorithm=settings.jwt_algorithm,
    )
    with pytest.raises(HTTPException) as missing_session:
        await get_current_user(
            request, HTTPAuthorizationCredentials(scheme="Bearer", credentials=legacy), db
        )
    assert missing_session.value.status_code == 401


@pytest.mark.asyncio
async def test_login_and_refresh_bind_access_token_to_persisted_session(monkeypatch) -> None:
    import hashlib
    from app.core.security import verify_access_token
    from app.services.auth import auth_service as auth_module

    user_id = uuid4()
    user = SimpleNamespace(id=user_id, role_global="USER", is_active=True, password_hash="stored")
    created = []
    session = SimpleNamespace(add=lambda row: created.append(row), flush=AsyncMock())
    session.execute = AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: user))
    monkeypatch.setattr(auth_module, "verify_password", lambda *_args: True)
    service = auth_module.AuthService(session)

    _, first = await service.login("user@example.test", "password")
    first_session = created[-1]
    assert verify_access_token(first.access_token).sid == str(first_session.id)
    assert first_session.user_id == user_id

    first_session.token_hash = hashlib.sha256(first.refresh_token.encode()).hexdigest()
    session.scalar = AsyncMock(side_effect=[user_id, user])
    session.execute.return_value = SimpleNamespace(scalar_one_or_none=lambda: first_session)
    _, second = await service.refresh(first.refresh_token)
    assert first_session.revoked_at is not None
    assert verify_access_token(second.access_token).sid == str(created[-1].id)
    assert created[-1].id != first_session.id


@pytest.mark.asyncio
async def test_refresh_rechecks_token_after_acquiring_user_lock() -> None:
    from app.services.auth.auth_service import AuthService, InvalidTokenError

    user_id = uuid4()
    db = SimpleNamespace(
        scalar=AsyncMock(side_effect=[user_id, SimpleNamespace(id=user_id, is_active=True)]),
        execute=AsyncMock(return_value=SimpleNamespace(scalar_one_or_none=lambda: None)),
    )
    with pytest.raises(InvalidTokenError):
        await AuthService(db).refresh("already-revoked-token")
    assert db.scalar.await_count == 2
    db.execute.assert_awaited_once()


@pytest.mark.asyncio
async def test_change_password_revokes_sessions_under_user_lock(monkeypatch) -> None:
    from app.services.auth import auth_service as auth_module

    user_id = uuid4()
    user = SimpleNamespace(id=user_id, email="user@example.test", password_hash="old-hash")
    db = SimpleNamespace(
        execute=AsyncMock(side_effect=[
            SimpleNamespace(scalar_one_or_none=lambda: user),
            SimpleNamespace(),
        ]),
        flush=AsyncMock(),
    )
    service = auth_module.AuthService(db)
    service._consume_verified_otp_or_verify = AsyncMock(return_value=True)
    monkeypatch.setattr(auth_module, "verify_password", lambda *_args: True)
    monkeypatch.setattr(auth_module, "hash_password", lambda _password: "new-hash")

    assert await service.change_password(user_id, "123456", "old", "new") is True
    assert user.password_hash == "new-hash"
    assert "FOR UPDATE" in str(db.execute.await_args_list[0].args[0])
    assert "refresh_tokens" in str(db.execute.await_args_list[1].args[0])
    assert db.execute.await_count == 2
    db.flush.assert_awaited_once()


@pytest.mark.asyncio
async def test_password_reset_revokes_sessions_under_user_lock(monkeypatch) -> None:
    from app.services.auth import auth_service as auth_module

    user_id = uuid4()
    user = SimpleNamespace(id=user_id, email="user@example.test", password_hash="old-hash")
    db = SimpleNamespace(
        scalar=AsyncMock(return_value=user),
        execute=AsyncMock(return_value=SimpleNamespace()),
        flush=AsyncMock(),
    )
    service = auth_module.AuthService(db)
    service._consume_verified_otp_or_verify = AsyncMock(return_value=True)
    monkeypatch.setattr(auth_module, "hash_password", lambda _password: "reset-hash")

    assert await service.forgot_password(user.email, "123456", "new") is True
    assert user.password_hash == "reset-hash"
    assert "FOR UPDATE" in str(db.scalar.await_args.args[0])
    assert "refresh_tokens" in str(db.execute.await_args.args[0])
    db.flush.assert_awaited_once()


@pytest.mark.asyncio
async def test_otp_request_fails_closed_without_redis(monkeypatch) -> None:
    from fastapi import HTTPException
    from app.api.v1 import auth
    from app.services.auth import auth_service as auth_module

    send_email = MagicMock()
    monkeypatch.setattr(auth_module.email_service, "send_otp_email", send_email)
    with pytest.raises(auth_module.AuthServiceError, match="temporarily unavailable"):
        await auth_module.AuthService(None, None).request_otp(
            "user@example.test", "password_reset"
        )
    send_email.assert_not_called()

    with pytest.raises(HTTPException) as error:
        await auth.request_otp(
            auth.OTPRequestRequest(email="user@example.com", intent_id="password_reset"),
            db=None,
            redis=None,
        )
    assert error.value.status_code == 503


@pytest.mark.asyncio
async def test_otp_request_redis_outage_returns_503(monkeypatch) -> None:
    from fastapi import HTTPException
    from redis.exceptions import RedisError
    from app.api.v1 import auth
    from app.services.auth import auth_service as auth_module

    send_email = MagicMock()
    monkeypatch.setattr(auth_module.email_service, "send_otp_email", send_email)
    redis = SimpleNamespace(
        set=AsyncMock(return_value=True),
        eval=AsyncMock(return_value=1),
        ttl=AsyncMock(side_effect=RedisError("offline")),
    )
    with pytest.raises(HTTPException) as error:
        await auth.request_otp(
            auth.OTPRequestRequest(email="user@example.com", intent_id="password_reset"),
            db=None,
            redis=redis,
        )
    assert error.value.status_code == 503
    send_email.assert_not_called()


@pytest.mark.asyncio
async def test_redis_dependency_yields_none_once_when_connection_fails(monkeypatch) -> None:
    import redis.asyncio as redis_async
    from redis.exceptions import RedisError
    from app.api.deps import get_redis

    client = SimpleNamespace(
        ping=AsyncMock(side_effect=RedisError("offline")),
        aclose=AsyncMock(),
    )
    monkeypatch.setattr(redis_async, "from_url", lambda _url: client)
    dependency = get_redis()
    assert await anext(dependency) is None
    with pytest.raises(StopAsyncIteration):
        await anext(dependency)
    client.aclose.assert_awaited_once()


def test_memory_extraction_signal_only_accepts_durable_user_facts() -> None:
    from app.services.conversation.chat_pipeline import has_memory_signal

    assert has_memory_signal("Hãy nhớ rằng tôi đang học JavaScript mỗi tối")
    assert has_memory_signal("My goal is to pass the machine learning exam")
    assert not has_memory_signal("Tóm tắt chương này giúp tôi")
    assert not has_memory_signal("Tạo kế hoạch học trong 5 ngày")
    assert not has_memory_signal("Xin chào")


def test_legacy_process_router_is_not_mounted() -> None:
    from fastapi import FastAPI
    from app.api.v1 import api_router

    app = FastAPI()
    app.include_router(api_router)
    paths = app.openapi()["paths"]
    assert "/auth/login" in paths
    assert not any(path.startswith("/process") for path in paths)


def test_upload_validation_rejects_spoofed_pdf_and_archive_bomb() -> None:
    from app.utils.validation import validate_file_content

    spoofed = io.BytesIO(b"This is not a PDF")
    valid, error = validate_file_content("lecture.pdf", spoofed, size=spoofed.getbuffer().nbytes)
    assert valid is False
    assert "not a valid .pdf" in str(error)

    archive_bytes = io.BytesIO()
    with zipfile.ZipFile(archive_bytes, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", "types")
        archive.writestr("word/document.xml", "x" * (2 * 1024 * 1024))
    archive_bytes.seek(0)
    valid, error = validate_file_content(
        "lecture.docx",
        archive_bytes,
        size=archive_bytes.getbuffer().nbytes,
        max_uncompressed_bytes=1024 * 1024,
    )
    assert valid is False
    assert "safe size limit" in str(error)


def test_required_malware_scan_fails_closed_and_restores_stream(monkeypatch) -> None:
    from app.services.documents.malware_scanner import MalwareScanError, scan_upload

    stream = io.BytesIO(b"untrusted upload")
    stream.seek(4)
    monkeypatch.setattr(
        "app.services.documents.malware_scanner.settings.MALWARE_SCAN_MODE",
        "required",
    )
    monkeypatch.setattr(
        "app.services.documents.malware_scanner.socket.create_connection",
        MagicMock(side_effect=ConnectionError("scanner offline")),
    )

    with pytest.raises(MalwareScanError, match="unavailable"):
        scan_upload(stream)
    assert stream.tell() == 4


def test_agent_budget_reconciles_provider_usage_after_preflight_reservation() -> None:
    from app.services.agentic.budget import BudgetTracker
    from app.services.agentic.contracts import RunBudget

    tracker = BudgetTracker(RunBudget(max_input_tokens=2000, max_output_tokens=1000))
    tracker.consume_tokens(input_tokens=500)
    tracker.reconcile_generation_tokens(
        reserved_input_tokens=500,
        actual_input_tokens=420,
        output_tokens=120,
        source="provider",
    )
    assert tracker.usage.input_tokens == 420
    assert tracker.usage.output_tokens == 120
    assert tracker.usage.provider_usage_calls == 1


def test_cloudcode_usage_metadata_is_parsed_for_agent_cost_accounting() -> None:
    from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
        CloudCodeClient,
    )

    assert CloudCodeClient._extract_usage({
        "response": {
            "usageMetadata": {
                "promptTokenCount": 321,
                "candidatesTokenCount": 123,
            }
        }
    }) == (321, 123)


@pytest.mark.asyncio
async def test_progressive_search_never_returns_foreign_workspace_chunks(
    db_session,
    user_id,
    monkeypatch,
) -> None:
    from fastapi import HTTPException

    from app.api.v1.search import GetDetailsRequest, get_details, get_timeline
    from app.db.models import Chunk, Document, DocumentVersion, User, Workspace

    foreign_owner = User(
        email=f"foreign-search-owner-{uuid4()}@example.test",
        password_hash="not-used",
    )
    db_session.add(foreign_owner)
    await db_session.flush()
    workspace = Workspace(
        name="Foreign progressive search",
        owner_id=foreign_owner.id,
    )
    db_session.add(workspace)
    await db_session.flush()
    document = Document(
        workspace_id=workspace.id,
        created_by=foreign_owner.id,
        title="Private source",
        doc_type="txt",
        source="upload",
        status="READY",
    )
    db_session.add(document)
    await db_session.flush()
    version = DocumentVersion(
        document_id=document.id,
        version=1,
        original_file_key="tests/private.txt",
        mime_type="text/plain",
    )
    db_session.add(version)
    await db_session.flush()
    chunk = Chunk(
        document_version_id=version.id,
        chunk_index=0,
        content="private workspace content",
    )
    db_session.add(chunk)
    await db_session.commit()
    current_user = SimpleNamespace(id=user_id)
    monkeypatch.setattr(
        "app.api.v1.search.settings.ENABLE_TIMELINE_SERVICE",
        True,
    )
    try:
        details = await get_details(
            GetDetailsRequest(chunk_ids=[chunk.id]),
            db=db_session,
            current_user=current_user,
        )
        assert details == []

        with pytest.raises(HTTPException) as denied:
            await get_timeline(
                anchor_id=chunk.id,
                depth_before=1,
                depth_after=1,
                db=db_session,
                current_user=current_user,
            )
        assert denied.value.status_code == 404
    finally:
        await db_session.execute(delete(Workspace).where(Workspace.id == workspace.id))
        await db_session.execute(delete(User).where(User.id == foreign_owner.id))
        await db_session.commit()


@pytest.mark.asyncio
async def test_memori_cache_invalidation_covers_shared_conversation_authors(
    db_session,
    workspace_id,
    user_id,
    conversation_id,
    monkeypatch,
) -> None:
    import redis.asyncio as redis
    from sqlalchemy import update

    from app.db.models import Conversation, Message
    from app.queue.tasks.memori_tasks import _invalidate_user_memory_caches
    from app.services.conversation.memory_cache import MemoryCacheManager

    await db_session.execute(
        update(Conversation)
        .where(Conversation.id == conversation_id)
        .values(created_by=None)
    )
    shared_message = Message(
        conversation_id=conversation_id,
        role="USER",
        content="shared workspace turn",
        created_by=user_id,
    )
    db_session.add(shared_message)
    await db_session.commit()

    invalidated = []

    class FakeRedis:
        async def aclose(self):
            return None

    async def fake_invalidate(self, item, *, user_id=None):
        invalidated.append((item, user_id))

    monkeypatch.setattr(redis, "from_url", lambda *_args, **_kwargs: FakeRedis())
    monkeypatch.setattr(MemoryCacheManager, "invalidate_conversation", fake_invalidate)

    count = await _invalidate_user_memory_caches(
        db_session,
        workspace_id=str(workspace_id),
        entity_id=str(user_id),
    )

    assert count == len(invalidated)
    assert (conversation_id, user_id) in invalidated

    await db_session.delete(shared_message)
    await db_session.commit()


def test_p2_request_requires_room_for_all_four_agents() -> None:
    with pytest.raises(ValidationError, match="P2 requires at least 4 agent steps"):
        ChatStreamRequest(
            question="Create my personalized study plan",
            workspace_id=uuid4(),
            conversation_id=uuid4(),
            agent_variant="p2",
            max_agent_steps=3,
        )


def test_chat_image_validation_rejects_invalid_mime_signature_and_size(monkeypatch) -> None:
    png = base64.b64encode(b"\x89PNG\r\n\x1a\nsmall").decode("ascii")
    request = ChatStreamRequest(
        question="Describe this image",
        workspace_id=uuid4(),
        conversation_id=uuid4(),
        has_image=True,
        image_data=png,
        image_mime_type="image/png",
    )
    assert request.image_data == png

    with pytest.raises(ValidationError, match="signature does not match"):
        ChatStreamRequest(
            question="Describe this image",
            workspace_id=uuid4(),
            conversation_id=uuid4(),
            has_image=True,
            image_data=png,
            image_mime_type="image/jpeg",
        )

    monkeypatch.setattr("app.schemas.chat.settings.CHAT_MAX_IMAGE_BYTES", 8)
    with pytest.raises(ValidationError, match="exceeds"):
        ChatStreamRequest(
            question="Describe this image",
            workspace_id=uuid4(),
            conversation_id=uuid4(),
            has_image=True,
            image_data=png,
            image_mime_type="image/png",
        )


def test_runtime_model_prefers_provider_selected_model() -> None:
    from app.services.conversation.chat_pipeline import resolve_runtime_model
    from app.services.infrastructure.ai_providers.manager import current_model_used

    token = current_model_used.set("gemini-actual-fallback")
    try:
        assert resolve_runtime_model("auto") == "gemini-actual-fallback"
    finally:
        current_model_used.reset(token)

    assert resolve_runtime_model("gemini-requested") == "gemini-requested"
    assert resolve_runtime_model(None) == "auto"


@pytest.mark.asyncio
async def test_manual_enrichment_retry_reuses_active_job(
    db_session,
    workspace_id,
    user_id,
    monkeypatch,
) -> None:
    from sqlalchemy import delete

    from app.db.models import Document, DocumentStatus, DocumentVersion, Job
    from app.queue.tasks.enrichment import process_enrichment
    from app.services.documents.document_service import DocumentService

    document = Document(
        workspace_id=workspace_id,
        created_by=user_id,
        title=f"Enrichment retry {uuid4()}.pdf",
        doc_type="pdf",
        source="upload",
        status=DocumentStatus.READY_BASIC,
        processing_step="Basic index ready; graph enrichment failed",
    )
    db_session.add(document)
    await db_session.flush()
    version = DocumentVersion(
        document_id=document.id,
        version=1,
        original_file_key="tests/enrichment-retry.pdf",
        structured_json_key="tests/enrichment-retry.json",
        mime_type="application/pdf",
    )
    db_session.add(version)
    await db_session.flush()
    version_id = version.id
    await db_session.commit()

    dispatched = MagicMock(return_value=SimpleNamespace(id="enrichment-task-1"))
    monkeypatch.setattr(process_enrichment, "apply_async", dispatched)
    service = DocumentService(db_session)
    service.workspace_service.check_permission = AsyncMock(return_value=True)

    first = await service.retry_enrichment(document.id, user_id)
    second = await service.retry_enrichment(document.id, user_id)

    assert first.id == second.id
    assert first.document_version_id == version_id
    assert first.config_json["strict_neo4j"] is True
    assert first.celery_task_id == "enrichment-task-1"
    dispatched.assert_called_once()
    await db_session.refresh(document)
    assert document.processing_progress == 0
    assert document.processing_step == "STRICT_NEO4J enrichment queued by user"

    await db_session.execute(delete(Job).where(Job.document_version_id == version_id))
    await db_session.delete(document)
    await db_session.commit()


@pytest.mark.asyncio
async def test_readiness_checks_cache_and_durable_celery_broker(monkeypatch) -> None:
    from app.api.v1 import health

    async def component(name: str):
        return health.ComponentHealth(name=name, status="healthy")

    monkeypatch.setattr(health, "check_database", lambda _db: component("database"))
    monkeypatch.setattr(health, "check_redis", lambda: component("redis_cache"))
    monkeypatch.setattr(
        health,
        "check_celery_broker",
        lambda: component("celery_broker"),
    )
    monkeypatch.setattr(health, "check_rag_cache", lambda: component("rag_cache"))
    monkeypatch.setattr(
        health,
        "check_evaluation_service",
        lambda: component("evaluation_service"),
    )
    monkeypatch.setattr(
        health,
        "check_timeline_service",
        lambda _db: component("timeline_service"),
    )

    response = await health.readiness_probe(AsyncMock())

    assert response.ready is True
    assert response.checks["redis_cache"] is True
    assert response.checks["celery_broker"] is True


@pytest.mark.asyncio
async def test_optional_evaluation_package_does_not_block_runtime_readiness(monkeypatch) -> None:
    from app.api.v1 import health

    async def component(name: str, status: str = "healthy"):
        return health.ComponentHealth(name=name, status=status)

    monkeypatch.setattr(health, "check_database", lambda _db: component("database"))
    monkeypatch.setattr(health, "check_redis", lambda: component("redis_cache"))
    monkeypatch.setattr(health, "check_celery_broker", lambda: component("celery_broker"))
    monkeypatch.setattr(health, "check_rag_cache", lambda: component("rag_cache"))
    monkeypatch.setattr(health, "check_evaluation_service", lambda: component("evaluation_service", "degraded"))
    monkeypatch.setattr(health, "check_timeline_service", lambda _db: component("timeline_service"))

    response = await health.readiness_probe(AsyncMock())
    assert response.ready is True
    assert response.checks["evaluation_service"] is False


def test_stream_context_cleanup_tolerates_generator_finalization_in_copied_context() -> None:
    from app.api.v1.chat import _reset_context_token

    value = contextvars.ContextVar("stream_scope_test", default=None)
    base_token = value.set("base")
    stream_token = value.set("stream")
    copied_context = contextvars.Context()
    try:
        copied_context.run(_reset_context_token, value, stream_token)
        assert copied_context.run(value.get) is None
        assert value.get() == "stream"
    finally:
        value.reset(stream_token)
        value.reset(base_token)


@pytest.mark.asyncio
async def test_chat_provider_stream_has_a_first_item_deadline(monkeypatch) -> None:
    from app.core.config import settings
    from app.services.conversation.chat_pipeline import ChatPipeline

    async def stalled_stream():
        await asyncio.sleep(0.2)
        yield "late"

    monkeypatch.setattr(settings, "CHAT_LLM_FIRST_TOKEN_TIMEOUT_SECONDS", 0.02)
    pipeline = ChatPipeline()

    with pytest.raises(asyncio.TimeoutError):
        async for _item in pipeline._bounded_provider_stream(stalled_stream()):
            pass


@pytest.mark.asyncio
async def test_conversation_list_reports_total_beyond_the_first_page(
    db_session,
    workspace_id,
    user_id,
    monkeypatch,
) -> None:
    from app.api.v1 import chat
    from app.db.models import Conversation, User
    from app.services.conversation.conversation_service import ConversationService

    service = ConversationService(db_session)
    initial_total = await service.count_conversations(workspace_id)
    db_session.add_all([
        Conversation(
            workspace_id=workspace_id,
            created_by=user_id,
            title=f"Pagination contract {index}",
        )
        for index in range(55)
    ])
    # Keep product-contract fixtures inside the session transaction so the
    # shared integration database is restored by the fixture rollback.
    await db_session.flush()

    async def allow(*_args, **_kwargs):
        return True

    monkeypatch.setattr(chat, "check_workspace_access", allow)
    user = await db_session.get(User, user_id)
    assert user is not None

    response = await chat.list_conversations(
        workspace_id=workspace_id,
        limit=20,
        offset=0,
        include_archived=False,
        db=db_session,
        current_user=user,
    )

    assert len(response.items) == 20
    assert response.total == initial_total + 55
    assert response.total > 50

    # Offset pagination must use a total order. All fixtures intentionally have
    # updated_at=NULL, which previously produced overlapping/missing pages.
    paged_ids = []
    for offset in range(0, response.total, 20):
        page = await service.list_conversations(
            workspace_id=workspace_id,
            limit=20,
            offset=offset,
            include_archived=False,
        )
        paged_ids.extend(item.id for item in page)

    assert len(paged_ids) == response.total
    assert len(set(paged_ids)) == response.total


@pytest.mark.parametrize("failure_event_name", ["ERROR", "FAILED"])
@pytest.mark.asyncio
async def test_failed_staged_edit_preserves_the_existing_branch(
    db_session,
    conversation_id,
    user_id,
    monkeypatch,
    failure_event_name,
) -> None:
    from starlette.requests import Request

    from app.api.v1 import chat
    from app.db.models import Message, MessageRole, User
    from app.services.conversation.chat_pipeline import (
        ChatPipeline,
        StreamEvent,
        StreamEventType,
    )
    from app.services.conversation.conversation_service import ConversationService

    service = ConversationService(db_session)
    target = await service.add_user_message(
        conversation_id,
        "original question",
        created_by=user_id,
    )
    target.message_metadata = {"request_version": "original"}
    await db_session.commit()
    old_answer = await service.add_assistant_message(
        conversation_id=conversation_id,
        content="original answer",
        provider="test",
        model="test",
    )
    target_id = target.id
    old_answer_id = old_answer.id
    generated_id = uuid4()
    user = await db_session.get(User, user_id)
    assert user is not None

    async def allow(*_args, **_kwargs):
        return True, "ok"

    async def provider_scope(*_args, **_kwargs):
        return frozenset()

    async def release(*_args, **_kwargs):
        return None

    async def failed_stream(self, **_kwargs):
        if failure_event_name == "FAILED":
            self.session.add(Message(
                id=generated_id,
                conversation_id=conversation_id,
                role=MessageRole.ASSISTANT,
                content="failed replacement",
                provider="agentic",
                model="test",
                created_by=user_id,
                message_metadata={
                    "edit_staged": True,
                    "edit_target_message_id": str(target_id),
                },
            ))
            await self.session.commit()
        yield StreamEvent(
            type=getattr(StreamEventType, failure_event_name),
            data={"code": "TEST_FAILURE", "message": "failed"},
        )
        if failure_event_name == "FAILED":
            yield StreamEvent(
                type=StreamEventType.SAVED,
                data={"message_id": str(generated_id)},
            )
        yield StreamEvent(type=StreamEventType.DONE, data={})

    monkeypatch.setattr(chat, "check_workspace_access", allow)
    monkeypatch.setattr(chat, "_check_rate_limit", allow)
    monkeypatch.setattr(chat, "_get_cloudcode_account_scope", provider_scope)
    monkeypatch.setattr(chat, "_release_stream", release)
    monkeypatch.setattr(ChatPipeline, "stream_response", failed_stream)

    response = await chat.edit_message_and_reprocess(
        conversation_id=conversation_id,
        message_id=target_id,
        data=MessageCreate(content="edited question"),
        request=Request({"type": "http", "client": ("127.0.0.1", 1234)}),
        db=db_session,
        current_user=user,
    )
    async for _chunk in response.body_iterator:
        pass

    db_session.expire_all()
    preserved_target = await db_session.get(Message, target_id)
    preserved_answer = await db_session.get(Message, old_answer_id)
    failed_replacement = await db_session.get(Message, generated_id)
    assert preserved_target is not None
    assert preserved_target.content == "original question"
    assert preserved_target.message_metadata == {"request_version": "original"}
    assert preserved_answer is not None
    assert preserved_answer.content == "original answer"
    assert failed_replacement is None


@pytest.mark.asyncio
async def test_edit_pipeline_uses_flush_only_until_branch_publication() -> None:
    from app.services.conversation.chat_pipeline import ChatPipeline

    session = SimpleNamespace(commit=AsyncMock(), flush=AsyncMock())
    pipeline = ChatPipeline(session)
    pipeline._defer_transaction_commit = True

    await pipeline._commit_or_flush()

    session.flush.assert_awaited_once()
    session.commit.assert_not_awaited()
    source = inspect.getsource(ChatPipeline)
    assert "await self.session.commit()" not in source


@pytest.mark.asyncio
async def test_failed_agent_result_stops_before_edit_finalization(
    db_session,
    conversation_id,
    workspace_id,
    user_id,
    monkeypatch,
) -> None:
    from app.services.agentic import finalizer as finalizer_module
    from app.services.agentic import workflow_engine as workflow_module
    from app.services.conversation.chat_pipeline import ChatPipeline, StreamEventType

    finalize = AsyncMock()

    class FailedExecution:
        def __init__(self, *_args, **_kwargs) -> None:
            self.result = SimpleNamespace(
                status="failed",
                deferred_events=[],
                error_code="TEST_AGENT_FAILED",
            )

        async def stream(self):
            if False:
                yield None

    monkeypatch.setattr(workflow_module, "AgenticWorkflowExecution", FailedExecution)
    monkeypatch.setattr(
        finalizer_module,
        "AgenticResultFinalizer",
        lambda _session: SimpleNamespace(finalize=finalize),
    )

    from app.db.models import Message, MessageRole
    target = Message(conversation_id=conversation_id, created_by=user_id,
                     role=MessageRole.USER, content="Original question")
    db_session.add(target)
    await db_session.commit()
    pipeline = ChatPipeline(db_session)
    pipeline._current_request_metadata = {
        "request_source": "edit_reprocess",
        "edit_target_message_id": str(target.id),
    }
    events = [
        event
        async for event in pipeline._stream_agentic_response(
            query="failed P3 edit",
            conversation_id=conversation_id,
            workspace_id=workspace_id,
            user_id=user_id,
            document_ids=None,
            top_k=5,
            model=None,
            agent_variant="p3",
            max_agent_steps=None,
            max_replans=None,
            approval_mode="auto",
        )
    ]

    finalize.assert_not_awaited()
    assert [event.type for event in events] == [StreamEventType.ERROR]
    assert events[0].data["code"] == "TEST_AGENT_FAILED"


@pytest.mark.asyncio
async def test_second_edit_on_same_conversation_is_rejected(
    db_session,
    conversation_id,
    workspace_id,
    user_id,
    monkeypatch,
) -> None:
    from fastapi import HTTPException
    from starlette.requests import Request

    from app.api.v1 import chat
    from app.db.models import User
    from app.db.session import AsyncSessionLocal
    from app.services.conversation.chat_pipeline import (
        ChatPipeline,
        StreamEvent,
        StreamEventType,
    )
    from app.services.conversation.conversation_service import ConversationService

    target = await ConversationService(db_session).add_user_message(
        conversation_id,
        "serialize this edit",
        created_by=user_id,
    )
    user = await db_session.get(User, user_id)
    assert user is not None

    async def allow(*_args, **_kwargs):
        return True, "ok"

    async def provider_scope(*_args, **_kwargs):
        return frozenset()

    async def failed_stream(self, **_kwargs):
        yield StreamEvent(
            type=StreamEventType.ERROR,
            data={"code": "TEST_END", "message": "stop"},
        )
        yield StreamEvent(type=StreamEventType.DONE, data={})

    monkeypatch.setattr(chat, "check_workspace_access", allow)
    monkeypatch.setattr(chat, "_check_rate_limit", allow)
    monkeypatch.setattr(chat, "_get_cloudcode_account_scope", provider_scope)
    monkeypatch.setattr(chat, "_release_stream", AsyncMock())
    monkeypatch.setattr(ChatPipeline, "stream_response", failed_stream)

    request = Request({"type": "http", "client": ("127.0.0.1", 1234)})
    first_response = await chat.edit_message_and_reprocess(
        conversation_id=conversation_id,
        message_id=target.id,
        data=MessageCreate(content="first edit"),
        request=request,
        db=db_session,
        current_user=user,
    )
    try:
        async with AsyncSessionLocal() as second_db:
            second_user = await second_db.get(User, user_id)
            with pytest.raises(HTTPException) as conflict:
                await chat.edit_message_and_reprocess(
                    conversation_id=conversation_id,
                    message_id=target.id,
                    data=MessageCreate(content="second edit"),
                    request=request,
                    db=second_db,
                    current_user=second_user,
                )
            assert conflict.value.status_code == 409

            with pytest.raises(HTTPException) as send_conflict:
                await chat.stream_query(
                    data=ChatStreamRequest(
                        question="new message during edit",
                        workspace_id=workspace_id,
                        conversation_id=conversation_id,
                    ),
                    request=request,
                    db=second_db,
                    current_user=SimpleNamespace(id=user_id),
                )
            assert send_conflict.value.status_code == 409

            with pytest.raises(HTTPException) as buffered_send_conflict:
                await chat.send_message(
                    conversation_id=conversation_id,
                    data=MessageCreate(content="buffered message during edit"),
                    request=request,
                    db=second_db,
                    current_user=SimpleNamespace(id=user_id),
                )
            assert buffered_send_conflict.value.status_code == 409
    finally:
        async for _chunk in first_response.body_iterator:
            pass


@pytest.mark.asyncio
async def test_staged_study_run_rolls_back_without_dispatch(
    db_session,
    workspace_id,
    user_id,
    monkeypatch,
) -> None:
    from app.db.models import Job
    from app.queue.tasks import study as study_tasks
    from app.services.study.study_transformation_service import StudyTransformationService

    dispatch = MagicMock()
    monkeypatch.setattr(study_tasks.process_study_transformation, "apply_async", dispatch)
    service = StudyTransformationService(db_session)
    run, created = await service.create_run(
        workspace_id=workspace_id,
        user_id=user_id,
        config={
            "artifact_type": "summary",
            "title": "Staged edit summary",
            "instruction": "Summarize",
            "source_text": "transactional source",
            "origin": "chat",
        },
        idempotency_key=f"test-staged-{uuid4()}",
        commit=False,
    )

    assert created
    assert run.celery_task_id is None
    assert (run.runtime_metadata_json or {})["dispatch"]["status"] == "pending"
    dispatch.assert_not_called()

    run_id = run.id
    await db_session.rollback()
    assert await db_session.get(Job, run_id) is None


@pytest.mark.asyncio
async def test_committed_study_outbox_dispatches_and_records_task(
    db_session,
    workspace_id,
    user_id,
    monkeypatch,
) -> None:
    from app.db.models import Job
    from app.queue.tasks import study as study_tasks
    from app.services.study.study_transformation_service import StudyTransformationService

    dispatch = MagicMock(return_value=SimpleNamespace(id="study-task-test"))
    monkeypatch.setattr(study_tasks.process_study_transformation, "apply_async", dispatch)
    service = StudyTransformationService(db_session)
    run, _created = await service.create_run(
        workspace_id=workspace_id,
        user_id=user_id,
        config={
            "artifact_type": "summary",
            "title": "Committed summary",
            "instruction": "Summarize",
            "source_text": "durable source",
            "origin": "chat",
        },
        idempotency_key=f"test-dispatch-{uuid4()}",
    )

    assert await service.dispatch_pending(run_ids=[run.id]) == 1
    await db_session.refresh(run)
    assert run.celery_task_id == "study-task-test"
    assert (run.runtime_metadata_json or {})["dispatch"]["status"] == "published"
    dispatch.assert_called_once_with(args=[str(run.id)], queue="study")

    await db_session.delete(await db_session.get(Job, run.id))
    await db_session.commit()


@pytest.mark.asyncio
async def test_study_outbox_broker_failure_remains_pending_for_retry(
    db_session,
    workspace_id,
    user_id,
    monkeypatch,
) -> None:
    from app.db.models import Job, JobStatus
    from app.queue.tasks import study as study_tasks
    from app.services.study.study_transformation_service import StudyTransformationService

    dispatch = MagicMock(side_effect=RuntimeError("broker unavailable"))
    monkeypatch.setattr(study_tasks.process_study_transformation, "apply_async", dispatch)
    service = StudyTransformationService(db_session)
    run, _created = await service.create_run(
        workspace_id=workspace_id,
        user_id=user_id,
        config={
            "artifact_type": "summary",
            "title": "Pending summary",
            "instruction": "Summarize",
            "source_text": "durable source",
            "origin": "chat",
        },
        idempotency_key=f"test-dispatch-failure-{uuid4()}",
    )

    assert await service.dispatch_pending(run_ids=[run.id]) == 0
    await db_session.refresh(run)
    dispatch_state = (run.runtime_metadata_json or {})["dispatch"]
    assert run.status == JobStatus.QUEUED
    assert run.celery_task_id is None
    assert dispatch_state["status"] == "pending"
    assert dispatch_state["attempts"] == 1
    assert dispatch_state["last_error"] == "broker unavailable"
    assert dispatch_state["available_at"]

    await db_session.delete(await db_session.get(Job, run.id))
    await db_session.commit()


@pytest.mark.asyncio
async def test_study_retry_reenters_durable_queued_dispatch_state(
    db_session,
    workspace_id,
    user_id,
    monkeypatch,
) -> None:
    from app.db.models import Job, JobStatus, JobType
    from app.queue.tasks import study as study_tasks
    from app.services.study.study_transformation_service import StudyTransformationService

    dispatch = MagicMock(return_value=SimpleNamespace(id="study-retry-task"))
    monkeypatch.setattr(study_tasks.process_study_transformation, "apply_async", dispatch)
    run = Job(
        workspace_id=workspace_id,
        created_by=user_id,
        type=JobType.TRANSFORMATION,
        status=JobStatus.ERROR,
        step="failed",
        attempt=1,
        max_attempts=2,
        celery_task_id="old-task",
        config_json={"artifact_type": "summary"},
        runtime_metadata_json={"dispatch": {"status": "published"}},
    )
    db_session.add(run)
    await db_session.commit()
    try:
        retried = await StudyTransformationService(db_session).retry(run)
        assert retried.status == JobStatus.QUEUED
        assert retried.step == "retry_queued"
        assert retried.celery_task_id == "study-retry-task"
        dispatch.assert_called_once_with(args=[str(run.id)], queue="study")
    finally:
        await db_session.delete(run)
        await db_session.commit()


@pytest.mark.asyncio
async def test_provider_usage_survives_asyncio_wait_for_context_boundary() -> None:
    import asyncio

    from app.services.agentic.token_usage import (
        generation_usage,
        prepare_generation_usage,
    )
    from app.services.infrastructure.ai_providers.manager import record_generation_usage

    async def provider_call() -> str:
        record_generation_usage(input_tokens=123, output_tokens=45)
        return "provider output"

    prepare_generation_usage()
    output = await asyncio.wait_for(provider_call(), timeout=1)
    assert generation_usage(estimated_input_tokens=999, output=output) == (
        123,
        45,
        "provider",
    )


@pytest.mark.asyncio
async def test_google_callback_exchanges_one_time_code_without_tokens_in_url(monkeypatch) -> None:
    import hashlib
    from fastapi import HTTPException, Response
    from starlette.requests import Request

    from app.api.v1 import auth

    token_pair = SimpleNamespace(
        access_token="secret-access-token",
        refresh_token="secret-refresh-token",
        token_type="bearer",
        expires_in=3600,
    )
    user = SimpleNamespace(
        id=uuid4(),
        email="oauth@example.test",
        full_name="OAuth Tester",
        google_id="google-test",
        avatar_url=None,
        role_global="USER",
        is_active=True,
        email_verified_at=None,
        created_by=None,
        created_at=datetime.now(timezone.utc),
        last_login_at=None,
    )
    google_token = SimpleNamespace(
        google_id="google-test",
        email=user.email,
        name=user.full_name,
        picture=None,
        refresh_token=None,
        email_verified=True,
    )
    browser_nonce = "browser-session-secret-" + "x" * 32
    browser_nonce_hash = hashlib.sha256(browser_nonce.encode()).hexdigest()
    exchange_store: dict[str, dict] = {}

    async def store_code(code: str, payload: dict) -> None:
        exchange_store[code] = payload

    async def consume_code(code: str) -> dict | None:
        return exchange_store.pop(code, None)

    monkeypatch.setattr(
        auth, "_consume_google_auth_state", AsyncMock(return_value={
            "redirect_uri": "http://test/callback", "browser_nonce_hash": browser_nonce_hash,
        })
    )
    monkeypatch.setattr(auth.GoogleOAuth, "exchange_code", AsyncMock(return_value=google_token))
    monkeypatch.setattr(
        auth,
        "AuthService",
        lambda _db: SimpleNamespace(login_with_google=AsyncMock(return_value=(user, token_pair))),
    )
    monkeypatch.setattr(auth, "_store_google_exchange", store_code)
    monkeypatch.setattr(auth, "_consume_google_exchange", consume_code)

    request = Request({
        "type": "http",
        "scheme": "http",
        "server": ("test", 80),
        "path": "/api/v1/auth/google/callback",
        "headers": [],
        "client": ("127.0.0.1", 1),
    })
    redirect = await auth.google_callback(
        request,
        code="google-code",
        state="valid-state",
        error=None,
        error_description=None,
        db=SimpleNamespace(commit=AsyncMock()),
    )
    location = redirect.headers["location"]
    query = parse_qs(urlparse(location).query)
    assert "access_token" not in query
    assert "refresh_token" not in query
    assert "secret-" not in location
    one_time_code = query["code"][0]
    assert exchange_store[one_time_code]["browser_nonce_hash"] == browser_nonce_hash

    mismatched_code = "wrong-browser-" + "x" * 32
    exchange_store[mismatched_code] = dict(exchange_store[one_time_code])
    with pytest.raises(HTTPException) as wrong_browser:
        await auth.exchange_google_login(
            auth.OAuthExchangeRequest(code=mismatched_code, browser_nonce="y" * 32), Response()
        )
    assert wrong_browser.value.status_code == 400

    response = Response()
    result = await auth.exchange_google_login(
        auth.OAuthExchangeRequest(code=one_time_code, browser_nonce=browser_nonce), response
    )
    assert result["access_token"] == "secret-access-token"
    assert "refresh_token=secret-refresh-token" in response.headers["set-cookie"]
    with pytest.raises(HTTPException) as replay:
        await auth.exchange_google_login(
            auth.OAuthExchangeRequest(code=one_time_code, browser_nonce=browser_nonce), Response()
        )
    assert replay.value.status_code == 400

    matching_legacy = SimpleNamespace(email=user.email.upper(), owner_id=None)
    unrelated_legacy = SimpleNamespace(email="someone-else@example.test", owner_id=None)
    manager = SimpleNamespace(
        list_accounts=MagicMock(return_value=[matching_legacy, unrelated_legacy]),
        add_account_from_google_token=AsyncMock(),
        _save_account=AsyncMock(),
    )
    monkeypatch.setattr(auth, "get_cloudcode_manager", lambda: manager)
    google_token.refresh_token = "cloudcode-refresh-token"
    await auth.google_callback(
        request, code="another-google-code", state="another-valid-state",
        error=None, error_description=None, db=SimpleNamespace(commit=AsyncMock()),
    )
    assert matching_legacy.owner_id is None
    assert unrelated_legacy.owner_id is None
    manager._save_account.assert_not_awaited()
    manager.add_account_from_google_token.assert_awaited_once_with(
        token=google_token, name=google_token.name,
        owner_id=str(user.id), actor_google_id=user.google_id,
    )


@pytest.mark.asyncio
async def test_google_login_stores_tab_nonce_without_forcing_repeat_consent(monkeypatch) -> None:
    from starlette.requests import Request
    from app.api.v1 import auth

    stored = AsyncMock()
    monkeypatch.setattr(auth, "_store_google_auth_state", stored)
    monkeypatch.setattr(auth.GoogleOAuth, "is_configured", staticmethod(lambda: True))
    request = Request({
        "type": "http", "scheme": "http", "server": ("127.0.0.1", 8000),
        "path": "/api/v1/auth/google/login", "headers": [],
        "client": ("127.0.0.1", 1),
    })
    redirect = await auth.google_login(request, browser_nonce_hash="a" * 64)
    query = parse_qs(urlparse(redirect.headers["location"]).query)
    assert "prompt" not in query
    assert stored.await_args.args[0] == query["state"][0]
    assert stored.await_args.args[2] == "a" * 64


@pytest.mark.asyncio
async def test_google_login_rejects_missing_oauth_client_before_creating_state(monkeypatch) -> None:
    from starlette.requests import Request
    from app.api.v1 import auth

    stored = AsyncMock()
    monkeypatch.setattr(auth, "_store_google_auth_state", stored)
    monkeypatch.setattr(auth.GoogleOAuth, "is_configured", staticmethod(lambda: False))
    request = Request({
        "type": "http", "scheme": "http", "server": ("127.0.0.1", 8000),
        "path": "/api/v1/auth/google/login", "headers": [],
        "client": ("127.0.0.1", 1),
    })

    redirect = await auth.google_login(request, browser_nonce_hash="a" * 64)

    assert redirect.headers["location"].endswith("/login?google_error=google_not_configured")
    stored.assert_not_awaited()


def test_google_oauth_configuration_requires_client_id_and_secret(monkeypatch) -> None:
    from app.services.infrastructure.ai_providers import cloudcode_provider_service as provider

    monkeypatch.setattr(provider, "GOOGLE_CLIENT_ID", None)
    monkeypatch.setattr(provider, "GOOGLE_CLIENT_SECRET", None)
    assert not provider.GoogleOAuth.is_configured()

    monkeypatch.setattr(provider, "GOOGLE_CLIENT_ID", "example.apps.googleusercontent.com")
    assert not provider.GoogleOAuth.is_configured()

    monkeypatch.setattr(provider, "GOOGLE_CLIENT_SECRET", "test-secret")
    assert provider.GoogleOAuth.is_configured()

    monkeypatch.setattr(provider, "GOOGLE_CLIENT_ID", "invalid-client-id")
    assert not provider.GoogleOAuth.is_configured()


@pytest.mark.asyncio
async def test_cloudcode_oauth_rejects_missing_google_client(monkeypatch) -> None:
    from fastapi import HTTPException
    from app.api.v1 import cloudcode

    monkeypatch.setattr(cloudcode.GoogleOAuth, "is_configured", staticmethod(lambda: False))
    user = SimpleNamespace(id=uuid4())

    with pytest.raises(HTTPException) as start_error:
        await cloudcode.start_oauth(SimpleNamespace(base_url="http://127.0.0.1:8000/"), user)
    assert start_error.value.status_code == 503

    with pytest.raises(HTTPException) as url_error:
        await cloudcode.get_oauth_url("http://127.0.0.1:8000/callback", user)
    assert url_error.value.status_code == 503


@pytest.mark.asyncio
async def test_google_login_requires_verified_identity_and_rejects_conflicting_link() -> None:
    from app.services.auth.auth_service import AuthService, InvalidCredentialsError

    session = SimpleNamespace(execute=AsyncMock())
    service = AuthService(session)
    with pytest.raises(InvalidCredentialsError):
        await service.login_with_google({
            "id": "google-id", "email": "user@example.test", "email_verified": False,
        })
    with pytest.raises(InvalidCredentialsError):
        await service.login_with_google({
            "email": "user@example.test", "email_verified": True,
        })
    session.execute.assert_not_awaited()

    linked_elsewhere = SimpleNamespace(is_active=True, google_id="different-google-id")
    session.execute.side_effect = [
        SimpleNamespace(scalar_one_or_none=lambda: None),
        SimpleNamespace(scalar_one_or_none=lambda: linked_elsewhere),
    ]
    with pytest.raises(InvalidCredentialsError):
        await service.login_with_google({
            "id": "google-id", "email": "user@example.test", "email_verified": True,
        })


@pytest.mark.asyncio
async def test_google_cloudcode_link_cannot_replace_another_owners_token() -> None:
    from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
        CloudCodeProviderManager, GoogleToken,
    )

    manager = CloudCodeProviderManager.__new__(CloudCodeProviderManager)
    old_token = object()
    existing = SimpleNamespace(
        id="existing", email="user@example.test", owner_id="other-user", token=old_token,
    )
    manager._accounts = {"existing": existing}
    manager._refresh_local_accounts_from_disk = MagicMock()
    manager._client = SimpleNamespace(fetch_project_id=AsyncMock())
    token = GoogleToken(
        access_token="new-access", refresh_token="new-refresh",
        expires_in=3600, expiry_timestamp=0, email="USER@example.test",
    )
    with pytest.raises(PermissionError):
        await manager.add_account_from_google_token(token, owner_id="new-user")
    assert existing.token is old_token
    manager._client.fetch_project_id.assert_not_awaited()


def test_retired_cloudcode_model_does_not_disable_other_models() -> None:
    from app.models.enums import ProviderName
    from app.services.infrastructure.ai_providers.manager import AIProviderManager

    status = SimpleNamespace(available=True, error_message=None, last_check=None)
    manager = AIProviderManager.__new__(AIProviderManager)
    manager.provider_statuses = {ProviderName.CLOUDCODE: status}

    manager._mark_provider_error(
        ProviderName.CLOUDCODE,
        "Cloud Code error: MODEL_UNAVAILABLE: upstream retired the selected model",
    )

    assert status.available is True
    assert "MODEL_UNAVAILABLE" in status.error_message


@pytest.mark.asyncio
async def test_successful_staged_edit_replaces_branch_only_at_done(
    db_session,
    conversation_id,
    user_id,
    monkeypatch,
) -> None:
    from starlette.requests import Request

    from app.api.v1 import chat
    from app.db.models import Message, MessageRole, User
    from app.queue.tasks import memori_tasks
    from app.services.conversation.chat_pipeline import (
        ChatPipeline,
        StreamEvent,
        StreamEventType,
    )
    from app.services.conversation.conversation_service import ConversationService

    service = ConversationService(db_session)
    target = await service.add_user_message(
        conversation_id,
        "original question",
        created_by=user_id,
    )
    old_answer = await service.add_assistant_message(
        conversation_id=conversation_id,
        content="original answer",
        provider="test",
        model="test",
    )
    target_id = target.id
    old_answer_id = old_answer.id
    user = await db_session.get(User, user_id)
    assert user is not None
    generated_id = uuid4()

    async def allow(*_args, **_kwargs):
        return True, "ok"

    async def provider_scope(*_args, **_kwargs):
        return frozenset()

    async def release(*_args, **_kwargs):
        return None

    async def successful_stream(self, **_kwargs):
        self._current_request_metadata = {
            "request_source": "edit_reprocess",
            "mode": "hybrid",
            "edit_target_message_id": str(target_id),
        }
        self.session.add(Message(
            id=generated_id,
            conversation_id=conversation_id,
            role=MessageRole.ASSISTANT,
            content="new answer",
            provider="test",
            model="test",
            created_by=user_id,
        ))
        await self.session.commit()
        yield StreamEvent(
            type=StreamEventType.SAVED,
            data={"message_id": str(generated_id)},
        )
        yield StreamEvent(type=StreamEventType.DONE, data={})

    monkeypatch.setattr(chat, "check_workspace_access", allow)
    monkeypatch.setattr(chat, "_check_rate_limit", allow)
    monkeypatch.setattr(chat, "_get_cloudcode_account_scope", provider_scope)
    monkeypatch.setattr(chat, "_release_stream", release)
    monkeypatch.setattr(ChatPipeline, "stream_response", successful_stream)
    monkeypatch.setattr(memori_tasks.create_rolling_summary_task, "delay", MagicMock())
    monkeypatch.setattr(memori_tasks.auto_title_conversation_task, "delay", MagicMock())
    monkeypatch.setattr(memori_tasks.extract_memori_facts_task, "delay", MagicMock())

    response = await chat.edit_message_and_reprocess(
        conversation_id=conversation_id,
        message_id=target_id,
        data=MessageCreate(content="edited question"),
        request=Request({"type": "http", "client": ("127.0.0.1", 1234)}),
        db=db_session,
        current_user=user,
    )
    async for _chunk in response.body_iterator:
        pass

    db_session.expire_all()
    edited_target = await db_session.get(Message, target_id)
    removed_answer = await db_session.get(Message, old_answer_id)
    new_answer = await db_session.get(Message, generated_id)
    assert edited_target is not None
    assert edited_target.content == "edited question"
    assert edited_target.message_metadata["request_source"] == "edit_reprocess"
    assert edited_target.message_metadata["mode"] == "hybrid"
    assert removed_answer is None
    assert new_answer is not None
    assert new_answer.content == "new answer"


@pytest.mark.asyncio
async def test_cloudcode_account_list_serializes_visible_accounts(monkeypatch) -> None:
    """Regression: list_accounts must not reference a stale loop variable."""
    from types import SimpleNamespace

    from app.api.v1 import cloudcode

    user_id = uuid4()
    user = SimpleNamespace(
        id=user_id,
        email="owner@example.com",
        role_global="ADMIN",
    )
    account = SimpleNamespace(
        id="account-1",
        email="owner@example.com",
        name="Primary",
        owner_id=str(user_id),
        is_available=True,
        total_requests=3,
        total_failures=0,
        last_used=None,
        is_default=True,
        quotas={},
    )
    manager = MagicMock()
    manager.list_accounts.return_value = [account]
    monkeypatch.setattr(cloudcode, "get_cloudcode_manager", lambda: manager)

    result = await cloudcode.list_accounts(user=user, db=AsyncMock())

    assert len(result) == 1
    assert result[0].id == "account-1"
    assert result[0].isOwn is True
    manager._save_account.assert_not_called()


@pytest.mark.asyncio
async def test_background_ai_scope_sets_and_resets_user_providers(monkeypatch) -> None:
    from types import SimpleNamespace

    from app.services.infrastructure.ai_providers import cloudcode_provider_service
    from app.services.infrastructure.ai_providers import user_scope
    from app.services.infrastructure.ai_providers.manager import current_user_id
    from app.services.study.study_ai_scope import study_user_ai_scope

    user = SimpleNamespace(id=uuid4(), email="scope@example.com", role_global="USER")
    account = SimpleNamespace(id="scoped-account")
    manager = MagicMock()
    manager.list_accounts.return_value = [account]
    monkeypatch.setattr(
        user_scope,
        "get_cloudcode_manager",
        lambda: manager,
    )
    monkeypatch.setattr(
        user_scope,
        "visible_cloudcode_accounts",
        AsyncMock(return_value=([account], {str(user.id)}, {user.email})),
    )

    previous_user = current_user_id.get()
    previous_accounts = cloudcode_provider_service.current_cloudcode_account_ids.get()
    async with study_user_ai_scope(AsyncMock(), user):
        assert current_user_id.get() == str(user.id)
        assert cloudcode_provider_service.current_cloudcode_account_ids.get() == frozenset(
            {"scoped-account"}
        )

    assert current_user_id.get() == previous_user
    assert cloudcode_provider_service.current_cloudcode_account_ids.get() == previous_accounts


@pytest.mark.parametrize("field", ["rag_only", "llm_only"])
@pytest.mark.parametrize("value", [True, False])
def test_chat_requests_reject_removed_mode_flags(field, value) -> None:
    with pytest.raises(ValidationError):
        ChatStreamRequest(
            question="test",
            workspace_id=uuid4(),
            conversation_id=uuid4(),
            **{field: value},
        )
    with pytest.raises(ValidationError):
        MessageCreate(content="test", **{field: value})


def test_cloudcode_sensitive_routes_require_authentication() -> None:
    from app.api.deps import get_current_user
    from app.api.v1.cloudcode import router

    protected = {
        "/cloudcode/accounts/refresh-token",
        "/cloudcode/statistics",
        "/cloudcode/generate",
        "/cloudcode/models",
        "/cloudcode/reload",
    }
    routes = {route.path: route for route in router.routes if route.path in protected}

    assert routes.keys() == protected
    for route in routes.values():
        assert get_current_user in {dependency.call for dependency in route.dependant.dependencies}


@pytest.mark.asyncio
async def test_memori_mutations_are_scoped_to_entity_and_workspace(
    db_session,
    workspace_id,
) -> None:
    from app.db.models import MemoriEntityAttribute, MemoriEntityPreference
    from app.services.memori.manager_service import MemoriManager
    from app.services.memori.models import MemoriConfig

    owner_id = str(uuid4())
    attacker_id = str(uuid4())
    owner = MemoriManager(
        db_session,
        MemoriConfig(entity_id=owner_id, workspace_id=workspace_id),
    )
    attacker = MemoriManager(
        db_session,
        MemoriConfig(entity_id=attacker_id, workspace_id=workspace_id),
    )
    preference_id = await owner.add_preference(owner_id, "response", "style", "short")
    attribute_id = await owner.add_attribute(owner_id, "profile", "role", "student")

    assert not await attacker.update_preference(preference_id, "stolen", 10)
    assert not await attacker.delete_preference(preference_id)
    assert not await attacker.update_attribute(attribute_id, "stolen", 10)
    assert not await attacker.delete_attribute(attribute_id)

    preference = await db_session.scalar(
        select(MemoriEntityPreference).where(MemoriEntityPreference.id == preference_id)
    )
    attribute = await db_session.scalar(
        select(MemoriEntityAttribute).where(MemoriEntityAttribute.id == attribute_id)
    )
    assert preference.preference_value == "short"
    assert attribute.attribute_value == "student"


@pytest.mark.asyncio
async def test_conversation_history_returns_latest_window_in_chronological_order(
    db_session,
    conversation_id,
) -> None:
    from app.db.models import Message, MessageRole
    from app.services.conversation.conversation_service import ConversationService

    started = utc_now() - timedelta(minutes=5)
    messages = [
        Message(
            conversation_id=conversation_id,
            role=MessageRole.USER if index % 2 == 0 else MessageRole.ASSISTANT,
            content=f"turn-{index}",
            created_at=started + timedelta(seconds=index),
        )
        for index in range(4)
    ]
    db_session.add_all(messages)
    await db_session.flush()

    latest = await ConversationService(db_session).get_messages(
        conversation_id,
        limit=2,
        include_citations=False,
    )
    assert [message.content for message in latest] == ["turn-2", "turn-3"]


@pytest.mark.asyncio
async def test_provider_stream_does_not_fallback_after_partial_output() -> None:
    from app.services.infrastructure.ai_providers.manager import AIProviderManager

    class BrokenProvider:
        model = "first-model"

        async def stream_chat_completion(self, *args, **kwargs):
            yield "partial"
            raise RuntimeError("connection reset")

    class BackupProvider:
        model = "second-model"

        async def stream_chat_completion(self, *args, **kwargs):
            yield "must-not-be-emitted"

    manager = AIProviderManager.__new__(AIProviderManager)
    manager.cached_provider = None
    manager._periodic_health_check = AsyncMock()
    manager._get_available_providers = MagicMock(
        return_value=[ProviderName.GEMINI, ProviderName.GROQ]
    )
    providers = {
        ProviderName.GEMINI: BrokenProvider(),
        ProviderName.GROQ: BackupProvider(),
    }
    manager._get_provider_for_request = MagicMock(
        side_effect=lambda name, user_id=None: (providers[name], False)
    )
    manager._mark_provider_error = MagicMock()

    chunks = []
    with pytest.raises(ProviderException, match="interrupted"):
        async for chunk in manager.stream_chat_completion([{"role": "user", "content": "hi"}]):
            chunks.append(chunk)

    assert chunks == ["partial"]
    assert manager._get_provider_for_request.call_count == 1


@pytest.mark.asyncio
async def test_redis_rate_counter_does_not_grow_after_limit(redis_client) -> None:
    from app.api.v1.chat import _RATE_INCREMENT_SCRIPT

    key = f"test:chat-rate:{uuid4()}"
    try:
        assert await redis_client.eval(_RATE_INCREMENT_SCRIPT, 1, key, 2, 60) == 1
        assert await redis_client.eval(_RATE_INCREMENT_SCRIPT, 1, key, 2, 60) == 1
        assert await redis_client.eval(_RATE_INCREMENT_SCRIPT, 1, key, 2, 60) == 0
        assert int(await redis_client.get(key)) == 2
    finally:
        await redis_client.delete(key)


@pytest.mark.asyncio
async def test_provider_health_uses_caller_cloudcode_scope(monkeypatch) -> None:
    from app.api.v1.health import get_provider_health_info
    from app.services.infrastructure.ai_providers import cloudcode_provider_service
    from app.services.infrastructure.ai_providers import manager as provider_manager_module

    fake_cloudcode = MagicMock()
    fake_cloudcode.get_statistics.return_value = {
        "total_accounts": 0,
        "available_accounts": 0,
        "total_requests": 0,
        "total_failures": 0,
    }
    monkeypatch.setattr(
        cloudcode_provider_service,
        "get_cloudcode_manager",
        lambda: fake_cloudcode,
    )
    monkeypatch.setattr(
        provider_manager_module.manager,
        "get_provider_status",
        AsyncMock(return_value={}),
    )

    providers = await get_provider_health_info([])

    fake_cloudcode.get_statistics.assert_called_once_with(accounts=[])
    cloudcode = next(provider for provider in providers if provider.name == "cloudcode")
    assert not cloudcode.available


def test_user_api_key_store_preserves_other_users_and_encrypts_secrets(
    tmp_path,
    monkeypatch,
) -> None:
    from app.services.auth import user_api_key_store as store
    from app.services.auth import credential_crypto

    data_file = tmp_path / "api_keys.json"
    monkeypatch.setattr(store, "_api_keys_file", data_file)
    monkeypatch.setattr(store, "_api_keys_lock_file", tmp_path / "api_keys.lock")
    monkeypatch.setattr(store, "_user_api_keys", {})
    monkeypatch.setattr(store, "_api_keys_mtime_ns", 0)
    monkeypatch.setattr(credential_crypto.settings, "credential_encryption_key", "test-credential-key")

    store.save_user_api_key("user-a", "gemini", "secret-a")
    store.save_user_api_key("user-b", "groq", "secret-b")
    store.set_user_api_key_validity("user-a", "gemini", True)
    store.set_user_api_key_validity("user-b", "groq", True)

    raw = data_file.read_text(encoding="utf-8")
    assert "secret-a" not in raw
    assert "secret-b" not in raw

    monkeypatch.setattr(store, "_user_api_keys", {})
    monkeypatch.setattr(store, "_api_keys_mtime_ns", -1)
    assert store.get_user_api_key("user-a", "gemini") == "secret-a"
    assert store.get_user_api_key("user-b", "groq") == "secret-b"


def test_credential_key_rotation_reads_retired_key_and_reencrypts(tmp_path, monkeypatch) -> None:
    from app.services.auth import credential_crypto

    monkeypatch.setattr(credential_crypto.settings, "STORAGE_DIR", tmp_path)
    monkeypatch.setattr(credential_crypto.settings, "credential_encryption_key", "old-key")
    monkeypatch.setattr(credential_crypto.settings, "credential_encryption_previous_keys", "")
    encrypted_with_old_key = credential_crypto.encrypt_secret("secret-value")

    monkeypatch.setattr(credential_crypto.settings, "credential_encryption_key", "new-key")
    monkeypatch.setattr(
        credential_crypto.settings,
        "credential_encryption_previous_keys",
        "old-key",
    )

    assert credential_crypto.decrypt_secret(encrypted_with_old_key) == "secret-value"
    assert credential_crypto.needs_rotation(encrypted_with_old_key)
    rotated = credential_crypto.encrypt_secret(encrypted_with_old_key)
    assert rotated.startswith(credential_crypto.CURRENT_PREFIX)
    assert credential_crypto.decrypt_secret(rotated) == "secret-value"
    assert not credential_crypto.needs_rotation(rotated)


def test_unreadable_user_api_key_is_quarantined_instead_of_breaking_catalog(
    tmp_path,
    monkeypatch,
) -> None:
    from app.services.auth import credential_crypto
    from app.services.auth import user_api_key_store as store

    data_file = tmp_path / "api_keys.json"
    data_file.write_text(
        '{"user-a":{"gemini":{"api_key":"enc:v2:invalid","is_valid":true}}}',
        encoding="utf-8",
    )
    monkeypatch.setattr(store, "_api_keys_file", data_file)
    monkeypatch.setattr(store, "_api_keys_lock_file", tmp_path / "api_keys.lock")
    monkeypatch.setattr(store, "_user_api_keys", {})
    monkeypatch.setattr(store, "_api_keys_mtime_ns", -1)
    monkeypatch.setattr(credential_crypto.settings, "STORAGE_DIR", tmp_path)
    monkeypatch.setattr(credential_crypto.settings, "credential_encryption_key", "current-key")
    monkeypatch.setattr(credential_crypto.settings, "credential_encryption_previous_keys", "")

    assert store.get_user_api_key("user-a", "gemini", require_valid=False) is None
    metadata = store.list_user_api_key_metadata("user-a")["gemini"]
    assert metadata["is_valid"] is False
    assert metadata["credential_error"]
