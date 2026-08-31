"""
Production-Ready Tools Service sử dụng Pydantic + FastAPI patterns.

Phiên bản này sử dụng:
- Pydantic cho validation
- Lazy imports để tối ưu hiệu năng
- Dependency injection pattern
- Type safety
"""
import logging
from typing import Dict, Any, Optional, List
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


# =============================================================================
# TOOL SCHEMAS (Pydantic Models)
# =============================================================================

class CountDocumentsInput(BaseModel):
    """Input schema cho count_documents tool."""
    status: Optional[str] = Field(default="READY", description="Lọc theo status")
    tags: Optional[List[str]] = Field(default=None, description="Lọc theo tags")


class CountDocumentsOutput(BaseModel):
    """Output schema cho count_documents tool."""
    total: int
    status_filter: str
    tags_filter: List[str]
    workspace_id: str


class ListDocumentsInput(BaseModel):
    """Input schema cho list_documents tool."""
    limit: int = Field(default=50, ge=1, le=100, description="Số documents tối đa trả về")
    status: Optional[str] = Field(default="READY", description="Lọc theo status")
    tags: Optional[List[str]] = Field(default=None, description="Lọc theo tags")


class DocumentInfo(BaseModel):
    """Thông tin document."""
    id: str
    title: str
    status: str
    created_at: datetime
    tags: List[str]
    chunk_count: int


class ListDocumentsOutput(BaseModel):
    """Output schema cho list_documents tool."""
    documents: List[DocumentInfo]
    total: int
    limit: int


class SearchDocumentsInput(BaseModel):
    """Input schema cho search_documents metadata tool."""
    query: str = Field(default="", description="Search term for title/tags/status/doc type")
    limit: int = Field(default=10, ge=1, le=50)
    status: Optional[str] = Field(default="all")
    tags: Optional[List[str]] = None


class GetDocumentInfoInput(BaseModel):
    """Input schema cho get_document_info tool."""
    document_id: Optional[str] = None
    title: Optional[str] = None


class GetDocumentChunksInput(BaseModel):
    """Input schema cho get_document_chunks context tool."""
    document_id: Optional[str] = None
    title: Optional[str] = None
    limit: int = Field(default=8, ge=1, le=30)
    offset: int = Field(default=0, ge=0)


class SearchDocumentContentInput(BaseModel):
    """Input schema cho search_document_content context tool."""
    query: str
    limit: int = Field(default=8, ge=1, le=30)
    document_ids: Optional[List[str]] = None
    tags: Optional[List[str]] = None


class RecentDocumentsInput(BaseModel):
    """Input schema cho get_recent_documents tool."""
    limit: int = Field(default=10, ge=1, le=50)
    status: Optional[str] = Field(default="all")


class DocumentStatsInput(BaseModel):
    """Input schema cho get_document_stats tool."""
    tags: Optional[List[str]] = None


class CreateQuizInput(BaseModel):
    """Create a persisted quiz set from workspace documents."""
    title: Optional[str] = None
    topic: Optional[str] = None
    count: int = Field(default=8, ge=3, le=20)
    document_ids: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    model: Optional[str] = None


class CreateFlashcardsInput(BaseModel):
    """Create a persisted flashcard deck from workspace documents."""
    title: Optional[str] = None
    topic: Optional[str] = None
    count: int = Field(default=10, ge=3, le=30)
    document_ids: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    model: Optional[str] = None


