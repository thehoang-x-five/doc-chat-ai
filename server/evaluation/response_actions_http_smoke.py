"""Serving pin/feedback contracts against disposable public responses; no AI."""
import argparse
import asyncio
import json
from pathlib import Path
from uuid import UUID, uuid4

from agent_build_live_smoke import Smoke
from app.db.models import ConversationAgentGroup, Message
from app.db.session import AsyncSessionLocal
from app.services.agentic.contracts import ExecutionContext, RunBudget, RunProvenance
from app.services.agentic.persistence import AgentRunRepository


class ResponseActionsSmoke(Smoke):
    async def agents(self, owner, outsider):
        conversation = UUID(await self.create_conversation(owner, self.workspace_ids[0], "response-actions"))
        message_id, exchange_id, request_id = uuid4(), uuid4(), uuid4()
        peer_id, lead_id = self.agent_ids[:2]
        async with AsyncSessionLocal() as db:
            db.add(ConversationAgentGroup(conversation_id=conversation, workspace_id=self.workspace_ids[0],
                owner_id=self.user_ids[0], revision=1, config_json={"name": "Synthetic response group", "enabled": False}))
            db.add(Message(id=message_id, conversation_id=conversation, role="assistant", content="Synthetic lead answer",
                message_metadata={"responding_agent": {"id": str(lead_id), "name": "Synthetic lead"}, "collaboration": [
                    {"id": str(request_id), "kind": "request", "content": "Synthetic assignment", "author": {"id": str(lead_id), "name": "Synthetic lead"}},
                    {"id": str(exchange_id), "kind": "response", "content": "Synthetic peer answer", "author": {"id": str(peer_id), "name": "Synthetic peer"}}]}))
            await db.commit()
        path = f"/api/v1/agents/conversations/{conversation}/whiteboard"
        scope = {"workspace_id": str(self.workspace_ids[0])}
        body = {"source_message_id": str(message_id), "source_exchange_id": str(exchange_id), "expected_revision": 1}
        pinned = await self.request(owner, "serving_peer_pin", "POST", path, params=scope, json=body)
        entry = pinned["config"]["whiteboard"][0]
        self.check("serving_peer_pin_has_peer_not_lead_provenance", entry["author_id"] == str(peer_id)
            and entry["source_exchange_id"] == str(exchange_id) and entry["quote"] == "Synthetic peer answer")
        await self.request(owner, "serving_stale_peer_pin_rejected", "POST", path, expected=409, params=scope, json=body)
        await self.request(owner, "serving_request_not_pinnable", "POST", path, expected=404, params=scope,
            json={**body, "expected_revision": 2, "source_exchange_id": str(request_id)})
        await self.request(outsider, "serving_foreign_peer_pin_rejected", "POST", path, expected=403, params=scope, json=body)
        feedback = {"message_id": str(message_id), "conversation_id": str(conversation), "source_exchange_id": str(exchange_id)}
        for action in ["like", "dislike", "report"]:
            await self.request(owner, f"serving_peer_{action}", "POST", f"/api/v1/feedback/{action}",
                json={**feedback, "issue_type": "incomplete", "description": "Synthetic response-action check"})
        await self.request(outsider, "serving_foreign_peer_feedback_rejected", "POST", "/api/v1/feedback/like", expected=404, json=feedback)
        await self.request(owner, "serving_assignment_feedback_rejected", "POST", "/api/v1/feedback/like", expected=404,
            json={**feedback, "source_exchange_id": str(request_id)})
        await self.request(owner, "serving_missing_exchange_rejected", "POST", "/api/v1/feedback/like", expected=404,
            json={**feedback, "source_exchange_id": str(uuid4())})
        root = await self.request(owner, "serving_legacy_root_pin", "POST", path, params=scope,
            json={"source_message_id": str(message_id), "expected_revision": 2})
        self.check("root_and_peer_pins_remain_distinct", len(root["config"]["whiteboard"]) == 2)
        for index, value in enumerate(root["config"]["whiteboard"]):
            await self.request(owner, f"serving_unpin_{index}", "DELETE", path + f"/{value['id']}",
                params={**scope, "expected_revision": 3 + index})
        live = ExecutionContext(user_id=self.user_ids[0], workspace_id=self.workspace_ids[0], conversation_id=conversation)
        live_exchange = str(uuid4())
        async with AsyncSessionLocal() as db:
            repository = AgentRunRepository(db)
            provenance = RunProvenance(workflow_version="independent-agents:v3", agent_versions={}, prompt_versions={},
                prompt_hashes={}, tool_versions={}, policy_version="fixture", retrieval_config_version="fixture",
                retrieval_config_hash="a" * 64, code_commit_sha="fixture")
            await repository.create_run(context=live, goal="Synthetic pending leader", plan=[], budget=RunBudget(),
                provenance=provenance, trace_id=None)
            run = await repository._locked_run(live.run_id)
            _, outbox = repository._new_event(run, "agent_message", {"id": live_exchange, "kind": "response",
                "content": "Synthetic independently completed peer", "author": {"id": str(peer_id), "name": "Synthetic peer"},
                "metrics": {"status": "completed", "model_used": "synthetic-model", "total_tokens": 42, "latency_ms": 1234}})
            db.add(outbox)
            await db.commit()
        live_target = {"source_run_id": str(live.run_id), "source_exchange_id": live_exchange}
        pinned_live = await self.request(owner, "serving_peer_pin_before_leader_finishes", "POST", path, params=scope,
            json={**live_target, "expected_revision": 5})
        self.check("live_pin_keeps_run_source_not_fake_message", pinned_live["config"]["whiteboard"][0]["source_run_id"] == str(live.run_id)
            and pinned_live["config"]["whiteboard"][0]["source_message_id"] is None)
        await self.request(owner, "serving_peer_feedback_before_leader_finishes", "POST", "/api/v1/feedback/like",
            json={**live_target, "conversation_id": str(conversation)})
        await self.request(outsider, "serving_foreign_live_feedback_rejected", "POST", "/api/v1/feedback/like", expected=404,
            json={**live_target, "conversation_id": str(conversation)})
        await self.request(owner, "serving_synthetic_live_run_stopped", "POST", f"/api/v1/agent-runs/{live.run_id}/stop")
        await self.request(owner, "serving_live_pin_removed", "DELETE", path + f"/{pinned_live['config']['whiteboard'][0]['id']}",
            params={**scope, "expected_revision": 6})

    async def source_policy(self, owner):
        self.check("no_provider_generation_requested", True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Use a new receipt path")
    receipt = asyncio.run(ResponseActionsSmoke("http://127.0.0.1:8000").run())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(receipt, handle, ensure_ascii=False, indent=2)
    print(json.dumps({"pass": receipt["pass"], "failure": receipt["failure"], "checks": len(receipt["checks"]), "output": str(args.output)}))
    raise SystemExit(0 if receipt["pass"] else 1)
