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
from markdown_it import MarkdownIt

from app.services.agentic.citation_markers import citation_indices, strip_citation_markers
from app.services.agentic.contracts import Evidence, EvidenceLocator, VerificationResult
from app.services.agents.critic_agent import CriticVerificationAgent
from app.services.conversation.literal_references import LiteralPartition, LiteralReferenceReceipt

POLICY_VERSION = "shared-evidence:v1"
EvidenceState = Literal["supported", "partial", "missing", "conflict", "unavailable", "error"]
_MARKDOWN = MarkdownIt("commonmark")


def unaudited_absence(text: str, evidence: list[Evidence]) -> bool:
    """Bounded VI/EN guard: silent excerpts cannot establish source-wide absence."""
    plain = " ".join(child.content for token in _MARKDOWN.parse(text) if token.type == "inline"
                     for child in token.children or [] if child.type == "text")
    plain = normalized_query(strip_citation_markers(plain)).strip(' .,:;!"\'')
    negative = re.search(
        r"\b(?:tai lieu|hoc lieu|nguon|hoa don|hop dong|files?|documents?|sources?|invoices?|contracts?)\b"
        r"[^.!?\n]{0,160}\b(?:khong (?:he )?(?:co |chua |de cap|cung cap|noi|nhac|bao gom|ton tai)|"
        r"(?:do(?:es)? not|doesn't|don't|never) (?:mention|contain|provide|discuss|include)|"
        r"(?:contains?|provides?|includes?) no |"
        r"chua (?:co|duoc|cung cap|de cap|bao gom)|chi (?:chua|co|cung cap|de cap|bao gom|gom)|"
        r"only (?:contains?|provides?|includes?|mentions?))", plain)
    if not negative:
        return False
    # A limitation explicitly scoped to retrieved passages is not a full audit.
    if re.search(r"\b(?:doan trich|phan trich|doan duoc truy xuat|retrieved passages?|excerpts?|snippets?)\b", plain):
        return False
    # A real negative quote about another field cannot prove this claim's
    # absence. The review quote remains provenance, not a semantic exemption.
    # Only literal source assertions pass this bounded guard; translated or
    # paraphrased absence may instead become scoped, independently reviewed help.
    return not any(len(plain) >= 20 and plain in normalized_query(item.excerpt) for item in evidence)


def normalized_query(value: str) -> str:
    value = unicodedata.normalize("NFKD", value.casefold().replace("đ", "d"))
    return re.sub(r"\s+", " ", "".join(c for c in value if not unicodedata.combining(c))).strip()


def supported_markdown(draft: str, claims, evidence) -> str:
    """Retain table scaffolding only around complete, originally verified rows."""
    allowed = {claim.text for claim in claims}
    lines = draft.splitlines()
    groups = {}
    for token in MarkdownIt('commonmark').enable('table').parse(draft):
        if token.type != 'table_open' or not token.map:
            continue
        start, end = token.map
        rows, members = [], []
        for line in lines[start + 2:end]:
            catalog = CriticVerificationAgent.draft_claims(line, evidence)
            if catalog and all(claim.text in allowed for claim in catalog):
                rows.append(line)
                members.extend(claim.text for claim in catalog)
        if rows:
            block = '\n'.join([*lines[start:start + 2], *rows])
            for member in members:
                groups[member] = block
    output, emitted = [], set()
    for claim in claims:
        block = groups.get(claim.text, claim.text)
        if block not in emitted:
            output.append(block); emitted.add(block)
    return '\n\n'.join(output)


def requested_source_identifiers(question: str) -> list[str]:
    """Bounded explicit VI/EN identifiers, not semantic entity resolution."""
    plain = " ".join(child.content for token in _MARKDOWN.parse(question) if token.type == "inline"
                     for child in token.children or [] if child.type == "text")
    return list(dict.fromkeys(re.findall(
        r"\b(?:hoa don|hop dong|ma tai lieu|invoice|contract|document id)\s*"
        r"(?:(?:so|ma|id|code|number)\s*)?(?:[:#]\s*)?"
        r"([a-z0-9]+(?:[-/][a-z0-9]+)+)\b", normalized_query(plain))))


