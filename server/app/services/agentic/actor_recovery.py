"""Owner-resumed actor checkpoints; opaque side effects are never automatically replayed."""
import hashlib
import json
import math
from dataclasses import asdict
from datetime import timedelta
from uuid import UUID, uuid4

from fastapi.encoders import jsonable_encoder
from sqlalchemy import select

from app.db.models import AgentRun, AgentTeamTask, AgentTeamTaskAttempt, Conversation, Message, MessageRole, WorkspaceUser
from app.services.agentic.action_journal import uncertain_actions
from app.services.agentic.contracts import RunBudget

VERSION = "actor-recovery:v1"


async def checkpoint(actor):
    from app.services.agentic.actor_wait import capture, digest, now
    runtime = actor.runtime.root_runtime
    lead = next((item for item in runtime.active_actors if not item.ancestors), None)
    if lead is None:
        return
    value = capture(lead, active=True)
    if value is None:
        return
    # Preserve each recipient's own bounded history, never put it in public results.
    for worker in runtime.active_actors:
        if worker.ancestors:
            value["worker_contexts"][str(worker.agent.agent_id)] = [worker.history[-16:], sorted(worker.visible_evidence)]
    value["inflight_generations"] = [item.inflight_generation for item in runtime.active_actors
        if getattr(item, "inflight_generation", None) and not item.runtime.team_worker]
    value["worker_leases"] = [{"actor_run_id": str(item.run_id), "budget": item.runtime.budget.model_dump(mode="json"),
        "usage": asdict(item.runtime.tracker.usage), "inflight": getattr(item, "inflight_generation", None)}
        for item in runtime.active_actors if item.runtime.team_worker]
    value["interrupted_time_reserve"] = max([0, *[max(
        (getattr(item, "inflight_generation", None) or {}).get("timeout_seconds", 0),
        getattr(item, "inflight_tool_seconds", 0)) for item in runtime.active_actors]])
    from app.services.agentic.actor_wait import MAX_CHECKPOINT_BYTES
    if len(json.dumps(jsonable_encoder(value), allow_nan=False).encode()) > MAX_CHECKPOINT_BYTES:
        return
    # The caller's session owns the transaction; root first matches Stop/publication.
    from app.services.agentic.dispatch import ensure_dispatch_valid
    await ensure_dispatch_valid(actor.context, actor.runtime.session, lock=True)
    root = await actor.runtime.repository._locked_run(runtime.context.run_id)
    root.state_json = {**root.state_json, "actor_recovery_checkpoint": {
        "version": VERSION, "saved_at": now().isoformat(), "checkpoint": value, "hash": digest(value)}}
    await actor.runtime.session.commit()


