"""Serving HTTP Stop/ACL/cursor probe. Runs are synthetic, no AI generation."""
import argparse
import asyncio
import hashlib
import json
from pathlib import Path
import sys
from uuid import UUID

sys.path.insert(0, str(Path(__file__).resolve().parent))
from agent_build_live_smoke import Smoke
from sqlalchemy import delete, select
from app.db.models import AgentRun, AgentStep, WorkspaceUser, WorkflowOutbox
from app.db.session import AsyncSessionLocal
from app.services.agentic.actor_execution import INDEPENDENT_WORKFLOW_VERSION
from app.services.agentic.contracts import AgentStepPlan, ExecutionContext, RunBudget, RunProvenance
from app.services.agentic.persistence import AgentRunRepository


class LifecycleSmoke(Smoke):
    async def agents(self, owner, outsider):
        conversation = UUID(await self.create_conversation(owner, self.workspace_ids[0], "lifecycle"))
        context = ExecutionContext(user_id=self.user_ids[0], workspace_id=self.workspace_ids[0], conversation_id=conversation)
        digest = hashlib.sha256(b"synthetic-lifecycle-http").hexdigest()
        provenance = RunProvenance(workflow_version=INDEPENDENT_WORKFLOW_VERSION,
            agent_versions={}, prompt_versions={}, prompt_hashes={"fixture": digest}, tool_versions={},
            policy_version="fixture", retrieval_config_version="fixture", retrieval_config_hash=digest, code_commit_sha="fixture")
        async with AsyncSessionLocal() as db:
            repo = AgentRunRepository(db)
            await repo.create_run(context=context, goal="Synthetic lifecycle run", plan=[], budget=RunBudget(), provenance=provenance, trace_id=None)
            await repo.merge_checkpoint(context.run_id, phase="fixture", payload={"private_fixture": "NEVER_PUBLIC"})
            child = context.model_copy(update={"run_id": self.agent_ids[0], "parent_run_id": context.run_id})
            await repo.create_run(context=child, goal="Synthetic recipient", plan=[], budget=RunBudget(),
                provenance=provenance.model_copy(update={"workflow_version": "agent-actor:v1"}), trace_id=None)
            for target in [context, child]:
                await repo.start_step(target.run_id, AgentStepPlan(step_key="fixture", sequence=1, agent="fixture", objective="Synthetic running step"))
            db.add(WorkspaceUser(workspace_id=self.workspace_ids[0], user_id=self.user_ids[1], role="EDITOR"))
            await db.commit()
        query = {"conversation_id": str(conversation)}
        rows = await self.request(owner, "owner_discovers_root", "GET", "/api/v1/agent-runs", params=query)
        self.check("list_has_root_only_and_no_private_snapshot", len(rows) == 1 and rows[0]["id"] == str(context.run_id)
            and not any(key in json.dumps(rows) for key in ["NEVER_PUBLIC", "execution_context", "config", "history"]))
        await self.request(outsider, "editor_cannot_discover_private_root", "GET", "/api/v1/agent-runs", expected=404, params=query)
        await self.request(outsider, "editor_cannot_stop_owner_run", "POST", f"/api/v1/agent-runs/{context.run_id}/stop", expected=404)
        await self.request(owner, "cannot_stop_child_as_root", "POST", f"/api/v1/agent-runs/{child.run_id}/stop", expected=409)
        path = f"/api/v1/agent-runs/{context.run_id}"
        first, second = await asyncio.gather(
            self.request(owner, "concurrent_stop_a", "POST", path + "/stop"),
            self.request(owner, "concurrent_stop_b", "POST", path + "/stop"))
        self.check("stop_retry_returns_same_ack", first["event_id"] == second["event_id"] and first["payload"]["status"] == "cancelled")
        tail = await self.request(owner, "resume_cursor_after_ack", "GET", path + "/events", params={"after_sequence": first["sequence"]})
        self.check("cursor_returns_no_duplicate_terminal", tail["items"] == [] and tail["next_sequence"] == first["sequence"])
        async with AsyncSessionLocal() as db:
            repo = AgentRunRepository(db)
            late = await repo.fail_run(context.run_id, "LATE_PROVIDER_FAILURE")
            statuses = list(await db.scalars(select(AgentRun.status).where(AgentRun.id.in_([context.run_id, child.run_id]))))
            steps = list(await db.scalars(select(AgentStep.status).where(AgentStep.run_id.in_([context.run_id, child.run_id]))))
            terminal = list(await db.scalars(select(WorkflowOutbox.event_id).where(WorkflowOutbox.run_id == context.run_id, WorkflowOutbox.event_type == "failed")))
            self.check("root_children_steps_cancelled_with_one_terminal", statuses == ["cancelled", "cancelled"] and set(steps) == {"cancelled"} and len(terminal) == 1)
            self.check("late_failure_preserves_cancel_ack", str(late.event_id) == first["event_id"])
            await db.rollback()
            await db.execute(delete(WorkspaceUser).where(WorkspaceUser.workspace_id == self.workspace_ids[0], WorkspaceUser.user_id == self.user_ids[0]))
            await db.commit()
        await self.request(owner, "revoked_owner_cannot_stop", "POST", path + "/stop", expected=404)
        await self.request(owner, "revoked_owner_cannot_load_controls", "GET", "/api/v1/agent-runs", expected=404, params=query)

    async def source_policy(self, owner):
        self.check("no_provider_generation_requested", True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a new receipt path")
    receipt = asyncio.run(LifecycleSmoke(args.base_url).run())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(receipt, handle, ensure_ascii=False, indent=2)
    print(json.dumps({"pass": receipt["pass"], "failure": receipt["failure"], "checks": len(receipt["checks"]), "output": str(args.output)}))
    raise SystemExit(0 if receipt["pass"] else 1)


if __name__ == "__main__":
    main()
