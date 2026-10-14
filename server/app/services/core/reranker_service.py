"""Cross-encoder reranking with a fast, deterministic fallback."""

from __future__ import annotations

import asyncio
import logging
import math
import threading
from typing import Any, Callable, List, Optional, Tuple

try:
    from sentence_transformers import CrossEncoder

    SENTENCE_TRANSFORMERS_AVAILABLE = True
except ImportError:
    CrossEncoder = None
    SENTENCE_TRANSFORMERS_AVAILABLE = False

from app.core.config import settings
from app.services.core.retriever_service import RetrievalResult

logger = logging.getLogger(__name__)


class RerankerService:
    """Rerank fused retrieval candidates without downloading models in requests."""

    def __init__(self, model_name: Optional[str] = None):
        self.model_name = model_name or settings.RERANKER_MODEL
        self.model: Any = None
        self._load_attempted = False
        self._load_error: Optional[str] = None
        self._load_lock = threading.Lock()

        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            self._load_attempted = True
            self._load_error = "sentence-transformers is not installed"
            logger.warning("Reranking disabled: %s", self._load_error)
        else:
            logger.info("Reranker configured with model: %s", self.model_name)

    def _load_model(self) -> None:
        if self.model is not None or self._load_attempted:
            return

        with self._load_lock:
            if self.model is not None or self._load_attempted:
                return
            self._load_attempted = True
            try:
                model_source = self.model_name
                if not settings.RERANKER_ALLOW_RUNTIME_DOWNLOAD:
                    from huggingface_hub import snapshot_download

                    model_source = snapshot_download(
                        repo_id=self.model_name,
                        local_files_only=True,
                    )
                self.model = CrossEncoder(model_source)
                logger.info("Reranker model loaded from %s", model_source)
            except Exception as exc:
                self._load_error = str(exc)
                logger.warning(
                    "Reranker unavailable; using RRF/BM25/vector order: %s",
                    exc,
                )

    @staticmethod
    def _normalize(raw_score: float) -> float:
        try:
            return 1.0 / (1.0 + math.exp(-raw_score))
        except (OverflowError, ValueError):
            return 1.0 if raw_score > 0 else 0.0

    async def rerank(
        self,
        query: str,
        results: List[RetrievalResult],
        top_k: int = 5,
    ) -> List[RetrievalResult]:
        if len(results) <= 1 or len(results) < top_k:
            return results
        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            return results[:top_k]

        await asyncio.to_thread(self._load_model)
        if self.model is None:
            return results[:top_k]

        pairs = [[query, item.content] for item in results]
        try:
            scores = await asyncio.to_thread(
                self.model.predict,
                pairs,
                batch_size=settings.RERANKER_BATCH_SIZE,
                show_progress_bar=False,
            )
        except Exception as exc:
            logger.warning("Reranker inference failed; using original order: %s", exc)
            return results[:top_k]

        for index, item in enumerate(results):
            item.rerank_score = self._normalize(float(scores[index]))
        return sorted(results, key=lambda item: item.rerank_score, reverse=True)[:top_k]

    async def warmup(self) -> bool:
        """Load cached model weights before the first retrieval request."""
        if not settings.ENABLE_RERANKING:
            return False
        await asyncio.to_thread(self._load_model)
        return self.model is not None

    def rerank_with_metadata(
        self,
        query: str,
        items: List[Any],
        content_getter: Callable[[Any], str],
        top_k: int = 5,
    ) -> List[Tuple[Any, float]]:
        if not items:
            return []
        if not SENTENCE_TRANSFORMERS_AVAILABLE:
            return [(item, 0.5) for item in items[:top_k]]

        self._load_model()
        if self.model is None:
            return [(item, 0.5) for item in items[:top_k]]

        pairs = [[query, content_getter(item)] for item in items]
        try:
            scores = self.model.predict(
                pairs,
                batch_size=settings.RERANKER_BATCH_SIZE,
                show_progress_bar=False,
            )
        except Exception as exc:
            logger.warning("Reranker inference failed; using original order: %s", exc)
            return [(item, 0.5) for item in items[:top_k]]

        ranked = [
            (item, self._normalize(float(scores[index])))
            for index, item in enumerate(items)
        ]
        ranked.sort(key=lambda entry: entry[1], reverse=True)
        return ranked[:top_k]

    @property
    def is_available(self) -> bool:
        return (
            settings.ENABLE_RERANKING
            and SENTENCE_TRANSFORMERS_AVAILABLE
            and self.model is not None
            and self._load_error is None
        )


_reranker_service: Optional[RerankerService] = None


def get_reranker_service() -> RerankerService:
    global _reranker_service
    if _reranker_service is None:
        _reranker_service = RerankerService()
    return _reranker_service


reranker_service = get_reranker_service()
