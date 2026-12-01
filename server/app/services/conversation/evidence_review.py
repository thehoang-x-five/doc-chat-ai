"""One bounded claim review adapter used before Chat and actor publication."""
from __future__ import annotations

from collections import defaultdict, deque
import re

from fastapi import HTTPException

from app.services.agentic.budget import BudgetExceeded, BudgetTracker
from app.services.agentic.citation_markers import citation_indices
from app.services.agentic.token_usage import estimate_tokens
from app.services.agentic.contracts import Evidence, ExecutionContext, VerificationResult
from app.services.agents.critic_agent import CriticVerificationAgent
from app.services.conversation.evidence_policy import PublishedAnswer, compose_literal_references, publish_answer
from app.services.conversation.literal_references import partition_literals, requests_literal, resolve_references
from app.services.conversation.turn_runtime import matches_requested_model
from app.services.infrastructure.ai_providers.base_provider import QuotaExceededException, RateLimitException


def citation_repair_hints(draft, evidence, verification):
    """Hints for a NEW reviewed draft, never permission to publish a rewrite."""
    if not verification or verification.action not in {"accept", "revise"} or verification.decision_issues:
        return []
    checked = {claim.claim_id: claim for claim in verification.claims}
    visible = {item.id: index for index, item in enumerate(evidence, 1) if item.excerpt}
    hints = []
    for claim in CriticVerificationAgent.draft_claims(draft, evidence):
        result = checked.get(claim.id)
        if (result and result.status.value == "supported" and result.evidence_ids
                and set(result.evidence_ids).issubset(visible)
                and (not claim.evidence_ids or not set(claim.evidence_ids).issubset(result.evidence_ids))):
            from app.services.agentic.citation_markers import strip_citation_markers
            hints.append({"claim": strip_citation_markers(claim.text)[:700],
                "verified_indices": sorted({visible[key] for key in result.evidence_ids})})
    return hints[:4]


def _aligned_citation_draft(draft, evidence, verification):
    from app.services.agentic.citation_markers import strip_citation_markers
    checked = {item.claim_id: item for item in verification.claims}
    visible = {item.id: index for index, item in enumerate(evidence, 1) if item.excerpt}
    edits, cursor = [], 0
    for claim in CriticVerificationAgent.draft_claims(draft, evidence):
        start = draft.find(claim.text, cursor)
        if start < 0:
            return None
        cursor = start + len(claim.text)
        result = checked.get(claim.id)
        if (not result or result.status.value != "supported" or not result.evidence_ids
                or not set(result.evidence_ids).issubset(visible)
                or (claim.evidence_ids and set(claim.evidence_ids).issubset(result.evidence_ids))):
            continue
        markers = " ".join(f"[{index}]" for index in sorted({visible[key] for key in result.evidence_ids}))
        text = strip_citation_markers(claim.text).rstrip()
        if text.endswith("|"):
            text = text[:-1].rstrip() + " " + markers + " |"
        elif text.endswith((".", "!", "?", ",", ";", ":")):
            text = text[:-1].rstrip() + " " + markers + text[-1]
        else:
            text += " " + markers
        edits.append((start, cursor, text))
    for start, end, replacement in reversed(edits):
        draft = draft[:start] + replacement + draft[end:]
    return draft if edits else None


def _verified_citation_draft(draft, evidence, verification):
    """Reuse this review only for marker edits that leave its exact catalog intact."""
    from app.services.agentic.citation_markers import strip_citation_markers
    if not verification or verification.action != "accept" or verification.decision_issues:
        return None
    before = CriticVerificationAgent.draft_claims(draft, evidence)
    checked = {item.claim_id: item for item in verification.claims}
    if not before or len(checked) != len(verification.claims) or set(checked) != {item.id for item in before}:
        return None

    def plain(text):
        return re.sub(r"\s+", " ", re.sub(r"\s+([.,!?;:])", r"\1",
            strip_citation_markers(text))).strip()

    if any(plain(item.text) != plain(checked[item.id].claim_text)
           or item.claim_type != checked[item.id].claim_type for item in before):
        return None
    revised = _aligned_citation_draft(draft, evidence, verification)
    if revised is None:
        return None
    after = CriticVerificationAgent.draft_claims(revised, evidence)
    if [(item.id, item.claim_type, plain(item.text)) for item in before] != [
            (item.id, item.claim_type, plain(item.text)) for item in after]:
        return None
    return revised