def matches_source_identifier(evidence: list[Evidence], identifiers: list[str]) -> bool:
    return not identifiers or any(re.search(r"(?<![\w/-])" + re.escape(value) + r"(?![\w/-])",
        normalized_query(item.title + " " + item.excerpt)) for item in evidence for value in identifiers)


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
        r"\b(?:khong|chang) (?:can(?: (?:den|doc|dung|su dung|tra|tra cuu|tham khao))?|dung|su dung|dua vao|tham chieu) "
        r"(?:bat ky )?(?:nguon(?: hoc lieu)?|hoc lieu|tai lieu)(?: nao)?\b|"
        r"\b(?:chua|khong) (?:duoc )?(?:kiem chung|xac minh) (?:theo|dua (?:tren|vao)) "
        r"(?:nguon(?: hoc lieu)?|hoc lieu|tai lieu)\b(?=\s*(?:[,.;:]|va\b|$))|"
        r"\bwithout (?:using |referring to )?(?:the |any )?(?:uploaded |attached )?"
        r"(?:documents?|files?|sources?|reference materials?)\b|"
        r"\bno (?:documents?|sources?|materials?) (?:are )?(?:needed|required)\b",
        " ", text)
    private = bool(re.search(
        r"\b(?:according to|in (?:the|my|our|this) (?:document|file|report|contract)|"
        r"uploaded|attached|invoice|my contract|the report|tai lieu|hoc lieu|"
        r"tep (?:nay|dinh kem)|file (?:nay|cua toi)|hoa don|hop dong|bao cao|"
        r"theo (?:nguon|giao trinh|sach)|trong (?:sach|pdf|docx)|"
        r"so tai khoan(?: ngan hang| thanh toan)? (?:cua|de thanh toan)|"
        r"(?:my|our|user's) (?:bank |payment )?account(?: number)?)\b", source_text))
    # Current citation indices refer to this inbox, not time-sensitive world facts.
    freshness_text = re.sub(r"\b(?:citations?|trich dan)(?: (?:so|chi so))? hien tai\b", " ", text)
    fresh = bool(re.search(
        r"\b(?:latest|up.to.date|current (?:price|version|news|law|rate|president)|"
        r"today.s (?:news|price|weather)|moi nhat|hien nay|hien tai|"
        r"gia hom nay|tin hom nay|thoi tiet hom nay)\b", freshness_text))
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
    assistance: Literal["none", "general", "guidance"] = "none"
    literal_references: list[LiteralReferenceReceipt] = Field(default_factory=list)


class PublishedAnswer(BaseModel):
    content: str
    decision: EvidenceDecision


def limitation(question: str, state: EvidenceState, *, fresh: bool = False,
               verification_failed: bool = False, verification_budget_error: str | None = None,
               partial: bool = False) -> str:
    vi = bool(re.search(r"[^\x00-\x7f]", question))
    if state in {"error", "unavailable"}:
        if verification_budget_error:
            return ("Lượt này đã chạm giới hạn xử lý trước khi kiểm chứng xong phần trả lời. "
                "Phần chưa kiểm chứng chưa được đưa ra như kết luận; bạn có thể nhắn tiếp để kiểm tra phần còn lại." if vi else
                "This turn reached its processing limit before verification finished. Unverified claims were not published; "
                "you can ask to continue checking the remaining part.")
        if verification_failed:
            return ("Mình chưa kiểm chứng xong phần trả lời trong lượt này. Bạn có thể yêu cầu kiểm tra tiếp; "
                "điều này không có nghĩa tài liệu thiếu thông tin." if vi else
                "Answer verification could not finish this turn. You can ask to check again; "
                "this does not establish that the documents lack the information.")
        return ("Chưa đọc được nguồn do dịch vụ truy xuất chưa sẵn sàng. Bạn có thể thử lại; "
                "đây không phải kết luận tài liệu không có thông tin." if vi else
                "The source service is unavailable. Please retry; this does not mean the documents lack the information.")
    if fresh:
        return ("Chưa có nguồn cập nhật để xác minh thông tin này nên chưa thể xác nhận dữ kiện mới nhất." if vi else
                "There is no current source to verify the latest facts.")
    if state == "conflict":
        return ("Các nguồn hoặc kết luận đang mâu thuẫn; chưa thể xác nhận phần còn lại. "
                "Cần đối chiếu phiên bản và nguồn gốc trước khi kết luận." if vi else
                "The sources or claims conflict. Check their versions and provenance before concluding.")
    if partial:
        return ("Các thông tin có dẫn nguồn ở trên đã được kiểm chứng; những ý còn lại của bản trả lời "
                "chưa được xác minh trong lượt này." if vi else
                "The cited facts above were verified; the remaining draft claims were not verified this turn.")
    # Last-resort text only: the bounded assistance pass normally replaces it.
    # Do not turn an unavailable fact into a demand to upload more material.
    return ("Mình chưa xác nhận được chi tiết bạn hỏi từ phần tài liệu hiện có." if vi else
            "I cannot yet confirm that detail from the available excerpts.")


