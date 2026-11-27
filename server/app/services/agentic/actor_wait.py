"""Durable, explicitly answered quiescent actor checkpoints; no action replay."""
from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Literal
from uuid import UUID, uuid4

from fastapi import HTTPException
from fastapi.encoders import jsonable_encoder
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import String, func, select

from app.db.models import AgentRun, Conversation, Message, MessageRole, WorkspaceUser
from app.services.agentic.contracts import Evidence, ExecutionContext, RunBudget
from app.services.agentic.persistence import AgentRunRepository

VERSION = "actor-wait:v1"
MAX_CHECKPOINT_BYTES = 262144
TTL_SECONDS = 86400
ENGINE_HASH = hashlib.sha256(b"".join((Path(__file__).parent / name).read_bytes() for name in (
    "actor_execution.py", "actor_wait.py", "actor_approval.py", "adapters/actor_study.py",
    "team_scheduler.py", "contracts.py", "actor_recovery.py", "action_journal.py",
    "team_reuse.py"))).hexdigest()


def now():
    return datetime.now(timezone.utc)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


class ActorReplyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1, le=3, strict=True)
    idempotency_key: UUID
    content: str = Field(min_length=1, max_length=2000)

    @field_validator("content")
    @classmethod
    def text(cls, value):
        if not value.strip() or "\x00" in value:
            raise ValueError("Reply cannot be empty")
        return value.strip()


class ActorApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    expected_revision: int = Field(ge=1, le=3, strict=True)
    idempotency_key: UUID
    expected_action_hash: str = Field(pattern=r"^[a-f0-9]{64}$")
    decision: Literal["approve", "reject"]


def capture(actor, *, active=False):
    runtime = actor.runtime
    # A quiescent checkpoint has no unfinished peer/tool or staged media work.
    if (actor.ancestors or runtime.context.request_message_id is None or runtime.context.actor_generation >= 3
            or runtime.group and actor.agent.agent_id != runtime.coordinator.agent_id
            or runtime.context.request_source == "edit_reprocess"
            or runtime.context.web_research_id or runtime.context.has_image or runtime.image_generation_mode
            or runtime.generated_images
            or not active and (runtime.study_requests or any(row["kind"] == "file" for row in runtime.transcript)
                or any(item != actor.run_id for item in runtime.open_children)
                or runtime.team_scheduler and any(task.state != "completed" for task in runtime.team_scheduler.tasks.values()))):
        return None
    if not active and runtime.team_scheduler and any(not future.done() for future in runtime.team_scheduler.running.values()):
        return None
    checkpoint = jsonable_encoder({
        "version": VERSION, "engine_hash": ENGINE_HASH, "actor_run_id": actor.run_id,
        "actor_context": actor.context.model_copy(update={"actor_resume_token": None,
            "actor_reply_message_id": actor.context.actor_reply_message_id if active else None}),
        "context": runtime.context.model_copy(update={"actor_resume_token": None,
            "actor_reply_message_id": runtime.context.actor_reply_message_id if active else None}),
        "question": runtime.question, "task": actor.task,
        "pending_action": getattr(actor, "pending_approval", None),
        "actor_files": actor.files, "source_policy": actor.source_policy,
        "study_requests": runtime.study_requests,
        "verification": actor.verification.model_dump(mode="json") if actor.verification else None,
        "action_decisions": getattr(runtime, "action_decisions", {}),
        "goal_question": runtime.goal_question, "history": actor.history,
        "visible_evidence": sorted(actor.visible_evidence), "evidence": runtime.evidence,
        "loaded_skills": list(actor.loaded_skills), "recalled_memory": [asdict(item) for item in actor.recalled_memory],
        "memory_recall_method": actor.memory_recall_method, "repair_attempted": actor.repair_attempted,
        "actor_sequence": actor.sequence, "actor_usage": asdict(actor.usage), "actor_models": actor.models,
        "usage_sources": sorted(actor.usage_sources), "provider": actor.provider, "model": actor.model,
        "usage": asdict(runtime.tracker.usage),
        "active_seconds": time.monotonic() - runtime.tracker.started,
        "models": runtime.models, "counters": runtime.counters, "child_runs": runtime.child_runs,
        "root_sequence": runtime.sequence,
        "legacy_delegation": runtime.legacy_delegation,
        "woken": list(runtime.team_scheduler.woken) if runtime.team_scheduler else [],
        "transcript": runtime.transcript, "prior_public_work": runtime.prior_public_work,
        "conversation_context": runtime.conversation_context, "context_receipt": runtime.context_bundle.receipt(),
        "tasks": [{**runtime.team_scheduler.descriptor(task), "task": task.task,
            "requested_owner": task.requested_owner, "owner": task.owner,
            "requester_id": task.requester.agent.agent_id, "result": task.result}
            for task in runtime.team_scheduler.tasks.values()] if runtime.team_scheduler else [],
        "worker_contexts": {str(key): [history, sorted(evidence)]
            for key, (history, evidence) in runtime.team_scheduler.contexts.items()} if runtime.team_scheduler else {},
    })
    encoded = json.dumps(checkpoint, allow_nan=False).encode()
    if len(encoded) > MAX_CHECKPOINT_BYTES:
        return None
    return checkpoint


