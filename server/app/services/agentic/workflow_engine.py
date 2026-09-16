"""Executable P0/P1/P2 workflow with persistent, bounded trace."""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import re
import time
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.services.agentic.adapters.retrieval_tools import register_retrieval_tools
from app.services.agentic.adapters.learner_tools import register_learner_tools
from app.services.agentic.budget import BudgetExceeded, BudgetTracker
from app.services.agentic.contracts import (
    AgentAction,
    AgentEventEnvelope,
    Evidence,
    ExecutionContext,
    LearningDecision,
    RunBudget,
    RunProvenance,
    VerificationAction,
    VerificationResult,
    WorkflowResult,
    WorkflowVariant,
)
from app.services.agentic.persistence import AgentRunRepository
from app.services.agentic.prompts import (
    CRITIC_PROMPT_VERSION,
    CRITIC_SYSTEM_PROMPT,
    DRAFT_PROMPT_VERSION,
    DRAFT_SYSTEM_PROMPT,
)
from app.services.agentic.tool_registry import ToolRegistry
from app.services.agents.coordinator_agent import CoordinatorAgent
from app.services.agents.critic_agent import CriticVerificationAgent
from app.services.agents.evidence_agent import MultimodalEvidenceAgent
from app.services.agents.learning_decision_agent import LearningDecisionAgent
from app.services.infrastructure.ai_providers.manager import get_ai_provider_manager
from app.services.learner.decision_engine import LearningDecisionEngine
from app.services.learner.policy import LearningDecisionPolicy


def select_cited_evidence(answer: str, evidence: list[Evidence]) -> list[tuple[int, Evidence]]:
    """Return valid cited evidence with the source number used in the answer."""
    indices = {int(value) for value in re.findall(r"\[(\d+)\]", answer or "")}
    return [
        (index, item)
        for index, item in enumerate(evidence, start=1)
        if index in indices
    ]


