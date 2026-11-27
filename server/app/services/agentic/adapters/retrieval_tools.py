"""Workspace-scoped adapter from HybridRetriever to typed Evidence."""

from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from types import SimpleNamespace
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.models import Chunk, Document, DocumentVersion

from app.core.config import settings
from app.services.agentic.contracts import Evidence, EvidenceLocator, ExecutionContext, ToolResult
from app.services.agentic.tool_registry import ToolDefinition, ToolRegistry
from app.services.search.hybrid_retriever_service import HybridRetriever
from app.services.conversation.evidence_policy import failed_retrieval


TOOL_NAME = "search_multimodal_evidence"
TOOL_VERSION = "v2"


async def structured_source_prefix(session, context, query, results, limit):
    """Retrieve source-order anchors, never a search-ranked row as file ordinal."""
    folded = unicodedata.normalize("NFKD", query.casefold().replace("đ", "d")).encode("ascii", "ignore").decode()
    first_row = bool(re.search(r"\b(?:first (?:data )?row|(?:dong|hang)(?: du lieu)? dau(?: tien)?)\b", folded))
    overview = bool(re.search(r"bao nhieu|so (?:mau|luong)|dac trung|how many|number of|features|fields|columns", folded))
    if not first_row and not overview:
        return []
    # Explicit selection may supply a missing anchor; workspace-wide recall
    # only enriches documents already retrieved, not every file in the corpus.
    ids = context.document_ids if context.document_ids is not None else [
        value for item in results if (value := _uuid(getattr(item, "document_id", None)))]
    if not ids:
        return []
    documents = list(await session.scalars(select(Document).where(
        Document.workspace_id == context.workspace_id, Document.id.in_(ids),
        Document.status.not_in(["DELETED", "ARCHIVED"])).order_by(Document.id).limit(6)))
    anchors = []
    for document in documents:
        title = document.title.casefold()
        if not ((first_row and title.endswith(".csv")) or (overview and title.endswith(".json"))):
            continue
        version = await session.scalar(select(DocumentVersion.id).where(
            DocumentVersion.document_id == document.id).order_by(DocumentVersion.version.desc()).limit(1))
        chunks = list(await session.scalars(select(Chunk).where(
            Chunk.document_version_id == version, Chunk.chunk_index < (1 if first_row and title.endswith(".csv") else 3))
            .order_by(Chunk.chunk_index).limit(min(limit, 3))))
        for chunk in chunks:
            if not (chunk.content or "").strip():
                continue
            anchors.append(SimpleNamespace(chunk_id=chunk.id, document_id=document.id,
                document_title=document.title, content=chunk.content, source_metadata=chunk.source_metadata,
                page_start=chunk.page_start, page_end=chunk.page_end, score=0.5,
                provenance=[{"kind": "source_order_anchor", "chunk_index": chunk.chunk_index,
                    "document_version_id": str(version), "source_format": title.rsplit(".", 1)[-1]}]))
    return anchors[:limit]


def _uuid(value: Any) -> UUID | None:
    try:
        return UUID(str(value)) if value else None
    except (TypeError, ValueError):
        return None


def _milliseconds(value: Any, *, already_milliseconds: bool = False) -> int | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    # Existing chunk metadata stores transcript offsets in seconds. Explicit
    # *_ms fields are already milliseconds and must never be scaled again.
    return round(number) if already_milliseconds else round(number * 1000)


def _first_value(*values: Any) -> Any:
    return next((value for value in values if value is not None), None)


def _section_label(metadata: dict[str, Any], first: dict[str, Any], fallback: Any) -> str | None:
    value = _first_value(
        metadata.get("paragraph"),
        first.get("paragraph"),
        metadata.get("section_path"),
        first.get("section_path"),
        fallback,
    )
    if isinstance(value, (list, tuple)):
        parts = [str(part).strip() for part in value if str(part).strip()]
        return " > ".join(parts) or None
    text = str(value).strip() if value is not None else ""
    return text or None


def _columns(metadata: dict[str, Any], first: dict[str, Any]) -> list[str]:
    value = _first_value(metadata.get("columns"), first.get("columns"))
    if value is None:
        return []
    if isinstance(value, (list, tuple, set)):
        return [str(item) for item in value]
    return [str(value)]


def _source_type(metadata: dict[str, Any], provenance: list[dict[str, Any]]) -> tuple[str, str]:
    joined = {**metadata}
    for item in provenance:
        if isinstance(item, dict):
            for key, value in item.items():
                joined.setdefault(key, value)
    block_type = str(joined.get("block_type") or joined.get("type") or "").lower()
    source_format = str(joined.get("source_format") or joined.get("mime_type") or "").lower()
    if block_type == "table" or source_format in {"csv", "xlsx", "xls"}:
        return "table", "table"
    if block_type in {"image", "picture", "figure"} or source_format.startswith("image"):
        return "image", "image"
    if source_format.startswith("audio") or source_format in {"mp3", "wav", "m4a", "flac"}:
        return "audio", "audio"
    if source_format.startswith("video") or source_format in {"mp4", "mov", "mkv", "webm"}:
        return "video", "video"
    if joined.get("source_url"):
        return "web", "text"
    return "document", "text"