def current(run):
    record = (run.state_json or {}).get("actor_wait")
    return record if isinstance(record, dict) and record.get("version") == VERSION else None


def public_wait(run, wait_id=None):
    record = current(run)
    if not record or wait_id is not None and record["id"] != str(wait_id):
        previous = next((row for row in (run.state_json or {}).get("actor_wait_history", [])
            if row["id"] == str(wait_id)), None)
        if previous is None:
            raise HTTPException(404, "Actor wait not found")
        return previous
    state = record["status"]
    if state in {"expired", "superseded"} and run.status in {"failed", "cancelled"}:
        pass
    elif run.status == "cancelled":
        state = "cancelled"
    elif run.status == "failed":
        state = "failed"
    elif state == "pending" and datetime.fromisoformat(record["expires_at"]) <= now():
        state = "expired"
    elif state == "running" and run.status in {"completed", "refused"}:
        state = "answered"
    return {key: value for key, value in {
        "version": VERSION, "id": record["id"], "revision": record["revision"], "status": state,
        "run_id": str(run.id), "actor_id": record["actor_id"], "actor_run_id": record["actor_run_id"],
        "question_message_id": record["question_message_id"], "reply_message_id": record.get("reply_message_id"),
        "result_message_id": str(run.response_message_id) if state == "answered" and run.response_message_id else None,
        "expires_at": record["expires_at"], "automatic_retry": False,
        **({"kind": "approval", "proposed_action": record["proposed_action"], "decision": record.get("decision")}
            if record.get("kind") == "approval" else {}),
        **({"kind": "recovery", "recovery": record["recovery"]} if record.get("kind") == "recovery" else {}),
    }.items()}


async def arm(session, run, message, checkpoint):
    if checkpoint["version"] != VERSION or checkpoint["context"]["actor_generation"] != (run.state_json or {}).get("actor_generation", 0):
        raise ValueError("AGENT_ACTOR_CHECKPOINT_INVALID")
    child = await session.scalar(select(AgentRun).where(AgentRun.id == UUID(checkpoint["actor_run_id"]),
        AgentRun.user_id == run.user_id, AgentRun.workspace_id == run.workspace_id,
        AgentRun.conversation_id == run.conversation_id,
        AgentRun.state_json["parent_run_id"].astext == str(run.id)).with_for_update())
    if child is None or child.status != "completed":
        raise ValueError("AGENT_ACTOR_CHECKPOINT_INVALID")
    await mark_answered(session, run, message.id)
    previous = {**public_wait(run), "status": "answered", "result_message_id": str(message.id)} if current(run) else None
    record = {"version": VERSION, "id": str(uuid4()), "revision": checkpoint["context"]["actor_generation"] + 1,
        "status": "pending", "actor_id": checkpoint["actor_context"]["agent_snapshot"]["agent_id"],
        "actor_run_id": checkpoint["actor_run_id"], "question_message_id": str(message.id),
        "question_hash": hashlib.sha256(message.content.encode()).hexdigest(),
        "expires_at": (now() + timedelta(seconds=TTL_SECONDS)).isoformat(),
        "checkpoint": checkpoint, "checkpoint_hash": digest(checkpoint)}
    if checkpoint.get("pending_action"):
        from app.core.config import settings
        from app.services.agentic.actor_approval import public_action
        record.update(kind="approval", proposed_action=public_action(checkpoint["pending_action"]))
        record["expires_at"] = (now() + timedelta(seconds=settings.AGENTIC_APPROVAL_TTL_SECONDS)).isoformat()
    run.status = child.status = "waiting_human"
    run.response_message_id, run.completed_at, child.completed_at = message.id, None, None
    run.recovery_lease_owner = run.recovery_lease_token = None
    run.recovery_lease_expires_at = run.recovery_heartbeat_at = None
    history = [*(run.state_json or {}).get("actor_wait_history", []), *([previous] if previous else [])][-3:]
    run.state_json = {**(run.state_json or {}), "actor_wait": record, "actor_wait_history": history,
        "actor_wait_candidate": None, "status": "waiting_human", "usage": checkpoint["usage"], "waiting_for_input": True,
        "active_deadline": None}
    child.state_json = {**child.state_json, "status": "waiting_human"}
    run.state_version += 1
    child.state_version += 1
    event, outbox = AgentRunRepository(session)._new_event(run, "completed",
        {"status": "waiting_human", "actor_wait": public_wait(run), "usage": checkpoint["usage"]})
    session.add(outbox)
    await session.flush()
    return event


