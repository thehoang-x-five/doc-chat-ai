"""Real consent storage/ACLs and deterministic network/provider boundaries."""
import asyncio
import json
import socket
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from fastapi import HTTPException

from app.api.v1.web_research import router, ResearchConsent
from app.core.config import settings
from app.db.session import AsyncSessionLocal
from app.services.conversation import web_research as service
from app.services.conversation.web_fetch import public_ip, public_url, PinnedResolver, PageText, fetch_page
from app.services.infrastructure.redis_manager import get_redis
from tests.agentic.test_agent_definitions import agent_scope
from tests.agentic.test_independent_actors import actors, run, provider
from app.services.agentic.groups import AgentGroupRepository
from app.services.agentic.finalizer import AgenticResultFinalizer
from app.services.agents.critic_agent import CriticVerificationAgent
from app.services.agentic.contracts import VerificationResult


@pytest_asyncio.fixture
async def web_scope(agent_scope, monkeypatch):
    scope = agent_scope
    scope.client._transport.app.include_router(router)
    monkeypatch.setattr(settings, "WEB_RESEARCH_ENABLED", True)
    monkeypatch.setattr(settings, "WEB_RESEARCH_API_KEY", "fixture-not-a-real-key")
    monkeypatch.setattr(settings, "WEB_RESEARCH_ALLOWED_DOMAINS", "")
    search = AsyncMock(return_value=[{"url": "https://example.com/source", "title": "Public source"}])
    fetch = AsyncMock(return_value=("https://example.com/source", "The current supported fixture version is 42. " * 3))
    monkeypatch.setattr(service, "search_public", search)
    monkeypatch.setattr(service, "fetch_page", fetch)
    ids = []
    async def create(**overrides):
        response = await scope.client.post("/chat/research", json={"workspace_id": str(scope.workspaces[0]),
            "conversation_id": str(scope.conversation), "queries": ["public fixture version"], "consent": True, **overrides})
        if response.status_code == 201:
            ids.append(response.json()["id"])
        return response
    yield SimpleNamespace(scope=scope, create=create, search=search, fetch=fetch)
    redis = await get_redis()
    for value in ids:
        await redis.delete(f"research:pack:{value}", f"research:pack:{value}:claim")


@pytest.mark.parametrize("value", ["https://127.0.0.1/", "http://example.com/", "https://[::1]/", "https://169.254.169.254/",
    "https://user:secret@example.com/", "https://example.com:444/", "https://foo.local/", "https://example.com\n/", "https://[::ffff:127.0.0.1]/"])
def test_only_public_https_urls(value):
    with pytest.raises(ValueError):
        public_url(value, [])


def test_allowlist_matches_host_boundary_not_suffix_tricks():
    assert public_url("https://docs.example.com/paper#part", ["example.com"])[0] == "https://docs.example.com/paper"
    with pytest.raises(ValueError):
        public_url("https://example.com.evil.test/", ["example.com"])
    assert not public_ip("10.0.0.1") and not public_ip("224.0.0.1")


@pytest.mark.asyncio
async def test_dns_is_pinned_and_rejects_private_answers(monkeypatch):
    resolver = PinnedResolver("example.com", ["93.184.216.34"])
    rows = await resolver.resolve("example.com", 443)
    assert [r["host"] for r in rows] == ["93.184.216.34"]
    with pytest.raises(ValueError):
        await resolver.resolve("other.example.com", 443)
    loop = asyncio.get_running_loop()
    monkeypatch.setattr(loop, "getaddrinfo", AsyncMock(return_value=[
        (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("127.0.0.1", 443))]))
    with pytest.raises(ValueError, match="WEB_DNS_NOT_PUBLIC"):
        await fetch_page("https://example.com", [])


def test_html_scripts_forms_and_frames_are_not_page_evidence():
    parser = PageText()
    parser.feed("<p>Real text</p><script>secret-script</script><form>secret-input</form><iframe>secret-frame</iframe>")
    assert "Real text" in " ".join(parser.parts) and "secret" not in " ".join(parser.parts)


