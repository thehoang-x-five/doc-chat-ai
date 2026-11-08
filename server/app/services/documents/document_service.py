"""
Dịch vụ tài liệu (Document service) để quản lý tài liệu và phiên bản (versioning).
"""
import logging
import asyncio
from typing import List, Optional
from uuid import UUID
from datetime import datetime, timedelta, timezone
import hashlib
import io
import json
import re
from pathlib import Path
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

from fastapi import UploadFile  # noqa: E402
from sqlalchemy import select, delete, func, update  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession  # noqa: E402
from sqlalchemy.exc import IntegrityError  # noqa: E402
from sqlalchemy.orm import selectinload  # noqa: E402

from app.db.models import (  # noqa: E402
    Document, DocumentVersion, Chunk, Job, 
    DocumentStatus, JobType, JobStatus
)
from app.storage.object_store import ObjectStore  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.utils.validation import (  # noqa: E402
    validate_file, validate_file_content, detect_mime_type, get_document_type
)
from app.services.analytics.workspace_service import WorkspaceService, PermissionDeniedError  # noqa: E402
from app.services.documents.malware_scanner import (  # noqa: E402
    MalwareDetectedError,
    MalwareScanError,
    scan_upload,
)


class DocumentServiceError(Exception):
    """Exception cơ sở cho các lỗi của document service."""
    pass


class DocumentNotFoundError(DocumentServiceError):
    """Không tìm thấy tài liệu."""
    pass


class InvalidFileError(DocumentServiceError):
    """Loại tệp hoặc kích thước không hợp lệ."""
    pass


class DuplicateDocumentError(DocumentServiceError):
    """The same file content already exists in the workspace."""

    def __init__(self, document_id: UUID, title: str):
        self.document_id = document_id
        self.title = title
        super().__init__(
            f'Tài liệu có cùng nội dung với "{title}" đã tồn tại trong workspace.'
        )