class CreateStudyArtifactInput(BaseModel):
    """Queue any durable Study/Transformations artifact from Chat."""
    artifact_type: str
    title: str
    instruction: str
    count: int = Field(default=8, ge=1, le=40)
    document_ids: Optional[List[str]] = None
    tags: Optional[List[str]] = None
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
            tags=doc.tags or [],
            chunk_count=await self._count_chunks_for_document(doc.id),
        )

    async def _find_document(
        self,
        document_id: Optional[str] = None,
        title: Optional[str] = None,
    ):
        from sqlalchemy import select

        models = self._get_models()
        Document = models["Document"]

        query = select(Document).where(Document.workspace_id == self.workspace_id)
        if document_id:
            try:
                query = query.where(Document.id == UUID(str(document_id)))
            except (TypeError, ValueError):
                return None
        elif title:
            query = query.where(Document.title.ilike(f"%{title.strip()}%"))
        else:
            return None

        result = await self.session.execute(query.order_by(Document.created_at.desc()).limit(1))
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
        
        # Áp dụng status filter
        if input_data.status and input_data.status != "all":
            query = query.where(Document.status == input_data.status)
        
        # Áp dụng tags filter
        if input_data.tags:
            query = query.where(Document.tags.overlap(input_data.tags))
        
        # Thực thi
        result = await self.session.execute(query)
        count = result.scalar() or 0
        
        return CountDocumentsOutput(
            total=count,
            status_filter=input_data.status or "all",
            tags_filter=input_data.tags or [],
            workspace_id=str(self.workspace_id)
        )
    
    async def list_documents(
        self,
        input_data: ListDocumentsInput
    ) -> ListDocumentsOutput:
        """
        Liệt kê documents trong workspace.
        
        Args:
            input_data: Input parameters đã được validate
            
        Returns:
            ListDocumentsOutput với danh sách document
        """
        from sqlalchemy import select, desc
        
        models = self._get_models()
        Document = models['Document']
        
        # Build query
        query = select(Document).where(
            Document.workspace_id == self.workspace_id
        )
        
        # Áp dụng filters
        if input_data.status and input_data.status != "all":
            query = query.where(Document.status == input_data.status)
        
        if input_data.tags:
            query = query.where(Document.tags.overlap(input_data.tags))
        
        # Sắp xếp và giới hạn
        query = query.order_by(desc(Document.created_at)).limit(input_data.limit)
        
        # Thực thi
        result = await self.session.execute(query)
        documents = result.scalars().all()
        
        # Lấy số lượng chunks
        doc_infos = []
        for doc in documents:
            doc_infos.append(DocumentInfo(
                id=str(doc.id),
                title=doc.title,
                status=doc.status,
                created_at=doc.created_at,
                tags=doc.tags or [],
                chunk_count=await self._count_chunks_for_document(doc.id)
            ))
        
        return ListDocumentsOutput(
            documents=doc_infos,
            total=len(doc_infos),
            limit=input_data.limit
        )

    async def search_documents(self, input_data: SearchDocumentsInput) -> Dict[str, Any]:
        """Search document metadata in the current workspace."""
        from sqlalchemy import select, or_, desc

        models = self._get_models()
        Document = models["Document"]

        query = select(Document).where(Document.workspace_id == self.workspace_id)
        if input_data.status and input_data.status != "all":
            query = query.where(Document.status == input_data.status)
        if input_data.tags:
            query = query.where(Document.tags.overlap(input_data.tags))
        if input_data.query.strip():
            term = f"%{input_data.query.strip()}%"
            query = query.where(or_(
                Document.title.ilike(term),
                Document.doc_type.ilike(term),
                Document.status.ilike(term),
                Document.source.ilike(term),
            ))

        result = await self.session.execute(
            query.order_by(desc(Document.created_at)).limit(input_data.limit)
        )
        documents = [await self._document_to_info(doc) for doc in result.scalars().all()]
        return {
            "documents": [doc.model_dump(mode="json") for doc in documents],
            "total": len(documents),
            "query": input_data.query,
            "limit": input_data.limit,
        }

    async def get_document_info(self, input_data: GetDocumentInfoInput) -> Dict[str, Any]:
        """Get metadata for one document by id or fuzzy title."""
        doc = await self._find_document(input_data.document_id, input_data.title)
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
        """Return recently uploaded documents."""
        from sqlalchemy import select, desc

        models = self._get_models()
        Document = models["Document"]

        query = select(Document).where(Document.workspace_id == self.workspace_id)
        if input_data.status and input_data.status != "all":
            query = query.where(Document.status == input_data.status)

        result = await self.session.execute(
            query.order_by(desc(Document.created_at)).limit(input_data.limit)
        )
        documents = [await self._document_to_info(doc) for doc in result.scalars().all()]
        return {
            "documents": [doc.model_dump(mode="json") for doc in documents],
            "total": len(documents),
            "limit": input_data.limit,
        }

    async def get_document_stats(self, input_data: DocumentStatsInput) -> Dict[str, Any]:
        """Return document and chunk status stats for the workspace."""
        from sqlalchemy import select, func

        models = self._get_models()
        Document = models["Document"]
        DocumentVersion = models["DocumentVersion"]
        Chunk = models["Chunk"]

        doc_query = select(Document.status, func.count(Document.id)).where(
            Document.workspace_id == self.workspace_id
        )
        if input_data.tags:
            doc_query = doc_query.where(Document.tags.overlap(input_data.tags))
        doc_query = doc_query.group_by(Document.status)

        status_result = await self.session.execute(doc_query)
        by_status = {status: count for status, count in status_result.all()}
        total_documents = sum(by_status.values())

        chunk_query = (
            select(func.count(Chunk.id))
            .join(DocumentVersion, Chunk.document_version_id == DocumentVersion.id)
            .join(Document, DocumentVersion.document_id == Document.id)
            .where(Document.workspace_id == self.workspace_id)
        )
        if input_data.tags:
            chunk_query = chunk_query.where(Document.tags.overlap(input_data.tags))
        chunk_result = await self.session.execute(chunk_query)

        return {
            "total_documents": total_documents,
            "by_status": by_status,
            "total_chunks": chunk_result.scalar() or 0,
            "tags_filter": input_data.tags or [],
            "workspace_id": str(self.workspace_id),
        }

    async def get_document_chunks(self, input_data: GetDocumentChunksInput) -> Dict[str, Any]:
        """Return chunks from one document as RAG context with citations."""
        from sqlalchemy import select

        models = self._get_models()
        DocumentVersion = models["DocumentVersion"]
        Chunk = models["Chunk"]

        doc = await self._find_document(input_data.document_id, input_data.title)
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
        citations = [
            {
                "chunk_id": str(chunk.id),
                "document_id": str(doc.id),
                "document_title": doc.title,
                "content": chunk.content or "",
                "score": 1.0,
                "page": chunk.page_start,
                "chunk_index": chunk.chunk_index,
                "section_title": chunk.section_title,
            }
            for chunk in chunks
        ]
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
        from sqlalchemy import select, desc

        models = self._get_models()
        Document = models["Document"]
        DocumentVersion = models["DocumentVersion"]
        Chunk = models["Chunk"]

        query = (
            select(Chunk, Document)
            .join(DocumentVersion, Chunk.document_version_id == DocumentVersion.id)
            .join(Document, DocumentVersion.document_id == Document.id)
            .where(Document.workspace_id == self.workspace_id)
            .where(Document.status.in_(["READY", "READY_BASIC", "READY_ENRICHED"]))
            .where(Chunk.content.ilike(f"%{input_data.query.strip()}%"))
        )
        if input_data.document_ids:
            query = query.where(Document.id.in_([UUID(str(d)) for d in input_data.document_ids]))
        if input_data.tags:
            query = query.where(Document.tags.overlap(input_data.tags))

        result = await self.session.execute(
            query.order_by(desc(Chunk.importance_score), Chunk.chunk_index.asc()).limit(input_data.limit)
        )
        rows = result.all()
        citations = [
            {
                "chunk_id": str(chunk.id),
                "document_id": str(doc.id),
                "document_title": doc.title,
                "content": chunk.content or "",
                "score": float(chunk.importance_score or 0.5),
                "page": chunk.page_start,
                "chunk_index": chunk.chunk_index,
                "section_title": chunk.section_title,
            }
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
            tags=input_data.tags,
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
            tags=input_data.tags,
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
    ) -> Dict[str, Any]:
        """Create and enqueue the same durable run used by Transformations."""
        from app.services.study.study_transformation_service import StudyTransformationService

        config = {
            "artifact_type": input_data.artifact_type,
            "title": input_data.title,
            "instruction": input_data.instruction,
            "source_text": None,
            "document_ids": list(input_data.document_ids or []),
            "tags": list(input_data.tags or []),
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
        )
        if created:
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