async def owned_root(session, run_id, user_id, *, lock=False):
    query = select(AgentRun).where(AgentRun.id == run_id, AgentRun.user_id == user_id,
        AgentRun.workflow_version.in_(["independent-agents:v2", "independent-agents:v3"]))
    run = await session.scalar((query.with_for_update() if lock else query).execution_options(populate_existing=True))
    if run is None:
        raise HTTPException(404, "Actor wait not found")
    member = select(WorkspaceUser.user_id).where(WorkspaceUser.workspace_id == run.workspace_id, WorkspaceUser.user_id == user_id)
    room = select(Conversation.id).where(Conversation.id == run.conversation_id,
        Conversation.workspace_id == run.workspace_id, Conversation.created_by == user_id, Conversation.deleted_at.is_(None))
    if not await session.scalar(member.with_for_update() if lock else member) or not await session.scalar(room.with_for_update() if lock else room):
        raise HTTPException(404, "Actor wait not found")
    return run


async def inspect_wait(session, run, wait_id):
    result = public_wait(run, wait_id)
    if result["status"] != "pending":
        return result
    record = current(run)
    question = await session.get(Message, UUID(result["question_message_id"]), populate_existing=True)
    latest = await session.scalar(select(Message.id).where(Message.conversation_id == run.conversation_id)
        .order_by(Message.created_at.desc(), Message.id.desc()).limit(1))
    if (question is None or latest != question.id or hashlib.sha256(question.content.encode()).hexdigest() != record["question_hash"]
            or (record.get("checkpoint") or {}).get("engine_hash") != ENGINE_HASH):
        return {**result, "status": "superseded"}
    return result


async def safe_reply(text, user_id, workspace_id):
    from app.services.quality.guardrails_service import GuardrailsService
    from app.services.conversation.turn_runtime import TurnRuntime
    guard = GuardrailsService()
    try:
        checked = await guard.check_input(text, str(user_id), str(workspace_id))
        actions = {rail["name"]: rail.get("action", "block") for rail in guard.config["input_rails"]}
        if checked.passed is not True or any(actions.get(v.rail_name, "block") == "block" for v in checked.violations):
            raise HTTPException(422, "Reply did not pass safety checks")
        safe, _ = TurnRuntime.safe_output(checked.sanitized_text if checked.sanitized_text is not None else text)
        if not safe.strip():
            raise HTTPException(422, "Reply cannot be stored safely")
        return safe
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503, "Reply safety checks unavailable") from None


async def submit_reply(session, run_id, wait_id, user_id, data):
    return await _submit_response(session, run_id, wait_id, user_id, data)


async def submit_decision(session, run_id, wait_id, user_id, data):
    content = "Approve the proposed action." if data.decision == "approve" else "Reject the proposed action."
    reply = ActorReplyRequest(expected_revision=data.expected_revision, idempotency_key=data.idempotency_key, content=content)
    return await _submit_response(session, run_id, wait_id, user_id, reply, approval=data)


