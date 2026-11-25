"""Execution ceilings over existing grants; no second permission store."""
from __future__ import annotations

NOTEBOOK_READ_TOOLS = frozenset({"search_lexical_evidence:v2"})
# These exact adapters enforce scoped staging, pending review or explicit consent.
CONTROLLED_SIDE_EFFECTS = {
    "memory_propose:v1": "write", "create_text_file:v1": "write",
    "create_document_file:v1": "write", "create_study_artifact:v1": "write",
    "generate_image:v1": "expensive", "web_research:v1": "external",
}


def tool_policy_error(context, definition):
    """Server-bound surface and actor grants can restrict, never widen, authority."""
    surface = "group" if context.group_snapshot else "agent" if context.agent_snapshot else context.surface
    if surface not in {"chat", "agent", "group", "notebook", "study"}:
        return "TOOL_SURFACE_UNAVAILABLE"
    if surface == "notebook" and (definition.risk != "read_only"
            or definition.versioned_name not in NOTEBOOK_READ_TOOLS):
        return "TOOL_ACTION_NOT_ALLOWED"
    actor = context.agent_snapshot
    if actor is not None and definition.versioned_name not in actor.config.tool_ids:
        return "AGENT_TOOL_NOT_GRANTED"
    # A group member without its own resolved snapshot cannot inherit peer grants.
    if surface == "group" and actor is None:
        return "AGENT_IDENTITY_REQUIRED"
    if definition.risk != "read_only" and CONTROLLED_SIDE_EFFECTS.get(definition.versioned_name) != definition.risk:
        return "TOOL_APPROVAL_REQUIRED"
    return None
