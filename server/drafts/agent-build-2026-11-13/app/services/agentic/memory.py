"""Scoped memory proposals, explicit approval and reversible consolidation.

Design references: DeepTutor partner_memory and memory consolidator (Apache-2.0),
xiajiao memory-search/write (MIT). This implementation keeps PostgreSQL ACL/CAS;
it deliberately does not copy upstream automatic semantic overwrite/file stores.
"""
import hashlib
import re
import unicodedata
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import func, or_, select

from app.db.agent_memory_models import AgentMemoryAudit, AgentMemoryEntry
from app.db.models import AgentRun
from app.schemas.agent_memory import MemoryConsolidation, MemoryDecision, MemoryWrite
from app.services.agentic.definitions import AgentDefinitionRepository
from app.services.agentic.groups import AgentGroupRepository


def now():
    return datetime.now(timezone.utc)


def memory_hash(content):
    canonical = " ".join(unicodedata.normalize("NFKC", content).casefold().split())
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def payload(row):
    return {"id": str(row.id), "agent_id": str(row.agent_id) if row.agent_id else None,
        "conversation_id": str(row.conversation_id) if row.conversation_id else None,
        "content": row.content, "kind": row.kind, "status": row.status, "revision": row.revision,
        "provenance": row.provenance_json, "expires_at": row.expires_at,
        "undo_until": row.undo_until, "created_at": row.created_at, "updated_at": row.updated_at,
        "context_only": True}


