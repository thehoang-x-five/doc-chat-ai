"""Root-locked task claims and atomic public-result receipts; never replays work."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import math
import re
from uuid import UUID, uuid4

from sqlalchemy import String, func, select

from app.db.models import AgentRun, AgentTeamTask, AgentTeamTaskAttempt, WorkflowOutbox

STORE_VERSION = "team-task-store:v1"
ROOT_VERSIONS = frozenset({"independent-agents:v2", "independent-agents:v3"})
OPEN = frozenset({"queued", "running"})
REASONS = frozenset({"AGENT_TEAM_TASK_BUDGET", "AGENT_RECIPIENT_FAILED", "AGENT_PROCESS_INTERRUPTED",
    "CLIENT_CANCELLED", "dependency_not_completed", "shared_budget_limit", "human_input_required",
    "turn_ended", "execution_failed", "lease_expired", "scope_changed"})
PHASES = frozenset({"claimed", "thinking", "tool", "waiting_peer", "completed", "waiting_human", "failed"})


class TeamTaskConflict(ValueError):
    def __init__(self, code="AGENT_TEAM_TASK_CONFLICT"):
        super().__init__(code)


def now():
    return datetime.now(timezone.utc)


def reason_code(value):
    return value if value in REASONS else "execution_failed"


def enabled(root):
    return (root.workflow_version in ROOT_VERSIONS
        and (root.state_json or {}).get("team_task_store") == STORE_VERSION)


def result_status(row):
    """A published processing-limit notice is not a completed task result."""
    if row.get("kind") == "question":
        return "waiting_human", None
    policy = row.get("source_policy") or {}
    if "verification_budget_exhausted" in policy.get("gaps", []):
        return "deferred", "AGENT_TEAM_TASK_BUDGET"
    if policy.get("state") in {"error", "unavailable"}:
        return "failed", "AGENT_RECIPIENT_FAILED"
    return "completed", None


class TeamTaskRepository:
    """Caller holds the root row first; all writes stay in its transaction."""
    def __init__(self, session):
        self.session = session

    def scope(self, root, context, *, active=True):
        if (not enabled(root) or root.id != (context.parent_run_id or context.run_id)
                or (root.user_id, root.workspace_id, root.conversation_id) !=
                   (context.user_id, context.workspace_id, context.conversation_id)
                or (active and root.status != "running")):
            raise TeamTaskConflict("AGENT_TEAM_TASK_SCOPE_CHANGED")

    async def task(self, root, task_id, *, lock=True):
        query = select(AgentTeamTask).where(AgentTeamTask.root_run_id == root.id, AgentTeamTask.id == task_id)
        task = await self.session.scalar((query.with_for_update() if lock else query)
            .execution_options(populate_existing=True))
        if task is None:
            raise TeamTaskConflict("AGENT_TEAM_TASK_NOT_FOUND")
        return task

    async def attempt(self, task, context, *, lock=True):
        query = select(AgentTeamTaskAttempt).where(
            AgentTeamTaskAttempt.task_id == task.id,
            AgentTeamTaskAttempt.actor_run_id == context.run_id,
            AgentTeamTaskAttempt.lease_token == context.team_lease_token)
        attempt = await self.session.scalar((query.with_for_update() if lock else query)
            .execution_options(populate_existing=True))
        return attempt

    async def declare(self, root, context, row, descriptor=None):
        self.scope(root, context)
        task_id = UUID(row["id"])
        descriptor = descriptor or {}
        dependencies = [UUID(value) for value in descriptor.get("depends_on", [])]
        task_key = descriptor.get("key")
        if (len(dependencies) > 12 or len(set(dependencies)) != len(dependencies) or task_id in dependencies
                or task_key is not None and not re.fullmatch(r"[a-zA-Z0-9_-]{1,40}", task_key)):
            raise TeamTaskConflict("AGENT_TEAM_DEPENDENCY_INVALID")
        members = {UUID(item["agent_id"]) for item in
                   root.state_json["execution_context"]["group_snapshot"]["members"]}
        requester = UUID(row["author"]["id"])
        requested = UUID(row["recipient_id"]) if row.get("recipient_id") else None
        if requester not in members or requested is not None and (requested not in members or requested == requester):
            raise TeamTaskConflict("AGENT_TEAM_PLAN_INVALID")
        values = dict(root_run_id=root.id, task_key=task_key, requester_id=requester,
            requested_assignee_id=requested, title=descriptor.get("title", row["content"][:160]),
            goal=row["content"], expected_output=descriptor.get("expected_output", ""), depends_on=dependencies)
        for key, limit in (("title", 160), ("goal", 4000), ("expected_output", 1000)):
            if not isinstance(values[key], str) or len(values[key]) > limit or "\x00" in values[key]:
                raise TeamTaskConflict("AGENT_TEAM_PLAN_INVALID")
        previous = await self.session.get(AgentTeamTask, task_id)
        if previous:
            if any(getattr(previous, key) != value for key, value in values.items()):
                raise TeamTaskConflict()
            return previous
        if await self.session.scalar(select(func.count()).select_from(AgentTeamTask).where(
                AgentTeamTask.root_run_id == root.id)) >= 64:
            raise TeamTaskConflict("AGENT_TEAM_TASK_CAPACITY")
        task = AgentTeamTask(id=task_id, status="queued", phase="queued", revision=1, **values)
        self.session.add(task)
        await self.session.flush()
        return task

    async def claim(self, root, context, task_id):
        self.scope(root, context)
        task = await self.task(root, task_id)
        if task.status not in OPEN:
            raise TeamTaskConflict("AGENT_TEAM_TASK_ALREADY_CLAIMED")
        actor_id = context.agent_snapshot.agent_id
        actor = await self.session.get(AgentRun, context.run_id)
        coordinator = root.state_json["execution_context"]["group_snapshot"]["config"]["coordinator_id"]
        selected = (root.state_json["execution_context"].get("agent_snapshot") or {}).get("agent_id")
        # A directly addressed member may ask the lead for bounded peer work.
        # Queue tasks and unassigned work must still never be claimed by the lead.
        addressed_lead = (task.task_key is None and task.requested_assignee_id == actor_id
            and str(task.requester_id) == selected and selected != str(coordinator))
        if (str(actor_id) == str(coordinator) and not addressed_lead
                or actor is None or actor.workflow_version != "agent-actor:v1"
                or actor.status != "running" or actor.state_json.get("parent_run_id") != str(root.id)
                or actor.state_json.get("actor_id") != str(actor_id)
                or (actor.user_id, actor.workspace_id, actor.conversation_id) !=
                   (root.user_id, root.workspace_id, root.conversation_id)
                or task.requested_assignee_id not in {None, actor_id}):
            raise TeamTaskConflict("AGENT_TEAM_TASK_CLAIM_DENIED")
        active = await self.session.scalar(select(AgentTeamTaskAttempt).where(
            AgentTeamTaskAttempt.task_id == task.id, AgentTeamTaskAttempt.status == "active")
            .with_for_update().execution_options(populate_existing=True))
        if task.status == "running" and active and active.actor_run_id == context.run_id:
            if active.lease_expires_at <= now():
                raise TeamTaskConflict("AGENT_TEAM_LEASE_EXPIRED")
            return active.lease_token
        if task.status != "queued" or active:
            raise TeamTaskConflict("AGENT_TEAM_TASK_ALREADY_CLAIMED")
        if task.depends_on:
            ready = set(await self.session.scalars(select(AgentTeamTask.id).join(WorkflowOutbox,
                WorkflowOutbox.event_id == AgentTeamTask.result_event_id).where(
                AgentTeamTask.root_run_id == root.id, AgentTeamTask.id.in_(task.depends_on),
                AgentTeamTask.status == "completed", WorkflowOutbox.run_id == root.id,
                WorkflowOutbox.event_type == "agent_message",
                WorkflowOutbox.payload_json["kind"].astext == "response",
                WorkflowOutbox.payload_json["id"].astext == AgentTeamTask.result_exchange_id.cast(String),
                WorkflowOutbox.payload_json["reply_to"].astext == AgentTeamTask.id.cast(String))))
            if ready != set(task.depends_on):
                raise TeamTaskConflict("AGENT_TEAM_DEPENDENCY_NOT_READY")
        duration = (root.budget_json or {}).get("timeout_seconds", 180)
        if type(duration) not in {int, float} or not math.isfinite(duration) or not 15 <= duration <= 600:
            raise TeamTaskConflict("AGENT_TEAM_BUDGET_INVALID")
        expires = root.created_at + timedelta(seconds=duration + 30)
        if (root.state_json or {}).get("active_deadline"):
            expires = datetime.fromisoformat(root.state_json["active_deadline"]) + timedelta(seconds=30)
        if expires <= now():
            raise TeamTaskConflict("AGENT_TEAM_LEASE_EXPIRED")
        number = 1 + (await self.session.scalar(select(func.max(AgentTeamTaskAttempt.attempt))
            .where(AgentTeamTaskAttempt.task_id == task.id)) or 0)
        attempt = AgentTeamTaskAttempt(id=uuid4(), task_id=task.id, actor_run_id=context.run_id,
            attempt=number, lease_token=uuid4(), lease_expires_at=expires, heartbeat_at=now(), status="active")
        self.session.add(attempt)
        task.status, task.phase, task.assignee_id = "running", "claimed", actor_id
        task.revision += 1
        task.updated_at = now()
        await self.session.flush()
        return attempt.lease_token

    async def fence(self, root, context, *, lock=True):
        self.scope(root, context)
        if context.team_task_id is None or context.team_lease_token is None:
            raise TeamTaskConflict("AGENT_TEAM_LEASE_REQUIRED")
        task = await self.task(root, context.team_task_id, lock=lock)
        attempt = await self.attempt(task, context, lock=lock)
        if (task.status != "running" or task.assignee_id != context.agent_snapshot.agent_id
                or attempt is None or attempt.status != "active" or attempt.lease_expires_at <= now()):
            raise TeamTaskConflict("AGENT_TEAM_LEASE_LOST")
        return task, attempt

    async def activity(self, root, context, task_id, phase):
        if phase not in PHASES:
            raise TeamTaskConflict("AGENT_TEAM_PHASE_INVALID")
        if context.team_task_id is None:
            context.team_lease_token = await self.claim(root, context, UUID(task_id))
            context.team_task_id = UUID(task_id)
        task, attempt = await self.fence(root, context)
        task.phase = "result_ready" if phase == "completed" else phase
        task.revision += 1
        task.updated_at = attempt.heartbeat_at = now()

    async def record_result(self, root, context, row, event):
        self.scope(root, context)
        task = await self.task(root, context.team_task_id)
        attempt = await self.attempt(task, context)
        exchange_id = UUID(row["id"])
        persisted = await self.session.scalar(select(WorkflowOutbox).where(
            WorkflowOutbox.event_id == event.event_id, WorkflowOutbox.run_id == root.id,
            WorkflowOutbox.event_type == "agent_message"))
        if (persisted is None or persisted.sequence != event.sequence
                or persisted.payload_json != event.payload):
            raise TeamTaskConflict("AGENT_TEAM_RESULT_NOT_PUBLISHED")
        status, reason = result_status(row)
        if (task.status == status and task.result_exchange_id == exchange_id
                and task.result_event_id == event.event_id and attempt is not None
                and attempt.status == task.status):
            return False
        task, attempt = await self.fence(root, context)
        if (event.run_id != root.id or event.event_type != "agent_message"
                or any(event.payload.get(key) != row.get(key) for key in
                    ("id", "kind", "reply_to", "actor_run_id", "author", "source_policy"))
                or row.get("kind") not in {"response", "question"}
                or row.get("reply_to") != str(task.id)
                or row["author"]["id"] != str(task.assignee_id)
                or row.get("actor_run_id") != str(context.run_id)):
            raise TeamTaskConflict("AGENT_TEAM_RESULT_INVALID")
        task.status, task.reason = status, reason
        task.phase = task.status
        task.result_exchange_id, task.result_event_id = exchange_id, event.event_id
        task.completed_at = task.updated_at = now()
        task.revision += 1
        attempt.status, attempt.completed_at = task.status, task.completed_at
        attempt.error_code = reason
        return True

    async def control(self, root, context, descriptor):
        self.scope(root, context)
        task = await self.task(root, UUID(descriptor["id"]))
        status = descriptor["state"]
        if status in {"completed", "waiting_human"}:
            if task.status != status or not task.result_event_id:
                raise TeamTaskConflict("AGENT_TEAM_RESULT_NOT_PUBLISHED")
            return
        if status not in {"deferred", "blocked", "failed", "cancelled", "interrupted"}:
            raise TeamTaskConflict("AGENT_TEAM_PHASE_INVALID")
        if context.agent_snapshot.agent_id != task.requester_id:
            raise TeamTaskConflict("AGENT_TEAM_TASK_SCOPE_CHANGED")
        if task.status not in OPEN:
            if task.status == status:
                return
            raise TeamTaskConflict()
        await self._finish(task, status, reason_code(descriptor.get("reason")))

    async def _finish(self, task, status, reason):
        task.status = task.phase = status
        task.reason = reason
        task.revision += 1
        task.completed_at = task.updated_at = now()
        attempts = list(await self.session.scalars(select(AgentTeamTaskAttempt).where(
            AgentTeamTaskAttempt.task_id == task.id, AgentTeamTaskAttempt.status == "active").with_for_update()))
        for attempt in attempts:
            attempt.status = status if status != "blocked" else "failed"
            attempt.error_code, attempt.completed_at = reason, task.completed_at

    async def record_failure(self, root, context):
        task, _ = await self.fence(root, context)
        await self._finish(task, "failed", "AGENT_RECIPIENT_FAILED")

    async def close_root(self, root, status, reason):
        if not enabled(root):
            return
        tasks = list(await self.session.scalars(select(AgentTeamTask).where(
            AgentTeamTask.root_run_id == root.id, AgentTeamTask.status.in_(OPEN))
            .order_by(AgentTeamTask.id).with_for_update().execution_options(populate_existing=True)))
        board = dict((root.state_json or {}).get("team_tasks", {}))
        for task in tasks:
            await self._finish(task, status, reason_code(reason))
            if str(task.id) in board:
                old = dict(board[str(task.id)])
                public = dict(old.get("public") or {})
                if public:
                    public.update(state=status, reason=task.reason)
                    old["public"] = public
                old.update(state=status)
                board[str(task.id)] = old
        root.state_json = {**root.state_json, "team_tasks": board}


async def validate_task_lease(session, context, *, lock=False):
    if context.team_task_id is None and context.team_lease_token is None:
        return
    if context.team_task_id is None or context.parent_run_id is None:
        raise TeamTaskConflict("AGENT_TEAM_LEASE_REQUIRED")
    # Root first, then task/attempt: the same order as Stop/publication.
    query = select(AgentRun).where(AgentRun.id == context.parent_run_id)
    root = await session.scalar((query.with_for_update() if lock else query)
        .execution_options(populate_existing=True))
    if root is None:
        raise TeamTaskConflict("AGENT_TEAM_TASK_SCOPE_CHANGED")
    await TeamTaskRepository(session).fence(root, context, lock=lock)

async def task_snapshot(session, root, *, offset=0, limit=20):
    """Read-only, bounded control metadata; public task prose stays in room events."""
    from fastapi.encoders import jsonable_encoder
    stored = enabled(root)
    base = {"version": STORE_VERSION, "run_id": root.id, "status": root.status,
        "storage": "sql" if stored else "legacy_json", "automatic_replay": False,
        "durable_execution": False, "items": [], "next_offset": None}
    if not stored:
        return jsonable_encoder({**base, "legacy_task_count": len((root.state_json or {}).get("team_tasks", {}))})
    rows = list(await session.scalars(select(AgentTeamTask).where(
        AgentTeamTask.root_run_id == root.id).order_by(AgentTeamTask.created_at, AgentTeamTask.id)
        .offset(offset).limit(limit + 1)))
    selected = rows[:limit]
    attempts = list(await session.scalars(select(AgentTeamTaskAttempt).where(
        AgentTeamTaskAttempt.task_id.in_([row.id for row in selected]))
        .order_by(AgentTeamTaskAttempt.task_id, AgentTeamTaskAttempt.attempt))) if selected else []
    task_fields = ("id", "requester_id", "requested_assignee_id", "assignee_id",
        "depends_on", "status", "phase", "revision", "created_at", "updated_at", "completed_at",
        "result_exchange_id", "result_event_id")
    attempt_fields = ("id", "actor_run_id", "attempt", "status", "started_at",
        "completed_at", "heartbeat_at", "lease_expires_at")
    for row in selected:
        item = {key: getattr(row, key) for key in task_fields}
        item["reason"] = reason_code(row.reason) if row.reason else None
        item["attempts"] = [{**{key: getattr(attempt, key) for key in attempt_fields},
            "error_code": reason_code(attempt.error_code) if attempt.error_code else None}
            for attempt in attempts if attempt.task_id == row.id]
        base["items"].append(item)
    if len(rows) > limit:
        base["next_offset"] = offset + limit
    return jsonable_encoder(base)

