import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest
from fastapi import FastAPI, HTTPException, Request
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.api.v1 import documents as document_api
from app.api.v1 import workspaces as workspace_api
from app.core.config import settings
from app.middleware.error_handler import setup_error_handlers
from app.services.documents.document_service import (
    DocumentService,
    DocumentServiceError,
    InvalidFileError,
)
from app.utils.validation import ALLOWED_EXTENSIONS, validate_file, validate_file_type


VIDEO_EXTENSIONS = {
    "mp4", "webm", "mov", "mkv", "avi", "mpeg", "mpg", "3gp", "3g2"
}


@pytest.mark.asyncio
async def test_unsupported_upload_error_keeps_structured_json_details():
    app = FastAPI()
    setup_error_handlers(app)
    handler = app.exception_handlers[StarletteHTTPException]
    request = Request({"type": "http", "method": "POST", "path": "/upload", "headers": []})

    response = await handler(
        request,
        HTTPException(
            status_code=415,
            detail={
                "message": "File type 'mp4' is not supported",
                "supported_formats": ["pdf", "mp3"],
            },
        ),
    )
    payload = json.loads(response.body)

    assert payload["error"]["code"] == "UNSUPPORTED_MEDIA_TYPE"
    assert payload["error"]["message"] == "File type 'mp4' is not supported"
    assert payload["error"]["details"]["supported_formats"] == ["pdf", "mp3"]


@pytest.mark.asyncio
async def test_server_errors_never_expose_internal_exception_details():
    app = FastAPI()
    setup_error_handlers(app)
    handler = app.exception_handlers[StarletteHTTPException]
    request = Request({"type": "http", "method": "GET", "path": "/internal", "headers": []})

    response = await handler(
        request,
        HTTPException(
            status_code=500,
            detail="database password leaked from /private/path",
        ),
    )
    payload = json.loads(response.body)

    assert payload["error"]["code"] == "INTERNAL_ERROR"
    assert payload["error"]["message"] == "An unexpected error occurred"
    assert "password" not in response.body.decode("utf-8")


def test_video_upload_extensions_are_rejected_but_audio_remains_supported():
    assert VIDEO_EXTENSIONS.isdisjoint(settings.ALLOWED_EXTENSIONS)
    assert VIDEO_EXTENSIONS.isdisjoint(ALLOWED_EXTENSIONS)
    assert validate_file_type("lecture.mp4")[0] is False
    assert validate_file_type("lecture.webm")[0] is False
    assert validate_file_type("lecture.mp3")[0] is True


def test_video_mime_is_rejected_even_with_an_audio_extension():
    valid, error = validate_file(
        "renamed-video.mp3",
        1024,
        mime_type="video/mp4",
    )

    assert valid is False
    assert error == "Video uploads are not supported"


@pytest.mark.asyncio
async def test_existing_video_document_is_read_only_for_reindex():
    session = MagicMock()
    latest = SimpleNamespace(mime_type="video/mp4")
    query_result = MagicMock()
    query_result.scalar_one_or_none.return_value = latest
    session.execute = AsyncMock(return_value=query_result)

    service = DocumentService(session, storage=MagicMock())
    service.get = AsyncMock(
        return_value=SimpleNamespace(
            id=uuid4(),
            workspace_id=uuid4(),
            doc_type="video",
        )
    )
    service.workspace_service = SimpleNamespace(
        check_permission=AsyncMock(return_value=True)
    )

    with pytest.raises(DocumentServiceError, match="read-only"):
        await service.reindex(uuid4(), uuid4())

    session.add.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("endpoint", "kwargs"),
    [
        (
            document_api.upload_document,
            {
                "workspace_id": "default",
                "file": SimpleNamespace(filename="lecture.mp4"),
            },
        ),
        (
            workspace_api.upload_document_to_workspace,
            {
                "workspace_id": uuid4(),
                "file": SimpleNamespace(filename="lecture.mp4"),
            },
        ),
    ],
)
async def test_multipart_video_upload_endpoints_return_415(
    monkeypatch,
    endpoint,
    kwargs,
):
    async def reject_video(*args, **call_kwargs):
        raise InvalidFileError("File type 'mp4' is not supported")

    monkeypatch.setattr(DocumentService, "upload", reject_video)
    monkeypatch.setattr(
        document_api,
        "resolve_workspace_id",
        AsyncMock(return_value=uuid4()),
    )

    with pytest.raises(HTTPException) as error:
        await endpoint(
            **kwargs,
            current_user=SimpleNamespace(id=uuid4()),
            db=MagicMock(),
        )

    assert error.value.status_code == 415
    assert "mp4" not in error.value.detail["supported_formats"]


@pytest.mark.asyncio
async def test_presigned_video_upload_endpoint_returns_415(monkeypatch):
    async def reject_video(*args, **kwargs):
        raise InvalidFileError("Video uploads are not supported")

    monkeypatch.setattr(DocumentService, "create_presigned_upload", reject_video)

    with pytest.raises(HTTPException) as error:
        await workspace_api.create_presigned_upload_url(
            workspace_id=uuid4(),
            data=SimpleNamespace(
                filename="renamed-video.mp3",
                size=1024,
                mime_type="video/mp4",
            ),
            current_user=SimpleNamespace(id=uuid4()),
            db=MagicMock(),
        )

    assert error.value.status_code == 415
    assert "Video uploads are not supported" in error.value.detail["message"]


@pytest.mark.asyncio
async def test_presigned_confirm_video_endpoint_returns_415(monkeypatch):
    async def reject_video(*args, **kwargs):
        raise InvalidFileError("File type 'mp4' is not supported")

    monkeypatch.setattr(DocumentService, "confirm_presigned_upload", reject_video)

    with pytest.raises(HTTPException) as error:
        await document_api.confirm_presigned_upload_url(
            document_id=uuid4(),
            current_user=SimpleNamespace(id=uuid4()),
            db=MagicMock(),
        )

    assert error.value.status_code == 415


@pytest.mark.asyncio
async def test_direct_video_url_is_rejected_before_document_creation():
    service = DocumentService(MagicMock(), storage=MagicMock())
    service.workspace_service = SimpleNamespace(
        check_permission=AsyncMock(return_value=True)
    )

    with pytest.raises(InvalidFileError, match="media"):
        await service.upload_from_url(
            workspace_id=uuid4(),
            user_id=uuid4(),
            url="https://cdn.example.test/lecture.mp4",
            source_type="web",
        )
