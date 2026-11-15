"""Shared evidence decisions. Retrieval relevance is never answer confidence.

This module has no network, memory or retrieval privileges. Callers supply only
currently authorized evidence and a typed claim verification, then publish the
returned text rather than the unreviewed draft.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from typing import Literal
from uuid import UUID, uuid5, NAMESPACE_URL

from pydantic import BaseModel, Field

from app.services.agentic.citation_markers import citation_indices, strip_citation_markers
from app.services.agentic.contracts import Evidence, EvidenceLocator, VerificationResult
from app.services.agents.critic_agent import CriticVerificationAgent

POLICY_VERSION = "shared-evidence:v1"
EvidenceState = Literal["supported", "partial", "missing", "conflict", "unavailable", "error"]


def normalized_query(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold().replace("đ", "d"))
    return re.sub(r"\s+", " ", "".join(c for c in value if not unicodedata.combining(c))).strip()


class SourceIntent(BaseModel):
    source_specific: bool = False
    freshness_required: bool = False
    web_requested: bool = False
    # This is bounded bilingual routing, not a learned or calibrated classifier.
    method: Literal["bounded_vi_en_rules"] = "bounded_vi_en_rules"


def source_intent(question: str) -> SourceIntent:
    text = normalized_query(question)
    # Waiving generic materials is not requesting document facts. Keep other
    # source mentions (especially invoices/contracts) in the same question.
    source_text = re.sub(
        r"\b(?:khong|chang) (?:can(?: den)?|dung|su dung|dua vao|tham chieu) "
        r"(?:bat ky )?(?:nguon(?: hoc lieu)?|hoc lieu|tai lieu)(?: nao)?\b|"
        r"\bwithout (?:using |referring to )?(?:the |any )?(?:uploaded |attached )?"
        r"(?:documents?|files?|sources?|reference materials?)\b|"
        r"\bno (?:documents?|sources?|materials?) (?:are )?(?:needed|required)\b",
        " ", text)
    private = bool(re.search(
        r"\b(?:according to|in (?:the|my|our|this) (?:document|file|report|contract)|"
        r"uploaded|attached|invoice|my contract|the report|tai lieu|hoc lieu|"
        r"tep (?:nay|dinh kem)|file (?:nay|cua toi)|hoa don|hop dong|bao cao|"
        r"theo (?:nguon|giao trinh|sach)|trong (?:sach|pdf|docx))\b", source_text))
    fresh = bool(re.search(
        r"\b(?:latest|up.to.date|current (?:price|version|news|law|rate|president)|"
        r"today.s (?:news|price|weather)|moi nhat|hien nay|hien tai|"
        r"gia hom nay|tin hom nay|thoi tiet hom nay)\b", text))
    web = bool(re.search(r"\b(?:search (?:the )?(?:web|internet)|look (?:it )?up online|"
                         r"tim (?:kiem )?(?:tren )?(?:web|mang|internet)|tra cuu tren mang)\b", text))
    return SourceIntent(source_specific=private, freshness_required=fresh, web_requested=web)


class EvidenceDecision(BaseModel):
    version: str = POLICY_VERSION
    state: EvidenceState
    basis: Literal["sources", "background", "limitation"]
    intent: SourceIntent
    supported_claims: int = 0
    assessed_claims: int = 0
    gaps: list[str] = Field(default_factory=list)
    next_action: Literal["answer", "retrieve", "ask_source", "offer_web", "retry"]
    source_only: bool = False
    # The gate covers the catalog, not all facts in the world or completeness.
    support_scope: Literal["catalogued_claims_only"] = "catalogued_claims_only"
    score_semantics: Literal["not_accuracy_probability"] = "not_accuracy_probability"
    sources: list[dict] = Field(default_factory=list)


class PublishedAnswer(BaseModel):
    content: str
    decision: EvidenceDecision


def limitation(question: str, state: EvidenceState, *, fresh: bool = False) -> str:
    vi = bool(re.search(r"[^\x00-\x7f]", question))
    if state in {"error", "unavailable"}:
        return ("Chưa đọc được nguồn do dịch vụ truy xuất chưa sẵn sàng. Bạn có thể thử lại; "
                "đây không phải kết luận tài liệu không có thông tin." if vi else
                "The source service is unavailable. Please retry; this does not mean the documents lack the information.")
    if fresh:
        return ("Chưa có nguồn cập nhật để xác minh thông tin này. Bạn có thể cung cấp nguồn mới "
                "hoặc cho phép tìm trên web khi dịch vụ khả dụng." if vi else
                "There is no current source to verify this. Please provide a recent source or permit web research when available.")
    if state == "conflict":
        return ("Các nguồn hoặc kết luận đang mâu thuẫn; chưa thể xác nhận phần còn lại. "
                "Cần đối chiếu phiên bản và nguồn gốc trước khi kết luận." if vi else
                "The sources or claims conflict. Check their versions and provenance before concluding.")
    return ("Các đoạn trích đã truy xuất chưa đủ để xác minh phần còn thiếu. "
            "Bạn vui lòng cung cấp đúng tài liệu hoặc dữ kiện cần đối chiếu." if vi else
            "The retrieved excerpts do not establish the missing information. Please provide the relevant source or data.")


def publish_answer(*, question: str, draft: str, evidence: list[Evidence],
                   verification: VerificationResult | None = None, source_only: bool = False,
                   retrieval_state: Literal["ok", "error", "unavailable"] = "ok",
                   verification_failed: bool = False) -> PublishedAnswer:
    """Fail closed on source claims, without forbidding general explanations."""
    intent = source_intent(question)
    indices = citation_indices(draft)
    invalid = any(index < 1 or index > len(evidence) for index in indices)
    claims = CriticVerificationAgent.draft_claims(draft, evidence)
    factual = [c for c in claims if c.claim_type.value == "factual"]
    checked = {c.claim_id: c for c in verification.claims} if verification else {}
    contradictory = {c.claim_id for c in checked.values() if c.status.value == "contradicted"}
    supported = [c for c in factual if c.evidence_ids and c.id in checked
                 and checked[c.id].status.value == "supported"
                 and set(c.evidence_ids).issubset(checked[c.id].evidence_ids)
                 and all(item in {e.id for e in evidence} for item in checked[c.id].evidence_ids)]
    fresh_sources = any(e.source_type == "web" and e.document_id is None and e.tool_name == "web_research"
        and any(p.get("kind") == "consented_web_fetch" for p in e.provenance) for e in evidence)
    require_sources = source_only or intent.source_specific or intent.freshness_required or intent.web_requested
    state: EvidenceState = ("error" if retrieval_state == "error" or verification_failed else
                            "unavailable" if retrieval_state == "unavailable" else
                            "conflict" if contradictory else "partial" if evidence else "missing")
    gaps = []
    if invalid:
        gaps.append("invalid_citation")
    if verification_failed:
        gaps.append("verification_unavailable")
    if intent.freshness_required and not fresh_sources:
        gaps.append("freshness_unverified")
    if verification and verification.decision_issues:
        gaps.append("verification_contract_issues")
    if verification and verification.action != "accept":
        gaps.append("verification_not_accepted")
    all_supported = bool(factual) and len(supported) == len(factual) and not invalid and not contradictory
    if all_supported and not gaps and retrieval_state == "ok":
        return PublishedAnswer(content=draft, decision=EvidenceDecision(state="supported", basis="sources",
            intent=intent, supported_claims=len(supported), assessed_claims=len(factual),
            next_action="answer", source_only=source_only, sources=source_references(supported, evidence)))
    # General prose/code/recommendations without numbered claims need not enter
    # a research workflow. A label distinguishes knowledge from verified sources.
    if not require_sources and not indices and retrieval_state == "ok" and not verification_failed:
        content = strip_citation_markers(draft).strip()
        label = "Kiến thức AI bổ sung" if re.search(r"[^\x00-\x7f]", question) else "Additional AI knowledge"
        if factual and label.casefold() not in content.casefold():
            content = f"**{label}**\n\n{content}"
        return PublishedAnswer(content=content, decision=EvidenceDecision(state=state, basis="background",
            intent=intent, assessed_claims=len(factual), gaps=["not_source_verified"], next_action="answer"))
    # Never authorize model-added claims or citations from a Critic rewrite.
    # Partial publication uses original catalog text with exact supported IDs.
    usable = supported if not invalid and not verification_failed and not (verification and verification.action == "refuse") and not (intent.freshness_required and not fresh_sources) else []
    content = "\n\n".join(c.text for c in usable)
    if len(supported) != len(factual):
        gaps.append("unsupported_claims")
    content = (content + "\n\n" if content else "") + limitation(question, state, fresh=intent.freshness_required)
    return PublishedAnswer(content=content, decision=EvidenceDecision(state=state, basis="sources" if usable else "limitation",
        intent=intent, supported_claims=len(usable), assessed_claims=len(factual), gaps=list(dict.fromkeys(gaps)),
        next_action="retry" if state in {"error", "unavailable"} else
                    "offer_web" if (intent.freshness_required or intent.web_requested) and not source_only else "ask_source",
        source_only=source_only, sources=source_references(usable, evidence)))


def source_references(claims, evidence):
    ids = {value for claim in claims for value in claim.evidence_ids}
    return [{"id": str(e.id), "title": e.title, "url": e.locator.source_url,
             "origin": "web" if e.document_id is None and e.source_type == "web" else "document"}
            for e in evidence if e.id in ids]


def citations_to_evidence(citations: list[dict], *, workspace_id: UUID) -> list[Evidence]:
    """Adapt current canonical sources; callers must filter ACLs before this."""
    result = []
    for item in citations:
        content = str(item.get("content") or item.get("quote") or "")
        digest = hashlib.sha256(content.encode()).hexdigest()
        def as_uuid(value):
            return UUID(str(value)) if value else None
        result.append(Evidence(id=as_uuid(item.get("evidence_id")) or uuid5(NAMESPACE_URL,
            f"{workspace_id}:{item.get('chunk_id')}:{digest}"), excerpt=content, content_hash=digest,
            source_type="web" if not item.get("document_id") and (item.get("locator") or {}).get("source_url") else "document",
            document_id=as_uuid(item.get("document_id")), chunk_id=as_uuid(item.get("chunk_id")),
            title=str(item.get("document_title") or ""), provenance=item.get("provenance") or [],
            locator=EvidenceLocator(page_start=item.get("page"), page_end=item.get("page_end"),
                source_url=(item.get("locator") or {}).get("source_url")),
            access_scope=f"workspace:{workspace_id}",
            tool_name="web_research" if not item.get("document_id") and (item.get("locator") or {}).get("source_url") else "chat_retrieval",
            tool_version="v1"))
    return result


def repair_queries(query: str, original: str | None = None) -> list[str]:
    """At most two internal queries; no ACL/source widening or outbound search."""
    candidates = [original or query]
    lexical = " ".join(re.findall(r"[^\W_]+", query, re.UNICODE))[:500]
    if lexical and normalized_query(lexical) != normalized_query(query):
        candidates.append(lexical)
    return list(dict.fromkeys(value.strip() for value in candidates if value.strip()))[:2]


def failed_retrieval(diagnostics: dict) -> bool:
    return any(isinstance(value, dict) and value.get("status") in {"error", "timeout", "unavailable", "hybrid_error"}
               for value in diagnostics.values())
