"""Reviewed memory; no similarity overwrite, implicit sharing or model approval."""
import hashlib
import unicodedata
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, or_, select, text

from app.db.models import AgentMemoryAudit, AgentMemoryEntry
from app.services.agentic.groups import AgentGroupRepository


def payload(row):
    return {key: getattr(row, key) for key in ("id", "revision", "status", "content", "content_hash",
        "expires_at", "created_at", "updated_at")} | {"provenance": row.provenance_json}


class AgentMemoryRepository:
    def __init__(self, db, user_id, workspace_id, *, agent_id=None, conversation_id=None):
        if (agent_id is None) == (conversation_id is None):
            raise ValueError("Exactly one memory scope is required")
        self.db, self.user_id, self.workspace_id = db, user_id, workspace_id
        self.agent_id, self.conversation_id = agent_id, conversation_id

    async def access(self, *, write=False):
        repo = AgentGroupRepository(self.db, self.user_id, self.workspace_id)
        await repo.access(write=write)
        if self.agent_id:
            await repo.agent(self.agent_id, write=write)
        elif await repo.group(self.conversation_id, lock=write) is None:
            raise HTTPException(404, "Saved Agent group required")

    def query(self):
        return select(AgentMemoryEntry).where(AgentMemoryEntry.workspace_id == self.workspace_id,
            AgentMemoryEntry.owner_id == self.user_id, AgentMemoryEntry.agent_id == self.agent_id,
            AgentMemoryEntry.conversation_id == self.conversation_id)

    async def list(self, status="approved", query="", limit=25, offset=0, *, for_actor=False):
        await self.access()
        statement = self.query().where(AgentMemoryEntry.status == status)
        if for_actor:
            statement = statement.where(or_(AgentMemoryEntry.expires_at.is_(None), AgentMemoryEntry.expires_at > datetime.now(timezone.utc)))
        if query:
            statement = statement.where(AgentMemoryEntry.content.ilike("%" + query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%", escape="\\"))
        total = await self.db.scalar(select(func.count()).select_from(statement.subquery()))
        rows = list(await self.db.scalars(statement.order_by(AgentMemoryEntry.updated_at.desc(), AgentMemoryEntry.id).limit(limit).offset(offset)))
        return {"items": [payload(row) for row in rows], "total": total}

    async def create(self, entry_id, content, *, provenance=None, expiry_days=None, context=None):
        if context:
            from app.services.agentic.dispatch import ensure_dispatch_valid
            await ensure_dispatch_valid(context, self.db, lock=True)
        await self.access(write=True)
        content = content.strip()
        if not content or len(content) > 2000:
            raise HTTPException(422, "Memory must contain 1 to 2000 characters")
        digest = hashlib.sha256(unicodedata.normalize("NFC", content).encode()).hexdigest()
        key = f"agent-memory:{self.user_id}:{self.workspace_id}:{self.agent_id}:{self.conversation_id}"
        await self.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"), {"key": key})
        existing = await self.db.get(AgentMemoryEntry, entry_id)
        if existing is not None:
            if (existing.owner_id != self.user_id or existing.workspace_id != self.workspace_id
                    or existing.agent_id != self.agent_id or existing.conversation_id != self.conversation_id
                    or existing.content_hash != digest or existing.provenance_json.get("source") != ("agent_proposal" if provenance else "manual")
                    or existing.provenance_json.get("expiry_days") != expiry_days):
                raise HTTPException(409, "Memory request identifier unavailable")
            if existing.status == "deleted":
                raise HTTPException(409, "This memory request was deleted; use a new request identifier")
            return payload(existing)
        now = datetime.now(timezone.utc)
        duplicate = await self.db.scalar(self.query().where(AgentMemoryEntry.content_hash == digest,
            AgentMemoryEntry.status.in_(["pending", "approved"]), or_(AgentMemoryEntry.expires_at.is_(None), AgentMemoryEntry.expires_at > now)))
        if duplicate:
            return payload(duplicate)
        count = await self.db.scalar(select(func.count()).select_from(self.query().where(AgentMemoryEntry.status != "deleted").subquery()))
        if count >= 500:
            raise HTTPException(409, "Memory scope limit reached; remove old entries first")
        row = AgentMemoryEntry(id=entry_id, owner_id=self.user_id, workspace_id=self.workspace_id,
            agent_id=self.agent_id, conversation_id=self.conversation_id, revision=1,
            content=content, content_hash=digest, status="pending" if provenance else "approved",
            expires_at=now + timedelta(days=expiry_days) if expiry_days else None,
            provenance_json={"source": "agent_proposal", **provenance, "expiry_days": expiry_days} if provenance else {"source": "manual", "expiry_days": expiry_days})
        self.db.add(row)
        await self.db.flush()
        self.db.add(AgentMemoryAudit(id=uuid4(), entry_id=row.id, revision=1,
            action="propose" if provenance else "create", content_hash=digest))
        if provenance:
            from app.services.notifications.notification_service import _insert_notification
            url = (f"/agents/{self.agent_id}?workspace_id={self.workspace_id}&tab=memory" if self.agent_id else
                f"/chat?workspace_id={self.workspace_id}&conversation_id={self.conversation_id}&agent_group=1&group_memory=1")
            url += f"&review_memory={row.id}"
            await self.db.execute(_insert_notification(key=f"agent-memory:{row.id}", recipient=self.user_id,
                title="Agent đề xuất ghi nhớ", message="Có một ghi nhớ cần bạn duyệt trước khi được sử dụng.",
                kind="agent_memory", severity="info", action_url=url))
        await self.db.commit()
        await self.db.refresh(row)
        return payload(row)

    async def resolve(self, entry_id, body):
        await self.access(write=True)
        row = await self.db.scalar(self.query().where(AgentMemoryEntry.id == entry_id).with_for_update().execution_options(populate_existing=True))
        if row is None:
            raise HTTPException(404, "Memory not found")
        target = {"approve": "approved", "reject": "rejected", "delete": "deleted"}[body.action]
        if row.revision != body.expected_revision:
            previous = await self.db.scalar(select(AgentMemoryAudit).where(AgentMemoryAudit.entry_id == entry_id,
                AgentMemoryAudit.revision == row.revision, AgentMemoryAudit.action == body.action))
            if row.revision == body.expected_revision + 1 and row.status == target and previous:
                return payload(row)
            raise HTTPException(409, "Memory changed. Reload before reviewing.")
        if body.action != "delete" and row.status != "pending":
            raise HTTPException(409, "Only pending proposals can be approved or rejected")
        if row.status == "deleted":
            return payload(row)
        if body.action == "approve" and row.expires_at and row.expires_at <= datetime.now(timezone.utc):
            raise HTTPException(409, "This proposal has expired")
        row.status, row.revision = target, row.revision + 1
        from uuid import NAMESPACE_URL, uuid5
        from sqlalchemy import update
        from app.db.models import Notification
        await self.db.execute(update(Notification).where(Notification.recipient_user_id == self.user_id,
            Notification.id == uuid5(NAMESPACE_URL, f"thedocai:notification:{self.user_id}:agent-memory:{row.id}")).values(is_read=True))
        if body.action == "delete":
            row.content, row.provenance_json = "", {"source": "deleted"}
        self.db.add(AgentMemoryAudit(id=uuid4(), entry_id=row.id, revision=row.revision,
            action=body.action, content_hash=row.content_hash))
        await self.db.commit()
        await self.db.refresh(row)
        return payload(row)

    async def history(self, entry_id):
        await self.access()
        row = await self.db.scalar(self.query().where(AgentMemoryEntry.id == entry_id))
        if row is None:
            raise HTTPException(404, "Memory not found")
        rows = list(await self.db.scalars(select(AgentMemoryAudit).where(AgentMemoryAudit.entry_id == entry_id).order_by(AgentMemoryAudit.revision)))
        return {"items": [{key: getattr(item, key) for key in ("revision", "action", "content_hash", "occurred_at")} for item in rows]}
