"""
Text chunking service cho pipeline RAG.
Token-based windowing với khả năng cấu hình chunk size và overlap.

Supports:
1. Token-based windowing: Simple fixed-size chunks with overlap
2. Paragraph-based chunking: Chunks by paragraph boundaries
3. Semantic chunking: Embedding-based boundary detection for improved quality
4. Sentence-aware chunking (DEFAULT): LlamaIndex SentenceSplitter for best RAG quality

"""
import hashlib
import logging
import re
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import List, Optional, Dict, Any, Callable

import numpy as np

from app.core.config import settings

logger = logging.getLogger(__name__)


class ChunkingStrategy(Enum):
    """Chunking strategies available."""
    TOKEN_WINDOW = "token_window"  # Simple token-based windowing
    PARAGRAPH = "paragraph"  # Split by paragraph boundaries
    SEMANTIC = "semantic"  # Embedding-based semantic boundary detection
    HYBRID = "hybrid"  # Combination of paragraph + semantic
    SENTENCE = "sentence"  # LlamaIndex SentenceSplitter (sentence-aware, best for RAG)


@dataclass
class ChunkMetadata:
    """Metadata cho một text chunk."""
    chunk_index: int
    page_start: Optional[int] = None
    page_end: Optional[int] = None
    section_title: Optional[str] = None
    bbox_json: Optional[Dict[str, Any]] = None
    chunk_type: str = "text"
    section_path: List[str] = field(default_factory=list)
    timestamp_start: Optional[float] = None
    timestamp_end: Optional[float] = None
    parser: Optional[str] = None
    source_metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class TextChunk:
    """Một chunk văn bản kèm metadata."""
    content: str
    token_count: int
    hash: str
    metadata: ChunkMetadata