async def _submit_response(session, run_id, wait_id, user_id, data, *, approval=None):
    run = await owned_root(session, run_id, user_id, lock=True)
    record = current(run)
    if not record or record["id"] != str(wait_id):
        raise HTTPException(409, "Actor question changed")
    if (record.get("kind") == "approval") != (approval is not None):
        raise HTTPException(409, "Wrong actor response type")
    if approval and approval.expected_action_hash != record["proposed_action"]["payload_hash"]:
        raise HTTPException(409, "Proposed action changed")
    content_hash = hashlib.sha256(data.content.encode()).hexdigest()
    if record.get("reply_key") == str(data.idempotency_key):
        if record.get("reply_hash") != content_hash or data.expected_revision != record["revision"]:
            raise HTTPException(409, "Reply key conflict")
        return public_wait(run)
    if (record["status"] != "pending" or run.status != "waiting_human"
            or record["revision"] != data.expected_revision or datetime.fromisoformat(record["expires_at"]) <= now()):
        raise HTTPException(409, "Actor question is no longer pending")
    checkpoint = record["checkpoint"]
    if digest(checkpoint) != record["checkpoint_hash"] or checkpoint.get("engine_hash") != ENGINE_HASH:
        raise HTTPException(409, "Actor checkpoint changed")
    question = await session.scalar(select(Message).where(Message.id == UUID(record["question_message_id"])).with_for_update())
    latest = await session.scalar(select(Message.id).where(Message.conversation_id == run.conversation_id)
        .order_by(Message.created_at.desc(), Message.id.desc()).limit(1))
    if (question is None or latest != question.id or hashlib.sha256(question.content.encode()).hexdigest() != record["question_hash"]):
        raise HTTPException(409, "Actor question was edited or superseded")
    actor_context = ExecutionContext.model_validate(checkpoint["actor_context"])
    from app.services.agentic.dispatch import ensure_dispatch_valid
    from app.services.conversation.evidence_access import validate_document_evidence
    await ensure_dispatch_valid(actor_context, session, lock=True, allow_wait=True)
    if approval:
        from app.services.agentic.actor_approval import validate_sources
        try:
            await validate_sources(session, actor_context, checkpoint["pending_action"])
        except ValueError:
            raise HTTPException(409, "Proposed action sources changed") from None
    await validate_document_evidence(session, actor_context, [Evidence.model_validate(row) for row in checkpoint["evidence"]], lock=True)
    safe = await safe_reply(data.content, user_id, run.workspace_id)
    reply = Message(id=uuid4(), conversation_id=run.conversation_id, created_by=user_id,
        role=MessageRole.USER, content=safe, policy_mode="hybrid",
        message_metadata={"actor_reply": {"version": VERSION, "run_id": str(run.id), "wait_id": str(wait_id)}})
    session.add(reply)
    await session.flush()
    generation = (run.state_json or {}).get("actor_generation", 0) + 1
    updated = {**record, "status": "queued", "reply_key": str(data.idempotency_key), "reply_hash": content_hash,
        "reply_message_id": str(reply.id), "reply_content_hash": hashlib.sha256(safe.encode()).hexdigest()}
    if approval:
        updated["decision"] = approval.decision
    run.status, run.response_message_id = "resume_queued", None
    run.state_version += 1
    run.state_json = {**run.state_json, "actor_wait": updated, "actor_generation": generation,
        "status": "resume_queued", "execution_context": {**checkpoint["context"], "actor_generation": generation,
            "actor_reply_message_id": str(reply.id), "actor_resume_token": None}}
    _, outbox = AgentRunRepository(session)._new_event(run, "resume_queued",
        {"actor_wait_id": str(wait_id), "revision": record["revision"], "automatic_retry": False})
    session.add(outbox)
    await session.commit()
    # A durable queued row is the submit-ack; broker failure is retried by reconciler.
    await dispatch_reply(run.id)
    return public_wait(run)


async def dispatch_reply(run_id):
    from app.queue.tasks.agentic import resume_independent_wait
    import asyncio
    try:
        await asyncio.to_thread(resume_independent_wait.apply_async, args=[str(run_id)], queue="agentic", retry=False)
    except Exception:
        return False
    return True