class DocumentService:
    """
    Dịch vụ tài liệu xử lý tải lên, lập phiên bản và quản lý.
    """
    
    def __init__(self, session: AsyncSession, storage: ObjectStore = None):
        self.session = session
        self.storage = storage or ObjectStore()
        self.workspace_service = WorkspaceService(session)
    
    # =========================================================================
    # UPLOAD
    # =========================================================================
    
    async def upload(
        self,
        workspace_id: UUID,
        user_id: UUID,
        file: UploadFile,
    ) -> Document:
        """
        Tải lên một tệp và tạo bản ghi tài liệu.
        
        Args:
            workspace_id: ID Workspace
            user_id: ID người dùng tải lên
            file: Tệp tải lên
            
        Returns:
            Document đã tạo
        """
        # Kiểm tra quyền
        if not await self.workspace_service.check_permission(
            workspace_id, user_id, "write"
        ):
            raise PermissionDeniedError("Không có quyền upload")
        
        # Lấy kích thước tệp mà không nạp toàn bộ vào RAM
        file.file.seek(0, 2)
        file_size = file.file.tell()
        file.file.seek(0)
        
        # Validate tệp
        is_valid, error = validate_file(
            file.filename,
            file_size,
            max_size=settings.MAX_FILE_SIZE,
            mime_type=file.content_type,
        )
        if not is_valid:
            raise InvalidFileError(error)

        try:
            await asyncio.to_thread(scan_upload, file.file)
        except MalwareDetectedError as exc:
            raise InvalidFileError(str(exc)) from exc
        except MalwareScanError as exc:
            raise DocumentServiceError(
                "Upload security scanner is temporarily unavailable"
            ) from exc

        is_valid, error = validate_file_content(
            file.filename,
            file.file,
            size=file_size,
        )
        if not is_valid:
            raise InvalidFileError(error)

        file.file.seek(0)
        prefix = file.file.read(64 * 1024)
        file.file.seek(0)
        detected_mime = detect_mime_type(file.filename, prefix)
        
        # Tạo tài liệu
        doc_type = get_document_type(file.filename)
        document = Document(
            workspace_id=workspace_id,
            title=file.filename,
            doc_type=doc_type,
            source="upload",
            status=DocumentStatus.NEW,
            created_by=user_id,
        )
        self.session.add(document)
        await self.session.flush()
        
        # Upload lên storage thông qua stream để tiết kiệm RAM
        file_key = ObjectStore.generate_key(
            str(workspace_id),
            str(document.id),
            file.filename,
            prefix="documents",
        )
        self.storage.upload(
            file_key,
            file.file,
            content_type=detected_mime,
        )
        file.file.seek(0) # Reset lại nếu cần dùng sau này
        
        # Tính toán checksum bằng cách đọc từng chunk thay vì load RAM
        sha256_hash = hashlib.sha256()
        for chunk in iter(lambda: file.file.read(4096 * 1024), b""):
            sha256_hash.update(chunk)
        checksum = sha256_hash.hexdigest()
        file.file.seek(0)

        # Kiểm tra trùng lặp (dedup) trong cùng workspace
        existing = await self.session.execute(
            select(DocumentVersion)
            .join(Document, Document.id == DocumentVersion.document_id)
            .where(
                Document.workspace_id == workspace_id,
                Document.status.notin_(["DELETED", "ARCHIVED", "FAILED"]),
                DocumentVersion.checksum_sha256 == checksum,
            )
            .limit(1)
        )
        dup_version = existing.scalar_one_or_none()
        if dup_version:
            dup_doc = await self.session.get(Document, dup_version.document_id)
            dup_title = dup_doc.title if dup_doc else "unknown"
            # Xóa file đã upload lên MinIO
            try:
                self.storage.delete(file_key)
            except Exception:
                pass
            # Xóa document placeholder vừa tạo
            await self.session.delete(document)
            await self.session.flush()
            if dup_doc is None:
                raise DocumentServiceError("Duplicate document no longer exists")
            raise DuplicateDocumentError(dup_doc.id, dup_title)

        # The checksum update, version insert and job insert may all flush the
        # active-document checksum constraint. Keep every flush in this block so
        # a concurrent duplicate is always translated to the public 409 contract.
        try:
            document.content_checksum_sha256 = checksum
            version = DocumentVersion(
                document_id=document.id,
                version=1,
                original_file_key=file_key,
                mime_type=detected_mime,
                size_bytes=file_size,
                checksum_sha256=checksum,
            )
            self.session.add(version)
            await self.session.flush()

            job = Job(
                workspace_id=workspace_id,
                document_version_id=version.id,
                type=JobType.OCR,
                status=JobStatus.QUEUED,
            )
            self.session.add(job)
            await self.session.flush()

            document.status = DocumentStatus.INDEXING
            # Commit before enqueue so workers can read the durable job. The
            # partial unique index closes the application-level dedup race.
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            try:
                self.storage.delete(file_key)
            except Exception:
                pass
            duplicate = await self.session.scalar(
                select(Document).where(
                    Document.workspace_id == workspace_id,
                    Document.content_checksum_sha256 == checksum,
                    Document.status.notin_(["DELETED", "ARCHIVED", "FAILED"]),
                )
            )
            if duplicate is not None:
                raise DuplicateDocumentError(duplicate.id, duplicate.title) from exc
            raise
        await self.session.refresh(document)
        
        # *** Dispatch Celery OCR task ***
        await self._dispatch_ocr(job.id, version.id, document.id)
        
        return document
    
    async def create_presigned_upload(
        self,
        workspace_id: UUID,
        user_id: UUID,
        filename: str,
        size: int,
        mime_type: Optional[str] = None,
    ) -> tuple[Document, str]:
        """Tạo URL presigned cho frontend tải trực tiếp (bỏ qua proxy)."""
        if not await self.workspace_service.check_permission(workspace_id, user_id, "write"):
            raise PermissionDeniedError("Không có quyền upload")
            
        is_valid, error = validate_file(
            filename,
            size,
            max_size=settings.MAX_FILE_SIZE,
            mime_type=mime_type,
        )
        if not is_valid:
            raise InvalidFileError(error)
            
        doc_type = get_document_type(filename)
        document = Document(
            workspace_id=workspace_id,
            title=filename,
            doc_type=doc_type,
            source="upload",
            status=DocumentStatus.UPLOADING,
            created_by=user_id,
        )
        self.session.add(document)
        await self.session.flush()
        
        file_key = ObjectStore.generate_key(
            str(workspace_id), str(document.id), filename, prefix="documents"
        )
        url = self.storage.get_presigned_upload_url(file_key, expires=timedelta(hours=2))
        
        version = DocumentVersion(
            document_id=document.id,
            version=1,
            original_file_key=file_key,
            mime_type=mime_type or detect_mime_type(filename),
            size_bytes=size,
        )
        self.session.add(version)
        await self.session.commit()
        
        return document, url

    async def confirm_presigned_upload(self, document_id: UUID, user_id: UUID) -> Document:
        """Xác nhận frontend đã upload xong vào MinIO và đưa vào hàng đợi."""
        document = await self.get(document_id, user_id)
        if not await self.workspace_service.check_permission(document.workspace_id, user_id, "write"):
            raise PermissionDeniedError("Không có quyền ghi")
            
        if document.status != DocumentStatus.UPLOADING:
            return document
            
        versions = await self.get_versions(document_id, user_id)
        if not versions:
            raise DocumentNotFoundError("No versions found")
        latest_version = versions[0]
        
        if not self.storage.exists(latest_version.original_file_key):
            document.status = DocumentStatus.FAILED
            await self.session.commit()
            raise InvalidFileError("File not found in storage after upload.")
        # The browser uploads directly to object storage, so checksum and actual
        # size can only be verified at confirmation time. Keep this blocking I/O
        # off the async API loop.
        uploaded_bytes = await asyncio.to_thread(
            self.storage.download,
            latest_version.original_file_key,
        )
        actual_size = len(uploaded_bytes)
        is_valid, error = validate_file(
            document.title,
            actual_size,
            max_size=settings.MAX_FILE_SIZE,
            mime_type=latest_version.mime_type,
        )
        if not is_valid:
            document.status = DocumentStatus.FAILED
            document.processing_step = error
            try:
                await asyncio.to_thread(
                    self.storage.delete,
                    latest_version.original_file_key,
                )
            except Exception as cleanup_error:
                logger.warning(
                    "Could not remove rejected presigned object %s: %s",
                    latest_version.original_file_key,
                    cleanup_error,
                )
            await self.session.commit()
            raise InvalidFileError(error)
        uploaded_stream = io.BytesIO(uploaded_bytes)
        is_valid, error = validate_file_content(
            document.title,
            uploaded_stream,
            size=actual_size,
        )
        if not is_valid:
            document.status = DocumentStatus.FAILED
            document.processing_step = error
            try:
                await asyncio.to_thread(
                    self.storage.delete,
                    latest_version.original_file_key,
                )
            except Exception as cleanup_error:
                logger.warning("Could not remove unsafe uploaded object: %s", cleanup_error)
            await self.session.commit()
            raise InvalidFileError(error)
        try:
            await asyncio.to_thread(scan_upload, uploaded_stream)
        except MalwareDetectedError as exc:
            document.status = DocumentStatus.FAILED
            document.processing_step = str(exc)
            try:
                await asyncio.to_thread(
                    self.storage.delete,
                    latest_version.original_file_key,
                )
            except Exception as cleanup_error:
                logger.warning("Could not remove infected uploaded object: %s", cleanup_error)
            await self.session.commit()
            raise InvalidFileError(str(exc)) from exc
        except MalwareScanError as exc:
            raise DocumentServiceError(
                "Upload security scanner is temporarily unavailable"
            ) from exc
        latest_version.mime_type = detect_mime_type(
            document.title, uploaded_bytes[:64 * 1024]
        )
        if latest_version.size_bytes is not None and actual_size != latest_version.size_bytes:
            document.status = DocumentStatus.FAILED
            document.processing_step = "Uploaded file size does not match the request"
            await self.session.commit()
            raise InvalidFileError(
                f"Uploaded file is incomplete ({actual_size}/{latest_version.size_bytes} bytes)."
            )

        checksum = hashlib.sha256(uploaded_bytes).hexdigest()
        latest_version.checksum_sha256 = checksum
        document.content_checksum_sha256 = checksum

        existing = await self.session.execute(
            select(DocumentVersion)
            .join(Document, Document.id == DocumentVersion.document_id)
            .where(
                Document.workspace_id == document.workspace_id,
                Document.id != document.id,
                Document.status.notin_(["DELETED", "ARCHIVED", "FAILED"]),
                DocumentVersion.checksum_sha256 == checksum,
            )
            .order_by(DocumentVersion.created_at.desc())
            .limit(1)
        )
        duplicate_version = existing.scalar_one_or_none()
        if duplicate_version:
            duplicate_document = await self.session.get(
                Document,
                duplicate_version.document_id,
            )
            await asyncio.to_thread(
                self.storage.delete,
                latest_version.original_file_key,
            )
            await self.session.delete(document)
            await self.session.commit()
            if duplicate_document is None:
                raise DocumentServiceError("Duplicate document no longer exists")
            logger.info(
                "Deduplicated presigned upload %s against document %s",
                document_id,
                duplicate_document.id,
            )
            raise DuplicateDocumentError(
                duplicate_document.id,
                duplicate_document.title,
            )

        job = Job(
            workspace_id=document.workspace_id,
            document_version_id=latest_version.id,
            type=JobType.OCR,
            status=JobStatus.QUEUED,
        )
        self.session.add(job)
        document.status = DocumentStatus.INDEXING
        workspace_id = document.workspace_id
        uploaded_key = latest_version.original_file_key
        try:
            await self.session.commit()
        except IntegrityError as exc:
            await self.session.rollback()
            try:
                await asyncio.to_thread(self.storage.delete, uploaded_key)
            except Exception:
                pass
            duplicate = await self.session.scalar(
                select(Document).where(
                    Document.workspace_id == workspace_id,
                    Document.content_checksum_sha256 == checksum,
                    Document.status.notin_(["DELETED", "ARCHIVED", "FAILED"]),
                )
            )
            if duplicate is not None:
                raise DuplicateDocumentError(duplicate.id, duplicate.title) from exc
            raise
        
        await self._dispatch_ocr(job.id, latest_version.id, document.id)
        return document
    
    async def upload_from_url(
        self,
        workspace_id: UUID,
        user_id: UUID,
        url: str,
        title: str = None,
        source_type: str = "web",
    ) -> Document:
        """Create a queued learning source from a web/YouTube URL.

        URL extraction can involve network fetches, yt-dlp, or speech-to-text.
        Keep the API request light by creating a normal document/job first and
        letting the OCR worker materialize the URL into markdown.
        """
        if not await self.workspace_service.check_permission(
            workspace_id, user_id, "write"
        ):
            raise PermissionDeniedError("No permission to upload")

        parsed_url = urlparse(url)
        direct_media_exts = {
            ".mp3", ".wav", ".ogg", ".oga", ".flac", ".m4a", ".aac", ".opus",
            ".mp4", ".webm", ".mov", ".mkv", ".avi", ".mpeg", ".mpg", ".3gp", ".3g2",
        }
        if Path(parsed_url.path).suffix.lower() in direct_media_exts:
            raise InvalidFileError(
                "Không hỗ trợ link media trực tiếp. "
                "Hãy upload file audio hoặc thêm liên kết YouTube để lấy transcript."
            )

        from app.services.documents.source_extraction_service import (
            SourceExtractionError,
            SourceExtractionService,
        )

        extractor = SourceExtractionService()
        try:
            await asyncio.wait_for(
                asyncio.to_thread(extractor._validate_public_http_url, url), timeout=5.0,
            )
        except SourceExtractionError as exc:
            raise InvalidFileError(str(exc)) from exc
        except asyncio.TimeoutError as exc:
            raise DocumentServiceError("Source address validation timed out") from exc

        # Validate before DB/object/job creation; the worker still rechecks the
        # target and every redirect at fetch time (DNS may have changed).
        is_youtube = extractor._is_youtube_url(url)
        normalized_source_type = "youtube" if is_youtube else "web"

        source_title = (title or parsed_url.netloc or url).strip()
        markdown = (
            f"# {source_title}\n\n"
            "Nguồn này đang được tải và xử lý trong nền.\n\n"
            f"- URL: {url}\n"
            f"- Loại nguồn: {normalized_source_type}\n"
        )
        content_bytes = markdown.encode("utf-8")
        checksum = hashlib.sha256(content_bytes).hexdigest()
        duplicate = await self.session.scalar(
            select(Document).where(
                Document.workspace_id == workspace_id,
                Document.content_checksum_sha256 == checksum,
                Document.status.notin_(["DELETED", "ARCHIVED", "FAILED"]),
            )
        )
        if duplicate is not None:
            raise DuplicateDocumentError(duplicate.id, duplicate.title)
        safe_title = re.sub(r'[<>:"/\\|?*\x00-\x1F]+', "-", source_title).strip(" .-")
        filename = f"{(safe_title or normalized_source_type)[:80]}.url.md"

        document = Document(
            workspace_id=workspace_id,
            title=source_title,
            doc_type="url",
            source=normalized_source_type,
            status=DocumentStatus.NEW,
            created_by=user_id,
            content_summary="Đang tải và trích xuất nội dung nguồn...",
            content_checksum_sha256=checksum,
        )
        self.session.add(document)
        try:
            await self.session.flush()
        except IntegrityError as exc:
            await self.session.rollback()
            duplicate = await self.session.scalar(
                select(Document).where(
                    Document.workspace_id == workspace_id,
                    Document.content_checksum_sha256 == checksum,
                    Document.status.notin_(["DELETED", "ARCHIVED", "FAILED"]),
                )
            )
            if duplicate is not None:
                raise DuplicateDocumentError(duplicate.id, duplicate.title) from exc
            raise

        file_key = ObjectStore.generate_key(
            str(workspace_id),
            str(document.id),
            filename,
            prefix="documents",
        )
        self.storage.upload(
            file_key,
            content_bytes,
            content_type="text/markdown; charset=utf-8",
        )

        version = DocumentVersion(
            document_id=document.id,
            version=1,
            original_file_key=file_key,
            mime_type="text/markdown",
            size_bytes=len(content_bytes),
            checksum_sha256=checksum,
        )
        self.session.add(version)
        await self.session.flush()

        job = Job(
            workspace_id=workspace_id,
            document_version_id=version.id,
            type=JobType.OCR,
            status=JobStatus.QUEUED,
            config_json={
                "url": url,
                "source_type": normalized_source_type,
                "source_title": source_title,
                "pending_url_extraction": True,
            },
        )
        self.session.add(job)
        await self.session.flush()

        document.status = DocumentStatus.INDEXING
        await self.session.commit()
        await self.session.refresh(document)

        await self._dispatch_ocr(job.id, version.id, document.id)
        return document

    # =========================================================================
    # CELERY DISPATCH
    # =========================================================================
    
    async def _dispatch_ocr(self, job_id, version_id, document_id):
        """
        Dispatch OCR processing to Celery, with sync fallback.
        Called after the DB transaction is flushed (job+version exist).
        """
        try:
            from app.queue.tasks.ocr import process_ocr
            task_result = process_ocr.apply_async(
                args=[str(job_id), str(version_id)],
                countdown=3,
                task_id=f"ingestion-{job_id}-1",
            )
            job = await self.session.get(Job, job_id)
            if job:
                job.celery_task_id = task_result.id
                job.step = "dispatched"
                job.runtime_metadata_json = {
                    **(job.runtime_metadata_json or {}),
                    "dispatch_attempt": 1,
                    "last_dispatched_at": datetime.now(timezone.utc).isoformat(),
                }
                await self.session.commit()
            logger.info(f"Document {document_id} queued for Celery OCR processing (3s delay)")
        except Exception as e:
            logger.warning("OCR job %s is waiting for redispatch: %s", job_id, e)
            job = await self.session.get(Job, job_id)
            if job:
                metadata = dict(job.runtime_metadata_json or {})
                metadata.update({
                    "dispatch_attempt": int(metadata.get("dispatch_attempt", 0)) + 1,
                    "last_dispatch_error": str(e)[:1000],
                    "last_dispatch_error_at": datetime.now(timezone.utc).isoformat(),
                })
                job.runtime_metadata_json = metadata
                job.status = JobStatus.QUEUED
                job.step = "dispatch_pending"
                job.error_message = None
                job.finished_at = None
            latest_version_id = (
                select(DocumentVersion.id)
                .where(DocumentVersion.document_id == document_id)
                .order_by(DocumentVersion.version.desc())
                .limit(1)
                .scalar_subquery()
            )
            await self.session.execute(
                update(Document)
                .where(
                    Document.id == document_id,
                    latest_version_id == version_id,
                )
                .values(processing_step="OCR queued; waiting for worker dispatch")
                .execution_options(synchronize_session=False)
            )
            await self.session.commit()

    # =========================================================================
    # CRUD OPERATIONS
    # =========================================================================
    
    async def get(
        self,
        document_id: UUID,
        user_id: UUID,
    ) -> Document:
        """Lấy tài liệu theo ID."""
        result = await self.session.execute(
            select(Document)
            .where(Document.id == document_id)
            .options(selectinload(Document.versions))
        )
        document = result.scalar_one_or_none()
        
        if not document:
            raise DocumentNotFoundError("Không tìm thấy tài liệu")
        
        # Kiểm tra quyền
        if not await self.workspace_service.check_permission(
            document.workspace_id, user_id, "read"
        ):
            raise PermissionDeniedError("Không có quyền xem tài liệu")
        
        return document
    
    async def list(
        self,
        workspace_id: UUID,
        user_id: UUID,
        status: str = None,
        search: str = None,
        skip: int = 0,
        limit: int = 50,
        include_archived: bool = False,
    ) -> List[dict]:
        """Liệt kê tài liệu trong workspace với bộ lọc. Trả về enriched document dicts."""
        # Kiểm tra quyền
        if not await self.workspace_service.check_permission(
            workspace_id, user_id, "read"
        ):
            raise PermissionDeniedError("Không có quyền liệt kê tài liệu")
        
        query = select(Document).where(Document.workspace_id == workspace_id)
        
        if status:
            query = query.where(Document.status == status)
        elif not include_archived:
            # By default, exclude ARCHIVED and DELETED documents
            query = query.where(Document.status.not_in([DocumentStatus.ARCHIVED, DocumentStatus.DELETED]))
        else:
            # If including archived, we still want to filter out DELETED
            query = query.where(Document.status != DocumentStatus.DELETED)
        
        if search:
            query = query.where(Document.title.ilike(f"%{search}%"))
        
        query = query.order_by(Document.created_at.desc())
        query = query.offset(skip).limit(limit)
        query = query.options(
            selectinload(Document.versions).selectinload(
                DocumentVersion.index_capabilities
            )
        )
        
        result = await self.session.execute(query)
        documents = list(result.scalars().all())
        
        # Bổ sung thông tin phiên bản
        enriched = []
        for doc in documents:
            doc_dict = {
                "id": doc.id,
                "workspace_id": doc.workspace_id,
                "title": doc.title,
                "doc_type": doc.doc_type,
                "source": doc.source,
                "status": doc.status,
                "category_id": doc.category_id,
                "content_summary": doc.content_summary,
                "processing_progress": doc.processing_progress or 0,
                "processing_step": doc.processing_step,
                "created_by": doc.created_by,
                "created_at": doc.created_at,
                "updated_at": doc.updated_at,
                "size": 0,
                "mime_type": None,
                "chunk_count": 0,
                "version": 1,
            }
            
            # Lấy thông tin phiên bản mới nhất
            if doc.versions:
                latest = max(doc.versions, key=lambda v: v.version)
                doc_dict["size"] = latest.size_bytes or 0
                doc_dict["mime_type"] = latest.mime_type
                doc_dict["version"] = latest.version
                doc_dict["index_capabilities"] = {
                    capability.capability: {
                        "status": capability.status,
                        "model_name": capability.model_name,
                        "item_count": capability.item_count,
                        "error_code": capability.error_code,
                        "details": capability.details_json or {},
                    }
                    for capability in latest.index_capabilities
                }
                
                # Đếm số chunks
                chunk_count_result = await self.session.execute(
                    select(func.count(Chunk.id)).where(
                        Chunk.document_version_id == latest.id
                    )
                )
                doc_dict["chunk_count"] = chunk_count_result.scalar() or 0
            
            enriched.append(doc_dict)
        
        return enriched

    async def count(
        self,
        workspace_id: UUID,
        user_id: UUID,
        status: str = None,
        search: str = None,
        include_archived: bool = False,
    ) -> int:
        """Return the filtered total independently of pagination."""
        if not await self.workspace_service.check_permission(
            workspace_id, user_id, "read"
        ):
            raise PermissionDeniedError("Không có quyền liệt kê tài liệu")
        query = select(func.count(Document.id)).where(
            Document.workspace_id == workspace_id
        )
        if status:
            query = query.where(Document.status == status)
        elif not include_archived:
            query = query.where(
                Document.status.not_in(
                    [DocumentStatus.ARCHIVED, DocumentStatus.DELETED]
                )
            )
        else:
            query = query.where(Document.status != DocumentStatus.DELETED)
        if search:
            query = query.where(Document.title.ilike(f"%{search}%"))
        return int(await self.session.scalar(query) or 0)

    async def rename(self, document_id: UUID, user_id: UUID, title: str) -> None:
        """Rename the display title without altering blobs, chunks or versions."""
        document = await self.get(document_id, user_id)
        if not await self.workspace_service.check_permission(document.workspace_id, user_id, "write"):
            raise PermissionDeniedError("Workspace write permission required")
        result = await self.session.execute(
            select(Document).where(Document.id == document_id).with_for_update()
        )
        document = result.scalar_one_or_none()
        if not document:
            raise DocumentNotFoundError("Document not found")
        if not await self.workspace_service.check_permission(document.workspace_id, user_id, "write"):
            raise PermissionDeniedError("Workspace write permission required")
        document.title = title
        await self.session.commit()

    async def delete(
        self,
        document_id: UUID,
        user_id: UUID,
    ) -> bool:
        """Xóa vĩnh viễn tài liệu kèm chunks, versions, và vectors."""
        document = await self.get(document_id, user_id)
        
        if not await self.workspace_service.check_permission(
            document.workspace_id, user_id, "write"
        ):
            raise PermissionDeniedError("Không có quyền xóa tài liệu")

        workspace_id = document.workspace_id
        document_version_ids = [str(version.id) for version in document.versions]
        graph_document_ids: list[str] = []
        for version in document.versions:
            if not version.structured_json_key:
                continue
            try:
                payload = json.loads(
                    (
                        await asyncio.to_thread(
                            self.storage.download,
                            version.structured_json_key,
                        )
                    ).decode("utf-8")
                )
                graph_doc_id = str(payload.get("raganything_doc_id") or "").strip()
                if graph_doc_id:
                    graph_document_ids.append(graph_doc_id)
                graph_document_ids.extend(
                    str(value).strip()
                    for value in (payload.get("raganything_retired_doc_ids") or [])
                    if str(value).strip()
                )
            except Exception as exc:
                logger.warning(
                    "Could not read Graph RAG document ID for version %s: %s",
                    version.id,
                    exc,
                )
        
        # Xóa vectors khỏi vector store
        try:
            from app.services.core.embedding_service import EmbeddingService
            emb_service = EmbeddingService()
            await emb_service.delete_document_vectors(str(document_id))
            logger.info(f"Deleted vectors for document {document_id}")
        except Exception as e:
            logger.warning(f"Could not delete vectors for {document_id}: {e}")
        
        # Xóa chunks thuộc tất cả versions
        for version in document.versions:
            await self.session.execute(
                delete(Chunk).where(Chunk.document_version_id == version.id)
            )
        
        # Xóa document (cascade xóa versions) hoặc đánh dấu DELETED
        if document.status in [DocumentStatus.NEW, DocumentStatus.INDEXING, "processing"]:
            document.status = DocumentStatus.DELETED
            document.processing_step = "Canceled by user"
            await self.session.flush()
            logger.info(f"Marked document {document_id} as DELETED for graceful cancellation")
        else:
            await self.session.execute(
                delete(Document).where(Document.id == document_id)
            )
            await self.session.flush()
            logger.info(f"Hard-deleted document {document_id} with all chunks and versions")

        if document_version_ids:
            try:
                from app.queue.tasks.enrichment import delete_document_graph

                delete_document_graph.apply_async(
                    args=[str(workspace_id), document_version_ids, graph_document_ids],
                    countdown=2,
                )
            except Exception as exc:
                logger.warning(
                    "Could not enqueue Graph RAG cleanup for %s: %s",
                    document_id,
                    exc,
                )

        return True

    async def archive(
        self,
        document_id: UUID,
        user_id: UUID,
    ) -> Document:
        """Lưu trữ tài liệu — ẩn khỏi danh sách và chat nhưng không xóa."""
        document = await self.get(document_id, user_id)
        
        if not await self.workspace_service.check_permission(
            document.workspace_id, user_id, "write"
        ):
            raise PermissionDeniedError("Không có quyền lưu trữ tài liệu")
        
        document.status = DocumentStatus.ARCHIVED
        await self.session.flush()
        await self.session.refresh(document)
        
        logger.info(f"Archived document {document_id}")
        return document

    async def restore(
        self,
        document_id: UUID,
        user_id: UUID,
    ) -> Document:
        """Khôi phục tài liệu đã lưu trữ về trạng thái READY."""
        result = await self.session.execute(
            select(Document)
            .where(Document.id == document_id)
            .options(selectinload(Document.versions))
        )
        document = result.scalar_one_or_none()
        
        if not document:
            raise DocumentNotFoundError("Không tìm thấy tài liệu")
        
        if not await self.workspace_service.check_permission(
            document.workspace_id, user_id, "write"
        ):
            raise PermissionDeniedError("Không có quyền khôi phục tài liệu")
        
        document.status = DocumentStatus.READY_BASIC
        await self.session.flush()
        await self.session.refresh(document)
        
        logger.info(f"Restored document {document_id}")
        return document
    
    # =========================================================================
    # VERSIONING
    # =========================================================================
    
    async def reindex(
        self,
        document_id: UUID,
        user_id: UUID,
    ) -> Job:
        """
        Re-index tài liệu bằng cách tạo phiên bản mới.
        Giữ lại các phiên bản trước đó.
        """
        document = await self.get(document_id, user_id)
        
        if not await self.workspace_service.check_permission(
            document.workspace_id, user_id, "write"
        ):
            raise PermissionDeniedError("Không có quyền reindex")

        # Legacy video rows remain viewable only. Reject before acquiring the
        # serialization lock because this operation can never create a version.
        if document.doc_type == "video":
            raise DocumentServiceError(
                "Video uploads are no longer supported; existing video sources are read-only."
            )

        # Lock the parent before allocating the next version number. A second
        # concurrent reindex waits here and then reuses the active durable job.
        document = await self.session.scalar(
            select(Document).where(Document.id == document_id).with_for_update()
        )
        if document is None:
            raise DocumentNotFoundError("Không tìm thấy tài liệu")
        
        # Lấy phiên bản mới nhất
        result = await self.session.execute(
            select(DocumentVersion)
            .where(DocumentVersion.document_id == document_id)
            .options(selectinload(DocumentVersion.index_capabilities))
            .order_by(DocumentVersion.version.desc())
            .limit(1)
        )
        latest = result.scalar_one_or_none()
        
        if not latest:
            raise DocumentServiceError("Không tìm thấy version nào")

        active_job = await self.session.scalar(
            select(Job)
            .where(
                Job.document_version_id == latest.id,
                Job.type.in_([JobType.OCR, JobType.INDEX]),
                Job.status.in_([JobStatus.QUEUED, JobStatus.RUNNING, JobStatus.RETRYING]),
            )
            .order_by(Job.created_at.desc())
            .limit(1)
        )
        if active_job is not None:
            await self.session.commit()
            return active_job

        # Tạo phiên bản mới
        if document.doc_type == "video" or (latest.mime_type or "").lower().startswith("video/"):
            raise DocumentServiceError(
                "Video uploads are no longer supported; existing video sources are read-only."
            )

        new_version = DocumentVersion(
            document_id=document_id,
            version=latest.version + 1,
            original_file_key=latest.original_file_key,
            mime_type=latest.mime_type,
            size_bytes=latest.size_bytes,
            checksum_sha256=latest.checksum_sha256,
        )
        self.session.add(new_version)
        await self.session.flush()
        
        # Tạo job OCR
        job = Job(
            workspace_id=document.workspace_id,
            document_version_id=new_version.id,
            type=JobType.OCR,
            status=JobStatus.QUEUED,
        )
        self.session.add(job)
        await self.session.flush()
        
        # Keep the last published version searchable during reindex.
        if document.status not in {
            DocumentStatus.READY,
            DocumentStatus.READY_BASIC,
            DocumentStatus.READY_ENRICHED,
        }:
            document.status = DocumentStatus.INDEXING
        document.processing_progress = 0
        document.processing_step = "Reindex queued; current index remains available"

        # The worker must only see committed rows. Reindex previously returned
        # a queued Job without committing or dispatching it, leaving documents
        # permanently in INDEXING until another request happened to commit.
        await self.session.commit()
        await self.session.refresh(job)
        await self._dispatch_ocr(job.id, new_version.id, document.id)
        return job

    async def retry_enrichment(
        self,
        document_id: UUID,
        user_id: UUID,
    ) -> Job:
        """Queue Graph RAG enrichment again for the latest indexed version."""
        result = await self.session.execute(
            select(Document)
            .where(Document.id == document_id)
            .with_for_update()
            .options(selectinload(Document.versions))
        )
        document = result.scalar_one_or_none()
        if not document:
            raise DocumentNotFoundError("Không tìm thấy tài liệu")
        if not await self.workspace_service.check_permission(
            document.workspace_id, user_id, "write"
        ):
            raise PermissionDeniedError("Không có quyền chạy lại làm giàu tài liệu")
        if document.status != DocumentStatus.READY_BASIC:
            raise DocumentServiceError(
                "Chỉ có thể chạy lại làm giàu cho tài liệu đã lập chỉ mục cơ bản"
            )

        latest = max(document.versions, key=lambda version: version.version, default=None)
        if not latest or not latest.structured_json_key:
            raise DocumentServiceError("Tài liệu chưa có dữ liệu cấu trúc để làm giàu")

        active_result = await self.session.execute(
            select(Job)
            .where(
                Job.document_version_id == latest.id,
                Job.type == JobType.ENRICHMENT,
                Job.status.in_([JobStatus.QUEUED, JobStatus.RUNNING, JobStatus.RETRYING]),
            )
            .order_by(Job.created_at.desc())
            .limit(1)
        )
        active_job = active_result.scalar_one_or_none()
        if active_job:
            # Release the document row lock before returning the reusable job.
            await self.session.commit()
            return active_job

        previous_result = await self.session.execute(
            select(Job)
            .where(
                Job.document_version_id == latest.id,
                Job.type == JobType.ENRICHMENT,
            )
            .order_by(Job.created_at.desc())
            .limit(1)
        )
        previous_job = previous_result.scalar_one_or_none()
        config = dict(previous_job.config_json or {}) if previous_job else {}
        config["strict_neo4j"] = True
        config["manual_retry"] = True

        job = Job(
            workspace_id=document.workspace_id,
            created_by=user_id,
            document_version_id=latest.id,
            type=JobType.ENRICHMENT,
            status=JobStatus.QUEUED,
            progress=0,
            step="queued",
            config_json=config,
            max_attempts=2,
        )
        self.session.add(job)
        document.processing_progress = 0
        document.processing_step = "STRICT_NEO4J enrichment queued by user"
        await self.session.commit()
        await self.session.refresh(job)

        try:
            from app.queue.tasks.enrichment import process_enrichment

            task = process_enrichment.apply_async(
                args=[str(job.id), str(latest.id), config],
                task_id=f"ingestion-{job.id}-1",
            )
            job.celery_task_id = task.id
            job.step = "dispatched"
            job.runtime_metadata_json = {
                **(job.runtime_metadata_json or {}),
                "dispatch_attempt": 1,
                "last_dispatched_at": datetime.now(timezone.utc).isoformat(),
            }
            await self.session.commit()
        except Exception as exc:
            metadata = dict(job.runtime_metadata_json or {})
            metadata.update({
                "dispatch_attempt": int(metadata.get("dispatch_attempt", 0)) + 1,
                "last_dispatch_error": str(exc)[:1000],
                "last_dispatch_error_at": datetime.now(timezone.utc).isoformat(),
            })
            job.runtime_metadata_json = metadata
            job.status = JobStatus.QUEUED
            job.step = "dispatch_pending"
            job.error_message = None
            job.finished_at = None
            document.processing_step = (
                "Basic index ready; graph enrichment waiting for worker dispatch"
            )
            await self.session.commit()
            raise DocumentServiceError("Không thể đưa tác vụ làm giàu vào hàng đợi") from exc

        return job
    
    async def get_versions(
        self,
        document_id: UUID,
        user_id: UUID,
    ) -> List[DocumentVersion]:
        """Lấy tất cả các phiên bản của tài liệu."""
        await self.get(document_id, user_id)
        
        result = await self.session.execute(
            select(DocumentVersion)
            .where(DocumentVersion.document_id == document_id)
            .options(selectinload(DocumentVersion.index_capabilities))
            .order_by(DocumentVersion.version.desc())
        )
        return list(result.scalars().all())
    async def get_chunks(
        self,
        document_id: UUID,
        user_id: UUID,
        version: int = None,
    ) -> List[Chunk]:
        """Lấy các chunks của tài liệu (mặc định là phiên bản mới nhất)."""
        await self.get(document_id, user_id)
        
        # Lấy version
        query = select(DocumentVersion).where(
            DocumentVersion.document_id == document_id
        )
        if version:
            query = query.where(DocumentVersion.version == version)
        else:
            query = query.order_by(DocumentVersion.version.desc()).limit(1)
        
        result = await self.session.execute(query)
        doc_version = result.scalar_one_or_none()
        
        if not doc_version:
            return []
        
        # Lấy chunks
        result = await self.session.execute(
            select(Chunk)
            .where(Chunk.document_version_id == doc_version.id)
            .order_by(Chunk.chunk_index)
        )
        chunks = result.scalars().all()
        return list(chunks)
