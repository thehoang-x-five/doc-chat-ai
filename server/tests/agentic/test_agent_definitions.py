"""Agent CRUD/security/concurrency tests with real isolated PostgreSQL storage."""

import asyncio
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import delete, select, update
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.api.deps import get_current_user, get_db
from app.api.v1.agents import router
from app.db.models import (
    AgentConfigRevision, AgentDefinition, Conversation, ConversationAgentMembership, User, Workspace, WorkspaceUser,
)
from app.db.session import AsyncSessionLocal
from app.schemas.agents import AgentCreate
from app.services.agentic import definitions

REAL_MODEL_CATALOG = definitions.model_catalog


@pytest_asyncio.fixture
async def agent_scope(monkeypatch):
    user_ids = [uuid4() for _ in range(4)]
    workspace_ids = [uuid4(), uuid4()]
    conversation_id = uuid4()
    async with AsyncSessionLocal() as db:
        db.add_all([User(id=value, email=f"agent-build-{value}@example.test", password_hash="unused") for value in user_ids])
        await db.flush()
        db.add_all([Workspace(id=value, name="Agent test", owner_id=user_ids[0]) for value in workspace_ids])
        await db.flush()
        db.add_all([
            WorkspaceUser(workspace_id=workspace_ids[0], user_id=user_ids[index], role=role)
            for index, role in enumerate(["OWNER", "EDITOR", "VIEWER"])
        ])
        db.add(WorkspaceUser(workspace_id=workspace_ids[1], user_id=user_ids[0], role="OWNER"))
        db.add(Conversation(id=conversation_id, workspace_id=workspace_ids[0], created_by=user_ids[0], title="Agent room"))
        await db.commit()

    model_calls = []

    async def provider_catalog(db, user_id):
        model_calls.append(user_id)
        return [{"id": "fixture-text", "name": "Scoped fixture model", "available": True,
                 "availability_status": "listed_unverified"},
                {"id": "fixture-disabled", "name": "Disabled fixture", "available": False,
                 "availability_status": "no_quota"}]

    monkeypatch.setattr(definitions, "model_catalog", provider_catalog)
    app = FastAPI()
    app.include_router(router)
    current = {"id": user_ids[0]}

    async def database():
        async with AsyncSessionLocal() as db:
            yield db

    app.dependency_overrides[get_db] = database
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=current["id"])
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield SimpleNamespace(client=client, users=user_ids, workspaces=workspace_ids,
                              conversation=conversation_id, current=current, models=model_calls,
                              query={"workspace_id": str(workspace_ids[0])})
    async with AsyncSessionLocal() as db:
        # Erasure cascades must remain possible despite revision immutability.
        await db.execute(delete(Workspace).where(Workspace.id.in_(workspace_ids)))
        await db.execute(delete(User).where(User.id.in_(user_ids)))
        await db.commit()


def body(**changes):
    return {"id": str(uuid4()), "name": "Evidence helper", "description": "Private assistant",
            "icon": "search", "status": "enabled", "config": {
                "capability": "MultimodalEvidenceAgent", "instructions": "Private instruction; never publish.",
                "model": None, "temperature": 0.2, "max_output_tokens": 1600,
                "tool_ids": ["search_semantic_evidence:v2"],
            }, **changes}


async def create(scope, value=None):
    response = await scope.client.post("/agents", params=scope.query, json=value or body())
    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.asyncio