async def claim(session, run_id, owner):
    run = await session.scalar(select(AgentRun).where(AgentRun.id == run_id).with_for_update()
        .execution_options(populate_existing=True))
    record = current(run) if run else None
    if not record or record["status"] != "queued" or run.status != "resume_queued":
        await session.rollback()
        return None
    if datetime.fromisoformat(record["expires_at"]) <= now():
        await AgentRunRepository(session).fail_run(run.id, "AGENT_ACTOR_WAIT_EXPIRED")
        return None
    if digest(record["checkpoint"]) != record["checkpoint_hash"] or record["checkpoint"].get("engine_hash") != ENGINE_HASH:
        await AgentRunRepository(session).fail_run(run.id, "AGENT_ACTOR_CHECKPOINT_INVALID")
        return None
    budget = RunBudget.model_validate(run.budget_json)
    elapsed = record["checkpoint"]["active_seconds"]
    if type(elapsed) not in {int, float} or not math.isfinite(elapsed) or not 0 <= elapsed < budget.timeout_seconds:
        await AgentRunRepository(session).fail_run(run.id, "AGENT_TIMEOUT")
        return None
    remaining = budget.timeout_seconds - elapsed
    token = uuid4()
    run.status, run.completed_at = "running", None
    run.recovery_lease_owner, run.recovery_lease_token = owner, token
    run.recovery_lease_expires_at, run.recovery_heartbeat_at = now() + timedelta(seconds=remaining + 30), now()
    run.state_json = {**run.state_json, "actor_wait": {**record, "status": "running"},
        "status": "running", "active_deadline": (now() + timedelta(seconds=remaining)).isoformat()}
    child = await session.scalar(select(AgentRun).where(AgentRun.id == UUID(record["actor_run_id"])).with_for_update())
    if child is None or child.status != "waiting_human":
        raise ValueError("AGENT_ACTOR_CHECKPOINT_INVALID")
    child.status, child.completed_at = "running", None
    child.state_json = {**child.state_json, "status": "running"}
    _, outbox = AgentRunRepository(session)._new_event(run, "run_resumed", {"actor_wait_id": record["id"]})
    session.add(outbox)
    await session.commit()
    return token


