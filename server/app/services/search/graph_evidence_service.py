"""Resolve workspace-scoped LightRAG evidence to canonical application chunks."""

from __future__ import annotations

import re
from collections import defaultdict
from typing import Any, Iterable, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.core.config import settings
from app.db.models import Chunk, Document, DocumentVersion, GraphChunkMapping
from app.db.session import AsyncSessionLocal
from app.services.core.retriever_service import RetrievalResult, resolve_chunk_provenance


_UUID_RE = re.compile(
    r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[1-5][0-9a-fA-F]{3}-"
    r"[89abAB][0-9a-fA-F]{3}-[0-9a-fA-F]{12}"
)
_TOKEN_RE = re.compile(r"\w+", re.UNICODE)
_RETRIEVABLE_STATUSES = ("READY", "READY_BASIC", "READY_ENRICHED")


class GraphEvidenceResolver:
    """Map LightRAG chunk references to source chunks that can be cited safely."""

    @classmethod
    async def resolve(
        cls,
        graph_payload: dict[str, Any],
        workspace_id: UUID,
        document_ids: Optional[list[UUID]] = None,
        limit: int = 10,
    ) -> list[RetrievalResult]:
        data = graph_payload.get("data") if isinstance(graph_payload, dict) else None
        graph_chunks = list((data or {}).get("chunks") or [])
        if not graph_chunks:
            return []

        reference_paths = {
            str(item.get("reference_id")): str(item.get("file_path") or "")
            for item in ((data or {}).get("references") or [])
            if item.get("reference_id")
        }
        allowed_document_ids = {UUID(str(item)) for item in document_ids or []}

        normalized: list[dict[str, Any]] = []
        for item in graph_chunks:
            graph_chunk_id = str(item.get("chunk_id") or "").strip()
            content = str(item.get("content") or "").strip()
            source_path = str(item.get("file_path") or "").strip()
            if not source_path and item.get("reference_id"):
                source_path = reference_paths.get(str(item.get("reference_id")), "")
            document_id = cls._extract_document_id(source_path)
            if not graph_chunk_id or not content or document_id is None:
                continue
            if allowed_document_ids and document_id not in allowed_document_ids:
                continue
            normalized.append(
                {
                    "graph_chunk_id": graph_chunk_id,
                    "content": content,
                    "source_path": source_path,
                    "document_id": document_id,
                }
            )

        if not normalized:
            return []

        async with AsyncSessionLocal() as session:
            graph_ids = [item["graph_chunk_id"] for item in normalized]
            existing_stmt = (
                select(GraphChunkMapping, Chunk, DocumentVersion, Document)
                .join(Chunk, Chunk.id == GraphChunkMapping.chunk_id)
                .join(DocumentVersion, DocumentVersion.id == Chunk.document_version_id)
                .join(Document, Document.id == DocumentVersion.document_id)
                .where(
                    GraphChunkMapping.workspace_id == workspace_id,
                    GraphChunkMapping.lightrag_chunk_id.in_(graph_ids),
                    Document.workspace_id == workspace_id,
                    Document.status.in_(_RETRIEVABLE_STATUSES),
                )
            )
            existing_rows = await session.execute(existing_stmt)
            existing = {
                mapping.lightrag_chunk_id: (mapping, chunk, version, document)
                for mapping, chunk, version, document in existing_rows.all()
            }

            unresolved = [
                item for item in normalized if item["graph_chunk_id"] not in existing
            ]
            candidate_document_ids = {item["document_id"] for item in unresolved}
            candidates_by_document: dict[UUID, list[tuple[Chunk, DocumentVersion, Document]]] = defaultdict(list)

            if candidate_document_ids:
                candidate_stmt = (
                    select(Chunk, DocumentVersion, Document)
                    .join(DocumentVersion, DocumentVersion.id == Chunk.document_version_id)
                    .join(Document, Document.id == DocumentVersion.document_id)
                    .where(
                        Document.workspace_id == workspace_id,
                        Document.id.in_(candidate_document_ids),
                        Document.status.in_(_RETRIEVABLE_STATUSES),
                    )
                    .order_by(Document.id, DocumentVersion.version.desc(), Chunk.chunk_index)
                )
                candidate_rows = await session.execute(candidate_stmt)

                latest_version_by_document: dict[UUID, UUID] = {}
                for chunk, version, document in candidate_rows.all():
                    latest_version_id = latest_version_by_document.setdefault(
                        document.id,
                        version.id,
                    )
                    if version.id == latest_version_id and chunk.content:
                        candidates_by_document[document.id].append((chunk, version, document))

            resolved = dict(existing)
            mapping_values: list[dict[str, Any]] = []
            threshold = float(settings.GRAPH_RAG_CHUNK_MATCH_THRESHOLD)
            for item in unresolved:
                best = cls._best_chunk_match(
                    item["content"],
                    candidates_by_document.get(item["document_id"], []),
                )
                if best is None:
                    continue
                chunk, version, document, match_score = best
                if match_score < threshold:
                    continue

                mapping_values.append(
                    {
                        "workspace_id": workspace_id,
                        "document_id": document.id,
                        "document_version_id": version.id,
                        "chunk_id": chunk.id,
                        "lightrag_chunk_id": item["graph_chunk_id"],
                        "source_path": item["source_path"],
                        "match_score": match_score,
                    }
                )
                resolved[item["graph_chunk_id"]] = (
                    None,
                    chunk,
                    version,
                    document,
                    match_score,
                )

            if mapping_values:
                insert_stmt = pg_insert(GraphChunkMapping).values(mapping_values)
                insert_stmt = insert_stmt.on_conflict_do_update(
                    constraint="uq_graph_chunk_mapping_workspace_chunk",
                    set_={
                        "document_id": insert_stmt.excluded.document_id,
                        "document_version_id": insert_stmt.excluded.document_version_id,
                        "chunk_id": insert_stmt.excluded.chunk_id,
                        "source_path": insert_stmt.excluded.source_path,
                        "match_score": insert_stmt.excluded.match_score,
                    },
                )
                await session.execute(insert_stmt)
                await session.commit()

            results: list[RetrievalResult] = []
            seen_chunk_ids: set[UUID] = set()
            for rank, item in enumerate(normalized, start=1):
                resolved_item = resolved.get(item["graph_chunk_id"])
                if resolved_item is None:
                    continue
                if len(resolved_item) == 4:
                    mapping, chunk, version, document = resolved_item
                    match_score = float(mapping.match_score)
                else:
                    _, chunk, version, document, match_score = resolved_item
                if chunk.id in seen_chunk_ids:
                    continue
                seen_chunk_ids.add(chunk.id)
                metadata, provenance, page_start, page_end = resolve_chunk_provenance(
                    chunk.source_metadata,
                    chunk.page_start,
                    chunk.page_end,
                )
                results.append(
                    RetrievalResult(
                        chunk_id=chunk.id,
                        document_id=document.id,
                        document_title=document.title,
                        content=chunk.content or item["content"],
                        score=max(0.0, min(1.0, float(match_score))),
                        page_start=page_start,
                        page_end=page_end,
                        section_title=chunk.section_title,
                        source_metadata=metadata,
                        provenance=provenance,
                    )
                )
                if len(results) >= limit:
                    break

            return results

    @staticmethod
    def _extract_document_id(source_path: str) -> Optional[UUID]:
        matches = _UUID_RE.findall(source_path or "")
        if not matches:
            return None
        try:
            return UUID(matches[-1])
        except ValueError:
            return None

    @classmethod
    def _best_chunk_match(
        cls,
        graph_content: str,
        candidates: Iterable[tuple[Chunk, DocumentVersion, Document]],
    ) -> Optional[tuple[Chunk, DocumentVersion, Document, float]]:
        best: Optional[tuple[Chunk, DocumentVersion, Document, float]] = None
        for chunk, version, document in candidates:
            score = cls._content_similarity(graph_content, chunk.content or "")
            if best is None or score > best[3]:
                best = (chunk, version, document, score)
        return best

    @staticmethod
    def _content_similarity(left: str, right: str) -> float:
        left_tokens = set(_TOKEN_RE.findall(left.casefold()))
        right_tokens = set(_TOKEN_RE.findall(right.casefold()))
        if not left_tokens or not right_tokens:
            return 0.0
        overlap = len(left_tokens & right_tokens)
        containment = overlap / min(len(left_tokens), len(right_tokens))
        union = overlap / len(left_tokens | right_tokens)
        return (0.75 * containment) + (0.25 * union)