def _source_quote_draft(draft, evidence, verification):
    """Build a literal source draft; callers must independently verify it."""
    from app.services.conversation.evidence_policy import normalized_query, unaudited_absence
    if verification is not None and (verification.action != "accept" or verification.decision_issues):
        return None
    checked = {item.claim_id: item for item in verification.claims} if verification else {}
    edits, cursor = [], 0
    for claim in CriticVerificationAgent.draft_claims(draft, evidence):
        start = draft.find(claim.text, cursor)
        if start < 0:
            return None
        cursor = start + len(claim.text)
        cited = [item for item in evidence if item.id in claim.evidence_ids and item.excerpt]
        result = checked.get(claim.id)
        if not unaudited_absence(claim.text, cited):
            continue
        if (not claim.evidence_ids or verification is not None and (
                not result or result.status.value != "supported"
                or not set(claim.evidence_ids).issubset(result.evidence_ids)
                or citation_indices(result.source_quote))):
            return None
        quote = result.source_quote.strip() if result else ""
        if not quote:
            # A literal candidate still requires the fresh review below.
            # Never infer a missing fact from a silent or unrelated excerpt.
            words = set(re.findall(r"\w+", normalized_query(claim.text)))
            candidates = {span.strip() for item in cited
                for span in re.split(r"[,.!?;\n]+", item.excerpt)
                if 20 <= len(span.strip()) <= 500
                and re.search(r"\b(?:chua|khong|not|never|undecided|unset|pending)\b", normalized_query(span))
                and set(re.findall(r"\w+", normalized_query(span))) <= words}
            if len(candidates) != 1:
                return None
            quote = candidates.pop()
        quote = " ".join(quote.split()).strip()
        indices = [i for i, item in enumerate(evidence, 1) if item in cited
            and quote in " ".join(item.excerpt.split())]
        if len(quote) < 20 or not indices or any(char in quote for char in ("|", "`", '"')):
            return None
        markers = " ".join(f"[{i}]" for i in indices)
        edits.append((start, cursor, '"' + quote.rstrip('.!?') + '" ' + markers + '.'))
    for start, end, replacement in reversed(edits):
        draft = draft[:start] + replacement + draft[end:]
    return draft if edits else None