class MemoryRepository:
    def __init__(self, db, user_id, workspace_id, *, agent_id=None, conversation_id=None):
        if (agent_id is None) == (conversation_id is None):
            raise HTTPException(422, "Select exactly one Agent or group memory scope")
        self.db, self.user_id, self.workspace_id = db, user_id, workspace_id
        self.agent_id, self.conversation_id = agent_id, conversation_id

    def query(self):
        return select(AgentMemoryEntry).where(AgentMemoryEntry.owner_id == self.user_id,
            AgentMemoryEntry.workspace_id == self.workspace_id,
            AgentMemoryEntry.agent_id == self.agent_id,
            AgentMemoryEntry.conversation_id == self.conversation_id)

    async def access(self, *, write=False):
        repository = AgentDefinitionRepository(self.db, self.user_id, self.workspace_id)
        await repository.access(write=write)
        if self.agent_id:
            await repository.agent(self.agent_id, write=write)
        else:
            group = await AgentGroupRepository(self.db, self.user_id, self.workspace_id).group(
                self.conversation_id, lock=write)
            if group is None or group.revision < 1:
                raise HTTPException(404, "Saved Agent group not found")

    async def entry(self, entry_id, *, lock=False):
        statement = self.query().where(AgentMemoryEntry.id == entry_id)
        if lock:
            statement = statement.with_for_update()
        item = await self.db.scalar(statement.execution_options(populate_existing=True))
        if item is None:
            raise HTTPException(404, "Memory not found in this scope")
        return item

    def audit(self, row, action, **detail):
        self.db.add(AgentMemoryAudit(memory_id=row.id, actor_id=self.user_id, action=action,
            revision=row.revision, detail_json={"content_hash": row.content_hash, **detail}))

    async def reap(self):
        """Honor expiry at every read; erase expired text on the next scoped write.

        No unowned background scheduler and no permanent copies of deleted text
        are introduced. Audit records retain hashes/actions, never body text.
        """
        rows = list(await self.db.scalars(self.query().where(or_(
            AgentMemoryEntry.expires_at <= now(),
            (AgentMemoryEntry.status.in_(["deleted", "rejected"])) & (AgentMemoryEntry.undo_until <= now()),
        )).with_for_update()))
        for row in rows:
            if row.content:
                row.content, row.status, row.undo_until = "", "expired", None
                row.revision += 1
                self.audit(row, "purge")

    async def list(self, *, status="approved", query="", limit=50, offset=0):
        await self.access()
        statement = self.query().where(AgentMemoryEntry.status == status,
            AgentMemoryEntry.expires_at > now())
        if status in {"deleted", "rejected"}:
            statement = statement.where(AgentMemoryEntry.undo_until > now())
        if query:
            # Literal substring search: a user's %/_ never becomes SQL wildcards.
            escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            statement = statement.where(AgentMemoryEntry.content.ilike(f"%{escaped}%", escape="\\"))
        total = await self.db.scalar(select(func.count()).select_from(statement.subquery()))
        rows = list(await self.db.scalars(statement.order_by(AgentMemoryEntry.created_at.desc(),
            AgentMemoryEntry.id).limit(limit).offset(offset)))
        return {"items": [payload(row) for row in rows], "total": total}

    async def add(self, body: MemoryWrite, *, provenance=None, pending=False, kind="fact"):
        await self.access(write=True)
        await self.reap()
        digest = memory_hash(body.content)
        old = await self.db.get(AgentMemoryEntry, body.id)
        if old is not None:
            if (old.owner_id != self.user_id or old.workspace_id != self.workspace_id
                    or old.agent_id != self.agent_id or old.conversation_id != self.conversation_id
                    or old.content_hash != digest or old.kind != kind
                    or old.provenance_json != (provenance or {"type": "manual", "author_id": str(self.user_id)})):
                raise HTTPException(409, "Memory request identifier already used")
            return {**payload(old), "deduplicated": True}
        duplicate = await self.db.scalar(self.query().where(AgentMemoryEntry.content_hash == digest,
            AgentMemoryEntry.status.in_(["pending", "approved"]), AgentMemoryEntry.expires_at > now()))
        if duplicate:
            # Keep old text/provenance/revision intact; semantic similarity never
            # authorizes a blind replacement of a user's approved memory.
            return {**payload(duplicate), "deduplicated": True}
        count = await self.db.scalar(select(func.count()).select_from(self.query().where(
            AgentMemoryEntry.status.in_(["approved", "pending"]), AgentMemoryEntry.expires_at > now()).subquery()))
        if count >= 500:
            raise HTTPException(409, "Memory scope is full; delete old entries first")
        row = AgentMemoryEntry(id=body.id, owner_id=self.user_id, workspace_id=self.workspace_id,
            agent_id=self.agent_id, conversation_id=self.conversation_id, content=body.content,
            content_hash=digest, kind=kind, status="pending" if pending else "approved", revision=1,
            provenance_json=provenance or {"type": "manual", "author_id": str(self.user_id)},
            expires_at=now() + timedelta(days=body.retention_days))
        self.db.add(row)
        await self.db.flush()
        self.audit(row, "propose" if pending else "create")
        await self.db.commit()
        await self.db.refresh(row)
        return {**payload(row), "deduplicated": False}

    async def validate_provenance(self, row):
        provenance = row.provenance_json
        if provenance.get("type") == "actor":
            run = await self.db.scalar(select(AgentRun).where(AgentRun.id == UUID(provenance["actor_run_id"]),
                AgentRun.user_id == self.user_id, AgentRun.workspace_id == self.workspace_id))
            context = (run.state_json or {}).get("execution_context", {}) if run else {}
            snapshot = context.get("agent_snapshot") or {}
            if (run is None or run.status != "completed" or run.goal is None
                    or memory_hash(run.goal) != provenance["task_hash"]
                    or snapshot.get("agent_id") != provenance["agent_id"]
                    or str(run.conversation_id) != provenance["conversation_id"]):
                raise HTTPException(409, "Memory source run is incomplete, removed or changed")
        for reference in provenance.get("sources", []):
            source = await self.entry(UUID(reference["id"]), lock=True)
            if (source.revision != reference["revision"] or source.content_hash != reference["content_hash"]
                    or source.status != "approved" or source.expires_at <= now()):
                raise HTTPException(409, "Consolidation source changed; propose a new summary")

    async def decide(self, entry_id, body: MemoryDecision):
        await self.access(write=True)
        row = await self.entry(entry_id, lock=True)
        if row.revision != body.expected_revision:
            raise HTTPException(409, "Memory changed. Reload before deciding.")
        if row.expires_at <= now() or not row.content:
            raise HTTPException(410, "Memory retention has expired")
        if body.action == "approve":
            if row.status != "pending":
                raise HTTPException(409, "Only pending proposals can be approved")
            await self.validate_provenance(row)
            row.status = "approved"
        elif body.action in {"delete", "reject"}:
            if row.status not in {"pending", "approved"} or (body.action == "reject" and row.status != "pending"):
                raise HTTPException(409, "Memory is already inactive")
            row.previous_status = row.status
            row.status = "deleted" if body.action == "delete" else "rejected"
            row.undo_until = min(now() + timedelta(days=7), row.expires_at)
        else:
            if row.status not in {"deleted", "rejected"} or not row.undo_until or row.undo_until <= now():
                raise HTTPException(410, "Memory undo window has expired")
            if row.previous_status == "approved":
                await self.validate_provenance(row)
            duplicate = await self.db.scalar(self.query().where(AgentMemoryEntry.id != row.id,
                AgentMemoryEntry.content_hash == row.content_hash, AgentMemoryEntry.status.in_(["pending", "approved"]),
                AgentMemoryEntry.expires_at > now()))
            if duplicate:
                raise HTTPException(409, "An active duplicate exists; original memory was not overwritten")
            row.status, row.undo_until = row.previous_status or "pending", None
        row.revision += 1
        self.audit(row, body.action)
        await self.db.commit()
        await self.db.refresh(row)
        return payload(row)

    async def consolidate(self, body: MemoryConsolidation):
        await self.access(write=True)
        references = []
        for entry_id in sorted(body.source_ids):
            row = await self.entry(entry_id, lock=True)
            if row.status != "approved" or row.expires_at <= now() or row.revision != body.source_revisions[entry_id]:
                raise HTTPException(409, "Consolidation requires current approved memory")
            if body.kind == "profile" and row.kind != "summary":
                raise HTTPException(422, "A profile proposal requires approved summaries")
            references.append({"id": str(row.id), "revision": row.revision, "content_hash": row.content_hash})
        # Originals remain available for exact recall and undo. A compressed
        # summary/profile is derived context, never an independent evidence item.
        return await self.add(body, provenance={"type": "consolidation", "sources": references},
            pending=True, kind=body.kind)

    async def audits(self, entry_id, limit=50, offset=0):
        await self.access()
        await self.entry(entry_id)
        statement = select(AgentMemoryAudit).where(AgentMemoryAudit.memory_id == entry_id)
        total = await self.db.scalar(select(func.count()).select_from(statement.subquery()))
        rows = list(await self.db.scalars(statement.order_by(AgentMemoryAudit.created_at.desc(),
            AgentMemoryAudit.id).limit(limit).offset(offset)))
        return {"total": total, "items": [{"id": str(row.id), "action": row.action, "revision": row.revision,
            "actor_id": str(row.actor_id) if row.actor_id else None, "detail": row.detail_json,
            "created_at": row.created_at} for row in rows]}

    async def recall(self, *, query="", entry_id=None, limit=10):
        await self.access()
        if entry_id:
            row = await self.entry(entry_id)
            if row.status != "approved" or row.expires_at <= now():
                raise HTTPException(404, "Approved memory not found")
            await self.validate_provenance(row)
            rows = [row]
        else:
            statement = self.query().where(AgentMemoryEntry.status == "approved", AgentMemoryEntry.expires_at > now())
            rows = list(await self.db.scalars(statement.order_by(AgentMemoryEntry.created_at.desc(), AgentMemoryEntry.id).limit(500)))
            if query:
                terms = set(re.findall(r"\w+", unicodedata.normalize("NFKC", query).casefold()))
                ranked = [(len(terms.intersection(re.findall(r"\w+", unicodedata.normalize("NFKC", row.content).casefold()))), row) for row in rows]
                rows = [row for score, row in sorted(ranked, key=lambda pair: pair[0], reverse=True) if score > 0]
            rows = rows[:limit]
            valid = []
            for row in rows:
                try:
                    await self.validate_provenance(row)
                except HTTPException:
                    continue
                valid.append(row)
            rows = valid
        return {"items": [payload(row) for row in rows], "total": len(rows),
            "context_only": True, "search_kind": "lexical" if query else "recent",
            "notice": "Approved context, not factual evidence or assessed learning."}
