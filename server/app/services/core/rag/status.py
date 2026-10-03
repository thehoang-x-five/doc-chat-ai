"""Shared validation helpers for persisted Graph RAG processing state."""

from __future__ import annotations

from typing import Any, Mapping


def graph_processing_error(
    rag_status: Mapping[str, Any] | None,
    *,
    document_id: str | None = None,
) -> str | None:
    """Return a useful error unless LightRAG completed the whole document."""
    status = dict(rag_status or {})
    raw_status = status.get("raw_status")
    if not isinstance(raw_status, Mapping):
        raw_status = {}

    status_obj = status.get("status") or raw_status.get("status") or ""
    status_value = (
        str(status_obj.value) if hasattr(status_obj, "value") else str(status_obj)
    ).lower()
    exists = bool(status.get("exists"))
    fully_processed = bool(status.get("fully_processed"))

    # Graph evidence is ready once the LightRAG text pipeline is processed.
    # ``fully_processed`` additionally tracks RAGAnything multimodal work and
    # can remain false when LightRAG resumes a previously failed text document.
    if exists and status_value == "processed":
        return None

    error = (
        status.get("error")
        or raw_status.get("error_msg")
        or raw_status.get("error")
        or ""
    )
    prefix = f"Graph RAG document {document_id} " if document_id else "Graph RAG document "
    details = (
        f"did not complete (status={status_value or 'missing'}, "
        f"exists={exists}, fully_processed={fully_processed})"
    )
    if error:
        details += f": {str(error)[:500]}"
    return prefix + details


def has_completed_workspace_graph(
    structured: Mapping[str, Any] | None,
    workspace_id: str,
) -> bool:
    """Check that a structured artifact has a successful workspace Graph marker."""
    data = dict(structured or {})
    if data.get("graph_namespace_version") not in {1, 2}:
        return False
    if data.get("graph_workspace") != workspace_id:
        return False
    if data.get("graph_backend") != "neo4j":
        return False
    return graph_processing_error(
        data.get("raganything_status"),
        document_id=data.get("raganything_doc_id"),
    ) is None
