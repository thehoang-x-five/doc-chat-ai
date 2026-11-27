"""Explicit page conversations and user-approved edits, without a model call."""
from datetime import datetime, timezone
import json
from uuid import UUID, NAMESPACE_URL, uuid4, uuid5
import anyio

from sqlalchemy import func, select

from app.db.models import MemoriEntity, MemoriEntityFact, NotebookAssistantThread, NotebookAssistantTurn, NotebookEditProposal
from app.services.study.notebook_assistant_service import NotebookAssistantService, NotebookAssistantError, digest
from app.services.study.notebook_edit_contract import apply_notebook_edit


def thread_dto(row):
    return {"id": row.id, "title": row.title, "is_default": row.is_default,
        "revision": row.revision, "created_at": row.created_at, "updated_at": row.updated_at}


def proposal_dto(row):
    return {"id": row.id, "thread_id": row.thread_id, "message_id": row.turn_id,
        "operation": row.operation, "base_hash": row.base_hash, "start": row.start, "end": row.end,
        "original": row.original, "replacement": row.replacement, "status": row.status,
        "result_hash": row.result_hash, "created_at": row.created_at, "resolved_at": row.resolved_at,
        "artifact": row.artifact_json or None,
        "anchor_version": "page-codepoint:v1"}


class NotebookWorkspaceService(NotebookAssistantService):
    async def _saved_page(self, *, lock=True):
        if not self.page_key.startswith("note-"):
            raise NotebookAssistantError(409, "SAVE_PAGE_FIRST", "Save the page before creating conversations or edit proposals")
        # Ownership is checked in this statement as well as admission; there is no admin override.
        statement = select(MemoriEntityFact).join(MemoriEntity).where(
            MemoriEntityFact.id == int(self.page_key[5:]), MemoriEntityFact.memory_type == "study",
            MemoriEntity.external_id == str(self.user_id), MemoriEntity.workspace_id == self.workspace_id,
        ).execution_options(populate_existing=True)
        if lock:
            statement = statement.with_for_update(of=MemoriEntityFact)
        page = await self.db.scalar(statement)
        if page is None:
            raise NotebookAssistantError(404, "PAGE_UNAVAILABLE", "Notebook page not found")
        return page

    async def threads(self, *, offset=0, limit=50):
        await self._read_lock()
        await self.authorize(locked=True)
        rows = list(await self.db.scalars(select(NotebookAssistantThread).where(
            NotebookAssistantThread.owner_id == self.user_id, NotebookAssistantThread.workspace_id == self.workspace_id,
            NotebookAssistantThread.page_key == self.page_key,
        ).order_by(NotebookAssistantThread.created_at, NotebookAssistantThread.id).offset(offset).limit(limit + 1)))
        return {"page_key": self.page_key, "items": [thread_dto(row) for row in rows[:limit]],
            "next_offset": offset + limit if len(rows) > limit else None}

    async def create_thread(self, data):
        try:
            await self._write_lock()
            await self.authorize(locked=True)
            await self._saved_page()
            key = uuid5(NAMESPACE_URL, f"thedocai:notebook:{self.user_id}:{self.workspace_id}:{self.page_key}:{data.idempotency_key}")
            title = data.title.strip()
            existing = await self.db.get(NotebookAssistantThread, key, populate_existing=True)
            if existing is not None:
                if (existing.owner_id, existing.workspace_id, existing.page_key, existing.is_default, existing.title) != (
                        self.user_id, self.workspace_id, self.page_key, False, title):
                    raise NotebookAssistantError(409, "IDEMPOTENCY_MISMATCH", "Conversation request changed")
                return thread_dto(existing)
            count = await self.db.scalar(select(func.count()).select_from(NotebookAssistantThread).where(
                NotebookAssistantThread.owner_id == self.user_id, NotebookAssistantThread.workspace_id == self.workspace_id,
                NotebookAssistantThread.page_key == self.page_key))
            if count >= 100:
                raise NotebookAssistantError(409, "THREAD_LIMIT", "At most 100 conversations per page")
            row = NotebookAssistantThread(id=key, owner_id=self.user_id, workspace_id=self.workspace_id,
                page_key=self.page_key, is_default=False, title=title, revision=0, reset_revision=0)
            self.db.add(row)
            await self.db.flush()
            result = thread_dto(row)
            self.check_cancelled()
            await self.db.commit()
            return result
        finally:
            with anyio.CancelScope(shield=True):
                await self.db.rollback()

    async def _live_turn(self, thread, key, *, lock=True):
        statement = select(NotebookAssistantTurn).where(NotebookAssistantTurn.id == key,
            NotebookAssistantTurn.thread_id == thread.id, NotebookAssistantTurn.revision > thread.reset_revision,
            NotebookAssistantTurn.answer.is_not(None))
        if lock:
            statement = statement.with_for_update(read=True)
        turn = await self.db.scalar(statement.execution_options(populate_existing=True))
        if turn is None:
            raise NotebookAssistantError(404, "ANSWER_UNAVAILABLE", "Saved answer not found")
        await self._validate_sources(self._turn_context(turn), lock=lock, receipt=turn.evidence_json)
        from app.services.study.document_file_repository import answer_file_unavailable
        if answer_file_unavailable(turn.evidence_json or {}):
            raise NotebookAssistantError(409, "ANSWER_UNAVAILABLE", "Saved answer is not eligible for editing")
        return turn

    async def proposals(self, *, offset=0, limit=20):
        await self._read_lock()
        await self.authorize(locked=True)
        thread = await self._thread()
        if thread is None:
            return {"items": [], "next_offset": None}
        rows = list(await self.db.scalars(select(NotebookEditProposal).where(NotebookEditProposal.thread_id == thread.id)
            .order_by(NotebookEditProposal.created_at.desc(), NotebookEditProposal.id.desc()).offset(offset).limit(limit + 1)))
        items = []
        for row in rows[:limit]:
            try:
                await self._live_turn(thread, row.turn_id)
                if row.artifact_json:
                    from app.services.study.notebook_artifacts import reference
                    await reference(self.db, owner=self.user_id, workspace=self.workspace_id,
                        kind=row.artifact_json["kind"], key=UUID(row.artifact_json["id"]), expected=row.artifact_json)
            except NotebookAssistantError as exc:
                if exc.code not in {"SOURCE_UNAVAILABLE", "ANSWER_UNAVAILABLE", "ARTIFACT_UNAVAILABLE"}:
                    raise
                # Keep identity/status for pagination, never return revoked source prose.
                items.append({"id": row.id, "status": "unavailable"})
                continue
            items.append(proposal_dto(row))
        return {"items": items, "next_offset": offset + limit if len(rows) > limit else None}

    async def suggest(self, data):
        try:
            await self._write_lock()
            await self.authorize(locked=True)
            page = await self._saved_page()
            thread = await self._thread()
            if thread is None:
                raise NotebookAssistantError(404, "THREAD_UNAVAILABLE", "Conversation not found")
            turn = await self._live_turn(thread, data.message_id)
            excluded = {"idempotency_key"} | ({"artifact_id", "artifact_kind"} if data.artifact_id is None else set())
            payload_hash = digest(json.dumps(data.model_dump(mode="json", exclude=excluded), sort_keys=True))
            request_key = digest(str(data.idempotency_key))
            existing = await self.db.scalar(select(NotebookEditProposal).where(
                NotebookEditProposal.thread_id == thread.id, NotebookEditProposal.request_key == request_key))
            if existing is not None:
                if existing.request_hash != payload_hash:
                    raise NotebookAssistantError(409, "IDEMPOTENCY_MISMATCH", "Proposal request changed")
                if existing.artifact_json:
                    from app.services.study.notebook_artifacts import reference
                    await reference(self.db, owner=self.user_id, workspace=self.workspace_id,
                        kind=existing.artifact_json["kind"], key=UUID(existing.artifact_json["id"]), expected=existing.artifact_json)
                return proposal_dto(existing)
            if digest(page.content) != data.page_hash or turn.page_hash != data.page_hash:
                raise NotebookAssistantError(409, "PAGE_CONFLICT", "Page changed since this answer; reload and ask explicitly again")
            if len(page.content) > 60000 or data.end > len(page.content):
                raise NotebookAssistantError(422, "NOTE_EDIT_ANCHOR", "Invalid page passage")
            count = await self.db.scalar(select(func.count()).select_from(NotebookEditProposal).where(
                NotebookEditProposal.thread_id == thread.id))
            if count >= 200:
                raise NotebookAssistantError(409, "PROPOSAL_LIMIT", "Reset this conversation or use a new conversation")
            original = page.content[data.start:data.end]
            replacement = "" if data.operation == "delete" else turn.answer
            artifact = {}
            if data.artifact_id:
                from app.services.study.notebook_artifacts import reference, markdown
                artifact = await reference(self.db, owner=self.user_id, workspace=self.workspace_id,
                    kind=data.artifact_kind, key=data.artifact_id)
                replacement = markdown(artifact)
            if data.operation == "insert" and page.content and not page.content.endswith("\n\n"):
                replacement = "\n\n" + replacement
            try:
                apply_notebook_edit(page.content, operation=data.operation, start=data.start, end=data.end,
                    original=original, replacement=replacement)
            except ValueError as exc:
                raise NotebookAssistantError(422, str(exc), "Invalid edit proposal") from exc
            row = NotebookEditProposal(id=uuid4(), thread_id=thread.id, turn_id=turn.id, request_key=request_key,
                request_hash=payload_hash, operation=data.operation, base_hash=data.page_hash, start=data.start,
                end=data.end, original=original, replacement=replacement, status="pending", artifact_json=artifact)
            self.db.add(row)
            await self.db.flush()
            result = proposal_dto(row)
            self.check_cancelled()
            await self.db.commit()
            return result
        finally:
            with anyio.CancelScope(shield=True):
                await self.db.rollback()

    async def resolve(self, proposal_id: UUID, data):
        try:
            enrich = False
            await self._write_lock()
            await self.authorize(locked=True)
            page = await self._saved_page()
            # Join scope before reading proposal payload, including guessed UUIDs.
            row = await self.db.scalar(select(NotebookEditProposal).join(NotebookAssistantThread).where(
                NotebookEditProposal.id == proposal_id, NotebookAssistantThread.owner_id == self.user_id,
                NotebookAssistantThread.workspace_id == self.workspace_id, NotebookAssistantThread.page_key == self.page_key,
            ).with_for_update(of=NotebookEditProposal).execution_options(populate_existing=True))
            if row is None:
                raise NotebookAssistantError(404, "PROPOSAL_UNAVAILABLE", "Proposal not found")
            thread = await self.db.get(NotebookAssistantThread, row.thread_id, populate_existing=True)
            target = "accepted" if data.decision == "accept" else "rejected"
            if row.status not in {"pending", target}:
                raise NotebookAssistantError(409, "PROPOSAL_RESOLVED", "Proposal already resolved differently")
            if data.decision == "reject":
                if row.status == "pending":
                    row.status, row.resolved_at = target, datetime.now(timezone.utc)
                result = {"proposal": {"id": row.id, "status": row.status}}
            else:
                self.thread_id = thread.id
                await self._live_turn(thread, row.turn_id)
                if row.artifact_json:
                    from app.services.study.notebook_artifacts import reference
                    await reference(self.db, owner=self.user_id, workspace=self.workspace_id,
                        kind=row.artifact_json["kind"], key=UUID(row.artifact_json["id"]), expected=row.artifact_json)
                actual_hash = digest(page.content)
                if row.status == "accepted":
                    if actual_hash != row.result_hash or data.expected_page_hash not in {row.base_hash, row.result_hash}:
                        raise NotebookAssistantError(409, "PAGE_CONFLICT", "Page changed after acceptance")
                else:
                    if actual_hash != row.base_hash or data.expected_page_hash != row.base_hash:
                        raise NotebookAssistantError(409, "PAGE_CONFLICT", "Page changed; proposal was not applied")
                    try:
                        content = apply_notebook_edit(page.content, operation=row.operation, start=row.start, end=row.end,
                            original=row.original, replacement=row.replacement)
                    except ValueError as exc:
                        raise NotebookAssistantError(409, str(exc), "Page changed; proposal was not applied") from exc
                    if content != page.content:
                        enrich = True
                        from app.services.memori import MemoriManager, MemoriConfig
                        manager = MemoriManager(self.db, MemoriConfig(entity_id=str(self.user_id), workspace_id=self.workspace_id))
                        await manager.remove_graph_evidence_for_fact(page.id)
                        page.content = content
                        page.content_vi = content if page.source_language == "vi" else None
                        page.content_en = content if page.source_language == "en" else None
                        page.content_embedding = None
                    row.status, row.result_hash, row.resolved_at = target, digest(content), datetime.now(timezone.utc)
                result = {"proposal": proposal_dto(row), "page_content": page.content, "page_hash": row.result_hash}
            self.check_cancelled()
            await self.db.flush()
            await self.db.commit()
            if enrich:
                from app.queue.tasks.memori_tasks import queue_memori_fact_enrichment
                queue_memori_fact_enrichment(fact_ids=[page.id], entity_id=str(self.user_id), workspace_id=str(self.workspace_id),
                    conversation_id=str(page.conversation_id) if page.conversation_id else None)
            return result
        finally:
            with anyio.CancelScope(shield=True):
                await self.db.rollback()
