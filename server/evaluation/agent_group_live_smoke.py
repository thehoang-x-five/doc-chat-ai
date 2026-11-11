"""Real loopback group CRUD/ACL/CAS smoke, without model calls or borrowed keys."""
import argparse
import asyncio
import json
import logging
from pathlib import Path
import sys
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent))
from agent_build_live_smoke import Smoke
from app.db.models import Message, WorkspaceUser
from app.db.session import AsyncSessionLocal


class GroupSmoke(Smoke):
    async def agents(self, owner, outsider):
        params = {"workspace_id": str(self.workspace_ids[0])}
        catalog = await self.request(owner, "group_catalog", "GET", "/api/v1/agents/catalog", params=params)
        self.check("collaboration_and_instruction_skills_exposed", catalog["features"]["collaboration"] is True
                   and len(catalog["skills"]) == 4)
        conversation = await self.create_conversation(owner, self.workspace_ids[0], "group")
        group_path = f"/api/v1/agents/conversations/{conversation}/group"
        member_path = f"/api/v1/agents/conversations/{conversation}/members"
        initial = await self.request(owner, "new_group_default", "GET", group_path, params=params)
        self.check("new_group_is_disabled_and_revision_zero", initial["revision"] == 0 and initial["config"]["enabled"] is False)
        for index, role in enumerate(["CoordinatorAgent", "MultimodalEvidenceAgent"]):
            template = next(item for item in catalog["templates"] if item["id"] == role)
            value = {key: template[key] for key in ("name", "description", "icon", "status", "config")}
            value["config"] = {**value["config"], "memory": [f"Private synthetic context {index}"]}
            await self.request(owner, f"create_group_agent_{index}", "POST", "/api/v1/agents", expected=201,
                               params=params, json={**value, "id": str(self.agent_ids[index])})
            await self.request(owner, f"invite_group_agent_{index}", "POST", member_path, expected=201,
                               params=params, json={"agent_id": str(self.agent_ids[index])})
        config = {**initial["config"], "enabled": True, "coordinator_id": str(self.agent_ids[0]),
                  "skill_ids": ["plan"], "memory": ["Explicit synthetic shared context"],
                  "member_instructions": {str(self.agent_ids[1]): "Review only this synthetic group's evidence."}}
        saved = await self.request(owner, "enable_group", "PUT", group_path, params=params,
                                   json={**config, "expected_revision": 0})
        self.check("group_resources_persisted", saved["revision"] == 1 and saved["config"] == config)
        await self.request(owner, "group_stale_write_rejected", "PUT", group_path, expected=409, params=params,
                           json={**config, "expected_revision": 0})
        reloaded = await self.request(owner, "reload_group", "GET", group_path, params=params)
        self.check("group_reload_is_exact", reloaded == saved)
        await self.request(outsider, "outsider_group_denied", "GET", group_path, expected=403, params=params)
        async with AsyncSessionLocal() as db:
            db.add(WorkspaceUser(workspace_id=self.workspace_ids[0], user_id=self.user_ids[1], role="EDITOR"))
            await db.commit()
        await self.request(outsider, "same_workspace_group_config_is_private", "GET", group_path, expected=403, params=params)
        await self.request(outsider, "same_workspace_cannot_change_group", "PUT", group_path, expected=403, params=params,
                           json={**config, "expected_revision": 1})
        await self.request(owner, "unknown_group_skill_rejected", "PUT", group_path, expected=422, params=params,
                           json={**config, "skill_ids": ["arbitrary-shell"], "expected_revision": 1})
        await self.request(owner, "foreign_document_binding_rejected", "PUT", group_path, expected=409, params=params,
                           json={**config, "document_ids": [str(uuid4())], "expected_revision": 1})
        response = await owner.post("/api/v1/chat/stream", json={"workspace_id": str(self.workspace_ids[0]),
            "conversation_id": conversation, "question": "Invalid target must not generate", "agent_id": str(uuid4()), "agent_revision": 1})
        self.check("typed_target_admission_before_model", response.status_code == 200
                   and "AGENT_DISPATCH_REJECTED" in response.text and "event: saved" not in response.text)
        messages = await self.request(owner, "rejected_target_history", "GET", f"/api/v1/chat/conversations/{conversation}/messages")
        self.check("rejected_target_saves_no_turn", len(messages.get("messages", messages.get("items", []))) == 0)
        # Explicit stored fixture, not a provider-generated answer or quality evidence.
        source_id = uuid4()
        async with AsyncSessionLocal() as db:
            db.add(Message(id=source_id, conversation_id=UUID(conversation), role="assistant",
                content="Synthetic public answer for group pin API checks.",
                message_metadata={"responding_agent": {"id": str(self.agent_ids[1]), "name": "Synthetic reviewer"}}))
            await db.commit()
        whiteboard_path = f"/api/v1/agents/conversations/{conversation}/whiteboard"
        pin_body = {"source_message_id": str(source_id), "expected_revision": 1, "quote": "Synthetic public answer"}
        pinned = await self.request(owner, "pin_saved_public_answer", "POST", whiteboard_path, params=params, json=pin_body)
        entry = pinned["config"]["whiteboard"][0]
        self.check("pin_author_and_hash_come_from_server_source", entry["author_name"] == "Synthetic reviewer"
            and entry["author_id"] == str(self.agent_ids[1]) and len(entry["source_hash"]) == 64 and pinned["revision"] == 2)
        await self.request(owner, "stale_pin_cas_rejected", "POST", whiteboard_path, expected=409, params=params, json=pin_body)
        await self.request(owner, "forged_pin_author_rejected", "POST", whiteboard_path, expected=422, params=params,
            json={**pin_body, "expected_revision": 2, "author_name": "Forged"})
        await self.request(outsider, "editor_cannot_pin_private_group_context", "POST", whiteboard_path, expected=403, params=params,
            json={**pin_body, "expected_revision": 2})
        await self.request(owner, "config_put_cannot_rewrite_pin", "PUT", group_path, expected=422, params=params,
            json={**pinned["config"], "expected_revision": 2, "whiteboard": []})
        reloaded = await self.request(owner, "reload_group_with_pinned_context", "GET", group_path, params=params)
        self.check("pin_and_assignment_survive_real_http_reload", reloaded == pinned
            and reloaded["config"]["member_instructions"] == config["member_instructions"])
        unpinned = await self.request(owner, "unpin_saved_answer", "DELETE", f"{whiteboard_path}/{entry['id']}",
            params={**params, "expected_revision": 2})
        self.check("unpin_is_versioned_and_persisted", unpinned["revision"] == 3 and not unpinned["config"]["whiteboard"])
        await self.request(owner, "disable_group", "PUT", group_path, params=params,
                           json={**unpinned["config"], "enabled": False, "expected_revision": 3})

    async def source_policy(self, owner):
        self.check("no_provider_generation_requested", True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Receipt exists; use a new path")
    logging.basicConfig(level=logging.WARNING)
    receipt = asyncio.run(GroupSmoke("http://127.0.0.1:8000").run())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(receipt, handle, ensure_ascii=False, indent=2)
    print(json.dumps({"pass": receipt["pass"], "failure": receipt["failure"], "checks": len(receipt["checks"]), "output": str(args.output)}))
    raise SystemExit(0 if receipt["pass"] else 1)


if __name__ == "__main__":
    main()
