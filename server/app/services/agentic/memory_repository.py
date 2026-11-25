"""Reviewed memory; no similarity overwrite, implicit sharing or model approval."""
import hashlib
import unicodedata
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import delete, func, or_, select, text, update

from app.db.models import AgentMemoryAudit, AgentMemoryEmbedding, AgentMemoryEntry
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
        if status == "approved":
            statement = statement.where(AgentMemoryEntry.provenance_json["superseded_by"].astext.is_(None))
        if for_actor:
            statement = statement.where(or_(AgentMemoryEntry.expires_at.is_(None), AgentMemoryEntry.expires_at > datetime.now(timezone.utc)))
        if query:
            statement = statement.where(AgentMemoryEntry.content.ilike("%" + query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%", escape="\\"))
        total = await self.db.scalar(select(func.count()).select_from(statement.subquery()))
        rows = list(await self.db.scalars(statement.order_by(AgentMemoryEntry.updated_at.desc(), AgentMemoryEntry.id).limit(limit).offset(offset)))
        return {"items": [payload(row) for row in rows], "total": total}

    async def _lock(self):
        key = f"agent-memory:{self.user_id}:{self.workspace_id}:{self.agent_id}:{self.conversation_id}"
        await self.db.execute(text("SELECT pg_advisory_xact_lock(hashtextextended(:key, 0))"), {"key": key})

    def _audit(self, row, action, **extra):
        state = {"content": row.content, "content_hash": row.content_hash, "status": row.status,
            "provenance": row.provenance_json, "expires_at": row.expires_at.isoformat() if row.expires_at else None, **extra}
        self.db.add(AgentMemoryAudit(entry_id=row.id, revision=row.revision, action=action,
            content_hash=row.content_hash, snapshot_json=state if row.status != "deleted" else {}))

    async def _remember_current(self, row):
        audit = await self.db.scalar(select(AgentMemoryAudit).where(AgentMemoryAudit.entry_id == row.id,
            AgentMemoryAudit.revision == row.revision))
        if audit and not audit.snapshot_json and row.status != "deleted":
            audit.snapshot_json = {"content": row.content, "content_hash": row.content_hash, "status": row.status,
                "provenance": row.provenance_json, "expires_at": row.expires_at.isoformat() if row.expires_at else None}
            await self.db.flush()

    async def _invalidate(self, row, *, erase=False):
        await self.db.flush()
        await self.db.execute(delete(AgentMemoryEmbedding).where(AgentMemoryEmbedding.entry_id == row.id))
        if erase:
            await self.db.execute(update(AgentMemoryAudit).where(AgentMemoryAudit.entry_id == row.id).values(snapshot_json={}))

    async def _erase_superseded(self, parent):
        from uuid import UUID
        pending, seen = [parent], {parent.id}
        while pending:
            current = pending.pop()
            identifiers = [UUID(item[0]) for item in current.provenance_json.get("merge_identity", [])]
            children = list(await self.db.scalars(self.query().where(AgentMemoryEntry.id.in_(identifiers))
                .order_by(AgentMemoryEntry.id).with_for_update().execution_options(populate_existing=True)))
            for child in children:
                if child.id not in seen and child.provenance_json.get("superseded_by") == str(current.id):
                    seen.add(child.id)
                    pending.append(child)
            if current.id != parent.id:
                current.status, current.content = "deleted", ""
                current.revision += 1
                current.provenance_json = {"source": "deleted"}
                await self._invalidate(current, erase=True)
                self._audit(current, "delete")

    async def create(self, entry_id, content, *, provenance=None, expiry_days=None, context=None, commit=True):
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
        duplicates = await self.db.scalars(self.query().where(AgentMemoryEntry.content_hash == digest,
            AgentMemoryEntry.status.in_(["pending", "approved"]),
            or_(AgentMemoryEntry.expires_at.is_(None), AgentMemoryEntry.expires_at > now)).order_by(AgentMemoryEntry.id))
        from app.services.agentic.memory_lineage import memory_source_valid
        for duplicate in duplicates:
            if await memory_source_valid(self.db, self.user_id, self.workspace_id, duplicate):
                return payload(duplicate)
        count = await self.db.scalar(select(func.count()).select_from(self.query().where(AgentMemoryEntry.status != "deleted",
            AgentMemoryEntry.provenance_json["superseded_by"].astext.is_(None)).subquery()))
        if count >= 500:
            raise HTTPException(409, "Memory scope limit reached; remove old entries first")
        row = AgentMemoryEntry(id=entry_id, owner_id=self.user_id, workspace_id=self.workspace_id,
            agent_id=self.agent_id, conversation_id=self.conversation_id, revision=1,
            content=content, content_hash=digest, status="pending" if provenance else "approved",
            expires_at=now + timedelta(days=expiry_days) if expiry_days else None,
            provenance_json={"source": "agent_proposal", **provenance, "expiry_days": expiry_days} if provenance else {"source": "manual", "expiry_days": expiry_days})
        self.db.add(row)
        await self.db.flush()
        self._audit(row, "propose" if provenance else "create")
        if provenance:
            from app.services.notifications.notification_service import _insert_notification
            url = (f"/agents/{self.agent_id}?workspace_id={self.workspace_id}&tab=memory" if self.agent_id else
                f"/chat?workspace_id={self.workspace_id}&conversation_id={self.conversation_id}&agent_group=1&group_memory=1")
            url += f"&review_memory={row.id}"
            await self.db.execute(_insert_notification(key=f"agent-memory:{row.id}", recipient=self.user_id,
                title="Agent đề xuất ghi nhớ", message="Có một ghi nhớ cần bạn duyệt trước khi được sử dụng.",
                kind="agent_memory", severity="info", action_url=url))
        if commit:
            await self.db.commit()
            await self.db.refresh(row)
        else:
            await self.db.flush()
        return payload(row)

    async def resolve(self, entry_id, body):
        await self.access(write=True)
        await self._lock()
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
        if body.action == "approve" and row.provenance_json.get("source_message_id"):
            from app.services.agentic.memory_lineage import memory_source_valid
            if not await memory_source_valid(self.db, self.user_id, self.workspace_id, row):
                raise HTTPException(409, "Proposal source changed; review the current message instead")
        await self._remember_current(row)
        row.status, row.revision = target, row.revision + 1
        from uuid import NAMESPACE_URL, uuid5
        from sqlalchemy import update
        from app.db.models import Notification
        await self.db.execute(update(Notification).where(Notification.recipient_user_id == self.user_id,
            Notification.id == uuid5(NAMESPACE_URL, f"thedocai:notification:{self.user_id}:agent-memory:{row.id}")).values(is_read=True))
        if body.action == "delete":
            await self._erase_superseded(row)
            row.content, row.provenance_json = "", {"source": "deleted"}
        await self._invalidate(row, erase=body.action == "delete")
        self._audit(row, body.action)
        await self.db.commit()
        await self.db.refresh(row)
        return payload(row)

    async def update(self, entry_id, body):
        """Explicit owner correction; no model-driven similarity overwrite or auto-merge."""
        await self.access(write=True)
        await self._lock()
        row = await self.db.scalar(self.query().where(AgentMemoryEntry.id == entry_id).with_for_update()
            .execution_options(populate_existing=True))
        content = body.content.strip()
        if row is None or row.status != "approved" or row.provenance_json.get("superseded_by"):
            raise HTTPException(404, "Approved memory not found")
        if not content:
            raise HTTPException(422, "Memory must not be blank")
        digest = hashlib.sha256(unicodedata.normalize("NFC", content).encode()).hexdigest()
        if row.revision != body.expected_revision:
            if (row.revision == body.expected_revision + 1 and row.content_hash == digest
                    and row.provenance_json.get("source") == "manual"
                    and ("expiry_days" not in body.model_fields_set or row.provenance_json.get("expiry_days") == body.expiry_days)):
                return payload(row)
            raise HTTPException(409, "Memory changed. Reload before editing")
        await self._remember_current(row)
        previous_hash = row.content_hash
        row.content, row.content_hash = content, digest
        row.revision += 1
        expiry_days = row.provenance_json.get("expiry_days")
        if "expiry_days" in body.model_fields_set:
            expiry_days = body.expiry_days
            row.expires_at = datetime.now(timezone.utc) + timedelta(days=expiry_days) if expiry_days else None
        row.provenance_json = {"source": "manual", "expiry_days": expiry_days, "supersedes_hash": previous_hash}
        await self._invalidate(row)
        self._audit(row, "update")
        await self.db.commit()
        await self.db.refresh(row)
        return payload(row)

    async def history(self, entry_id):
        await self.access()
        row = await self.db.scalar(self.query().where(AgentMemoryEntry.id == entry_id))
        if row is None:
            raise HTTPException(404, "Memory not found")
        rows = list(await self.db.scalars(select(AgentMemoryAudit).where(AgentMemoryAudit.entry_id == entry_id).order_by(AgentMemoryAudit.revision)))
        return {"items": [{key: getattr(item, key) for key in ("revision", "action", "content_hash", "occurred_at")}
            | {"restorable": bool(item.snapshot_json and item.snapshot_json.get("status") == "approved"
                and not item.snapshot_json.get("provenance", {}).get("superseded_by") and row.status != "deleted"
                and item.revision < row.revision), "is_merge": bool(item.snapshot_json.get("merged_sources")),
                "preview": item.snapshot_json.get("content") if row.status != "deleted" and item.snapshot_json.get("status") == "approved" else None}
            for item in rows]}

    async def restore(self, entry_id, body):
        await self.access(write=True)
        await self._lock()
        row = await self.db.scalar(self.query().where(AgentMemoryEntry.id == entry_id).with_for_update().execution_options(populate_existing=True))
        if not row or row.status != "approved" or row.provenance_json.get("superseded_by"):
            raise HTTPException(404, "Restorable memory not found")
        latest = await self.db.scalar(select(AgentMemoryAudit).where(AgentMemoryAudit.entry_id == row.id,
            AgentMemoryAudit.revision == row.revision))
        if row.revision != body.expected_revision:
            if (row.revision == body.expected_revision + 1 and latest and latest.action == "restore"
                    and latest.snapshot_json.get("restored_from") == body.target_revision):
                return payload(row)
            raise HTTPException(409, "Memory changed. Reload before restoring")
        audit = await self.db.scalar(select(AgentMemoryAudit).where(AgentMemoryAudit.entry_id == row.id,
            AgentMemoryAudit.revision == body.target_revision))
        saved = audit.snapshot_json if audit else {}
        if (body.target_revision >= row.revision or saved.get("status") != "approved"
                or saved.get("provenance", {}).get("superseded_by")):
            raise HTTPException(409, "This revision is not restorable")
        expires = datetime.fromisoformat(saved["expires_at"]) if saved.get("expires_at") else None
        if expires and expires <= datetime.now(timezone.utc):
            raise HTTPException(409, "This revision has expired")
        from app.services.agentic.memory_lineage import memory_source_valid
        if not await memory_source_valid(self.db, self.user_id, self.workspace_id, {"provenance": saved["provenance"]}):
            raise HTTPException(409, "Revision source changed")
        row.content, row.content_hash, row.provenance_json = saved["content"], saved["content_hash"], saved["provenance"]
        row.expires_at, row.revision = expires, row.revision + 1
        await self._invalidate(row)
        self._audit(row, "restore", restored_from=body.target_revision)
        await self.db.commit()
        await self.db.refresh(row)
        return payload(row)

    async def merge(self, body):
        await self.access(write=True)
        await self._lock()
        previous = await self.db.get(AgentMemoryEntry, body.id, populate_existing=True)
        identity = sorted((str(item.id), item.expected_revision) for item in body.sources)
        if previous:
            if (previous.owner_id == self.user_id and previous.workspace_id == self.workspace_id
                    and previous.agent_id == self.agent_id and previous.conversation_id == self.conversation_id
                    and previous.status == "approved" and previous.content == body.content.strip()
                    and previous.provenance_json.get("merge_identity") == [list(item) for item in identity]
                    and previous.provenance_json.get("expiry_days") == body.expiry_days):
                return payload(previous)
            raise HTTPException(409, "Merge request identifier unavailable")
        ids = [item.id for item in body.sources]
        rows = list(await self.db.scalars(self.query().where(AgentMemoryEntry.id.in_(ids)).order_by(AgentMemoryEntry.id)
            .with_for_update().execution_options(populate_existing=True)))
        expected = {item.id: item.expected_revision for item in body.sources}
        from app.services.agentic.memory_lineage import memory_source_valid
        now = datetime.now(timezone.utc)
        if len(rows) != len(ids):
            raise HTTPException(404, "Merge sources not found")
        for row in rows:
            if (row.revision != expected[row.id] or row.status != "approved" or row.provenance_json.get("superseded_by")
                    or row.expires_at and row.expires_at <= now
                    or not await memory_source_valid(self.db, self.user_id, self.workspace_id, row)):
                raise HTTPException(409, "Merge source changed or unavailable")
        content = body.content.strip()
        if not content:
            raise HTTPException(422, "Merged memory must not be blank")
        target = AgentMemoryEntry(id=body.id, owner_id=self.user_id, workspace_id=self.workspace_id,
            agent_id=self.agent_id, conversation_id=self.conversation_id, revision=1, status="approved", content=content,
            content_hash=hashlib.sha256(unicodedata.normalize("NFC", content).encode()).hexdigest(),
            expires_at=now + timedelta(days=body.expiry_days) if body.expiry_days else None,
            provenance_json={"source": "manual", "merge_identity": [list(item) for item in identity], "expiry_days": body.expiry_days})
        self.db.add(target)
        await self.db.flush()
        for row in rows:
            await self._remember_current(row)
            row.provenance_json = {**row.provenance_json, "superseded_by": str(target.id)}
            row.revision += 1
            await self._invalidate(row)
            self._audit(row, "merge_source")
        self._audit(target, "merge", merged_sources=[{"id": str(row.id), "revision": row.revision} for row in rows])
        await self.db.commit()
        await self.db.refresh(target)
        return payload(target)

    async def undo_merge(self, entry_id, expected_revision):
        from uuid import UUID
        await self.access(write=True)
        await self._lock()
        target = await self.db.scalar(self.query().where(AgentMemoryEntry.id == entry_id).with_for_update()
            .execution_options(populate_existing=True))
        if target is None:
            raise HTTPException(404, "Merged memory not found")
        audit = await self.db.scalar(select(AgentMemoryAudit).where(AgentMemoryAudit.entry_id == entry_id,
            AgentMemoryAudit.revision == target.revision))
        if target.status == "deleted" and target.revision == expected_revision + 1 and audit and audit.action == "undo_merge":
            return payload(target)
        if target.revision != expected_revision or target.status != "approved" or not audit or audit.action != "merge":
            raise HTTPException(409, "Merged memory changed; reload before undo")
        sources = audit.snapshot_json.get("merged_sources", [])
        if len(sources) < 2:
            raise HTTPException(409, "Merge history unavailable")
        rows = list(await self.db.scalars(self.query().where(AgentMemoryEntry.id.in_([UUID(item["id"]) for item in sources]))
            .order_by(AgentMemoryEntry.id).with_for_update().execution_options(populate_existing=True)))
        expected = {item["id"]: item["revision"] for item in sources}
        if len(rows) != len(sources):
            raise HTTPException(409, "A merge source was deleted")
        count = await self.db.scalar(select(func.count()).select_from(self.query().where(
            AgentMemoryEntry.status != "deleted", AgentMemoryEntry.provenance_json["superseded_by"].astext.is_(None)).subquery()))
        if count + len(rows) - 1 > 500:
            raise HTTPException(409, "Memory scope limit reached; remove old entries before undo")
        from app.services.agentic.memory_lineage import memory_source_valid
        restored = []
        for row in rows:
            if row.status != "approved" or row.revision != expected[str(row.id)] or row.provenance_json.get("superseded_by") != str(entry_id):
                raise HTTPException(409, "A merge source changed")
            prior = await self.db.scalar(select(AgentMemoryAudit).where(AgentMemoryAudit.entry_id == row.id,
                AgentMemoryAudit.revision == row.revision - 1))
            saved = prior.snapshot_json if prior else {}
            expires = datetime.fromisoformat(saved["expires_at"]) if saved.get("expires_at") else None
            if (saved.get("status") != "approved" or expires and expires <= datetime.now(timezone.utc)
                    or not await memory_source_valid(self.db, self.user_id, self.workspace_id,
                        {"provenance": saved.get("provenance", {})})):
                raise HTTPException(409, "A merge source expired or changed")
            restored.append((row, saved, expires))
        for row, saved, expires in restored:
            row.content, row.content_hash, row.provenance_json = saved["content"], saved["content_hash"], saved["provenance"]
            row.expires_at, row.revision = expires, row.revision + 1
            await self._invalidate(row)
            self._audit(row, "restore_merge")
        target.status, target.content, target.provenance_json = "deleted", "", {"source": "deleted"}
        target.revision += 1
        await self._invalidate(target, erase=True)
        self._audit(target, "undo_merge")
        await self.db.commit()
        await self.db.refresh(target)
        return payload(target)
