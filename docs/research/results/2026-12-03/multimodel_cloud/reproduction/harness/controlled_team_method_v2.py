"""Format-only M05 v2 wrapper. Frozen v1 code, prompts and guards are unchanged."""
from __future__ import annotations

import controlled_team_method_v1 as v1


METHOD = v1.METHOD
VERSION = "m05-readonly-magentic-style:v2"
FORMAT_POLICY = {
    "change": "whole lowercase json fence only, then original strict v1 parser",
    "opening": "```json\n", "closing": "\n```",
    "outer_whitespace": "JSON whitespace only",
    "scope": "planner, specialist, feedback and synthesis JSON envelopes",
    "semantic_repair": False, "prompt_changes": False, "retries": 0,
    "global_parser_patch": False,
}


def unwrap_json_fence(raw):
    """Remove exactly one whole envelope; malformed/interior content is untouched."""
    if not isinstance(raw, str) or len(raw.encode("utf-8")) > 16384:
        return raw
    stripped = raw.strip(" \t\r\n")
    if stripped.startswith("```json\n") and stripped.endswith("\n```"):
        return stripped[8:-4]
    return raw


def method_declaration(variant: str = METHOD) -> dict:
    declaration = v1.method_declaration(variant)
    parent_sha = declaration.pop("declaration_sha256")
    declaration.update(schema=VERSION, parent_schema=v1.VERSION,
                       parent_declaration_sha256=parent_sha,
                       format_policy=dict(FORMAT_POLICY))
    declaration["declaration_sha256"] = v1.qa.digest(declaration)
    return declaration


async def run(question, evidence, transport_call, plan=None, limits=None, *,
              budget_state=None, input_estimator=v1.estimate_input_tokens) -> dict:
    """Same M05 interface, one-to-one calls; no parser mutation across awaits.

    Only a whole response envelope is removed. Frozen v1 then executes its
    original strict JSON/schema/scope checks. Transport exceptions propagate
    unchanged; no repair of fields, prompts, budgets or semantic content.
    """
    if budget_state is None:
        owner = getattr(transport_call, "__self__", None)
        names = ("input_tokens", "output_tokens", "producer_calls", "started")
        if owner is not None and all(hasattr(owner, key) for key in names):
            budget_state = lambda: {key: getattr(owner, key) for key in names}

    async def formatted_transport(messages, max_tokens=1536):
        return unwrap_json_fence(await transport_call(messages, max_tokens=max_tokens))

    result = await v1.run(question, evidence, formatted_transport, plan=plan,
                          limits=limits, budget_state=budget_state,
                          input_estimator=input_estimator)
    result["metadata"].update(version=VERSION, parent_version=v1.VERSION,
                              format_policy=dict(FORMAT_POLICY))
    return result