def _calibrated_retrieval_score(result: Any) -> float:
    """Return channel relevance, not the small rank-fusion accumulator.

    Weighted RRF values are intentionally around 0.01 and are meaningful only
    for ordering. Agent coverage uses a 0..1 threshold, so feeding it the RRF
    accumulator made strong evidence look weak and triggered unnecessary
    retrieve-more rounds.
    """
    candidates = [
        getattr(result, name, None)
        for name in (
            "rerank_score",
            "visual_score",
            "table_score",
            "vector_score",
            "graph_score",
        )
    ]
    channel_scores = []
    for value in candidates:
        try:
            if value is not None:
                channel_scores.append(max(0.0, min(1.0, float(value))))
        except (TypeError, ValueError):
            continue
    # BM25 is not a probability: it grows with term frequency, corpus rarity
    # and query length. Saturate it before comparing it with cosine/reranker
    # scores, otherwise every raw BM25 value above one looks perfectly certain.
    bm25_score = getattr(result, "bm25_score", None)
    try:
        if bm25_score is not None:
            channel_scores.append(1.0 - math.exp(-max(0.0, float(bm25_score))))
    except (TypeError, ValueError):
        pass
    if channel_scores:
        return max(channel_scores)
    try:
        return max(0.0, min(1.0, float(getattr(result, "score", 0.0) or 0.0)))
    except (TypeError, ValueError):
        return 0.0


def _result_to_evidence(
    result: Any,
    context: ExecutionContext,
    *,
    tool_name: str = TOOL_NAME,
) -> Evidence:
    metadata = dict(getattr(result, "source_metadata", None) or {})
    provenance = [dict(item) for item in (getattr(result, "provenance", None) or []) if isinstance(item, dict)]
    locator_metadata = metadata.get("locator") if isinstance(metadata.get("locator"), dict) else {}
    first = {**locator_metadata, **(provenance[0] if provenance else {})}
    source_type, modality = _source_type(metadata, provenance)
    modality = str(getattr(result, "modality", None) or metadata.get("modality") or modality)
    if modality == "image":
        source_type = "image"
    elif modality == "table":
        source_type = "table"
    excerpt = str(getattr(result, "content", "") or "").strip()
    content_hash = hashlib.sha256(excerpt.encode("utf-8")).hexdigest()
    page_start = getattr(result, "page_start", None)
    page_end = getattr(result, "page_end", None)
    bbox = _first_value(metadata.get("bbox"), first.get("bbox"))
    timestamp_start_ms = _first_value(
        metadata.get("timestamp_start_ms"),
        first.get("timestamp_start_ms"),
    )
    timestamp_end_ms = _first_value(
        metadata.get("timestamp_end_ms"),
        first.get("timestamp_end_ms"),
    )
    locator = EvidenceLocator(
        page_start=page_start,
        page_end=page_end or page_start,
        paragraph=_section_label(metadata, first, getattr(result, "section_title", None)),
        paragraph_index=_first_value(metadata.get("paragraph_index"), first.get("paragraph_index")),
        slide_index=_first_value(metadata.get("slide_index"), first.get("slide_index")),
        bbox=bbox,
        sheet_name=_first_value(metadata.get("sheet_name"), first.get("sheet_name")),
        row_start=_first_value(metadata.get("row_start"), first.get("row_start")),
        row_end=_first_value(metadata.get("row_end"), first.get("row_end")),
        columns=_columns(metadata, first),
        cell_range=_first_value(metadata.get("cell_range"), first.get("cell_range")),
        timestamp_start_ms=(
            _milliseconds(timestamp_start_ms, already_milliseconds=True)
            if timestamp_start_ms is not None
            else _milliseconds(_first_value(metadata.get("timestamp_start"), first.get("timestamp_start")))
        ),
        timestamp_end_ms=(
            _milliseconds(timestamp_end_ms, already_milliseconds=True)
            if timestamp_end_ms is not None
            else _milliseconds(_first_value(metadata.get("timestamp_end"), first.get("timestamp_end")))
        ),
        source_url=_first_value(metadata.get("source_url"), first.get("source_url")),
        span_start=_first_value(metadata.get("span_start"), first.get("span_start")),
        span_end=_first_value(metadata.get("span_end"), first.get("span_end")),
    )
    return Evidence(
        source_type=source_type,
        modality=modality,
        document_id=_uuid(getattr(result, "document_id", None)),
        chunk_id=_uuid(getattr(result, "chunk_id", None)),
        artifact_id=_uuid(
            getattr(result, "artifact_id", None) or metadata.get("artifact_id")
        ),
        title=str(getattr(result, "document_title", "") or ""),
        excerpt=excerpt,
        locator=locator,
        retrieval_score=_calibrated_retrieval_score(result),
        rerank_score=(
            max(0.0, float(getattr(result, "rerank_score", 0.0)))
            if getattr(result, "rerank_score", None) is not None
            else None
        ),
        provenance=provenance,
        content_hash=content_hash,
        access_scope=f"workspace:{context.workspace_id}",
        tool_name=tool_name,
        tool_version=TOOL_VERSION,
    )


