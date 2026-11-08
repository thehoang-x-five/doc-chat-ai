"""Narrow source-method probes, explicitly not full framework execution."""

import ast
import asyncio
import hashlib
import json
import logging
import os
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile

ROOT = Path(r"C:\Users\THINKPAD\Documents\GitHub\openagents")
BASE = Path(os.environ.get("REFERENCE_REVIEW_WORK_DIR", str(Path(tempfile.gettempdir()) / "reference-repos-review-20261102")))
sys.path.insert(0, str(ROOT / "sdk/src"))
from openagents.models.tool import AgentTool


async def main():
    observations = []
    source = ROOT / "sdk/src/openagents/sdk/event_gateway.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "EventGateway")
    method = next(n for n in cls.body if isinstance(n, ast.AsyncFunctionDef) and n.name == "process_regular_event")
    namespace = {"logger": logging.getLogger("probe"), "MAX_PROCESSED_EVENT_IDS": 100000}
    exec("from __future__ import annotations\n" + ast.unparse(method), namespace)
    calls = []

    async def fail_once(event):
        calls.append(event.event_id)
        raise RuntimeError("synthetic mod failure")

    target = SimpleNamespace(processed_event_ids=set(), mod_event_processor=SimpleNamespace(process_event=fail_once))
    event = SimpleNamespace(event_id="synthetic-delivery", event_name="review.test")
    try:
        await namespace["process_regular_event"](target, event)
    except RuntimeError:
        pass
    else:
        raise AssertionError("expected synthetic error")
    await namespace["process_regular_event"](target, event)
    assert len(calls) == 1
    observations.append({"name": "legacy_sdk_gateway_marks_before_mod_success_then_skips_same_id", "confirmed": True,
                         "scope": "original extracted method, synthetic processor, not workspace ONM API"})

    tool = AgentTool(name="review", description="synthetic", input_schema={
        "type": "object", "properties": {"count": {"type": "integer"}}, "required": ["count"]},
        func=lambda count: count)
    assert await tool.execute(count="wrong-type") == "wrong-type"
    observations.append({"name": "sdk_agent_tool_checks_required_but_not_integer_type", "confirmed": True})
    try:
        await tool.execute()
    except ValueError:
        observations.append({"name": "sdk_agent_tool_rejects_missing_required", "confirmed": True})
    else:
        raise AssertionError("required validation missing")
    receipt = {"scope": "provider-free synthetic boundary probes", "observations": observations,
               "source_hashes": {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                                 for path in [source, ROOT / "sdk/src/openagents/models/tool.py"]}}
    (BASE / "openagents-boundaries.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
