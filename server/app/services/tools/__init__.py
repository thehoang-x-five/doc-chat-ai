"""Lazy public exports for chat tools.

Routing a lightweight command must not import the full retrieval and study
execution stacks before the request has selected a tool.
"""

from importlib import import_module
from typing import Any


_EXPORTS: dict[str, tuple[str, str]] = {
    "HybridRetriever": (
        "app.services.search.hybrid_retriever_service",
        "HybridRetriever",
    ),
    "FunctionCallingService": (
        "app.services.tools.function_calling_service",
        "FunctionCallingService",
    ),
    "FunctionRegistry": (
        "app.services.tools.function_registry",
        "FunctionRegistry",
    ),
    "ToolsServiceV2": (
        "app.services.tools.tools_service_v2",
        "ToolsServiceV2",
    ),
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
