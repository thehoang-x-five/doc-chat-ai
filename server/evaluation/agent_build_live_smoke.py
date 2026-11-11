"""Real loopback HTTP smoke with disposable identities and exact-ID cleanup.

Run only after the serving API has loaded the additive Agent migration/source.
No ASGI transport, API doubles, real-user credentials, inbox access or model keys.
Passwords/JWTs stay in memory. Actual login creates valid RefreshToken sessions;
their effective lifetime is shortened to twenty minutes and cleanup revokes them.
This checks serving CRUD/isolation and empty-source policy, not live generation.
"""

from __future__ import annotations

import argparse
import asyncio
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import logging
from pathlib import Path
import secrets
import sys
from urllib.parse import urlparse
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx
from sqlalchemy import delete, func, select, update

from app.core.security import hash_password
from app.db.models import (
    AgentDefinition, AgentRun, Conversation, Document, RefreshToken,
    User, Workspace, WorkspaceUser,
)
from app.db.session import AsyncSessionLocal, async_engine


class SmokeFailure(RuntimeError):
    pass


class Smoke:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")
        self.run_id = uuid4().hex
        self.user_ids = [uuid4(), uuid4()]
        self.workspace_ids = [uuid4(), uuid4()]
        self.agent_ids = [uuid4(), uuid4(), uuid4()]
        self.emails = [f"agent-smoke-{self.run_id[:16]}-{index}@example.com" for index in range(2)]
        self.passwords = [secrets.token_urlsafe(30) + "A1!" for _ in range(2)]
        self.name = f"Synthetic Agent smoke {self.run_id}"
        self.checks: list[dict] = []
        self.seeded = False
        self.failure: str | None = None

    def check(self, name: str, passed: bool, **observed):
        # Callers pass counts/status/booleans only, never credentials or headers.
        self.checks.append({"check": name, "pass": bool(passed), "observed": observed})
        if not passed:
            raise SmokeFailure(name)

    async def request(self, client: httpx.AsyncClient, name: str, method: str,
                      path: str, expected: int = 200, **kwargs):
        response = await client.request(method, path, **kwargs)
        self.check(name, response.status_code == expected, status=response.status_code, expected=expected)
        return response.json() if response.content else None

    async def seed(self):
        async with AsyncSessionLocal() as db:
            for index, user_id in enumerate(self.user_ids):
                db.add(User(id=user_id, email=self.emails[index],
                            password_hash=hash_password(self.passwords[index]),
                            full_name=f"{self.name} account {index}", role_global="USER",
                            is_active=True, email_verified_at=datetime.now(timezone.utc)))
            await db.flush()
            for index, workspace_id in enumerate(self.workspace_ids):
                db.add(Workspace(id=workspace_id, name=f"{self.name} workspace {index}",
                                 owner_id=self.user_ids[0]))
            await db.flush()
            db.add_all([WorkspaceUser(workspace_id=workspace_id, user_id=self.user_ids[0], role="OWNER")
                        for workspace_id in self.workspace_ids])
            await db.commit()
        self.seeded = True
        self.check("synthetic_fixture_created", True, users=2, workspaces=2)

    async def authenticate(self, anonymous: httpx.AsyncClient):
        clients = []
        try:
            for index in range(2):
                payload = await self.request(anonymous, f"actual_login_{index}", "POST", "/api/v1/auth/login",
                                             json={"email": self.emails[index], "password": self.passwords[index]})
                token = payload.get("access_token")
                self.check(f"authenticated_identity_{index}",
                           bool(token) and payload.get("user", {}).get("id") == str(self.user_ids[index]))
                clients.append(httpx.AsyncClient(base_url=self.base_url,
                                                headers={"Authorization": f"Bearer {token}"},
                                                timeout=httpx.Timeout(240, connect=10)))
            # The service checks the RefreshToken row referenced by JWT sid on
            # every authenticated request. Shorten only these disposable users.
            expires = datetime.now(timezone.utc) + timedelta(minutes=20)
            async with AsyncSessionLocal() as db:
                await db.execute(update(RefreshToken).where(RefreshToken.user_id.in_(self.user_ids))
                                 .values(expires_at=expires))
                sessions = (await db.execute(select(RefreshToken).where(
                    RefreshToken.user_id.in_(self.user_ids), RefreshToken.revoked_at.is_(None),
                ))).scalars().all()
                self.check("sessions_are_service_issued_and_bounded", len(sessions) == 2 and all(
                    session.expires_at <= expires for session in sessions), active_sessions=len(sessions), ttl_minutes=20)
                await db.commit()
            return clients
        except BaseException:
            for client in clients:
                await client.aclose()
            raise

    async def create_conversation(self, owner: httpx.AsyncClient, workspace_id: UUID, label: str):
        result = await self.request(owner, f"create_{label}_conversation", "POST",
                                    f"/api/v1/chat/workspaces/{workspace_id}/conversations", expected=201,
                                    json={"title": f"{self.name} {label}"})
        return result["id"]

    async def agents(self, owner: httpx.AsyncClient, outsider: httpx.AsyncClient):
        scope = {"workspace_id": str(self.workspace_ids[0])}
        models = await self.request(owner, "actual_user_model_catalog", "GET", "/api/v1/models")
        catalog = await self.request(owner, "agent_catalog_served", "GET", "/api/v1/agents/catalog", params=scope)
        expected = {item["id"]: (item["name"], item["available"], item["availability_status"])
                    for item in models["models"] if item["type"] in {"text", "thinking"}}
        actual = {item["id"]: (item["name"], item["available"], item["availability_status"])
                  for item in catalog["models"]}
        self.check("agent_models_match_authenticated_catalog", actual == expected, models=len(actual))
        self.check("catalog_capabilities_and_feature_truth", len(catalog["capabilities"]) == 4
                   and catalog["features"].get("management") is True
                   and catalog["features"].get("direct_dispatch") is True
                   and catalog.get("dispatch_capabilities") == ["CoordinatorAgent"]
                   and catalog["features"].get("collaboration") is False,
                   capabilities=len(catalog["capabilities"]), direct_dispatch=True, collaboration=False)
        templates = {item["id"]: item for item in catalog["templates"]}
        bodies = []
        for index, capability in enumerate(["CoordinatorAgent", "MultimodalEvidenceAgent"]):
            template = templates[capability]
            body = {key: template[key] for key in ("description", "icon", "status", "config")}
            body["config"] = {**body["config"], "model": None, "temperature": 0.1 + index * 0.1,
                              "instructions": f"Synthetic smoke configuration {index}; use repository evidence."}
            body.update(id=str(self.agent_ids[index]), name=f"Synthetic Agent {index} {self.run_id[:8]}")
            created = await self.request(owner, f"create_auto_agent_{index}", "POST", "/api/v1/agents",
                                         expected=201, params=scope, json=body)
            self.check(f"persisted_auto_config_{index}", created["config"] == body["config"]
                       and created["current_revision"] == 1 and created["owner_id"] == str(self.user_ids[0]))
            bodies.append(body)
        listed = await self.request(owner, "list_two_agents", "GET", "/api/v1/agents", params=scope)
        self.check("two_distinct_definitions", listed["total"] == 2
                   and {row["id"] for row in listed["items"]} == {str(value) for value in self.agent_ids[:2]}
                   and bodies[0]["config"] != bodies[1]["config"])
        agent_path = f"/api/v1/agents/{self.agent_ids[0]}"
        reloaded = await self.request(owner, "reload_configuration", "GET", agent_path, params=scope)
        self.check("reload_preserves_config", reloaded["config"] == bodies[0]["config"])
        edited = {key: value for key, value in bodies[0].items() if key != "id"}
        edited["config"] = {**edited["config"], "instructions": "Synthetic revised evidence instruction."}
        edited["expected_revision"] = 1
        saved = await self.request(owner, "save_configuration_revision", "PUT", agent_path, params=scope, json=edited)
        self.check("revision_incremented", saved["current_revision"] == 2)
        await self.request(owner, "stale_config_revision_rejected", "PUT", agent_path, expected=409,
                           params=scope, json=edited)
        history = await self.request(owner, "read_immutable_revision_history", "GET", agent_path + "/revisions", params=scope)
        by_revision = {item["revision"]: item["snapshot"] for item in history["items"]}
        self.check("historical_configuration_preserved", history["total"] == 2
                   and by_revision[1]["config"] == bodies[0]["config"]
                   and by_revision[2]["config"] == edited["config"])
        await self.request(outsider, "nonmember_catalog_denied", "GET", "/api/v1/agents/catalog", expected=403, params=scope)
        await self.request(outsider, "nonmember_configuration_denied", "GET", agent_path, expected=403, params=scope)
        # Grant only this disposable account read access to the synthetic room;
        # verify that workspace membership does not reveal private Agent config.
        async with AsyncSessionLocal() as db:
            db.add(WorkspaceUser(workspace_id=self.workspace_ids[0], user_id=self.user_ids[1], role="VIEWER"))
            await db.commit()
        private_list = await self.request(outsider, "same_workspace_private_list", "GET", "/api/v1/agents", params=scope)
        self.check("other_owner_private_list_empty", private_list["total"] == 0 and private_list["items"] == [])
        await self.request(outsider, "other_owner_private_config_denied", "GET", agent_path, expected=404, params=scope)
        await self.request(outsider, "other_owner_revision_denied", "GET", agent_path + "/revisions", expected=404, params=scope)
        conversation = await self.create_conversation(owner, self.workspace_ids[0], "members")
        member_path = f"/api/v1/agents/conversations/{conversation}/members"
        members = []
        for index in range(2):
            members.append(await self.request(owner, f"invite_agent_{index}", "POST", member_path,
                                              expected=201, params=scope, json={"agent_id": str(self.agent_ids[index])}))
        visible = await self.request(outsider, "room_public_identity_for_viewer", "GET", member_path, params=scope)
        self.check("room_identity_does_not_disclose_config", visible["total"] == 2 and all(
            not {"config", "instructions", "model", "tool_ids", "owner_id"}.intersection(item)
            for item in visible["items"]))
        await self.direct_dispatch(owner, outsider, conversation, self.agent_ids[0], 2)
        await self.request(outsider, "viewer_cannot_invite", "POST", member_path, expected=403,
                           params=scope, json={"agent_id": str(self.agent_ids[0])})
        first_member = member_path + f"/{self.agent_ids[0]}"
        removed = await self.request(owner, "remove_room_agent", "PUT", first_member, params=scope,
                                     json={"expected_version": members[0]["version"], "status": "removed"})
        await self.request(owner, "stale_membership_rejected", "PUT", first_member, expected=409, params=scope,
                           json={"expected_version": members[0]["version"], "status": "active"})
        await self.request(owner, "removed_membership_requires_explicit_reactivation", "POST", member_path,
                           expected=409, params=scope, json={"agent_id": str(self.agent_ids[0])})
        reactivated = await self.request(owner, "reactivate_current_membership", "PUT", first_member, params=scope,
                                         json={"expected_version": removed["version"], "status": "active"})
        disabled = await self.request(owner, "disable_agent", "PUT", agent_path, params=scope,
                                      json={**edited, "expected_revision": 2, "status": "disabled"})
        await self.request(owner, "remove_disabled_membership", "PUT", first_member, params=scope,
                           json={"expected_version": reactivated["version"], "status": "removed"})
        await self.request(owner, "disabled_agent_cannot_be_invited", "POST", member_path, expected=409,
                           params=scope, json={"agent_id": str(self.agent_ids[0])})
        for index, revision in [(0, disabled["current_revision"]), (1, 1)]:
            await self.request(owner, f"soft_delete_agent_{index}", "DELETE", f"/api/v1/agents/{self.agent_ids[index]}",
                               expected=204, params={**scope, "expected_revision": revision})
        await self.request(owner, "deleted_definition_hidden", "GET", agent_path, expected=404, params=scope)
        remaining = await self.request(owner, "deleted_definitions_not_listed", "GET", "/api/v1/agents", params=scope)
        self.check("agent_list_empty_after_delete", remaining["total"] == 0)
        history = await self.request(owner, "deleted_agent_history_retained", "GET", agent_path + "/revisions", params=scope)
        self.check("delete_preserves_initial_revision", any(
            item["revision"] == 1 and item["snapshot"]["config"] == bodies[0]["config"] for item in history["items"]))
        removed_members = await self.request(owner, "deleted_room_identities_retained", "GET", member_path,
                                             params={**scope, "include_removed": "true"})
        self.check("deleted_agents_removed_from_room", len(removed_members["items"]) == 2 and all(
            item["status"] == "removed" and item["agent_status"] == "deleted" for item in removed_members["items"]))

    async def direct_dispatch(self, owner, outsider, conversation, agent_id, revision):
        body = {"question": "Explain alpha using repository evidence.", "workspace_id": str(self.workspace_ids[0]),
                "conversation_id": conversation, "agent_id": str(agent_id), "agent_revision": revision,
                "execution_mode": "fast", "agent_variant": "p0"}
        await self.request(owner, "direct_missing_revision_rejected", "POST", "/api/v1/chat/stream", expected=422,
                           json={key: value for key, value in body.items() if key != "agent_revision"})
        await self.request(owner, "direct_unknown_agent_buffered_is_404_not_503", "POST", f"/api/v1/chat/conversations/{conversation}/messages",
                           expected=404, json={"content": "Invalid target must not save a turn.", "agent_id": str(uuid4()), "agent_revision": 1})
        for actor, client in [("owner", owner), ("foreign", outsider)]:
            response = await client.post("/api/v1/chat/stream", json=body)
            self.check(f"direct_{actor}_stream_http", response.status_code == 200, status=response.status_code)
            events, kind = [], ""
            for line in response.text.splitlines():
                if line.startswith("event:"):
                    kind = line[6:].strip()
                elif line.startswith("data:"):
                    events.append((kind, json.loads(line[5:].strip())))
            errors = [data for event, data in events if event == "error"]
            if actor == "foreign":
                self.check("direct_other_owner_cannot_execute_private_agent", any(item.get("code") == "AGENT_DISPATCH_REJECTED" for item in errors)
                           and not any(event == "saved" for event, _ in events))
            else:
                metadata = next((data for event, data in events if event == "metadata"), {})
                self.check("direct_owner_uses_verified_p3_and_saved_identity", not errors and metadata.get("agent_status") == "refused"
                           and metadata.get("responding_agent", {}).get("id") == str(agent_id)
                           and metadata.get("responding_agent", {}).get("revision") == revision
                           and metadata.get("agent_variant") == "p3" and metadata.get("source_constraint") == "source_only"
                           and sum(event == "saved" for event, _ in events) == 1)
                self.check("direct_public_events_do_not_contain_private_config", "Synthetic revised evidence instruction." not in response.text)
        history = await self.request(owner, "direct_reload_message_history", "GET", f"/api/v1/chat/conversations/{conversation}/messages")
        assistants = [item for item in history["items"] if item["role"] == "assistant"]
        self.check("direct_reload_preserves_one_author", len(assistants) == 1 and assistants[0]["message_metadata"].get("responding_agent", {}).get("id") == str(agent_id))
        async with AsyncSessionLocal() as db:
            runs = list((await db.scalars(select(AgentRun).where(AgentRun.conversation_id == UUID(conversation)))).all())
            self.check("direct_private_run_snapshot_persisted", len(runs) == 1
                       and runs[0].state_json["execution_context"]["agent_snapshot"]["revision"] == revision)
        sent = await self.request(owner, "direct_buffered_send", "POST", f"/api/v1/chat/conversations/{conversation}/messages",
                                  expected=201, json={"content": "Explain beta using repository evidence.", "agent_id": str(agent_id), "agent_revision": revision})
        self.check("direct_buffered_send_persists_author", sent["assistant_message"]["message_metadata"].get("responding_agent", {}).get("id") == str(agent_id))
        edit = await owner.put(f"/api/v1/chat/conversations/{conversation}/messages/{sent['user_message']['id']}/edit",
                               json={"content": "Explain gamma using repository evidence.", "agent_id": str(agent_id), "agent_revision": revision})
        self.check("direct_edit_stream_success", edit.status_code == 200 and 'event: error' not in edit.text
                   and 'event: saved' in edit.text and str(agent_id) in edit.text)
        reloaded = await self.request(owner, "direct_edit_reload", "GET", f"/api/v1/chat/conversations/{conversation}/messages")
        replies = [item for item in reloaded["items"] if item["role"] == "assistant"]
        self.check("direct_edit_replaces_branch_and_preserves_author", len(replies) == 2
                   and all(item["message_metadata"].get("responding_agent", {}).get("id") == str(agent_id) for item in replies))

    async def source_policy(self, owner: httpx.AsyncClient):
        workspace_id = self.workspace_ids[1]
        conversation = await self.create_conversation(owner, workspace_id, "empty-source")
        async with AsyncSessionLocal() as db:
            count = await db.scalar(select(func.count()).select_from(Document).where(Document.workspace_id == workspace_id))
        self.check("dedicated_source_workspace_is_empty", count == 0, documents=count)
        body = {"question": "Chỉ dựa vào học liệu trong kho: giải thích chủ đề alpha.",
                "workspace_id": str(workspace_id), "conversation_id": conversation,
                "source_constraint": "source_only", "execution_mode": "fast", "agent_variant": "p0"}
        await self.request(owner, "source_only_image_generation_rejected", "POST", "/api/v1/chat/stream", expected=422,
                           json={**body, "image_generation_mode": True})
        await self.request(owner, "source_only_attachment_rejected", "POST", "/api/v1/chat/stream", expected=422,
                           json={**body, "has_image": True})
        for flag in ("rag_only", "llm_only"):
            await self.request(owner, f"legacy_{flag}_stream_rejected", "POST", "/api/v1/chat/stream", expected=422,
                               json={**body, flag: False})
            await self.request(owner, f"legacy_{flag}_send_rejected", "POST",
                               f"/api/v1/chat/conversations/{conversation}/messages", expected=422,
                               json={"content": "Synthetic invalid request", flag: False})
            await self.request(owner, f"legacy_{flag}_edit_rejected", "PUT",
                               f"/api/v1/chat/conversations/{conversation}/messages/{uuid4()}/edit", expected=422,
                               json={"content": "Synthetic invalid request", flag: False})
        events = []
        event_name = ""
        received = 0
        async with owner.stream("POST", "/api/v1/chat/stream", json=body) as response:
            self.check("source_only_real_sse_http", response.status_code == 200, status=response.status_code)
            async for line in response.aiter_lines():
                received += len(line)
                if received > 2_000_000 or len(events) > 1000:
                    raise SmokeFailure("bounded_sse_response")
                if line.startswith("event:"):
                    event_name = line[6:].strip()
                elif line.startswith("data:"):
                    events.append((event_name, json.loads(line[5:].strip())))
        kinds = Counter(kind for kind, _ in events)
        errors = [data.get("code", "UNKNOWN") for kind, data in events if kind == "error"]
        self.check("source_only_sse_completed_without_error", not errors and kinds["done"] == 1 and kinds["saved"] == 1,
                   event_counts=dict(kinds), error_codes=errors)
        metadata = next(data for kind, data in reversed(events) if kind == "metadata")
        content = "".join(data.get("content", "") for kind, data in events if kind == "token")
        self.check("empty_source_truthful_refusal", metadata.get("agent_status") == "refused"
                   and "chưa có đủ bằng chứng" in content and "[1]" not in content
                   and not metadata.get("citations") and metadata.get("source_constraint") == "source_only"
                   and metadata.get("agent_variant") == "p3", citation_count=len(metadata.get("citations") or []))
        history = await self.request(owner, "reload_saved_source_only_history", "GET",
                                     f"/api/v1/chat/conversations/{conversation}/messages", params={"include_citations": "true"})
        assistants = [item for item in history["items"] if item["role"] == "assistant"]
        self.check("source_only_metadata_persists", len(assistants) == 1
                   and assistants[0]["message_metadata"].get("source_constraint") == "source_only"
                   and assistants[0]["message_metadata"].get("agent_status") == "refused"
                   and not assistants[0]["citations"], assistants=len(assistants))
        async with AsyncSessionLocal() as db:
            runs = (await db.execute(select(AgentRun).where(AgentRun.workspace_id == workspace_id,
                                                          AgentRun.user_id == self.user_ids[0]))).scalars().all()
            self.check("source_only_run_policy_persists", len(runs) == 1 and runs[0].status == "refused"
                       and runs[0].state_json["execution_context"].get("source_constraint") == "source_only"
                       and runs[0].state_json["execution_context"].get("policy_version") == "source-constraint:v1",
                       runs=len(runs))

    async def cleanup(self):
        if not self.seeded:
            return
        async with AsyncSessionLocal() as db:
            users = (await db.execute(select(User).where(User.id.in_(self.user_ids)))).scalars().all()
            workspaces = (await db.execute(select(Workspace).where(Workspace.id.in_(self.workspace_ids)))).scalars().all()
            if ({item.id: item.email for item in users} != dict(zip(self.user_ids, self.emails))
                    or len(workspaces) != 2 or any(item.owner_id != self.user_ids[0]
                                                 or not item.name.startswith(self.name) for item in workspaces)):
                raise SmokeFailure("cleanup_fixture_identity_mismatch")
            await db.execute(update(RefreshToken).where(RefreshToken.user_id.in_(self.user_ids))
                             .values(revoked_at=datetime.now(timezone.utc)))
            await db.execute(delete(AgentRun).where(AgentRun.workspace_id.in_(self.workspace_ids),
                                                    AgentRun.user_id.in_(self.user_ids)))
            await db.execute(delete(Conversation).where(Conversation.workspace_id.in_(self.workspace_ids)))
            await db.execute(delete(AgentDefinition).where(AgentDefinition.id.in_(self.agent_ids),
                                                           AgentDefinition.owner_id == self.user_ids[0],
                                                           AgentDefinition.workspace_id.in_(self.workspace_ids)))
            await db.execute(delete(Workspace).where(Workspace.id.in_(self.workspace_ids), Workspace.owner_id == self.user_ids[0]))
            await db.execute(delete(RefreshToken).where(RefreshToken.user_id.in_(self.user_ids)))
            await db.execute(delete(User).where(User.id.in_(self.user_ids), User.email.in_(self.emails)))
            await db.commit()
            remaining_users = await db.scalar(select(func.count()).select_from(User).where(User.id.in_(self.user_ids)))
            remaining_spaces = await db.scalar(select(func.count()).select_from(Workspace).where(Workspace.id.in_(self.workspace_ids)))
            self.check("exact_synthetic_fixture_cleanup", remaining_users == 0 and remaining_spaces == 0,
                       users_remaining=remaining_users, workspaces_remaining=remaining_spaces)

    async def run(self):
        clients = []
        started = datetime.now(timezone.utc)
        try:
            async with httpx.AsyncClient(base_url=self.base_url, timeout=30) as anonymous:
                schema = await self.request(anonymous, "real_serving_openapi", "GET", "/openapi.json")
                self.check("serving_source_and_agent_contract_loaded", "/api/v1/agents" in schema.get("paths", {})
                           and "source_constraint" in schema.get("components", {}).get("schemas", {})
                           .get("ChatStreamRequest", {}).get("properties", {}))
                await self.seed()
                clients = await self.authenticate(anonymous)
            await self.agents(*clients)
            await self.source_policy(clients[0])
        except BaseException as exc:
            self.failure = str(exc) if isinstance(exc, SmokeFailure) else type(exc).__name__
            if not isinstance(exc, SmokeFailure):
                self.checks.append({"check": "unexpected_runtime_error", "pass": False,
                                    "observed": {"exception_type": type(exc).__name__}})
        finally:
            for client in clients:
                await client.aclose()
            try:
                await self.cleanup()
            except BaseException as exc:
                self.failure = self.failure or "cleanup_failed"
                self.checks.append({"check": "cleanup_failed", "pass": False,
                                    "observed": {"exception_type": type(exc).__name__}})
            await async_engine.dispose()
            self.passwords.clear()
        return {
            "run_id": self.run_id, "started_at": started.isoformat(),
            "finished_at": datetime.now(timezone.utc).isoformat(), "base_url": self.base_url,
            "scope": "Real serving HTTP, real PostgreSQL, disposable synthetic accounts; no live model generation claim",
            "pass": self.failure is None, "failure": self.failure, "checks": self.checks,
            "synthetic_user_ids": [str(value) for value in self.user_ids],
            "synthetic_workspace_ids": [str(value) for value in self.workspace_ids],
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--output", type=Path, help="Write a new receipt; existing files are never overwritten")
    args = parser.parse_args()
    parsed = urlparse(args.base_url)
    if (parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or parsed.port != 8000
            or parsed.username or parsed.password or parsed.path not in {"", "/"} or parsed.query or parsed.fragment):
        parser.error("Only the real local API at http://127.0.0.1:8000 is allowed")
    if args.output and args.output.exists():
        parser.error("Receipt exists; use a new path to preserve the previous run")
    logging.basicConfig(level=logging.WARNING)
    result = asyncio.run(Smoke(args.base_url).run())
    content = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(content + "\n")
    print(content)
    raise SystemExit(0 if result["pass"] else 1)


if __name__ == "__main__":
    main()
