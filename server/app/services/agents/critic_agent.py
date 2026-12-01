"""Claim-level Critic with a strict, fail-closed decision contract."""

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import math
import re
import unicodedata
from typing import Any

from app.core.config import settings
from app.services.agentic.budget import BudgetExceeded, BudgetTracker, estimate_generation_cost
from app.services.agentic.citation_markers import citation_indices, strip_citation_markers
from app.services.agentic.contracts import (
    Claim,
    ClaimKind,
    ClaimVerification,
    Evidence,
    ExecutionContext,
    LearningActionType,
    LearningDecision,
    VerificationAction,
    VerificationResult,
    VerificationStatus,
)
from app.services.agentic.prompts import CRITIC_SYSTEM_PROMPT
from app.services.agentic.token_usage import (
    estimate_tokens,
    generation_usage,
    prepare_generation_usage,
)
from app.services.infrastructure.ai_providers.manager import get_ai_provider_manager
from app.services.conversation.turn_runtime import TurnRuntime, TurnScope
from app.services.learner.decision_engine import LearningDecisionEngine


logger = logging.getLogger(__name__)


class CriticVerificationAgent:
    version = "critic-verification:v17"

    def __init__(self, budget: BudgetTracker):
        self.budget = budget
        self.last_input_tokens = 0
        self.last_output_tokens = 0

    @staticmethod
    def _bounded_refusal(summary: str) -> VerificationResult:
        return VerificationResult(
            action=VerificationAction.REFUSE,
            claims=[
                ClaimVerification(
                    claim_id="critic-budget",
                    status=VerificationStatus.UNVERIFIABLE,
                    confidence=0.0,
                    reason_summary="Verification exceeded the bounded output budget.",
                )
            ],
            confidence=0.0,
            summary=summary,
        )

    @staticmethod
    def _confidence(value: Any) -> float:
        """Coerce common provider confidence variants without weakening the gate."""
        if isinstance(value, bool) or value is None:
            return 0.0
        if isinstance(value, str):
            normalized = value.strip().casefold()
            labels = {"low": 0.25, "medium": 0.5, "moderate": 0.5, "high": 0.85}
            if normalized in labels:
                return labels[normalized]
            if normalized.endswith("%"):
                try:
                    value = float(normalized[:-1].strip()) / 100.0
                except ValueError:
                    return 0.0
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            return 0.0
        if not math.isfinite(numeric):
            return 0.0
        return max(0.0, min(1.0, numeric))

    @staticmethod
    def _as_list(value: Any) -> list[Any]:
        if value is None:
            return []
        if isinstance(value, list):
            return value
        if isinstance(value, (tuple, set)):
            return list(value)
        return [value]

    @staticmethod
    def _extract_json(raw: str) -> dict[str, Any]:
        value = (raw or "").strip()
        value = re.sub(r"^```(?:json)?\s*", "", value, flags=re.IGNORECASE)
        value = re.sub(r"\s*```$", "", value)
        decoder = json.JSONDecoder()
        parsed: Any = None

        # Prefer a complete strict object, then scan past any provider preamble
        # or duplicated wrapper text without relying on greedy first/last braces.
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError:
            for start, character in enumerate(value):
                if character != "{":
                    continue
                try:
                    candidate, _end = decoder.raw_decode(value[start:])
                except json.JSONDecodeError:
                    continue
                if isinstance(candidate, dict) and (
                    "claims" in candidate or "action" in candidate
                ):
                    parsed = candidate
                    break

        if parsed is None:
            # Structured LLM output commonly contains a truncated fence,
            # trailing comma or unescaped line break. Repair syntax only; the
            # typed verification parser below still enforces every field and
            # defaults unsafe/missing decisions to REFUSE.
            from json_repair import repair_json

            repaired = repair_json(value, return_objects=True)
            if isinstance(repaired, dict):
                parsed = repaired

        if not isinstance(parsed, dict):
            raise ValueError("Critic response must be a JSON object")
        return parsed

    @staticmethod
    def _evidence_text(evidence: list[Evidence]) -> str:
        parts = []
        for index, item in enumerate(evidence, start=1):
            if not item.excerpt.strip():
                continue
            locator = item.locator.model_dump(exclude_none=True)
            parts.append(
                f"[Evidence {index}] id={item.id} title={item.title!r} "
                f"locator={json.dumps(locator, ensure_ascii=False)}\n{item.excerpt}"
            )
        return "\n\n".join(parts)

    @staticmethod
    def _infer_claim_type(text: str) -> ClaimKind:
        if text.strip().startswith("|") and text.strip().endswith("|"):
            cells = re.split(r"(?<!\\)\|", text.strip())[1:-1]
            if any(
                citation_indices(cell)
                and CriticVerificationAgent._infer_claim_type(cell) == ClaimKind.FACTUAL
                for cell in cells
            ):
                # A missing value in another column cannot exempt this row's
                # cited factual assertions from evidence verification.
                return ClaimKind.FACTUAL
        normalized = re.sub(r"[*_`>#|]", " ", (text or "").casefold())
        normalized = re.sub(r"\s+", " ", normalized).strip()
        policy_text = unicodedata.normalize(
            "NFKD",
            normalized.replace("đ", "d").replace("–", "-").replace("—", "-"),
        ).encode("ascii", "ignore").decode("ascii")
        if re.search(
            r"\b(?:khong the|chua the)\s+(?:khang dinh|ket luan)\b|"
            r"\b(?:cannot|can't)\s+(?:assert|conclude|claim)\b",
            policy_text,
        ):
            return ClaimKind.LIMITATION
        if re.match(
            r"^(?:khong nen|dung|do not|avoid)\s+"
            r"(?:suy luan|khang dinh|xac dinh|infer|claim|identify)\b",
            policy_text,
        ):
            return ClaimKind.RECOMMENDATION
        scoped_gap = bool(re.search(
            r"\b(?:doan|trich doan|nguon|bang chung)\b[^.!?]{0,80}"
            r"\b(?:truy xuat|truy hoi|duoc truy xuat|duoc cung cap)\b|"
            r"\b(?:retrieved|supplied|provided)\s+(?:excerpts?|snippets?|passages?)\b|"
            r"\b(?:cac\s+)?doan trich\b|"
            r"\b(?:duoc tim thay|have not found|could not find)\b",
            policy_text,
        ))
        absence = bool(re.search(
            r"\b(?:nguon|tai lieu|hoc lieu)\b[^.!?]{0,90}\b(?:khong|chua)\b"
            r"[^.!?]{0,35}\b(?:co|cung cap|de cap|nhac|neu|mo ta|chua)\b|"
            r"\bkhong nguon nao\b|\bkhong co benchmark\b|"
            r"\bkhong co(?:\s+bat ky)?\s+bang chung\b[^.!?]{0,50}\btrong\b"
            r"[^.!?]{0,40}\btai lieu\b|"
            r"\b(?:documents?|sources?|materials?)\b[^.!?]{0,80}"
            r"\b(?:does? not|never|contains? no|lacks?)\b|"
            r"\bnone of the (?:documents|sources|materials)\b",
            policy_text,
        ))
        # A statement about an entire source is a verifiable factual claim,
        # not a retrieval limitation exempt from the factual evidence gate.
        if absence and not scoped_gap:
            return ClaimKind.FACTUAL
        if scoped_gap and re.search(
            r"\b(?:khong|chua)\s+(?:cung cap|de cap|nhac|neu|du|co thong tin|co bang chung)\b|"
            r"\b(?:excerpts?|snippets?|passages?)\s+(?:do not|does not)\s+"
            r"(?:mention|provide|contain|establish|describe)\b|"
            r"\b(?:have not found|could not find|duoc tim thay)\b",
            policy_text,
        ):
            return ClaimKind.LIMITATION
        if re.match(
            r"^(?:phut|minutes?)\s*\d+\s*[-\u2013\u2014-]\s*\d+\b",
            policy_text,
        ):
            return ClaimKind.RECOMMENDATION
        if (
            re.search(
                r"\b(?:khong co|chua co)(?:\s+bat ky)?\s+(?:thong tin|bang chung)\b",
                policy_text,
            )
            or re.search(
                r"\bkhong the\s+(?:dua ra|danh gia|xac minh|tong hop)\b",
                policy_text,
            )
            or re.search(
                r"\b(?:moi\s+)?ket luan\b[^.!?]{0,100}\bvuot qua gioi han\b",
                policy_text,
            )
        ):
            return ClaimKind.LIMITATION
        if re.match(
            r"^(?:\d+\s*[-–—]\s*\d+|\d+)\s*(?:phut|minutes?)\b",
            policy_text,
        ):
            return ClaimKind.RECOMMENDATION
        if re.search(
            r"\b(?:approval|approve|pending approval|save the plan|phê duyệt|"
            r"chờ phê duyệt|lưu kế hoạch)\b",
            normalized,
        ) or re.search(
            r"\b(?:can|cho|yeu cau|vui long)\b[^.!?]{0,80}"
            r"\b(?:xac nhan|phe duyet)\b[^.!?]{0,80}"
            r"\b(?:ap dung|thuc hien|luu)\b",
            policy_text,
        ):
            return ClaimKind.PROCEDURAL
        if re.search(
            r"\b(?:cannot determine|cannot conclude|unable to determine|refuse to conclude|"
            r"not enough evidence|no (?:definition|example|mention|content|information)"
            r"[^.!?]{0,80}(?:in|from) (?:the )?(?:source|sources|evidence)|"
            r"insufficient evidence|no (?:quiz|assessment|learner|learning history|confirmed memory)"
            r"[^.!?]{0,80} available|không thể xác định|không thể kết luận|chưa thể xác định|"
            r"chưa thể kết luận|không đủ bằng chứng|chưa đủ bằng chứng|thiếu dữ liệu|"
            r"không có (?:định nghĩa|ví dụ|nội dung|thông tin)"
            r"[^.!?]{0,80}(?:trong|từ) (?:các )?(?:nguồn|bằng chứng)|"
            r"(?:nguồn|tài liệu) (?:không|chưa) (?:đề cập|nêu|chứa))\b",
            normalized,
        ) or "từ chối kết luận" in normalized or re.search(
            r"\bkhông có (?:đủ )?(?:kết quả quiz|kết quả bài|bài kiểm tra|dữ liệu|"
            r"bằng chứng|lịch sử học|bộ nhớ)\b",
            normalized,
        ) or re.search(
            r"\b(?:để|to) (?:trả lời |kết luận |đề xuất )?(?:chính xác|cụ thể|reliably)"
            r"[^.!?]{0,80}\b(?:cần|need|require)\b",
            normalized,
        ) or re.search(
            r"\b(?:chua co|khong co)\s+(?:du lieu|lich su|ket qua)\s+"
            r"(?:danh gia|hoc tap|ca nhan|quiz|kiem tra)\b",
            policy_text,
        ) or re.search(
            r"\b(?:tu bia|bia dat|tu suy)(?:\s+ngoai nguon)?\b",
            policy_text,
        ) or re.search(
            r"\bkhi co them\b[^.!?]{0,140}\bke hoach\b[^.!?]{0,80}"
            r"\bca nhan hoa\b",
            policy_text,
        ) or re.search(
            r"\b(?:nguon|tai lieu|hoc lieu)(?:\s+(?:hien co|cung cap|nay))?"
            r"[^.!?]{0,80}\b(?:khong|chua)\b[^.!?]{0,50}"
            r"\b(?:co|chua|cung cap|de cap|neu|mo ta)\b",
            policy_text,
        ) or re.search(
            r"\b(?:khong co|chua co|khong nguon nao cung cap)\b[^.!?]{0,80}"
            r"\b(?:benchmark|ket qua|accuracy|do chinh xac|so sanh|mo ta chi tiet)\b",
            policy_text,
        ) or re.search(
            r"\bkhong co thong tin nao(?:\s+khac)?\b[^.!?]{0,140}"
            r"\b(?:tai lieu|hoc lieu|nguon)\b",
            policy_text,
        ):
            return ClaimKind.LIMITATION
        if re.search(
            r"^(?:\d+\s*(?:[-–—.:)]\s*)?)?(?:you can|you should|consider|review|practice|check|note|"
            r"i recommend|bạn có thể|bạn nên|hãy|nên|đề xuất|ôn|làm|tự kiểm tra|"
            r"ghi chú|chuyển sang|dành)|"
            r"\b(?:provisional next step|provisional plan|kế hoạch tạm thời|"
            r"đề xuất tạm thời|phương án tạm thời|phương án thay thế)\b",
            normalized,
        ):
            return ClaimKind.RECOMMENDATION
        if re.search(
            r"\bde\s+[^.!?]{0,80},?\s*can\s+"
            r"(?:bo sung|tim|doc|on|hoc|kiem tra|thuc hanh|thu nghiem)\b",
            policy_text,
        ):
            return ClaimKind.RECOMMENDATION
        return ClaimKind.FACTUAL

    @staticmethod
    def draft_claims(draft: str, evidence: list[Evidence]) -> list[Claim]:
        """Create deterministic claim identities before provider verification."""
        claims: list[Claim] = []
        lines = (draft or "").splitlines()
        table_separator = re.compile(
            r"\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?"
        )
        for line_index, raw_line in enumerate(lines):
            line = raw_line.strip()
            next_line = lines[line_index + 1].strip() if line_index + 1 < len(lines) else ""
            if (
                not line
                or line.startswith(("#", "```"))
                or re.fullmatch(r"[-|:\s]+", line)
                or ("|" in line and table_separator.fullmatch(next_line))
                or line.endswith(":")
            ):
                continue
            is_table_row = line.startswith("|") and line.endswith("|")
            line = re.sub(r"^(?:[-*+]\s+|\d+[.)]\s+)", "", line)
            split_pattern = (
                r"(?<=[.!?])\s+"
                if is_table_row or "(" in line or ")" in line
                else r"(?<=[.!?])\s+|(?<=[,;])\s+(?=(?:but|however|nhưng|tuy nhiên)\b)|(?<=;)\s+(?=(?:and|và)\b)"
            )
            # Parenthetical calculations share a sentence-final citation.
            # Splitting their comma clauses loses the amount's citation and
            # can publish only an orphaned tax fragment in a partial answer.
            claim_parts, start = [], 0
            for boundary in re.finditer(split_pattern, line, flags=re.IGNORECASE):
                prefix = line[:boundary.start()]
                if prefix.count("(") > prefix.count(")"):
                    continue
                claim_parts.append(line[start:boundary.start()])
                start = boundary.end()
            claim_parts.append(line[start:])
            # "Fact. [1] Next fact." cites the preceding sentence only.
            # Use prose-marker parsing so code and Markdown links cannot grant evidence.
            from app.services.agentic.citation_markers import leading_citation_end
            joined_parts = []
            for part in claim_parts:
                end = leading_citation_end(part) if joined_parts else 0
                # A source-local locator belongs to the preceding assertion,
                # but is not an authorized numeric Evidence citation.
                locator = re.match(
                    r"^\s*\(Passage\s+\d+(?::\d+)?\)(?=\s|$)",
                    part[end:], flags=re.IGNORECASE,
                ) if joined_parts else None
                if locator:
                    end += locator.end()
                    end += leading_citation_end(part[end:])
                if end:
                    joined_parts[-1] = joined_parts[-1].rstrip() + " " + part[:end].strip()
                    part = part[end:]
                if part.strip():
                    joined_parts.append(part)
            claim_parts = joined_parts
            if (
                is_table_row
                and len(claim_parts) >= 2
                and claim_parts[0].strip().endswith("?")
            ):
                # A transposed table can use a question as its row label,
                # e.g. "| Present in the sources? | Yes [1]. |". Keep the
                # label attached to its value instead of asking the Critic to
                # verify the label as a standalone factual claim.
                claim_parts = [
                    f"{claim_parts[0].rstrip()} {claim_parts[1].lstrip()}"
                ] + claim_parts[2:]
            for part in claim_parts:
                part = part.strip()
                plain = strip_citation_markers(part).strip()
                plain = re.sub(r"\s+([.,!?;:])", r"\1", plain)
                plain = re.sub(r"\s+", " ", plain)
                word_count = len(re.findall(r"\w+", plain, flags=re.UNICODE))
                # Column names, labels and numeric answers can be one-word facts.
                # Keep cited short content under the same per-claim source gate.
                if not word_count or (word_count < 3 and not citation_indices(part)):
                    continue
                evidence_ids = []
                for index in sorted(citation_indices(part)):
                    if 1 <= index <= len(evidence):
                        evidence_ids.append(evidence[index - 1].id)
                digest = hashlib.sha256(plain.casefold().encode("utf-8")).hexdigest()[:12]
                claims.append(
                    Claim(
                        id=f"c{len(claims) + 1}-{digest}",
                        text=part,
                        claim_type=CriticVerificationAgent._infer_claim_type(part),
                        evidence_ids=list(dict.fromkeys(evidence_ids)),
                    )
                )
        return claims

    @staticmethod
    def _parse_result(
        payload: dict[str, Any],
        evidence: list[Evidence],
        expected_claims: list[Claim] | None = None,
        *,
        require_complete: bool = False,
    ) -> VerificationResult:
        indexed = {index: item.id for index, item in enumerate(evidence, start=1)}
        expected_by_id = {item.id: item for item in (expected_claims or [])}
        ordinal_aliases = {
            f"c{position}": item.id
            for position, item in enumerate(expected_claims or [], start=1)
        }
        claims: list[ClaimVerification] = []
        seen_claim_ids: set[str] = set()
        for position, raw_claim in enumerate(
            CriticVerificationAgent._as_list(payload.get("claims")), start=1
        ):
            if not isinstance(raw_claim, dict):
                continue
            raw_claim_id = str(raw_claim.get("claim_id") or f"claim-{position}")
            claim_id = ordinal_aliases.get(raw_claim_id, raw_claim_id)
            expected = expected_by_id.get(claim_id)
            if expected_claims is not None and (expected is None or claim_id in seen_claim_ids):
                if require_complete:
                    raise ValueError("Critic returned an unknown or duplicate claim ID")
                continue
            claim_text = (
                expected.text
                if expected is not None
                else str(raw_claim.get("claim") or "").strip()[:1000]
            )
            if not claim_text:
                continue
            indices = []
            raw_indices = raw_claim.get("evidence_indices")
            if isinstance(raw_indices, str):
                index_values: list[Any] = re.findall(r"\d+", raw_indices)
            else:
                index_values = CriticVerificationAgent._as_list(raw_indices)
            for value in index_values:
                try:
                    index = int(value)
                except (TypeError, ValueError):
                    continue
                if index in indexed:
                    indices.append(indexed[index])
            try:
                status = VerificationStatus(str(raw_claim.get("status") or "unverifiable"))
            except ValueError:
                status = VerificationStatus.UNVERIFIABLE
            if expected is not None:
                claim_type = expected.claim_type
            else:
                try:
                    claim_type = ClaimKind(str(raw_claim.get("claim_type") or "factual"))
                except ValueError:
                    claim_type = ClaimKind.FACTUAL
            if (
                claim_type == ClaimKind.FACTUAL
                and status == VerificationStatus.SUPPORTED
                and not indices
            ):
                status = VerificationStatus.INSUFFICIENT
            claims.append(
                ClaimVerification(
                    claim_id=claim_id,
                    claim_text=claim_text,
                    claim_type=claim_type,
                    status=status,
                    confidence=CriticVerificationAgent._confidence(
                        raw_claim.get("confidence")
                    ),
                    evidence_ids=indices,
                    reason_summary=str(raw_claim.get("reason_summary") or "")[:500],
                    source_quote=str(raw_claim.get("source_quote") or "")[:500],
                )
            )
            seen_claim_ids.add(claim_id)

        if require_complete and set(expected_by_id) != seen_claim_ids:
            raise ValueError("Critic omitted required claim IDs")

        for expected in expected_claims or []:
            if expected.id in seen_claim_ids:
                continue
            claims.append(
                ClaimVerification(
                    claim_id=expected.id,
                    claim_text=expected.text,
                    claim_type=expected.claim_type,
                    status=VerificationStatus.INSUFFICIENT,
                    confidence=0.0,
                    reason_summary="The Critic did not return this required claim ID.",
                )
            )

        requested_action = str(payload.get("action") or "refuse")
        try:
            action = VerificationAction(requested_action)
        except ValueError:
            action = VerificationAction.REFUSE

        unsupported_factual = any(
            claim.claim_type == ClaimKind.FACTUAL
            and claim.status != VerificationStatus.SUPPORTED
            for claim in claims
        )
        contradicted = any(
            claim.status == VerificationStatus.CONTRADICTED for claim in claims
        )
        supported_grounded = any(
            claim.claim_type in {ClaimKind.FACTUAL, ClaimKind.RECOMMENDATION}
            and claim.status == VerificationStatus.SUPPORTED
            and claim.evidence_ids
            for claim in claims
        )
        revised = str(payload.get("revised_answer") or "").strip() or None
        if action == VerificationAction.ACCEPT and (
            not claims or unsupported_factual or contradicted or not supported_grounded
        ):
            action = VerificationAction.RETRIEVE_MORE if evidence else VerificationAction.REFUSE
        elif (
            action != VerificationAction.ACCEPT
            and supported_grounded
            and not unsupported_factual
            and not contradicted
            and not (action == VerificationAction.REVISE and revised)
        ):
            # The typed claim contract is authoritative. Providers sometimes
            # request more evidence even after marking every factual claim as
            # grounded. An explicit revision must still be re-verified: the
            # supported catalog may describe only a truncated draft fragment.
            # Learning-decision policy is checked separately below.
            action = VerificationAction.ACCEPT

        follow_up = [
            str(item).strip()[:500]
            for item in CriticVerificationAgent._as_list(
                payload.get("follow_up_queries")
            )
            if str(item).strip()
        ][:3]
        if requested_action == VerificationAction.ACCEPT.value and revised:
            # ACCEPT means the current draft is publishable as-is. Providers
            # occasionally return ACCEPT while also supplying a materially
            # completed answer; treat that contradictory envelope as REVISE
            # so the supplied text is re-verified instead of discarded.
            action = VerificationAction.REVISE
        if action == VerificationAction.RETRIEVE_MORE and not follow_up:
            action = VerificationAction.REFUSE
        if action == VerificationAction.REVISE and not revised:
            action = VerificationAction.REFUSE

        return VerificationResult(
            action=action,
            claims=claims,
            confidence=CriticVerificationAgent._confidence(payload.get("confidence")),
            summary=str(payload.get("summary") or "")[:1000],
            follow_up_queries=follow_up,
            revised_answer=revised,
        )

    @staticmethod
    def _verification_content(prompt: str, visual_parts: list[dict[str, Any]]) -> str | list[dict[str, Any]]:
        if not visual_parts:
            return prompt
        return [
            *visual_parts,
            {
                "type": "text",
                "text": (
                    prompt
                    + "\n\nVerify visual claims directly against the labeled evidence images above. "
                    "An image is primary evidence; do not reject a visible claim merely because OCR text is sparse."
                ),
            },
        ]

    async def verify(
        self,
        *,
        question: str,
        draft: str,
        evidence: list[Evidence],
        context: ExecutionContext,
        learning_decision: LearningDecision | None = None,
        visual_parts: list[dict[str, Any]] | None = None,
    ) -> tuple[VerificationResult, str | None, str | None]:
        self.budget.check_deadline()
        decision_text = (
            json.dumps(learning_decision.model_dump(mode="json"), ensure_ascii=False)
            if learning_decision
            else "(none)"
        )
        expected_claims = self.draft_claims(draft, evidence)
        claim_catalog = json.dumps(
            [
                {
                    "claim_id": item.id,
                    "claim": item.text,
                    "expected_claim_type": item.claim_type.value,
                    "draft_evidence_ids": [str(value) for value in item.evidence_ids],
                }
                for item in expected_claims
            ],
            ensure_ascii=False,
        )
        actor_review = getattr(context, "agent_snapshot", None) is not None
        claim_shape = ('{"claim_id":"exact-id-from-catalog","status":"supported|contradicted|insufficient|unverifiable",'
            '"confidence":0.0,"evidence_indices":[1],"reason_summary":"brief reason",'
            '"source_quote":"exact span for explicit absence only"}') if actor_review else (
            '{"claim_id":"exact-id-from-catalog","claim":"...","claim_type":"factual|recommendation|limitation|procedural",'
            '"status":"supported|contradicted|insufficient|unverifiable","confidence":0.0,"evidence_indices":[1],'
            '"reason_summary":"...","source_quote":"exact source span for explicit absence, otherwise empty"}')
        compact_instruction = (
            "Actor review: the server binds claim text and type to the required catalog. Omit duplicate claim/claim_type "
            "fields in your response. Return every claim ID with its individual status and evidence links; never merge "
            "or skip claims. Keep summary to one short sentence and each reason under 12 words. "
            "For accept, revised_answer must be null. Do not restate the draft or evidence; use a short source_quote "
            "only for an explicit source-absence claim. A revision, when necessary, must be concise.\n"
        ) if actor_review else ""
        prompt = f"""Question:
{question}

Draft answer:
{draft}

Required claim catalog (return every claim_id exactly once; do not rename IDs):
{claim_catalog}

Evidence:
{self._evidence_text(evidence) or '(none)'}

Learning decision (verify its rationale, evidence use and approval policy when present):
{decision_text}

Verify every condition, entity relationship and alternative in each factual claim, including choices joined
by a slash or "or". A source about one operation or entity does not support a different operation or
relationship. Check preconditions and expected outcomes separately; do not infer an allowed outcome
from a general test-plan mention. Mark insufficient or contradicted when any substantive part lacks
support. A source that merely names a test is not proof of its expected result. If a concise correction
is possible from visible evidence, return revise with a corrected answer; it will be independently
reviewed, not published on your authority. Never fabricate a missing outcome.

{compact_instruction}Return this JSON shape:
{{
  "action": "accept|retrieve_more|revise|refuse",
  "confidence": 0.0,
  "summary": "...",
  "revised_answer": null,
  "follow_up_queries": [],
  "claims": [{claim_shape}]
}}"""
        visual_parts = list(visual_parts or [])
        visual_count = sum(
            1 for part in visual_parts if part.get("type") == "image_url"
        )
        user_content = self._verification_content(prompt, visual_parts)
        text_content = (
            "\n".join(str(part.get("text") or "") for part in user_content if part.get("type") == "text")
            if isinstance(user_content, list) else user_content
        )
        input_tokens = estimate_tokens(
            [
                {"role": "system", "content": CRITIC_SYSTEM_PROMPT},
                {"role": "user", "content": text_content},
            ]
        ) + (1024 * visual_count)
        self.last_input_tokens = input_tokens
        self.last_output_tokens = 0
        output_limit = self.budget.remaining_output_tokens(3200)
        if self.budget.input_capacity_reserver:
            self.budget.input_capacity_reserver(self.budget.usage.input_tokens + input_tokens)
        self.budget.ensure_cost_capacity(estimate_generation_cost(input_tokens, output_limit))
        self.budget.remaining_seconds()
        self.budget.consume_tokens(input_tokens=input_tokens)
        manager = get_ai_provider_manager()
        from app.services.agentic.dispatch import ensure_dispatch_valid
        executor = TurnRuntime(TurnScope(
            user_id=context.user_id, workspace_id=context.workspace_id,
            conversation_id=context.conversation_id,
        ), manager=manager, validate=lambda: ensure_dispatch_valid(context))
        try:
            prepare_generation_usage()
            raw, provider, model_used = await executor.completion(
                    [
                        {"role": "system", "content": CRITIC_SYSTEM_PROMPT},
                        {"role": "user", "content": user_content},
                    ],
                    model=context.model_requested,
                    temperature=0.0,
                    max_tokens=output_limit,
                timeout_seconds=self.budget.remaining_seconds(
                    float(settings.CHAT_LLM_COMPLETION_TIMEOUT_SECONDS)
                ),
            )
            actual_input_tokens, output_tokens, usage_source = generation_usage(
                estimated_input_tokens=input_tokens,
                output=raw,
            )
            self.last_input_tokens = actual_input_tokens
            self.last_output_tokens = output_tokens
            try:
                self.budget.reconcile_generation_tokens(
                    reserved_input_tokens=input_tokens,
                    actual_input_tokens=actual_input_tokens,
                    output_tokens=output_tokens,
                    source=usage_source,
                )
                self.budget.consume_cost(
                    estimate_generation_cost(actual_input_tokens, output_tokens)
                )
            except BudgetExceeded as exc:
                if exc.code != "MAX_OUTPUT_TOKENS":
                    raise
                # A provider may still violate its requested max token count.
                # Preserve the observed usage but fail closed as a controlled
                # verification refusal instead of failing the whole chat run.
                return self._bounded_refusal(
                    "Verification stopped because the provider exceeded the output budget."
                ), provider, model_used
            try:
                result = self._parse_result(
                    self._extract_json(raw),
                    evidence,
                    expected_claims=expected_claims,
                    require_complete=True,
                )
            except (TypeError, ValueError) as contract_error:
                logger.warning(
                    "Critic returned an invalid typed contract; attempting one bounded repair: %s",
                    type(contract_error).__name__,
                )
                repair_prompt = (
                    prompt
                    + "\n\nYour previous response did not satisfy the JSON contract. "
                    "Return exactly one complete JSON object, include every required claim_id, "
                    "and do not add prose or Markdown fences outside that object."
                )
                repair_content = self._verification_content(repair_prompt, visual_parts)
                repair_text = (
                    "\n".join(str(part.get("text") or "") for part in repair_content if part.get("type") == "text")
                    if isinstance(repair_content, list) else repair_content
                )
                repair_input_tokens = estimate_tokens(
                    [
                        {"role": "system", "content": CRITIC_SYSTEM_PROMPT},
                        {"role": "user", "content": repair_text},
                    ]
                ) + (1024 * visual_count)
                try:
                    repair_output_limit = self.budget.remaining_output_tokens(2600)
                    if self.budget.input_capacity_reserver:
                        self.budget.input_capacity_reserver(self.budget.usage.input_tokens + repair_input_tokens)
                    self.budget.ensure_cost_capacity(
                        estimate_generation_cost(
                            repair_input_tokens,
                            repair_output_limit,
                        )
                    )
                    self.budget.remaining_seconds()
                    self.budget.consume_tokens(input_tokens=repair_input_tokens)
                except BudgetExceeded:
                    return self._bounded_refusal(
                        "Verification contract repair could not fit the remaining budget."
                    ), provider, model_used
                prepare_generation_usage()
                repaired_raw, provider, model_used = await executor.completion(
                        [
                            {"role": "system", "content": CRITIC_SYSTEM_PROMPT},
                            {"role": "user", "content": repair_content},
                        ],
                        model=context.model_requested,
                        temperature=0.0,
                        max_tokens=repair_output_limit,
                    timeout_seconds=self.budget.remaining_seconds(
                        float(settings.CHAT_LLM_COMPLETION_TIMEOUT_SECONDS)
                    ),
                )
                (
                    actual_repair_input_tokens,
                    repair_output_tokens,
                    repair_usage_source,
                ) = generation_usage(
                    estimated_input_tokens=repair_input_tokens,
                    output=repaired_raw,
                )
                self.last_input_tokens += actual_repair_input_tokens
                self.last_output_tokens += repair_output_tokens
                try:
                    self.budget.reconcile_generation_tokens(
                        reserved_input_tokens=repair_input_tokens,
                        actual_input_tokens=actual_repair_input_tokens,
                        output_tokens=repair_output_tokens,
                        source=repair_usage_source,
                    )
                    self.budget.consume_cost(
                        estimate_generation_cost(
                            actual_repair_input_tokens,
                            repair_output_tokens,
                        )
                    )
                except BudgetExceeded as exc:
                    if exc.code != "MAX_OUTPUT_TOKENS":
                        raise
                    return self._bounded_refusal(
                        "Verification contract repair exceeded the output budget."
                    ), provider, model_used
                result = self._parse_result(
                    self._extract_json(repaired_raw),
                    evidence,
                    expected_claims=expected_claims,
                    require_complete=True,
                )
            if learning_decision:
                issues = self._decision_issues(learning_decision, evidence)
                decision_status = (
                    VerificationStatus.SUPPORTED if not issues else VerificationStatus.INSUFFICIENT
                )
                if issues and result.action == VerificationAction.ACCEPT:
                    result = result.model_copy(update={"action": VerificationAction.REFUSE})
                result = result.model_copy(
                    update={"decision_status": decision_status, "decision_issues": issues}
                )
            return result, provider, model_used
        except BudgetExceeded:
            raise
        except Exception as exc:
            from app.services.infrastructure.ai_providers.base_provider import QuotaExceededException, RateLimitException
            if isinstance(exc, (QuotaExceededException, RateLimitException)):
                raise
            result = VerificationResult(
                action=VerificationAction.REFUSE,
                claims=[
                    ClaimVerification(
                        claim_id="critic-runtime",
                        status=VerificationStatus.UNVERIFIABLE,
                        confidence=0.0,
                        reason_summary="Claim verification could not be completed.",
                    )
                ],
                confidence=0.0,
                summary=f"Verification unavailable: {type(exc).__name__}",
            )
            return result, None, None

    @staticmethod
    def _decision_issues(decision: LearningDecision, evidence: list[Evidence]) -> list[str]:
        primary = decision.primary_action
        issues: list[str] = []
        available_ids = {item.id for item in evidence}
        if not decision.rationale_summary.strip():
            issues.append("Learning decision has no auditable rationale summary.")
        if (
            primary.action_type != LearningActionType.DIAGNOSTIC_QUIZ
            and not primary.evidence_ids
        ):
            issues.append("Personalized action is not linked to learner observations.")
        if primary.evidence_ids and not set(primary.evidence_ids).issubset(available_ids):
            issues.append("Learning decision references evidence outside the current run.")
        if (
            primary.action_type == LearningActionType.CREATE_STUDY_PLAN
            and not decision.approval_required
        ):
            issues.append("Longer-term study-plan action must require user approval.")
        if (
            primary.action_type != LearningActionType.DIAGNOSTIC_QUIZ
            and decision.profile_confidence
            < LearningDecisionEngine.min_reliable_confidence
        ):
            issues.append("Learner-profile confidence is too low for a personalized action.")
        if decision.confidence > 0.5 and decision.profile_confidence <= 0.0:
            issues.append("Decision confidence exceeds the available learner-profile evidence.")
        return issues