@pytest.mark.asyncio
@pytest.mark.parametrize("status,headers,body,allowed", [
    (302, {"Content-Type": "text/html", "Location": "http://127.0.0.1"}, b"redirect", False),
    (200, {"Content-Type": "application/pdf"}, b"pdf", False),
    (200, {"Content-Type": "text/html", "Content-Encoding": "gzip"}, b"compressed", False),
    (200, {"Content-Type": "text/plain"}, b"a" * (512 * 1024 + 1), False),
    (200, {"Content-Type": "text/plain"}, b"Readable source content. " * 4, True),
])
async def test_fetch_rejects_redirect_mime_compression_and_large_bodies(monkeypatch, status, headers, body, allowed):
    import aiohttp
    loop = asyncio.get_running_loop()
    monkeypatch.setattr(loop, "getaddrinfo", AsyncMock(return_value=[
        (socket.AF_INET, socket.SOCK_STREAM, 0, "", ("93.184.216.34", 443))]))
    class Response:
        async def __aenter__(self):
            return self
        async def __aexit__(self, *_):
            pass
        async def iter_chunked(self, size):
            yield body
    response = Response()
    response.status, response.headers, response.content = status, headers, response
    class Client:
        def __init__(self, **kwargs):
            assert kwargs["trust_env"] is False and kwargs["auto_decompress"] is False
            self.connector = kwargs["connector"]
        async def __aenter__(self):
            return self
        async def __aexit__(self, *_):
            await self.connector.close()
        def get(self, url, **kwargs):
            assert kwargs["allow_redirects"] is False
            return response
    monkeypatch.setattr(aiohttp, "ClientSession", Client)
    if allowed:
        _, text = await fetch_page("https://example.com", [])
        assert "Readable" in text
    else:
        with pytest.raises(ValueError):
            await fetch_page("https://example.com", [])


@pytest.mark.parametrize("consent", [False, None, 1, "true"])
def test_consent_is_explicit_boolean(consent):
    with pytest.raises(ValueError):
        ResearchConsent(workspace_id=uuid4(), conversation_id=uuid4(), queries=["public query"], consent=consent)


@pytest.mark.asyncio
async def test_disabled_provider_never_egresses(web_scope, monkeypatch):
    monkeypatch.setattr(settings, "WEB_RESEARCH_ENABLED", False)
    response = await web_scope.create()
    assert response.status_code == 503 and web_scope.search.await_count == 0
    caps = await web_scope.scope.client.get("/chat/research/capabilities")
    assert caps.json()["available"] is False


@pytest.mark.asyncio
async def test_owner_scope_and_query_boundary(web_scope, db_session):
    web = web_scope
    response = await web.create()
    assert response.status_code == 201, response.text
    assert web.search.await_args.args == ("public fixture version", "fixture-not-a-real-key")
    identifier = response.json()["id"]
    kwargs = dict(pack_id=identifier, owner=web.scope.users[0], workspace=web.scope.workspaces[0], conversation=web.scope.conversation)
    evidence = await service.load_pack(db_session, **kwargs, claim="first-request-hash")
    assert evidence[0].provenance[0]["kind"] == "consented_web_fetch"
    assert evidence[0].locator.source_url == "https://example.com/source"
    await service.load_pack(db_session, **kwargs, claim="first-request-hash")
    with pytest.raises(HTTPException) as rejected:
        await service.load_pack(db_session, **kwargs, claim="different-question-or-turn")
    assert rejected.value.status_code == 409
    with pytest.raises(HTTPException):
        await service.load_pack(db_session, **{**kwargs, "workspace": web.scope.workspaces[1]})
    web.scope.current["id"] = web.scope.users[1]
    foreign = await web.create()
    assert foreign.status_code == 404 and web.search.await_count == 1


@pytest.mark.asyncio
async def test_no_fetched_page_means_no_source_pack(web_scope):
    web_scope.fetch.side_effect = ValueError("WEB_FETCH_REJECTED")
    response = await web_scope.create()
    assert response.status_code == 502
    assert "snippets" in response.text


