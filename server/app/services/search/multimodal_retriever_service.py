"""Workspace-scoped native visual and table retrieval."""

from __future__ import annotations

import asyncio
from collections import Counter
from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import (
    Chunk,
    Document,
    DocumentIndexCapability,
    DocumentVersion,
    MultimodalAsset,
    MultimodalAssetEmbedding,
)
from app.services.core.embedding_service import get_embedding_service
from app.services.documents.multimodal_index_service import (
    NativeVisualEmbeddingService,
    normalize_storage_vector,
)


@dataclass
class NativeMultimodalResult:
    chunk_id: UUID
    document_id: UUID
    document_title: str
    content: str
    score: float
    modality: str
    artifact_id: UUID
    page_start: int | None = None
    page_end: int | None = None
    section_title: str | None = None
    source_metadata: dict[str, Any] = field(default_factory=dict)
    provenance: list[dict[str, Any]] = field(default_factory=list)


def _split_markdown_row(line: str) -> list[str]:
    """Split one Markdown table row while preserving escaped pipe characters."""
    value = line.strip()
    if not value.startswith("|") or not value.endswith("|"):
        return []
    cells: list[str] = []
    current: list[str] = []
    escaped = False
    for character in value[1:-1]:
        if escaped:
            current.append(character)
            escaped = False
        elif character == "\\":
            escaped = True
        elif character == "|":
            cells.append("".join(current).strip())
            current = []
        else:
            current.append(character)
    if escaped:
        current.append("\\")
    cells.append("".join(current).strip())
    return cells


def _is_markdown_separator(cells: list[str]) -> bool:
    return bool(cells) and all(
        cell and set(cell.replace(":", "").replace("-", "")) == set()
        and "-" in cell
        for cell in cells
    )