def publish_answer(*, question: str, draft: str, evidence: list[Evidence],
                   verification: VerificationResult | None = None, source_only: bool = False,
                   retrieval_state: Literal["ok", "error", "unavailable"] = "ok",
                   verification_failed: bool = False, identity_question: str | None = None,
                   verification_budget_error: str | None = None, literal_request: bool = False) -> PublishedAnswer:
    """Fail closed on source claims, without forbidding general explanations."""
    intent = source_intent(question)
    indices = citation_indices(draft)
    invalid = any(index < 1 or index > len(evidence) for index in indices)
    claims = CriticVerificationAgent.draft_claims(draft, evidence)
    factual = [c for c in claims if c.claim_type.value == "factual"]
    checked = {c.claim_id: c for c in verification.claims} if verification else {}
    requested_ids = requested_source_identifiers(identity_question or "") or requested_source_identifiers(question)
    wrong_source = {c.id for c in factual if c.evidence_ids and not matches_source_identifier(
        [item for item in evidence if item.id in c.evidence_ids], requested_ids)}
    unaudited = {c.id for c in claims if unaudited_absence(c.text,
        [item for item in evidence if item.id in c.evidence_ids])}
    contradictory = {c.claim_id for c in checked.values() if c.status.value == "contradicted"}
    supported = [c for c in factual if c.id not in unaudited and c.id not in wrong_source and c.evidence_ids and c.id in checked
                 and checked[c.id].status.value == "supported"
                 and set(c.evidence_ids).issubset(checked[c.id].evidence_ids)
                 and all(item in {e.id for e in evidence} for item in checked[c.id].evidence_ids)]
    fresh_sources = any(e.source_type == "web" and e.document_id is None and e.tool_name == "web_research"
        and any(p.get("kind") == "consented_web_fetch" for p in e.provenance) for e in evidence)
    require_sources = source_only or literal_request or intent.source_specific or intent.freshness_required or intent.web_requested
    state: EvidenceState = ("error" if retrieval_state == "error" or verification_failed else
                            "unavailable" if retrieval_state == "unavailable" else
                            "conflict" if contradictory else "partial" if evidence else "missing")
    gaps = []
    if wrong_source:
        gaps.append("requested_source_identity_unverified")
    if unaudited:
        gaps.append("unsupported_source_absence")
    if invalid:
        gaps.append("invalid_citation")
    if verification_failed:
        gaps.append("verification_unavailable")
        if verification_budget_error:
            gaps.append("verification_budget_exhausted")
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
    # Provenance belongs in metadata, not a mandatory heading or stock preamble.
    if not require_sources and not indices and retrieval_state == "ok" and not verification_failed and not unaudited:
        content = strip_citation_markers(draft).strip()
        return PublishedAnswer(content=content, decision=EvidenceDecision(state=state, basis="background",
            intent=intent, assessed_claims=len(factual), gaps=["not_source_verified"], next_action="answer"))
    # Never authorize model-added claims or citations from a Critic rewrite.
    # Partial publication uses original catalog text with exact supported IDs.
    # A refusal of the complete draft must not erase independently supported
    # original claims in a mixed answer. Never override a contract-level veto
    # or publish the refused draft/rewrite as a whole.
    partial_refusal = bool(verification and verification.action == "refuse" and supported
        and len(supported) < len(factual) and not verification.decision_issues and not contradictory)
    usable = supported if (not invalid and not verification_failed and retrieval_state == "ok"
        and not (verification and verification.decision_issues)
        and (not verification or verification.action != "refuse" or partial_refusal)
        and not (intent.freshness_required and not fresh_sources)) else []
    content = supported_markdown(draft, usable, evidence)
    if len(supported) != len(factual):
        gaps.append("unsupported_claims")
    content = (content + "\n\n" if content else "") + limitation(question, state, fresh=intent.freshness_required,
        verification_failed=verification_failed and retrieval_state == "ok",
        verification_budget_error=verification_budget_error if retrieval_state == "ok" else None,
        partial=bool(usable))
    return PublishedAnswer(content=content, decision=EvidenceDecision(state=state, basis="sources" if usable else "limitation",
        intent=intent, supported_claims=len(usable), assessed_claims=len(factual), gaps=list(dict.fromkeys(gaps)),
        next_action="retry" if state in {"error", "unavailable"} else
                    "ask_source",
        source_only=source_only, sources=source_references(usable, evidence)))


def compose_literal_references(published: PublishedAnswer, partition: LiteralPartition) -> PublishedAnswer:
    """Keep exact conversation references separate from reviewed source claims."""
    if not partition.lines or published.decision.source_only:
        return published
    decision = published.decision.model_copy(update={"literal_references": list(partition.receipts)})
    content = "\n\n".join(partition.lines)
    if partition.source_draft.strip():
        content = published.content + "\n\n" + content
    else:
        decision = decision.model_copy(update={"basis": "background", "state": "missing",
            "next_action": "answer", "gaps": ["not_source_verified"]})
    return PublishedAnswer(content=content, decision=decision)


def source_references(claims, evidence):
    ids = {value for claim in claims for value in claim.evidence_ids}
    return [{"id": str(e.id), "title": e.title, "url": e.locator.source_url,
             "origin": e.source_type if e.document_id is None and e.source_type in {"web", "image"} else "document"}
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