@pytest.mark.asyncio
async def test_expired_pack_cannot_be_reused(web_scope, db_session):
    response = await web_scope.create()
    identifier = response.json()["id"]
    redis = await get_redis()
    await redis.delete(f"research:pack:{identifier}")
    scope = web_scope.scope
    with pytest.raises(HTTPException) as expired:
        await service.load_pack(db_session, pack_id=identifier, owner=scope.users[0],
            workspace=scope.workspaces[0], conversation=scope.conversation)
    assert expired.value.status_code == 409


@pytest.mark.asyncio
async def test_ordinary_chat_uses_approved_web_instead_of_fast_or_research_shortcuts(
    web_scope, db_session, monkeypatch, deterministic_ai_manager,
):
    from app.services.conversation.chat_pipeline import ChatPipeline, StreamEventType
    scope = web_scope.scope
    response = await web_scope.create()
    assert response.status_code == 201
    deterministic_ai_manager.response = "The current fixture version is 42 [1]."
    monkeypatch.setattr("app.services.infrastructure.ai_providers.manager.get_ai_provider_manager", lambda: deterministic_ai_manager)
    async def verify(_self, **kwargs):
        return VerificationResult(action="accept", claims=[{
            "claim_id": claim.id, "status": "supported", "confidence": .8, "evidence_ids": claim.evidence_ids}
            for claim in CriticVerificationAgent.draft_claims(kwargs["draft"], kwargs["evidence"])]), "deterministic-test", "fixture-model"
    monkeypatch.setattr(CriticVerificationAgent, "verify", verify)
    pipeline = ChatPipeline(db_session)
    monkeypatch.setattr(pipeline, "_retrieve_hybrid_chunks", AsyncMock(return_value=[]))
    events = [event async for event in pipeline.stream_response(query="What is the latest fixture version?",
        workspace_id=scope.workspaces[0], conversation_id=scope.conversation, request_user_id=scope.users[0],
        web_research_id=UUID(response.json()["id"]), execution_mode="multi_agent", evaluation_mode=True)]
    assert not [event for event in events if event.type == StreamEventType.ERROR], events
    metadata = next(event.data for event in events if event.type == StreamEventType.METADATA)
    assert metadata["turn_runtime"]["capability"] == "standard"
    assert metadata["source_policy"]["state"] == "supported"
    assert metadata["source_policy"]["sources"][0]["origin"] == "web"
    assert web_scope.search.await_count == 1


@pytest.mark.asyncio
async def test_stale_snapshot_cannot_restore_revoked_group_permission(web_scope, db_session):
    scope = web_scope.scope
    definitions, context = await actors(scope, db_session, [service.WEB_TOOL])
    alpha = definitions[0]
    updated = await scope.client.put(f"/agents/{alpha['id']}", params=scope.query, json={
        **{k: alpha[k] for k in ("name", "description", "icon", "status")}, "expected_revision": 1,
        "config": {**alpha["config"], "tool_ids": [service.WEB_TOOL]}})
    assert updated.status_code == 200
    snapshot = await AgentGroupRepository(db_session, scope.users[0], scope.workspaces[0]).execution_snapshot(scope.conversation)
    response = await web_scope.create()
    assert response.status_code == 201
    changed = await scope.client.put(f"/agents/{alpha['id']}", params=scope.query, json={
        **{k: alpha[k] for k in ("name", "description", "icon", "status")}, "expected_revision": 2,
        "config": {**alpha["config"], "tool_ids": []}})
    assert changed.status_code == 200
    with pytest.raises(HTTPException) as revoked:
        await service.load_pack(db_session, pack_id=response.json()["id"], owner=scope.users[0],
            workspace=scope.workspaces[0], conversation=scope.conversation, group=snapshot)
    assert revoked.value.status_code in {403, 409}


