"""Lazy public exports for service domains.

Importing a focused module such as ``app.services.study.study_quality_service``
must not initialize every RAG, ML, OAuth, and infrastructure dependency. The
root package keeps its legacy public API through PEP 562 lazy attributes.
"""

from importlib import import_module
from typing import Any


_EXPORTS: dict[str, tuple[str, str]] = {
    "RAGService": ("app.services.core", "RAGService"),
    "RetrieverService": ("app.services.core", "RetrieverService"),
    "EmbeddingService": ("app.services.core", "EmbeddingService"),
    "RerankerService": ("app.services.core", "RerankerService"),
    "ContextBudgetManager": ("app.services.core", "ContextBudgetManager"),
    "ChatService": ("app.services.conversation", "ChatService"),
    "MemoryManager": ("app.services.conversation", "MemoryManager"),
    "IntentDetector": ("app.services.conversation", "IntentDetector"),
    "IntentCache": ("app.services.conversation", "IntentCache"),
    "DocumentService": ("app.services.documents", "DocumentService"),
    "ChunkingService": ("app.services.documents", "ChunkingService"),
    "CategoryService": ("app.services.documents", "CategoryService"),
    "SearchCache": ("app.services.search", "SearchCache"),
    "TimelineService": ("app.services.search", "TimelineService"),
    "RAGCache": ("app.services.search", "RAGCache"),
    "PromptBuilder": ("app.services.generation", "PromptBuilder"),
    "ResponseFormatter": ("app.services.generation", "ResponseFormatter"),
    "ImageGenerationService": ("app.services.generation", "ImageGenerationService"),
    "PolicyService": ("app.services.quality", "PolicyService"),
    "GroundingVerifier": ("app.services.quality", "GroundingVerifier"),
    "GuardrailsService": ("app.services.quality", "GuardrailsService"),
    "EvaluationService": ("app.services.quality", "EvaluationService"),
    "AuthService": ("app.services.auth", "AuthService"),
    "APIKeyManager": ("app.services.auth", "APIKeyManager"),
    "OAuthCallbackServer": ("app.services.auth", "OAuthCallbackServer"),
    "CloudCodeProviderManager": ("app.services.infrastructure", "CloudCodeProviderManager"),
    "PhoenixTracer": ("app.services.infrastructure", "PhoenixTracer"),
    "HealthMonitor": ("app.services.infrastructure", "HealthMonitor"),
    "LoggingService": ("app.services.infrastructure", "LoggingService"),
    "PipelineConfigLoader": ("app.services.infrastructure", "PipelineConfigLoader"),
    "HybridRetriever": ("app.services.tools", "HybridRetriever"),
    "FunctionCallingService": ("app.services.tools", "FunctionCallingService"),
    "FunctionRegistry": ("app.services.tools", "FunctionRegistry"),
    "ToolsServiceV2": ("app.services.tools", "ToolsServiceV2"),
    "AnalyticsService": ("app.services.analytics", "AnalyticsService"),
    "JobService": ("app.services.analytics", "JobService"),
    "WorkspaceService": ("app.services.analytics", "WorkspaceService"),
    "MemoriManager": ("app.services.memori", "MemoriManager"),
    "MemoriRecall": ("app.services.memori", "MemoriRecall"),
    "MemoriConfig": ("app.services.memori", "MemoriConfig"),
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
