"""Lazy Celery task exports.

Workers import only the module for the queue they consume. Legacy callers can
still import task objects from this package without registering every task and
loading every OCR/ML dependency in the process.
"""

from importlib import import_module
from typing import Any


_EXPORTS = {
    "process_ocr": ("app.queue.tasks.ocr", "process_ocr"),
    "process_index": ("app.queue.tasks.index", "process_index"),
    "process_enrichment": ("app.queue.tasks.enrichment", "process_enrichment"),
    "delete_document_graph": (
        "app.queue.tasks.enrichment",
        "delete_document_graph",
    ),
    "extract_memori_facts_task": (
        "app.queue.tasks.memori_tasks",
        "extract_memori_facts_task",
    ),
    "enrich_memori_facts_task": (
        "app.queue.tasks.memori_tasks",
        "enrich_memori_facts_task",
    ),
    "invalidate_memori_cache_task": (
        "app.queue.tasks.memori_tasks",
        "invalidate_memori_cache_task",
    ),
    "create_rolling_summary_task": (
        "app.queue.tasks.memori_tasks",
        "create_rolling_summary_task",
    ),
    "auto_title_conversation_task": (
        "app.queue.tasks.memori_tasks",
        "auto_title_conversation_task",
    ),
    "process_study_transformation": (
        "app.queue.tasks.study",
        "process_study_transformation",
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