async def suspend(session, root):
    """Park only a current branch with a verified checkpoint. No model/tool calls here."""
    from app.services.agentic.actor_wait import ENGINE_HASH, MAX_CHECKPOINT_BYTES, TTL_SECONDS, VERSION as WAIT_VERSION, digest, now, public_wait
    from app.services.agentic.persistence import AgentRunRepository
    from app.services.agentic.team_task_store import TeamTaskRepository
    saved = (root.state_json or {}).get("actor_recovery_checkpoint") or {}
    cp = saved.get("checkpoint")
    if (root.status != "running" or saved.get("version") != VERSION or not isinstance(cp, dict)
            or cp.get("engine_hash") != ENGINE_HASH or saved.get("hash") != digest(cp)
            or len(json.dumps(cp).encode()) > MAX_CHECKPOINT_BYTES
            or (root.state_json or {}).get("actor_generation", 0) >= 3):
        return False
    member = await session.scalar(select(WorkspaceUser.user_id).where(WorkspaceUser.workspace_id == root.workspace_id,
        WorkspaceUser.user_id == root.user_id).with_for_update())
    room = await session.scalar(select(Conversation).where(Conversation.id == root.conversation_id,
        Conversation.workspace_id == root.workspace_id, Conversation.created_by == root.user_id,
        Conversation.deleted_at.is_(None)).with_for_update())
    latest = await session.scalar(select(Message).where(Message.conversation_id == root.conversation_id)
        .order_by(Message.created_at.desc(), Message.id.desc()).limit(1).with_for_update())
    anchor = cp["context"].get("actor_reply_message_id") or cp["context"].get("request_message_id")
    if room is None or member is None or latest is None or str(latest.id) != str(anchor):
        return False
    budget = RunBudget.model_validate(root.budget_json)
    from datetime import datetime
    elapsed = max(0, (now() - datetime.fromisoformat(saved["saved_at"])).total_seconds())
    cp = json.loads(json.dumps(cp))
    # Offline downtime is not execution. Charge the entire bounded operation
    # window when its actual finish is unknown; never grant a new full budget.
    cp["active_seconds"] += min(elapsed, cp.get("interrupted_time_reserve", budget.timeout_seconds))
    from app.services.agentic.team_budget import LEASE_DIMENSIONS
    from app.services.agentic.budget import BudgetUsage
    for lease in cp.get("worker_leases", []):
        charged = dict(lease["usage"])
        if lease.get("inflight"):
            charged["output_tokens"] += lease["inflight"]["output_limit"]
            charged["cost_usd"] += lease["inflight"]["cost_limit"]
            charged["estimated_usage_calls"] += 1
        for key in asdict(BudgetUsage()):
            reserved = lease["budget"]["max_" + key] if key in LEASE_DIMENSIONS else 0
            cp["usage"][key] += charged[key] - reserved
    for call in cp.get("inflight_generations", []):
        # Input was reserved before dispatch. Unknown output/cost stays conservatively charged.
        cp["usage"]["output_tokens"] += call["output_limit"]
        cp["usage"]["cost_usd"] += call["cost_limit"]
        cp["usage"]["estimated_usage_calls"] += 1
    if (any(type(value) not in {int, float} or not math.isfinite(value) or value < -1e-9 for value in cp["usage"].values())
            or not math.isfinite(cp["active_seconds"]) or not 0 <= cp["active_seconds"] < budget.timeout_seconds
            or any(cp["usage"][key] >= getattr(budget, "max_" + key)
            for key in ("steps", "tool_calls", "input_tokens", "output_tokens", "cost_usd"))):
        return False
    cp["usage"]["cost_usd"] = max(0, cp["usage"]["cost_usd"])
    children = list(await session.scalars(select(AgentRun).where(AgentRun.state_json["parent_run_id"].astext == str(root.id),
        AgentRun.user_id == root.user_id, AgentRun.workspace_id == root.workspace_id).order_by(AgentRun.id).with_for_update()))
    lead = next((row for row in children if str(row.id) == cp["actor_run_id"]), None)
    if lead is None:
        return False
    repository = AgentRunRepository(session)
    for child in children:
        if child.status == "running":
            await repository._close_running_steps(child.id, status="failed", error_code="AGENT_PROCESS_INTERRUPTED")
            child.status = "waiting_human" if child.id == lead.id else "failed"
            child.error_code = None if child.id == lead.id else "AGENT_PROCESS_INTERRUPTED"
            child.state_json = {**child.state_json, "status": child.status}
    lead.status, lead.completed_at = "waiting_human", None
    lead.error_code = None
    lead.state_json = {**lead.state_json, "status": "waiting_human"}
    await repository._close_running_steps(root.id, status="failed", error_code="AGENT_PROCESS_INTERRUPTED")
    await TeamTaskRepository(session).close_root(root, "deferred", "AGENT_PROCESS_INTERRUPTED")
    cp["transcript"] = (root.state_json or {}).get("collaboration", cp["transcript"])
    completed_actors = {str(row.id) for row in children if row.status == "completed"} | {str(lead.id)}
    cp["study_requests"] = [row for row in (root.state_json or {}).get("study_requests", cp.get("study_requests", []))
        if row["actor_run_id"] in completed_actors]
    root.state_json = {**root.state_json, "study_requests": cp["study_requests"]}
    tasks = list(await session.scalars(select(AgentTeamTask).where(AgentTeamTask.root_run_id == root.id).order_by(AgentTeamTask.id)))
    cp["tasks"] = [{"id": str(row.id), "key": row.task_key, "title": row.title, "task": row.goal,
        "expected_output": row.expected_output, "requested_owner": str(row.requested_assignee_id) if row.requested_assignee_id else None,
        "owner": str(row.assignee_id) if row.assignee_id else None, "depends_on": [str(key) for key in row.depends_on],
        "requester_id": str(row.requester_id), "state": row.status, "reason": row.reason,
        "result": {"success": row.status == "completed", "task_id": str(row.id)}}
        for row in tasks]
    for row in cp["transcript"]:
        if row.get("kind") == "response" and row.get("recipient_id") == cp["actor_context"]["agent_snapshot"]["agent_id"]:
            for citation in row.get("citations", []):
                index = citation.get("display_index")
                if (type(index) is int and 1 <= index <= len(cp["evidence"])
                        and cp["evidence"][index - 1]["id"] == citation.get("evidence_id")
                        and index not in cp["visible_evidence"]):
                    cp["visible_evidence"].append(index)
    cp["pending_action"] = None
    cp["context"]["actor_resume_token"] = None
    cp["actor_context"]["actor_resume_token"] = None
    cp["context"]["actor_reply_message_id"] = None
    cp["actor_context"]["actor_reply_message_id"] = None
    cp["child_runs"] = [str(row.id) for row in children]
    unknown = uncertain_actions(root)
    question = Message(id=uuid4(), conversation_id=root.conversation_id, created_by=root.user_id,
        role=MessageRole.ASSISTANT, policy_mode="hybrid", content="Tiến trình đã gián đoạn. Bạn có thể tiếp tục từ trạng thái đã lưu; tác vụ có kết quả chưa xác định sẽ không tự chạy lại.")
    session.add(question)
    await session.flush()
    record = {"version": WAIT_VERSION, "id": str(uuid4()), "kind": "recovery", "revision": cp["context"]["actor_generation"] + 1,
        "status": "pending", "actor_id": cp["actor_context"]["agent_snapshot"]["agent_id"], "actor_run_id": cp["actor_run_id"],
        "question_message_id": str(question.id), "question_hash": hashlib.sha256(question.content.encode()).hexdigest(),
        "expires_at": (now() + timedelta(seconds=TTL_SECONDS)).isoformat(), "checkpoint": cp, "checkpoint_hash": digest(cp),
        "recovery": {"version": VERSION, "automatic_replay": False, "unknown_actions": unknown}}
    root.status, root.completed_at, root.response_message_id = "waiting_human", None, question.id
    root.error_code = None
    root.recovery_lease_owner = root.recovery_lease_token = root.recovery_lease_expires_at = root.recovery_heartbeat_at = None
    root.state_version += 1
    root.state_json = {**root.state_json, "status": "waiting_human", "actor_wait": record, "actor_wait_candidate": None,
        "actor_recovery_checkpoint": None, "waiting_for_input": True, "active_deadline": None}
    from app.schemas.run_contract import message_run_contract
    metadata = {"actor_wait": public_wait(root), "agent_run_id": str(root.id), "agent_status": "waiting_human", "system_notice": VERSION,
        "responding_agent": cp["actor_context"]["agent_snapshot"] and {"id": record["actor_id"],
            "name": cp["actor_context"]["agent_snapshot"]["name"]}}
    if cp["context"].get("group_snapshot"):
        metadata["group_revision"] = cp["context"]["group_snapshot"]["revision"]
    metadata["run_contract"] = message_run_contract(question.id, metadata).model_dump(mode="json")
    question.message_metadata = metadata
    _, outbox = repository._new_event(root, "completed", {"status": "waiting_human", "actor_wait": public_wait(root)})
    session.add(outbox)
    return True