async def restore(runtime, token):
    from app.services.agentic.actor_execution import AgentActor
    from app.services.agentic.budget import BudgetUsage
    from app.services.agentic.team_scheduler import TeamTask
    from app.services.conversation.context_ranking import ContextItem
    root = await runtime.session.get(AgentRun, runtime.context.run_id, populate_existing=True)
    record = current(root)
    if not record or record["status"] != "running" or root.recovery_lease_token != token:
        raise ValueError("AGENT_ACTOR_RESUME_LEASE_LOST")
    checkpoint = record["checkpoint"]
    if digest(checkpoint) != record["checkpoint_hash"] or checkpoint.get("engine_hash") != ENGINE_HASH:
        raise ValueError("AGENT_ACTOR_CHECKPOINT_INVALID")
    reply = await runtime.session.get(Message, UUID(record["reply_message_id"]), populate_existing=True)
    if reply is None or hashlib.sha256(reply.content.encode()).hexdigest() != record["reply_content_hash"]:
        raise ValueError("AGENT_ACTOR_REPLY_SUPERSEDED")
    runtime.context.actor_resume_token = token
    runtime.context.actor_reply_message_id = reply.id
    from app.services.agentic.dispatch import ensure_dispatch_valid
    await ensure_dispatch_valid(runtime.context, runtime.session)
    runtime.evidence = [Evidence.model_validate(row) for row in checkpoint["evidence"]]
    from app.services.conversation.evidence_access import validate_document_evidence
    await validate_document_evidence(runtime.session, runtime.context, runtime.evidence)
    usage = checkpoint["usage"]
    if any(type(value) not in {int, float} or not math.isfinite(value) or value < 0 for value in usage.values()):
        raise ValueError("AGENT_ACTOR_CHECKPOINT_INVALID")
    runtime.tracker.usage = BudgetUsage(**usage)
    runtime.tracker.started -= checkpoint["active_seconds"]
    runtime.tracker.check_deadline()
    runtime.started = runtime.tracker.started
    runtime.goal_question, runtime.conversation_context = checkpoint["goal_question"], checkpoint["conversation_context"]
    runtime.prior_public_work, runtime.transcript = checkpoint["prior_public_work"], checkpoint["transcript"]
    runtime.models, runtime.counters, runtime.child_runs = checkpoint["models"], checkpoint["counters"], checkpoint["child_runs"]
    runtime.sequence = checkpoint.get("root_sequence", 0)
    runtime.legacy_delegation = checkpoint["legacy_delegation"]
    runtime.context_bundle = SimpleNamespace(receipt=lambda: checkpoint["context_receipt"], continuation_goal=None)
    runtime.anchor = await runtime.session.get(Message, runtime.context.request_message_id) if runtime.context.request_message_id else None
    actor = AgentActor(runtime, runtime.leader, checkpoint["task"], (), None)
    actor.run_id = UUID(checkpoint["actor_run_id"])
    actor.context = ExecutionContext.model_validate({**checkpoint["actor_context"],
        "actor_generation": runtime.context.actor_generation, "actor_resume_token": str(token),
        "actor_reply_message_id": str(reply.id)})
    actor.history = [*checkpoint["history"], {"role": "user", "content": reply.content}]
    runtime.action_decisions = checkpoint.get("action_decisions", {})
    runtime.study_requests = checkpoint.get("study_requests", [])
    actor.files, actor.source_policy = checkpoint.get("actor_files", []), checkpoint.get("source_policy")
    if checkpoint.get("verification"):
        from app.services.agentic.contracts import VerificationResult
        actor.verification = VerificationResult.model_validate(checkpoint["verification"])
    if record.get("kind") == "approval":
        if record.get("decision") not in {"approve", "reject"}:
            raise ValueError("AGENT_APPROVAL_PAYLOAD_CHANGED")
        actor.approved_action = (checkpoint["pending_action"], record["decision"])
    actor.visible_evidence = set(checkpoint["visible_evidence"])
    actor.sequence, actor.usage, actor.models = checkpoint["actor_sequence"], BudgetUsage(**checkpoint["actor_usage"]), checkpoint["actor_models"]
    actor.repair_attempted, actor.memory_recall_method = checkpoint["repair_attempted"], checkpoint["memory_recall_method"]
    actor.recalled_memory = tuple(ContextItem(**{**row, "updated_at": datetime.fromisoformat(row["updated_at"])
        if row.get("updated_at") else None}) for row in checkpoint["recalled_memory"])
    actor.loaded_skills = {key: actor.bound_skills()[key] for key in checkpoint["loaded_skills"]}
    actor.usage_sources, actor.provider, actor.model = set(checkpoint["usage_sources"]), checkpoint["provider"], checkpoint["model"]
    runtime.open_children.add(actor.run_id)
    if runtime.team_scheduler:
        scheduler = runtime.team_scheduler
        scheduler.woken = {UUID(value) for value in checkpoint["woken"]}
        for row in checkpoint["tasks"]:
            requester = actor if row["requester_id"] == str(actor.agent.agent_id) else SimpleNamespace(
                agent=runtime.members[UUID(row["requester_id"])], run_id=actor.run_id,
                context=actor.context.model_copy(update={"agent_snapshot": runtime.members[UUID(row["requester_id"])]}))
            task = TeamTask(row["id"], row["key"], row["title"], row["task"], row["expected_output"],
                UUID(row["requested_owner"]) if row["requested_owner"] else None, row["depends_on"], requester,
                state=row["state"], owner=UUID(row["owner"]) if row["owner"] else None, result=row["result"])
            scheduler.tasks[task.id], scheduler.keys[task.key] = task, task.id
        scheduler.contexts = {UUID(key): (history, set(evidence)) for key, (history, evidence) in checkpoint["worker_contexts"].items()}
        if record.get("kind") == "recovery":
            from app.services.agentic.actor_recovery import resume_tasks
            await resume_tasks(runtime, root, actor)
    if record.get("kind") == "recovery":
        actor.history.append({"role": "user", "content": "Continue saved work and committed public results. "
            "Do not repeat an action whose outcome is unknown. No task or provider action has been automatically replayed."})
    await ensure_dispatch_valid(actor.context, runtime.session)
    return actor

async def mark_answered(session, run, result_message_id):
    record = current(run)
    if not record or record["status"] != "running":
        return
    updated = {key: value for key, value in record.items() if key != "checkpoint"}
    updated["status"] = "answered"
    run.state_json = {**run.state_json, "actor_wait": updated, "actor_wait_candidate": None}
    await _sync_question(session, run, record, result_message_id=result_message_id)


async def close_wait(session, run):
    """Discard unusable private state and publish the committed terminal lifecycle."""
    record = current(run)
    if not record or record["status"] not in {"pending", "queued", "running"}:
        return
    state = ("superseded" if run.error_code == "AGENT_ACTOR_WAIT_SUPERSEDED" else
        "expired" if run.error_code == "AGENT_ACTOR_WAIT_EXPIRED" else run.status)
    if state not in {"superseded", "expired", "cancelled", "failed"}:
        return
    updated = {key: value for key, value in record.items() if key != "checkpoint"}
    run.state_json = {**run.state_json, "actor_wait": {**updated, "status": state},
        "actor_wait_candidate": None, "waiting_for_input": False}
    await _sync_question(session, run, record)