def format_tool_answer(tool_name: str, result: Dict[str, Any]) -> str:
    """Render a user-facing answer for a real tool execution result."""
    if tool_name == "count_documents":
        return (
            f"Có tổng cộng **{result['total']} tài liệu** trong kho.\n\n"
            f"- Trạng thái: {result['status_filter']}\n"
            f"- Workspace: {result['workspace_id']}"
        )

    if tool_name == "list_documents":
        answer = f"Danh sách {result['total']} tài liệu:\n\n"
        for i, doc in enumerate(result["documents"], 1):
            tags = ", ".join(doc["tags"]) if doc["tags"] else "Không có"
            answer += (
                f"{i}. **{doc['title']}**\n"
                f"   - Trạng thái: {doc['status']}\n"
                f"   - Chunks: {doc['chunk_count']}\n"
                f"   - Tags: {tags}\n\n"
            )
        return answer

    if tool_name == "search_documents":
        answer = f"Tìm thấy {result['total']} tài liệu"
        if result.get("query"):
            answer += f" cho truy vấn **{result['query']}**"
        answer += ":\n\n"
        for i, doc in enumerate(result["documents"], 1):
            tags = ", ".join(doc["tags"]) if doc["tags"] else "Không có"
            answer += (
                f"{i}. **{doc['title']}**\n"
                f"   - Trạng thái: {doc['status']}\n"
                f"   - Chunks: {doc['chunk_count']}\n"
                f"   - Tags: {tags}\n\n"
            )
        return answer

    if tool_name == "get_document_info":
        if not result.get("found"):
            return "Không tìm thấy tài liệu phù hợp trong workspace hiện tại."
        doc = result["document"]
        tags = ", ".join(doc["tags"]) if doc["tags"] else "Không có"
        headings = ", ".join(doc.get("main_headings") or []) or "Không có"
        summary = doc.get("summary") or "Chưa có tóm tắt."
        return (
            f"**{doc['title']}**\n\n"
            f"- Trạng thái: {doc['status']}\n"
            f"- Loại: {doc.get('doc_type')}\n"
            f"- Nguồn: {doc.get('source')}\n"
            f"- Tags: {tags}\n"
            f"- Số chunks: {doc['chunk_count']}\n"
            f"- Tiêu đề chính: {headings}\n\n"
            f"Tóm tắt: {summary}"
        )

    if tool_name == "get_recent_documents":
        answer = f"{result['total']} tài liệu mới nhất:\n\n"
        for i, doc in enumerate(result["documents"], 1):
            answer += (
                f"{i}. **{doc['title']}**\n"
                f"   - Trạng thái: {doc['status']}\n"
                f"   - Chunks: {doc['chunk_count']}\n"
                f"   - Ngày tạo: {doc['created_at']}\n\n"
            )
        return answer

    if tool_name == "get_document_stats":
        status_lines = "\n".join(
            f"- {status}: {count}" for status, count in sorted(result["by_status"].items())
        ) or "- Chưa có tài liệu"
        return (
            f"Thống kê kho tài liệu:\n\n"
            f"- Tổng tài liệu: **{result['total_documents']}**\n"
            f"- Tổng chunks: **{result['total_chunks']}**\n\n"
            f"Theo trạng thái:\n{status_lines}"
        )

    if tool_name == "create_quiz":
        return (
            f"Đã tạo bộ quiz **{result['title']}** với **{result['question_count']} câu hỏi**.\n\n"
            f"- Nguồn: {result.get('source_mode')}\n"
            f"- Cách sinh: {result.get('generation') or 'unknown'}\n"
            f"- Mở trang Quiz để làm bài: `{result.get('url', '/quiz')}`"
        )

    if tool_name == "create_flashcards":
        return (
            f"Đã tạo bộ flashcard **{result['title']}** với **{result['card_count']} thẻ**.\n\n"
            f"- Nguồn: {result.get('source_mode')}\n"
            f"- Cách sinh: {result.get('generation') or 'unknown'}\n"
            f"- Mở trang Flashcard để ôn tập: `{result.get('url', '/flashcards')}`"
        )

    if tool_name == "create_study_artifact":
        is_english = str(result.get("output_language") or "vi").lower() == "en"
        title = str(result.get("title") or ("Learning material" if is_english else "Nội dung học tập"))
        status = str(result.get("status") or "QUEUED").upper()
        url = str(result.get("url") or "/transformations")
        if is_english:
            if status == "DONE":
                return f"**{title}** is ready. You can [start learning now]({url})."
            if status in {"ERROR", "CANCELED"}:
                return (
                    f"I couldn't finish **{title}**. Open [Study Tools]({url}) "
                    "to review the details or try again."
                )
            return (
                f"I'm creating **{title}** from your selected learning materials. "
                f"You can keep chatting; the result will appear in [Study Tools]({url}) when it is ready."
            )
        if status == "DONE":
            return f"**{title}** đã sẵn sàng. Bạn có thể [học ngay]({url})."
        if status in {"ERROR", "CANCELED"}:
            return (
                f"Mình chưa thể hoàn thành **{title}**. "
                f"Bạn có thể mở [Công cụ học tập]({url}) để xem chi tiết hoặc thử lại."
            )
        return (
            f"Mình đang tạo **{title}** từ học liệu bạn đã chọn. "
            f"Bạn có thể tiếp tục trò chuyện; khi hoàn tất, kết quả sẽ xuất hiện trong "
            f"[Công cụ học tập]({url})."
        )

    raise ValueError(f"Không có formatter cho tool: {tool_name}")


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
        )
    
    else:
        raise ValueError(f"Tool không rõ: {tool_name}")