async def review_answer(*, question: str, draft: str, evidence: list[Evidence],
                        context: ExecutionContext, budget: BudgetTracker,
                        retrieval_state: str = "ok", assistance_runtime=None,
                        assistance_input_reserve=0, assistance_step_reserve=0,
                        identity_question: str | None = None, response_context=None,
                        allow_citation_repair=False, repair_citation_alignment=False, repair_source_quotes=False,
                        reuse_verified_citations=False, repair_verified_revision=False,
                        assistance_question: str | None = None,
                        current_request: str | None = None, context_bundle=None,
                        context_session=None, context_anchor=None
                        ) -> tuple[PublishedAnswer, VerificationResult | None, dict]:
    verification, usage = None, {}
    references = await resolve_references(request=current_request or "", context=context,
        bundle=context_bundle, session=context_session, anchor=context_anchor)
    original_draft = draft
    partition = partition_literals(draft, references) if references else None
    if partition is None:
        from app.services.conversation.literal_references import LiteralPartition
        partition = LiteralPartition(draft)
    draft = partition.source_draft
    if repair_source_quotes:
        # Format a conservative literal candidate before spending the one
        # remaining review step. This never creates a verification result.
        draft = _source_quote_draft(draft, evidence, None) or draft
    before = (budget.usage.input_tokens, budget.usage.output_tokens, budget.usage.cost_usd,
              budget.usage.provider_usage_calls, budget.usage.estimated_usage_calls)
    failed, budget_error = False, None
    indices = citation_indices(draft)
    has_source_claims = bool(evidence) and any(claim.claim_type.value == "factual"
        for claim in CriticVerificationAgent.draft_claims(draft, evidence))
    if (indices or has_source_claims) and all(1 <= i <= len(evidence) for i in indices):
        verifier = CriticVerificationAgent(budget)
        try:
            budget.consume_step()
            verification, provider, model = await verifier.verify(
                question=question, draft=draft, evidence=evidence, context=context)
            if provider is None and model is None:
                failed = True
            elif not matches_requested_model(context.model_requested, model, provider):
                raise ValueError("AGENT_MODEL_MISMATCH")
        except (HTTPException, QuotaExceededException, RateLimitException):
            raise
        except BudgetExceeded as exc:
            failed = True
            budget_error = exc.code
        except Exception as exc:
            if str(exc).startswith("AGENT_"):
                raise
            failed = True
        finally:
            usage = {"input_tokens": budget.usage.input_tokens - before[0],
                     "output_tokens": budget.usage.output_tokens - before[1],
                     "cost_usd": budget.usage.cost_usd - before[2],
                     "source": "provider" if budget.usage.provider_usage_calls > before[3]
                        and budget.usage.estimated_usage_calls == before[4] else "estimated"}
    if reuse_verified_citations and not failed and retrieval_state == "ok":
        draft = _verified_citation_draft(draft, evidence, verification) or draft
    published = publish_answer(question=question, draft=draft, evidence=evidence, verification=verification,
        source_only=context.source_constraint == "source_only", retrieval_state=retrieval_state,
        verification_failed=failed, identity_question=identity_question, verification_budget_error=budget_error,
        literal_request=requests_literal(current_request or ""))
    if (repair_verified_revision and not partition.lines and not failed and retrieval_state == "ok" and verification
            and verification.action == "revise" and verification.revised_answer
            and not verification.decision_issues and verification.revised_answer.strip() != draft.strip()):
        revised = verification.revised_answer
        reserve = estimate_tokens(question + revised + "".join(item.excerpt for item in evidence)) * 2 + 1500
        if (budget.usage.steps + 1 + assistance_step_reserve <= budget.budget.max_steps
                and budget.usage.input_tokens + reserve + assistance_input_reserve <= budget.budget.max_input_tokens
                and budget.budget.max_output_tokens - budget.usage.output_tokens >= 256):
            # Critic prose is a candidate, never evidence. The recursive review
            # cannot revise again and must pass the normal final source gate.
            candidate, checked, _ = await review_answer(question=question, draft=revised, evidence=evidence,
                context=context, budget=budget, retrieval_state=retrieval_state,
                identity_question=identity_question, current_request=current_request,
                context_bundle=context_bundle, context_session=context_session, context_anchor=context_anchor,
                reuse_verified_citations=reuse_verified_citations)
            if candidate.decision.state == "supported":
                published, verification, draft = candidate, checked, revised
            usage = {"input_tokens": budget.usage.input_tokens - before[0],
                     "output_tokens": budget.usage.output_tokens - before[1],
                     "cost_usd": budget.usage.cost_usd - before[2],
                     "source": "provider" if budget.usage.provider_usage_calls > before[3]
                        and budget.usage.estimated_usage_calls == before[4] else "estimated"}
    if (repair_source_quotes and not failed and retrieval_state == "ok"
            and "unsupported_source_absence" in published.decision.gaps
            and not any(gap in published.decision.gaps for gap in
                ("invalid_citation", "requested_source_identity_unverified", "verification_contract_issues"))):
        revised = _source_quote_draft(draft, evidence, verification)
        reserve = estimate_tokens(question + (revised or "") + "".join(item.excerpt for item in evidence)) * 2 + 1500
        if (revised and budget.usage.steps + 1 + assistance_step_reserve <= budget.budget.max_steps
                and budget.usage.input_tokens + reserve + assistance_input_reserve <= budget.budget.max_input_tokens):
            candidate, checked, _ = await review_answer(question=question, draft=revised, evidence=evidence,
                context=context, budget=budget, retrieval_state=retrieval_state, identity_question=identity_question)
            if candidate.decision.state == "supported":
                published, verification = candidate, checked
                draft = revised
            usage = {"input_tokens": budget.usage.input_tokens - before[0],
                     "output_tokens": budget.usage.output_tokens - before[1],
                     "cost_usd": budget.usage.cost_usd - before[2],
                     "source": "provider" if budget.usage.provider_usage_calls > before[3]
                        and budget.usage.estimated_usage_calls == before[4] else "estimated"}
    repair_pending = (allow_citation_repair and not failed
        and "requested_source_identity_unverified" not in published.decision.gaps
        and citation_repair_hints(draft, evidence, verification))
    if (repair_citation_alignment and not failed and retrieval_state == "ok"
            and not any(gap in published.decision.gaps for gap in ("invalid_citation",
                "requested_source_identity_unverified", "unsupported_source_absence", "verification_contract_issues"))
            and citation_repair_hints(draft, evidence, verification)):
        revised = _aligned_citation_draft(draft, evidence, verification)
        reserve = estimate_tokens(question + (revised or "") + "".join(item.excerpt for item in evidence)) * 2 + 1500
        if (revised and budget.usage.steps + 1 + assistance_step_reserve <= budget.budget.max_steps
                and budget.usage.input_tokens + reserve + assistance_input_reserve <= budget.budget.max_input_tokens):
            # Only citation placement changes. The new draft still needs a new
            # independent review; the first Critic response is not evidence.
            candidate, checked, _ = await review_answer(question=question, draft=revised, evidence=evidence,
                context=context, budget=budget, retrieval_state=retrieval_state, identity_question=identity_question)
            if candidate.decision.state == "supported":
                published, verification = candidate, checked
            usage = {"input_tokens": budget.usage.input_tokens - before[0],
                     "output_tokens": budget.usage.output_tokens - before[1],
                     "cost_usd": budget.usage.cost_usd - before[2],
                     "source": "provider" if budget.usage.provider_usage_calls > before[3]
                        and budget.usage.estimated_usage_calls == before[4] else "estimated"}
    if assistance_runtime is not None and not repair_pending and draft.strip():
        from app.services.conversation.answer_assistance import add_assistance
        published, _ = await add_assistance(question=assistance_question or question, published=published, context=context,
            budget=budget, executor=assistance_runtime, input_reserve=assistance_input_reserve,
            step_reserve=assistance_step_reserve, response_context=response_context)
        usage = {"input_tokens": budget.usage.input_tokens - before[0],
                 "output_tokens": budget.usage.output_tokens - before[1],
                 "cost_usd": budget.usage.cost_usd - before[2],
                 "source": "provider" if budget.usage.provider_usage_calls > before[3]
                    and budget.usage.estimated_usage_calls == before[4] else "estimated"}
    if any(receipt.origin == "history" for receipt in partition.receipts):
        from app.services.conversation.context_service import ContextService
        await ContextService(context_session).validate(context_bundle, anchor=context_anchor, lock=True)
    if verification is not None and partition.lines:
        # External citation repair uses the original draft's deterministic IDs.
        original_ids = defaultdict(deque)
        for claim in CriticVerificationAgent.draft_claims(original_draft, evidence):
            original_ids[claim.text].append(claim.id)
        verification = verification.model_copy(update={"claims": [claim.model_copy(update={
            "claim_id": original_ids[claim.claim_text].popleft()}) if original_ids[claim.claim_text] else claim
            for claim in verification.claims]})
    return compose_literal_references(published, partition), verification, usage