async def _sync_question(session, run, record, *, result_message_id=None):
    question = await session.scalar(select(Message).where(Message.id == UUID(record["question_message_id"]),
        Message.conversation_id == run.conversation_id, Message.created_by == run.user_id).with_for_update())
    if question is not None:
        metadata = dict(question.message_metadata or {})
        metadata["actor_wait"] = public_wait(run)
        if result_message_id is not None:
            metadata["actor_wait"]["result_message_id"] = str(result_message_id)
        from app.schemas.run_contract import message_run_contract, public_error_code
        if run.status in {"cancelled", "failed"}:
            metadata["error_code"] = public_error_code(run.error_code)
        metadata["run_contract"] = message_run_contract(question.id, metadata).model_dump(mode="json")
        question.message_metadata = metadata


async def retire_superseded_wait(session, run_id):
    """Root -> room locks serialize retirement with a valid reply or a new turn."""
    repository = AgentRunRepository(session)
    run = await repository._locked_run(run_id)
    record = current(run)
    if not record or record["status"] not in {"pending", "queued"} or run.status not in {"waiting_human", "resume_queued"}:
        await session.rollback()
        return False
    room = await session.scalar(select(Conversation).where(Conversation.id == run.conversation_id,
        Conversation.workspace_id == run.workspace_id, Conversation.created_by == run.user_id).with_for_update())
    if room is None:
        await session.rollback()
        return False
    latest = await session.scalar(select(Message.id).where(Message.conversation_id == run.conversation_id)
        .order_by(Message.created_at.desc(), Message.id.desc()).limit(1))
    anchor = record.get("reply_message_id") or record["question_message_id"]
    if latest is not None and str(latest) == anchor:
        await session.rollback()
        return False
    await repository.cancel_run(run_id, "AGENT_ACTOR_WAIT_SUPERSEDED")
    return True


async def reconcile_waits(session, *, limit=100):
    """Retry only unclaimed delivery, never an already executing provider action."""
    latest = (select(Message.id.cast(String)).where(Message.conversation_id == AgentRun.conversation_id)
        .order_by(Message.created_at.desc(), Message.id.desc()).limit(1).correlate(AgentRun).scalar_subquery())
    superseded = list(await session.scalars(select(AgentRun.id).where(
        AgentRun.workflow_version.in_(["independent-agents:v2", "independent-agents:v3"]),
        AgentRun.status.in_(["waiting_human", "resume_queued"]),
        AgentRun.state_json["actor_wait"]["version"].astext == VERSION,
        AgentRun.state_json["actor_wait"]["status"].astext.in_(["pending", "queued"]),
        latest.is_distinct_from(func.coalesce(AgentRun.state_json["actor_wait"]["reply_message_id"].astext,
            AgentRun.state_json["actor_wait"]["question_message_id"].astext)))
        .order_by(AgentRun.updated_at, AgentRun.id).limit(limit)))
    expired = list(await session.scalars(select(AgentRun.id).where(
        AgentRun.status.in_(["waiting_human", "resume_queued"]),
        AgentRun.state_json["actor_wait"]["expires_at"].astext <= now().isoformat())
        .order_by(AgentRun.updated_at, AgentRun.id).limit(limit)))
    await session.rollback()
    for run_id in superseded:
        await retire_superseded_wait(session, run_id)
    for run_id in expired:
        root = await AgentRunRepository(session)._locked_run(run_id)
        record = current(root)
        if root.status in {"waiting_human", "resume_queued"} and record and datetime.fromisoformat(record["expires_at"]) <= now():
            await AgentRunRepository(session).fail_run(run_id, "AGENT_ACTOR_WAIT_EXPIRED")
        else:
            await session.rollback()
    queued = list(await session.scalars(select(AgentRun.id).where(
        AgentRun.workflow_version.in_(["independent-agents:v2", "independent-agents:v3"]),
        AgentRun.status == "resume_queued",
        AgentRun.state_json["actor_wait"]["version"].astext == VERSION,
        AgentRun.state_json["actor_wait"]["status"].astext == "queued")
        .order_by(AgentRun.updated_at, AgentRun.id).limit(limit)))
    await session.rollback()
    for run_id in queued:
        await dispatch_reply(run_id)
    return len(queued), len(expired)

