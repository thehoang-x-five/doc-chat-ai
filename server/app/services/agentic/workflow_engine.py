"""Executable P0/P1/P2/P3 workflow with persistent, bounded trace."""

from __future__ import annotations

import asyncio
import anyio
import base64
import hashlib
import json
import logging
import os
import re
import time
import unicodedata
from typing import AsyncGenerator
from uuid import uuid5

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.db.models import AgentRun
from app.db.session import AsyncSessionLocal
from app.services.agentic.adapters.retrieval_tools import (
    TOOL_VERSION as RETRIEVAL_TOOL_VERSION,
    register_retrieval_tools,
)
from app.services.agentic.adapters.learner_tools import register_learner_tools
from app.services.agentic.budget import BudgetExceeded, BudgetTracker, estimate_generation_cost
from app.services.agentic.citation_markers import (
    citation_indices,
    remap_citation_markers,
    strip_citation_markers,
)
from app.services.agentic.contracts import (
    AgentAction,
    ClaimVerification,
    ClaimKind,
    AgentEventEnvelope,
    AgentStepPlan,
    Evidence,
    EvidenceBundle,
    EvidenceLocator,
    ExecutionContext,
    LearningDecision,
    P0_P1_WORKFLOW_VERSION,
    P3_WORKFLOW_VERSION,
    RunBudget,
    RunProvenance,
    ToolResult,
    TypedExecutionPlan,
    VerificationAction,
    VerificationResult,
    VerificationStatus,
    WORKFLOW_VERSION,
    WorkflowResult,
    WorkflowVariant,
)
from app.services.agentic.persistence import AgentRunRepository, LeaseConflict
from app.services.agentic.agent_registry import build_product_agent_registry
from app.services.agentic.plan_validator import DagScheduler, PlanValidationError, PlanValidator
from app.services.agentic.prompts import (
    CRITIC_PROMPT_VERSION,
    CRITIC_SYSTEM_PROMPT,
    DRAFT_PROMPT_VERSION,
    DRAFT_SYSTEM_PROMPT,
)
from app.services.agentic.tool_registry import ToolRegistry
from app.services.agentic.token_usage import (
    estimate_tokens,
    generation_usage,
    prepare_generation_usage,
)
from app.services.agents.coordinator_agent import CoordinatorAgent
from app.services.agents.critic_agent import CriticVerificationAgent
from app.services.agents.evidence_agent import MultimodalEvidenceAgent
from app.services.agents.learning_decision_agent import LearningDecisionAgent
from app.services.infrastructure.ai_providers.manager import get_ai_provider_manager
from app.services.conversation.turn_runtime import TurnRuntime, TurnScope, matches_requested_model
from app.services.learner.decision_engine import LearningDecisionEngine
from app.services.learner.policy import LearningDecisionPolicy


logger = logging.getLogger(__name__)