async def test_crud_retry_revision_clone_soft_delete_and_history(agent_scope):
    scope = agent_scope
    value = body()
    first = await create(scope, value)
    replay = await create(scope, value)
    assert replay == first
    changed_retry = await scope.client.post("/agents", params=scope.query, json={**value, "name": "Other"})
    assert changed_retry.status_code == 409
    saved = await scope.client.put(f"/agents/{first['id']}", params=scope.query,
                                  json={**value, "expected_revision": 1, "name": "Renamed", "id": value["id"]})
    assert saved.status_code == 422  # Update has no create request ID.
    write = {key: val for key, val in value.items() if key != "id"}
    write.update(name="Renamed", expected_revision=1)
    saved = await scope.client.put(f"/agents/{first['id']}", params=scope.query, json=write)
    assert saved.status_code == 200, saved.text
    assert saved.json()["current_revision"] == 2
    stale = await scope.client.put(f"/agents/{first['id']}", params=scope.query, json=write)
    assert stale.status_code == 409
    history = (await scope.client.get(f"/agents/{first['id']}/revisions", params=scope.query)).json()
    assert history["total"] == 2
    assert [item["snapshot"]["name"] for item in history["items"]] == ["Renamed", value["name"]]
    from app.schemas.agents import AgentConfig
    assert history["items"][1]["snapshot"]["config"] == AgentConfig.model_validate(value["config"]).model_dump(mode="json")
    clone_body = {"id": str(uuid4()), "name": "A separate helper", "expected_revision": 2}
    clone = await scope.client.post(f"/agents/{first['id']}/clone", params=scope.query, json=clone_body)
    assert clone.status_code == 201, clone.text
    cloned = clone.json()
    assert cloned["id"] != first["id"] and cloned["config"] == first["config"]
    replay_clone = await scope.client.post(f"/agents/{first['id']}/clone", params=scope.query, json=clone_body)
    assert replay_clone.status_code == 201 and replay_clone.json()["id"] == cloned["id"]
    page = (await scope.client.get("/agents", params={**scope.query, "limit": 1, "offset": 1})).json()
    assert page["total"] == 2 and len(page["items"]) == 1
    denied_delete = await scope.client.delete(f"/agents/{first['id']}", params={**scope.query, "expected_revision": 1})
    assert denied_delete.status_code == 409
    removed = await scope.client.delete(f"/agents/{first['id']}", params={**scope.query, "expected_revision": 2})
    assert removed.status_code == 204
    assert (await scope.client.delete(f"/agents/{first['id']}", params={**scope.query, "expected_revision": 2})).status_code == 204
    assert (await scope.client.get(f"/agents/{first['id']}", params=scope.query)).status_code == 404
    retained = (await scope.client.get(f"/agents/{first['id']}/revisions", params=scope.query)).json()
    assert retained["total"] == 3 and retained["items"][0]["snapshot"]["deleted"] is True
    assert (await scope.client.get(f"/agents/{cloned['id']}", params=scope.query)).status_code == 200
    replay_after_deleted_source = await scope.client.post(f"/agents/{first['id']}/clone", params=scope.query, json=clone_body)
    assert replay_after_deleted_source.status_code == 201
    assert replay_after_deleted_source.json()["id"] == cloned["id"]
    changed_clone_retry = await scope.client.post(f"/agents/{first['id']}/clone", params=scope.query,
                                                json={**clone_body, "name": "Conflicting clone"})
    assert changed_clone_retry.status_code == 409


@pytest.mark.asyncio
async def test_owner_private_scopes_roles_and_revocation(agent_scope):
    scope = agent_scope
    first = await create(scope)
    scope.current["id"] = scope.users[1]  # Another editor in the same shared workspace.
    assert (await scope.client.get("/agents", params=scope.query)).json()["total"] == 0
    for path in [f"/agents/{first['id']}", f"/agents/{first['id']}/revisions"]:
        assert (await scope.client.get(path, params=scope.query)).status_code == 404
    assert (await scope.client.post(f"/agents/conversations/{scope.conversation}/members",
                                   params=scope.query, json={"agent_id": first["id"]})).status_code == 404
    scope.current["id"] = scope.users[2]
    assert (await scope.client.post("/agents", params=scope.query, json=body())).status_code == 403
    scope.current["id"] = scope.users[3]
    assert (await scope.client.get("/agents/catalog", params=scope.query)).status_code == 403
    scope.current["id"] = scope.users[0]
    wrong_workspace = {"workspace_id": str(scope.workspaces[1])}
    assert (await scope.client.get(f"/agents/{first['id']}", params=wrong_workspace)).status_code == 404
    async with AsyncSessionLocal() as db:
        await db.execute(update(WorkspaceUser).where(WorkspaceUser.user_id == scope.users[0],
                                                   WorkspaceUser.workspace_id == scope.workspaces[0]).values(role="VIEWER"))
        await db.commit()
    assert (await scope.client.get(f"/agents/{first['id']}", params=scope.query)).status_code == 200
    assert (await scope.client.delete(f"/agents/{first['id']}", params={**scope.query, "expected_revision": 1})).status_code == 403
    async with AsyncSessionLocal() as db:
        await db.execute(delete(WorkspaceUser).where(WorkspaceUser.user_id == scope.users[0],
                                                   WorkspaceUser.workspace_id == scope.workspaces[0]))
        await db.commit()
    assert (await scope.client.get(f"/agents/{first['id']}", params=scope.query)).status_code == 403