@pytest.mark.asyncio
async def test_fetch_budget_and_dedup_are_shared_across_queries(web_scope):
    web_scope.search.return_value = [{"url": f"https://example.com/{i}", "title": str(i)} for i in range(4)]
    response = await web_scope.create(queries=["first public question", "second public question"])
    assert response.status_code == 201, response.text
    assert web_scope.search.await_count == 2 and web_scope.fetch.await_count == 4


@pytest.mark.asyncio
async def test_grant_revocation_orders_with_publication_lock(web_scope):
    scope = web_scope.scope
    response = await web_scope.create()
    identifier = response.json()["id"]
    kwargs = dict(pack_id=identifier, owner=scope.users[0], workspace=scope.workspaces[0], conversation=scope.conversation)
    async with AsyncSessionLocal() as publishing:
        await service.load_pack(publishing, **kwargs, lock=True)
        async def revoke():
            async with AsyncSessionLocal() as db:
                await service.revoke_pack(db, **kwargs)
        pending = asyncio.create_task(revoke())
        try:
            with pytest.raises(asyncio.TimeoutError):
                await asyncio.wait_for(asyncio.shield(pending), .15)
        finally:
            await publishing.commit()
            await asyncio.wait_for(pending, 5)
    async with AsyncSessionLocal() as db:
        with pytest.raises(HTTPException) as revoked:
            await service.load_pack(db, **kwargs)
        assert revoked.value.status_code == 409


@pytest.mark.asyncio
async def test_group_requires_every_members_explicit_web_grant(web_scope, db_session):
    await actors(web_scope.scope, db_session, [service.WEB_TOOL])  # Alpha has no grant.
    response = await web_scope.create()
    assert response.status_code == 403 and web_scope.search.await_count == 0


@pytest.mark.asyncio
async def test_group_reuses_public_pack_and_reviews_each_answer(web_scope, db_session, monkeypatch):
    scope = web_scope.scope
    definitions, context = await actors(scope, db_session, [service.WEB_TOOL])
    alpha = definitions[0]
    update = await scope.client.put(f"/agents/{alpha['id']}", params=scope.query, json={
        **{k: alpha[k] for k in ("name", "description", "icon", "status")}, "expected_revision": 1,
        "config": {**alpha["config"], "tool_ids": [service.WEB_TOOL]}})
    assert update.status_code == 200, update.text
    context.group_snapshot = await AgentGroupRepository(db_session, scope.users[0], scope.workspaces[0]).execution_snapshot(scope.conversation)
    response = await web_scope.create()
    assert response.status_code == 201, response.text
    context.web_research_id, context.web_research_claim = UUID(response.json()["id"]), "group-request"
    provider(monkeypatch, [
        {"action": "call_agent", "agent_id": definitions[1]["id"], "task": "Give the latest fixture version"},
        {"action": "finish", "content": "The current fixture version is 42 [1]."},
        {"action": "finish", "content": "The current fixture version is 42 [1]."},
    ])
    checked = []
    async def verify(_self, **kwargs):
        checked.append(kwargs["context"].agent_snapshot.agent_id)
        return VerificationResult(action="accept", claims=[{
            "claim_id": c.id, "status": "supported", "confidence": .8, "evidence_ids": c.evidence_ids}
            for c in CriticVerificationAgent.draft_claims(kwargs["draft"], kwargs["evidence"])]), "fixture", "fixture-text"
    monkeypatch.setattr(CriticVerificationAgent, "verify", verify)
    execution, events = await run(db_session, context, "Give the latest fixture version")
    assert execution.result.status == "completed", execution.result
    assert len(set(checked)) == 2 and web_scope.search.await_count == 1
    peer = next(event.payload for event in events if event.event_type == "agent_message" and event.payload["kind"] == "response")
    assert peer["source_policy"]["state"] == "supported"
    published = await AgenticResultFinalizer(db_session).finalize(result=execution.result, context=context,
        conversation_id=scope.conversation, requested_model=None)
    assert published.citations[0]["locator"]["source_url"] == "https://example.com/source"