def build_table_profile(table_text: str) -> str:
    """Build a bounded deterministic profile from all rows of a Markdown table.

    Native table Evidence is later capped before it reaches the model. Placing
    this profile first retains schema, row count and repeated categorical values
    even when categories occur near the end of a large CSV or worksheet.
    """
    parsed = [
        cells
        for line in (table_text or "").splitlines()
        if (cells := _split_markdown_row(line))
    ]
    if len(parsed) < 2:
        return ""
    headers = [cell.lstrip("\ufeff").removeprefix("ï»¿").strip() for cell in parsed[0]]
    rows = parsed[1:]
    if rows and _is_markdown_separator(rows[0]):
        rows = rows[1:]
    rows = [row for row in rows if len(row) == len(headers)]
    if not rows or not headers:
        return ""

    lines = [
        "Structured table profile (computed from all indexed rows):",
        f"- Row count: {len(rows)}",
        f"- Columns: {', '.join(headers)}",
    ]
    distributions: list[str] = []
    max_categories = min(20, max(1, len(rows) // 2))
    for index, header in enumerate(headers):
        values = [row[index].strip() for row in rows if row[index].strip()]
        counts = Counter(values)
        if (
            len(counts) <= max_categories
            and any(count > 1 for count in counts.values())
        ):
            summary = ", ".join(
                f"{value}={count}" for value, count in counts.most_common()
            )
            distributions.append(f"- {header}: {summary}")
    if distributions:
        lines.append("- Repeated categorical value counts:")
        lines.extend(f"  {line}" for line in distributions)
    return "\n".join(lines)


class MultimodalRetriever:
    """Search native modality indexes while preserving canonical chunk anchors."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.visual_encoder = NativeVisualEmbeddingService()
        self.text_encoder = get_embedding_service()

    async def _query_vector(self, query: str, modality: str) -> tuple[list[float], str]:
        if modality == "image":
            vector = await asyncio.to_thread(self.visual_encoder.encode_query, query)
            return vector, self.visual_encoder.model_name

        vector, model_info = await asyncio.to_thread(self.text_encoder.embed_text, query)
        return (
            normalize_storage_vector(vector, settings.MULTIMODAL_STORAGE_DIMENSION),
            model_info.name,
        )

    async def search(
        self,
        *,
        query: str,
        workspace_id: UUID,
        modality: str,
        top_k: int = 10,
        document_ids: list[UUID] | None = None,
    ) -> list[NativeMultimodalResult]:
        if modality not in {"image", "table"} or not query.strip():
            return []
        capability_name = "visual" if modality == "image" else "table"
        expected_model = (
            self.visual_encoder.model_name
            if modality == "image"
            else self.text_encoder.get_model_info().name
        )
        latest_capability_version = (
            select(func.max(DocumentVersion.version))
            .where(DocumentVersion.document_id == Document.id)
            .correlate(Document)
            .scalar_subquery()
        )
        capability_query = (
            select(DocumentIndexCapability.id)
            .join(
                DocumentVersion,
                DocumentVersion.id == DocumentIndexCapability.document_version_id,
            )
            .join(Document, Document.id == DocumentVersion.document_id)
            .where(
                Document.workspace_id == workspace_id,
                Document.status.in_(("READY", "READY_BASIC", "READY_ENRICHED")),
                DocumentVersion.version == latest_capability_version,
                DocumentIndexCapability.capability == capability_name,
                DocumentIndexCapability.status.in_(("ready", "degraded")),
                DocumentIndexCapability.model_name == expected_model,
            )
            .limit(1)
        )
        if document_ids:
            capability_query = capability_query.where(Document.id.in_(document_ids))
        if (await self.session.execute(capability_query)).scalar_one_or_none() is None:
            return []
        vector, model_name = await self._query_vector(query, modality)
        distance = MultimodalAssetEmbedding.embedding.cosine_distance(vector).label(
            "distance"
        )
        latest_version = (
            select(func.max(DocumentVersion.version))
            .where(DocumentVersion.document_id == Document.id)
            .correlate(Document)
            .scalar_subquery()
        )
        statement = (
            select(MultimodalAsset, Chunk, Document, distance)
            .join(
                MultimodalAssetEmbedding,
                MultimodalAssetEmbedding.asset_id == MultimodalAsset.id,
            )
            .join(Chunk, Chunk.id == MultimodalAsset.parent_chunk_id)
            .join(
                DocumentVersion,
                DocumentVersion.id == MultimodalAsset.document_version_id,
            )
            .join(Document, Document.id == DocumentVersion.document_id)
            .where(
                Document.workspace_id == workspace_id,
                Document.status.in_(("READY", "READY_BASIC", "READY_ENRICHED")),
                DocumentVersion.version == latest_version,
                MultimodalAsset.modality == modality,
                MultimodalAsset.status == "ready",
                MultimodalAssetEmbedding.model_name == model_name,
                select(DocumentIndexCapability.id)
                .where(
                    DocumentIndexCapability.document_version_id
                    == DocumentVersion.id,
                    DocumentIndexCapability.capability == capability_name,
                    DocumentIndexCapability.status.in_(("ready", "degraded")),
                    DocumentIndexCapability.model_name == model_name,
                )
                .exists(),
            )
            .order_by(distance)
            .limit(max(1, min(60, top_k)))
        )
        if document_ids:
            statement = statement.where(Document.id.in_(document_ids))

        rows = (await self.session.execute(statement)).all()
        explicitly_selected = set(document_ids or [])
        results: list[NativeMultimodalResult] = []
        minimum_score = (
            settings.MULTIMODAL_VISUAL_MIN_SCORE
            if modality == "image"
            else settings.MULTIMODAL_TABLE_MIN_SCORE
        )
        for asset, chunk, document, raw_distance in rows:
            score = max(0.0, min(1.0, 1.0 - float(raw_distance or 0.0)))
            source_metadata = dict(asset.source_metadata or {})
            selected_original_image = bool(
                modality == "image"
                and document.id in explicitly_selected
                and source_metadata.get("asset_role") == "original_upload"
            )
            if score < minimum_score and not selected_original_image:
                continue
            locator = dict(asset.locator_json or {})
            metadata = dict(chunk.source_metadata or {})
            metadata.update(source_metadata)
            metadata.update({
                "artifact_id": str(asset.id),
                "modality": asset.modality,
                "object_key": asset.object_key,
                "mime_type": asset.mime_type,
                "locator": locator,
                "native_block_id": source_metadata.get("block_id"),
                "native_embedding_model": model_name,
                "selected_asset_fallback": score < minimum_score,
            })
            provenance = [dict(item) for item in metadata.get("provenance") or []]
            native_provenance = {
                **locator,
                "artifact_id": str(asset.id),
                "modality": asset.modality,
                "object_key": asset.object_key,
                "mime_type": asset.mime_type,
            }
            if native_provenance not in provenance:
                provenance.append(native_provenance)
            content = asset.search_text.strip() or chunk.content or "[Visual evidence]"
            if modality == "table":
                profile = build_table_profile(content)
                if profile:
                    content = f"{profile}\n\nIndexed table rows:\n{content}"
            results.append(NativeMultimodalResult(
                chunk_id=chunk.id,
                document_id=document.id,
                document_title=document.title,
                content=content,
                score=score,
                modality=asset.modality,
                artifact_id=asset.id,
                page_start=locator.get("page_start") or chunk.page_start,
                page_end=locator.get("page_end") or chunk.page_end,
                section_title=chunk.section_title,
                source_metadata=metadata,
                provenance=provenance,
            ))
        return results

    async def search_visual(self, **kwargs) -> list[NativeMultimodalResult]:
        return await self.search(modality="image", **kwargs)

    async def search_tables(self, **kwargs) -> list[NativeMultimodalResult]:
        return await self.search(modality="table", **kwargs)