async def resume_tasks(runtime, root, actor):
    """Resume unfinished read work as a new fenced attempt; never rerun completed tasks or side effects."""
    scheduler = runtime.team_scheduler
    db_tasks = list(await runtime.session.scalars(select(AgentTeamTask).where(AgentTeamTask.root_run_id == root.id)
        .order_by(AgentTeamTask.id).with_for_update().execution_options(populate_existing=True)))
    actions = (root.state_json or {}).get("action_journal") or {}
    board = dict((root.state_json or {}).get("team_tasks") or {})
    for stored in db_tasks:
        task = scheduler.tasks.get(str(stored.id))
        if task is None:
            # Only tasks present in the frozen plan are eligible for continuation.
            continue
        if stored.status == "completed":
            task.state = "completed"
            continue
        attempts = list(await runtime.session.scalars(select(AgentTeamTaskAttempt).where(AgentTeamTaskAttempt.task_id == stored.id)))
        had_effect = any(row.get("actor_run_id") in {str(item.actor_run_id) for item in attempts} for row in actions.values())
        if stored.status == "deferred" and stored.reason == "AGENT_PROCESS_INTERRUPTED" and not had_effect:
            stored.status = stored.phase = task.state = "queued"
            stored.completed_at, stored.reason, task.reason = None, None, None
            stored.revision += 1
            task.owner = None
            if str(stored.id) in board:
                old = board[str(stored.id)]
                board[str(stored.id)] = {**old, "state": "queued", "actor_run_id": None, "assignee_id": None,
                    "public": {**old.get("public", {}), "state": "queued", "reason": None}}
        else:
            task.state, task.reason = stored.status, stored.reason
    root.state_json = {**root.state_json, "team_tasks": board}
    await runtime.session.commit()
    # The restored lead must be registered before dispatch so its budget and
    # recovery checkpoint include every new worker lease.
    scheduler.dispatch_event.set()
