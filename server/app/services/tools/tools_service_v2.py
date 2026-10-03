"""
Production-Ready Tools Service sử dụng Pydantic + FastAPI patterns.

Phiên bản này sử dụng:
- Pydantic cho validation
- Lazy imports để tối ưu hiệu năng
- Dependency injection pattern
- Type safety
"""
import logging
import re
import unicodedata
from typing import Dict, Any, Optional, List
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

READY_DOCUMENT_STATUSES = ("READY", "READY_BASIC", "READY_ENRICHED")
HIDDEN_DOCUMENT_STATUSES = ("ARCHIVED", "DELETED")

_VIETNAMESE_ACCENTED = (
    "àáạảãâầấậẩẫăằắặẳẵ"
    "èéẹẻẽêềếệểễ"
    "ìíịỉĩ"
    "òóọỏõôồốộổỗơờớợởỡ"
    "ùúụủũưừứựửữ"
    "ỳýỵỷỹđ"
)
_VIETNAMESE_ASCII = (
    "aaaaaaaaaaaaaaaaa"
    "eeeeeeeeeee"
    "iiiii"
    "ooooooooooooooooo"
    "uuuuuuuuuuu"
    "yyyyyd"
)


def normalize_document_search_text(value: str) -> str:
    """Fold Vietnamese accents and punctuation for predictable metadata search."""
    folded = unicodedata.normalize("NFD", (value or "").casefold().replace("đ", "d"))
    ascii_text = "".join(char for char in folded if unicodedata.category(char) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", ascii_text).strip()


def _normalized_sql_text(column):
    """Return the SQL equivalent of normalize_document_search_text for VI/EN data."""
    from sqlalchemy import func

    folded = func.translate(func.lower(column), _VIETNAMESE_ACCENTED, _VIETNAMESE_ASCII)
    return func.trim(func.regexp_replace(folded, r"[^a-z0-9]+", " ", "g"))


def _search_terms(value: str) -> List[str]:
    normalized = normalize_document_search_text(value)
    if not normalized:
        return []
    terms = [normalized]
    words = normalized.split()
    if 2 <= len(words) <= 8 and all(len(word) > 1 for word in words):
        acronym = "".join(word[0] for word in words)
        if len(acronym) >= 2 and acronym != normalized:
            terms.append(acronym)
    return terms


# =============================================================================
# TOOL SCHEMAS (Pydantic Models)
# =============================================================================

class CountDocumentsInput(BaseModel):
    """Input schema cho count_documents tool."""
    status: Optional[str] = Field(
        default="ACTIVE",
        description="ACTIVE excludes archived/deleted; READY includes all retrievable ready states",
    )


class CountDocumentsOutput(BaseModel):
    """Output schema cho count_documents tool."""
    total: int
    status_filter: str
    workspace_id: str


class ListDocumentsInput(BaseModel):
    """Input schema cho list_documents tool."""
    limit: int = Field(default=50, ge=1, le=100, description="Số documents tối đa trả về")
    offset: int = Field(default=0, ge=0)
    status: Optional[str] = Field(
        default="ACTIVE",
        description="ACTIVE excludes archived/deleted; READY includes all retrievable ready states",
    )


class DocumentInfo(BaseModel):
    """Thông tin document."""
    id: str
    title: str
    status: str
    created_at: datetime
    chunk_count: int
    doc_type: Optional[str] = None
    file_size: Optional[int] = None
    mime_type: Optional[str] = None


class ListDocumentsOutput(BaseModel):
    """Output schema cho list_documents tool."""
    documents: List[DocumentInfo]
    total: int
    limit: int
    offset: int = 0


class SearchDocumentsInput(BaseModel):
    """Input schema cho search_documents metadata tool."""
    query: str = Field(default="", description="Search term for title or document type")
    limit: int = Field(default=10, ge=1, le=50)
    status: Optional[str] = Field(default="ACTIVE")
    offset: int = Field(default=0, ge=0)


class GetDocumentInfoInput(BaseModel):
    """Input schema cho get_document_info tool."""
    document_id: Optional[str] = None
    title: Optional[str] = None
    document_ids: Optional[List[str]] = None


class GetDocumentChunksInput(BaseModel):
    """Input schema cho get_document_chunks context tool."""
    document_id: Optional[str] = None
    title: Optional[str] = None
    limit: int = Field(default=8, ge=1, le=30)
    offset: int = Field(default=0, ge=0)
    document_ids: Optional[List[str]] = None


class SearchDocumentContentInput(BaseModel):
    """Input schema cho search_document_content context tool."""
    query: str
    limit: int = Field(default=8, ge=1, le=30)
    document_ids: Optional[List[str]] = None


class RecentDocumentsInput(BaseModel):
    """Input schema cho get_recent_documents tool."""
    limit: int = Field(default=10, ge=1, le=50)
    status: Optional[str] = Field(default="ACTIVE")
    offset: int = Field(default=0, ge=0)


class DocumentStatsInput(BaseModel):
    """Input schema cho get_document_stats tool."""
    pass


class CreateQuizInput(BaseModel):
    """Create a persisted quiz set from workspace documents."""
    title: Optional[str] = None
    topic: Optional[str] = None
    count: int = Field(default=8, ge=3, le=20)
    document_ids: Optional[List[str]] = None
    model: Optional[str] = None


class CreateFlashcardsInput(BaseModel):
    """Create a persisted flashcard deck from workspace documents."""
    title: Optional[str] = None
    topic: Optional[str] = None
    count: int = Field(default=10, ge=3, le=30)
    document_ids: Optional[List[str]] = None
    model: Optional[str] = None


class CreateStudyArtifactInput(BaseModel):
    """Queue any durable Study/Transformations artifact from Chat."""
    artifact_type: str
    title: str
    instruction: str
    count: int = Field(default=8, ge=1, le=40)
    document_ids: Optional[List[str]] = None
    model: Optional[str] = None
    output_language: str = Field(default="vi", pattern="^(vi|en)$")
    multiple_choice_count: Optional[int] = Field(default=None, ge=1, le=30)
    essay_count: Optional[int] = Field(default=None, ge=1, le=30)
    summary_level: Optional[str] = Field(default=None, pattern="^(short|standard|detailed)$")
    idempotency_key: str = Field(min_length=8, max_length=100)


# =============================================================================
# TOOLS SERVICE (Dependency Injection Pattern)
# =============================================================================

class ToolsServiceV2:
    """
    Tools service production-ready.
    
    Tính năng:
    - Lazy model imports (khởi động nhanh)
    - Pydantic validation (type safety)
    - Dependency injection (dễ test)
    - Async/await (non-blocking)
    """
    
    def __init__(self, session: AsyncSession, workspace_id: UUID):
        """Khởi tạo với database session và workspace."""
        self.session = session
        self.workspace_id = workspace_id
        self._models = None
    
    def _get_models(self):
        """Lazy import models chỉ khi cần."""
        if self._models is None:
            from app.db.models import Document, DocumentVersion, Chunk
            self._models = {
                'Document': Document,
                'DocumentVersion': DocumentVersion,
                'Chunk': Chunk,
            }
        return self._models

    async def _count_chunks_for_document(self, document_id: UUID) -> int:
        from sqlalchemy import select, func

        models = self._get_models()
        DocumentVersion = models["DocumentVersion"]
        Chunk = models["Chunk"]

        latest_version = await self.session.execute(
            select(DocumentVersion.id)
            .where(DocumentVersion.document_id == document_id)
            .order_by(DocumentVersion.version.desc())
            .limit(1)
        )
        version_id = latest_version.scalar_one_or_none()
        if not version_id:
            return 0

        chunk_count = await self.session.execute(
            select(func.count(Chunk.id)).where(Chunk.document_version_id == version_id)
        )
        return chunk_count.scalar() or 0

    async def _document_to_info(self, doc) -> DocumentInfo:
        return DocumentInfo(
            id=str(doc.id),
            title=doc.title,
            status=doc.status,
            created_at=doc.created_at,
            chunk_count=await self._count_chunks_for_document(doc.id),
            doc_type=doc.doc_type,
        )

    async def _find_document(
        self,
        document_id: Optional[str] = None,
        title: Optional[str] = None,
        document_ids: Optional[List[str]] = None,
    ):
        from sqlalchemy import case, or_

        models = self._get_models()
        Document = models["Document"]

        query = self._document_query(document_ids=document_ids)
        if document_id:
            try:
                query = query.where(Document.id == UUID(str(document_id)))
            except (TypeError, ValueError):
                return None
        elif title:
            raw_title = title.strip()
            terms = _search_terms(raw_title)
            normalized_title = _normalized_sql_text(Document.title)
            conditions = [Document.title.ilike(f"%{raw_title}%")]
            for term in terms:
                conditions.append(normalized_title.ilike(f"%{term}%"))
                if " " not in term:
                    conditions.append(normalized_title.op("~")(rf"(^| ){re.escape(term)}( |$)"))
            query = query.where(or_(*conditions))
            primary_term = terms[0] if terms else normalize_document_search_text(raw_title)
            relevance = case(
                (normalized_title == primary_term, 0),
                (normalized_title.like(f"{primary_term}%"), 1),
                (normalized_title.like(f"%{primary_term}%"), 2),
                else_=3,
            )
        else:
            return None

        order_by = [Document.created_at.desc()]
        if title:
            order_by.insert(0, relevance)
        result = await self.session.execute(query.order_by(*order_by).limit(1))
        return result.scalar_one_or_none()
    
    async def count_documents(
        self,
        input_data: CountDocumentsInput
    ) -> CountDocumentsOutput:
        """
        Đếm documents trong workspace.
        
        Args:
            input_data: Input parameters đã được validate
            
        Returns:
            CountDocumentsOutput với count và filters
        """
        from sqlalchemy import select, func
        
        models = self._get_models()
        Document = models['Document']
        
        # Build query
        query = select(func.count(Document.id)).where(
            Document.workspace_id == self.workspace_id
        )
        
        normalized_status = (input_data.status or "ACTIVE").strip().upper()
        if normalized_status == "ACTIVE":
            query = query.where(Document.status.not_in(HIDDEN_DOCUMENT_STATUSES))
        elif normalized_status == "READY":
            query = query.where(Document.status.in_(READY_DOCUMENT_STATUSES))
        elif normalized_status != "ALL":
            query = query.where(Document.status == normalized_status)
        
        # Thực thi
        result = await self.session.execute(query)
        count = result.scalar() or 0
        
        return CountDocumentsOutput(
            total=count,
            status_filter=normalized_status,
            workspace_id=str(self.workspace_id)
        )
    
    def _document_query(self, *, status="ACTIVE", document_ids=None):
        from sqlalchemy import select
        from app.db.models import Document
        query = select(Document).where(Document.workspace_id == self.workspace_id)
        normalized = (status or "ACTIVE").upper()
        if normalized == "ACTIVE":
            query = query.where(Document.status.not_in(HIDDEN_DOCUMENT_STATUSES))
        elif normalized == "READY":
            query = query.where(Document.status.in_(READY_DOCUMENT_STATUSES))
        elif normalized != "ALL":
            query = query.where(Document.status == normalized)
        if document_ids is not None:
            query = query.where(Document.id.in_([UUID(str(value)) for value in document_ids]))
        return query

    async def list_document_records(
        self, *, limit=50, offset=0, status="ACTIVE", query="",
        days=None, file_type=None, largest=False,
    ) -> Dict[str, Any]:
        from datetime import timedelta, timezone
        from sqlalchemy import case, select, func, or_
        from app.db.models import Document, DocumentVersion, Chunk
        base = self._document_query(status=status)
        search_relevance = None
        if query:
            raw_query = query.strip()
            escaped = raw_query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            normalized_title = _normalized_sql_text(Document.title)
            normalized_type = _normalized_sql_text(Document.doc_type)
            terms = _search_terms(raw_query)
            conditions = [
                Document.title.ilike(f"%{escaped}%", escape="\\"),
                Document.doc_type.ilike(f"%{escaped}%", escape="\\"),
            ]
            for term in terms:
                conditions.extend([
                    normalized_title.ilike(f"%{term}%"),
                    normalized_type.ilike(f"%{term}%"),
                ])
                if " " not in term:
                    token_pattern = rf"(^| ){re.escape(term)}( |$)"
                    conditions.append(normalized_title.op("~")(token_pattern))
            base = base.where(or_(*conditions))
            primary_term = terms[0] if terms else normalize_document_search_text(raw_query)
            search_relevance = case(
                (normalized_title == primary_term, 0),
                (normalized_title.like(f"{primary_term}%"), 1),
                (normalized_title.like(f"%{primary_term}%"), 2),
                else_=3,
            )
        if days is not None:
            base = base.where(Document.created_at >= datetime.now(timezone.utc) - timedelta(days=days))
        if file_type:
            base = base.where(func.lower(Document.doc_type) == file_type.lower().lstrip("."))
        total = (await self.session.execute(select(func.count()).select_from(base.subquery()))).scalar() or 0
        latest_id = (select(DocumentVersion.id).where(DocumentVersion.document_id == Document.id)
                     .order_by(DocumentVersion.version.desc()).limit(1).correlate(Document).scalar_subquery())
        chunk_count = (select(func.count(Chunk.id)).where(Chunk.document_version_id == DocumentVersion.id)
                       .correlate(DocumentVersion).scalar_subquery())
        statement = (base.add_columns(DocumentVersion.size_bytes, DocumentVersion.mime_type, chunk_count.label("chunk_count"))
                     .outerjoin(DocumentVersion, DocumentVersion.id == latest_id))
        ordering = []
        if search_relevance is not None:
            ordering.append(search_relevance)
        ordering.extend([
            DocumentVersion.size_bytes.desc().nullslast() if largest else Document.created_at.desc(),
            Document.id,
        ])
        statement = statement.order_by(*ordering).limit(limit).offset(offset)
        rows = (await self.session.execute(statement)).all()
        documents = [{
            "id": str(doc.id), "title": doc.title, "status": doc.status,
            "doc_type": doc.doc_type,
            "created_at": doc.created_at.isoformat() if doc.created_at else None,
            "file_size": size, "mime_type": mime, "chunk_count": chunks or 0,
        } for doc, size, mime, chunks in rows]
        return {"documents": documents, "total": total, "limit": limit, "offset": offset, "query": query}

    async def list_documents(self, input_data: ListDocumentsInput) -> ListDocumentsOutput:
        result = await self.list_document_records(**input_data.model_dump())
        return ListDocumentsOutput(**result)

    async def search_documents(self, input_data: SearchDocumentsInput) -> Dict[str, Any]:
        return await self.list_document_records(**input_data.model_dump())

    async def get_document_info(self, input_data: GetDocumentInfoInput) -> Dict[str, Any]:
        """Get metadata for one document by id or fuzzy title."""
        doc = await self._find_document(input_data.document_id, input_data.title, input_data.document_ids)
        if not doc:
            return {"found": False, "document": None}

        info = await self._document_to_info(doc)
        return {
            "found": True,
            "document": {
                **info.model_dump(mode="json"),
                "doc_type": doc.doc_type,
                "source": doc.source,
                "summary": doc.content_summary,
                "main_headings": doc.main_headings or [],
                "processing_progress": doc.processing_progress,
                "processing_step": doc.processing_step,
                "updated_at": doc.updated_at.isoformat() if doc.updated_at else None,
            },
        }

    async def get_recent_documents(self, input_data: RecentDocumentsInput) -> Dict[str, Any]:
        return await self.list_document_records(**input_data.model_dump())

    async def get_document_stats(self, input_data: DocumentStatsInput) -> Dict[str, Any]:
        from sqlalchemy import select, func
        from app.db.models import DocumentVersion, Chunk
        scoped = self._document_query().subquery()
        statuses = (await self.session.execute(
            select(scoped.c.status, func.count()).group_by(scoped.c.status)
        )).all()
        types = (await self.session.execute(
            select(scoped.c.doc_type, func.count()).group_by(scoped.c.doc_type)
        )).all()
        latest_id = (select(DocumentVersion.id).where(DocumentVersion.document_id == scoped.c.id)
                     .order_by(DocumentVersion.version.desc()).limit(1).correlate(scoped).scalar_subquery())
        versions = select(DocumentVersion.id, DocumentVersion.size_bytes).select_from(scoped).join(
            DocumentVersion, DocumentVersion.id == latest_id).subquery()
        size = (await self.session.execute(select(func.coalesce(func.sum(versions.c.size_bytes), 0)))).scalar() or 0
        chunks = (await self.session.execute(select(func.count(Chunk.id)).where(
            Chunk.document_version_id.in_(select(versions.c.id))))).scalar() or 0
        return {
            "total_documents": sum(count for _, count in statuses), "by_status": dict(statuses),
            "by_type": dict(types), "total_size_mb": round(size / (1024 ** 2), 3),
            "total_size_bytes": size, "total_chunks": chunks,
            "workspace_id": str(self.workspace_id),
        }

    async def get_storage_usage(self) -> Dict[str, Any]:
        from sqlalchemy import select, func
        from app.db.models import DocumentVersion
        scoped = self._document_query().subquery()
        total = (await self.session.execute(select(func.count()).select_from(scoped))).scalar() or 0
        size = (await self.session.execute(
            select(func.coalesce(func.sum(DocumentVersion.size_bytes), 0))
            .where(DocumentVersion.document_id.in_(select(scoped.c.id)))
        )).scalar() or 0
        return {
            "total_documents": total, "total_size_bytes": size,
            "total_size_mb": round(size / (1024 ** 2), 3), "total_size_gb": round(size / (1024 ** 3), 3),
            "average_size_mb": round(size / total / (1024 ** 2), 3) if total else 0,
        }

    async def get_chat_statistics(self, days: int) -> Dict[str, Any]:
        from datetime import timedelta, timezone
        from sqlalchemy import select, func
        from app.db.models import Conversation, Message
        since = datetime.now(timezone.utc) - timedelta(days=days)
        scope = select(Conversation.id).where(
            Conversation.workspace_id == self.workspace_id, Conversation.deleted_at.is_(None))
        conversations = (await self.session.execute(select(func.count()).select_from(
            scope.where(Conversation.created_at >= since).subquery()
        ))).scalar() or 0
        messages = (await self.session.execute(select(func.count(Message.id)).where(
            Message.conversation_id.in_(scope), Message.created_at >= since
        ))).scalar() or 0
        return {"total_conversations": conversations, "total_messages": messages, "days": days, "period_start": since.isoformat()}

    async def get_most_cited_documents(self, limit: int, days: int) -> Dict[str, Any]:
        from datetime import timedelta, timezone
        from sqlalchemy import select, func
        from app.db.models import Document, DocumentVersion, Chunk, Citation, Message, Conversation
        since = datetime.now(timezone.utc) - timedelta(days=days)
        query = (select(Document.id, Document.title, func.count(Citation.id).label("citation_count"))
                 .join(DocumentVersion, DocumentVersion.document_id == Document.id)
                 .join(Chunk, Chunk.document_version_id == DocumentVersion.id)
                 .join(Citation, Citation.chunk_id == Chunk.id)
                 .join(Message, Message.id == Citation.message_id)
                 .join(Conversation, Conversation.id == Message.conversation_id)
                 .where(Document.workspace_id == self.workspace_id,
                        Conversation.workspace_id == self.workspace_id, Conversation.deleted_at.is_(None),
                        Document.status.not_in(HIDDEN_DOCUMENT_STATUSES), Citation.created_at >= since)
                 .group_by(Document.id, Document.title))
        total = (await self.session.execute(select(func.count()).select_from(query.subquery()))).scalar() or 0
        rows = (await self.session.execute(query.order_by(func.count(Citation.id).desc(), Document.id).limit(limit))).all()
        return {"documents": [{"id": str(row.id), "title": row.title, "citation_count": row.citation_count} for row in rows],
                "total": total, "days": days}

    @staticmethod
    def _chunk_citation(chunk, doc, score: float) -> Dict[str, Any]:
        from app.services.core.retriever_service import resolve_chunk_provenance
        metadata, provenance, page, page_end = resolve_chunk_provenance(
            chunk.source_metadata, chunk.page_start, chunk.page_end)
        return {
            "chunk_id": str(chunk.id), "document_id": str(doc.id), "document_title": doc.title,
            "content": chunk.content or "", "score": score, "page": page, "page_end": page_end,
            "provenance": provenance, "source_metadata": metadata,
            "chunk_index": chunk.chunk_index, "section_title": chunk.section_title,
        }

    async def get_document_chunks(self, input_data: GetDocumentChunksInput) -> Dict[str, Any]:
        """Return chunks from one document as RAG context with citations."""
        from sqlalchemy import select

        models = self._get_models()
        DocumentVersion = models["DocumentVersion"]
        Chunk = models["Chunk"]

        doc = await self._find_document(input_data.document_id, input_data.title, input_data.document_ids)
        if not doc:
            return {"found": False, "context": "", "citations": []}

        latest_version = await self.session.execute(
            select(DocumentVersion.id)
            .where(DocumentVersion.document_id == doc.id)
            .order_by(DocumentVersion.version.desc())
            .limit(1)
        )
        version_id = latest_version.scalar_one_or_none()
        if not version_id:
            return {"found": True, "document": doc.title, "context": "", "citations": []}

        chunks_result = await self.session.execute(
            select(Chunk)
            .where(Chunk.document_version_id == version_id)
            .order_by(Chunk.chunk_index.asc())
            .offset(input_data.offset)
            .limit(input_data.limit)
        )
        chunks = chunks_result.scalars().all()
        citations = [self._chunk_citation(chunk, doc, 1.0) for chunk in chunks]
        context = "\n\n".join(
            f"[{doc.title} | chunk {c['chunk_index']}]\n{c['content']}"
            for c in citations
        )
        return {
            "found": True,
            "document": doc.title,
            "context": context,
            "citations": citations,
            "total": len(citations),
        }

    async def search_document_content(self, input_data: SearchDocumentContentInput) -> Dict[str, Any]:
        """Search chunk content and return context/citations for the RAG path."""
        from sqlalchemy import desc, func, or_, select

        models = self._get_models()
        Document = models["Document"]
        DocumentVersion = models["DocumentVersion"]
        Chunk = models["Chunk"]

        latest_id = (select(DocumentVersion.id).where(DocumentVersion.document_id == Document.id)
                     .order_by(DocumentVersion.version.desc()).limit(1).correlate(Document).scalar_subquery())
        normalized_query = normalize_document_search_text(input_data.query)
        normalized_content = _normalized_sql_text(Chunk.content)
        content_conditions = [Chunk.content.ilike(f"%{input_data.query.strip()}%")]
        if normalized_query:
            content_conditions.append(normalized_content.ilike(f"%{normalized_query}%"))
            content_conditions.append(
                func.to_tsvector("simple", normalized_content).op("@@")(
                    func.plainto_tsquery("simple", normalized_query)
                )
            )

        query = (
            select(Chunk, Document)
            .join(DocumentVersion, Chunk.document_version_id == DocumentVersion.id)
            .join(Document, DocumentVersion.document_id == Document.id)
            .where(Document.workspace_id == self.workspace_id)
            .where(DocumentVersion.id == latest_id)
            .where(Document.status.in_(["READY", "READY_BASIC", "READY_ENRICHED"]))
            .where(or_(*content_conditions))
        )
        if input_data.document_ids is not None:
            query = query.where(Document.id.in_([UUID(str(d)) for d in input_data.document_ids]))

        result = await self.session.execute(
            query.order_by(desc(Chunk.importance_score), Chunk.chunk_index.asc()).limit(input_data.limit)
        )
        rows = result.all()
        citations = [
            self._chunk_citation(chunk, doc, max(0.85, float(chunk.importance_score or 0.5)))
            for chunk, doc in rows
        ]
        context = "\n\n".join(
            f"[{c['document_title']} | chunk {c['chunk_index']}]\n{c['content']}"
            for c in citations
        )
        return {
            "query": input_data.query,
            "context": context,
            "citations": citations,
            "total": len(citations),
        }

    async def create_quiz(self, input_data: CreateQuizInput) -> Dict[str, Any]:
        """Create and persist a quiz set from current workspace documents."""
        from app.services.infrastructure.ai_providers.manager import current_user_id
        from app.services.study.study_practice_service import StudyPracticeService

        user_id_raw = current_user_id.get()
        if not user_id_raw:
            raise ValueError("Current user context is required to create a quiz")

        document_ids = [UUID(str(doc_id)) for doc_id in (input_data.document_ids or [])]
        quiz = await StudyPracticeService(self.session).create_quiz(
            workspace_id=self.workspace_id,
            user_id=UUID(str(user_id_raw)),
            title=input_data.title,
            topic=input_data.topic,
            count=input_data.count,
            document_ids=document_ids or None,
            model=input_data.model,
        )
        return {
            "id": str(quiz.id),
            "title": quiz.title,
            "question_count": len(quiz.questions_json or []),
            "source_mode": quiz.source_mode,
            "source_chunks": quiz.source_chunks_json or [],
            "generation": (quiz.meta_json or {}).get("generation"),
            "url": "/quiz",
        }

    async def create_flashcards(self, input_data: CreateFlashcardsInput) -> Dict[str, Any]:
        """Create and persist a flashcard deck from current workspace documents."""
        from app.services.infrastructure.ai_providers.manager import current_user_id
        from app.services.study.study_practice_service import StudyPracticeService

        user_id_raw = current_user_id.get()
        if not user_id_raw:
            raise ValueError("Current user context is required to create flashcards")

        document_ids = [UUID(str(doc_id)) for doc_id in (input_data.document_ids or [])]
        deck = await StudyPracticeService(self.session).create_flashcards(
            workspace_id=self.workspace_id,
            user_id=UUID(str(user_id_raw)),
            title=input_data.title,
            topic=input_data.topic,
            count=input_data.count,
            document_ids=document_ids or None,
            model=input_data.model,
        )
        return {
            "id": str(deck.id),
            "title": deck.title,
            "card_count": len(deck.cards_json or []),
            "source_mode": deck.source_mode,
            "source_chunks": deck.source_chunks_json or [],
            "generation": (deck.meta_json or {}).get("generation"),
            "url": "/flashcards",
        }

    async def create_study_artifact(
        self,
        input_data: CreateStudyArtifactInput,
        *,
        user_id: UUID,
        parent_trace_id: Optional[str] = None,
        conversation_id: Optional[UUID] = None,
        defer_dispatch: bool = False,
    ) -> Dict[str, Any]:
        """Create and enqueue the same durable run used by Transformations."""
        from app.services.study.study_transformation_service import StudyTransformationService

        config = {
            "artifact_type": input_data.artifact_type,
            "title": input_data.title,
            "instruction": input_data.instruction,
            "source_text": None,
            "document_ids": list(input_data.document_ids or []),
            "model": input_data.model,
            "count": input_data.count,
            "output_language": input_data.output_language,
            "multiple_choice_count": input_data.multiple_choice_count,
            "essay_count": input_data.essay_count,
            "summary_level": input_data.summary_level,
            "origin": "chat",
            "conversation_id": str(conversation_id) if conversation_id else None,
            "parent_trace_id": parent_trace_id,
        }
        service = StudyTransformationService(self.session)
        run, created = await service.create_run(
            workspace_id=self.workspace_id,
            user_id=user_id,
            config=config,
            idempotency_key=input_data.idempotency_key,
            commit=not defer_dispatch,
        )
        needs_dispatch = created or (str(run.status) == "QUEUED" and not run.celery_task_id)
        if needs_dispatch and not defer_dispatch:
            run = await service.enqueue(run)
        trace_id = str((run.runtime_metadata_json or {}).get("trace_id") or "")
        return {
            "run_id": str(run.id),
            "artifact_type": input_data.artifact_type,
            "title": input_data.title,
            "output_language": input_data.output_language,
            "status": str(run.status),
            "stage": run.step,
            "progress": int(run.progress or 0),
            "trace_id": trace_id,
            "created": created,
            "dispatch_deferred": bool(defer_dispatch and needs_dispatch),
            "result": dict(run.result_json or {}),
            "url": f"/transformations?tab={input_data.artifact_type}&run={run.id}",
        }


# =============================================================================
# TOOL REGISTRY (OpenAI Format)
# =============================================================================

def get_tools_definitions() -> List[Dict[str, Any]]:
    """
    Lấy định nghĩa tools theo format OpenAI function calling.
    
    Returns:
        Danh sách định nghĩa tools
    """
    return [
        {
            "type": "function",
            "function": {
                "name": "count_documents",
                "description": "Đếm số lượng tài liệu trong workspace. Dùng khi người dùng hỏi 'có bao nhiêu tài liệu', 'đếm số file', 'tổng số documents'.",
                "parameters": CountDocumentsInput.model_json_schema()
            }
        },
        {
            "type": "function",
            "function": {
                "name": "list_documents",
                "description": "Liệt kê danh sách tài liệu với thông tin chi tiết. Dùng khi người dùng hỏi 'liệt kê file', 'danh sách tài liệu', 'có những file nào'.",
                "parameters": ListDocumentsInput.model_json_schema()
            }
        },
        {
            "type": "function",
            "function": {
                "name": "search_documents",
                "description": "Tìm tài liệu theo metadata như tên, loại file, tag, trạng thái.",
                "parameters": SearchDocumentsInput.model_json_schema()
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_document_info",
                "description": "Lấy metadata chi tiết của một tài liệu theo id hoặc tên gần đúng.",
                "parameters": GetDocumentInfoInput.model_json_schema()
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_recent_documents",
                "description": "Liệt kê tài liệu được upload gần đây.",
                "parameters": RecentDocumentsInput.model_json_schema()
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_document_stats",
                "description": "Thống kê số tài liệu theo trạng thái và tổng số chunks.",
                "parameters": DocumentStatsInput.model_json_schema()
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_document_chunks",
                "description": "Lấy chunks của một tài liệu để đưa vào RAG context.",
                "parameters": GetDocumentChunksInput.model_json_schema()
            }
        },
        {
            "type": "function",
            "function": {
                "name": "search_document_content",
                "description": "Tìm nội dung chunk trong workspace để đưa vào RAG context.",
                "parameters": SearchDocumentContentInput.model_json_schema()
            }
        },
        {
            "type": "function",
            "function": {
                "name": "create_quiz",
                "description": "Tạo bộ quiz ôn tập và lưu vào DB từ tài liệu trong workspace.",
                "parameters": CreateQuizInput.model_json_schema()
            }
        },
        {
            "type": "function",
            "function": {
                "name": "create_flashcards",
                "description": "Tạo bộ flashcard ôn tập và lưu vào DB từ tài liệu trong workspace.",
                "parameters": CreateFlashcardsInput.model_json_schema()
            }
        },
        {
            "type": "function",
            "function": {
                "name": "create_study_artifact",
                "description": "Queue a durable source-grounded learning artifact such as a summary, quiz, flashcards, mind map, study plan, mock exam, podcast, or annotated reading.",
                "parameters": CreateStudyArtifactInput.model_json_schema(),
            },
        },
    ]


# =============================================================================
# TOOL EXECUTOR
# =============================================================================

async def execute_tool(
    tool_name: str,
    arguments: Dict[str, Any],
    session: AsyncSession,
    workspace_id: UUID,
    *,
    user_id: Optional[UUID] = None,
    parent_trace_id: Optional[str] = None,
    conversation_id: Optional[UUID] = None,
    defer_side_effects: bool = False,
) -> Dict[str, Any]:
    """
    Thực thi một tool theo tên.
    
    Args:
        tool_name: Tên tool cần thực thi
        arguments: Arguments cho tool (sẽ được validate)
        session: Database session
        workspace_id: Workspace ID
        
    Returns:
        Kết quả thực thi tool
        
    Raises:
        ValueError: Nếu tool không tìm thấy hoặc validation thất bại
    """
    from sqlalchemy import select
    from app.db.models import WorkspaceUser, Document

    if not user_id:
        raise PermissionError("User context is required for tool execution")
    membership = (await session.execute(select(WorkspaceUser.workspace_id).where(
        WorkspaceUser.workspace_id == workspace_id, WorkspaceUser.user_id == user_id,
    ))).scalar_one_or_none()
    if membership is None:
        raise PermissionError("Workspace access denied")
    selected = arguments.get("document_ids")
    if selected is not None:
        ids = {UUID(str(value)) for value in selected}
        permitted = set((await session.execute(select(Document.id).where(
            Document.workspace_id == workspace_id, Document.id.in_(ids),
            Document.status.not_in(HIDDEN_DOCUMENT_STATUSES),
        ))).scalars().all())
        if permitted != ids:
            raise PermissionError("Selected learning materials are unavailable")
        if not ids and tool_name in {"create_study_artifact", "create_quiz", "create_flashcards"}:
            raise ValueError("Select learning materials before creating a task")

    # Keep old names callable, but always create the durable shared-viewer artifact.
    if tool_name in {"create_quiz", "create_flashcards"}:
        import hashlib
        import json
        kind = "quiz" if tool_name == "create_quiz" else "flashcards"
        from app.services.tools.tool_presentation import study_title
        language = arguments.get("output_language", "vi")
        identity = json.dumps({"user": str(user_id), "conversation": str(conversation_id), "kind": kind, "args": arguments}, sort_keys=True)
        arguments = {
            **arguments, "artifact_type": kind,
            "title": arguments.get("title") or study_title(kind, language),
            "instruction": arguments.get("instruction") or arguments.get("topic") or study_title(kind, language),
            "idempotency_key": arguments.get("idempotency_key") or "chat-study-" + hashlib.sha256(identity.encode()).hexdigest()[:48],
        }
        tool_name = "create_study_artifact"
    service = ToolsServiceV2(session, workspace_id)
    
    if tool_name == "count_documents":
        input_data = CountDocumentsInput(**arguments)
        result = await service.count_documents(input_data)
        return result.model_dump(mode="json")
    
    elif tool_name == "list_documents":
        input_data = ListDocumentsInput(**arguments)
        result = await service.list_documents(input_data)
        return result.model_dump(mode="json")

    elif tool_name == "search_documents":
        input_data = SearchDocumentsInput(**arguments)
        return await service.search_documents(input_data)

    elif tool_name == "get_document_info":
        input_data = GetDocumentInfoInput(**arguments)
        return await service.get_document_info(input_data)

    elif tool_name == "get_recent_documents":
        input_data = RecentDocumentsInput(**arguments)
        return await service.get_recent_documents(input_data)

    elif tool_name == "get_document_stats":
        input_data = DocumentStatsInput(**arguments)
        return await service.get_document_stats(input_data)

    elif tool_name == "get_document_chunks":
        input_data = GetDocumentChunksInput(**arguments)
        return await service.get_document_chunks(input_data)

    elif tool_name == "search_document_content":
        input_data = SearchDocumentContentInput(**arguments)
        return await service.search_document_content(input_data)

    elif tool_name == "create_quiz":
        input_data = CreateQuizInput(**arguments)
        return await service.create_quiz(input_data)

    elif tool_name == "create_flashcards":
        input_data = CreateFlashcardsInput(**arguments)
        return await service.create_flashcards(input_data)

    elif tool_name == "create_study_artifact":
        if not user_id:
            raise ValueError("Current user context is required to create a study artifact")
        input_data = CreateStudyArtifactInput(**arguments)
        return await service.create_study_artifact(
            input_data,
            user_id=user_id,
            parent_trace_id=parent_trace_id,
            conversation_id=conversation_id,
            defer_dispatch=defer_side_effects,
        )
    
    else:
        raise ValueError(f"Tool không rõ: {tool_name}")
