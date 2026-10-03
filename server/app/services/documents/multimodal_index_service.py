"""Native image/table indexing without changing the canonical text index."""

from __future__ import annotations

import hashlib
import io
import logging
import math
import mimetypes
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable
from uuid import UUID, uuid5

from PIL import Image
from sqlalchemy import select

from app.core.config import settings
from app.db.models import (
    Chunk,
    DocumentIndexCapability,
    MultimodalAsset,
    MultimodalAssetEmbedding,
)
from app.services.core.embedding_service import get_embedding_service


logger = logging.getLogger(__name__)
ASSET_NAMESPACE = UUID("2b1d36ca-15c0-4a31-b0fd-50f3e813b27a")


@dataclass(frozen=True)
class AssetSpec:
    asset_key: str
    modality: str
    block_id: str
    object_key: str | None
    local_path: str | None
    mime_type: str | None
    search_text: str
    locator: dict[str, Any]
    source_metadata: dict[str, Any]


def _text(*parts: Any) -> str:
    return "\n".join(str(part).strip() for part in parts if str(part or "").strip())


def build_asset_specs(content_list: Iterable[dict[str, Any]]) -> list[AssetSpec]:
    """Convert canonical blocks into deterministic native-index asset specs."""
    specs: list[AssetSpec] = []
    seen: set[str] = set()
    for position, block in enumerate(content_list or []):
        if not isinstance(block, dict):
            continue
        modality = str(block.get("type") or block.get("block_type") or "").casefold()
        if modality not in {"image", "table"}:
            continue
        block_id = str(block.get("block_id") or f"legacy-{position}")
        object_key = block.get("image_object_key") or block.get("object_key")
        local_path = block.get("img_path") or block.get("image_path") or block.get("path")
        durable_local_path = bool(
            local_path and Path(str(local_path)).is_file()
        )
        if modality == "image" and not object_key and not durable_local_path:
            # A caption without image bytes remains searchable as text, but it
            # cannot be represented by a native visual embedding. Parser temp
            # paths are also ignored once their files no longer exist.
            continue
        if modality == "image":
            search_text = _text(
                block.get("image_caption"),
                block.get("image_footnote"),
                block.get("ocr_text"),
            )
        else:
            search_text = _text(
                block.get("table_caption"),
                block.get("table_body"),
                block.get("table_footnote"),
            )
        page_idx = block.get("page_idx")
        locator = {
            key: value
            for key, value in {
                "page_start": page_idx + 1 if isinstance(page_idx, int) else None,
                "page_end": page_idx + 1 if isinstance(page_idx, int) else None,
                "bbox": block.get("bbox"),
                "sheet_name": block.get("sheet_name"),
                "cell_range": block.get("cell_range"),
                "timestamp_start": block.get("timestamp_start"),
                "timestamp_end": block.get("timestamp_end"),
                "section_path": block.get("section_path"),
            }.items()
            if value is not None
        }
        signature = "|".join(
            (
                modality,
                str(object_key or local_path or ""),
                str(page_idx if page_idx is not None else ""),
                str(block.get("bbox") or ""),
                search_text,
            )
        )
        asset_key = hashlib.sha256(signature.encode("utf-8")).hexdigest()
        if asset_key in seen:
            continue
        seen.add(asset_key)
        source_metadata = dict(block.get("source_metadata") or {})
        source_metadata.update(
            {
                "block_id": block_id,
                "block_type": modality,
                "source_format": block.get("source_format"),
                "asset_role": block.get("asset_role"),
            }
        )
        specs.append(AssetSpec(
            asset_key=asset_key,
            modality=modality,
            block_id=block_id,
            object_key=str(object_key) if object_key else None,
            local_path=str(local_path) if durable_local_path else None,
            mime_type=block.get("mime_type")
            or mimetypes.guess_type(str(object_key or local_path or ""))[0],
            search_text=search_text,
            locator=locator,
            source_metadata={key: value for key, value in source_metadata.items() if value is not None},
        ))
    return specs


def normalize_storage_vector(values: Iterable[float], dimension: int = 768) -> list[float]:
    """L2-normalize then pad a native vector without changing cosine similarity."""
    vector = [float(value) for value in values]
    native_norm = math.sqrt(sum(value * value for value in vector))
    if native_norm:
        vector = [value / native_norm for value in vector]
    if len(vector) > dimension:
        raise ValueError(
            f"Native embedding dimension {len(vector)} exceeds storage dimension {dimension}"
        )
    return vector + [0.0] * (dimension - len(vector))