class AgenticWorkflowExecution:
    """One run. Consume ``stream()`` fully, then read ``result``."""

    def __init__(
        self,
        session: AsyncSession,
        *,
        context: ExecutionContext,
        question: str,
        budget: RunBudget,
        top_k: int,
        trace_id: str | None = None,
    ):
        self.session = session
        self.context = context
        self.question = question
        self.budget = budget
        self.top_k = max(1, min(20, top_k))
        self.trace_id = trace_id
        self.result: WorkflowResult | None = None
        self._started = time.perf_counter()
        self._trace: list[AgentAction] = []
        self._provider: str | None = None
        self._model: str | None = None
        self._models_used: dict[str, str] = {}

    @staticmethod
    def _hash(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    def _provenance(self) -> RunProvenance:
        retrieval_config = {
            "graph_weight": settings.HYBRID_RAG_GRAPH_WEIGHT,
            "vector_weight": settings.HYBRID_RAG_VECTOR_WEIGHT,
            "bm25_weight": settings.HYBRID_RAG_BM25_WEIGHT,
            "top_k": self.top_k,
            "reranking": bool(settings.ENABLE_RERANKING),
        }
        return RunProvenance(
            agent_versions={
                "coordinator": CoordinatorAgent.version,
                "evidence": MultimodalEvidenceAgent.version,
                "learning_decision": LearningDecisionAgent.version,
                "critic": CriticVerificationAgent.version,
            },
            prompt_versions={"draft": DRAFT_PROMPT_VERSION, "critic": CRITIC_PROMPT_VERSION},
            prompt_hashes={
                "draft": self._hash(DRAFT_SYSTEM_PROMPT),
                "critic": self._hash(CRITIC_SYSTEM_PROMPT),
            },
            tool_versions={
                "search_multimodal_evidence": "v1",
                "get_learner_profile": "v1",
                "rank_learning_actions": "v1",
            },
            policy_version=self.context.policy_version,
            model_requested=self.context.model_requested,
            retrieval_config_version="hybrid-retrieval:v1",
            retrieval_config_hash=self._hash(json.dumps(retrieval_config, sort_keys=True)),
            decision_algorithm_version=LearningDecisionEngine.version,
            code_commit_sha=os.getenv("GIT_COMMIT_SHA", "working-tree"),
        )

    @staticmethod
    def _evidence_context(evidence: list[Evidence]) -> str:
        parts = []
        for index, item in enumerate(evidence, start=1):
            locator = item.locator.model_dump(exclude_none=True)
            excerpt = item.excerpt[:3000]
            parts.append(
                f"[Source {index}] evidence_id={item.id}\n"
                f"Title: {item.title or 'Untitled'}\n"
                f"Modality: {item.modality}\n"
                f"Locator: {json.dumps(locator, ensure_ascii=False)}\n"
                f"Content: {excerpt}"
            )
        return "\n\n".join(parts)

    async def _draft(
        self,
        evidence: list[Evidence],
        *,
        learning_decision: LearningDecision | None = None,
        revision_note: str | None = None,
    ) -> tuple[str, str, str, int, int]:
        context_text = self._evidence_context(evidence)
        prompt = f"Question:\n{self.question}\n\nEvidence:\n{context_text}"
        if learning_decision:
            prompt += (
                "\n\nVerified learning recommendation data:\n"
                + json.dumps(learning_decision.model_dump(mode="json"), ensure_ascii=False)
                + "\nExplain why this action is recommended, state confidence, and mention alternatives. "
                "Do not claim that a pending action has already been applied."
            )
        if revision_note:
            prompt += f"\n\nRevision requirement:\n{revision_note}"
        input_tokens = max(1, len(prompt) // 4)
        tracker = self._tracker
        tracker.consume_tokens(input_tokens=input_tokens)
        manager = get_ai_provider_manager()
        raw, provider, model_used = await asyncio.wait_for(
            manager.generate_completion(
                [
                    {"role": "system", "content": DRAFT_SYSTEM_PROMPT},
                    {"role": "user", "content": prompt},
                ],
                model=self.context.model_requested,
                user_id=str(self.context.user_id),
                temperature=0.1,
                max_tokens=tracker.remaining_output_tokens(1800),
            ),
            timeout=tracker.remaining_seconds(
                float(settings.CHAT_LLM_COMPLETION_TIMEOUT_SECONDS)
            ),
        )
        output_tokens = max(1, len(raw) // 4)
        tracker.consume_tokens(output_tokens=output_tokens)
        self._provider = provider
        self._model = model_used
        self._models_used.update({"draft_provider": provider, "draft_model": model_used})
        return raw.strip(), provider, model_used, input_tokens, output_tokens

    @staticmethod
    def _citation_indices(answer: str) -> set[int]:
        return {int(value) for value in re.findall(r"\[(\d+)\]", answer or "")}

    def _citation_contract_ok(self, answer: str, evidence: list[Evidence]) -> bool:
        indices = self._citation_indices(answer)
        selected = select_cited_evidence(answer, evidence)
        return bool(indices) and len(selected) == len(indices)

    def _claim_citation_contract_ok(
        self,
        answer: str,
        evidence: list[Evidence],
        verification: VerificationResult,
    ) -> bool:
        if not self._citation_contract_ok(answer, evidence):
            return False
        cited_ids = {evidence[index - 1].id for index in self._citation_indices(answer)}
        return bool(verification.claims) and all(
            claim.status.value == "supported"
            and bool(set(claim.evidence_ids) & cited_ids)
            for claim in verification.claims
        )

    @staticmethod
    def _refusal(question: str) -> str:
        vietnamese = bool(re.search(r"[ăâđêôơưà-ỹ]|\b(tôi|hãy|và|không|tài liệu)\b", question.lower()))
        if vietnamese:
            return (
                "Tôi chưa có đủ bằng chứng có thể kiểm chứng trong phạm vi học liệu đã chọn để trả lời "
                "một cách đáng tin cậy. Hãy chọn thêm nguồn hoặc thu hẹp câu hỏi rồi thử lại."
            )
        return (
            "I do not have enough verifiable evidence in the selected learning materials to answer "
            "reliably. Select more sources or narrow the question and try again."
        )

    async def _start(self, repository: AgentRunRepository, plan_item):
        self._tracker.consume_step()
        step, event = await repository.start_step(self.context.run_id, plan_item)
        return step, event

    async def stream(self) -> AsyncGenerator[AgentEventEnvelope, None]:
        coordinator = CoordinatorAgent()
        self._tracker = BudgetTracker(self.budget)
        registry = ToolRegistry()
        register_retrieval_tools(registry, self.session)
        register_learner_tools(registry, self.session)
        evidence_agent = MultimodalEvidenceAgent(registry, self._tracker)
        learning_agent = LearningDecisionAgent(registry, self._tracker)
        critic = CriticVerificationAgent(self._tracker)
        repository = AgentRunRepository(self.session)
        needs_learning_decision = (
            self.context.workflow_variant == WorkflowVariant.P2
            and LearningDecisionPolicy().requires_decision(self.question)
        )
        plan = coordinator.create_plan(
            self.question,
            self.context,
            self.budget.max_steps,
            needs_learning_decision=needs_learning_decision,
        )
        plan_by_key = {item.step_key: item for item in plan}
        evidence: list[Evidence] = []
        learning_decision: LearningDecision | None = None
        verification: VerificationResult | None = None
        final_answer = ""
        status = "failed"
        run_created = False

        try:
            started_event = await repository.create_run(
                context=self.context,
                goal=self.question,
                plan=plan,
                budget=self.budget,
                provenance=self._provenance(),
                trace_id=self.trace_id,
            )
            run_created = True
            yield started_event

            evidence_step, event = await self._start(repository, plan[0])
            yield event
            collect_started = time.perf_counter()
            bundle, tool_results = await evidence_agent.collect(
                context=self.context,
                step_key=evidence_step.step_key,
                query=self.question,
                top_k=self.top_k,
            )
            evidence = bundle.evidence
            for tool_result, key in tool_results:
                await repository.record_tool_call(
                    run_id=self.context.run_id,
                    step_id=evidence_step.id,
                    tool_name="search_multimodal_evidence",
                    tool_version="v1",
                    risk="read_only",
                    idempotency_key=key,
                    tool_input={
                        "query": self.question,
                        "top_k": self.top_k,
                        "channels": MultimodalEvidenceAgent._channels(self.question),
                    },
                    success=tool_result.success,
                    output_summary=f"Returned {len(tool_result.evidence)} evidence items.",
                    latency_ms=tool_result.latency_ms,
                    error_code=tool_result.error_code,
                )
            yield await repository.persist_evidence(self.context.run_id, evidence_step.id, evidence)
            collect_ms = round((time.perf_counter() - collect_started) * 1000)
            await repository.complete_step(
                evidence_step.id,
                output_summary=f"Collected {len(evidence)} scoped evidence items.",
                confidence=bundle.coverage_score,
            )
            self._trace.append(
                AgentAction(
                    action="collect_evidence",
                    input_summary="Searched selected workspace sources.",
                    evidence_ids=[item.id for item in evidence],
                    decision="continue" if evidence else "refuse",
                    latency_ms=collect_ms,
                )
            )

            if needs_learning_decision:
                decision_step, event = await self._start(
                    repository, plan_by_key["decide_learning_action"]
                )
                yield event
                decision_started = time.perf_counter()
                learning_decision, learner_profile, learner_calls, learner_evidence = (
                    await learning_agent.decide(
                        context=self.context,
                        step_key=decision_step.step_key,
                        goal=self.question,
                    )
                )
                for versioned_name, tool_result, key, tool_input in learner_calls:
                    tool_name, tool_version = versioned_name.rsplit(":", 1)
                    await repository.record_tool_call(
                        run_id=self.context.run_id,
                        step_id=decision_step.id,
                        tool_name=tool_name,
                        tool_version=tool_version,
                        risk="read_only",
                        idempotency_key=key,
                        tool_input=tool_input,
                        success=tool_result.success,
                        output_summary=(
                            f"Loaded {len(learner_profile.signals)} learner signals."
                            if tool_name == "get_learner_profile"
                            else f"Selected {learning_decision.primary_action.action_type.value}."
                        ),
                        latency_ms=tool_result.latency_ms,
                        error_code=tool_result.error_code,
                    )
                evidence = evidence_agent._merge(evidence, learner_evidence)[: self.top_k]
                yield await repository.persist_evidence(
                    self.context.run_id, decision_step.id, evidence
                )
                for decision_event in await repository.record_learning_decision(
                    self.context.run_id,
                    decision_step.id,
                    self.context,
                    learning_decision,
                ):
                    yield decision_event
                await repository.complete_step(
                    decision_step.id,
                    output_summary=(
                        f"Ranked a learning action from {len(learner_profile.signals)} scoped signals."
                    ),
                    confidence=learning_decision.confidence,
                )
                self._trace.append(
                    AgentAction(
                        action="decide_learning_action",
                        input_summary=(
                            f"Compared learner state across {len(learner_profile.concepts)} concepts."
                        ),
                        evidence_ids=learning_decision.primary_action.evidence_ids,
                        decision=learning_decision.primary_action.action_type.value,
                        latency_ms=round((time.perf_counter() - decision_started) * 1000),
                    )
                )

            if not evidence:
                final_answer = self._refusal(self.question)
                status = "refused"
            else:
                draft_step, event = await self._start(repository, plan_by_key["draft_answer"])
                yield event
                draft_started = time.perf_counter()
                draft, provider, model_used, input_tokens, output_tokens = await self._draft(
                    evidence, learning_decision=learning_decision
                )
                draft_ms = round((time.perf_counter() - draft_started) * 1000)
                await repository.complete_step(
                    draft_step.id,
                    output_summary="Drafted an evidence-grounded answer; draft retained internally until verification.",
                    provider_used=provider,
                    model_used=model_used,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                )
                self._trace.append(
                    AgentAction(
                        action="draft_answer",
                        input_summary=f"Drafted from {len(evidence)} numbered evidence items.",
                        evidence_ids=[item.id for item in evidence],
                        decision=(
                            "citation_gate"
                            if self.context.workflow_variant == WorkflowVariant.P0
                            else "verify"
                        ),
                        latency_ms=draft_ms,
                    )
                )

                if self.context.workflow_variant == WorkflowVariant.P0:
                    if self._citation_contract_ok(draft, evidence):
                        final_answer, status = draft, "completed"
                    else:
                        final_answer, status = self._refusal(self.question), "refused"
                else:
                    verify_plan = plan_by_key["verify_claims"]
                    verify_step, event = await self._start(repository, verify_plan)
                    yield event
                    verify_started = time.perf_counter()
                    verification, critic_provider, critic_model = await critic.verify(
                        question=self.question,
                        draft=draft,
                        evidence=evidence,
                        context=self.context,
                        learning_decision=learning_decision,
                    )
                    if critic_provider and critic_model:
                        self._models_used.update({
                            "critic_provider": critic_provider,
                            "critic_model": critic_model,
                        })
                    yield await repository.record_verification(self.context.run_id, verify_step.id, verification)
                    verify_ms = round((time.perf_counter() - verify_started) * 1000)
                    await repository.complete_step(
                        verify_step.id,
                        output_summary=verification.summary or f"Critic selected {verification.action.value}.",
                        confidence=verification.confidence,
                        provider_used=critic_provider,
                        model_used=critic_model,
                    )
                    self._trace.append(
                        AgentAction(
                            action="verify_claims",
                            input_summary=f"Verified {len(verification.claims)} atomic claims.",
                            evidence_ids=list(
                                dict.fromkeys(
                                    evidence_id
                                    for claim in verification.claims
                                    for evidence_id in claim.evidence_ids
                                )
                            ),
                            decision=verification.action.value,
                            latency_ms=verify_ms,
                        )
                    )

                    while verification.action in {
                        VerificationAction.RETRIEVE_MORE,
                        VerificationAction.REVISE,
                    }:
                        if self._tracker.usage.replans >= self.budget.max_replans:
                            verification = verification.model_copy(
                                update={
                                    "action": VerificationAction.REFUSE,
                                    "summary": "Re-plan budget exhausted before all claims were supported.",
                                    "follow_up_queries": [],
                                    "revised_answer": None,
                                }
                            )
                            break
                        self._tracker.consume_replan()
                        next_sequence = max(item.sequence for item in plan) + 1 + (
                            (self._tracker.usage.replans - 1) * 3
                        )

                        if verification.action == VerificationAction.REVISE:
                            added = coordinator.replan_for_revision(next_sequence)
                            yield await repository.record_replan(
                                self.context.run_id,
                                replan_count=self._tracker.usage.replans,
                                added_steps=added,
                            )
                            revise_step, event = await self._start(repository, added[0])
                            yield event
                            draft = verification.revised_answer or ""
                            await repository.complete_step(
                                revise_step.id,
                                output_summary="Applied the Critic's bounded revision for re-verification.",
                            )

                            verify_step, event = await self._start(repository, added[1])
                            yield event
                            verification, critic_provider, critic_model = await critic.verify(
                                question=self.question,
                                draft=draft,
                                evidence=evidence,
                                context=self.context,
                                learning_decision=learning_decision,
                            )
                            if critic_provider and critic_model:
                                self._models_used.update({
                                    "critic_provider": critic_provider,
                                    "critic_model": critic_model,
                                })
                            yield await repository.record_verification(
                                self.context.run_id,
                                verify_step.id,
                                verification,
                            )
                            await repository.complete_step(
                                verify_step.id,
                                output_summary=verification.summary
                                or f"Critic selected {verification.action.value}.",
                                confidence=verification.confidence,
                                provider_used=critic_provider,
                                model_used=critic_model,
                            )
                            continue

                        added = coordinator.replan_for_retrieval(next_sequence)
                        yield await repository.record_replan(
                            self.context.run_id,
                            replan_count=self._tracker.usage.replans,
                            added_steps=added,
                        )

                        retrieval_query = " ".join(verification.follow_up_queries[:2])[:1000]
                        extra_step, event = await self._start(repository, added[0])
                        yield event
                        bundle, extra_results = await evidence_agent.collect(
                            context=self.context,
                            step_key=extra_step.step_key,
                            query=retrieval_query,
                            top_k=self.top_k,
                            existing=evidence,
                        )
                        evidence = bundle.evidence
                        for tool_result, key in extra_results:
                            await repository.record_tool_call(
                                run_id=self.context.run_id,
                                step_id=extra_step.id,
                                tool_name="search_multimodal_evidence",
                                tool_version="v1",
                                risk="read_only",
                                idempotency_key=key,
                                tool_input={
                                    "query": retrieval_query,
                                    "top_k": self.top_k,
                                    "channels": MultimodalEvidenceAgent._channels(retrieval_query),
                                },
                                success=tool_result.success,
                                output_summary=f"Returned {len(tool_result.evidence)} additional evidence items.",
                                latency_ms=tool_result.latency_ms,
                                error_code=tool_result.error_code,
                            )
                        yield await repository.persist_evidence(self.context.run_id, extra_step.id, evidence)
                        await repository.complete_step(
                            extra_step.id,
                            output_summary=f"Expanded evidence bundle to {len(evidence)} items.",
                            confidence=bundle.coverage_score,
                        )

                        revise_step, event = await self._start(repository, added[1])
                        yield event
                        draft, provider, model_used, input_tokens, output_tokens = await self._draft(
                            evidence,
                            learning_decision=learning_decision,
                            revision_note=verification.summary or "Address unsupported claims and cite every factual claim.",
                        )
                        await repository.complete_step(
                            revise_step.id,
                            output_summary="Revised the draft against expanded evidence.",
                            provider_used=provider,
                            model_used=model_used,
                            input_tokens=input_tokens,
                            output_tokens=output_tokens,
                        )

                        verify_step, event = await self._start(repository, added[2])
                        yield event
                        verification, critic_provider, critic_model = await critic.verify(
                            question=self.question,
                            draft=draft,
                            evidence=evidence,
                            context=self.context,
                            learning_decision=learning_decision,
                        )
                        if critic_provider and critic_model:
                            self._models_used.update({
                                "critic_provider": critic_provider,
                                "critic_model": critic_model,
                            })
                        yield await repository.record_verification(self.context.run_id, verify_step.id, verification)
                        await repository.complete_step(
                            verify_step.id,
                            output_summary=verification.summary or f"Critic selected {verification.action.value}.",
                            confidence=verification.confidence,
                            provider_used=critic_provider,
                            model_used=critic_model,
                        )

                    if verification.action == VerificationAction.ACCEPT:
                        if self._claim_citation_contract_ok(draft, evidence, verification):
                            final_answer, status = draft, "completed"
                        else:
                            final_answer, status = self._refusal(self.question), "refused"
                    else:
                        final_answer, status = self._refusal(self.question), "refused"

            completion = await repository.complete_run(
                self.context.run_id,
                status=status,
                answer_summary=final_answer,
                evidence_count=len(evidence),
                usage=self._tracker.usage.__dict__,
                models_used=self._models_used,
            )
            self.result = WorkflowResult(
                run_id=self.context.run_id,
                route="multi_agent",
                variant=self.context.workflow_variant,
                status=status,
                answer=final_answer,
                evidence=evidence,
                verification=verification,
                learning_decision=learning_decision,
                trace=self._trace,
                provider=self._provider,
                model=self._model,
                prompt_tokens=self._tracker.usage.input_tokens,
                completion_tokens=self._tracker.usage.output_tokens,
                latency_ms=round((time.perf_counter() - self._started) * 1000),
            )
            yield completion
        except asyncio.CancelledError:
            await self.session.rollback()
            if run_created:
                await repository.cancel_run(self.context.run_id)
            raise
        except BudgetExceeded as exc:
            await self.session.rollback()
            if not run_created:
                raise
            event = await repository.fail_run(self.context.run_id, exc.code)
            self.result = WorkflowResult(
                run_id=self.context.run_id,
                route="multi_agent",
                variant=self.context.workflow_variant,
                status="failed",
                answer=self._refusal(self.question),
                evidence=evidence,
                verification=verification,
                learning_decision=learning_decision,
                trace=self._trace,
                latency_ms=round((time.perf_counter() - self._started) * 1000),
            )
            yield event
        except Exception as exc:
            await self.session.rollback()
            if not run_created:
                raise
            error_code = f"AGENT_RUNTIME_{type(exc).__name__.upper()}"[:100]
            try:
                event = await repository.fail_run(self.context.run_id, error_code)
            except Exception:
                await self.session.rollback()
                raise
            self.result = WorkflowResult(
                run_id=self.context.run_id,
                route="multi_agent",
                variant=self.context.workflow_variant,
                status="failed",
                answer=self._refusal(self.question),
                evidence=evidence,
                verification=verification,
                learning_decision=learning_decision,
                trace=self._trace,
                latency_ms=round((time.perf_counter() - self._started) * 1000),
            )
            yield event
