"""Real serving activity cursor/ACL/Stop probe with synthetic outbox events; no AI."""
import argparse
import asyncio
import json
from pathlib import Path
from uuid import UUID, uuid4

from agent_lifecycle_live_smoke import LifecycleSmoke
from app.db.session import AsyncSessionLocal
from app.services.agentic.persistence import AgentRunRepository


class TeamActivitySmoke(LifecycleSmoke):
    async def agents(self, owner, outsider):
        self.outsider = outsider
        await super().agents(owner, outsider)

    async def request(self, client, name, method, path, expected=200, **kwargs):
        result = await super().request(client, name, method, path, expected, **kwargs)
        if name != "owner_discovers_root":
            return result
        run_id = UUID(result[0]["id"])
        actor_id = str(uuid4())
        async with AsyncSessionLocal() as db:
            repository = AgentRunRepository(db)
            root = await repository._locked_run(run_id)
            event, outbox = repository._new_event(root, "agent_activity", {
                "actor_run_id": str(uuid4()), "actor_session_id": str(uuid4()),
                "author": {"id": actor_id, "name": "Synthetic activity recipient"},
                "coordinator_id": actor_id, "group": True, "state": "thinking"})
            db.add(outbox)
            await db.commit()
        events_path = f"/api/v1/agent-runs/{run_id}/events"
        events = await self.request(client, "activity_cursor_served", "GET", events_path)
        activity = [item for item in events["items"] if item["event_type"] == "agent_activity"]
        self.check("persisted_activity_identity_and_sequence", len(activity) == 1
            and activity[0]["payload"]["author"]["id"] == actor_id and activity[0]["sequence"] == event.sequence)
        self.check("activity_excludes_private_checkpoint", "NEVER_PUBLIC" not in json.dumps(events)
            and all(key not in activity[0]["payload"] for key in ["history", "memory", "instructions", "config"]))
        await self.request(self.outsider, "outsider_cannot_read_activity", "GET", events_path, expected=404)
        tail = await self.request(client, "activity_cursor_replay_boundary", "GET", events_path,
            params={"after_sequence": event.sequence})
        self.check("activity_cursor_has_no_duplicates", tail["items"] == [] and tail["next_sequence"] == event.sequence)
        return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a new receipt path")
    receipt = asyncio.run(TeamActivitySmoke(args.base_url).run())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(receipt, handle, ensure_ascii=False, indent=2)
    print(json.dumps({"pass": receipt["pass"], "failure": receipt["failure"], "checks": len(receipt["checks"]), "output": str(args.output)}))
    raise SystemExit(0 if receipt["pass"] else 1)
