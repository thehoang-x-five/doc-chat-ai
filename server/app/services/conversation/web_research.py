"""Explicit, short-lived, one-turn public research packs; no hidden auto-egress."""
from __future__ import annotations

import asyncio
import hashlib
import json
from datetime import datetime, timezone
from uuid import UUID, uuid4, uuid5

from fastapi import HTTPException
from sqlalchemy import select, text

from app.core.config import settings
from app.db.models import Conversation, WorkspaceUser
from app.services.agentic.contracts import Evidence, EvidenceLocator
from app.services.agentic.definitions import AgentDefinitionRepository
from app.services.agentic.groups import AgentGroupRepository
from app.services.infrastructure.redis_manager import get_redis
from app.services.conversation.web_fetch import fetch_page, search_public

WEB_TOOL = "web_research:v1"
PACK_TTL = 600


def configured() -> bool:
    return bool(settings.WEB_RESEARCH_ENABLED and settings.WEB_RESEARCH_API_KEY)


def scope_stamp(agent, group) -> str:
    value = {"agent": agent.model_dump(mode="json") if agent and not group else None,
             "group": group.model_dump(mode="json", exclude={"revision": True, "config": {"whiteboard"}}) if group else None,
             "domain_policy": settings.WEB_RESEARCH_ALLOWED_DOMAINS}
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def require_web_grants(agent, group):
    members = group.members if group else ([agent] if agent else [])
    if any(WEB_TOOL not in member.config.tool_ids for member in members):
        raise HTTPException(403, "Every participating Agent needs the web_research:v1 grant")


async def room_access(db, owner, workspace, conversation):
    found = await db.scalar(select(Conversation.id).join(WorkspaceUser,
        (WorkspaceUser.workspace_id == Conversation.workspace_id) & (WorkspaceUser.user_id == owner)).where(
            Conversation.id == conversation, Conversation.workspace_id == workspace,
            Conversation.created_by == owner, Conversation.deleted_at.is_(None)))
    if found is None:
        raise HTTPException(404, "Conversation not found")


async def snapshots(db, owner, workspace, conversation, agent_id=None, agent_revision=None):
    await room_access(db, owner, workspace, conversation)
    group = await AgentGroupRepository(db, owner, workspace).execution_snapshot(conversation)
    agent = await AgentDefinitionRepository(db, owner, workspace).dispatch_snapshot(
        conversation, agent_id, agent_revision) if agent_id else None
    if agent and group and agent.agent_id not in {m.agent_id for m in group.members}:
        raise HTTPException(409, "Addressed Agent is not in this group")
    require_web_grants(agent, group)
    return agent, group


async def redis_required():
    redis = await get_redis()
    if redis is None:
        raise HTTPException(503, "Research consent storage is unavailable")
    return redis


