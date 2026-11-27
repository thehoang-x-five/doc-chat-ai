"""Explicit draft promotion and exact, move-safe passage anchors, never fuzzy edits."""
from uuid import uuid4
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from app.db.models import MemoriEntity, MemoriEntityFact, NotebookAssistantThread, NotebookPageState
from app.services.study.notebook_assistant_service import NotebookAssistantError, digest
from app.services.study.notebook_workspace import NotebookWorkspaceService


def locate_anchor(content, anchor):
    text = anchor["text"]
    start = content.find(text)
    if start < 0:
        return {"block_id": anchor["block_id"], "state": "deleted_or_changed"}
    if content.find(text, start + 1) >= 0:
        return {"block_id": anchor["block_id"], "state": "ambiguous"}
    return {**anchor, "start": start, "end": start + len(text), "state": "current"}


class NotebookPageService(NotebookWorkspaceService):
    async def state(self, page_hash, *, create=False, lock=True):
        statement = select(NotebookPageState).where(NotebookPageState.owner_id == self.user_id,
            NotebookPageState.workspace_id == self.workspace_id, NotebookPageState.page_key == self.page_key)
        row = await self.db.scalar(statement.with_for_update() if lock else statement)
        if row is None and create:
            row = NotebookPageState(id=uuid4(), owner_id=self.user_id, workspace_id=self.workspace_id,
                page_key=self.page_key, revision=0, page_hash=page_hash, anchors_json={}, promotion_json={})
            self.db.add(row)
            await self.db.flush()
        return row

    async def promote(self, data):
        try:
            await self._write_lock()
            await self.authorize(locked=True, allow_promoted=True)
            if not self.page_key.startswith("draft-") or digest(data.page_content) != data.expected_page_hash:
                raise NotebookAssistantError(409, "PAGE_CONFLICT", "Draft changed")
            state = await self.state(data.expected_page_hash, create=True)
            if state.promotion_json:
                receipt = state.promotion_json
                if receipt["key"] != str(data.idempotency_key) or receipt["hash"] != data.expected_page_hash:
                    raise NotebookAssistantError(409, "DRAFT_ALREADY_PROMOTED", "This draft was already saved")
                target = NotebookWorkspaceService(self.db, user_id=self.user_id, workspace_id=self.workspace_id,
                    page_key=receipt["page_key"], session_id=self.session_id)
                await target.authorize(locked=True)
                return {key: receipt[key] for key in ("page_key", "note_id")}
            threads = list(await self.db.scalars(select(NotebookAssistantThread).where(
                NotebookAssistantThread.owner_id == self.user_id, NotebookAssistantThread.workspace_id == self.workspace_id,
                NotebookAssistantThread.page_key == self.page_key).with_for_update()))
            default = next((row for row in threads if row.is_default), None)
            if (default.revision if default else 0) != data.expected_revision:
                raise NotebookAssistantError(409, "REVISION_CONFLICT", "Draft conversation changed")
            entity = await self.db.scalar(select(MemoriEntity).where(MemoriEntity.external_id == str(self.user_id),
                MemoriEntity.workspace_id == self.workspace_id).with_for_update())
            if entity is None:
                await self.db.execute(insert(MemoriEntity).values(external_id=str(self.user_id), workspace_id=self.workspace_id)
                    .on_conflict_do_nothing(constraint="uq_memori_entities_external_workspace"))
                entity = await self.db.scalar(select(MemoriEntity).where(MemoriEntity.external_id == str(self.user_id),
                    MemoriEntity.workspace_id == self.workspace_id).with_for_update())
            page = MemoriEntityFact(entity_id=entity.id, content=data.page_content, memory_type="study", source_type="study_note")
            self.db.add(page)
            await self.db.flush()
            page_key = f"note-{page.id}"
            for thread in threads:
                thread.page_key = page_key
            # Receipts and public source IDs stay unchanged; export/file bindings
            # migrate only for this owner's draft, atomically with its history.
            from app.db.models import StudyArtifact
            files = list(await self.db.scalars(select(StudyArtifact).where(StudyArtifact.workspace_id == self.workspace_id,
                StudyArtifact.created_by == self.user_id, StudyArtifact.meta_json["binding"]["page_key"].astext == self.page_key).with_for_update()))
            for file in files:
                file.meta_json = {**file.meta_json, "binding": {**file.meta_json["binding"], "page_key": page_key}}
            state.promotion_json = {"key": str(data.idempotency_key), "hash": data.expected_page_hash,
                "page_key": page_key, "note_id": page.id}
            state.revision += 1
            await self.db.commit()
            return {"page_key": page_key, "note_id": page.id}
        finally:
            await self.db.rollback()

    async def anchors(self):
        await self._read_lock()
        await self.authorize(locked=True)
        page = await self._saved_page(lock=False)
        state = await self.state(digest(page.content), lock=False)
        return {"revision": state.revision if state else 0, "page_hash": digest(page.content),
            "items": [{"thread_id": key, **locate_anchor(page.content, value)}
                for key, value in (state.anchors_json if state else {}).items()]}

    async def anchor(self, data):
        try:
            await self._write_lock()
            await self.authorize(locked=True)
            page = await self._saved_page()
            if digest(page.content) != data.page_hash or page.content[data.start:data.end] != data.text:
                raise NotebookAssistantError(409, "ANCHOR_CHANGED", "Selected passage changed")
            self.thread_id = data.thread_id
            await self._thread()
            state = await self.state(data.page_hash, create=True)
            proposed = {"block_id": str(data.block_id), "text": data.text, "start": data.start, "end": data.end}
            previous = state.anchors_json.get(str(data.thread_id))
            if previous == proposed:
                return {"revision": state.revision, "anchor": locate_anchor(page.content, proposed)}
            if state.revision != data.expected_revision:
                raise NotebookAssistantError(409, "REVISION_CONFLICT", "Page anchors changed")
            if len(state.anchors_json) >= 100 and previous is None:
                raise NotebookAssistantError(409, "ANCHOR_LIMIT", "Page anchor limit reached")
            state.anchors_json = {**state.anchors_json, str(data.thread_id): proposed}
            state.page_hash, state.revision = data.page_hash, state.revision + 1
            await self.db.commit()
            return {"revision": state.revision, "anchor": locate_anchor(page.content, proposed)}
        finally:
            await self.db.rollback()