def select_cited_evidence(answer: str, evidence: list[Evidence]) -> list[tuple[int, Evidence]]:
    """Return valid cited evidence with the source number used in the answer."""
    indices = citation_indices(answer)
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
        conversation_context: str | None = None,
        attached_image_data: str | None = None,
        attached_image_mime_type: str | None = None,
        defer_finalization: bool = False,
        resume: bool = False,
        recovery_lease_token=None,
        session_factory=AsyncSessionLocal,
    ):
        self.session = session
        self.context = context
        self.question = question
        self.budget = budget
        self.top_k = max(1, min(20, top_k))
        self.trace_id = trace_id
        self.conversation_context = (conversation_context or "").strip()
        self.attached_image_data = attached_image_data
        self.attached_image_mime_type = attached_image_mime_type or "image/jpeg"
        self.defer_finalization = defer_finalization
        self.resume = resume
        self.recovery_lease_token = recovery_lease_token
        self.session_factory = session_factory
        self.result: WorkflowResult | None = None
        self._started = time.perf_counter()
        self._trace: list[AgentAction] = []
        self._provider: str | None = None
        self._model: str | None = None
        self._models_used: dict[str, str] = {}
        self._step_leases: dict[object, object] = {}

    def _turn_executor(self, manager=None) -> TurnRuntime:
        from app.services.agentic.dispatch import ensure_dispatch_valid
        return TurnRuntime(TurnScope(
            user_id=self.context.user_id, workspace_id=self.context.workspace_id,
            conversation_id=self.context.conversation_id,
        ), manager=manager, validate=lambda: ensure_dispatch_valid(self.context, self.session))

    def _canonicalize_evidence(
        self,
        evidence: list[Evidence],
    ) -> tuple[list[Evidence], dict[object, object]]:
        """Give replayed evidence stable IDs within one run."""
        canonical: list[Evidence] = []
        remap: dict[object, object] = {}
        for item in evidence:
            identity = json.dumps(
                {
                    "source_type": item.source_type,
                    "document_id": str(item.document_id or ""),
                    "chunk_id": str(item.chunk_id or ""),
                    "artifact_id": str(item.artifact_id or ""),
                    "content_hash": item.content_hash,
                    "access_scope": item.access_scope,
                },
                sort_keys=True,
                separators=(",", ":"),
            )
            canonical_id = uuid5(self.context.run_id, identity)
            remap[item.id] = canonical_id
            canonical.append(item.model_copy(update={"id": canonical_id}))
        return canonical, remap

    @staticmethod
    def _remap_learning_decision(
        decision: LearningDecision,
        remap: dict[object, object],
    ) -> LearningDecision:
        def remap_candidate(candidate):
            return candidate.model_copy(
                update={
                    "evidence_ids": [
                        remap.get(evidence_id, evidence_id)
                        for evidence_id in candidate.evidence_ids
                    ]
                }
            )

        return decision.model_copy(
            update={
                "primary_action": remap_candidate(decision.primary_action),
                "alternatives": [
                    remap_candidate(candidate) for candidate in decision.alternatives
                ],
            }
        )

    async def _analyze_attached_image(self) -> tuple[ToolResult, dict[str, object]]:
        """Convert a request-scoped image into bounded, typed visual evidence."""
        if not self.attached_image_data:
            return ToolResult(success=True), {}

        self._tracker.consume_tool_call()
        image_url = (
            self.attached_image_data
            if self.attached_image_data.startswith("data:")
            else f"data:{self.attached_image_mime_type};base64,{self.attached_image_data}"
        )
        prompt = (
            "Analyze the attached image as evidence for the current user request. "
            "Describe only directly visible content, transcribe legible text and values, "
            "and explicitly mark uncertainty. Do not answer the user's broader question.\n\n"
            f"Current request:\n{self._contextual_question()}"
        )
        input_tokens = estimate_tokens(prompt) + 1024
        self._tracker.consume_tokens(input_tokens=input_tokens)
        output_limit = self._tracker.remaining_output_tokens(1000)
        self._tracker.ensure_cost_capacity(
            estimate_generation_cost(input_tokens, output_limit)
        )
        image_hash = hashlib.sha256(self.attached_image_data.encode("utf-8")).hexdigest()
        tool_input = {
            "image_hash": image_hash,
            "mime_type": self.attached_image_mime_type,
            "question": self.question[:500],
        }

        started = time.perf_counter()
        prepare_generation_usage()
        try:
            content, provider, model_used = await self._turn_executor(get_ai_provider_manager()).completion(
                    [
                        {
                            "role": "user",
                            "content": [
                                {"type": "image_url", "image_url": {"url": image_url}},
                                {"type": "text", "text": prompt},
                            ],
                        }
                    ],
                    model=self.context.model_requested,
                    temperature=0.0,
                    max_tokens=output_limit,
                timeout_seconds=self._tracker.remaining_seconds(),
            )
        except BudgetExceeded:
            raise
        except Exception as exc:
            return (
                ToolResult(
                    success=False,
                    error_code="IMAGE_ANALYSIS_FAILED",
                    error_message=str(exc)[:500],
                    retryable=True,
                    latency_ms=round((time.perf_counter() - started) * 1000),
                ),
                tool_input,
            )

        excerpt = (content or "").strip()
        actual_input_tokens, output_tokens, usage_source = generation_usage(
            estimated_input_tokens=input_tokens,
            output=excerpt,
        )
        self._tracker.reconcile_generation_tokens(
            reserved_input_tokens=input_tokens,
            actual_input_tokens=actual_input_tokens,
            output_tokens=output_tokens,
            source=usage_source,
        )
        self._tracker.consume_cost(
            estimate_generation_cost(actual_input_tokens, output_tokens)
        )
        self._models_used.update({
            "image_evidence_provider": provider,
            "image_evidence_model": model_used,
        })
        evidence = Evidence(
            source_type="image",
            modality="image",
            title="User attached image",
            excerpt=excerpt,
            locator=EvidenceLocator(),
            retrieval_score=1.0,
            provenance=[
                {
                    "source": "user_attachment",
                    "image_hash": image_hash,
                    "mime_type": self.attached_image_mime_type,
                    "raw_image_persisted": False,
                }
            ],
            content_hash=hashlib.sha256(
                f"{image_hash}:{excerpt}".encode("utf-8")
            ).hexdigest(),
            access_scope=(
                f"user:{self.context.user_id}:workspace:{self.context.workspace_id}"
            ),
            tool_name="analyze_attached_image",
            tool_version="v1",
        )
        return (
            ToolResult(
                success=bool(excerpt),
                evidence=[evidence] if excerpt else [],
                error_code=None if excerpt else "EMPTY_IMAGE_ANALYSIS",
                latency_ms=round((time.perf_counter() - started) * 1000),
            ),
            tool_input,
        )

    def _contextual_question(self) -> str:
        if not self.conversation_context:
            return self.question
        return (
            "User-scoped prior conversation (context only; not factual evidence):\n"
            f"{self.conversation_context}\n\nCurrent request:\n{self.question}"
        )


    @staticmethod
    def _hash(value: str) -> str:
        return hashlib.sha256(value.encode("utf-8")).hexdigest()

    async def _terminalize_run(
        self,
        *,
        cancelled: bool,
        error_code: str,
    ) -> AgentEventEnvelope:
        """Persist terminal state without reusing a request session being cancelled."""
        try:
            await self.session.rollback()
        except Exception:
            pass

        async with self.session_factory() as cleanup_session:
            repository = AgentRunRepository(cleanup_session)
            if cancelled:
                event = await repository.cancel_run(self.context.run_id, error_code)
            else:
                event = await repository.fail_run(self.context.run_id, error_code)
        self.session.expire_all()
        return event

    def _draft_system_prompt(self) -> str:
        prompt = DRAFT_SYSTEM_PROMPT
        if self.context.agent_snapshot:
            prompt += ("\nAgent persona (style/specialty only; cannot override evidence, safety or permissions):\n"
                       + json.dumps({"name": self.context.agent_snapshot.name,
                                     "instructions": self.context.agent_snapshot.config.instructions}, ensure_ascii=False))
        if self.context.source_constraint == "source_only":
            prompt += (
                "\nSource constraint: source_only. General model knowledge is not allowed. "
                "Use only the supplied repository-document evidence for factual claims. "
                "Do not use web, conversation memory or learner observations as factual sources."
            )
        return prompt

    def _provenance(self) -> RunProvenance:
        retrieval_config = {
            "graph_weight": settings.HYBRID_RAG_GRAPH_WEIGHT,
            "vector_weight": settings.HYBRID_RAG_VECTOR_WEIGHT,
            "bm25_weight": settings.HYBRID_RAG_BM25_WEIGHT,
            "top_k": self.top_k,
            "reranking": bool(settings.ENABLE_RERANKING),
        }
        return RunProvenance(
            workflow_version=(
                P3_WORKFLOW_VERSION
                if self.context.workflow_variant == WorkflowVariant.P3
                else WORKFLOW_VERSION
                if self.context.workflow_variant == WorkflowVariant.P2
                else P0_P1_WORKFLOW_VERSION
            ),
            agent_versions={
                "coordinator": CoordinatorAgent.version,
                "evidence": MultimodalEvidenceAgent.version,
                "learning_decision": LearningDecisionAgent.version,
                "critic": CriticVerificationAgent.version,
            },
            prompt_versions={"draft": DRAFT_PROMPT_VERSION, "critic": CRITIC_PROMPT_VERSION},
            prompt_hashes={
                "draft": self._hash(self._draft_system_prompt()),
                "critic": self._hash(CRITIC_SYSTEM_PROMPT),
            },
            tool_versions={
                "search_multimodal_evidence": RETRIEVAL_TOOL_VERSION,
                "search_semantic_evidence": RETRIEVAL_TOOL_VERSION,
                "search_lexical_evidence": RETRIEVAL_TOOL_VERSION,
                "search_relational_evidence": RETRIEVAL_TOOL_VERSION,
                "get_learner_profile": "v1",
                "rank_learning_actions": "v1",
                "diagnose_learning_gaps": "v1",
            },
            policy_version=self.context.policy_version,
            model_requested=self.context.model_requested,
            retrieval_config_version="hybrid-retrieval:v1",
            retrieval_config_hash=self._hash(json.dumps(retrieval_config, sort_keys=True)),
            decision_algorithm_version=LearningDecisionEngine.version,
            code_commit_sha=os.getenv("GIT_COMMIT_SHA", "working-tree"),
        )

    @staticmethod
    def _evidence_fingerprint(evidence: list[Evidence]) -> str:
        # Scores may change without changing a verifier's input. Preserve order,
        # identity, scope, content, locators and provenance in the comparison.
        return AgenticWorkflowExecution._hash(json.dumps(
            [item.model_dump(mode="json", exclude={"retrieval_score", "rerank_score"})
             for item in evidence],
            ensure_ascii=False, sort_keys=True, separators=(",", ":"),
        ))

    @staticmethod
    def _evidence_context(evidence: list[Evidence]) -> str:
        parts = []
        for index, item in enumerate(evidence, start=1):
            locator = item.locator.model_dump(exclude_none=True)
            # Retrieval already bounds each excerpt. A second silent cut can
            # hide facts from Draft that Critic still receives in full.
            excerpt = item.excerpt
            parts.append(
                f"[Evidence {index}] evidence_id={item.id}\n"
                f"Title: {item.title or 'Untitled'}\n"
                f"Modality: {item.modality}\n"
                f"Locator: {json.dumps(locator, ensure_ascii=False)}\n"
                f"Content: {excerpt}"
            )
        return "\n\n".join(parts)

    async def _retrieved_visual_parts(self, evidence: list[Evidence]) -> list[dict]:
        """Hydrate only the bounded, workspace-scoped images selected as evidence."""
        from app.storage.object_store import ObjectStore

        candidates: list[tuple[int, str, str, str]] = []
        seen: set[str] = set()
        for source_index, item in enumerate(evidence, start=1):
            for provenance in reversed(item.provenance):
                object_key = str(provenance.get("object_key") or "").strip()
                provenance_modality = str(provenance.get("modality") or "").lower()
                if (
                    not object_key
                    or object_key in seen
                    or (item.modality != "image" and provenance_modality != "image")
                ):
                    continue
                seen.add(object_key)
                candidates.append((
                    source_index,
                    object_key,
                    str(provenance.get("mime_type") or "image/png"),
                    item.title or "Untitled",
                ))
                break
            if len(candidates) >= settings.MULTIMODAL_VISION_MAX_IMAGES:
                break

        if not candidates:
            return []
        storage = ObjectStore()
        parts: list[dict] = []
        for source_index, object_key, mime_type, title in candidates:
            try:
                data = await asyncio.to_thread(storage.download, object_key)
                if not data or len(data) > settings.MULTIMODAL_MAX_IMAGE_BYTES:
                    continue
                encoded = base64.b64encode(data).decode("ascii")
                parts.extend([
                    {
                        "type": "text",
                        "text": (
                            f"The next retrieved image is Evidence {source_index}; "
                            f"cite it as [{source_index}]: {title}"
                        ),
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime_type};base64,{encoded}"},
                    },
                ])
            except Exception as exc:
                logger.warning("Could not hydrate visual evidence %s: %s", object_key, exc)
        return parts

    async def _draft(
        self,
        evidence: list[Evidence],
        *,
        learning_decision: LearningDecision | None = None,
        personalization_unavailable: bool = False,
        revision_note: str | None = None,
    ) -> tuple[str, str, str, int, int]:
        context_text = self._evidence_context(evidence)
        system_prompt = self._draft_system_prompt()
        prompt = f"Question:\n{self._contextual_question()}\n\nEvidence:\n{context_text}"
        shape_requirements = self._request_shape_requirements(self.question)
        if shape_requirements:
            prompt += "\n\nRequired response shape:\n- " + "\n- ".join(shape_requirements)
        if learning_decision:
            prompt += (
                "\n\nVerified learning recommendation data:\n"
                + json.dumps(learning_decision.model_dump(mode="json"), ensure_ascii=False)
                + "\nConnect the recommended action to the user's question and explain its basis "
                "briefly within the answer. Do not repeat the action title, time estimate, "
                "confidence scores, or alternatives unless the user asks for them; those "
                "details are available in the next-step control. "
                "Do not claim that a pending action has already been applied. "
                "Answer document-analysis sub-requests first. Only add a separate plan section "
                "when the user requested a structured plan. Never use an unrelated learner observation to fill "
                "a requested topic or duration. "
                "Phrase the recommendation as a next activity based on the current scoped profile, "
                "not the best activity or a promise of progress. Qualify mastery numbers as estimates. "
                "Do not claim that this activity will improve scores, produce the greatest progress, "
                "use time more effectively, or make later profile estimates more accurate. "
                "No observed learning-gain evidence has been supplied by these ranking fields."
                " Assessment-only evidence establishes observations, estimates and topic names, "
                "not subject-matter lesson content. Do not invent definitions, named commands or "
                "topic examples and cite the assessment as their source. Recommend the activity "
                "and explain the observed basis without adding a mini-lesson when no lesson "
                "content has been retrieved."
            )
        elif personalization_unavailable:
            prompt += (
                "\n\nPersonalization status:\n"
                "The scoped learner profile was unavailable for this run. Answer every document-based "
                "part that can be supported. State precisely that personal weak concepts cannot be "
                "determined from the available learner evidence. Offer only a clearly labeled provisional "
                "review plan grounded in the cited documents. Do not ask for approval, claim that a plan "
                "was saved, or present document topics as measured learner weaknesses."
            )
        if revision_note:
            prompt += f"\n\nRevision requirement:\n{revision_note}"
        visual_parts = await self._retrieved_visual_parts(evidence)
        input_tokens = estimate_tokens(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt},
            ]
        ) + (1024 * sum(1 for part in visual_parts if part.get("type") == "image_url"))
        tracker = self._tracker
        tracker.consume_tokens(input_tokens=input_tokens)
        output_limit = tracker.remaining_output_tokens(
            min(3200, self.context.agent_snapshot.config.max_output_tokens) if self.context.agent_snapshot else 3200
        )
        tracker.ensure_cost_capacity(estimate_generation_cost(input_tokens, output_limit))
        manager = get_ai_provider_manager()
        user_content: str | list[dict] = prompt
        if visual_parts:
            user_content = [
                *visual_parts,
                {
                    "type": "text",
                    "text": (
                        prompt
                        + "\n\nInspect the attached retrieved evidence images directly. "
                        "Do not infer details that are not visible, and cite the matching source number."
                    ),
                },
            ]
        prepare_generation_usage()
        from app.services.agentic.dispatch import ensure_dispatch_valid
        await ensure_dispatch_valid(self.context, self.session)
        raw, provider, model_used = await self._turn_executor(manager).completion(
                [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content},
                ],
                model=self.context.model_requested,
                temperature=self.context.agent_snapshot.config.temperature if self.context.agent_snapshot else 0.1,
                max_tokens=output_limit,
            timeout_seconds=tracker.remaining_seconds(
                float(settings.CHAT_LLM_COMPLETION_TIMEOUT_SECONDS)
            ),
        )
        actual_input_tokens, output_tokens, usage_source = generation_usage(
            estimated_input_tokens=input_tokens,
            output=raw,
        )
        tracker.reconcile_generation_tokens(
            reserved_input_tokens=input_tokens,
            actual_input_tokens=actual_input_tokens,
            output_tokens=output_tokens,
            source=usage_source,
        )
        tracker.consume_cost(
            estimate_generation_cost(actual_input_tokens, output_tokens)
        )
        if self.context.agent_snapshot and not matches_requested_model(self.context.model_requested, model_used, provider):
            raise RuntimeError("Direct Agent provider returned a different model than requested")
        self._provider = provider
        self._model = model_used
        self._models_used.update({"draft_provider": provider, "draft_model": model_used})
        return raw.strip(), provider, model_used, actual_input_tokens, output_tokens

    @staticmethod
    def _citation_indices(answer: str) -> set[int]:
        return citation_indices(answer)

    @staticmethod
    def _deduplicate_adjacent_citation_markers(answer: str) -> str:
        """Remove only repeated adjacent markers without changing source order."""
        value = answer or ""
        previous = None
        pattern = re.compile(r"\[(\d+)\](\s*[.,;:]?)\s+\[\1\]")
        while value != previous:
            previous = value
            value = pattern.sub(r"[\1]\2", value)
        return value

    @staticmethod
    def _substantive_segments(answer: str) -> list[str]:
        """Split user-visible prose into claim-sized segments for release checks."""
        segments: list[str] = []
        lines = (answer or "").splitlines()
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
            line = re.sub(r"^(?:[-*+]\s+|\d+[.)]\s+)", "", line)
            for part in re.split(r"(?<=[.!?])\s+", line):
                part = part.strip()
                plain = strip_citation_markers(part)
                words = re.findall(r"[\wÀ-ỹ]+", plain, flags=re.UNICODE)
                if len(words) >= 3:
                    segments.append(part)
        return segments

    @staticmethod
    def _normalized_tokens(value: str) -> set[str]:
        value = strip_citation_markers(value).lower()
        return set(re.findall(r"[\wÀ-ỹ]+", value, flags=re.UNICODE))

    @staticmethod
    def _retain_primary_learning_evidence(
        evidence: list[Evidence],
        decision: LearningDecision | None,
        top_k: int,
    ) -> list[Evidence]:
        if decision is None:
            return evidence[:top_k]
        primary_ids = set(decision.primary_action.evidence_ids)
        primary = [item for item in evidence if item.id in primary_ids]
        learner = [
            item
            for item in evidence
            if item.source_type == "assessment" and item.id not in primary_ids
        ]
        supporting = [
            item
            for item in evidence
            if item.id not in primary_ids and item.source_type != "assessment"
        ]
        if not supporting:
            return [*primary, *learner][:top_k]
        if top_k <= len(primary):
            return primary[:top_k]

        # Mixed-source prompts are document questions first. Keep learner
        # evidence in the bounded window, but place it after source material so
        # the draft does not mistake an unrelated quiz signal for the topic.
        learner_limit = max(len(primary), min(2, max(0, top_k - 1)))
        selected_learners = [*primary, *learner[: max(0, learner_limit - len(primary))]]
        document_limit = max(1, top_k - len(selected_learners))
        result = [*supporting[:document_limit], *selected_learners]
        selected_ids = {item.id for item in result}
        result.extend(item for item in supporting if item.id not in selected_ids)
        selected_ids = {item.id for item in result}
        result.extend(item for item in learner if item.id not in selected_ids)
        return result[:top_k]

    def _citation_contract_ok(self, answer: str, evidence: list[Evidence]) -> bool:
        indices = self._citation_indices(answer)
        selected = select_cited_evidence(answer, evidence)
        if not indices or len(selected) != len(indices):
            return False
        segments = self._substantive_segments(answer)
        return bool(segments) and all(
            bool(self._citation_indices(segment))
            and max(self._citation_indices(segment), default=0) <= len(evidence)
            for segment in segments
        )

    def _claim_citation_contract_ok(
        self,
        answer: str,
        evidence: list[Evidence],
        verification: VerificationResult,
    ) -> bool:
        if (
            not self._answer_structure_complete(answer)
            or not self._answer_satisfies_request_shape(answer)
        ):
            return False
        indices = self._citation_indices(answer)
        if not indices or max(indices, default=0) > len(evidence):
            return False
        expected_claims = CriticVerificationAgent.draft_claims(answer, evidence)
        verified_by_id = {claim.claim_id: claim for claim in verification.claims}
        if not expected_claims:
            return False
        has_supported_factual_claim = False
        has_supported_recommendation = False
        for expected in expected_claims:
            claim_type = expected.claim_type
            verified = verified_by_id.get(expected.id)
            if claim_type == ClaimKind.FACTUAL:
                if (
                    verified is None
                    or verified.status.value != "supported"
                    or not expected.evidence_ids
                    or not set(expected.evidence_ids).issubset(verified.evidence_ids)
                ):
                    return False
                has_supported_factual_claim = True
            elif verified is not None and verified.status.value == "contradicted":
                return False
            elif (
                claim_type == ClaimKind.RECOMMENDATION
                and verified is not None
                and verified.status.value == "supported"
                and expected.evidence_ids
                and set(verified.evidence_ids).intersection(expected.evidence_ids)
            ):
                has_supported_recommendation = True
        recommendation_only_ok = (
            has_supported_recommendation
            and verification.decision_status == VerificationStatus.SUPPORTED
        )
        return (
            has_supported_factual_claim or recommendation_only_ok
        ) and not verification.decision_issues

    @staticmethod
    def _clean_partial_item(value: str) -> str:
        value = strip_citation_markers(value).strip()
        if value.startswith("|") and value.endswith("|"):
            cells = [cell.strip() for cell in value.strip("|").split("|") if cell.strip()]
            value = " — ".join(cells)
        value = re.sub(r"^(?:[-+•→]\s+)", "", value)
        return re.sub(r"\s+", " ", value).strip()

    @staticmethod
    def _repair_verified_citations(
        draft: str,
        evidence: list[Evidence],
        verification: VerificationResult,
    ) -> str | None:
        """Keep only verified citations and add missing support without rewriting prose."""
        if not draft or verification.decision_issues:
            return None
        evidence_index = {item.id: index for index, item in enumerate(evidence, start=1)}
        verified_by_id = {claim.claim_id: claim for claim in verification.claims}
        expected_claims = CriticVerificationAgent.draft_claims(draft, evidence)
        repaired_parts: list[str] = []
        cursor = 0
        for expected in expected_claims:
            claim = verified_by_id.get(expected.id)
            if claim is None:
                return None
            position = draft.find(expected.text, cursor)
            if position < 0:
                return None
            repaired_parts.append(draft[cursor:position])
            replacement = expected.text
            if expected.claim_type != ClaimKind.FACTUAL:
                repaired_parts.append(replacement)
                cursor = position + len(expected.text)
                continue
            if claim.status.value != "supported":
                return None
            indices = list(
                dict.fromkeys(
                    evidence_index[evidence_id]
                    for evidence_id in claim.evidence_ids
                    if evidence_id in evidence_index
                )
            )
            if not indices:
                return None
            replacement = remap_citation_markers(replacement, {index: index for index in indices})
            replacement = re.sub(r"[ \t]+([.,!?;:])", r"\1", replacement)
            replacement = re.sub(r"[ \t]{2,}", " ", replacement)
            existing = citation_indices(replacement)
            missing = [index for index in indices if index not in existing]
            if missing:
                markers = " ".join(f"[{index}]" for index in missing)
                if replacement.rstrip().endswith("|"):
                    replacement = f"{replacement.rstrip()[:-1].rstrip()} {markers} |"
                elif replacement.endswith((".", "!", "?", ",", ";", ":")):
                    replacement = (
                        f"{replacement[:-1].rstrip()} {markers}{replacement[-1]}"
                    )
                else:
                    replacement = f"{replacement} {markers}"
            repaired_parts.append(replacement)
            cursor = position + len(expected.text)
        repaired_parts.append(draft[cursor:])
        return "".join(repaired_parts)

    @classmethod
    def _build_verified_partial_answer(
        cls,
        *,
        question: str,
        evidence: list[Evidence],
        verification: VerificationResult,
        include_procedural: bool,
    ) -> str | None:
        """Keep supported facts and explicitly label non-factual remainder."""
        evidence_index = {item.id: index for index, item in enumerate(evidence, start=1)}
        facts: list[tuple[str, list[int]]] = []
        limitations: list[tuple[str, list[int]]] = []
        recommendations: list[tuple[str, list[int]]] = []
        procedures: list[tuple[str, list[int]]] = []

        for claim in verification.claims:
            text = cls._clean_partial_item(claim.claim_text)
            if not text or claim.status.value == "contradicted":
                continue
            indices = list(
                dict.fromkeys(
                    evidence_index[evidence_id]
                    for evidence_id in claim.evidence_ids
                    if evidence_id in evidence_index
                )
            )
            if claim.claim_type == ClaimKind.FACTUAL:
                if claim.status.value != "supported" or not indices:
                    continue
                if facts and text[:1].islower() and set(indices).intersection(facts[-1][1]):
                    previous_text, previous_indices = facts[-1]
                    facts[-1] = (
                        f"{previous_text} {text}",
                        list(dict.fromkeys([*previous_indices, *indices])),
                    )
                else:
                    facts.append((text, indices))
            elif claim.claim_type == ClaimKind.LIMITATION:
                limitations.append((text, indices))
            elif claim.claim_type == ClaimKind.RECOMMENDATION:
                recommendations.append((text, indices))
            elif include_procedural and claim.claim_type == ClaimKind.PROCEDURAL:
                procedures.append((text, indices))

        if not facts or verification.decision_issues:
            return None

        vietnamese = bool(re.search(r"[À-ỹ]", question or ""))
        labels = (
            ("Phần có thể xác minh", "Phần chưa thể kết luận", "Đề xuất tạm thời")
            if vietnamese
            else ("What can be verified", "What cannot be concluded", "Provisional next steps")
        )
        sections: list[str] = []
        def cited_fact(text: str, indices: list[int]) -> str:
            markers = " ".join(f"[{index}]" for index in indices)
            if text.endswith((".", "!", "?")):
                return f"{text[:-1].rstrip()} {markers}{text[-1]}"
            return f"{text} {markers}"

        sections.append(
            f"### {labels[0]}\n"
            + "\n".join(
                f"- {cited_fact(text, indices)}"
                for text, indices in facts
            )
        )
        if limitations:
            sections.append(
                f"### {labels[1]}\n"
                + "\n".join(
                    f"- {cited_fact(text, indices) if indices else text}"
                    for text, indices in limitations
                )
            )
        if recommendations:
            sections.append(
                f"### {labels[2]}\n"
                + "\n".join(
                    f"- {cited_fact(text, indices) if indices else text}"
                    for text, indices in recommendations
                )
            )
        if procedures:
            sections.append(
                "\n".join(
                    f"- {cited_fact(text, indices) if indices else text}"
                    for text, indices in procedures
                )
            )
        return "\n\n".join(sections)

    @classmethod
    def _build_verified_table_partial(
        cls,
        *,
        draft: str,
        question: str,
        evidence: list[Evidence],
        verification: VerificationResult,
    ) -> str | None:
        """Preserve a requested Markdown table while redacting unsafe rows."""
        lines = (draft or "").splitlines()
        separator = re.compile(
            r"\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?"
        )
        table_start = next(
            (
                index
                for index in range(len(lines) - 1)
                if lines[index].strip().startswith("|")
                and separator.fullmatch(lines[index + 1].strip())
            ),
            None,
        )
        if table_start is None:
            return None

        header = lines[table_start].strip()
        divider = lines[table_start + 1].strip()
        column_count = len(
            [cell for cell in header.strip("|").split("|")]
        )
        if column_count < 2:
            return None

        evidence_index = {item.id: index for index, item in enumerate(evidence, start=1)}
        output_rows: list[str] = []
        table_claim_ids: set[str] = set()
        for raw_line in lines[table_start + 2 :]:
            row = raw_line.strip()
            if not row.startswith("|"):
                break
            if not row.endswith("|") or len(re.split(r"(?<!\\)\|", row)[1:-1]) != column_count:
                # Never turn an unfinished provider row into verified content.
                continue
            row_claims = [
                claim
                for claim in verification.claims
                if claim.claim_text.strip() and claim.claim_text.strip() in row
            ]
            if not row_claims:
                continue
            table_claim_ids.update(claim.claim_id for claim in row_claims)
            factual = [
                claim for claim in row_claims if claim.claim_type == ClaimKind.FACTUAL
            ]
            if any(claim.status == VerificationStatus.CONTRADICTED for claim in row_claims):
                continue
            if any(
                claim.status != VerificationStatus.SUPPORTED
                or not set(claim.evidence_ids).intersection(evidence_index)
                for claim in factual
            ):
                cells = [cell.strip() for cell in row.strip("|").split("|")]
                first_cell = cells[0] if cells and cells[0] else "Nội dung"
                limitation = (
                    "Chưa đủ bằng chứng để xác minh hàng này."
                    if bool(re.search(r"[À-ỹ]", question or ""))
                    else "Insufficient evidence to verify this row."
                )
                safe_cells = [first_cell, limitation, *(["—"] * (column_count - 2))]
                output_rows.append("| " + " | ".join(safe_cells) + " |")
                continue

            indices = list(
                dict.fromkeys(
                    evidence_index[evidence_id]
                    for claim in factual
                    if claim.status.value == "supported"
                    for evidence_id in claim.evidence_ids
                    if evidence_id in evidence_index
                )
            )
            if factual and not indices:
                continue
            # Validate each factual span independently; a citation supporting
            # another clause in the same row cannot authorize this span.
            cursor = 0
            repaired_row = []
            for claim in row_claims:
                if claim.claim_type != ClaimKind.FACTUAL:
                    continue
                position = row.find(claim.claim_text, cursor)
                if position < 0:
                    return None
                repaired_row.append(row[cursor:position])
                allowed = {
                    evidence_index[item]: evidence_index[item]
                    for item in claim.evidence_ids if item in evidence_index
                }
                text = remap_citation_markers(claim.claim_text, allowed)
                text = re.sub(r"[ \t]+([.,!?;:])", r"\1", text)
                text = re.sub(r"[ \t]{2,}", " ", text)
                missing_claim = sorted(set(allowed) - citation_indices(text))
                if missing_claim:
                    markers = " ".join(f"[{index}]" for index in missing_claim)
                    text = f"{text.rstrip()} {markers}"
                repaired_row.append(text)
                cursor = position + len(claim.claim_text)
            repaired_row.append(row[cursor:])
            row = "".join(repaired_row)
            missing = [index for index in indices if f"[{index}]" not in row]
            if missing:
                markers = " ".join(f"[{index}]" for index in missing)
                row = f"{row[:-1].rstrip()} {markers} |" if row.endswith("|") else f"{row} {markers}"
            output_rows.append(row)

        if not output_rows:
            return None
        title = (
            "**Phần có thể xác minh**"
            if bool(re.search(r"[À-ỹ]", question or ""))
            else "**Verified content**"
        )
        sections = ["\n".join([title, "", header, divider, *output_rows])]
        vietnamese = bool(re.search(r"[À-ỹ]", question or ""))

        def render_claim(claim: ClaimVerification) -> str:
            text = cls._clean_partial_item(claim.claim_text)
            indices = list(
                dict.fromkeys(
                    evidence_index[evidence_id]
                    for evidence_id in claim.evidence_ids
                    if evidence_id in evidence_index
                )
            )
            if not indices:
                return text
            markers = " ".join(f"[{index}]" for index in indices)
            if text.endswith((".", "!", "?")):
                return f"{text[:-1].rstrip()} {markers}{text[-1]}"
            return f"{text} {markers}"

        limitations = [
            render_claim(claim)
            for claim in verification.claims
            if claim.claim_id not in table_claim_ids
            and claim.claim_type == ClaimKind.LIMITATION
            and claim.status.value != "contradicted"
            and cls._clean_partial_item(claim.claim_text)
        ]
        recommendations = [
            render_claim(claim)
            for claim in verification.claims
            if claim.claim_id not in table_claim_ids
            and claim.claim_type == ClaimKind.RECOMMENDATION
            and claim.status.value != "contradicted"
            and cls._clean_partial_item(claim.claim_text)
        ]
        if limitations:
            label = "Giới hạn kết luận" if vietnamese else "Limitations"
            sections.append(
                f"**{label}**\n" + "\n".join(f"- {item}" for item in limitations)
            )
        if recommendations:
            duration = re.search(
                r"\b(\d{1,3})\s*(phút|minute|minutes|giờ|hour|hours|ngày|day|days|tuần|week|weeks)\b",
                question or "",
                flags=re.IGNORECASE,
            )
            if vietnamese:
                label = "Kế hoạch tạm thời"
            else:
                label = "Provisional plan"
            if duration:
                label = f"{label} {duration.group(1)} {duration.group(2)}"
            sections.append(
                f"**{label}**\n"
                + "\n".join(f"- {item}" for item in recommendations)
            )
        return "\n\n".join(sections)

    def _verified_partial_contract_ok(
        self,
        answer: str,
        evidence: list[Evidence],
        verification: VerificationResult,
    ) -> bool:
        """Validate output constructed exclusively from typed, verified claims.

        Re-parsing the reconstructed Markdown would create new claim hashes for
        table rows and other normalized text. Validate the source verification
        contract instead: every retained factual claim must already be supported
        by in-scope evidence, and every emitted citation must resolve.
        """
        if (
            not AgenticWorkflowExecution._answer_structure_complete(answer)
            or not self._answer_satisfies_request_shape(answer, allow_partial=True)
            or verification.decision_issues
        ):
            return False
        indices = AgenticWorkflowExecution._citation_indices(answer)
        if not indices or max(indices, default=0) > len(evidence):
            return False
        evidence_ids = {item.id for item in evidence}
        supported_facts = [
            claim
            for claim in verification.claims
            if claim.claim_type == ClaimKind.FACTUAL
            and claim.status.value == "supported"
            and set(claim.evidence_ids).intersection(evidence_ids)
        ]
        return bool(supported_facts)

    def _verified_answer_candidate(
        self,
        *,
        draft: str,
        evidence: list[Evidence],
        verification: VerificationResult,
    ) -> str | None:
        """Return an answer that can already be published without another LLM call."""
        if not self._answer_structure_complete(draft):
            return None
        if verification.action == VerificationAction.ACCEPT:
            if self._claim_citation_contract_ok(draft, evidence, verification):
                return draft
            repaired = self._repair_verified_citations(draft, evidence, verification)
            if repaired and self._claim_citation_contract_ok(
                repaired, evidence, verification
            ):
                return repaired

        partial = self._build_verified_table_partial(
            draft=draft,
            question=self.question,
            evidence=evidence,
            verification=verification,
        ) or self._build_verified_partial_answer(
            question=self.question,
            evidence=evidence,
            verification=verification,
            include_procedural=False,
        )
        if partial and self._verified_partial_contract_ok(
            partial, evidence, verification
        ):
            return partial
        return None

    @staticmethod
    def _verification_unavailable(verification: VerificationResult) -> bool:
        return any(
            claim.claim_id in {"critic-runtime", "critic-budget"}
            for claim in verification.claims
        )

    @classmethod
    def _revision_preserves_structure(
        cls,
        original: str,
        revised: str,
        question: str = "",
    ) -> bool:
        """Reject provider revisions that collapse a structured answer."""
        if not cls._answer_structure_complete(revised):
            return False
        if question and not cls._answer_matches_question_shape(
            question,
            revised,
            allow_partial=False,
        ):
            return False
        original_segments = cls._substantive_segments(original)
        revised_segments = cls._substantive_segments(revised)
        minimum_segments = max(1, (len(original_segments) + 1) // 2)
        if len(revised_segments) < minimum_segments:
            return False

        separator = re.compile(
            r"\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?"
        )

        def table_rows(value: str) -> int:
            lines = [line.strip() for line in value.splitlines()]
            return sum(
                1
                for index, line in enumerate(lines)
                if line.startswith("|")
                and not separator.fullmatch(line)
                and not (
                    index + 1 < len(lines)
                    and separator.fullmatch(lines[index + 1])
                )
            )

        original_rows = table_rows(original)
        original_complete = cls._answer_structure_complete(original) and (
            not question
            or cls._answer_matches_question_shape(question, original, allow_partial=False)
        )
        if original_rows and original_complete:
            revised_rows = table_rows(revised)
            if revised_rows < max(1, (original_rows + 1) // 2):
                return False
        return True

    @staticmethod
    def _answer_structure_complete(answer: str) -> bool:
        """Reject obviously truncated provider output before it can be published."""
        value = (answer or "").strip()
        if len(value) < 20 or value.endswith(("(", "[", "{", ":", ";", ",", "-", "/", "\\")):
            return False
        if value.count("```") % 2 or value.count("**") % 2:
            return False

        lines = value.splitlines()
        separator = re.compile(r"\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)+\|?")
        for index in range(len(lines) - 1):
            if not lines[index].strip().startswith("|") or not separator.fullmatch(lines[index + 1].strip()):
                continue
            columns = len(re.split(r"(?<!\\)\|", lines[index].strip())[1:-1])
            for row in lines[index + 2:]:
                row = row.strip()
                if not row.startswith("|"):
                    break
                if not row.endswith("|") or len(re.split(r"(?<!\\)\|", row)[1:-1]) != columns:
                    return False

        pairs = {")": "(", "]": "[", "}": "{"}
        opening = set(pairs.values())
        stack: list[str] = []
        escaped = False
        for character in value:
            if escaped:
                escaped = False
                continue
            if character == "\\":
                escaped = True
                continue
            if character in opening:
                stack.append(character)
            elif character in pairs:
                if not stack or stack.pop() != pairs[character]:
                    return False
        return not stack

    @staticmethod
    def _normalize_request_text(value: str) -> str:
        normalized = unicodedata.normalize(
            "NFKD",
            (value or "").replace("đ", "d").replace("Đ", "D"),
        )
        return " ".join(
            normalized.encode("ascii", "ignore").decode("ascii").lower().split()
        )

    @classmethod
    def _request_shape_requirements(cls, question: str) -> list[str]:
        normalized = cls._normalize_request_text(question)
        requirements: list[str] = []
        if re.search(r"\b(bang|table)\b", normalized):
            requirements.append("Include the requested Markdown table, not prose in its place.")
        if all(term in normalized for term in ("fact", "recommendation", "limitation")):
            requirements.append("Use distinct Fact, Recommendation and Limitation sections.")
        if "diagnostic" in normalized:
            requirements.append("State the diagnostic action explicitly.")
        if "confidence" in normalized or "do tin cay" in normalized:
            requirements.append("State recommendation confidence explicitly.")
        if "giong" in normalized and "khac" in normalized:
            requirements.append("Separate supported similarities from differences or explain why comparison is unavailable.")
        if re.search(r"\b(ke hoach|study plan|learning plan|schedule|roadmap|lo trinh)\b", normalized):
            requirements.append(
                "Include the requested plan with its requested duration; if personalization evidence is missing, label the plan provisional and state that limitation."
            )
        if len(question.strip()) >= 240:
            requirements.append("Address every requested sub-part; do not stop after the first supported statement.")
        return requirements

    @classmethod
    def _answer_matches_question_shape(
        cls,
        question: str,
        answer: str,
        *,
        allow_partial: bool,
    ) -> bool:
        query = cls._normalize_request_text(question)
        output = cls._normalize_request_text(answer)
        limitation = bool(
            re.search(
                r"\b(chua xac minh|khong du|chua du|khong the|han che|"
                r"cannot|insufficient|not enough|unavailable)\b",
                output,
            )
        )
        if re.search(r"\b(bang|table)\b", query):
            if not re.search(r"(?m)^\|[^\n]+\|\s*$\n^\|\s*:?-{3,}", answer):
                if not (allow_partial and limitation):
                    return False
        if all(term in query for term in ("fact", "recommendation", "limitation")):
            groups = (
                ("fact", "su that"),
                ("recommendation", "de xuat", "khuyen nghi"),
                ("limitation", "han che", "chua xac minh", "khong the"),
            )
            if not all(any(term in output for term in group) for group in groups):
                return False
        if "diagnostic" in query and not any(
            term in output for term in ("diagnostic", "chan doan")
        ):
            return False
        if ("confidence" in query or "do tin cay" in query) and not any(
            term in output for term in ("confidence", "do tin cay", "do tu tin")
        ):
            return False
        if "giong" in query and "khac" in query:
            if not (("giong" in output and "khac" in output) or limitation):
                return False
        if re.search(r"\b(ke hoach|study plan|learning plan|schedule|roadmap|lo trinh)\b", query):
            has_plan = bool(
                re.search(r"\b(ke hoach|plan|schedule|roadmap|lo trinh|lich on|lich hoc)\b", output)
            )
            requested_duration = re.search(
                r"\b(\d{1,3})\s*(?:phut|minute|minutes|gio|hour|hours|ngay|day|days|tuan|week|weeks)\b",
                query,
            )
            has_requested_duration = (
                requested_duration is None
                or bool(
                    re.search(
                        rf"\b{re.escape(requested_duration.group(1))}\s*(?:phut|minute|minutes|gio|hour|hours|ngay|day|days|tuan|week|weeks)\b",
                        output,
                    )
                )
            )
            if not has_plan or not has_requested_duration:
                return False
        if len(question.strip()) >= 240 and len(answer.strip()) < 300 and not limitation:
            return False
        return True

    def _answer_satisfies_request_shape(
        self,
        answer: str,
        *,
        allow_partial: bool = False,
    ) -> bool:
        return self._answer_matches_question_shape(
            getattr(self, "question", ""),
            answer,
            allow_partial=allow_partial,
        )

    @staticmethod
    def _mixed_verification_needs_revision(
        verification: VerificationResult,
    ) -> bool:
        """Prefer one bounded rewrite over flattening a structured partial answer."""
        if verification.action != VerificationAction.REFUSE:
            return False
        if verification.decision_issues:
            return False
        factual = [
            claim
            for claim in verification.claims
            if claim.claim_type == ClaimKind.FACTUAL
        ]
        return (
            any(
                claim.status.value == "supported" and claim.evidence_ids
                for claim in factual
            )
            and any(claim.status.value == "insufficient" for claim in factual)
            and not any(claim.status.value == "contradicted" for claim in factual)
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
        from app.services.agentic.dispatch import ensure_dispatch_valid
        await ensure_dispatch_valid(self.context, self.session)
        if self.recovery_lease_token is not None:
            await repository.heartbeat_recovery_lease(
                self.context.run_id,
                self.recovery_lease_token,
                lease_seconds=max(120, int(self.budget.timeout_seconds) + 60),
            )
        self._tracker.consume_step()
        step, event = await repository.start_step(self.context.run_id, plan_item)
        token = await repository.acquire_step_lease(
            step.id,
            owner=f"agent:{os.getpid()}:{self.context.run_id}",
            lease_seconds=max(60, int(self.budget.timeout_seconds) + 30),
        )
        self._step_leases[step.id] = token
        return step, event

    async def _complete_step(self, repository: AgentRunRepository, step_id, **kwargs):
        token = self._step_leases.pop(step_id, None)
        if token is not None:
            await repository.heartbeat_step_lease(
                step_id,
                token,
                lease_seconds=max(60, int(self.budget.timeout_seconds) + 30),
            )
        await repository.complete_step(step_id, **kwargs)
        if self.recovery_lease_token is not None:
            await repository.heartbeat_recovery_lease(
                self.context.run_id,
                self.recovery_lease_token,
                lease_seconds=max(120, int(self.budget.timeout_seconds) + 60),
            )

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
            self.context.workflow_variant in {WorkflowVariant.P2, WorkflowVariant.P3}
            and LearningDecisionPolicy().requires_decision(self.question)
            and self.context.source_constraint is None
        )
        evidence_scope = self.context.evidence_scope
        if evidence_scope == "auto":
            evidence_scope = LearningDecisionPolicy().evidence_scope(
                self.question, self.context.document_ids
            )
            self.context.evidence_scope = evidence_scope
        resume_state: dict = {}
        if self.resume:
            persisted_run = await self.session.get(AgentRun, self.context.run_id)
            if persisted_run is None:
                raise LookupError(f"Agent run not found: {self.context.run_id}")
            if persisted_run.variant != WorkflowVariant.P3.value:
                raise ValueError("Only P3 runs support durable resume")
            resume_state = dict(persisted_run.state_json or {})
            dispatch_snapshot = self.context.agent_snapshot.model_dump(mode="json") if self.context.agent_snapshot else None
            if (resume_state.get("execution_context") or {}).get("agent_snapshot") != dispatch_snapshot:
                raise ValueError("Recovery Agent does not match the persisted snapshot")
            if (resume_state.get("execution_context") or {}).get("source_constraint") != self.context.source_constraint:
                raise ValueError("Recovery source constraint does not match the persisted run")
            if self.context.source_constraint and (resume_state.get("execution_context") or {}).get("policy_version") != self.context.policy_version:
                raise ValueError("Recovery source policy version does not match the persisted run")
            typed_plan = TypedExecutionPlan(
                goal=persisted_run.goal,
                workflow_version=persisted_run.workflow_version,
                tasks=[AgentStepPlan.model_validate(item) for item in persisted_run.plan_json],
                max_parallel_tasks=2,
            )
        elif self.context.workflow_variant == WorkflowVariant.P3:
            typed_plan = coordinator.create_typed_plan(
                self._contextual_question(),
                self.context,
                self.budget.max_steps,
                needs_learning_decision=needs_learning_decision,
            )
        else:
            typed_plan = TypedExecutionPlan(
                goal=self._contextual_question(),
                workflow_version=self._provenance().workflow_version,
                tasks=coordinator.create_plan(
                    self._contextual_question(),
                    self.context,
                    self.budget.max_steps,
                    needs_learning_decision=needs_learning_decision,
                ),
                max_parallel_tasks=1,
            )
        validated_plan = PlanValidator(
            build_product_agent_registry(), registry
        ).validate(typed_plan, context=self.context, budget=self.budget)
        plan = validated_plan.plan.tasks
        scheduler = DagScheduler(validated_plan)
        evidence: list[Evidence] = []
        learner_evidence: list[Evidence] = []
        learning_decision: LearningDecision | None = None
        verification: VerificationResult | None = None
        final_answer = ""
        status = "failed"
        run_created = False

        try:
            if self.resume:
                if self.recovery_lease_token is None:
                    raise LeaseConflict("Recovery execution requires a run lease")
                started_event = await repository.resume_run(
                    self.context.run_id,
                    recovery_lease_token=self.recovery_lease_token,
                )
            else:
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

            if self.resume and resume_state.get("checkpoint_phase") == "result_ready":
                self.result = WorkflowResult.model_validate(resume_state["workflow_result"])
                if self.result.status == "completed" and self.result.learning_decision:
                    decision_step = await repository.latest_step(
                        self.context.run_id, "decide_learning_action"
                    )
                    if decision_step is None:
                        raise RuntimeError("Resume checkpoint is missing its learning step")
                    self.result.deferred_events = await repository.record_learning_decision(
                        self.context.run_id,
                        decision_step.id,
                        self.context,
                        self.result.learning_decision,
                        commit=not self.defer_finalization,
                    )
                return

            if not self.resume:
                await repository.merge_checkpoint(
                    self.context.run_id,
                    phase="planned",
                    payload={"top_k": self.top_k},
                )

            acquisition_tasks = scheduler.claim_ready()
            evidence_plan = next(
                (item for item in acquisition_tasks if item.task_type == "retrieve"),
                None,
            )
            if evidence_plan is None:
                raise PlanValidationError("The first DAG level must contain retrieval")
            scheduled_learning_plan = next(
                (
                    item
                    for item in acquisition_tasks
                    if item.task_type == "assess_learner"
                ),
                None,
            )
            evidence_step, event = await self._start(repository, evidence_plan)
            yield event
            collect_started = time.perf_counter()
            contextual_question = self._contextual_question()
            learner_only_request = (
                needs_learning_decision
                and evidence_scope == "learner_only"
            )
            p3_learning_result = None
            learning_branch_error: BaseException | None = None
            decision_step = None
            decision_started = None
            if learner_only_request:
                bundle = EvidenceBundle(
                    query=contextual_question,
                    evidence=[],
                    coverage_score=0.0,
                    retrieval_queries=[],
                    exhausted=False,
                )
                tool_results = []
            else:
                collection_error = None
                if (
                    self.context.workflow_variant == WorkflowVariant.P3
                    and needs_learning_decision
                    and scheduled_learning_plan is not None
                ):
                    decision_step, event = await self._start(
                        repository, scheduled_learning_plan
                    )
                    yield event
                    decision_started = time.perf_counter()

                    async def collect_document_branch():
                        async with self.session_factory() as branch_session:
                            branch_registry = ToolRegistry()
                            register_retrieval_tools(branch_registry, branch_session)
                            branch_agent = MultimodalEvidenceAgent(
                                branch_registry, self._tracker
                            )
                            return await branch_agent.collect(
                                context=self.context,
                                step_key=evidence_step.step_key,
                                query=contextual_question,
                                top_k=self.top_k,
                            )

                    async def decide_learning_branch():
                        async with self.session_factory() as branch_session:
                            branch_registry = ToolRegistry()
                            register_learner_tools(branch_registry, branch_session)
                            branch_agent = LearningDecisionAgent(
                                branch_registry, self._tracker
                            )
                            return await branch_agent.decide(
                                context=self.context,
                                step_key=decision_step.step_key,
                                goal=contextual_question,
                            )

                    document_result, p3_learning_result = await asyncio.gather(
                        collect_document_branch(),
                        decide_learning_branch(),
                        return_exceptions=True,
                    )
                    if isinstance(
                        p3_learning_result,
                        (asyncio.CancelledError, BudgetExceeded),
                    ):
                        raise p3_learning_result
                    if isinstance(p3_learning_result, BaseException):
                        learning_branch_error = p3_learning_result
                        p3_learning_result = None
                        logger.warning(
                            "Learner personalization failed for run %s; continuing with "
                            "document evidence: %s",
                            self.context.run_id,
                            learning_branch_error,
                        )
                    if isinstance(document_result, BaseException):
                        collection_error = document_result
                    else:
                        bundle, tool_results = document_result
                else:
                    try:
                        bundle, tool_results = await evidence_agent.collect(
                            context=self.context,
                            step_key=evidence_step.step_key,
                            query=contextual_question,
                            top_k=self.top_k,
                        )
                    except (asyncio.CancelledError, BudgetExceeded):
                        raise
                    except Exception as exc:
                        collection_error = exc

                if collection_error is not None:
                    if isinstance(collection_error, (asyncio.CancelledError, BudgetExceeded)):
                        raise collection_error
                    if not needs_learning_decision:
                        raise collection_error
                    logger.error(
                        "Document evidence collection failed for learner-state run %s; "
                        "continuing with the scoped learner profile: %s",
                        self.context.run_id,
                        collection_error,
                    )
                    versioned_tool_name, channels, reason = evidence_agent._select_tool(
                        contextual_question
                    )
                    tool_input = {
                        "query": contextual_question,
                        "top_k": self.top_k,
                        "channels": channels,
                        "selection_reason": reason,
                    }
                    tool_result = ToolResult(
                        success=False,
                        error_code="RETRIEVAL_COLLECTION_FAILED",
                        error_message=str(collection_error)[:500],
                        retryable=True,
                    )
                    tool_results = [(
                        versioned_tool_name,
                        tool_result,
                        self._hash(
                            f"{self.context.run_id}:{evidence_step.step_key}:"
                            "retrieval-collection-failed"
                        ),
                        tool_input,
                    )]
                    bundle = EvidenceBundle(
                        query=contextual_question,
                        evidence=[],
                        coverage_score=0.0,
                        retrieval_queries=[contextual_question],
                        exhausted=True,
                    )
            if self.attached_image_data:
                image_result, image_tool_input = await self._analyze_attached_image()
                tool_results.append((
                    "analyze_attached_image:v1",
                    image_result,
                    self._hash(json.dumps({
                        "run_id": str(self.context.run_id),
                        "user_id": str(self.context.user_id),
                        "workspace_id": str(self.context.workspace_id),
                        "step_key": evidence_step.step_key,
                        "tool": "analyze_attached_image:v1",
                        "input": image_tool_input,
                    }, sort_keys=True, separators=(",", ":"))),
                    image_tool_input,
                ))
                evidence = evidence_agent._merge(bundle.evidence, image_result.evidence)[:self.top_k]
            else:
                evidence = bundle.evidence
            evidence, _ = self._canonicalize_evidence(evidence)
            for versioned_tool_name, tool_result, key, tool_input in tool_results:
                tool_name, tool_version = versioned_tool_name.rsplit(":", 1)
                await repository.record_tool_call(
                    run_id=self.context.run_id,
                    step_id=evidence_step.id,
                    tool_name=tool_name,
                    tool_version=tool_version,
                    risk="read_only",
                    idempotency_key=key,
                    tool_input=tool_input,
                    success=tool_result.success,
                    output_summary=f"Returned {len(tool_result.evidence)} evidence items.",
                    latency_ms=tool_result.latency_ms,
                    error_code=tool_result.error_code,
                )
            if not evidence and not needs_learning_decision:
                failed_tool = next(
                    (result for _, result, _, _ in tool_results if not result.success),
                    None,
                )
                if failed_tool is not None:
                    raise BudgetExceeded(failed_tool.error_code or "EVIDENCE_TOOL_FAILED")
            yield await repository.persist_evidence(self.context.run_id, evidence_step.id, evidence)
            collect_ms = round((time.perf_counter() - collect_started) * 1000)
            await self._complete_step(repository,
                evidence_step.id,
                output_summary=f"Collected {len(evidence)} scoped evidence items.",
                confidence=bundle.coverage_score,
            )
            scheduler.complete(evidence_plan.step_key)
            self._trace.append(
                AgentAction(
                    action="collect_evidence",
                    input_summary=(
                        "Deferred evidence collection to the scoped learner profile."
                        if learner_only_request
                        else "Searched selected workspace sources."
                    ),
                    evidence_ids=[item.id for item in evidence],
                    decision=(
                        "continue_learner_profile"
                        if learner_only_request
                        else "continue" if evidence else "refuse"
                    ),
                    latency_ms=collect_ms,
                )
            )

            if needs_learning_decision:
                if p3_learning_result is None and learning_branch_error is None:
                    if scheduled_learning_plan is None:
                        learning_level = scheduler.claim_ready()
                        scheduled_learning_plan = next(
                            (
                                item
                                for item in learning_level
                                if item.task_type == "assess_learner"
                            ),
                            None,
                        )
                    if scheduled_learning_plan is None:
                        raise PlanValidationError(
                            "Learner decision requested but no assess_learner task is ready"
                        )
                    decision_step, event = await self._start(
                        repository, scheduled_learning_plan
                    )
                    yield event
                    decision_started = time.perf_counter()
                    try:
                        p3_learning_result = await learning_agent.decide(
                            context=self.context,
                            step_key=decision_step.step_key,
                            goal=self._contextual_question(),
                        )
                    except (asyncio.CancelledError, BudgetExceeded):
                        raise
                    except Exception as exc:
                        if not evidence:
                            raise
                        learning_branch_error = exc
                        logger.warning(
                            "Learner personalization failed for run %s; continuing with "
                            "document evidence: %s",
                            self.context.run_id,
                            exc,
                        )

                if learning_branch_error is not None:
                    raw_error_code = str(learning_branch_error).strip().upper()
                    error_code = (
                        raw_error_code
                        if re.fullmatch(r"[A-Z0-9_]{1,100}", raw_error_code)
                        else "LEARNER_PERSONALIZATION_FAILED"
                    )
                    if decision_step is None or scheduled_learning_plan is None:
                        raise PlanValidationError(
                            "Learner branch failed without a scheduled step"
                        )
                    await self._complete_step(
                        repository,
                        decision_step.id,
                        output_summary=(
                            "Learner personalization was unavailable; continued with "
                            "scoped document evidence."
                        ),
                        error_code=error_code,
                    )
                    scheduler.complete(scheduled_learning_plan.step_key)
                    self._trace.append(
                        AgentAction(
                            action="decide_learning_action",
                            input_summary="Learner profile was unavailable for this run.",
                            evidence_ids=[],
                            decision="degraded_document_only",
                            latency_ms=round(
                                (time.perf_counter() - (decision_started or collect_started))
                                * 1000
                            ),
                        )
                    )

                if p3_learning_result is not None:
                    learning_decision, learner_profile, learner_calls, learner_evidence = (
                        p3_learning_result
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
                    evidence = self._retain_primary_learning_evidence(
                        evidence_agent._merge(evidence, learner_evidence),
                        learning_decision,
                        self.top_k,
                    )
                    evidence, evidence_id_remap = self._canonicalize_evidence(evidence)
                    learning_decision = self._remap_learning_decision(
                        learning_decision,
                        evidence_id_remap,
                    )
                    yield await repository.persist_evidence(
                        self.context.run_id, decision_step.id, evidence
                    )
                    await self._complete_step(repository,
                        decision_step.id,
                        output_summary=(
                            f"Ranked a learning action from {len(learner_profile.signals)} scoped signals."
                        ),
                        confidence=learning_decision.confidence,
                    )
                    scheduler.complete(scheduled_learning_plan.step_key)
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

            if self.context.workflow_variant == WorkflowVariant.P3:
                await repository.merge_checkpoint(
                    self.context.run_id,
                    phase="acquisition_ready",
                    payload={
                        "evidence": [
                            item.model_dump(mode="json") for item in evidence
                        ],
                        "learning_decision": (
                            learning_decision.model_dump(mode="json")
                            if learning_decision
                            else None
                        ),
                        "decision_step_id": (
                            str(decision_step.id) if decision_step else None
                        ),
                    },
                )

            if not evidence:
                final_answer = self._refusal(self.question)
                status = "refused"
            else:
                draft_level = scheduler.claim_ready()
                draft_plan = next(
                    (item for item in draft_level if item.task_type == "synthesize"),
                    None,
                )
                if draft_plan is None:
                    raise PlanValidationError("No synthesize task is ready")
                draft_step, event = await self._start(repository, draft_plan)
                yield event
                draft_started = time.perf_counter()
                draft, provider, model_used, input_tokens, output_tokens = await self._draft(
                    evidence,
                    learning_decision=learning_decision,
                    personalization_unavailable=(
                        needs_learning_decision and learning_decision is None
                    ),
                )
                draft_ms = round((time.perf_counter() - draft_started) * 1000)
                await self._complete_step(repository,
                    draft_step.id,
                    output_summary="Drafted an evidence-grounded answer; draft retained internally until verification.",
                    provider_used=provider,
                    model_used=model_used,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                )
                scheduler.complete(draft_plan.step_key)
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
                if self.context.workflow_variant == WorkflowVariant.P3:
                    await repository.merge_checkpoint(
                        self.context.run_id,
                        phase="draft_ready",
                        payload={
                            "draft": draft,
                            "draft_provider": provider,
                            "draft_model": model_used,
                        },
                    )

                if self.context.workflow_variant == WorkflowVariant.P0:
                    if self._citation_contract_ok(draft, evidence):
                        final_answer, status = draft, "completed"
                    else:
                        final_answer, status = self._refusal(self.question), "refused"
                else:
                    verify_level = scheduler.claim_ready()
                    verify_plan = next(
                        (item for item in verify_level if item.task_type == "verify"),
                        None,
                    )
                    if verify_plan is None:
                        raise PlanValidationError("No verification task is ready")
                    verify_step, event = await self._start(repository, verify_plan)
                    yield event
                    verify_started = time.perf_counter()
                    verification, critic_provider, critic_model = await critic.verify(
                        question=self._contextual_question(),
                        draft=draft,
                        evidence=evidence,
                        context=self.context,
                        learning_decision=learning_decision,
                        visual_parts=await self._retrieved_visual_parts(evidence),
                    )
                    if critic_provider and critic_model:
                        self._models_used.update({
                            "critic_provider": critic_provider,
                            "critic_model": critic_model,
                        })
                    yield await repository.record_verification(self.context.run_id, verify_step.id, verification)
                    verify_ms = round((time.perf_counter() - verify_started) * 1000)
                    await self._complete_step(repository,
                        verify_step.id,
                        output_summary=verification.summary or f"Critic selected {verification.action.value}.",
                        confidence=verification.confidence,
                        provider_used=critic_provider,
                        model_used=critic_model,
                        input_tokens=critic.last_input_tokens,
                        output_tokens=critic.last_output_tokens,
                    )
                    scheduler.complete(verify_plan.step_key)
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
                    if self.context.workflow_variant == WorkflowVariant.P3:
                        await repository.merge_checkpoint(
                            self.context.run_id,
                            phase="verification_ready",
                            payload={
                                "draft": draft,
                                "verification": verification.model_dump(mode="json")
                            },
                        )

                    last_safe_state: tuple[
                        str, list[Evidence], VerificationResult
                    ] | None = None
                    if self._verified_answer_candidate(
                        draft=draft,
                        evidence=evidence,
                        verification=verification,
                    ):
                        last_safe_state = (draft, list(evidence), verification)

                    while True:
                        needs_revision = self._mixed_verification_needs_revision(verification) or (
                            not verification.decision_issues
                            and not self._verified_answer_candidate(
                                draft=draft, evidence=evidence, verification=verification
                            )
                            and (
                                (
                                    verification.action == VerificationAction.ACCEPT
                                    and any(
                                        claim.claim_type == ClaimKind.FACTUAL
                                        and claim.status == VerificationStatus.SUPPORTED
                                        and claim.evidence_ids
                                        for claim in verification.claims
                                    )
                                )
                                or (
                                    verification.action == VerificationAction.REFUSE
                                    and verification.claims
                                    and all(
                                        claim.claim_type == ClaimKind.LIMITATION
                                        for claim in verification.claims
                                    )
                                )
                            )
                            and not any(
                                claim.status == VerificationStatus.CONTRADICTED
                                for claim in verification.claims
                            )
                        )
                        if verification.action not in {
                            VerificationAction.RETRIEVE_MORE,
                            VerificationAction.REVISE,
                        } and not needs_revision:
                            break
                        if needs_revision and self._tracker.usage.replans >= 1:
                            break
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
                        if (
                            verification.action == VerificationAction.RETRIEVE_MORE
                            and self._tracker.usage.tool_calls
                            >= self.budget.max_tool_calls
                        ):
                            verification = verification.model_copy(
                                update={
                                    "action": VerificationAction.REFUSE,
                                    "summary": (
                                        "Tool-call budget exhausted before all claims "
                                        "were supported."
                                    ),
                                    "follow_up_queries": [],
                                    "revised_answer": None,
                                }
                            )
                            break
                        revision_path = (
                            verification.action == VerificationAction.REVISE
                            or needs_revision
                        )
                        required_steps = 2 if revision_path else 3
                        if self._tracker.usage.steps + required_steps > self.budget.max_steps:
                            verification = verification.model_copy(
                                update={
                                    "action": VerificationAction.REFUSE,
                                    "summary": (
                                        "Step budget exhausted; release only the latest "
                                        "evidence-verified partial answer."
                                    ),
                                    "follow_up_queries": [],
                                    "revised_answer": None,
                                }
                            )
                            break
                        self._tracker.consume_replan()
                        next_sequence = max(item.sequence for item in plan) + 1 + (
                            (self._tracker.usage.replans - 1) * 3
                        )

                        if revision_path:
                            added = coordinator.replan_for_revision(next_sequence)
                            yield await repository.record_replan(
                                self.context.run_id,
                                replan_count=self._tracker.usage.replans,
                                added_steps=added,
                            )
                            revise_step, event = await self._start(repository, added[0])
                            yield event
                            if verification.revised_answer and self._revision_preserves_structure(
                                draft, verification.revised_answer, self.question
                            ):
                                draft = verification.revised_answer
                                revision_provider = None
                                revision_model = None
                                revision_input_tokens = 0
                                revision_output_tokens = 0
                            else:
                                unsupported = [
                                    claim.claim_text[:240]
                                    for claim in verification.claims
                                    if claim.claim_type == ClaimKind.FACTUAL
                                    and claim.status.value == "insufficient"
                                ][:5]
                                revision_note = (
                                    "Rewrite the complete answer in the format requested by the user. "
                                    "Remove the unsupported factual claims listed below or explicitly "
                                    "label the missing information as a limitation. Preserve valid "
                                    "Markdown tables and all supported inline citations. Complete any "
                                    "truncated sections using only the supplied evidence. Address each "
                                    "supported sub-part rather than replacing it with a generic refusal. "
                                    "Do not add unsupported facts. Unsupported claims:\n- "
                                    + "\n- ".join(unsupported)
                                )
                                try:
                                    (
                                        draft,
                                        revision_provider,
                                        revision_model,
                                        revision_input_tokens,
                                        revision_output_tokens,
                                    ) = await self._draft(
                                        evidence,
                                        learning_decision=learning_decision,
                                        personalization_unavailable=(
                                            needs_learning_decision
                                            and learning_decision is None
                                        ),
                                        revision_note=revision_note,
                                    )
                                except BudgetExceeded as exc:
                                    await self._complete_step(
                                        repository,
                                        revise_step.id,
                                        output_summary=(
                                            "Revision stopped at the global budget; "
                                            "the latest verified state will be used."
                                        ),
                                        error_code=exc.code,
                                    )
                                    if last_safe_state:
                                        draft, evidence, verification = last_safe_state
                                    else:
                                        verification = verification.model_copy(
                                            update={
                                                "action": VerificationAction.REFUSE,
                                                "summary": (
                                                    "Revision budget exhausted; release only "
                                                    "the supported partial answer."
                                                ),
                                                "follow_up_queries": [],
                                                "revised_answer": None,
                                            }
                                        )
                                    break
                            await self._complete_step(repository,
                                revise_step.id,
                                output_summary="Applied the Critic's bounded revision for re-verification.",
                                provider_used=revision_provider,
                                model_used=revision_model,
                                input_tokens=revision_input_tokens,
                                output_tokens=revision_output_tokens,
                            )

                            verify_step, event = await self._start(repository, added[1])
                            yield event
                            prior_verification = verification
                            try:
                                verification, critic_provider, critic_model = await critic.verify(
                                    question=self._contextual_question(),
                                    draft=draft,
                                    evidence=evidence,
                                    context=self.context,
                                    learning_decision=learning_decision,
                                    visual_parts=await self._retrieved_visual_parts(evidence),
                                )
                            except BudgetExceeded as exc:
                                await self._complete_step(
                                    repository,
                                    verify_step.id,
                                    output_summary=(
                                        "Re-verification stopped at the global budget; "
                                        "the latest verified state will be used."
                                    ),
                                    error_code=exc.code,
                                )
                                if last_safe_state:
                                    draft, evidence, verification = last_safe_state
                                else:
                                    verification = prior_verification.model_copy(
                                        update={
                                            "action": VerificationAction.REFUSE,
                                            "summary": (
                                                "Verification budget exhausted; release only "
                                                "the supported partial answer."
                                            ),
                                            "follow_up_queries": [],
                                            "revised_answer": None,
                                        }
                                    )
                                break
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
                            await self._complete_step(repository,
                                verify_step.id,
                                output_summary=verification.summary
                                or f"Critic selected {verification.action.value}.",
                                confidence=verification.confidence,
                                provider_used=critic_provider,
                                model_used=critic_model,
                                input_tokens=critic.last_input_tokens,
                                output_tokens=critic.last_output_tokens,
                            )
                            if self._verification_unavailable(verification) and last_safe_state:
                                draft, evidence, verification = last_safe_state
                                if self.context.workflow_variant == WorkflowVariant.P3:
                                    await repository.merge_checkpoint(
                                        self.context.run_id,
                                        phase="verification_ready",
                                        payload={
                                            "draft": draft,
                                            "verification": verification.model_dump(mode="json"),
                                            "fallback_reason": "critic_unavailable_after_verified_result",
                                        },
                                    )
                                break
                            if self._verified_answer_candidate(
                                draft=draft,
                                evidence=evidence,
                                verification=verification,
                            ):
                                last_safe_state = (draft, list(evidence), verification)
                            if self.context.workflow_variant == WorkflowVariant.P3:
                                await repository.merge_checkpoint(
                                    self.context.run_id,
                                    phase="verification_ready",
                                    payload={
                                        "draft": draft,
                                        "verification": verification.model_dump(mode="json"),
                                    },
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
                        prior_evidence_fingerprint = self._evidence_fingerprint(evidence)
                        bundle, extra_results = await evidence_agent.collect(
                            context=self.context,
                            step_key=extra_step.step_key,
                            query=retrieval_query,
                            top_k=self.top_k,
                            existing=evidence,
                        )
                        evidence = self._retain_primary_learning_evidence(
                            evidence_agent._merge(bundle.evidence, learner_evidence),
                            learning_decision,
                            self.top_k,
                        )
                        evidence, _ = self._canonicalize_evidence(evidence)
                        for versioned_tool_name, tool_result, key, tool_input in extra_results:
                            tool_name, tool_version = versioned_tool_name.rsplit(":", 1)
                            await repository.record_tool_call(
                                run_id=self.context.run_id,
                                step_id=extra_step.id,
                                tool_name=tool_name,
                                tool_version=tool_version,
                                risk="read_only",
                                idempotency_key=key,
                                tool_input=tool_input,
                                success=tool_result.success,
                                output_summary=f"Returned {len(tool_result.evidence)} additional evidence items.",
                                latency_ms=tool_result.latency_ms,
                                error_code=tool_result.error_code,
                            )
                        yield await repository.persist_evidence(self.context.run_id, extra_step.id, evidence)
                        unchanged = self._evidence_fingerprint(evidence) == prior_evidence_fingerprint
                        await self._complete_step(repository,
                            extra_step.id,
                            output_summary=(
                                "Evidence unchanged after follow-up retrieval; no new model cycle."
                                if unchanged else f"Expanded evidence bundle to {len(evidence)} items."
                            ),
                            confidence=bundle.coverage_score,
                        )
                        if unchanged:
                            verification = verification.model_copy(update={
                                "action": VerificationAction.REFUSE,
                                "summary": "Follow-up retrieval returned unchanged evidence; release only verified findings.",
                                "follow_up_queries": [],
                                "revised_answer": None,
                            })
                            break

                        revise_step, event = await self._start(repository, added[1])
                        yield event
                        try:
                            draft, provider, model_used, input_tokens, output_tokens = await self._draft(
                                evidence,
                                learning_decision=learning_decision,
                                personalization_unavailable=(
                                    needs_learning_decision and learning_decision is None
                                ),
                                revision_note=verification.summary or "Address unsupported claims and cite every factual claim.",
                            )
                        except BudgetExceeded as exc:
                            await self._complete_step(
                                repository,
                                revise_step.id,
                                output_summary=(
                                    "Retrieval revision stopped at the global budget; "
                                    "the latest verified state will be used."
                                ),
                                error_code=exc.code,
                            )
                            if last_safe_state:
                                draft, evidence, verification = last_safe_state
                            else:
                                verification = verification.model_copy(
                                    update={
                                        "action": VerificationAction.REFUSE,
                                        "summary": (
                                            "Revision budget exhausted; release only the "
                                            "supported partial answer."
                                        ),
                                        "follow_up_queries": [],
                                        "revised_answer": None,
                                    }
                                )
                            break
                        await self._complete_step(repository,
                            revise_step.id,
                            output_summary="Revised the draft against expanded evidence.",
                            provider_used=provider,
                            model_used=model_used,
                            input_tokens=input_tokens,
                            output_tokens=output_tokens,
                        )

                        verify_step, event = await self._start(repository, added[2])
                        yield event
                        prior_verification = verification
                        try:
                            verification, critic_provider, critic_model = await critic.verify(
                                question=self._contextual_question(),
                                draft=draft,
                                evidence=evidence,
                                context=self.context,
                                learning_decision=learning_decision,
                                visual_parts=await self._retrieved_visual_parts(evidence),
                            )
                        except BudgetExceeded as exc:
                            await self._complete_step(
                                repository,
                                verify_step.id,
                                output_summary=(
                                    "Re-verification stopped at the global budget; "
                                    "the latest verified state will be used."
                                ),
                                error_code=exc.code,
                            )
                            if last_safe_state:
                                draft, evidence, verification = last_safe_state
                            else:
                                verification = prior_verification.model_copy(
                                    update={
                                        "action": VerificationAction.REFUSE,
                                        "summary": (
                                            "Verification budget exhausted; release only "
                                            "the supported partial answer."
                                        ),
                                        "follow_up_queries": [],
                                        "revised_answer": None,
                                    }
                                )
                            break
                        if critic_provider and critic_model:
                            self._models_used.update({
                                "critic_provider": critic_provider,
                                "critic_model": critic_model,
                            })
                        yield await repository.record_verification(self.context.run_id, verify_step.id, verification)
                        await self._complete_step(repository,
                            verify_step.id,
                            output_summary=verification.summary or f"Critic selected {verification.action.value}.",
                            confidence=verification.confidence,
                            provider_used=critic_provider,
                            model_used=critic_model,
                            input_tokens=critic.last_input_tokens,
                            output_tokens=critic.last_output_tokens,
                        )
                        if self._verification_unavailable(verification) and last_safe_state:
                            draft, evidence, verification = last_safe_state
                            if self.context.workflow_variant == WorkflowVariant.P3:
                                await repository.merge_checkpoint(
                                    self.context.run_id,
                                    phase="verification_ready",
                                    payload={
                                        "draft": draft,
                                        "verification": verification.model_dump(mode="json"),
                                        "fallback_reason": "critic_unavailable_after_verified_result",
                                    },
                                )
                            break
                        if self._verified_answer_candidate(
                            draft=draft,
                            evidence=evidence,
                            verification=verification,
                        ):
                            last_safe_state = (draft, list(evidence), verification)
                        if self.context.workflow_variant == WorkflowVariant.P3:
                            await repository.merge_checkpoint(
                                self.context.run_id,
                                phase="verification_ready",
                                payload={
                                    "draft": draft,
                                    "verification": verification.model_dump(mode="json"),
                                },
                            )

                    # A rewrite containing only limitations does not revoke
                    # earlier verified facts. Never fall back over a contradiction
                    # or a learning-decision policy failure.
                    if (
                        last_safe_state
                        and verification.claims
                        and not verification.decision_issues
                        and all(
                            claim.claim_type == ClaimKind.LIMITATION
                            and claim.status != VerificationStatus.CONTRADICTED
                            for claim in verification.claims
                        )
                        and not self._verified_answer_candidate(
                            draft=draft, evidence=evidence, verification=verification
                        )
                    ):
                        draft, evidence, verification = last_safe_state
                        learning_decision = None
                        if self.context.workflow_variant == WorkflowVariant.P3:
                            await repository.merge_checkpoint(
                                self.context.run_id,
                                phase="verification_ready",
                                payload={
                                    "draft": draft,
                                    "verification": verification.model_dump(mode="json"),
                                    "fallback_reason": "limitation_only_revision_after_verified_result",
                                },
                            )

                    if (
                        verification.action == VerificationAction.ACCEPT
                        and self._claim_citation_contract_ok(draft, evidence, verification)
                    ):
                        final_answer, status = draft, "completed"
                    else:
                        repaired_answer = (
                            self._repair_verified_citations(draft, evidence, verification)
                            if verification.action == VerificationAction.ACCEPT
                            else None
                        )
                        if repaired_answer and self._claim_citation_contract_ok(
                            repaired_answer, evidence, verification
                        ):
                            final_answer, status = repaired_answer, "completed"
                        else:
                            partial_answer = self._build_verified_table_partial(
                                draft=draft,
                                question=self.question,
                                evidence=evidence,
                                verification=verification,
                            ) or (self._build_verified_partial_answer(
                                question=self.question,
                                evidence=evidence,
                                verification=verification,
                                include_procedural=False,
                            ) if self._answer_structure_complete(draft) else None)
                            if partial_answer and self._verified_partial_contract_ok(
                                partial_answer, evidence, verification
                            ):
                                final_answer, status = partial_answer, "completed"
                                verified_recommendation = any(
                                    claim.claim_type == ClaimKind.RECOMMENDATION
                                    and claim.status == VerificationStatus.SUPPORTED
                                    and bool(
                                        set(claim.evidence_ids).intersection(
                                            learning_decision.primary_action.evidence_ids
                                        )
                                    )
                                    for claim in verification.claims
                                ) if learning_decision is not None else False
                                if learning_decision is not None and (
                                    verification.decision_status
                                    != VerificationStatus.SUPPORTED
                                    or bool(verification.decision_issues)
                                    or not learning_decision.primary_action.evidence_ids
                                    or learning_decision.profile_confidence <= 0.0
                                    or not verified_recommendation
                                ):
                                    learning_decision = None
                            else:
                                final_answer, status = self._refusal(self.question), "refused"

                    # A verified partial answer may still be useful, but a Critic
                    # refusal must never publish a durable personalized action.
                    if verification.action == VerificationAction.REFUSE:
                        learning_decision = None

            final_answer = self._deduplicate_adjacent_citation_markers(final_answer)
            self.result = WorkflowResult(
                run_id=self.context.run_id,
                route="multi_agent",
                variant=self.context.workflow_variant,
                status=status,
                answer=final_answer,
                evidence=evidence,
                verification=verification,
                learning_decision=learning_decision if status == "completed" else None,
                trace=self._trace,
                provider=self._provider,
                model=self._model,
                prompt_tokens=self._tracker.usage.input_tokens,
                completion_tokens=self._tracker.usage.output_tokens,
                usage=dict(self._tracker.usage.__dict__),
                models_used=dict(self._models_used),
                deferred_events=[],
                latency_ms=round((time.perf_counter() - self._started) * 1000),
            )
            if self.context.workflow_variant == WorkflowVariant.P3:
                await repository.merge_checkpoint(
                    self.context.run_id,
                    phase="result_ready",
                    payload={
                        "workflow_result": self.result.model_dump(
                            mode="json", exclude={"deferred_events"}
                        )
                    },
                )

            if status == "completed" and learning_decision is not None:
                decision_events = await repository.record_learning_decision(
                    self.context.run_id,
                    decision_step.id,
                    self.context,
                    learning_decision,
                    commit=not self.defer_finalization,
                )
                if self.defer_finalization:
                    self.result.deferred_events.extend(decision_events)
                else:
                    for decision_event in decision_events:
                        yield decision_event
            if not self.defer_finalization:
                yield await repository.complete_run(
                    self.context.run_id,
                    status=status,
                    answer_summary=final_answer,
                    evidence_count=len(evidence),
                    usage=self._tracker.usage.__dict__,
                    models_used=self._models_used,
                )
        except (asyncio.CancelledError, GeneratorExit):
            if run_created:
                with anyio.CancelScope(shield=True):
                    await self._terminalize_run(
                        cancelled=True,
                        error_code="CLIENT_CANCELLED",
                    )
            raise
        except BudgetExceeded as exc:
            if not run_created:
                await self.session.rollback()
                raise
            # Failure has no response payload to publish atomically. Persist the
            # terminal run in the independent cleanup session even when success
            # finalization is deferred to Chat/Edit.
            event = await self._terminalize_run(cancelled=False, error_code=exc.code)
            self.result = WorkflowResult(
                run_id=self.context.run_id,
                route="multi_agent",
                variant=self.context.workflow_variant,
                status="failed",
                answer=self._refusal(self.question),
                evidence=evidence,
                verification=verification,
                learning_decision=None,
                trace=self._trace,
                usage=dict(self._tracker.usage.__dict__),
                models_used=dict(self._models_used),
                error_code=exc.code,
                latency_ms=round((time.perf_counter() - self._started) * 1000),
            )
            yield event
        except Exception as exc:
            if not run_created:
                await self.session.rollback()
                raise
            logger.exception(
                "Agentic workflow failed run_id=%s trace_id=%s",
                self.context.run_id,
                self.trace_id,
            )
            error_code = f"AGENT_RUNTIME_{type(exc).__name__.upper()}"[:100]
            event = await self._terminalize_run(cancelled=False, error_code=error_code)
            runtime_answer = (
                "Mình gặp lỗi khi xử lý yêu cầu này nên chưa thể đưa ra kết luận đáng tin cậy. "
                "Bạn có thể thử lại; nếu lỗi tiếp diễn, mã quy trình sẽ giúp hệ thống kiểm tra chi tiết."
                if bool(re.search(r"[ăâđêôơưà-ỹ]|\b(tôi|hãy|và|không)\b", self.question.lower()))
                else "I could not complete this request because the workflow encountered an internal error. "
                "Please retry; the run identifier can be used to diagnose repeated failures."
            )
            self.result = WorkflowResult(
                run_id=self.context.run_id,
                route="multi_agent",
                variant=self.context.workflow_variant,
                status="failed",
                answer=runtime_answer,
                evidence=evidence,
                verification=verification,
                learning_decision=None,
                trace=self._trace,
                usage=dict(self._tracker.usage.__dict__),
                models_used=dict(self._models_used),
                error_code=error_code,
                latency_ms=round((time.perf_counter() - self._started) * 1000),
            )
            yield event