class ChunkingService:
    """
    Dịch vụ chia nhỏ văn bản (chunking) cho RAG.
    Sử dụng token-based windowing với overlap có thể cấu hình.
    """
    
    def __init__(
        self,
        chunk_size: int = 512,
        chunk_overlap: int = 50,
        min_chunk_size: int = 100,
        tokenizer: Optional[Callable[[str], List[Any]]] = None,
        detokenizer: Optional[Callable[[List[Any]], str]] = None,
        tokenizer_name: str = "unicode-fallback",
    ):
        """
        Khởi tạo chunking service.
        
        Args:
            chunk_size: Kích thước chunk mục tiêu (theo tokens)
            chunk_overlap: Số lượng tokens chồng lấn giữa các chunks
            min_chunk_size: Kích thước chunk tối thiểu (chunks nhỏ hơn sẽ được gộp)
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.min_chunk_size = min_chunk_size
        
        # Tokenizer đơn giản (xấp xỉ dựa trên từ)
        # Cho production, nên dùng tiktoken hoặc tương tự
        self._tokenizer = tokenizer or (
            lambda text: re.findall(r"\w+|[^\w\s]", text, flags=re.UNICODE)
        )
        self._detokenizer_fn = detokenizer
        self.tokenizer_name = tokenizer_name
    
    def _estimate_tokens(self, text: str) -> int:
        """
        Ước tính số lượng token cho văn bản.
        Sử dụng xấp xỉ dựa trên từ đơn giản (1 từ ≈ 1.3 tokens).
        """
        return len(self._tokenize(text))
    
    def _tokenize(self, text: str) -> List[Any]:
        """
        Tokenize văn bản thành các từ.
        Tokenization đơn giản dựa trên khoảng trắng.
        """
        return list(self._tokenizer(text))
    
    def _detokenize(self, tokens: List[Any]) -> str:
        """Nối các tokens trở lại thành văn bản."""
        if self._detokenizer_fn:
            return self._detokenizer_fn(tokens)
        return " ".join(str(token) for token in tokens)
    
    def _compute_hash(self, text: str) -> str:
        """Tính SHA-256 hash của văn bản để khử trùng lặp."""
        return hashlib.sha256(text.encode("utf-8")).hexdigest()
    
    def _extract_section_title(self, text: str) -> Optional[str]:
        """
        Trích xuất tiêu đề phần (section title) từ văn bản nếu có.
        Tìm kiếm các markdown headers hoặc dòng viết hoa.
        """
        lines = text.strip().split("\n")
        if not lines:
            return None
        
        first_line = lines[0].strip()
        
        # Kiểm tra markdown header
        if first_line.startswith("#"):
            return first_line.lstrip("#").strip()
        
        # Kiểm tra dòng viết hoa ngắn (khả năng là tiêu đề)
        if len(first_line) < 100 and first_line.isupper():
            return first_line
        
        return None

    def _normalize_chunk(
        self,
        content: str,
        chunk_index: int,
        *,
        chunk_type: str = "text",
        page_start: Optional[int] = None,
        page_end: Optional[int] = None,
        section_title: Optional[str] = None,
        bbox_json: Optional[Dict[str, Any]] = None,
        section_path: Optional[List[str]] = None,
        timestamp_start: Optional[float] = None,
        timestamp_end: Optional[float] = None,
        parser: Optional[str] = None,
        source_metadata: Optional[Dict[str, Any]] = None,
        preserve_whitespace: bool = False,
    ) -> TextChunk:
        """Create a normalized chunk with consistent metadata."""
        cleaned = content.strip("\n") if preserve_whitespace else self._clean_text(content)
        return TextChunk(
            content=cleaned,
            token_count=self._estimate_tokens(cleaned),
            hash=self._compute_hash(cleaned),
            metadata=ChunkMetadata(
                chunk_index=chunk_index,
                page_start=page_start,
                page_end=page_end,
                section_title=section_title or self._extract_section_title(cleaned),
                bbox_json=bbox_json,
                chunk_type=chunk_type,
                section_path=list(section_path or []),
                timestamp_start=timestamp_start,
                timestamp_end=timestamp_end,
                parser=parser,
                source_metadata=dict(source_metadata or {}),
            ),
        )

    def _split_table(self, caption: str, body: str, footnote: str) -> List[str]:
        """Split oversized tables by rows and repeat Markdown headers."""
        prefix = caption.strip()
        suffix = footnote.strip()
        lines = [line.strip() for line in body.splitlines() if line.strip()]
        if not lines:
            return []
        header: List[str] = []
        rows = lines
        if len(lines) >= 2 and "|" in lines[0] and re.match(
            r"^\|?\s*:?-{3,}", lines[1]
        ):
            header = lines[:2]
            rows = lines[2:]

        fixed_tokens = self._estimate_tokens("\n".join([prefix, *header, suffix]))
        row_budget = max(8, self.chunk_size - fixed_tokens)
        groups: List[List[str]] = []
        current: List[str] = []
        current_tokens = 0
        for row in rows:
            row_tokens = self._estimate_tokens(row)
            if row_tokens > row_budget:
                if current:
                    groups.append(current)
                    current = []
                    current_tokens = 0
                tokens = self._tokenize(row)
                for start in range(0, len(tokens), row_budget):
                    groups.append([self._detokenize(tokens[start : start + row_budget])])
                continue
            if current and current_tokens + row_tokens > row_budget:
                groups.append(current)
                current = []
                current_tokens = 0
            current.append(row)
            current_tokens += row_tokens
        if current or not groups:
            groups.append(current)

        rendered = []
        for group in groups:
            parts = [part for part in (prefix, "\n".join([*header, *group]), suffix) if part]
            rendered.append("\n".join(parts))
        return rendered

    def _split_code(self, content: str) -> List[str]:
        """Split code to the token budget without rewriting its characters."""
        remaining = content
        chunks: List[str] = []
        while remaining:
            if self._estimate_tokens(remaining) <= self.chunk_size:
                chunks.append(remaining)
                break

            low, high = 1, len(remaining)
            best = 1
            while low <= high:
                middle = (low + high) // 2
                if self._estimate_tokens(remaining[:middle]) <= self.chunk_size:
                    best = middle
                    low = middle + 1
                else:
                    high = middle - 1

            split_at = remaining.rfind("\n", 0, best + 1)
            if split_at < max(1, best // 2):
                split_at = best
            elif split_at < len(remaining):
                split_at += 1
            chunks.append(remaining[:split_at])
            remaining = remaining[split_at:]
        return [chunk for chunk in chunks if chunk]

    @staticmethod
    def _merge_provenance_lists(*groups: Any) -> List[Dict[str, Any]]:
        merged: List[Dict[str, Any]] = []
        for group in groups:
            for item in group or []:
                if isinstance(item, dict) and item not in merged:
                    merged.append(dict(item))
        return merged

    @classmethod
    def _block_provenance(cls, block: Dict[str, Any]) -> List[Dict[str, Any]]:
        current = {
            key: block.get(key)
            for key in (
                "page_idx",
                "bbox",
                "timestamp_start",
                "timestamp_end",
                "parser",
                "source_format",
                "section_path",
                "section_title",
                "block_id",
            )
            if block.get(key) is not None
        }
        return cls._merge_provenance_lists(
            block.get("provenance"),
            [current] if current else [],
        )

    @staticmethod
    def _page_range_from_provenance(
        provenance: List[Dict[str, Any]],
        fallback_page: Optional[int],
    ) -> tuple[Optional[int], Optional[int]]:
        pages = sorted({
            int(item["page_idx"]) + 1
            for item in provenance
            if isinstance(item, dict)
            and isinstance(item.get("page_idx"), int)
            and not isinstance(item.get("page_idx"), bool)
            and int(item["page_idx"]) >= 0
        })
        if not pages:
            return fallback_page, fallback_page
        return pages[0], pages[-1]

    def _coalesce_content_blocks(
        self,
        content_list: List[Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Merge adjacent small OCR blocks within the same page and section."""
        mergeable = {"text", "heading", "list", "caption"}
        output: List[Dict[str, Any]] = []
        for original in content_list:
            if not isinstance(original, dict):
                continue
            block = dict(original)
            block_type = str(block.get("type") or "text").casefold()
            block["type"] = block_type
            text = str(block.get("text") or "").strip()
            if block_type not in mergeable or not text or not output:
                output.append(block)
                continue

            previous = output[-1]
            previous_type = str(previous.get("type") or "text").casefold()
            previous_text = str(previous.get("text") or "").strip()
            same_scope = (
                previous_type in mergeable
                and previous.get("page_idx") == block.get("page_idx")
                and (previous.get("section_path") or []) == (block.get("section_path") or [])
                and previous.get("parser") == block.get("parser")
                and previous.get("timestamp_start") is None
                and block.get("timestamp_start") is None
            )
            combined = f"{previous_text}\n\n{text}".strip()
            should_merge = (
                same_scope
                and self._compute_hash(previous_text) != self._compute_hash(text)
                and self._estimate_tokens(combined) <= self.chunk_size
                and (
                    previous_type == "heading"
                    or block_type == "heading"
                    or self._estimate_tokens(previous_text) < self.min_chunk_size
                    or self._estimate_tokens(text) < self.min_chunk_size
                )
            )
            if not should_merge:
                output.append(block)
                continue

            previous["text"] = combined
            previous["type"] = "text"
            previous["block_type"] = "text"
            previous["provenance"] = self._merge_provenance_lists(
                self._block_provenance(previous),
                self._block_provenance(block),
            )
            if previous.get("bbox") != block.get("bbox"):
                previous.pop("bbox", None)
        return output

    @classmethod
    def _deduplicate_chunks(cls, chunks: List[TextChunk]) -> List[TextChunk]:
        unique: List[TextChunk] = []
        seen: Dict[str, int] = {}
        for chunk in chunks:
            if not chunk.content:
                continue
            if chunk.hash in seen:
                target = unique[seen[chunk.hash]]
                target.metadata.source_metadata["provenance"] = (
                    cls._merge_provenance_lists(
                        target.metadata.source_metadata.get("provenance"),
                        chunk.metadata.source_metadata.get("provenance"),
                    )
                )
                pages = [
                    page
                    for page in (
                        target.metadata.page_start,
                        target.metadata.page_end,
                        chunk.metadata.page_start,
                        chunk.metadata.page_end,
                    )
                    if page is not None
                ]
                if pages:
                    target.metadata.page_start = min(pages)
                    target.metadata.page_end = max(pages)
                continue
            seen[chunk.hash] = len(unique)
            chunk.metadata.chunk_index = len(unique)
            unique.append(chunk)
        return unique

    def _enforce_chunk_budget(self, chunks: List[TextChunk]) -> List[TextChunk]:
        """Split any structured chunk that still exceeds the model token budget."""
        bounded: List[TextChunk] = []
        stride = max(1, self.chunk_size - self.chunk_overlap)
        for chunk in chunks:
            tokens = self._tokenize(chunk.content)
            if len(tokens) <= self.chunk_size:
                chunk.token_count = len(tokens)
                chunk.metadata.chunk_index = len(bounded)
                bounded.append(chunk)
                continue

            for start in range(0, len(tokens), stride):
                window = tokens[start : start + self.chunk_size]
                if not window:
                    continue
                content = self._detokenize(window).strip()
                if not content:
                    continue
                metadata = replace(
                    chunk.metadata,
                    chunk_index=len(bounded),
                    section_path=list(chunk.metadata.section_path),
                    source_metadata=dict(chunk.metadata.source_metadata),
                )
                bounded.append(
                    TextChunk(
                        content=content,
                        token_count=len(window),
                        hash=self._compute_hash(content),
                        metadata=metadata,
                    )
                )
                if start + self.chunk_size >= len(tokens):
                    break
        return bounded

    def chunk_content_list(
        self,
        content_list: Optional[List[Dict[str, Any]]],
        fallback_text: str = "",
    ) -> List[TextChunk]:
        """
        Chunk canonical normalized content in a structure-aware way.

        Text blocks use sentence-aware chunking while tables/equations become
        standalone typed chunks to preserve retrieval context.
        """
        if not content_list:
            return self.chunk_by_sentences(fallback_text)

        canonical_blocks = self._coalesce_content_blocks(content_list)
        chunks: List[TextChunk] = []
        next_index = 0

        for block in canonical_blocks:
            if not isinstance(block, dict):
                continue

            block_type = str(block.get("type") or "text").casefold()
            page_idx = block.get("page_idx")
            page_number = page_idx + 1 if isinstance(page_idx, int) else None
            block_provenance = self._block_provenance(block)
            page_start, page_end = self._page_range_from_provenance(
                block_provenance,
                page_number,
            )
            bbox_json = block.get("bbox")
            common_metadata = {
                "page_start": page_start,
                "page_end": page_end,
                "bbox_json": bbox_json,
                "section_path": block.get("section_path") or [],
                "timestamp_start": block.get("timestamp_start"),
                "timestamp_end": block.get("timestamp_end"),
                "parser": block.get("parser"),
                "source_metadata": {
                    **(block.get("source_metadata") or {}),
                    "block_id": block.get("block_id"),
                    "block_type": block_type,
                    "tokenizer": self.tokenizer_name,
                    "provenance": block_provenance,
                },
            }
            for metadata_key in (
                "source_format",
                "sheet_name",
                "cell_range",
                "row_start",
                "row_end",
                "columns",
                "mime_type",
            ):
                if block.get(metadata_key) is not None:
                    common_metadata["source_metadata"][metadata_key] = block[metadata_key]
            if block.get("img_path"):
                common_metadata["source_metadata"]["img_path"] = block["img_path"]
            if block.get("image_object_key"):
                common_metadata["source_metadata"]["image_object_key"] = block[
                    "image_object_key"
                ]

            if block_type in {"text", "heading", "list", "caption", "code", "transcript"}:
                block_text = (block.get("text") or "").strip()
                if not block_text:
                    continue
                section_title = block.get("section_title")
                has_fenced_code = bool(
                    re.search(r"(?m)^\s*(?:`{3}|~{3})", block_text)
                )
                sub_contents = (
                    self._split_code(block_text)
                    if block_type == "code" or has_fenced_code
                    else [
                        sub_chunk.content
                        for sub_chunk in self.chunk_by_sentences(block_text)
                    ]
                )
                for sub_content in sub_contents:
                    chunks.append(
                        self._normalize_chunk(
                            sub_content,
                            next_index,
                            chunk_type=block_type,
                            section_title=section_title,
                            preserve_whitespace=block_type == "code" or has_fenced_code,
                            **common_metadata,
                        )
                    )
                    next_index += 1
                continue

            if block_type == "image":
                caption = "\n".join(
                    str(part).strip()
                    for part in (
                        block.get("image_caption", ""),
                        block.get("image_footnote", ""),
                        block.get("ocr_text", ""),
                    )
                    if part is not None and str(part).strip()
                )
                if caption or block.get("image_object_key") or block.get("img_path"):
                    anchor_text = caption or (
                        f"[Image asset on page {page_number}]"
                        if page_number is not None
                        else "[Image asset]"
                    )
                    chunks.append(
                        self._normalize_chunk(
                            anchor_text,
                            next_index,
                            chunk_type="image",
                            section_title=block.get("section_title") or "Image",
                            **common_metadata,
                        )
                    )
                    next_index += 1
                continue

            if block_type == "table" and settings.CHUNK_INCLUDE_TABLES:
                table_parts = self._split_table(
                    str(block.get("table_caption") or ""),
                    str(block.get("table_body") or ""),
                    str(block.get("table_footnote") or ""),
                )
                for table_text in table_parts:
                    chunks.append(
                        self._normalize_chunk(
                            table_text,
                            next_index,
                            chunk_type="table",
                            section_title=block.get("table_caption"),
                            **common_metadata,
                        )
                    )
                    next_index += 1
                continue

            if block_type == "equation" and settings.CHUNK_INCLUDE_EQUATIONS:
                equation_text = "\n".join(
                    str(part).strip()
                    for part in (
                        block.get("text_format", ""),
                        block.get("text", ""),
                    )
                    if part is not None and str(part).strip()
                )
                if equation_text:
                    chunks.append(
                        self._normalize_chunk(
                            equation_text,
                            next_index,
                            chunk_type="equation",
                            section_title="Equation",
                            **common_metadata,
                        )
                    )
                    next_index += 1

        if chunks:
            logger.info(
                "Structure-aware chunking produced %s chunks from %s blocks",
                len(chunks),
                len(canonical_blocks),
            )
            return self._deduplicate_chunks(self._enforce_chunk_budget(chunks))

        return self.chunk_by_sentences(fallback_text)
    
    def chunk_text(
        self,
        text: str,
        page_info: Optional[List[Dict[str, Any]]] = None,
    ) -> List[TextChunk]:
        """
        Chia nhỏ văn bản thành các chunks.
        
        Args:
            text: Văn bản đầy đủ cần chunk
            page_info: List tùy chọn các dict thông tin trang với keys 'page' và 'text'
            
        Returns:
            Danh sách các đối tượng TextChunk
        """
        if not text or not text.strip():
            return []
        
        # Làm sạch văn bản
        text = self._clean_text(text)
        
        # Tokenize
        tokens = self._tokenize(text)
        
        if len(tokens) == 0:
            return []
        
        # Nếu văn bản nhỏ hơn chunk size, trả về một chunk duy nhất
        if len(tokens) <= self.chunk_size:
            return [TextChunk(
                content=text,
                token_count=len(tokens),
                hash=self._compute_hash(text),
                metadata=ChunkMetadata(
                    chunk_index=0,
                    page_start=1,
                    page_end=1,
                    section_title=self._extract_section_title(text),
                ),
            )]
        
        # Tạo chunks với overlap
        chunks = []
        start = 0
        chunk_index = 0
        
        while start < len(tokens):
            # Tính vị trí kết thúc
            end = min(start + self.chunk_size, len(tokens))
            
            # Lấy tokens của chunk
            chunk_tokens = tokens[start:end]
            chunk_text = self._detokenize(chunk_tokens)
            
            # Bỏ qua nếu chunk quá nhỏ (trừ khi là chunk cuối cùng)
            if len(chunk_tokens) < self.min_chunk_size and start + self.chunk_size < len(tokens):
                start += self.chunk_size - self.chunk_overlap
                continue
            
            # Xác định thông tin trang
            page_start, page_end = self._find_page_range(
                chunk_text, page_info
            ) if page_info else (None, None)
            
            # Tạo chunk
            chunk = TextChunk(
                content=chunk_text,
                token_count=len(chunk_tokens),
                hash=self._compute_hash(chunk_text),
                metadata=ChunkMetadata(
                    chunk_index=chunk_index,
                    page_start=page_start,
                    page_end=page_end,
                    section_title=self._extract_section_title(chunk_text),
                ),
            )
            chunks.append(chunk)
            
            # Di chuyển đến chunk tiếp theo với overlap
            start += self.chunk_size - self.chunk_overlap
            chunk_index += 1
            
            # Ngăn vòng lặp vô hạn
            if start >= len(tokens):
                break
        
        return chunks
    
    def chunk_by_paragraphs(
        self,
        text: str,
        page_info: Optional[List[Dict[str, Any]]] = None,
    ) -> List[TextChunk]:
        """
        Chunk văn bản theo đoạn văn (paragraphs), gộp các đoạn nhỏ.
        
        Args:
            text: Văn bản đầy đủ cần chunk
            page_info: Thông tin trang tùy chọn
            
        Returns:
            Danh sách các đối tượng TextChunk
        """
        if not text or not text.strip():
            return []
        
        # Tách theo dòng mới kép (đoạn văn)
        paragraphs = re.split(r"\n\s*\n", text)
        paragraphs = [p.strip() for p in paragraphs if p.strip()]
        
        if not paragraphs:
            return []
        
        chunks = []
        current_chunk = ""
        current_tokens = 0
        chunk_index = 0
        
        for para in paragraphs:
            para_tokens = self._estimate_tokens(para)
            
            # Nếu thêm đoạn này vượt quá chunk size
            if current_tokens + para_tokens > self.chunk_size and current_chunk:
                # Lưu chunk hiện tại
                chunks.append(TextChunk(
                    content=current_chunk.strip(),
                    token_count=current_tokens,
                    hash=self._compute_hash(current_chunk.strip()),
                    metadata=ChunkMetadata(
                        chunk_index=chunk_index,
                        section_title=self._extract_section_title(current_chunk),
                    ),
                ))
                chunk_index += 1
                current_chunk = ""
                current_tokens = 0
            
            # Thêm đoạn vào chunk hiện tại
            if current_chunk:
                current_chunk += "\n\n"
            current_chunk += para
            current_tokens += para_tokens
        
        # Đừng quên chunk cuối cùng
        if current_chunk:
            chunks.append(TextChunk(
                content=current_chunk.strip(),
                token_count=current_tokens,
                hash=self._compute_hash(current_chunk.strip()),
                metadata=ChunkMetadata(
                    chunk_index=chunk_index,
                    section_title=self._extract_section_title(current_chunk),
                ),
            ))
        
        return chunks
    
    def _clean_text(self, text: str) -> str:
        """Normalize prose whitespace without modifying fenced code."""
        output: List[str] = []
        in_code = False
        blank_count = 0
        for raw_line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
            is_fence = raw_line.lstrip().startswith((chr(96) * 3, "~~~"))
            if is_fence:
                output.append(raw_line.rstrip())
                in_code = not in_code
                blank_count = 0
                continue
            if in_code:
                output.append(raw_line.rstrip())
                continue

            line = re.sub(r" +", " ", raw_line).rstrip()
            if not line:
                blank_count += 1
                if blank_count <= 2:
                    output.append("")
                continue
            blank_count = 0
            output.append(line)
        return "\n".join(output).strip()
    
    def _find_page_range(
        self,
        chunk_text: str,
        page_info: List[Dict[str, Any]],
    ) -> tuple:
        """
        Tìm chunk nằm trong những trang nào.
        
        Args:
            chunk_text: Văn bản của chunk
            page_info: Danh sách các dict thông tin trang
            
        Returns:
            Tuple của (page_start, page_end)
        """
        if not page_info:
            return (None, None)
        
        page_start = None
        page_end = None
        
        # Cách tiếp cận đơn giản: tìm trang đầu tiên và cuối cùng chứa văn bản chunk
        chunk_words = set(chunk_text.lower().split()[:10])  # 10 từ đầu tiên
        
        for page in page_info:
            page_text = page.get("text", "").lower()
            page_num = page.get("page", 1)
            
            # Kiểm tra từ chunk có xuất hiện trong trang không
            page_words = set(page_text.split())
            if chunk_words & page_words:  # Giao nhau
                if page_start is None:
                    page_start = page_num
                page_end = page_num
        
        return (page_start or 1, page_end or 1)

    # ========== NEW: Semantic Chunking ==========

    def chunk_semantic(
        self,
        text: str,
        embed_fn: Optional[Callable[[List[str]], List[List[float]]]] = None,
        similarity_threshold: float = 0.5,
        window_size: int = 3,
        page_info: Optional[List[Dict[str, Any]]] = None,
    ) -> List[TextChunk]:
        """
        Chunk text using semantic boundary detection.
        
        Uses embedding-based similarity to find natural topic boundaries.
        Sentences with low cosine similarity to their neighbors indicate
        topic changes and are used as chunk boundaries.
        
        Args:
            text: Full text to chunk
            embed_fn: Function to embed a list of sentences.
                      Signature: (sentences: List[str]) -> List[List[float]]
                      If None, falls back to paragraph-based chunking.
            similarity_threshold: Threshold below which to split (lower = more splits)
            window_size: Number of sentences to compare for similarity
            page_info: Optional page information
            
        Returns:
            List of TextChunk objects
        """
        if not text or not text.strip():
            return []
        
        # Clean text
        text = self._clean_text(text)
        
        # Split into sentences
        sentences = self._split_sentences(text)
        
        if len(sentences) <= 1:
            return self.chunk_text(text, page_info)
        
        # If no embedding function provided, fall back to paragraph chunking
        if embed_fn is None:
            logger.warning(
                "No embedding function provided for semantic chunking. "
                "Falling back to paragraph-based chunking."
            )
            return self.chunk_by_paragraphs(text, page_info)
        
        try:
            # Get embeddings for all sentences
            embeddings = embed_fn(sentences)
            embeddings = np.array(embeddings)
            
            # Calculate similarity between adjacent sentence windows
            boundaries = self._find_semantic_boundaries(
                embeddings=embeddings,
                sentences=sentences,
                similarity_threshold=similarity_threshold,
                window_size=window_size,
            )
            
            # Create chunks from boundaries
            chunks = self._create_chunks_from_boundaries(
                sentences=sentences,
                boundaries=boundaries,
                page_info=page_info,
            )
            
            return chunks
            
        except Exception as e:
            logger.error(f"Semantic chunking failed: {e}. Falling back to token-based.")
            return self.chunk_text(text, page_info)
    
    def _split_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences.
        
        Uses regex-based sentence boundary detection.
        
        Args:
            text: Text to split
            
        Returns:
            List of sentences
        """
        # Pattern for sentence boundaries
        # Handles: . ! ? followed by space and capital letter
        pattern = r'(?<=[.!?])\s+(?=[A-Z])'
        
        sentences = re.split(pattern, text)
        
        # Clean and filter
        sentences = [s.strip() for s in sentences if s.strip()]
        
        return sentences
    
    def _find_semantic_boundaries(
        self,
        embeddings: np.ndarray,
        sentences: List[str],
        similarity_threshold: float,
        window_size: int,
    ) -> List[int]:
        """
        Find semantic boundaries using cosine similarity.
        
        Compares windows of sentences and finds points where
        similarity drops below threshold.
        
        Args:
            embeddings: Sentence embeddings as numpy array
            sentences: List of sentences
            similarity_threshold: Minimum similarity to stay in same chunk
            window_size: Number of sentences per window
            
        Returns:
            List of sentence indices where chunks should start
        """
        boundaries = [0]  # Always start with first sentence
        
        if len(sentences) <= window_size * 2:
            return boundaries
        
        for i in range(window_size, len(sentences) - window_size):
            # Get embeddings for left and right windows
            left_window = embeddings[i - window_size:i]
            right_window = embeddings[i:i + window_size]
            
            # Average embeddings for each window
            left_avg = np.mean(left_window, axis=0)
            right_avg = np.mean(right_window, axis=0)
            
            # Calculate cosine similarity
            similarity = self._cosine_similarity(left_avg, right_avg)
            
            # If similarity is below threshold, this is a boundary
            if similarity < similarity_threshold:
                # Add boundary if not too close to previous
                if i - boundaries[-1] >= window_size:
                    boundaries.append(i)
        
        return boundaries
    
    def _cosine_similarity(self, a: np.ndarray, b: np.ndarray) -> float:
        """
        Calculate cosine similarity between two vectors.
        
        Args:
            a: First vector
            b: Second vector
            
        Returns:
            Cosine similarity (0 to 1)
        """
        norm_a = np.linalg.norm(a)
        norm_b = np.linalg.norm(b)
        
        if norm_a == 0 or norm_b == 0:
            return 0.0
        
        return float(np.dot(a, b) / (norm_a * norm_b))
    
    def _create_chunks_from_boundaries(
        self,
        sentences: List[str],
        boundaries: List[int],
        page_info: Optional[List[Dict[str, Any]]],
    ) -> List[TextChunk]:
        """
        Create TextChunk objects from sentence boundaries.
        
        Args:
            sentences: List of sentences
            boundaries: Indices where chunks start
            page_info: Optional page information
            
        Returns:
            List of TextChunk objects
        """
        chunks = []
        
        # Add final boundary if not present
        if len(sentences) not in boundaries:
            boundaries.append(len(sentences))
        
        for i in range(len(boundaries) - 1):
            start_idx = boundaries[i]
            end_idx = boundaries[i + 1]
            
            chunk_sentences = sentences[start_idx:end_idx]
            chunk_text = " ".join(chunk_sentences)
            
            # Skip empty chunks
            if not chunk_text.strip():
                continue
            
            # Check size constraints
            token_count = self._estimate_tokens(chunk_text)
            
            # If chunk is too large, split further with token-based
            if token_count > self.chunk_size * 1.5:
                sub_chunks = self.chunk_text(chunk_text, page_info)
                for sub_chunk in sub_chunks:
                    sub_chunk.metadata.chunk_index = len(chunks)
                    chunks.append(sub_chunk)
            else:
                # Determine page range
                page_start, page_end = (
                    self._find_page_range(chunk_text, page_info)
                    if page_info else (None, None)
                )
                
                chunks.append(TextChunk(
                    content=chunk_text,
                    token_count=token_count,
                    hash=self._compute_hash(chunk_text),
                    metadata=ChunkMetadata(
                        chunk_index=len(chunks),
                        page_start=page_start,
                        page_end=page_end,
                        section_title=self._extract_section_title(chunk_text),
                    ),
                ))
        
        return chunks
    
    def chunk_by_sentences(
        self,
        text: str,
        page_info: Optional[List[Dict[str, Any]]] = None,
    ) -> List[TextChunk]:
        """
        Chunk text using LlamaIndex SentenceSplitter.
        
        This provides sentence-aware boundary detection which is superior
        to fixed-size token windowing for RAG quality. Falls back to
        paragraph-based chunking if LlamaIndex is not available.
        
        Args:
            text: Full text to chunk
            page_info: Optional page information
            
        Returns:
            List of TextChunk objects
        """
        if not text or not text.strip():
            return []
        
        text = self._clean_text(text)
        
        try:
            from llama_index.core import Document as LlamaDocument
            from llama_index.core.node_parser import SentenceSplitter
        except ImportError:
            logger.warning(
                "llama-index-core not installed. "
                "Falling back to paragraph-based chunking. "
                "Install with: pip install llama-index-core>=0.10.0"
            )
            return self.chunk_by_paragraphs(text, page_info)
        
        try:
            llama_doc = LlamaDocument(
                text=text,
                metadata={"source": "upload"},
            )
            
            splitter = SentenceSplitter(
                chunk_size=self.chunk_size,
                chunk_overlap=self.chunk_overlap,
                paragraph_separator="\n\n",
                secondary_chunking_regex="[.!?]\\s+",
                tokenizer=self._tokenize,
            )
            
            nodes = splitter.get_nodes_from_documents([llama_doc])
            
            chunks = []
            for idx, node in enumerate(nodes):
                content = node.get_content()
                if not content.strip():
                    continue
                
                token_count = self._estimate_tokens(content)
                
                # Determine page range
                page_start, page_end = (
                    self._find_page_range(content, page_info)
                    if page_info else (None, None)
                )
                
                chunks.append(TextChunk(
                    content=content,
                    token_count=token_count,
                    hash=self._compute_hash(content),
                    metadata=ChunkMetadata(
                        chunk_index=idx,
                        page_start=page_start,
                        page_end=page_end,
                        section_title=self._extract_section_title(content),
                    ),
                ))
            
            logger.info(
                f"LlamaIndex SentenceSplitter produced {len(chunks)} chunks "
                f"(size={self.chunk_size}, overlap={self.chunk_overlap})"
            )
            return chunks
            
        except Exception as e:
            logger.error(
                f"LlamaIndex SentenceSplitter failed: {e}. "
                f"Falling back to paragraph-based chunking."
            )
            return self.chunk_by_paragraphs(text, page_info)

    def chunk_adaptive(
        self,
        text: str,
        strategy: ChunkingStrategy = ChunkingStrategy.SENTENCE,
        embed_fn: Optional[Callable[[List[str]], List[List[float]]]] = None,
        page_info: Optional[List[Dict[str, Any]]] = None,
    ) -> List[TextChunk]:
        """
        Chunk text using adaptive strategy selection.
        
        Default strategy is SENTENCE (LlamaIndex SentenceSplitter).
        Automatically selects the best chunking method based on
        text characteristics and available resources.
        
        Args:
            text: Text to chunk
            strategy: Chunking strategy to use (default: SENTENCE)
            embed_fn: Optional embedding function for semantic chunking
            page_info: Optional page information
            
        Returns:
            List of TextChunk objects
        """
        if strategy == ChunkingStrategy.TOKEN_WINDOW:
            return self.chunk_text(text, page_info)
        
        elif strategy == ChunkingStrategy.PARAGRAPH:
            return self.chunk_by_paragraphs(text, page_info)
        
        elif strategy == ChunkingStrategy.SEMANTIC:
            return self.chunk_semantic(text, embed_fn, page_info=page_info)
        
        elif strategy == ChunkingStrategy.SENTENCE:
            return self.chunk_by_sentences(text, page_info)
        
        elif strategy == ChunkingStrategy.HYBRID:
            # Try semantic first, fall back to sentence-based
            if embed_fn:
                return self.chunk_semantic(text, embed_fn, page_info=page_info)
            else:
                return self.chunk_by_sentences(text, page_info)
        
        else:
            logger.warning(f"Unknown strategy {strategy}, using sentence-based")
            return self.chunk_by_sentences(text, page_info)


# Default instance
chunking_service = ChunkingService()

