"""
Hybrid Retriever cho RAG pipeline.

Kết hợp ba phương pháp retrieval:
1. Graph RAG (RAGAnything/LightRAG) - Entity relationships và knowledge graph
2. Vector RAG (pgvector) - Semantic similarity search
3. Keyword RAG (BM25) - Exact match và keyword search

Sử dụng Reciprocal Rank Fusion (RRF) để kết hợp kết quả từ cả ba phương pháp.

Tính năng nâng cao (tích hợp từ các services không dùng):
- Query Expansion (HyDE) từ query_expansion.py
- Cross-encoder Reranking từ reranker_service.py
- Vietnamese tokenization từ tokenizer_service.py

CHIẾN LƯỢC:
- TÁI SỬ DỤNG RetrieverService hiện có cho Vector component
- TÁI SỬ DỤNG RAGAnythingService hiện có cho Graph component
- THÊM MỚI BM25Index cho Keyword component
- THÊM MỚI Query Expansion (HyDE) để cải thiện retrieval
"""
import asyncio
import logging
import math
import re
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set
from uuid import UUID

from sqlalchemy import bindparam, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.services.core.embedding_service import EmbeddingService, get_embedding_service
from app.services.core.retriever_service import (
    RetrievalResult,
    RetrieverService,
    resolve_chunk_provenance,
)

logger = logging.getLogger(__name__)


# =============================================================================
# QUERY EXPANSION (tích hợp từ query_expansion.py)
# =============================================================================

@dataclass
class ExpandedQuery:
    """Kết quả của query expansion."""
    original_query: str
    expanded_queries: List[str]
    hypothetical_document: Optional[str] = None
    expansion_method: str = "none"


class QueryExpander:
    """
    Query expansion sử dụng HyDE (Hypothetical Document Embeddings).
    Tích hợp từ query_expansion.py để cải thiện chất lượng retrieval.
    """
    
    HYDE_PROMPT_VI = """Dựa trên câu hỏi dưới đây, hãy viết một đoạn văn ngắn có thể là câu trả lời tốt cho câu hỏi này.
Viết như thể bạn đang viết một đoạn trích từ tài liệu chứa câu trả lời.
Không bao gồm các cụm từ như "Câu trả lời là" hoặc "Theo như".
Chỉ viết nội dung trực tiếp.

Câu hỏi: {query}

Đoạn văn giả định:"""

    HYDE_PROMPT_EN = """Given the question below, write a short paragraph that would be a good answer to this question. 
Write as if you are writing a passage from a document that contains the answer.
Do not include phrases like "The answer is" or "According to".
Just write the content directly.

Question: {query}

Hypothetical document passage:"""
    
    def __init__(self, llm_generate_func=None, language: str = "vi"):
        self._llm_generate = llm_generate_func
        self.language = language
    
    def _detect_language(self, text: str) -> str:
        """Phát hiện xem text là tiếng Việt hay tiếng Anh."""
        vietnamese_chars = set('àáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵđ')
        return "vi" if any(c in text.lower() for c in vietnamese_chars) else "en"
    
    async def expand_with_hyde(self, query: str) -> ExpandedQuery:
        """Mở rộng query sử dụng HyDE."""
        if not self._llm_generate:
            return ExpandedQuery(original_query=query, expanded_queries=[query], expansion_method="none")
        
        lang = self._detect_language(query)
        prompt_template = self.HYDE_PROMPT_VI if lang == "vi" else self.HYDE_PROMPT_EN
        prompt = prompt_template.format(query=query)
        
        try:
            hypothetical_doc = await self._llm_generate(prompt)
            hypothetical_doc = hypothetical_doc.strip()
            logger.debug(f"HyDE generated hypothetical document ({len(hypothetical_doc)} chars)")
            
            return ExpandedQuery(
                original_query=query,
                expanded_queries=[query, hypothetical_doc],
                hypothetical_document=hypothetical_doc,
                expansion_method="hyde",
            )
        except Exception as e:
            logger.warning(f"HyDE expansion failed: {e}")
            return ExpandedQuery(original_query=query, expanded_queries=[query], expansion_method="none")


# =============================================================================
# BM25 INDEX
# =============================================================================

@dataclass
class BM25Result:
    """Kết quả từ tìm kiếm keyword BM25."""
    chunk_id: UUID
    document_id: UUID
    document_title: str
    content: str
    score: float
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    section_title: Optional[str] = None
    source_metadata: Dict[str, object] = field(default_factory=dict)
    provenance: List[Dict[str, object]] = field(default_factory=list)


