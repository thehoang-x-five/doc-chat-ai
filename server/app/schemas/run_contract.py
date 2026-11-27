"""Public turn lifecycle; request completion is not task or answer quality."""
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class PublicRunContract(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    schema_version: Literal["public-run:v1"] = "public-run:v1"
    surface: Literal["chat", "agent", "group", "notebook", "study"]
    run_id: UUID | None = None
    message_id: UUID | None = None
    status: Literal["queued", "running", "waiting_human", "completed", "refused", "failed", "cancelled", "unknown"]
    outcome: Literal["pending", "answer", "needs_input", "budget_handoff", "refusal", "failure", "cancelled", "unknown"]
    terminal: bool
    publication: Literal["none", "staged", "committed"]
    continuation: Literal["none", "new_turn", "p3_recovery", "actor_reply", "actor_approval", "actor_recovery"] = "none"
    cancellation: Literal["disconnect", "root_and_children", "unavailable"] = "unavailable"
    error_code: Literal["timeout", "access_denied", "budget_exceeded", "model_unavailable", "execution_failed", "cancelled"] | None = None
    automatic_retry: Literal[False] = False


def public_error_code(code: str | None) -> str | None:
    if not code:
        return None
    if not isinstance(code, str):
        return "execution_failed"
    if code in {"timeout", "access_denied", "budget_exceeded", "model_unavailable", "execution_failed", "cancelled"}:
        return code
    if code in {"CLIENT_CANCELLED", "AGENT_RUN_STOPPED"}:
        return "cancelled"
    if code in {"MODEL_TIMEOUT", "TOOL_TIMEOUT", "MAX_TIMEOUT", "TURN_TIMEOUT", "AGENT_TIMEOUT", "AGENT_ACTOR_WAIT_EXPIRED"}:
        return "timeout"
    if code in {"MAX_INPUT_TOKENS", "MAX_OUTPUT_TOKENS", "MAX_COST", "MAX_STEPS", "MAX_TOOL_CALLS"}:
        return "budget_exceeded"
    if code in {"MODEL_RATE_LIMITED", "RATE_LIMITED", "MODEL_UNAVAILABLE"}:
        return "model_unavailable"
    if code in {"AGENT_TOOL_NOT_GRANTED", "AGENT_EVIDENCE_ACCESS_CHANGED", "SOURCE_UNAVAILABLE",
                "AGENT_ROOT_SCOPE_CHANGED", "AUTH_REQUIRED", "FORBIDDEN"}:
        return "access_denied"
    return "execution_failed"


def make_run_contract(*, surface, status, run_id=None, message_id=None, publication="none",
                      handoff=False, needs_input=False, error_code=None, independent=False,
                      recovery_queued=False, actor_queued=False) -> PublicRunContract:
    known = {"queued", "running", "waiting_human", "completed", "refused", "failed", "cancelled"}
    status = "queued" if recovery_queued or actor_queued else status if isinstance(status, str) and status in known else "unknown"
    terminal = status in {"completed", "refused", "failed", "cancelled"}
    outcome = {"queued": "pending", "running": "pending", "completed": "answer",
               "refused": "refusal", "failed": "failure", "cancelled": "cancelled"}.get(status, "unknown")
    if status == "completed" and handoff:
        outcome = "budget_handoff"
    elif status == "completed" and needs_input:
        outcome = "needs_input"
    if status in {"queued", "running", "unknown"}:
        publication = "none"
    continuation = "new_turn" if terminal and outcome in {"needs_input", "budget_handoff"} else "none"
    if recovery_queued:
        continuation = "p3_recovery"
    if actor_queued:
        continuation = "actor_reply"
    if status == "waiting_human":
        outcome, continuation = "needs_input", "actor_reply"
    return PublicRunContract(surface=surface, run_id=run_id, message_id=message_id,
        status=status, outcome=outcome, terminal=terminal, publication=publication,
        continuation=continuation,
        cancellation="unavailable" if terminal or status == "unknown" else
            "root_and_children" if independent else "disconnect",
        error_code="cancelled" if status == "cancelled" else public_error_code(
            error_code or ("EXECUTION_FAILED" if status == "failed" else None)))


def message_run_contract(message_id, metadata, *, publication="committed") -> PublicRunContract:
    data = metadata if isinstance(metadata, dict) else {}
    quality = data.get("quality") if isinstance(data.get("quality"), dict) else {}
    generation = quality.get("generation") if isinstance(quality.get("generation"), dict) else {}
    status = data.get("agent_status") or ("failed" if data.get("status") == "error" or generation.get("failed")
        else "refused" if data.get("input_blocked") or quality.get("input_blocked") else "completed")
    wait_state = data["actor_wait"].get("status") if isinstance(data.get("actor_wait"), dict) else None
    if wait_state == "pending":
        status = "waiting_human"
    elif wait_state in {"cancelled", "superseded"}:
        status = "cancelled"
    elif wait_state in {"failed", "expired"}:
        status = "failed"
    surface = "group" if data.get("group_revision") is not None else "agent" if data.get("responding_agent") else "chat"
    try:
        run_id = UUID(str(data["agent_run_id"])) if data.get("agent_run_id") else None
    except (ValueError, TypeError, AttributeError):
        run_id = None
    contract = make_run_contract(surface=surface, status=status, message_id=message_id,
        run_id=run_id, publication=publication,
        handoff=bool(data.get("continuation")), needs_input=data.get("waiting_for_input") is True,
        error_code="MAX_TIMEOUT" if wait_state == "expired" else data.get("error_code"), independent=surface in {"agent", "group"})
    if isinstance(data.get("actor_wait"), dict) and data["actor_wait"].get("status") == "answered":
        return contract.model_copy(update={"continuation": "none"})
    if contract.continuation == "actor_reply" and data.get("actor_wait", {}).get("kind") == "approval":
        return contract.model_copy(update={"continuation": "actor_approval"})
    if contract.continuation == "actor_reply" and data.get("actor_wait", {}).get("kind") == "recovery":
        return contract.model_copy(update={"continuation": "actor_recovery"})
    return contract


def stored_run_contract(run) -> PublicRunContract:
    from app.services.agentic.contracts import P3_WORKFLOW_VERSION
    state = run.state_json if isinstance(run.state_json, dict) else {}
    context = state.get("execution_context") if isinstance(state.get("execution_context"), dict) else {}
    surface = "group" if context.get("group_snapshot") else "agent" if context.get("agent_snapshot") else context.get("surface", "chat")
    if surface not in {"chat", "agent", "group", "notebook", "study"}:
        surface = "chat"
    independent = run.workflow_version in {"independent-agents:v2", "independent-agents:v3"}
    contract = make_run_contract(surface=surface, status=run.status, run_id=run.id,
        message_id=run.response_message_id,
        publication="committed" if run.response_message_id else "none", handoff=bool(state.get("continuation")),
        needs_input=state.get("waiting_for_input") is True, error_code=run.error_code,
        independent=independent, recovery_queued=run.status == "resume_queued" and run.workflow_version == P3_WORKFLOW_VERSION,
        actor_queued=independent and run.status == "resume_queued" and
            isinstance(state.get("actor_wait"), dict) and state["actor_wait"].get("version") == "actor-wait:v1" and
            state["actor_wait"].get("status") == "queued")
    if contract.continuation == "actor_reply" and state.get("actor_wait", {}).get("kind") == "approval":
        return contract.model_copy(update={"continuation": "actor_approval"})
    if contract.continuation == "actor_reply" and state.get("actor_wait", {}).get("kind") == "recovery":
        return contract.model_copy(update={"continuation": "actor_recovery"})
    return contract
