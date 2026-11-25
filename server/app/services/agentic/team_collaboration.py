"""Bounded near-verbatim duplicate hints; never rewrite a verified answer directly."""
import re
from difflib import SequenceMatcher

from app.services.agentic.citation_markers import strip_citation_markers


def repeated_public_reply(content, public, question):
    if re.search(r"summari[sz]e|recap|repeat|tóm tắt|tổng hợp|nhắc lại|đầy đủ|full answer", question, re.I):
        return False
    def normalized(value):
        return re.sub(r"\s+", " ", strip_citation_markers(value).casefold()).strip()
    draft = normalized(content)
    if len(draft) < 150:
        return False
    return any(len(previous := normalized(item.get("content", ""))) >= 150
        and SequenceMatcher(None, draft, previous, autojunk=False).ratio() >= 0.92 for item in public)
