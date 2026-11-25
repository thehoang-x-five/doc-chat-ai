"""Extractive rolling page context with original-turn receipts, not personal memory."""
import hashlib
import json
import re

from app.services.agentic.citation_markers import strip_citation_markers

VERSION = "page-summary:v1"


def summary_entries(saved, reset_revision):
    from uuid import UUID
    if not isinstance(saved, dict) or saved.get("version") != VERSION or saved.get("reset_revision") != reset_revision:
        return []
    entries = saved.get("items", [])
    if not isinstance(entries, list):
        return []
    valid = []
    for item in entries[:64]:
        if not isinstance(item, dict) or not isinstance(item.get("revision"), int) or not isinstance(item.get("content"), str):
            continue
        try:
            UUID(item.get("id", ""))
        except (ValueError, TypeError, AttributeError):
            continue
        if item.get("importance") not in (0.5, 1) or not isinstance(item.get("hash"), str):
            continue
        valid.append(item)
    return valid


def turn_digest(turn):
    return hashlib.sha256(json.dumps([turn.question, turn.answer, turn.evidence_json, turn.attachment_hash],
        sort_keys=True, default=str).encode()).hexdigest()


def summary_item(turn):
    question = strip_citation_markers(turn.question or "")
    answer = strip_citation_markers(turn.answer or "")
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", answer) if part.strip()]
    # Whole original paragraphs only; no model interpretation, invented facts or split quantities.
    selected, size = [], len(question.encode())
    for paragraph in paragraphs:
        cost = len(paragraph.encode())
        if size + cost > 1600:
            continue
        selected.append(paragraph)
        size += cost
        if len(selected) == 2:
            break
    return {"id": str(turn.id), "revision": turn.revision, "hash": turn_digest(turn),
        "content": question + ("\n" + "\n\n".join(selected) if selected else ""),
        "importance": 1 if re.search(r"remember|agreed|must|deadline|goal|ghi nhớ|thống nhất|mục tiêu|bắt buộc",
            question, re.I) else 0.5}


def advance_summary(thread, turn):
    items = summary_entries(thread.summary_json, thread.reset_revision)
    items = [item for item in items if item.get("id") != str(turn.id)] + [summary_item(turn)]
    # Keep important constraints plus recent summaries, with a fixed storage/prompt bound.
    priority = sorted(items, key=lambda item: (-item.get("importance", 0.5), -item["revision"]))
    kept, size = [], 0
    for item in priority:
        cost = len(item["content"].encode()) + 128
        if len(kept) < 64 and size + cost <= 24000:
            kept.append(item)
            size += cost
    thread.summary_json = {"version": VERSION, "reset_revision": thread.reset_revision,
        "through_revision": turn.revision, "method": "extractive_original_paragraphs",
        "items": sorted(kept, key=lambda item: item["revision"])}