@pytest.mark.asyncio
async def test_membership_public_identity_cas_disabled_and_deleted(agent_scope):
    scope = agent_scope
    first = await create(scope)
    path = f"/agents/conversations/{scope.conversation}/members"
    response = await scope.client.post(path, params=scope.query, json={"agent_id": first["id"]})
    assert response.status_code == 201, response.text
    member = response.json()
    assert member["version"] == 1 and "config" not in member and "owner_id" not in member
    assert (await scope.client.post(path, params=scope.query, json={"agent_id": first["id"]})).json() == member
    scope.current["id"] = scope.users[2]
    public = await scope.client.get(path, params=scope.query)
    assert public.status_code == 200 and public.json()["total"] == 1
    assert "Private instruction" not in public.text
    assert (await scope.client.put(f"{path}/{first['id']}", params=scope.query,
                                  json={"expected_version": 1, "status": "removed"})).status_code == 403
    scope.current["id"] = scope.users[0]
    removed = await scope.client.put(f"{path}/{first['id']}", params=scope.query,
                                   json={"expected_version": 1, "status": "removed"})
    assert removed.status_code == 200 and removed.json()["version"] == 2
    assert (await scope.client.put(f"{path}/{first['id']}", params=scope.query,
                                  json={"expected_version": 1, "status": "active"})).status_code == 409
    assert (await scope.client.get(path, params=scope.query)).json()["total"] == 0
    assert (await scope.client.post(path, params=scope.query, json={"agent_id": first["id"]})).status_code == 409
    active = await scope.client.put(f"{path}/{first['id']}", params=scope.query,
                                  json={"expected_version": 2, "status": "active"})
    assert active.status_code == 200 and active.json()["version"] == 3
    write = {key: first[key] for key in ["name", "description", "icon", "status", "config"]}
    write.update(status="disabled", expected_revision=1)
    assert (await scope.client.put(f"/agents/{first['id']}", params=scope.query, json=write)).status_code == 200
    assert (await scope.client.post(path, params=scope.query, json={"agent_id": first["id"]})).status_code == 409
    assert (await scope.client.delete(f"/agents/{first['id']}", params={**scope.query, "expected_revision": 2})).status_code == 204
    archived = (await scope.client.get(path, params={**scope.query, "include_removed": True})).json()
    assert archived["items"][0]["agent_status"] == "deleted"
    assert archived["items"][0]["status"] == "removed" and archived["items"][0]["version"] == 4


@pytest.mark.asyncio
async def test_simultaneous_create_and_revision_update_are_serialized(agent_scope):
    scope = agent_scope
    value = body()
    responses = await asyncio.gather(*[
        scope.client.post("/agents", params=scope.query, json=value) for _ in range(3)
    ])
    assert [item.status_code for item in responses] == [201, 201, 201]
    assert {item.json()["current_revision"] for item in responses} == {1}
    write = {key: val for key, val in value.items() if key != "id"}
    saves = await asyncio.gather(*[
        scope.client.put(f"/agents/{value['id']}", params=scope.query,
                         json={**write, "name": f"Writer {index}", "expected_revision": 1}) for index in range(2)
    ])
    assert sorted(item.status_code for item in saves) == [200, 409]
    history = (await scope.client.get(f"/agents/{value['id']}/revisions", params=scope.query)).json()
    assert history["total"] == 2
    conflict_id = str(uuid4())
    conflicting = await asyncio.gather(*[
        scope.client.post("/agents", params=scope.query, json=body(id=conflict_id, name=f"Choice {index}"))
        for index in range(2)
    ])
    assert sorted(item.status_code for item in conflicting) == [201, 409]


@pytest.mark.asyncio
async def test_catalog_model_scope_and_invalid_manual_selections(agent_scope):
    scope = agent_scope
    response = await scope.client.get("/agents/catalog", params=scope.query)
    assert response.status_code == 200
    data = response.json()
    assert data["features"] == {"management": True, "direct_dispatch": True, "conversation_membership": True, "collaboration": True}
    assert set(data["dispatch_capabilities"]) == {"AssistantAgent", "CoordinatorAgent", "MultimodalEvidenceAgent", "LearningDecisionAgent", "CriticVerificationAgent"}
    assert {item["config"]["capability"] for item in data["templates"]} == set(data["dispatch_capabilities"])
    from app.schemas.agents import AgentWrite
    for template in data["templates"]:
        AgentWrite.model_validate({key: value for key, value in template.items() if key != "id"})
        assert len(template["config"]["tool_ids"]) <= 16
        assert "create_document_file:v1" not in template["config"]["tool_ids"]
    assistant = next(item for item in data["capabilities"] if item["id"] == "AssistantAgent")
    assert "create_document_file:v1" in assistant["tool_ids"]
    assert scope.models == [scope.users[0]]
    for model in ["not-registered", "fixture-disabled", "image-generator"]:
        value = body()
        value["config"]["model"] = model
        assert (await scope.client.post("/agents", params=scope.query, json=value)).status_code == 422
    value = body()
    value["config"]["model"] = "fixture-text"
    first = await create(scope, value)
    assert first["config"]["model"] == "fixture-text"
    assert all(caller == scope.users[0] for caller in scope.models)


