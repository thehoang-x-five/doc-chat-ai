"""Request-scoped shared task queue, dependency scheduling and bounded teammate wakeups."""
import asyncio
import copy
import re
from collections import deque
from dataclasses import dataclass, field
from uuid import UUID, uuid4

from app.services.agentic.budget import BudgetExceeded, estimate_generation_cost
from app.services.agentic.citation_markers import strip_citation_markers
from app.services.agentic.persistence import AgentRunRepository
from app.services.agentic.team_budget import MAX_TEAM_WORKERS, TeamCapacityError, reserve_team_budget, settle_team_budget
from app.services.agentic.team_task_store import result_status
from app.services.agentic.token_usage import estimate_tokens


@dataclass
class TeamTask:
    id: str
    key: str
    title: str
    task: str
    expected_output: str
    requested_owner: UUID | None
    dependencies: list[str]
    requester: object
    state: str = "queued"
    owner: UUID | None = None
    reason: str | None = None
    result: dict = field(default_factory=dict)


class TeamScheduler:
    def __init__(self, runtime):
        self.runtime = runtime
        self.tasks, self.keys, self.running = {}, {}, {}
        self.receipts, self.contexts = deque(), {}
        self.dispatch_event, self.result_event = asyncio.Event(), asyncio.Event()
        self.enqueue_lock = asyncio.Lock()
        self.controller, self.fatal = None, None
        self.closed, self.revision = False, 0
        self.woken = set()
        self.wake_requests = {}

    def descriptor(self, task):
        member = self.runtime.members.get(task.owner or task.requested_owner)
        return {"id": task.id, "key": task.key, "title": task.title,
            "expected_output": task.expected_output, "depends_on": task.dependencies,
            "state": task.state, "reason": task.reason,
            "assignee": member.public_identity() if member else None}

    def snapshot(self, *, compact=False, actor_id=None):
        rows = [self.descriptor(task) for task in self.tasks.values()]
        if compact:
            for row in rows:
                if row["assignee"]:
                    row["assignee"] = {key: value for key, value in row["assignee"].items() if key != "appearance"}
                if actor_id is not None and (row["assignee"] or {}).get("id") != str(actor_id):
                    row.pop("expected_output", None)
        return rows

    @property
    def pending(self):
        # Terminal state can precede the awaited status write and worker receipt.
        return (any(task.state in {"queued", "running"} for task in self.tasks.values())
            or any(not future.done() for future in self.running.values()))

    async def enqueue(self, caller, specs, *, wakeup=False, source_message_id=None):
        root = self.runtime
        async with self.enqueue_lock:
            if self.closed or (not wakeup and caller.agent.agent_id != root.coordinator.agent_id):
                return {"success": False, "error_code": "AGENT_TEAM_PLAN_INVALID"}
            keys = [item.key for item in specs]
            if (len(set(keys)) != len(keys) or any(key in self.keys for key in keys)
                    or not any(key != root.coordinator.agent_id for key in root.members)
                    or root.peer_calls + len(specs) > root.max_peer_calls
                    or any(item.agent_id is not None and (item.agent_id not in root.members
                        or item.agent_id == root.coordinator.agent_id) for item in specs)):
                return {"success": False, "error_code": "AGENT_TEAM_PLAN_INVALID"}
            graph = {item.key: item.depends_on for item in specs}
            if any(key not in graph and key not in self.keys for deps in graph.values() for key in deps):
                return {"success": False, "error_code": "AGENT_TEAM_DEPENDENCY_INVALID"}
            visiting, visited = set(), set()
            def visit(key):
                if key in visiting:
                    return False
                if key in visited or key not in graph:
                    return True
                visiting.add(key)
                if not all(visit(dep) for dep in graph[key]):
                    return False
                visiting.remove(key)
                visited.add(key)
                return True
            if not all(visit(key) for key in graph):
                return {"success": False, "error_code": "AGENT_TEAM_DEPENDENCY_CYCLE"}
            if any(not strip_citation_markers(value).strip() for item in specs
                    for value in (item.title, item.task, item.expected_output)):
                return {"success": False, "error_code": "AGENT_TEAM_PLAN_INVALID"}
            ids = {key: str(uuid4()) for key in keys}
            root.peer_calls += len(specs)
            for item in specs:
                task = TeamTask(ids[item.key], item.key, strip_citation_markers(item.title),
                    strip_citation_markers(item.task), strip_citation_markers(item.expected_output), item.agent_id,
                    [ids.get(key) or self.keys[key] for key in item.depends_on], caller)
                self.tasks[task.id], self.keys[task.key] = task, task.id
            for task_id in ids.values():
                task = self.tasks[task_id]
                await caller.runtime.message(caller, task.task, "request", recipient=task.requested_owner,
                    task_descriptor=self.descriptor(task), exchange_id=task.id,
                    wakeup_message_id=source_message_id if wakeup else None)
            self.dispatch_event.set()
            if not self.controller or self.controller.done():
                self.controller = asyncio.create_task(self.drive())
            return {"success": True, "tasks": [self.descriptor(self.tasks[value]) for value in ids.values()],
                "instruction": "Tasks are queued, not completed. Use wait_for_tasks to receive results as they arrive."}

    async def wake(self, actor, recipient, content, message_id=None):
        # Active teammates read the mailbox at their next action. Idle ones get one bounded follow-up.
        if not self.tasks or recipient == self.runtime.coordinator.agent_id or recipient in self.woken:
            return "available_at_next_action"
        if any(task.owner == recipient and task.state == "running" for task in self.tasks.values()):
            self.wake_requests[recipient] = (actor, content, message_id)
            return "available_at_next_action"
        from app.services.agentic.actor_execution import QueuedAssignment
        self.woken.add(recipient)
        vi = bool(re.search(r"[^\x00-\x7f]", self.runtime.question))
        output = await self.enqueue(actor, [QueuedAssignment(key=f"followup-{uuid4().hex[:12]}",
            title="Trao đổi bổ sung" if vi else "Teammate follow-up", task=content,
            expected_output="Trả lời câu hỏi bổ sung của thành viên." if vi else "Answer the addressed teammate question.",
            agent_id=recipient)], wakeup=True, source_message_id=message_id)
        return "followup_queued" if output["success"] else "not_started_capacity"

    async def notify_task(self, task, state, *, reason=None):
        task.state, task.reason = state, reason
        async with self.runtime.session_factory() as session:
            runtime = copy.copy(self.runtime)
            runtime.session, runtime.repository = session, AgentRunRepository(session)
            await runtime.task_update(task.requester, self.descriptor(task))
        self.result_event.set()

    async def start_ready(self):
        root = self.runtime
        busy = {task.owner for task in self.tasks.values() if task.state == "running"}
        busy.update(actor.agent.agent_id for actor in root.active_actors)
        ready, used = [], set(busy)
        for task in list(self.tasks.values()):
            if task.state != "queued":
                continue
            deps = [self.tasks[key] for key in task.dependencies]
            if any(dep.state not in {"queued", "running", "completed"} for dep in deps):
                await self.notify_task(task, "blocked", reason="dependency_not_completed")
                continue
            if any(dep.state != "completed" for dep in deps):
                continue
            owner = task.requested_owner or next((key for key in root.members
                if key != root.coordinator.agent_id and key not in used), None)
            if owner is None or owner in used:
                continue
            used.add(owner)
            ready.append((task, owner))
        if not ready:
            return
        from app.services.agentic.actor_execution import AgentActor
        sizes, step_floors, output_floors = {}, {}, {}
        async with root.session_factory() as session:
            preview = copy.copy(root)
            preview.session, preview.repository, preview.team_worker = session, AgentRunRepository(session), True
            for task, owner in ready:
                actor = AgentActor(preview, root.members[owner], task.task, (root.coordinator.agent_id,), task.id)
                await actor.load_history()
                self.restore_context(actor)
                actor.history.append({"role": "user", "content": task.task})
                prompt_tokens = estimate_tokens(actor.messages()) + 256
                from app.services.agentic.adapters.actor_workspace import SOURCE_TOOLS
                source_work = bool(actor.context.document_ids != [] and (
                    set(actor.agent.config.tool_ids) & SOURCE_TOOLS
                    or any(name.startswith("search_") and name.partition(":")[0].endswith("_evidence")
                        for name in actor.agent.config.tool_ids)))
                pending_skill = bool(set(actor.bound_skills()) - set(actor.loaded_skills))
                # Include the independent review, not just retrieval and drafting.
                sizes[task.id] = max(1500, (3 + pending_skill) * prompt_tokens + 1600
                    if source_work else (1 + pending_skill) * prompt_tokens)
                output_floors[task.id] = min(actor.agent.config.max_output_tokens, 1000) + (1200 if source_work else 0)
                # Source work needs retrieval, final action and an independent review.
                step_floors[task.id] = (3 if source_work else 1) + pending_skill
        ready.sort(key=lambda pair: sizes[pair[0].id])
        lead = next((actor for actor in root.active_actors if not actor.ancestors), None)
        reserve = self.publication_reserve(lead)
        leases = []
        for count in range(min(MAX_TEAM_WORKERS, len(ready)), 0, -1):
            minimum = max(sizes[task.id] for task, _ in ready[:count])
            try:
                leases = reserve_team_budget(root.tracker, count, input_reserve=reserve,
                    minimum_worker_input=minimum,
                    worker_input_cap=minimum,
                    output_reserve=min(lead.agent.config.max_output_tokens, 1000) + 1600 if lead else 2600,
                    minimum_worker_output=max(output_floors[task.id] for task, _ in ready[:count]),
                    minimum_worker_steps=max(step_floors[task.id] for task, _ in ready[:count]))
                break
            except TeamCapacityError:
                continue
        if not leases:
            if not self.running:
                for task, _ in ready:
                    await self.notify_task(task, "deferred", reason="shared_budget_limit")
            return
        for (task, owner), lease in zip(ready, leases):
            task.owner, task.state = owner, "running"
            self.running[task.id] = asyncio.create_task(self.execute(task, lease))

    def restore_context(self, actor):
        context = self.contexts.get(actor.agent.agent_id)
        if context:
            actor.history.extend(copy.deepcopy(context[0][-6:]))
            actor.visible_evidence.update(context[1])

    def extend_input(self, actor, required, *, reserved=0):
        lease = actor.runtime.tracker
        self.extend_lease_input(lease, lease.usage.input_tokens - reserved + required)

    @staticmethod
    def publication_reserve(lead):
        # One synthesis prompt and its independent claim review, including evidence.
        return 2 * estimate_tokens(lead.messages()) + 2800 if lead else 10000

    def extend_lease_input(self, lease, projected_input):
        root = self.runtime
        extra = projected_input - lease.budget.max_input_tokens
        if extra <= 0:
            return
        lead = next((item for item in root.active_actors if not item.ancestors), None)
        reserve = self.publication_reserve(lead)
        extra_cost = estimate_generation_cost(extra, 0)
        publication_cost = estimate_generation_cost(reserve, 1500)
        if (root.tracker.usage.input_tokens + extra + reserve <= root.budget.max_input_tokens
                and root.tracker.usage.cost_usd + extra_cost + publication_cost <= root.budget.max_cost_usd):
            # Transfer both dimensions atomically; added input must remain affordable to its worker.
            root.tracker.usage.input_tokens += extra
            root.tracker.usage.cost_usd += extra_cost
            lease.budget.max_input_tokens += extra
            lease.budget.max_cost_usd += extra_cost

    async def execute(self, task, lease):
        from app.services.agentic.actor_execution import ActorCapacityError, ActorDeliveryError
        root = self.runtime
        # Critic, repair and Vision also consume this lease, not just actor.generate.
        lease.input_capacity_reserver = lambda projected: self.extend_lease_input(lease, projected)
        try:
            async with root.session_factory() as session:
                worker = copy.copy(root)
                worker.session, worker.repository = session, AgentRunRepository(session)
                worker.tracker, worker.budget, worker.team_worker = lease, lease.budget, True
                try:
                    actor = await worker.deliver(root.members[task.owner], task.task,
                        (root.coordinator.agent_id,), task.id)
                    self.contexts[task.owner] = (copy.deepcopy(actor.history), set(actor.visible_evidence))
                    response = next((row for row in reversed(root.transcript)
                        if row.get("reply_to") == task.id and row["kind"] in {"response", "question"}), None)
                    state, reason = result_status(response or {"source_policy": actor.source_policy})
                    task.result = {"success": state in {"completed", "waiting_human"},
                        "task_id": task.id, "actor_run_id": str(actor.run_id),
                        "visible_evidence": sorted(actor.visible_evidence), "state": state}
                    if reason:
                        task.result["error_code"] = reason
                except (ActorDeliveryError, BudgetExceeded) as exc:
                    state = "deferred" if isinstance(exc, (ActorCapacityError, BudgetExceeded)) else "failed"
                    task.result = {"success": False, "task_id": task.id, "state": state,
                        "error_code": "AGENT_TEAM_TASK_BUDGET" if state == "deferred" else "AGENT_RECIPIENT_FAILED"}
                await self.notify_task(task, state, reason=task.result.get("error_code"))
                pending = self.wake_requests.pop(task.owner, None)
                if pending and state == "completed" and pending[2] not in actor.mailbox_seen:
                    await self.wake(pending[0], task.owner, pending[1], pending[2])
                self.receipts.append(task.result)
                self.revision += 1
                self.result_event.set()
        finally:
            lease.input_capacity_reserver = None
            settle_team_budget(root.tracker, [lease])

    async def drive(self):
        try:
            while not self.closed:
                self.dispatch_event.clear()
                for key, future in list(self.running.items()):
                    if future.done():
                        del self.running[key]
                        await future
                await self.start_ready()
                if not self.running:
                    if any(task.state == "queued" and all(self.tasks[key].state == "completed"
                            for key in task.dependencies) for task in self.tasks.values()):
                        continue
                    for task in list(self.tasks.values()):
                        if task.state == "queued":
                            await self.notify_task(task, "blocked", reason="dependency_not_completed")
                    if any(task.state == "queued" for task in self.tasks.values()):
                        continue
                    break
                wake = asyncio.create_task(self.dispatch_event.wait())
                try:
                    await asyncio.wait([*self.running.values(), wake], return_when=asyncio.FIRST_COMPLETED,
                        timeout=self.runtime.tracker.remaining_seconds())
                    self.runtime.tracker.check_deadline()
                finally:
                    wake.cancel()
                    await asyncio.gather(wake, return_exceptions=True)
        except BaseException as exc:
            if not isinstance(exc, asyncio.CancelledError):
                self.fatal = exc
            raise
        finally:
            for future in self.running.values():
                if not future.done():
                    future.cancel()
            await asyncio.gather(*self.running.values(), return_exceptions=True)
            self.running.clear()
            self.result_event.set()

    async def next_results(self, *, wait_all=False):
        while True:
            self.result_event.clear()
            if self.fatal:
                raise self.fatal
            human_input = any(row.get("state") == "waiting_human" for row in self.receipts)
            if not self.pending or human_input or (self.receipts and not wait_all):
                results = list(self.receipts)
                self.receipts.clear()
                return {"success": True, "results": results, "tasks": self.snapshot(), "pending": self.pending}
            await asyncio.wait_for(self.result_event.wait(), self.runtime.tracker.remaining_seconds())

    async def close(self):
        self.closed = True
        if self.controller:
            if not self.controller.done():
                self.controller.cancel()
            await asyncio.gather(self.controller, return_exceptions=True)
        if self.fatal:
            return self.fatal

    async def pause_remaining(self, reason):
        await self.close()
        root = self.runtime
        active = {actor.run_id for actor in root.active_actors}
        paused = root.open_children - active
        for child in list(paused):
            await root.repository.fail_run(child, "AGENT_TEAM_DEFERRED")
            root.open_children.discard(child)
        paused_ids = {str(child) for child in paused}
        root.study_requests[:] = [item for item in root.study_requests if item["actor_run_id"] not in paused_ids]
        await root.repository.merge_checkpoint(root.context.run_id, phase="team_paused",
            payload={"study_requests": root.study_requests})
        for task in list(self.tasks.values()):
            if task.state in {"queued", "running"}:
                await self.notify_task(task, "deferred", reason=reason)
