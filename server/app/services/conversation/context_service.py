"""Shared, scoped conversation context for Chat and independent Agent deliveries.

This service reads committed operational state; it neither approves memories
nor treats previous answers as current evidence. No shared mutable history/cache.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from dataclasses import dataclass
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select

from app.db.models import Conversation, ConversationSummary, Message, MessageRole, WorkspaceUser
from app.services.conversation.context_ranking import ContextItem, local_semantic_scores, pack, ranked
from app.services.conversation.rolling_summary_service import summary_lineage

CONTEXT_VERSION = "scoped-context:v1"


@dataclass(frozen=True)
class ContextScope:
    user_id: UUID
    workspace_id: UUID
    conversation_id: UUID
    surface: str = "chat"
    actor_id: UUID | None = None

    def __post_init__(self):
        if self.surface not in {"chat", "agent", "group"}:
            raise ValueError("Unsupported memory surface")
        if any(not isinstance(value, UUID) for value in (self.user_id, self.workspace_id, self.conversation_id)):
            raise ValueError("Authenticated conversation scope is required")


@dataclass(frozen=True)
class ContextBundle:
    scope: ContextScope
    items: tuple[ContextItem, ...]
    recall_method: str
    continuation_work: tuple[dict, ...] = ()
    continuation_goal: ContextItem | None = None

    def text(self, *kinds: str) -> str:
        return "\n".join(f"{item.role}: {item.content}" for item in self.items if not kinds or item.kind in kinds)

    def history(self) -> list[dict]:
        return [{"role": item.role, "content": item.content} for item in self.items if item.kind == "recent"]

    def receipt(self) -> dict:
        return {"version": CONTEXT_VERSION, "surface": self.scope.surface,
            "recall_method": self.recall_method, "items": [{"kind": item.kind, "id": item.id,
                "source_id": item.source_id, "source_hash": item.source_hash, "revision": item.revision}
                for item in self.items], "bytes": sum(len(item.content.encode()) for item in self.items)}


def message_digest(row) -> str:
    lineage = summary_lineage([row])
    continuation = (row.message_metadata or {}).get("continuation")
    return hashlib.sha256((lineage + json.dumps(continuation, sort_keys=True)).encode()).hexdigest() if continuation else lineage


def is_continuation_request(query: str) -> bool:
    """Bounded navigation hint, never a data grant or semantic correctness claim."""
    normalized = unicodedata.normalize("NFKD", query.casefold()).strip()
    normalized = "".join(char for char in normalized if not unicodedata.combining(char))
    return len(normalized) <= 200 and bool(re.match(r"^(?:tiep tuc|lam tiep|continue|carry on|resume)\b", normalized))


async def select_context_items(items, query, budgets, *, summaries=(), goals=(), max_episodes=8):
    """Shared bounded selection; domain adapters still authorize every item."""
    recent = [item for item in items if item.kind == "recent"]
    older = [item for item in items if item.kind == "episode"]
    semantic, method = await local_semantic_scores(query, older)
    episodes = ranked(older, query, semantic)[:max_episodes]
    selected_summaries = list(summaries[:1]) + ranked(list(summaries[1:]), query)[:2]
    selected = pack([*recent, *selected_summaries, *episodes, *goals], budgets)
    ordered = tuple(reversed([item for item in selected if item.kind == "recent"])) + tuple(
        item for item in selected if item.kind != "recent")
    return ordered, method


class ContextService:
    def __init__(self, session):
        self.session = session

    async def access(self, scope: ContextScope):
        member = await self.session.scalar(select(WorkspaceUser.user_id).where(
            WorkspaceUser.user_id == scope.user_id, WorkspaceUser.workspace_id == scope.workspace_id))
        room = await self.session.scalar(select(Conversation.id).where(Conversation.id == scope.conversation_id,
            Conversation.workspace_id == scope.workspace_id, Conversation.deleted_at.is_(None)))
        if member is None or room is None:
            raise HTTPException(404, "Conversation context is unavailable")

    async def build(self, scope: ContextScope, query: str, *, anchor=None, edit=False, members=()) -> ContextBundle:
        from app.services.agentic.chat_context import before_message, blocked_history, public_work_context
        await self.access(scope)
        if anchor is not None and (anchor.conversation_id != scope.conversation_id or anchor.created_by != scope.user_id):
            raise HTTPException(409, "Invalid conversation context boundary")
        statement = select(Message).where(Message.conversation_id == scope.conversation_id,
            Message.created_by == scope.user_id, Message.role.in_([MessageRole.USER, MessageRole.ASSISTANT]))
        if anchor is not None:
            statement = statement.where(before_message(anchor))
        rows = list(await self.session.scalars(statement.order_by(Message.created_at.desc(), Message.id.desc())
            .limit(2000).execution_options(populate_existing=True)))
        rows = [row for row in rows if not blocked_history(row)]
        from app.services.agentic.citation_markers import strip_citation_markers
        from types import SimpleNamespace
        public_scope = SimpleNamespace(group_snapshot=SimpleNamespace(members=members) if members else None)
        latest_answer = next((row for row in rows if row.role == MessageRole.ASSISTANT), None)
        continuation = ((latest_answer.message_metadata or {}).get("continuation") or {}) if latest_answer else {}
        carry = bool(members and continuation.get("version") == "user-turn-continuation:v1"
            and continuation.get("requires_user_turn") is True)
        goal = None
        if carry and is_continuation_request(query):
            reference = continuation.get("goal_message_id") or continuation.get("source_user_message_id")
            start = next((index for index, row in enumerate(rows)
                if str(row.id) == reference and row.role == MessageRole.USER), None)
            if start is not None:
                # Legacy handoffs pointed at the word "continue". Walk only
                # the same bounded public branch, never a private checkpoint.
                source = next((row for row in rows[start:start + 32] if row.role == MessageRole.USER
                    and not is_continuation_request(row.content or "")), None)
                if source is not None:
                    goal = ContextItem(id=f"goal:{source.id}", kind="goal", content=source.content,
                        source_id=str(source.id), source_hash=message_digest(source), role="user", updated_at=source.created_at)
        items = []
        for index, row in enumerate(rows):
            if goal is not None and str(row.id) == goal.source_id:
                continue
            content = strip_citation_markers(row.content or "")[:2400]
            if members:
                public = public_work_context((row.message_metadata or {}).get("collaboration", []), public_scope, max_chars=2400)
                if public and not (carry and row.id == latest_answer.id):
                    content += "\nPublic work (context, not evidence): " + json.dumps(public, ensure_ascii=False)
                if ((row.message_metadata or {}).get("continuation") or {}).get("requires_user_turn"):
                    content += ("\nThis turn ended at its input budget with unfinished work. On a user continuation, "
                        "advance the original goal using completed public work, not a failed private draft. "
                        "Prior source facts require current authorized evidence, not old citation numbers.")
            items.append(ContextItem(id=f"message:{row.id}", kind="recent" if index < 16 else "episode",
                content=content, source_id=str(row.id), source_hash=message_digest(row),
                role=getattr(row.role, "value", row.role).lower(), updated_at=row.created_at))
        summaries = await self.verified_summaries(scope, anchor, edit=edit)
        ordered, method = await select_context_items(items, query,
            {"recent": 10000, "summary": 6500, "episode": 4500, "goal": 8192},
            summaries=summaries, goals=[goal] if goal else [])
        continuation_work = ()
        if carry and any(item.source_id == str(latest_answer.id) for item in ordered):
            completed = [row for row in (latest_answer.message_metadata or {}).get("collaboration", [])
                if isinstance(row, dict) and row.get("kind") in {"response", "question"}]
            continuation_work = tuple(public_work_context(completed, public_scope, max_chars=4200)[-3:])
        selected_goal = next((item for item in ordered if item.kind == "goal"), None)
        return ContextBundle(scope, ordered, method, continuation_work, selected_goal)

    async def verified_summaries(self, scope, anchor, *, edit=False):
        if edit:
            return []
        from app.services.agentic.chat_context import before_message, blocked_history
        summaries = list(await self.session.scalars(select(ConversationSummary).where(
            ConversationSummary.conversation_id == scope.conversation_id).order_by(ConversationSummary.version.desc()).limit(20)))
        if not summaries:
            return []
        statement = select(Message).where(Message.conversation_id == scope.conversation_id)
        if anchor is not None:
            statement = statement.where(before_message(anchor))
        rows = list(await self.session.scalars(statement.order_by(Message.created_at, Message.id).limit(2000)
            .execution_options(populate_existing=True)))
        result = []
        for summary in summaries:
            count = summary.messages_summarized
            source = rows[:count]
            lineage = (summary.meta_json or {}).get("source_lineage")
            if (not 1 <= count <= 2000 or len(source) != count or not lineage
                    or any(row.created_by != scope.user_id or blocked_history(row) for row in source)
                    or summary_lineage(source) != lineage):
                continue
            result.append(ContextItem(id=f"summary:{summary.id}", kind="summary", content=summary.summary_text[:6000],
                source_id=str(summary.id), source_hash=hashlib.sha256((lineage + summary.summary_text).encode()).hexdigest(), revision=summary.version, role="summary"))
        return result

    async def validate(self, bundle: ContextBundle, *, anchor=None, lock=False):
        await self.access(bundle.scope)
        from app.services.agentic.chat_context import before_message
        for item in bundle.items:
            if item.kind in {"recent", "episode", "goal"}:
                query = select(Message).where(Message.id == UUID(item.source_id),
                    Message.conversation_id == bundle.scope.conversation_id, Message.created_by == bundle.scope.user_id)
                if anchor is not None:
                    query = query.where(before_message(anchor))
                if lock:
                    query = query.with_for_update()
                row = await self.session.scalar(query.execution_options(populate_existing=True))
                if row is None or message_digest(row) != item.source_hash:
                    raise HTTPException(409, "Conversation context changed during execution")
            elif item.kind == "summary":
                valid = await self.verified_summaries(bundle.scope, anchor)
                if not any(row.id == item.id and row.source_hash == item.source_hash for row in valid):
                    raise HTTPException(409, "Conversation summary changed during execution")


async def validate_context_receipt(session, context, *, lock=False):
    if not context.context_reads:
        return
    from app.services.agentic.chat_context import history_anchor
    scope = ContextScope(context.user_id, context.workspace_id, context.conversation_id,
        "group" if context.group_snapshot else "agent")
    items = tuple(ContextItem(content="", role="context", **row) for row in context.context_reads)
    await ContextService(session).validate(ContextBundle(scope, items, "revalidation"),
        anchor=await history_anchor(session, context), lock=lock)