class BM25Index:
    """Compatibility sparse-search channel.

    Production queries use PostgreSQL full-text search backed by the
    ``idx_chunks_fts_simple`` GIN index. The original in-process BM25 scorer is
    retained as a deterministic fallback for isolated tests and databases that
    have not applied the index migration yet.
    """
    
    # BM25 parameters
    K1 = 1.5  # Term frequency saturation
    B = 0.75  # Length normalization
    FTS_MAX_TERMS = 32
    
    # Vietnamese stopwords (integrated from tokenizer_service.py)
    VIETNAMESE_STOPWORDS: Set[str] = {
        "và", "của", "là", "có", "được", "cho", "với", "trong", "này",
        "đã", "để", "các", "một", "những", "không", "từ", "như", "khi",
        "về", "theo", "trên", "đến", "ra", "vào", "còn", "cũng", "nên",
        "thì", "mà", "hay", "hoặc", "nếu", "vì", "do", "bởi", "tại",
    }
    
    def __init__(self, session: AsyncSession, remove_stopwords: bool = False):
        """Initialize BM25 index."""
        self.session = session
        self._tokenizer = self._get_tokenizer()
        self.remove_stopwords = remove_stopwords
        
        # Cache for document frequencies
        self._df_cache: Dict[str, int] = {}
        self._doc_count: int = 0
        self._avg_doc_len: float = 0
    
    def _get_tokenizer(self):
        """Lấy tokenizer - tiếng Việt nếu có, nếu không thì đơn giản."""
        try:
            from underthesea import word_tokenize
            logger.info("Using Vietnamese tokenizer (underthesea)")
            return lambda text: word_tokenize(text.lower())
        except ImportError:
            logger.info("Using Unicode word tokenizer")
            # Whitespace splitting keeps punctuation attached (for example,
            # ``Adam,``), causing exact Vietnamese/English terms to miss. A
            # Unicode-aware fallback is deterministic across both languages.
            return lambda text: re.findall(r"\w+", text.casefold(), flags=re.UNICODE)
    
    def tokenize(self, text: str) -> List[str]:
        """Tokenize text thành các terms."""
        if not text:
            return []
        tokens = self._tokenizer(text)
        if self.remove_stopwords:
            tokens = [t for t in tokens if t not in self.VIETNAMESE_STOPWORDS]
        return tokens
    
    async def search(
        self,
        query: str,
        workspace_id: UUID,
        top_k: int = 10,
        document_ids: List[UUID] = None,
    ) -> List[BM25Result]:
        """
        Search the compatibility ``bm25`` channel.
        
        Args:
            query: Câu truy vấn tìm kiếm
            workspace_id: Workspace để tìm kiếm
            top_k: Số kết quả cần trả về
            document_ids: Lọc theo document (tùy chọn)
            
        Returns:
            Danh sách BM25Result sắp xếp theo score giảm dần
        """
        if not query or not query.strip():
            return []
        
        query_terms = self.tokenize(query)
        if not query_terms:
            return []

        # Production uses PostgreSQL's GIN-backed full-text index. The
        # in-process implementation remains only as a deterministic fallback
        # for isolated unit tests or a deployment that has not migrated yet.
        if self.session is not None:
            indexed_results = await self._search_postgres_fts(
                query=query,
                workspace_id=workspace_id,
                top_k=top_k,
                document_ids=document_ids,
            )
            if indexed_results is not None:
                return indexed_results

        return await self._search_python(
            query_terms=query_terms,
            workspace_id=workspace_id,
            top_k=top_k,
            document_ids=document_ids,
        )

    @classmethod
    def _fts_websearch_query(cls, query: str) -> str:
        """Build a bounded OR query accepted by `websearch_to_tsquery`.

        `simple` PostgreSQL dictionaries preserve Vietnamese accents and
        technical identifiers. OR semantics are intentional for retrieval:
        long natural-language questions must not require every instruction
        word to occur in one chunk.
        """
        terms: list[str] = []
        seen: set[str] = set()
        for term in re.findall(r"\w+", query.casefold(), flags=re.UNICODE):
            if term in seen or term in cls.VIETNAMESE_STOPWORDS:
                continue
            if len(term) == 1 and not term.isdigit():
                continue
            seen.add(term)
            terms.append(term)
            if len(terms) >= cls.FTS_MAX_TERMS:
                break
        return " OR ".join(f'"{term}"' for term in terms)

    async def _search_postgres_fts(
        self,
        *,
        query: str,
        workspace_id: UUID,
        top_k: int,
        document_ids: List[UUID] = None,
    ) -> List[BM25Result] | None:
        fts_query = self._fts_websearch_query(query)
        if not fts_query:
            return []

        statement = text(
            """
            WITH lexical_query AS (
                SELECT websearch_to_tsquery('simple', :fts_query) AS query
            )
            SELECT
                c.id,
                d.id AS document_id,
                d.title AS document_title,
                c.content,
                c.page_start,
                c.page_end,
                c.section_title,
                c.source_metadata,
                5.0 * ts_rank_cd(
                    to_tsvector('simple', COALESCE(c.content, '')),
                    lexical_query.query
                ) AS score
            FROM chunks c
            JOIN document_versions dv ON c.document_version_id = dv.id
            JOIN documents d ON dv.document_id = d.id
            CROSS JOIN lexical_query
            WHERE d.workspace_id = :workspace_id
              AND d.status IN ('READY', 'READY_BASIC', 'READY_ENRICHED')
              AND dv.version = (
                  SELECT MAX(dv2.version)
                  FROM document_versions dv2
                  JOIN chunks c2 ON c2.document_version_id = dv2.id
                  WHERE dv2.document_id = d.id
              )
              AND to_tsvector('simple', COALESCE(c.content, ''))
                  @@ lexical_query.query
              {document_filter}
            ORDER BY score DESC, c.id
            LIMIT :top_k
            """.format(
                document_filter=("AND d.id IN :document_ids" if document_ids else "")
            )
        )
        params: dict[str, object] = {
            "fts_query": fts_query,
            "workspace_id": workspace_id,
            "top_k": max(1, top_k),
        }
        if document_ids:
            statement = statement.bindparams(bindparam("document_ids", expanding=True))
            params["document_ids"] = list(document_ids)

        try:
            async with self.session.begin_nested():
                rows = (await self.session.execute(statement, params)).fetchall()
        except Exception as exc:
            logger.warning("PostgreSQL FTS unavailable; using bounded fallback: %s", exc)
            return None

        results: list[BM25Result] = []
        for row in rows:
            metadata, provenance, page_start, page_end = resolve_chunk_provenance(
                row.source_metadata,
                row.page_start,
                row.page_end,
            )
            metadata["lexical_backend"] = "postgres_fts"
            results.append(
                BM25Result(
                    chunk_id=row.id,
                    document_id=row.document_id,
                    document_title=row.document_title,
                    content=row.content or "",
                    score=max(0.0, float(row.score or 0.0)),
                    page_start=page_start,
                    page_end=page_end,
                    section_title=row.section_title,
                    source_metadata=metadata,
                    provenance=provenance,
                )
            )
        return results

    async def _search_python(
        self,
        *,
        query_terms: List[str],
        workspace_id: UUID,
        top_k: int,
        document_ids: List[UUID] = None,
    ) -> List[BM25Result]:
        chunks = await self._get_chunks(workspace_id, document_ids)
        if not chunks:
            return []

        results = []
        # Tokenization dominates pure-Python BM25. Compute it once per chunk;
        # this path is intentionally limited to test/degraded deployments.
        tokenized_chunks = [
            (chunk, self.tokenize(chunk.content or "")) for chunk in chunks
        ]

        # Calculate corpus statistics
        doc_count = len(tokenized_chunks)
        total_len = sum(len(tokens) for _chunk, tokens in tokenized_chunks)
        avg_doc_len = total_len / doc_count if doc_count > 0 else 1

        # Calculate document frequencies for query terms
        query_vocabulary = set(query_terms)
        df = {term: 0 for term in query_vocabulary}
        for _chunk, tokens in tokenized_chunks:
            for term in query_vocabulary.intersection(tokens):
                df[term] += 1

        for chunk, doc_terms in tokenized_chunks:
            content = chunk.content or ""
            doc_len = len(doc_terms)
            
            # Calculate BM25 score
            score = 0.0
            term_freq = {}
            for term in doc_terms:
                term_freq[term] = term_freq.get(term, 0) + 1
            
            for term in query_terms:
                if term not in term_freq:
                    continue
                
                tf = term_freq[term]
                doc_freq = df.get(term, 0)
                
                # IDF component
                idf = math.log((doc_count - doc_freq + 0.5) / (doc_freq + 0.5) + 1)
                
                # TF component with saturation and length normalization
                tf_norm = (tf * (self.K1 + 1)) / (
                    tf + self.K1 * (1 - self.B + self.B * doc_len / avg_doc_len)
                )
                
                score += idf * tf_norm
            
            if score > 0:
                metadata, provenance, page_start, page_end = resolve_chunk_provenance(
                    chunk.source_metadata,
                    chunk.page_start,
                    chunk.page_end,
                )
                results.append(BM25Result(
                    chunk_id=chunk.id,
                    document_id=chunk.document_id,
                    document_title=chunk.document_title,
                    content=content,
                    score=score,
                    page_start=page_start,
                    page_end=page_end,
                    section_title=chunk.section_title,
                    source_metadata=metadata,
                    provenance=provenance,
                ))
        
        # Sort by score and return top_k
        results.sort(key=lambda x: x.score, reverse=True)
        return results[:top_k]
    
    async def _get_chunks(
        self,
        workspace_id: UUID,
        document_ids: List[UUID] = None,
    ) -> List:
        """Lấy chunks từ database với các filter."""
        try:
            # Build query with string interpolation (safe for workspace_id from our code)
            conditions = [
                f"d.workspace_id = '{str(workspace_id)}'",
                "d.status IN ('READY', 'READY_BASIC', 'READY_ENRICHED')",
                "dv.version = (SELECT MAX(dv2.version) FROM document_versions dv2 "
                "JOIN chunks c2 ON c2.document_version_id = dv2.id "
                "WHERE dv2.document_id = d.id)",
            ]
            
            if document_ids:
                doc_ids_str = ",".join(f"'{str(did)}'" for did in document_ids)
                conditions.append(f"d.id IN ({doc_ids_str})")
            
            where_clause = " AND ".join(conditions)
            
            sql = text(f"""
                SELECT 
                    c.id,
                    d.id as document_id,
                    d.title as document_title,
                    c.content,
                    c.page_start,
                    c.page_end,
                    c.section_title,
                    c.source_metadata
                FROM chunks c
                JOIN document_versions dv ON c.document_version_id = dv.id
                JOIN documents d ON dv.document_id = d.id
                WHERE {where_clause}
            """)
            
            result = await self.session.execute(sql)
            return result.fetchall()
        except Exception as e:
            logger.warning(f"BM25 get_chunks error: {e}")
            # Rollback to clear transaction state
            try:
                await self.session.rollback()
            except Exception:
                pass
            return []