async def create_pack(db, *, owner, workspace, conversation, queries, domains, agent_id=None, agent_revision=None):
    if not configured():
        raise HTTPException(503, "Web research provider is not configured")
    agent, group = await snapshots(db, owner, workspace, conversation, agent_id, agent_revision)
    stamp = scope_stamp(agent, group)
    global_domains = [d.strip().lower() for d in settings.WEB_RESEARCH_ALLOWED_DOMAINS.split(",") if d.strip()]
    if global_domains and any(not any(d == g or d.endswith("." + g) for g in global_domains) for d in domains):
        raise HTTPException(422, "Requested domain exceeds server policy")
    domains = domains or global_domains
    redis = await redis_required()
    # Per-owner admission prevents multiple tabs multiplying the search budget.
    lease_key = f"research:lease:{owner}:{workspace}"
    lease = str(uuid4())
    if not await redis.set(lease_key, lease, nx=True, ex=35):
        raise HTTPException(409, "A research request is already running")
    pack_id, evidence, failures, seen = uuid4(), [], 0, set()
    async def collect():
        nonlocal failures
        for query in queries:
            current = await snapshots(db, owner, workspace, conversation, agent_id, agent_revision)
            if not configured() or scope_stamp(*current) != stamp:
                raise HTTPException(409, "Research permissions changed")
            for row in await search_public(query, settings.WEB_RESEARCH_API_KEY):
                if row["url"] in seen or len(seen) >= 4:
                    continue
                seen.add(row["url"])
                # Scope/grants/provider recheck before every outbound fetch.
                current = await snapshots(db, owner, workspace, conversation, agent_id, agent_revision)
                if not configured() or scope_stamp(*current) != stamp:
                    raise HTTPException(409, "Research permissions changed")
                try:
                    url, text = await fetch_page(row["url"], domains)
                except (ValueError, asyncio.TimeoutError):
                    failures += 1
                    continue
                digest = hashlib.sha256(text.encode()).hexdigest()
                evidence.append(Evidence(id=uuid5(pack_id, url + digest), source_type="web", excerpt=text,
                    title=row["title"], content_hash=digest, locator=EvidenceLocator(source_url=url),
                    provenance=[{"kind": "consented_web_fetch", "research_id": str(pack_id),
                        "fetched_at": datetime.now(timezone.utc).isoformat(), "source_url": url,
                        "content_hash": digest}], access_scope=f"research:{pack_id}",
                    tool_name="web_research", tool_version="v1"))
    try:
        await asyncio.wait_for(collect(), timeout=25)
        if not evidence:
            raise HTTPException(502, "No readable public source was fetched; search snippets are not evidence")
        current = await snapshots(db, owner, workspace, conversation, agent_id, agent_revision)
        if not configured() or scope_stamp(*current) != stamp:
            raise HTTPException(409, "Research permissions changed")
        pack = {"owner": str(owner), "workspace": str(workspace), "conversation": str(conversation),
            "scope_stamp": stamp, "queries": queries, "domains": domains, "failed_fetches": failures,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "evidence": [e.model_dump(mode="json") for e in evidence]}
        if not await redis.set(f"research:pack:{pack_id}", json.dumps(pack), ex=PACK_TTL, nx=True):
            raise HTTPException(409, "Research pack could not be reserved")
        return {"id": str(pack_id), "expires_in": PACK_TTL, "source_count": len(evidence), "failed_fetches": failures}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(502, "Public research could not complete; no draft was published") from None
    finally:
        await redis.eval("if redis.call('GET',KEYS[1])==ARGV[1] then return redis.call('DEL',KEYS[1]) end return 0",
                         1, lease_key, lease)


async def grant_lock(db, pack_id):
    key = int.from_bytes(hashlib.sha256(f"web-grant:{pack_id}".encode()).digest()[:8], "big", signed=True)
    await db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": key})


async def load_pack(db, *, pack_id, owner, workspace, conversation, agent=None, group=None, claim=None, lock=False):
    if not configured():
        raise HTTPException(409, "Web research is disabled")
    await room_access(db, owner, workspace, conversation)
    require_web_grants(agent, group)
    current = await snapshots(db, owner, workspace, conversation,
        agent.agent_id if agent else None, agent.revision if agent else None)
    if scope_stamp(*current) != scope_stamp(agent, group):
        raise HTTPException(409, "Agent/group permissions changed after research consent")
    if lock:
        # Revoke takes this same transaction lock and cannot acknowledge until
        # a publication already holding it has committed (or rolled back).
        await grant_lock(db, pack_id)
    redis = await redis_required()
    key = f"research:pack:{pack_id}"
    raw = await redis.get(key)
    if raw is None:
        raise HTTPException(409, "Research permission expired or was revoked; request new consent")
    pack = json.loads(raw)
    if (pack["owner"] != str(owner) or pack["workspace"] != str(workspace)
            or pack["conversation"] != str(conversation)):
        raise HTTPException(404, "Research source not found")
    if pack["scope_stamp"] != scope_stamp(agent, group):
        raise HTTPException(409, "Agent/group permissions changed after research consent")
    if claim:
        result = await redis.eval("""
            local pack=redis.call('GET',KEYS[1])
            if not pack or pack~=ARGV[1] then return -1 end
            local used=redis.call('GET',KEYS[2])
            if used and used~=ARGV[2] then return -2 end
            redis.call('SET',KEYS[2],ARGV[2],'EX',600)
            return 1
        """, 2, key, key + ":claim", raw, str(claim))
        if result != 1:
            raise HTTPException(409, "Research pack already used or revoked")
    return [Evidence.model_validate(row) for row in pack["evidence"]]


async def revoke_pack(db, *, pack_id, owner, workspace, conversation):
    await room_access(db, owner, workspace, conversation)
    await grant_lock(db, pack_id)
    redis = await redis_required()
    key = f"research:pack:{pack_id}"
    raw = await redis.get(key)
    if raw is not None:
        pack = json.loads(raw)
        if (pack["owner"], pack["workspace"], pack["conversation"]) != (str(owner), str(workspace), str(conversation)):
            raise HTTPException(404, "Research source not found")
        await redis.delete(key)
    await db.commit()
