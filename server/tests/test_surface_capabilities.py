"""Readiness discovery is never an execution grant or a model/provider call."""
from dataclasses import FrozenInstanceError
from types import SimpleNamespace
from uuid import uuid4

import httpx
import pytest
from fastapi import FastAPI, HTTPException

from app.services.conversation.surface_capabilities import (
    SURFACES, capability_catalog, supports_input_media,
)


def test_catalog_is_a_detached_readiness_snapshot_not_an_effective_grant():
    value = capability_catalog()
    assert value["scope"] == "adapter_readiness"
    assert value["authorization_evaluated"] is False
    assert set(value["surfaces"]) == {"chat", "agent", "group", "notebook"}
    assert {row["text"] for row in value["surfaces"].values()} == {"connected"}
    value["surfaces"]["agent"]["vision"] = "not_connected"
    assert capability_catalog()["surfaces"]["agent"]["vision"] == "connected"


@pytest.mark.parametrize("surface,supported", [("chat", True), ("agent", True), ("group", True), ("notebook", True)])
def test_media_admission_uses_connected_adapter_not_target_matrix(surface, supported):
    assert supports_input_media(surface) is supported


def test_profiles_are_immutable_and_missing_surfaces_never_fall_back_to_chat():
    with pytest.raises(TypeError):
        SURFACES["agent"] = SURFACES["chat"]
    with pytest.raises(FrozenInstanceError):
        SURFACES["agent"].vision = "connected"
    with pytest.raises(KeyError):
        supports_input_media("unknown")


def test_separate_workflows_and_partial_verification_are_not_declared_full_parity():
    value = capability_catalog()["surfaces"]
    assert value["notebook"]["study"] == "separate_workflow"
    assert value["notebook"]["retrieval"] == "bounded"
    assert value["notebook"]["citation_verification"] == "bounded"
    assert value["agent"]["files"] == "bounded"
    assert value["chat"]["deep_research"] == "bounded"
    assert all(row["web_research"] != "connected" for row in value.values())


@pytest.mark.asyncio
async def test_catalog_http_requires_auth_is_read_only_and_has_no_provider_side_effects(monkeypatch):
    from app.api.deps import get_current_user
    from app.api.v1.chat import router
    from app.services.infrastructure.ai_providers import manager

    def no_provider():
        pytest.fail("Readiness discovery must not initialize an AI provider")

    monkeypatch.setattr(manager, "get_ai_provider_manager", no_provider)
    app = FastAPI()
    app.include_router(router)

    async def denied():
        raise HTTPException(401, "Authentication required")

    app.dependency_overrides[get_current_user] = denied
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
        assert (await client.get("/chat/capabilities")).status_code == 401
        app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(id=uuid4())
        response = await client.get("/chat/capabilities")
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        assert response.json() == capability_catalog()
        assert (await client.post("/chat/capabilities", json={"grants": ["all"]})).status_code == 405
        assert (await client.get("/chat/capabilities")).json() == response.json()