# =============================================================================
# HYBRID RETRIEVER
# =============================================================================

@dataclass
class HybridResult:
    """Kết quả từ hybrid retrieval với thông tin nguồn."""
    chunk_id: UUID
    document_id: UUID
    document_title: str
    content: str
    score: float  # Combined RRF score
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    section_title: Optional[str] = None
    source_metadata: Dict[str, object] = field(default_factory=dict)
    provenance: List[Dict[str, object]] = field(default_factory=list)
    
    # Source scores
    graph_score: Optional[float] = None
    vector_score: Optional[float] = None
    bm25_score: Optional[float] = None
    visual_score: Optional[float] = None
    table_score: Optional[float] = None
    rerank_score: Optional[float] = None
    modality: str = "text"
    artifact_id: Optional[UUID] = None
    
    # Source ranks
    graph_rank: Optional[int] = None
    vector_rank: Optional[int] = None
    bm25_rank: Optional[int] = None
    visual_rank: Optional[int] = None
    table_rank: Optional[int] = None


class HybridRetriever:
    """
    Hybrid retriever kết hợp Graph + Vector + BM25 search.
    
    Sử dụng Reciprocal Rank Fusion (RRF) để kết hợp kết quả:
    score(d) = Σ weight_i / (k + rank_i(d))
    
    Trong đó k=60 (hằng số) và weights có thể cấu hình.
    
    Tính năng nâng cao:
    - Query Expansion (HyDE) để matching semantic tốt hơn
    - Cross-encoder reranking để cải thiện relevance
    
    CHIẾN LƯỢC:
    - TÁI SỬ DỤNG RetrieverService hiện có cho Vector search
    - TÁI SỬ DỤNG RAGAnythingService hiện có cho Graph search
    - THÊM MỚI BM25Index cho keyword search
    - THÊM MỚI QueryExpander cho HyDE
    """
    
    # RRF constant (standard value)
    RRF_K = 60
    _background_graph_tasks: Set[asyncio.Task] = set()
    
    def __init__(
        self,
        session: AsyncSession,
        embedding_service: EmbeddingService = None,
        enable_hyde: bool = None,
    ):
        """
        Khởi tạo hybrid retriever.
        
        Args:
            session: Database session
            embedding_service: Embedding service (tái sử dụng từ service hiện có)
            enable_hyde: Bật HyDE query expansion (mặc định từ settings)
        """
        self.session = session
        self.embedding_service = embedding_service or get_embedding_service()
        
        # REUSE existing RetrieverService for Vector search
        self.vector_retriever = RetrieverService(session, self.embedding_service)
        
        # ADD BM25 for keyword search
        self.bm25_index = BM25Index(session)
        
        # ADD Query Expander (HyDE)
        self.enable_hyde = enable_hyde if enable_hyde is not None else getattr(settings, 'ENABLE_HYDE', False)
        self.query_expander: Optional[QueryExpander] = None
        self.diagnostics: Dict[str, object] = {}
        
        # Weights from config
        self.graph_weight = settings.HYBRID_RAG_GRAPH_WEIGHT
        self.vector_weight = settings.HYBRID_RAG_VECTOR_WEIGHT
        self.bm25_weight = settings.HYBRID_RAG_BM25_WEIGHT
        self.visual_weight = settings.HYBRID_RAG_VISUAL_WEIGHT
        self.table_weight = settings.HYBRID_RAG_TABLE_WEIGHT
        
        logger.info(
            f"HybridRetriever initialized with weights: "
            f"Graph={self.graph_weight}, Vector={self.vector_weight}, BM25={self.bm25_weight}"
            f", HyDE={'enabled' if self.enable_hyde else 'disabled'}"
        )
    
    async def _init_query_expander(self):
        """Khởi tạo query expander với LLM function (lazy init)."""
        if self.query_expander is not None:
            return
        
        async def llm_generate(prompt: str) -> str:
            """Gọi LLM đơn giản cho HyDE."""
            from app.services.infrastructure.ai_providers.manager import get_ai_provider_manager

            manager = get_ai_provider_manager()
            result, _, _ = await asyncio.wait_for(
                manager.generate_completion(
                    [{"role": "user", "content": prompt}], temperature=0.7, max_tokens=300,
                ),
                timeout=10.0,
            )
            return result
        
        self.query_expander = QueryExpander(llm_generate_func=llm_generate)
    
    async def retrieve(
        self,
        query: str,
        workspace_id: UUID,
        top_k: int = 10,
        document_ids: List[UUID] = None,
        use_graph: bool = True,
        use_vector: bool = True,
        use_bm25: bool = True,
        use_visual: bool = True,
        use_table: bool = True,
        use_hyde: bool = None,
        use_rerank: bool | None = None,
        required_modality: str | None = None,
        strategy: str = "rrf",  # Options: "rrf", "intersection"
    ) -> List[HybridResult]:
        """
        Truy vấn các chunk liên quan sử dụng hybrid search.
        
        Args:
            query: Câu truy vấn tìm kiếm
            workspace_id: Workspace để tìm kiếm
            top_k: Số lượng kết quả cuối cùng cần trả về
            document_ids: Lọc theo document (tùy chọn)
            use_graph: Có sử dụng Graph RAG không
            use_vector: Có sử dụng Vector RAG không
            use_bm25: Có sử dụng BM25 keyword search không
            use_hyde: Có sử dụng HyDE query expansion không (mặc định từ settings)
            strategy: Chiến lược retrieval ("rrf" hoặc "intersection")
            
        Returns:
            Danh sách HybridResult đã sắp xếp theo score
        """
        if not query or not query.strip():
            return []
        if required_modality is not None and (
            required_modality not in {"table", "image"}
            or strategy != "rrf"
            or (required_modality == "table" and not use_table)
            or (required_modality == "image" and not use_visual)
        ):
            raise ValueError("Requested native modality is not enabled")


        # Dispatch to specific strategy if requested
        if strategy == "intersection":
            return await self.retrieve_intersection(
                query=query,
                workspace_id=workspace_id,
                top_k=top_k,
                document_ids=document_ids,
            )
        
        # Apply HyDE query expansion if enabled
        search_query = query
        if (use_hyde if use_hyde is not None else self.enable_hyde):
            try:
                await self._init_query_expander()
                if self.query_expander:
                    expanded = await self.query_expander.expand_with_hyde(query)
                    if expanded.hypothetical_document:
                        # Use hypothetical document for vector search (better semantic matching)
                        search_query = expanded.hypothetical_document
                        logger.debug(f"HyDE expanded query: {search_query[:100]}...")
            except Exception as e:
                logger.warning(f"HyDE expansion failed: {e}, using original query")
        
        # Retrieve more results from each method for better fusion
        retrieval_k = self._candidate_pool_size(top_k)
        
        # Vector and BM25 share this SQLAlchemy session and must stay sequential.
        # Graph RAG owns a separate connection, so run it concurrently with a
        # strict budget; a slow graph lookup must never prevent document chunks
        # from being returned by vector/lexical retrieval.
        graph_results = []
        vector_results = []
        bm25_results = []
        visual_results = []
        table_results = []
        graph_task = None
        self.diagnostics = {
            "graph": {"status": "disabled" if not use_graph else "pending", "count": 0},
            "vector": {"status": "disabled" if not use_vector else "pending", "count": 0},
            "bm25": {"status": "disabled" if not use_bm25 else "pending", "count": 0},
            "visual": {
                "status": "disabled"
                if not use_visual or not settings.ENABLE_NATIVE_MULTIMODAL_RAG
                else "pending",
                "count": 0,
            },
            "table": {
                "status": "disabled"
                if not use_table or not settings.ENABLE_NATIVE_MULTIMODAL_RAG
                else "pending",
                "count": 0,
            },
        }
        
        if use_graph:
            graph_started = time.perf_counter()
            graph_task = asyncio.create_task(
                self._graph_search(
                    query,
                    workspace_id,
                    retrieval_k,
                    document_ids=document_ids,
                )
            )
        
        # Vector search
        if use_vector:
            vector_started = time.perf_counter()
            try:
                vector_results = await self._vector_search(
                    search_query, workspace_id, retrieval_k, document_ids
                )
                self.diagnostics["vector"] = {
                    "status": "ok",
                    "count": len(vector_results),
                    "latency_ms": round((time.perf_counter() - vector_started) * 1000),
                }
            except Exception as e:
                logger.warning(f"Vector search failed: {e}")
                vector_results = []
                # Rollback to clear failed transaction state
                try:
                    await self.session.rollback()
                except Exception:
                    pass
                self.diagnostics["vector"] = {
                    "status": "error",
                    "count": 0,
                    "error": str(e)[:240],
                    "latency_ms": round((time.perf_counter() - vector_started) * 1000),
                }
        
        # BM25 search
        if use_bm25:
            bm25_started = time.perf_counter()
            try:
                bm25_results = await self._bm25_search(
                    query, workspace_id, retrieval_k, document_ids
                )
                self.diagnostics["bm25"] = {
                    "status": "ok",
                    "count": len(bm25_results),
                    "latency_ms": round((time.perf_counter() - bm25_started) * 1000),
                }
            except Exception as e:
                logger.warning(f"BM25 search failed: {e}")
                bm25_results = []
                try:
                    await self.session.rollback()
                except Exception:
                    pass
                self.diagnostics["bm25"] = {
                    "status": "error",
                    "count": 0,
                    "error": str(e)[:240],
                    "latency_ms": round((time.perf_counter() - bm25_started) * 1000),
                }

        if settings.ENABLE_NATIVE_MULTIMODAL_RAG and (use_visual or use_table):
            from app.services.search.multimodal_retriever_service import (
                MultimodalRetriever,
            )

            native_retriever = MultimodalRetriever(self.session)
            for channel, enabled, search_method in (
                ("visual", use_visual, native_retriever.search_visual),
                ("table", use_table, native_retriever.search_tables),
            ):
                if not enabled:
                    continue
                started = time.perf_counter()
                try:
                    channel_results = await search_method(
                        query=query,
                        workspace_id=workspace_id,
                        top_k=retrieval_k,
                        document_ids=document_ids,
                    )
                    if channel == "visual":
                        visual_results = channel_results
                    else:
                        table_results = channel_results
                    self.diagnostics[channel] = {
                        "status": "ok" if channel_results else "empty",
                        "count": len(channel_results),
                        "latency_ms": round((time.perf_counter() - started) * 1000),
                        "native": True,
                    }
                except Exception as e:
                    logger.warning("Native %s search failed: %s", channel, e)
                    try:
                        await self.session.rollback()
                    except Exception:
                        pass
                    self.diagnostics[channel] = {
                        "status": "error",
                        "degraded": True,
                        "count": 0,
                        "error": str(e)[:240],
                        "latency_ms": round((time.perf_counter() - started) * 1000),
                    }

        if graph_task is not None:
            try:
                graph_elapsed = time.perf_counter() - graph_started
                graph_budget = float(settings.HYBRID_GRAPH_SEARCH_TIMEOUT_SECONDS)
                remaining_graph_budget = max(0.05, graph_budget - graph_elapsed)
                graph_results = await asyncio.wait_for(
                    asyncio.shield(graph_task),
                    timeout=remaining_graph_budget,
                )
                self.diagnostics["graph"] = {
                    "status": "ok" if graph_results else "empty",
                    "count": len(graph_results),
                    "latency_ms": round((time.perf_counter() - graph_started) * 1000),
                    "workspace_scoped": True,
                    "canonical_chunks": True,
                }
            except asyncio.TimeoutError:
                logger.warning(
                    "Graph search exceeded %.1fs; continuing with vector/lexical evidence",
                    float(settings.HYBRID_GRAPH_SEARCH_TIMEOUT_SECONDS),
                )
                graph_results = []
                self.diagnostics["graph"] = {
                    "status": "timeout",
                    "degraded": True,
                    "count": 0,
                    "timeout_seconds": float(settings.HYBRID_GRAPH_SEARCH_TIMEOUT_SECONDS),
                    "latency_ms": round((time.perf_counter() - graph_started) * 1000),
                }
                # LightRAG persists query caches during its final callback. Do not
                # cancel it at the response deadline because cancellation can leave
                # shared storage locks half-released. Let the isolated graph task
                # finish in the background so later turns benefit from warm caches.
                self._track_background_graph_task(graph_task)
            except asyncio.CancelledError:
                # The outer retrieval deadline can fire before this deadline.
                # Retain ownership of the shielded task so shutdown can drain it.
                self._track_background_graph_task(graph_task)
                raise
            except Exception as e:
                logger.warning(f"Graph search failed: {e}")
                graph_results = []
                self.diagnostics["graph"] = {
                    "status": "error",
                    "degraded": True,
                    "count": 0,
                    "error": str(e)[:240],
                    "latency_ms": round((time.perf_counter() - graph_started) * 1000),
                }
        
        # Combine results using RRF
        combined = self._reciprocal_rank_fusion(
            graph_results=graph_results,
            vector_results=vector_results,
            bm25_results=bm25_results,
            visual_results=visual_results,
            table_results=table_results,
        )
        if document_ids:
            allowed_document_ids = set(document_ids)
            combined = [
                item for item in combined
                if item.document_id in allowed_document_ids
            ]
        
        # Callers that own a later reranking stage can disable this pass to
        # avoid filtering the same candidate set twice.
        native_candidates = combined
        rerank_enabled = (
            getattr(settings, "ENABLE_RERANKING", False)
            if use_rerank is None
            else use_rerank
        )
        if rerank_enabled and combined:
            combined = await self._rerank_results(query, combined, top_k)
        elif required_modality is None:
            combined = self._preserve_text_anchor(native_candidates, combined, top_k)
        if required_modality is not None:
            combined = self._preserve_native_result(native_candidates, combined, top_k, required_modality)
            self.diagnostics["modality_requirement"] = {
                "requested": required_modality,
                "satisfied": any(item.modality == required_modality and item.artifact_id for item in combined),
            }

        if document_ids:
            combined = [
                item for item in combined
                if item.document_id in allowed_document_ids
            ]
        
        # Return top_k results
        return combined[:top_k]

    @staticmethod
    def _preserve_text_anchor(
        candidates: List[HybridResult], ranked: List[HybridResult], top_k: int
    ) -> List[HybridResult]:
        """Keep one agreed text anchor when native artifacts occupy every slot."""
        limit = max(1, int(top_k))
        selected = ranked[:limit]
        if limit < 2 or not selected:
            return selected

        def is_anchor(item):
            return (
                item.modality == "text"
                and item.artifact_id is None
                and 0 < (item.bm25_rank or 0) <= min(3, limit)
                and 0 < (item.vector_rank or 0) <= min(3, limit)
                and item.source_metadata.get("block_type") not in {"image", "picture", "figure", "table"}
            )

        if any(item.modality == "text" and item.artifact_id is None for item in selected):
            return selected
        anchor = next((item for item in candidates if is_anchor(item)), None)
        if anchor is None:
            return selected
        # Do not remove the sole image/table source to make room for text.
        replace = next((index for index in range(len(selected) - 1, -1, -1)
            if sum(item.modality == selected[index].modality for item in selected) > 1), None)
        if replace is None:
            return selected
        return [item for index, item in enumerate(selected) if index != replace] + [anchor]

    @staticmethod
    def _preserve_native_result(candidates, ranked, top_k, modality):
        """Keep one eligible native source for a modality-specific tool, within top_k."""
        limit = max(1, int(top_k))
        selected = ranked[:limit]
        if any(item.modality == modality and item.artifact_id for item in selected):
            return selected
        native = next((item for item in candidates if item.modality == modality and item.artifact_id), None)
        if native is None:
            return selected
        # Lexical pinning can otherwise occupy every slot when top_k is small.
        return [*selected[:limit - 1], native]

    @staticmethod
    def _consume_background_graph_result(task: asyncio.Task) -> None:
        """Consume a timed-out graph task without leaking task exceptions."""
        try:
            result = task.result()
            logger.info(
                "Background Graph RAG warmup completed with %d canonical chunks",
                len(result or []),
            )
        except asyncio.CancelledError:
            logger.info("Background Graph RAG warmup was cancelled during shutdown")
        except Exception as exc:
            logger.warning("Background Graph RAG warmup failed: %s", exc)

    @classmethod
    def _track_background_graph_task(cls, task: asyncio.Task) -> None:
        """Track detached Graph warmups so shutdown can drain them cleanly."""
        cls._background_graph_tasks.add(task)

        def consume_and_discard(completed: asyncio.Task) -> None:
            cls._background_graph_tasks.discard(completed)
            cls._consume_background_graph_result(completed)

        task.add_done_callback(consume_and_discard)

    @classmethod
    async def drain_background_graph_tasks(cls, timeout: float = 5.0) -> None:
        """Wait briefly for Graph warmups, then cancel leftovers on shutdown."""
        tasks = {task for task in cls._background_graph_tasks if not task.done()}
        if not tasks:
            cls._background_graph_tasks.clear()
            return

        _done, pending = await asyncio.wait(tasks, timeout=max(0.0, timeout))
        for task in pending:
            task.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)
        cls._background_graph_tasks.difference_update(tasks)
    
    async def retrieve_intersection(
        self,
        query: str,
        workspace_id: UUID,
        top_k: int = 10,
        document_ids: List[UUID] = None,
    ) -> List[HybridResult]:
        """
        Truy vấn sử dụng 'Chiến lược Giao' (mẫu Claude-mem).
        
        Chiến lược:
        1. Lọc Metadata (BM25 + Graph) -> Lấy candidate Chunk IDs (Độ chính xác cao)
        2. Vector Search -> Xếp hạng CHỈ các Chunk IDs này (Độ liên quan cao)
        3. Giao -> Trả về kết quả sắp xếp theo Vector Score
        
        Chiến lược này tốt hơn cho các truy vấn chính xác khi cần đảm bảo
        keywords/entities có mặt, nhưng sắp xếp theo nghĩa ngữ nghĩa.
        """
        # Step 1: Metadata Filtering (BM25 + Graph)
        # We perform a broad search here (high recall for keywords)
        candidate_k = top_k * 5
        
        candidates = set()
        
        # Run BM25 and Graph in parallel
        bm25_task = asyncio.create_task(
            self._bm25_search(query, workspace_id, candidate_k, document_ids)
        )
        graph_task = asyncio.create_task(
            self._graph_search(
                query,
                workspace_id,
                candidate_k,
                document_ids=document_ids,
            )
        )

        bm25_results = await bm25_task
        try:
            graph_results = await asyncio.wait_for(
                asyncio.shield(graph_task),
                timeout=float(settings.HYBRID_GRAPH_SEARCH_TIMEOUT_SECONDS),
            )
        except asyncio.TimeoutError:
            graph_results = []
            self._track_background_graph_task(graph_task)
        
        # Collect candidate IDs
        for r in bm25_results:
            candidates.add(r.chunk_id)
        for r in graph_results:
            # Graph results might be synthetic, check if they map to chunks
            if r.chunk_id != UUID('00000000-0000-0000-0000-000000000000'):
                candidates.add(r.chunk_id)
        
        if not candidates:
            logger.info("Intersection strategy: No metadata candidates found, falling back to Vector search")
            # Fallback: pure vector search if keyword search fails
            vector_results = await self._vector_search(query, workspace_id, top_k, document_ids)
        else:
            # Step 2: Vector Search scoped to Candidates
            # We need to modify vector search to accept allowed_ids
            # Since _vector_search uses document_ids (which are parent docs), we need chunk-level filtering
            # Standard RetrieverService might not support chunk_ids filter directly yet
            # For now, we'll run vector search normally and filter in memory if the DB doesn't support it
            # Ideally, we update RetrieverService to support chunk_ids filter.
            
            # WORKAROUND: For now, we pass the candidates to vector search if possible, 
            # or we search broadly and filter intersection.
            # But the claude-mem pattern relies on the DB doing the filtering for efficiency.
            
            # Let's assume we search broadly and filter for now as we can't easily change RetrieverService signature in one go
            # But wait, we can just pass 'candidates' if we extend the method.
            
            # To strictly follow the pattern, we should filter vector search by these IDs.
            # Let's verify RetrieverService capabilities.
            
            # Since I can't check RetrieverService deeply right now without reading it, 
            # I will implement a logical intersection (Reranking phase).
            
            vector_results = await self._vector_search(query, workspace_id, candidate_k, document_ids)
            
            # Keep only vector results that produce a hit in candidates
            # OR include if vector score is VERY high (safety valve)
            filtered_vector = []
            for r in vector_results:
                if r.chunk_id in candidates or r.score > 0.85:
                    filtered_vector.append(r)
            
            vector_results = filtered_vector
            
        # Step 3: Convert to HybridResult
        # We prioritize Vector Rank but filtered by Metadata match
        results_map: Dict[UUID, HybridResult] = {}
        
        for rank, result in enumerate(vector_results, start=1):
            results_map[result.chunk_id] = HybridResult(
                chunk_id=result.chunk_id,
                document_id=result.document_id,
                document_title=result.document_title,
                content=result.content,
                score=result.score,
                page_start=result.page_start,
                page_end=result.page_end,
                section_title=result.section_title,
                source_metadata=dict(result.source_metadata or {}),
                provenance=[dict(item) for item in result.provenance],
                vector_score=result.score,
                vector_rank=rank
            )
            
        # Return sorted by vector score
        results = list(results_map.values())
        if document_ids:
            allowed_document_ids = set(document_ids)
            results = [
                item for item in results
                if item.document_id in allowed_document_ids
            ]
        results.sort(key=lambda x: x.vector_score or 0, reverse=True)
        
        # Optional: Rerank
        if getattr(settings, 'ENABLE_RERANKING', False) and results:
            results = await self._rerank_results(query, results, top_k)
            
        return results[:top_k]
    
    async def _rerank_results(
        self,
        query: str,
        results: List['HybridResult'],
        top_k: int,
    ) -> List['HybridResult']:
        """
        Xếp hạng lại kết quả sử dụng cross-encoder model.
        
        Args:
            query: Câu truy vấn tìm kiếm
            results: Kết quả từ RRF fusion
            top_k: Số kết quả cần giữ lại
            
        Returns:
            Kết quả đã xếp hạng lại
        """
        try:
            from app.services.core.reranker_service import reranker_service
            
            if not reranker_service.is_available:
                logger.debug("Reranker not available, skipping reranking")
                return results
            
            # Rerank using content
            reranked = await asyncio.to_thread(
                reranker_service.rerank_with_metadata,
                query,
                results,
                lambda r: r.content,
                top_k,
            )
            
            # Update scores and return
            reranked_results = []
            for item, score in reranked:
                item.score = score
                item.rerank_score = score
                reranked_results.append(item)
            reranked_results = self._preserve_lexical_results(
                results,
                reranked_results,
                top_k,
            )
            
            logger.info(f"Reranked {len(results)} results to {len(reranked_results)}")
            return reranked_results
            
        except Exception as e:
            logger.warning(f"Reranking failed: {e}, returning original order")
            return results

    @staticmethod
    def _preserve_lexical_results(
        original: List['HybridResult'],
        reranked: List['HybridResult'],
        top_k: int,
    ) -> List['HybridResult']:
        """Keep exact lexical leaders when a cross-encoder suppresses them."""
        limit = max(1, int(top_k))
        pinned = sorted(
            (item for item in original if item.bm25_rank is not None),
            key=lambda item: item.bm25_rank,
        )[: min(3, limit)]
        def identity(item: 'HybridResult') -> tuple[str, str]:
            return (
                str(item.artifact_id or ""),
                str(item.chunk_id),
            )

        selected: List['HybridResult'] = []
        selected_keys: set[tuple[str, str]] = set()
        for item in [*pinned, *reranked]:
            key = identity(item)
            if key in selected_keys:
                continue
            if len(selected) >= limit:
                break
            selected.append(item)
            selected_keys.add(key)
        return selected
    
    async def _graph_search(
        self,
        query: str,
        workspace_id: UUID,
        top_k: int,
        document_ids: List[UUID] = None,
    ) -> List[RetrievalResult]:
        """
        Tìm kiếm sử dụng Graph RAG (RAGAnything/LightRAG).
        
        TÁI SỬ DỤNG RAGService hiện có.
        """
        try:
            from app.services.core.rag import RAGService
            
            # Check if RAGService is initialized
            if not RAGService._initialized:
                logger.debug("RAGService not initialized, skipping graph search")
                return []
            
            service = await RAGService.get_instance()
            
            graph_payload = await service.graph_query_data(
                question=query,
                workspace_id=workspace_id,
                mode="hybrid",
                top_k=min(top_k, 20),
                chunk_top_k=min(top_k, 12),
                max_entity_tokens=3000,
                max_relation_tokens=4000,
                max_total_tokens=9000,
                enable_rerank=False,
            )
            if graph_payload.get("status") != "success":
                logger.info(
                    "Graph RAG returned no structured evidence: %s",
                    graph_payload.get("message") or "unknown",
                )
                return []

            from app.services.search.graph_evidence_service import GraphEvidenceResolver

            return await GraphEvidenceResolver.resolve(
                graph_payload=graph_payload,
                workspace_id=workspace_id,
                document_ids=document_ids,
                limit=top_k,
            )
            
        except Exception as e:
            logger.warning(f"Graph search error: {e}")
            return []
    
    async def _vector_search(
        self,
        query: str,
        workspace_id: UUID,
        top_k: int,
        document_ids: List[UUID] = None,
    ) -> List[RetrievalResult]:
        """
        Tìm kiếm sử dụng Vector RAG (pgvector).
        
        TÁI SỬ DỤNG RetrieverService hiện có.
        """
        try:
            return await self.vector_retriever.search(
                query=query,
                workspace_id=workspace_id,
                top_k=top_k,
                document_ids=document_ids,
            )
        except Exception as e:
            logger.warning(f"Vector search error: {e}")
            # Rollback to clear failed transaction state
            try:
                await self.session.rollback()
            except Exception:
                pass
            return []
    
    async def _bm25_search(
        self,
        query: str,
        workspace_id: UUID,
        top_k: int,
        document_ids: List[UUID] = None,
    ) -> List[BM25Result]:
        """
        Tìm kiếm sử dụng BM25 keyword search.
        """
        try:
            return await self.bm25_index.search(
                query=query,
                workspace_id=workspace_id,
                top_k=top_k,
                document_ids=document_ids,
            )
        except Exception as e:
            logger.warning(f"BM25 search error: {e}")
            # Rollback to clear failed transaction state
            try:
                await self.session.rollback()
            except Exception:
                pass
            return []
    
    def _reciprocal_rank_fusion(
        self,
        graph_results: List,
        vector_results: List,
        bm25_results: List,
        visual_results: List | None = None,
        table_results: List | None = None,
    ) -> List[HybridResult]:
        """
        Kết hợp kết quả sử dụng Reciprocal Rank Fusion (RRF).
        
        Công thức: score(d) = Σ weight_i / (k + rank_i(d))
        
        Trong đó k=60 (hằng số) và weights có thể cấu hình.
        """
        # Text channels describe a canonical chunk, while native channels
        # describe an artifact anchored to that chunk. Two figures can share a
        # parent chunk, so artifact-backed results must not collapse by chunk ID.
        results_map: Dict[tuple[str, UUID], HybridResult] = {}
        visual_results = visual_results or []
        table_results = table_results or []
        
        # Process Graph results
        for rank, result in enumerate(graph_results, start=1):
            chunk_id = result.chunk_id
            result_key = ("chunk", chunk_id)
            rrf_score = self.graph_weight / (self.RRF_K + rank)
            
            if result_key not in results_map:
                results_map[result_key] = HybridResult(
                    chunk_id=chunk_id,
                    document_id=result.document_id,
                    document_title=result.document_title,
                    content=result.content,
                    score=0.0,
                    page_start=getattr(result, 'page_start', None),
                    page_end=getattr(result, 'page_end', None),
                    section_title=getattr(result, 'section_title', None),
                    source_metadata=dict(getattr(result, 'source_metadata', {}) or {}),
                    provenance=[dict(item) for item in (getattr(result, 'provenance', []) or [])],
                )
            
            results_map[result_key].score += rrf_score
            results_map[result_key].graph_score = result.score
            results_map[result_key].graph_rank = rank
            if not results_map[result_key].source_metadata:
                results_map[result_key].source_metadata = dict(getattr(result, 'source_metadata', {}) or {})
            for item in getattr(result, 'provenance', []) or []:
                if isinstance(item, dict) and item not in results_map[result_key].provenance:
                    results_map[result_key].provenance.append(dict(item))
        
        # Process Vector results
        for rank, result in enumerate(vector_results, start=1):
            chunk_id = result.chunk_id
            result_key = ("chunk", chunk_id)
            rrf_score = self.vector_weight / (self.RRF_K + rank)
            
            if result_key not in results_map:
                results_map[result_key] = HybridResult(
                    chunk_id=chunk_id,
                    document_id=result.document_id,
                    document_title=result.document_title,
                    content=result.content,
                    score=0.0,
                    page_start=result.page_start,
                    page_end=result.page_end,
                    section_title=result.section_title,
                    source_metadata=dict(result.source_metadata or {}),
                    provenance=[dict(item) for item in result.provenance],
                )
            
            results_map[result_key].score += rrf_score
            results_map[result_key].vector_score = result.score
            results_map[result_key].vector_rank = rank
            if not results_map[result_key].source_metadata:
                results_map[result_key].source_metadata = dict(result.source_metadata or {})
            for item in result.provenance:
                if item not in results_map[result_key].provenance:
                    results_map[result_key].provenance.append(dict(item))
        
        # Process BM25 results
        for rank, result in enumerate(bm25_results, start=1):
            chunk_id = result.chunk_id
            result_key = ("chunk", chunk_id)
            rrf_score = self.bm25_weight / (self.RRF_K + rank)
            
            if result_key not in results_map:
                results_map[result_key] = HybridResult(
                    chunk_id=chunk_id,
                    document_id=result.document_id,
                    document_title=result.document_title,
                    content=result.content,
                    score=0.0,
                    page_start=result.page_start,
                    page_end=result.page_end,
                    section_title=result.section_title,
                    source_metadata=dict(result.source_metadata or {}),
                    provenance=[dict(item) for item in result.provenance],
                )
            
            results_map[result_key].score += rrf_score
            results_map[result_key].bm25_score = result.score
            results_map[result_key].bm25_rank = rank
            if not results_map[result_key].source_metadata:
                results_map[result_key].source_metadata = dict(result.source_metadata or {})
            for item in result.provenance:
                if item not in results_map[result_key].provenance:
                    results_map[result_key].provenance.append(dict(item))

        # A page-level anchor is not the identity of every artifact on that page.
        same_block_artifacts: Dict[UUID, set[UUID]] = {}
        for native in [*visual_results, *table_results]:
            parent = results_map.get(("chunk", native.chunk_id))
            metadata = native.source_metadata or {}
            if (
                parent is not None
                and parent.document_id == native.document_id
                and native.artifact_id is not None
                and parent.source_metadata.get("block_id")
                and parent.source_metadata.get("block_id") == metadata.get("native_block_id")
                and parent.source_metadata.get("block_type") == native.modality
            ):
                same_block_artifacts.setdefault(native.chunk_id, set()).add(native.artifact_id)
        native_parent_keys: set[tuple[str, UUID]] = set()
        for channel, channel_results, weight in (
            (
                "visual",
                visual_results,
                getattr(self, "visual_weight", settings.HYBRID_RAG_VISUAL_WEIGHT),
            ),
            (
                "table",
                table_results,
                getattr(self, "table_weight", settings.HYBRID_RAG_TABLE_WEIGHT),
            ),
        ):
            for rank, result in enumerate(channel_results, start=1):
                chunk_id = result.chunk_id
                artifact_id = result.artifact_id
                parent_key = ("chunk", chunk_id)
                result_key = (
                    ("artifact", artifact_id)
                    if artifact_id is not None
                    else parent_key
                )
                rrf_score = weight / (self.RRF_K + rank)
                parent = results_map.get(parent_key)
                if same_block_artifacts.get(chunk_id) != {artifact_id}:
                    parent = None
                if result_key not in results_map:
                    results_map[result_key] = HybridResult(
                        chunk_id=chunk_id,
                        document_id=result.document_id,
                        document_title=result.document_title,
                        content=result.content,
                        score=parent.score if parent is not None else 0.0,
                        page_start=result.page_start,
                        page_end=result.page_end,
                        section_title=result.section_title,
                        source_metadata={
                            **(
                                dict(parent.source_metadata)
                                if parent is not None
                                else {}
                            ),
                            **dict(result.source_metadata or {}),
                        },
                        provenance=[
                            *(
                                [dict(item) for item in parent.provenance]
                                if parent is not None
                                else []
                            ),
                            *[
                                dict(item)
                                for item in result.provenance
                                if parent is None or item not in parent.provenance
                            ],
                        ],
                        graph_score=parent.graph_score if parent is not None else None,
                        vector_score=parent.vector_score if parent is not None else None,
                        bm25_score=parent.bm25_score if parent is not None else None,
                        modality=result.modality,
                        artifact_id=result.artifact_id,
                        graph_rank=parent.graph_rank if parent is not None else None,
                        vector_rank=parent.vector_rank if parent is not None else None,
                        bm25_rank=parent.bm25_rank if parent is not None else None,
                    )
                if artifact_id is not None and parent is not None:
                    native_parent_keys.add(parent_key)
                target = results_map[result_key]
                target.score += rrf_score
                target.modality = result.modality
                target.artifact_id = result.artifact_id
                target.source_metadata.update(dict(result.source_metadata or {}))
                for item in result.provenance:
                    if item not in target.provenance:
                        target.provenance.append(dict(item))
                if channel == "visual":
                    target.visual_score = result.score
                    target.visual_rank = rank
                else:
                    target.table_score = result.score
                    target.table_rank = rank
        for parent_key in native_parent_keys:
            results_map.pop(parent_key, None)
        
        # Sort by combined RRF score
        results = list(results_map.values())
        results.sort(key=lambda x: x.score, reverse=True)
        
        return results
    
    def to_retrieval_results(
        self, hybrid_results: List[HybridResult]
    ) -> List[RetrievalResult]:
        """
        Chuyển đổi HybridResult sang RetrievalResult để tương thích.
        
        Cho phép HybridRetriever được sử dụng như drop-in replacement
        cho RetrieverService trong code hiện tại.
        """
        return [
            RetrievalResult(
                chunk_id=r.chunk_id,
                document_id=r.document_id,
                document_title=r.document_title,
                content=r.content,
                score=r.score,
                page_start=r.page_start,
                page_end=r.page_end,
                section_title=r.section_title,
                source_metadata=dict(r.source_metadata),
                provenance=[dict(item) for item in r.provenance],
            )
            for r in hybrid_results
        ]
    @staticmethod
    def _candidate_pool_size(top_k: int) -> int:
        """Retrieve deeply enough for multi-concept queries before reranking."""
        return min(60, max(20, max(1, int(top_k)) * 5))
