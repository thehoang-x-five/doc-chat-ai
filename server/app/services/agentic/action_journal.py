"""Durable, fail-closed claims for existing actor side effects, not new grants."""
import hashlib
import json

from app.services.agentic.contracts import ToolResult
from app.services.agentic.dispatch import ensure_dispatch_valid

VERSION = "actor-action-journal:v1"
MAX_RECEIPTS = 64
MAX_RESULT_BYTES = 65536


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


async def begin(actor, action, definition, key):
    if definition.risk == "read_only":
        return None
    runtime = actor.runtime
    await ensure_dispatch_valid(actor.context, runtime.session, lock=True)
    root = await runtime.repository._locked_run(runtime.context.run_id)
    records = dict((root.state_json or {}).get("action_journal") or {})
    binding = {"version": VERSION, "actor_run_id": str(actor.run_id), "actor_id": str(actor.agent.agent_id),
        "tool": action.tool, "arguments_hash": fingerprint(action.arguments), "risk": definition.risk}
    existing = records.get(key)
    if existing:
        if any(existing.get(name) != value for name, value in binding.items()):
            return ToolResult(success=False, error_code="AGENT_ACTION_BINDING_CHANGED")
        if existing.get("status") == "completed":
            return ToolResult.model_validate(existing["result"])
        return ToolResult(success=False, error_code="AGENT_ACTION_OUTCOME_UNKNOWN", retryable=False)
    if any(row.get("tool") == action.tool and row.get("status") in {"started", "uncertain"} for row in records.values()):
        return ToolResult(success=False, error_code="AGENT_ACTION_OUTCOME_UNKNOWN", retryable=False)
    if len(records) >= MAX_RECEIPTS:
        return ToolResult(success=False, error_code="AGENT_ACTION_JOURNAL_CAPACITY")
    records[key] = {**binding, "status": "started"}
    root.state_json = {**root.state_json, "action_journal": records}
    await runtime.session.commit()
    return None


async def finish(actor, key, result):
    runtime = actor.runtime
    await ensure_dispatch_valid(actor.context, runtime.session, lock=True)
    root = await runtime.repository._locked_run(runtime.context.run_id)
    records = dict((root.state_json or {}).get("action_journal") or {})
    record = records.get(key)
    if not record or record.get("actor_run_id") != str(actor.run_id) or record.get("status") != "started":
        raise ValueError("AGENT_ACTION_BINDING_CHANGED")
    value = result.model_dump(mode="json")
    if len(json.dumps(value).encode()) > MAX_RESULT_BYTES:
        record = {**record, "status": "uncertain", "error_code": "AGENT_ACTION_RECEIPT_LIMIT"}
    elif not result.success and result.error_code in {"TOOL_TIMEOUT", "TOOL_FAILED", "TOOL_OUTPUT_INVALID"}:
        record = {**record, "status": "uncertain", "error_code": "AGENT_ACTION_OUTCOME_UNKNOWN"}
    else:
        record = {**record, "status": "completed", "result": value}
    root.state_json = {**root.state_json, "action_journal": {**records, key: record}}
    await runtime.session.commit()


def uncertain_actions(run):
    return [{"actor_id": row["actor_id"], "tool": row["tool"], "risk": row["risk"],
        "outcome": "unknown", "automatic_retry": False} for row in
        ((run.state_json or {}).get("action_journal") or {}).values()
        if row.get("status") in {"started", "uncertain"}]
