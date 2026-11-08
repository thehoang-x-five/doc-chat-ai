"""Direct ToolRegistry negative controls; labelled handlers, no provider or DB."""
from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path
from uuid import uuid4

from app.services.agentic.contracts import ExecutionContext, ToolResult
from app.services.agentic.tool_registry import ToolDefinition, ToolRegistry
from evaluation.runner import _source_fingerprint


async def run(output):
    root = Path(output)
    root.mkdir(parents=True, exist_ok=False)
    before = _source_fingerprint()
    checks = []
    context = ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), chat_mode="hybrid")

    def check(name, okay, **facts):
        checks.append({"name": name, "passed": bool(okay), **facts})
        print(name, bool(okay), flush=True)

    def registry(handler, input_schema=None, output_schema=None):
        tools = ToolRegistry()
        tools.register(ToolDefinition(name="labelled_contract", version="v1", risk="read_only", timeout_seconds=1,
            input_schema=input_schema or {"type": "object"}, output_schema=output_schema or {"type": "object"}, handler=handler))
        return tools

    async def invoke(tools, ctx=context, data=None):
        return await tools.execute("labelled_contract:v1", context=ctx, step_key="owned_step", tool_input=data or {})

    calls = 0

    async def handler(ctx, data):
        nonlocal calls
        calls += 1
        await asyncio.sleep(.025)
        return ToolResult(success=True, data={"owner": str(ctx.user_id)})

    tools = registry(handler, {"type": "object", "required": ["query"], "properties": {"query": {"type": "string"}}})
    invalid, _ = await invoke(tools)
    check("input_schema_rejects_before_handler", not invalid.success and calls == 0, handler_calls=calls)
    tools = registry(handler, output_schema={"type": "object", "required": ["answer"]})
    invalid, _ = await invoke(tools)
    check("output_schema_rejects_invalid_success", not invalid.success)
    calls = 0
    tools = registry(handler)
    values = await asyncio.gather(*(invoke(tools) for _ in range(8)))
    check("eight_identical_calls_have_one_handler", calls == 1 and len({key for _, key in values}) == 1, handler_calls=calls)
    foreign = context.model_copy(update={"user_id": uuid4(), "workspace_id": uuid4()})
    own, own_key = await invoke(tools)
    other, other_key = await invoke(tools, foreign)
    check("cache_key_is_principal_and_workspace_scoped", own_key != other_key and other.data["owner"] == str(foreign.user_id))
    own.data["owner"] = "labelled caller mutation"
    reread, _ = await invoke(tools)
    check("caller_mutation_does_not_change_cached_output", reread.data["owner"] == str(context.user_id))
    attempts = 0

    async def transient(ctx, data):
        nonlocal attempts
        attempts += 1
        return ToolResult(success=attempts > 1, retryable=attempts == 1, data={})

    tools = registry(transient)
    first, key = await invoke(tools)
    second, _ = await invoke(tools)
    check("retryable_failure_does_not_poison_success_cache", not first.success and second.success and attempts == 2)

    async def failed(ctx, data):
        raise RuntimeError("labelled-secret-that-must-not-appear-in-trace")

    result, _ = await invoke(registry(failed))
    check("handler_exception_does_not_expose_private_payload", not result.success and
          "labelled-secret" not in result.error_message)
    result = {"checks": checks, "passed": all(c["passed"] for c in checks),
              "source_before": before, "source_after": _source_fingerprint(),
              "scope": "Actual registry with labelled handlers. Not distributed worker ownership, live tool ACL or all Agent acceptance."}
    (root / "probe.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result["passed"] and before == result["source_after"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args().output_dir)) else 1)
