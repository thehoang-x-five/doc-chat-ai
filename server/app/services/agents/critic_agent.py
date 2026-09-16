"""Claim-level Critic with a strict, fail-closed decision contract."""

from __future__ import annotations

import asyncio
import json
import re
from typing import Any

from app.core.config import settings
from app.services.agentic.budget import BudgetExceeded, BudgetTracker
from app.services.agentic.contracts import (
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
from app.services.infrastructure.ai_providers.manager import get_ai_provider_manager


class CriticVerificationAgent:
    version = "critic-verification:v2"

    def __init__(self, budget: BudgetTracker):
        self.budget = budget

    @staticmethod
    def _extract_json(raw: str) -> dict[str, Any]:
        value = (raw or "").strip()
        value = re.sub(r"^```(?:json)?\s*", "", value, flags=re.IGNORECASE)
        value = re.sub(r"\s*```$", "", value)
        start = value.find("{")
        end = value.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("Critic response is not a JSON object")
        parsed = json.loads(value[start : end + 1])
        if not isinstance(parsed, dict):
            raise ValueError("Critic response must be a JSON object")
        return parsed

    @staticmethod
    def _evidence_text(evidence: list[Evidence]) -> str:
        parts = []
        for index, item in enumerate(evidence, start=1):
            locator = item.locator.model_dump(exclude_none=True)
            parts.append(
                f"[Evidence {index}] id={item.id} title={item.title!r} "
                f"locator={json.dumps(locator, ensure_ascii=False)}\n{item.excerpt}"
            )
        return "\n\n".join(parts)

    @staticmethod
    def _parse_result(payload: dict[str, Any], evidence: list[Evidence]) -> VerificationResult:
        indexed = {index: item.id for index, item in enumerate(evidence, start=1)}
        claims: list[ClaimVerification] = []
        for position, raw_claim in enumerate(payload.get("claims") or [], start=1):
            if not isinstance(raw_claim, dict):
                continue
            claim_text = str(raw_claim.get("claim") or "").strip()[:1000]
            if not claim_text:
                continue
            indices = []
            for value in raw_claim.get("evidence_indices") or []:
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
            if status == VerificationStatus.SUPPORTED and not indices:
                status = VerificationStatus.INSUFFICIENT
            claims.append(
                ClaimVerification(
                    claim_id=str(raw_claim.get("claim_id") or f"claim-{position}"),
                    claim_text=claim_text,
                    status=status,
                    confidence=max(0.0, min(1.0, float(raw_claim.get("confidence") or 0.0))),
                    evidence_ids=indices,
                    reason_summary=str(raw_claim.get("reason_summary") or "")[:500],
                )
            )

        requested_action = str(payload.get("action") or "refuse")
        try:
            action = VerificationAction(requested_action)
        except ValueError:
            action = VerificationAction.REFUSE

        unsupported = any(
            claim.status != VerificationStatus.SUPPORTED for claim in claims
        )
        if action == VerificationAction.ACCEPT and (not claims or unsupported):
            action = VerificationAction.RETRIEVE_MORE if evidence else VerificationAction.REFUSE

        follow_up = [
            str(item).strip()[:500]
            for item in (payload.get("follow_up_queries") or [])
            if str(item).strip()
        ][:3]
        revised = str(payload.get("revised_answer") or "").strip() or None
        if action == VerificationAction.RETRIEVE_MORE and not follow_up:
            action = VerificationAction.REFUSE
        if action == VerificationAction.REVISE and not revised:
            action = VerificationAction.REFUSE

        return VerificationResult(
            action=action,
            claims=claims,
            confidence=max(0.0, min(1.0, float(payload.get("confidence") or 0.0))),
            summary=str(payload.get("summary") or "")[:1000],
            follow_up_queries=follow_up,
            revised_answer=revised,
        )

    async def verify(
        self,
        *,
        question: str,
        draft: str,
        evidence: list[Evidence],
        context: ExecutionContext,
        learning_decision: LearningDecision | None = None,
    ) -> tuple[VerificationResult, str | None, str | None]:
        self.budget.check_deadline()
        decision_text = (
            json.dumps(learning_decision.model_dump(mode="json"), ensure_ascii=False)
            if learning_decision
            else "(none)"
        )
        prompt = f"""Question:
{question}

Draft answer:
{draft}

Evidence:
{self._evidence_text(evidence) or '(none)'}

Learning decision (verify its rationale, evidence use and approval policy when present):
{decision_text}

Return this JSON shape:
{{
  "claims": [{{"claim_id": "c1", "claim": "...", "status": "supported|contradicted|insufficient|unverifiable", "confidence": 0.0, "evidence_indices": [1], "reason_summary": "..."}}],
  "action": "accept|retrieve_more|revise|refuse",
  "confidence": 0.0,
  "summary": "...",
  "follow_up_queries": [],
  "revised_answer": null
}}"""
        self.budget.consume_tokens(input_tokens=max(1, len(prompt) // 4))
        manager = get_ai_provider_manager()
        try:
            raw, provider, model_used = await asyncio.wait_for(
                manager.generate_completion(
                    [
                        {"role": "system", "content": CRITIC_SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    model=context.model_requested,
                    user_id=str(context.user_id),
                    temperature=0.0,
                    max_tokens=self.budget.remaining_output_tokens(1400),
                ),
                timeout=self.budget.remaining_seconds(
                    float(settings.CHAT_LLM_COMPLETION_TIMEOUT_SECONDS)
                ),
            )
            self.budget.consume_tokens(output_tokens=max(1, len(raw) // 4))
            result = self._parse_result(self._extract_json(raw), evidence)
            if learning_decision:
                issues = self._decision_issues(learning_decision)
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
    def _decision_issues(decision: LearningDecision) -> list[str]:
        primary = decision.primary_action
        issues: list[str] = []
        if not decision.rationale_summary.strip():
            issues.append("Learning decision has no auditable rationale summary.")
        if (
            primary.action_type != LearningActionType.DIAGNOSTIC_QUIZ
            and not primary.evidence_ids
        ):
            issues.append("Personalized action is not linked to learner observations.")
        if (
            primary.action_type == LearningActionType.CREATE_STUDY_PLAN
            and not decision.approval_required
        ):
            issues.append("Longer-term study-plan action must require user approval.")
        if decision.confidence > 0.5 and decision.profile_confidence <= 0.0:
            issues.append("Decision confidence exceeds the available learner-profile evidence.")
        return issues
