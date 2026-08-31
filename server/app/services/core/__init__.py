"""Lazy public exports for core RAG services.

Core services include heavyweight ML dependencies. Keep their legacy package
API without initializing embeddings, rerankers, or RAG graphs on every focused
submodule import.
"""

from importlib import import_module
from typing import Any


_EXPORTS: dict[str, tuple[str, str]] = {
    "BaseService": ("app.services.core.base_service", "BaseService"),
    "BaseLLMService": ("app.services.core.base_service", "BaseLLMService"),
    "BaseCacheService": ("app.services.core.base_service", "BaseCacheService"),
    "BaseAsyncService": ("app.services.core.base_service", "BaseAsyncService"),
    "ServiceRegistry": ("app.services.core.service_registry", "ServiceRegistry"),
    "RAGService": ("app.services.core.rag", "RAGService"),
    "RetrieverService": ("app.services.core.retriever_service", "RetrieverService"),
    "EmbeddingService": ("app.services.core.embedding_service", "EmbeddingService"),
    "RerankerService": ("app.services.core.reranker_service", "RerankerService"),
    "ContextBudgetManager": ("app.services.core.context_budget", "ContextBudgetManager"),
}

__all__ = list(_EXPORTS)


def __getattr__(name: str) -> Any:
    target = _EXPORTS.get(name)
    if target is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module_name, attribute_name = target
    value = getattr(import_module(module_name), attribute_name)
    globals()[name] = value
    return value


def __dir__() -> list[str]:
    return sorted({*globals(), *__all__})
