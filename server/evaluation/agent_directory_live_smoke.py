"""Loopback HTTP directory/Markdown smoke with disposable real login sessions."""
import argparse
import asyncio
import json
import logging
from pathlib import Path
import sys
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parent))
from agent_group_live_smoke import GroupSmoke


class DirectorySmoke(GroupSmoke):
    async def agents(self, owner, outsider):
        await super().agents(owner, outsider)
        scope = {"workspace_id": str(self.workspace_ids[0])}
        skill_id = str(uuid4())
        package = "---\nname: synthetic-review\ndescription: Disposable Markdown HTTP smoke\nmetadata:\n  tags: review\n---\n# Review\nCheck explicit facts without inferring mastery."
        value = {"id": skill_id, "markdown": package}
        created = await self.request(owner, "markdown_skill_create", "POST", "/api/v1/agents/skills", params=scope, expected=201, json=value)
        self.check("real_markdown_roundtrip", created["markdown"] == package and created["revision"] == 1 and not created["builtin"])
        await self.request(owner, "skill_retry", "POST", "/api/v1/agents/skills", params=scope, expected=201, json=value)
        listing = await self.request(outsider, "foreign_skill_directory", "GET", "/api/v1/agents/skills", params=scope)
        self.check("foreign_directory_has_no_private_skill", skill_id not in {item["id"] for item in listing["items"]})
        await self.request(outsider, "foreign_skill_read_denied", "GET", f"/api/v1/agents/skills/{skill_id}", params=scope, expected=409)
        group_id = str(uuid4())
        config = {"name": "Synthetic named group", "description": "Disposable collaboration directory smoke",
                  "enabled": True, "coordinator_id": str(self.agent_ids[0]), "skill_ids": [skill_id],
                  "document_ids": [], "memory": ["Shared synthetic memory"], "max_rounds": 2}
        body = {"id": group_id, "member_ids": [str(item) for item in self.agent_ids[:2]], **config}
        await self.request(owner, "atomic_group_create", "POST", "/api/v1/agents/groups", params=scope, expected=201, json=body)
        await self.request(owner, "atomic_group_retry", "POST", "/api/v1/agents/groups", params=scope, expected=201, json=body)
        groups = await self.request(owner, "group_directory", "GET", "/api/v1/agents/groups", params=scope)
        self.check("named_group_in_directory", any(item["conversation_id"] == group_id and item["name"] == config["name"] for item in groups["items"]))
        private = await self.request(outsider, "foreign_group_directory", "GET", "/api/v1/agents/groups", params=scope)
        self.check("group_directory_is_owner_private", private["total"] == 0)
        group_path = f"/api/v1/agents/conversations/{group_id}/group"
        await self.request(owner, "rename_group", "PUT", group_path, params=scope, json={**config, "name": "Renamed synthetic group", "expected_revision": 1})
        conversation = await self.request(owner, "renamed_conversation", "GET", f"/api/v1/chat/conversations/{group_id}")
        self.check("group_name_matches_chat_title", conversation["title"] == "Renamed synthetic group")
        agent_id = str(self.agent_ids[0])
        direct = await self.request(owner, "personal_agent_chat", "POST", f"/api/v1/agents/{agent_id}/conversations", expected=201,
                                    params=scope, json={"id": str(uuid4()), "expected_revision": 1})
        self.check("personal_chat_has_typed_target", direct["agent_id"] == agent_id and direct["agent_revision"] == 1)
        await self.request(owner, "markdown_skill_update", "PUT", f"/api/v1/agents/skills/{skill_id}", params=scope,
                           json={**value, "markdown": package + "\nCheck units.", "expected_revision": 1})
        await self.request(owner, "markdown_skill_stale_rejected", "PUT", f"/api/v1/agents/skills/{skill_id}", params=scope,
                           expected=409, json={**value, "expected_revision": 1})
        await self.request(owner, "markdown_skill_delete", "DELETE", f"/api/v1/agents/skills/{skill_id}", expected=204,
                           params={**scope, "expected_revision": 2})
        await self.request(owner, "deleted_skill_cannot_be_rebound", "PUT", group_path, expected=409,
                           params=scope, json={**config, "expected_revision": 2})
        agent = await self.request(owner, "preferences_read_agent", "GET", f"/api/v1/agents/{agent_id}", params=scope)
        write = {key: agent[key] for key in ("name", "description", "icon", "appearance", "status", "config")}
        write["config"] = {**write["config"], "reply_language": "en", "response_style": "step_by_step"}
        updated = await self.request(owner, "preferences_update_agent", "PUT", f"/api/v1/agents/{agent_id}", params=scope,
            json={**write, "expected_revision": agent["current_revision"]})
        self.check("language_style_and_grants_persist", updated["config"]["reply_language"] == "en"
            and updated["config"]["response_style"] == "step_by_step"
            and updated["config"]["tool_ids"] == agent["config"]["tool_ids"])
        await self.request(owner, "preferences_stale_revision_denied", "PUT", f"/api/v1/agents/{agent_id}", params=scope,
            expected=409, json={**write, "expected_revision": agent["current_revision"]})
        paused = await self.request(owner, "pause_agent", "PUT", f"/api/v1/agents/{agent_id}", params=scope,
            json={**write, "status": "disabled", "expected_revision": updated["current_revision"]})
        await self.request(owner, "paused_agent_cannot_start_chat", "POST", f"/api/v1/agents/{agent_id}/conversations", params=scope,
            expected=409, json={"id": str(uuid4()), "expected_revision": paused["current_revision"]})
        resumed = await self.request(owner, "enable_agent", "PUT", f"/api/v1/agents/{agent_id}", params=scope,
            json={**write, "expected_revision": paused["current_revision"]})
        self.check("enable_keeps_response_preferences", resumed["config"]["response_style"] == "step_by_step")
        saved = await self.request(owner, "group_appearance_save", "PUT", group_path, params=scope,
            json={**config, "skill_ids": [], "appearance": {"color": "#0369a1"}, "expected_revision": 2})
        self.check("group_appearance_roundtrip", saved["config"]["appearance"]["color"] == "#0369a1")
        await self.request(owner, "remote_group_avatar_denied", "PUT", group_path, params=scope, expected=422,
            json={**saved["config"], "appearance": {"image": "https://example.invalid/face.svg"}, "expected_revision": saved["revision"]})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Receipt already exists; choose a new path")
    logging.basicConfig(level=logging.WARNING)
    receipt = asyncio.run(DirectorySmoke("http://127.0.0.1:8000").run())
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(receipt, handle, ensure_ascii=False, indent=2)
    print(json.dumps({"pass": receipt["pass"], "failure": receipt["failure"], "checks": len(receipt["checks"]), "output": str(args.output)}))
    raise SystemExit(0 if receipt["pass"] else 1)


if __name__ == "__main__":
    main()