class NativeVisualEmbeddingService:
    """Lazy shared CLIP encoder for image assets and text queries."""

    _models: dict[str, Any] = {}
    _lock = threading.Lock()

    def __init__(self, model_name: str | None = None, storage_dimension: int | None = None):
        self.model_name = model_name or settings.MULTIMODAL_VISUAL_MODEL
        self.storage_dimension = int(
            storage_dimension or settings.MULTIMODAL_STORAGE_DIMENSION
        )

    def _model(self):
        if self.model_name in self._models:
            return self._models[self.model_name]
        with self._lock:
            if self.model_name not in self._models:
                from sentence_transformers import SentenceTransformer

                logger.info("Loading native visual embedding model: %s", self.model_name)
                self._models[self.model_name] = SentenceTransformer(self.model_name)
        return self._models[self.model_name]

    def encode_image(self, data: bytes) -> tuple[list[float], int]:
        if not data or len(data) > settings.MULTIMODAL_MAX_IMAGE_BYTES:
            raise ValueError("Image is empty or exceeds MULTIMODAL_MAX_IMAGE_BYTES")
        with Image.open(io.BytesIO(data)) as image:
            rgb = image.convert("RGB")
            native = self._model().encode(rgb, convert_to_numpy=True).tolist()
        return normalize_storage_vector(native, self.storage_dimension), len(native)

    def encode_query(self, query: str) -> list[float]:
        native = self._model().encode(query, convert_to_numpy=True).tolist()
        return normalize_storage_vector(native, self.storage_dimension)


def _upsert_capability(
    session,
    document_version_id: UUID,
    capability: str,
    status: str,
    *,
    model_name: str | None = None,
    item_count: int = 0,
    error_code: str | None = None,
    details: dict[str, Any] | None = None,
) -> DocumentIndexCapability:
    row = session.execute(
        select(DocumentIndexCapability).where(
            DocumentIndexCapability.document_version_id == document_version_id,
            DocumentIndexCapability.capability == capability,
        )
    ).scalar_one_or_none()
    if row is None:
        row = DocumentIndexCapability(
            document_version_id=document_version_id,
            capability=capability,
            status=status,
        )
        session.add(row)
    row.status = status
    row.model_name = model_name
    row.item_count = item_count
    row.error_code = error_code
    row.details_json = details or {}
    return row


def set_index_capability(session, document_version_id: UUID, capability: str, status: str, **kwargs):
    """Public helper for enrichment workers updating graph capability state."""
    return _upsert_capability(
        session, document_version_id, capability, status, **kwargs
    )


def ensure_index_capability(
    session,
    document_version_id: UUID,
    capability: str,
    status: str,
    **kwargs,
):
    """Initialize capability state without downgrading a published channel."""
    row = session.execute(
        select(DocumentIndexCapability).where(
            DocumentIndexCapability.document_version_id == document_version_id,
            DocumentIndexCapability.capability == capability,
        )
    ).scalar_one_or_none()
    if row is not None:
        return row
    return _upsert_capability(
        session, document_version_id, capability, status, **kwargs
    )


def _asset_bytes(spec: AssetSpec, storage) -> bytes:
    if spec.object_key:
        return storage.download(spec.object_key)
    if spec.local_path and Path(spec.local_path).is_file():
        return Path(spec.local_path).read_bytes()
    raise FileNotFoundError("Visual asset has no readable object key or local path")


def _prune_stale_assets(
    session,
    existing: dict[str, MultimodalAsset],
    desired_keys: set[str],
) -> int:
    """Remove native assets that are no longer present in canonical content."""
    stale_keys = set(existing) - desired_keys
    for asset_key in stale_keys:
        session.delete(existing.pop(asset_key))
    return len(stale_keys)