def register_retrieval_tools(registry: ToolRegistry, session: AsyncSession, *, source_question: str | None = None) -> None:
    async def search(
        context: ExecutionContext,
        tool_input: dict[str, Any],
        *,
        registered_name: str,
        forced_channels: set[str] | None = None,
    ) -> ToolResult:
        query = str(tool_input.get("query") or "").strip()
        if not query:
            return ToolResult(success=False, error_code="INVALID_QUERY", error_message="Query is empty")
        requested_top_k = max(1, min(20, int(tool_input.get("top_k") or 8)))
        channels = forced_channels or set(
            tool_input.get("channels")
            or ("vector", "bm25", "graph", "visual", "table")
        )
        # An explicit empty selection grants no documents; None alone means
        # workspace scope. Some retrievers treat [] as an unfiltered corpus.
        if context.document_ids == []:
            return ToolResult(success=True, data={
                "query": query, "channels": sorted(channels),
                "diagnostics": {"scope": "empty_selection"}, "retrieval_state": "ok",
            }, evidence=[])
        retriever = HybridRetriever(session=session, enable_hyde=False)
        results = await retriever.retrieve(
            query=query,
            workspace_id=context.workspace_id,
            top_k=requested_top_k,
            document_ids=context.document_ids,
            use_graph="graph" in channels,
            use_vector="vector" in channels,
            use_bm25="bm25" in channels,
            use_visual="visual" in channels,
            use_table="table" in channels,
            use_hyde=False,
            **({"required_modality": "table"} if registered_name == "search_table_evidence" else
               {"required_modality": "image"} if registered_name == "search_visual_evidence" else {}),
        )
        anchors = await structured_source_prefix(session, context, source_question or query, results, requested_top_k)
        anchored_csv = {str(item.document_id) for item in anchors
                        if item.provenance[0].get("source_format") == "csv"}
        seen = set()
        ordered = []
        for item in [*anchors, *results]:
            artifact_id = _uuid(getattr(item, "artifact_id", None)
                or (getattr(item, "source_metadata", None) or {}).get("artifact_id"))
            key = ("artifact", str(artifact_id)) if artifact_id else ("chunk", str(getattr(item, "chunk_id", "")))
            if item not in anchors and str(getattr(item, "document_id", "")) in anchored_csv:
                continue
            if key not in seen:
                ordered.append(item)
                seen.add(key)
        evidence = [
            _result_to_evidence(item, context, tool_name=registered_name)
            for item in ordered[:requested_top_k]
            if getattr(item, "content", None)
        ]
        return ToolResult(
            success=True,
            data={
                "query": query,
                "channels": sorted(channels),
                "diagnostics": dict(getattr(retriever, "diagnostics", {}) or {}),
                "retrieval_state": "error" if not evidence and failed_retrieval(getattr(retriever, "diagnostics", {}) or {}) else "ok",
            },
            evidence=evidence,
        )

    definitions = (
        (TOOL_NAME, None),
        ("search_semantic_evidence", {"vector", "bm25"}),
        ("search_lexical_evidence", {"bm25", "vector"}),
        (
            "search_relational_evidence",
            {"vector", "bm25", "graph"},
        ),
        ("search_visual_evidence", {"visual", "vector"}),
        ("search_table_evidence", {"table", "bm25", "vector"}),
        ("search_temporal_evidence", {"vector", "bm25"}),
    )
    for name, forced_channels in definitions:
        async def handler(context, tool_input, *, _name=name, _channels=forced_channels):
            return await search(
                context,
                tool_input,
                registered_name=_name,
                forced_channels=_channels,
            )

        registry.register(ToolDefinition(
            name=name,
            version=TOOL_VERSION,
            risk="read_only",
            timeout_seconds=float(settings.CHAT_RAG_RETRIEVAL_TIMEOUT_SECONDS),
            input_schema={
                "type": "object",
                "required": ["query"],
                "properties": {
                    "query": {"type": "string", "minLength": 1},
                    "top_k": {"type": "integer", "minimum": 1, "maximum": 20},
                    "channels": {
                        "type": "array",
                        "items": {
                            "enum": ["vector", "bm25", "graph", "visual", "table"]
                        },
                    },
                },
            },
            output_schema={"type": "object", "properties": {"evidence": {"type": "array"}}},
            handler=handler,
        ))