@pytest.mark.asyncio
async def test_model_discovery_uses_authenticated_user_and_filters_image_models(agent_scope, monkeypatch):
    from app.api.v1 import models as models_api

    calls = []

    async def user_models(*, user, db, refresh):
        calls.append((user.id, refresh))
        return SimpleNamespace(models=[
            SimpleNamespace(id="own-text", name="Own text", type="text", available=True, availability_status="listed_unverified"),
            SimpleNamespace(id="own-reasoning", name="Own reasoning", type="thinking", available=False, availability_status="no_quota"),
            SimpleNamespace(id="image-only", name="Image only", type="image", available=True, availability_status="listed_unverified"),
        ])

    monkeypatch.setattr(models_api, "list_all_models", user_models)
    async with AsyncSessionLocal() as db:
        result = await REAL_MODEL_CATALOG(db, agent_scope.users[1])
    assert calls == [(agent_scope.users[1], False)]
    assert [item["id"] for item in result] == ["own-text", "own-reasoning"]
    assert result[1]["available"] is False


@pytest.mark.asyncio
async def test_saved_manual_model_survives_quota_loss_and_create_retry(agent_scope, monkeypatch):
    scope = agent_scope
    value = body()
    value["config"]["model"] = "fixture-text"
    first = await create(scope, value)

    async def quota_exhausted(db, user_id):
        return [{"id": "fixture-text", "name": "Scoped fixture", "available": False, "availability_status": "no_quota"}]

    monkeypatch.setattr(definitions, "model_catalog", quota_exhausted)
    replay = await scope.client.post("/agents", params=scope.query, json=value)
    assert replay.status_code == 201 and replay.json()["id"] == first["id"]
    write = {key: val for key, val in value.items() if key != "id"}
    saved = await scope.client.put(f"/agents/{first['id']}", params=scope.query,
                                  json={**write, "name": "Still selected", "expected_revision": 1})
    assert saved.status_code == 200 and saved.json()["config"]["model"] == "fixture-text"


@pytest.mark.asyncio
async def test_database_revisions_immutable_and_tenant_foreign_keys(agent_scope):
    scope = agent_scope
    first = await create(scope)
    async with AsyncSessionLocal() as db:
        revision = await db.scalar(select(AgentConfigRevision).where(AgentConfigRevision.agent_id == first["id"]))
        with pytest.raises(DBAPIError):
            async with db.begin_nested():
                await db.execute(update(AgentConfigRevision).where(AgentConfigRevision.id == revision.id)
                                 .values(snapshot_json={"forged": True}))
        with pytest.raises(DBAPIError):
            async with db.begin_nested():
                await db.execute(delete(AgentConfigRevision).where(AgentConfigRevision.id == revision.id))
        with pytest.raises(IntegrityError):
            async with db.begin_nested():
                db.add(AgentConfigRevision(agent_id=first["id"], workspace_id=scope.workspaces[1],
                                           revision=2, snapshot_json={}, created_by=scope.users[0]))
                await db.flush()
        with pytest.raises(IntegrityError):
            async with db.begin_nested():
                db.add(ConversationAgentMembership(conversation_id=scope.conversation, agent_id=first["id"],
                                                   workspace_id=scope.workspaces[1], status="active", version=1))
                await db.flush()
        assert (await db.scalar(select(AgentDefinition).where(AgentDefinition.id == first["id"]))).current_revision == 1


@pytest.mark.parametrize("changes", [
    {"name": "   "}, {"icon": "https://external.test/avatar.svg"}, {"owner_id": str(uuid4())},
    {"config": {"capability": "arbitrary-handler"}},
    {"config": {"capability": "CoordinatorAgent", "tool_ids": ["search_semantic_evidence:v2"]}},
    {"config": {"capability": "MultimodalEvidenceAgent", "tool_ids": ["execute-code:v1"]}},
    {"config": {"capability": "MultimodalEvidenceAgent", "tool_ids": ["search_semantic_evidence:v2"] * 2}},
    {"config": {"temperature": float("inf")}}, {"config": {"temperature": -0.1}},
    {"config": {"max_output_tokens": True}}, {"config": {"max_output_tokens": 8001}},
    {"config": {"instructions": "x" * 12001}}, {"config": {"tool_url": "https://external.test/tool"}},
    {"config": {"api_key": "never-accepted"}}, {"status": "active"},
])
def test_strict_configuration_schema(changes):
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        AgentCreate.model_validate(body(**changes))
