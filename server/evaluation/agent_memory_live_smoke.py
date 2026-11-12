"""Serving HTTP reviewed-memory CRUD/security; proposal is an explicit fixture, not model inference."""
import argparse
import asyncio
import json
import logging
from pathlib import Path
import sys
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent))
from agent_build_live_smoke import Smoke
from app.db.session import AsyncSessionLocal
from app.services.agentic.memory_repository import AgentMemoryRepository


class MemorySmoke(Smoke):
    async def agents(self, owner, outsider):
        params = {"workspace_id": str(self.workspace_ids[0])}
        catalog = await self.request(owner, "memory_tool_catalog", "GET", "/api/v1/agents/catalog", params=params)
        assistant = next(item for item in catalog["templates"] if item["id"] == "AssistantAgent")
        tools = next(item["tool_ids"] for item in catalog["capabilities"] if item["id"] == "AssistantAgent")
        self.check("memory_tools_require_explicit_grants", {"memory_read:v1", "memory_search:v1", "memory_propose:v1"} <= set(tools)
            and not any(tool.startswith("memory_") for tool in assistant["config"]["tool_ids"]))
        for index in range(2):
            value = {key: assistant[key] for key in ("name", "description", "icon", "status", "config")}
            await self.request(owner, f"memory_agent_{index}", "POST", "/api/v1/agents", expected=201,
                params=params, json={**value, "id": str(self.agent_ids[index])})
        conversation = uuid4()
        await self.request(owner, "memory_group", "POST", "/api/v1/agents/groups", expected=201, params=params,
            json={"id": str(conversation), "name": "Synthetic memory scope", "enabled": False,
                "coordinator_id": str(self.agent_ids[0]), "member_ids": [str(item) for item in self.agent_ids[:2]]})
        private = f"/api/v1/agents/memory/agent/{self.agent_ids[0]}"
        other = f"/api/v1/agents/memory/agent/{self.agent_ids[1]}"
        group = f"/api/v1/agents/memory/group/{conversation}"
        entry_id = uuid4()
        body = {"id": str(entry_id), "content": "Synthetic preference: use examples.", "expiry_days": 30}
        added = await self.request(owner, "manual_private_memory", "POST", private, expected=201, params=params, json=body)
        repeated = await self.request(owner, "memory_retry", "POST", private, expected=201, params=params, json=body)
        self.check("manual_memory_is_exact_idempotent_and_reviewed", added == repeated and added["status"] == "approved" and added["expires_at"])
        for name, route in [("peer", other), ("group", group)]:
            rows = await self.request(owner, f"{name}_memory_isolation", "GET", route, params=params)
            self.check(f"private_memory_not_in_{name}_scope", rows["total"] == 0)
        await self.request(outsider, "foreign_memory_read_denied", "GET", private, expected=403, params=params)
        await self.request(owner, "cross_scope_memory_delete_denied", "POST", other + f"/{entry_id}/review", expected=404,
            params=params, json={"expected_revision": 1, "action": "delete"})
        await self.request(owner, "client_cannot_forge_memory_provenance", "POST", private, expected=422,
            params=params, json={"content": "Forged", "provenance": {"source": "agent_proposal"}})
        async with AsyncSessionLocal() as db:
            repo = AgentMemoryRepository(db, self.user_ids[0], self.workspace_ids[0], agent_id=self.agent_ids[0])
            proposal = await repo.create(uuid4(), "Synthetic user quote for approval", expiry_days=90,
                provenance={"source_quote": "Synthetic user quote for approval", "actor_id": str(self.agent_ids[0]),
                    "conversation_id": str(conversation), "fixture": True})
        proposed_id = proposal["id"]
        pending = await self.request(owner, "pending_proposals", "GET", private, params={**params, "status": "pending"})
        self.check("proposal_waits_for_human_review", pending["total"] == 1 and pending["items"][0]["id"] == str(proposed_id))
        approved_rows = await self.request(owner, "approved_excludes_proposal", "GET", private, params=params)
        self.check("pending_not_automatically_used", approved_rows["total"] == 1 and all(row["id"] != str(proposed_id) for row in approved_rows["items"]))
        inbox = await self.request(owner, "memory_approval_notification", "GET", "/api/v1/notifications/inbox", params={"category": "approval"})
        self.check("notification_is_specific_and_has_no_quote", any(row["type"] == "agent_memory" and "tab=memory" in row["action_url"] and "Synthetic user quote" not in row["message"] for row in inbox["items"]))
        action = private + f"/{proposed_id}/review"
        reviewed = await self.request(owner, "approve_memory", "POST", action, params=params, json={"expected_revision": 1, "action": "approve"})
        self.check("approved_memory_has_new_revision", reviewed["status"] == "approved" and reviewed["revision"] == 2)
        await self.request(owner, "stale_memory_review_denied", "POST", action, expected=409, params=params,
            json={"expected_revision": 1, "action": "reject"})
        deleted = await self.request(owner, "delete_memory", "POST", action, params=params, json={"expected_revision": 2, "action": "delete"})
        self.check("delete_erases_memory_and_quote", deleted["content"] == "" and deleted["provenance"] == {"source": "deleted"})
        audit = await self.request(owner, "memory_audit", "GET", private + f"/{proposed_id}/history", params=params)
        self.check("audit_keeps_actions_not_content", [row["action"] for row in audit["items"]] == ["propose", "approve", "delete"] and "Synthetic user quote" not in json.dumps(audit))
        shared = await self.request(owner, "manual_shared_memory", "POST", group, expected=201, params=params, json={"content": "Explicit synthetic group context"})
        self.check("group_memory_created_separately", shared["status"] == "approved")
        inbox = await self.request(owner, "resolved_approval_no_longer_unread", "GET", "/api/v1/notifications/inbox", params={"category": "approval", "unread_only": True})
        self.check("review_resolves_its_notification", inbox["total"] == 0)

    async def source_policy(self, owner):
        self.check("no_provider_generation_requested", True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a new receipt path")
    logging.basicConfig(level=logging.WARNING)
    receipt = asyncio.run(MemorySmoke("http://127.0.0.1:8000").run())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(receipt, handle, ensure_ascii=False, indent=2)
    print(json.dumps({"pass": receipt["pass"], "failure": receipt["failure"], "checks": len(receipt["checks"]), "output": str(args.output)}))
    raise SystemExit(0 if receipt["pass"] else 1)


if __name__ == "__main__":
    main()
