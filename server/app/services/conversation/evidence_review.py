"""One bounded claim review adapter used before Chat and actor publication."""
from __future__ import annotations

from fastapi import HTTPException

from app.services.agentic.budget import BudgetExceeded, BudgetTracker
from app.services.agentic.citation_markers import citation_indices
from app.services.agentic.contracts import Evidence, ExecutionContext, VerificationResult
from app.services.agents.critic_agent import CriticVerificationAgent
from app.services.conversation.evidence_policy import PublishedAnswer, publish_answer
from app.services.conversation.turn_runtime import matches_requested_model


async def review_answer(*, question: str, draft: str, evidence: list[Evidence],
                        context: ExecutionContext, budget: BudgetTracker,
                        retrieval_state: str = "ok") -> tuple[PublishedAnswer, VerificationResult | None, dict]:
    verification, usage = None, {}
    failed = False
    indices = citation_indices(draft)
    if indices and all(1 <= i <= len(evidence) for i in indices):
        before = (budget.usage.input_tokens, budget.usage.output_tokens, budget.usage.cost_usd,
                  budget.usage.provider_usage_calls, budget.usage.estimated_usage_calls)
        verifier = CriticVerificationAgent(budget)
        try:
            budget.consume_step()
            verification, provider, model = await verifier.verify(
                question=question, draft=draft, evidence=evidence, context=context)
            if not matches_requested_model(context.model_requested, model, provider):
                raise ValueError("AGENT_MODEL_MISMATCH")
        except HTTPException:
            raise
        except BudgetExceeded:
            failed = True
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
    return publish_answer(question=question, draft=draft, evidence=evidence, verification=verification,
        source_only=context.source_constraint == "source_only", retrieval_state=retrieval_state,
        verification_failed=failed), verification, usage
