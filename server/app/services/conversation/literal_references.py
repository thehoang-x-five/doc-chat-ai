"""Exact requested conversation literals, never evidence for source facts."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import select

from app.db.models import Message, MessageRole
from app.services.agentic.citation_markers import citation_indices
from app.services.conversation.context_service import ContextService


def _fold(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text.casefold().replace("\u0111", "d"))
                   if not unicodedata.combining(c))


_LABEL = r"(?:handoff code|handover code|reference code|conversation token|token|ma ban giao|ma tham chieu)(?: tam| temporary)?"
_RAW_LABEL = r"(?:handoff code|handover code|reference code|conversation token|token|m[a\u00e3] b[a\u00e0]n giao|m[a\u00e3] tham chi[e\u1ebf]u)(?: t[a\u1ea1]m| temporary)?"
_TOKEN = r"[A-Za-z0-9]+(?:[-_][A-Za-z0-9]+)+"
_DECLARATION = re.compile(_RAW_LABEL + r"\s*(?:(?:c\u1ee7a (?:t\u00f4i|b\u1ea1n|h\u1ed9i tho\u1ea1i n\u00e0y)|of mine)\s*)?"
    r"(?:(?:is|l[a\u00e0])\s*|[:=]\s*)?[`\"']?(?P<value>" + _TOKEN + r")(?![\w/-])", re.I)
_QUOTED = re.compile(r'`([^`\n]{1,160})`|"([^"\n]{1,160})"|\u201c([^\u201d\n]{1,160})\u201d')


class LiteralReferenceReceipt(BaseModel):
    kind: Literal["conversation_literal"] = "conversation_literal"
    origin: Literal["current_request", "history"]
    source_id: str | None = None
    source_hash: str
    literal_hash: str


@dataclass(frozen=True)
class LiteralReference:
    value: str
    receipt: LiteralReferenceReceipt


@dataclass(frozen=True)
class LiteralPartition:
    source_draft: str
    lines: tuple[str, ...] = ()
    receipts: tuple[LiteralReferenceReceipt, ...] = ()


def requests_literal(request: str) -> bool:
    text = _fold(request)
    command = re.search(r"\b(?:repeat|echo|return|include|quote|print|recall|remind|nhac lai|nhac dung|"
                        r"lap lai|ghi lai|tra lai|kem|cho biet)\b", text)
    return bool(command and (re.search(r"\b" + _LABEL + r"\b", text)
                            or re.search(r"\b(?:exactly|verbatim|literal|nguyen van|chinh xac)\b", text)))


def _references(text: str, origin: str, source_id: str | None, source_hash: str):
    values = [match.group("value") for match in _DECLARATION.finditer(text)]
    if origin == "current_request" and re.search(r"\b(?:exactly|verbatim|literal|nguyen van|chinh xac)\b", _fold(text)):
        values.extend(next(value for value in match.groups() if value is not None) for match in _QUOTED.finditer(text))
    return tuple(LiteralReference(value, LiteralReferenceReceipt(origin=origin, source_id=source_id,
        source_hash=source_hash, literal_hash=hashlib.sha256(value.encode()).hexdigest()))
        for value in dict.fromkeys(values) if not citation_indices(value))[:8]


async def resolve_references(*, request: str, context, bundle=None, session=None, anchor=None):
    if context.source_constraint == "source_only" or not requests_literal(request):
        return ()
    current = _references(request, "current_request", str(context.request_message_id) if context.request_message_id else None,
                          hashlib.sha256(request.encode()).hexdigest())
    if current or bundle is None or session is None or anchor is None:
        return current
    scope = bundle.scope
    if ((scope.user_id, scope.workspace_id, scope.conversation_id)
            != (context.user_id, context.workspace_id, context.conversation_id)
            or anchor.conversation_id != scope.conversation_id or anchor.created_by != scope.user_id):
        raise HTTPException(409, "Invalid literal reference scope")
    await ContextService(session).validate(bundle, anchor=anchor)
    # Read canonical user text, not an embellished item, summary or private actor state.
    selected = [item for item in bundle.items if item.kind in {"recent", "episode", "goal"} and item.role == "user"]
    references = []
    for item in selected[-24:]:
        row = await session.scalar(select(Message).where(Message.id == UUID(item.source_id),
            Message.conversation_id == scope.conversation_id, Message.created_by == scope.user_id,
            Message.role == MessageRole.USER).execution_options(populate_existing=True))
        if row is not None:
            references.extend(_references(row.content or "", "history", item.source_id, item.source_hash))
    # Ambiguous history is not permission to choose an arbitrary old token.
    unique = {reference.value: reference for reference in references}
    return tuple(unique.values()) if len(unique) == 1 else ()


def partition_literals(draft: str, references) -> LiteralPartition:
    remaining, literal_lines, receipts = [], [], []
    # Use sentence boundaries only, never comma/conjunction clauses in a mixed assertion.
    lines = [part for line in draft.splitlines() for part in re.split(r"(?<=[.!?])\s+", line)]
    for line in lines:
        stripped = re.sub(r"^\s*(?:[-*+]\s+|\d+[.)]\s+)", "", line).strip()
        match = None
        if not citation_indices(line):
            for reference in references:
                value = reference.value
                # Only the whole line can be a literal; no adjacent factual clause inherits support.
                forms = (f"`{value}`", f'"{value}"', f"\u201c{value}\u201d")
                if re.fullmatch(_TOKEN, value):
                    forms += (value,)
                for form in forms:
                    if stripped in {form, form + "."}:
                        match = reference
                    elif re.fullmatch(_TOKEN, value) and stripped.endswith((form, form + ".")):
                        prefix = stripped[:-len(form + "." if stripped.endswith(form + ".") else form)]
                        if re.fullmatch(r"(?:the |your |my )?" + _LABEL
                            + r"(?: cua (?:toi|ban|hoi thoai nay))?\s*(?::|is|la)\s*", _fold(prefix)):
                            match = reference
        if match is None:
            remaining.append(line)
        else:
            literal_lines.append(line)
            receipts.append(match.receipt)
    return LiteralPartition("\n".join(remaining), tuple(literal_lines), tuple(receipts))
