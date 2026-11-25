"""One bounded claim review adapter used before Chat and actor publication."""
from __future__ import annotations

from fastapi import HTTPException

from app.services.agentic.budget import BudgetExceeded, BudgetTracker
from app.services.agentic.citation_markers import citation_indices
from app.services.agentic.contracts import Evidence, ExecutionContext, VerificationResult
from app.services.agents.critic_agent import CriticVerificationAgent
from app.services.conversation.evidence_policy import PublishedAnswer, publish_answer
from app.services.conversation.turn_runtime import matches_requested_model


def citation_repair_hints(draft, evidence, verification):
    """Hints for a NEW reviewed draft, never permission to publish a rewrite."""
    if not verification or verification.action not in {"accept", "revise"} or verification.decision_issues:
        return []
    checked = {claim.claim_id: claim for claim in verification.claims}
    visible = {item.id: index for index, item in enumerate(evidence, 1) if item.excerpt}
    hints = []
    for claim in CriticVerificationAgent.draft_claims(draft, evidence):
        result = checked.get(claim.id)
        if (result and result.status.value == "supported" and claim.evidence_ids and result.evidence_ids
                and set(result.evidence_ids).issubset(visible)
                and not set(claim.evidence_ids).issubset(result.evidence_ids)):
            from app.services.agentic.citation_markers import strip_citation_markers
            hints.append({"claim": strip_citation_markers(claim.text)[:700],
                "verified_indices": sorted({visible[key] for key in result.evidence_ids})})
    return hints[:4]


async def review_answer(*, question: str, draft: str, evidence: list[Evidence],
                        context: ExecutionContext, budget: BudgetTracker,
                        retrieval_state: str = "ok", assistance_runtime=None,
                        assistance_input_reserve=0, assistance_step_reserve=0,
                        identity_question: str | None = None, response_context=None,
                        allow_citation_repair=False, assistance_question: str | None = None
                        ) -> tuple[PublishedAnswer, VerificationResult | None, dict]:
    verification, usage = None, {}
    before = (budget.usage.input_tokens, budget.usage.output_tokens, budget.usage.cost_usd,
              budget.usage.provider_usage_calls, budget.usage.estimated_usage_calls)
    failed, budget_error = False, None
    indices = citation_indices(draft)
    if indices and all(1 <= i <= len(evidence) for i in indices):
        verifier = CriticVerificationAgent(budget)
        try:
            budget.consume_step()
            verification, provider, model = await verifier.verify(
                question=question, draft=draft, evidence=evidence, context=context)
            if provider is None and model is None:
                failed = True
            elif not matches_requested_model(context.model_requested, model, provider):
                raise ValueError("AGENT_MODEL_MISMATCH")
        except HTTPException:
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
    published = publish_answer(question=question, draft=draft, evidence=evidence, verification=verification,
        source_only=context.source_constraint == "source_only", retrieval_state=retrieval_state,
        verification_failed=failed, identity_question=identity_question, verification_budget_error=budget_error)
    repair_pending = (allow_citation_repair and not failed
        and "requested_source_identity_unverified" not in published.decision.gaps
        and citation_repair_hints(draft, evidence, verification))
    if assistance_runtime is not None and not repair_pending:
        from app.services.conversation.answer_assistance import add_assistance
        published, _ = await add_assistance(question=assistance_question or question, published=published, context=context,
            budget=budget, executor=assistance_runtime, input_reserve=assistance_input_reserve,
            step_reserve=assistance_step_reserve, response_context=response_context)
        usage = {"input_tokens": budget.usage.input_tokens - before[0],
                 "output_tokens": budget.usage.output_tokens - before[1],
                 "cost_usd": budget.usage.cost_usd - before[2],
                 "source": "provider" if budget.usage.provider_usage_calls > before[3]
                    and budget.usage.estimated_usage_calls == before[4] else "estimated"}
    return published, verification, usage