def index_multimodal_assets(
    session,
    *,
    document_version_id: UUID,
    content_list: list[dict[str, Any]],
    chunks: list[Chunk],
    storage,
) -> dict[str, dict[str, Any]]:
    """Index image/table assets; modality failures are isolated from text publication."""
    _upsert_capability(
        session, document_version_id, "text", "ready", item_count=len(chunks)
    )
    specs = build_asset_specs(content_list)
    by_block: dict[str, Chunk] = {}
    by_page: dict[int, Chunk] = {}
    for chunk in chunks:
        metadata = dict(chunk.source_metadata or {})
        block_id = metadata.get("block_id")
        if block_id:
            by_block.setdefault(str(block_id), chunk)
        if chunk.page_start:
            by_page.setdefault(int(chunk.page_start), chunk)

    existing = {
        row.asset_key: row
        for row in session.execute(
            select(MultimodalAsset).where(
                MultimodalAsset.document_version_id == document_version_id
            )
        ).scalars()
    }
    pruned_count = _prune_stale_assets(
        session,
        existing,
        {spec.asset_key for spec in specs},
    )
    if pruned_count:
        logger.info(
            "Pruned %s stale native assets for document version %s",
            pruned_count,
            document_version_id,
        )
    visual_encoder = NativeVisualEmbeddingService()
    table_encoder = get_embedding_service()
    stats: dict[str, dict[str, Any]] = {}
    for modality in ("image", "table"):
        selected = [spec for spec in specs if spec.modality == modality]
        capability = "visual" if modality == "image" else "table"
        if not selected:
            _upsert_capability(
                session, document_version_id, capability, "not_applicable"
            )
            stats[capability] = {"status": "not_applicable", "item_count": 0}
            continue

        indexed = 0
        errors: list[str] = []
        model_name = (
            visual_encoder.model_name
            if modality == "image"
            else table_encoder.get_model_info().name
        )
        for spec in selected:
            parent = by_block.get(spec.block_id)
            if parent is None:
                page = spec.locator.get("page_start")
                parent = by_page.get(int(page)) if page else None
            if parent is None:
                errors.append(f"{spec.block_id}:missing_parent_chunk")
                continue
            asset = existing.get(spec.asset_key)
            if asset is None:
                asset = MultimodalAsset(
                    id=uuid5(ASSET_NAMESPACE, f"{document_version_id}:{spec.asset_key}"),
                    document_version_id=document_version_id,
                    parent_chunk_id=parent.id,
                    asset_key=spec.asset_key,
                    modality=modality,
                    object_key=spec.object_key,
                    mime_type=spec.mime_type,
                    search_text=spec.search_text,
                    locator_json=spec.locator,
                    source_metadata=spec.source_metadata,
                    content_hash=hashlib.sha256(spec.asset_key.encode("ascii")).hexdigest(),
                    status="pending",
                )
                session.add(asset)
                session.flush()
                existing[spec.asset_key] = asset
            else:
                # Retry/backfill may rebuild canonical locators while retaining
                # the same durable asset identity. Keep citation provenance in
                # sync even when the expensive native embedding can be reused.
                asset.parent_chunk_id = parent.id
                asset.modality = modality
                asset.object_key = spec.object_key
                asset.mime_type = spec.mime_type
                asset.search_text = spec.search_text
                asset.locator_json = spec.locator
                asset.source_metadata = spec.source_metadata
            has_embedding = session.execute(
                select(MultimodalAssetEmbedding.id).where(
                    MultimodalAssetEmbedding.asset_id == asset.id,
                    MultimodalAssetEmbedding.model_name == model_name,
                )
            ).scalar_one_or_none()
            if has_embedding:
                asset.status = "ready"
                indexed += 1
                continue
            try:
                if modality == "image":
                    vector, native_dimension = visual_encoder.encode_image(
                        _asset_bytes(spec, storage)
                    )
                else:
                    vector, _ = table_encoder.embed_text(spec.search_text)
                    native_dimension = len(vector)
                    vector = normalize_storage_vector(
                        vector, settings.MULTIMODAL_STORAGE_DIMENSION
                    )
                embedding = MultimodalAssetEmbedding(
                    asset_id=asset.id,
                    model_name=model_name,
                    native_dimension=native_dimension,
                    storage_dimension=settings.MULTIMODAL_STORAGE_DIMENSION,
                )
                embedding.embedding = vector
                session.add(embedding)
                asset.status = "ready"
                indexed += 1
            except Exception as exc:
                asset.status = "failed"
                errors.append(f"{spec.block_id}:{type(exc).__name__}")
                logger.warning(
                    "Native %s indexing failed for block %s: %s",
                    modality,
                    spec.block_id,
                    exc,
                )

        status = "ready" if indexed == len(selected) else ("degraded" if indexed else "failed")
        _upsert_capability(
            session,
            document_version_id,
            capability,
            status,
            model_name=model_name,
            item_count=indexed,
            error_code="ASSET_INDEX_PARTIAL" if errors else None,
            details={"expected": len(selected), "errors": errors[:20]},
        )
        stats[capability] = {
            "status": status,
            "item_count": indexed,
            "expected": len(selected),
        }

    temporal_count = sum(
        1
        for chunk in chunks
        if chunk.timestamp_start is not None or chunk.timestamp_end is not None
    )
    _upsert_capability(
        session,
        document_version_id,
        "temporal",
        "ready" if temporal_count else "not_applicable",
        item_count=temporal_count,
        details={"representation": "timestamped_text"} if temporal_count else {},
    )
    stats["temporal"] = {
        "status": "ready" if temporal_count else "not_applicable",
        "item_count": temporal_count,
    }
    return stats
