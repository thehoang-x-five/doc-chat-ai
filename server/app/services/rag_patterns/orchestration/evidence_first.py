"""Evidence-first planning and lightweight execution for Multi-RAG patterns."""

from __future__ import annotations

import logging
import re
import time
from dataclasses import replace
from typing import Any

from app.services.rag_patterns.contracts import (
    EvidenceBundle,
    EvidenceChunk,
    PatternResult,
    RAGExecutionPlan,
)
from app.services.rag_patterns.orchestration.analyzer import ExecutionStrategy, QueryAnalyzer
from app.services.rag_patterns.orchestration.orchestrator import PatternOrchestrator
from app.services.rag_patterns.orchestration.router import SmartRouter

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[\wÀ-ỹ]+", re.UNICODE)
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+|\n+")
_STOPWORDS = {
    "và", "là", "của", "có", "cho", "với", "trong", "một", "những", "được",
    "the", "a", "an", "and", "or", "of", "to", "in", "is", "are", "for",
}


def _tokens(text: str) -> set[str]:
    return {
        token.lower()
        for token in _TOKEN_RE.findall(text or "")
        if len(token) > 1 and token.lower() not in _STOPWORDS
    }


class EvidencePatternProcessor:
    """Normalize all nine patterns to evidence transformations without LLM calls."""

    def __init__(self, pattern_name: str):
        self.pattern_name = pattern_name

    async def process_query(self, _input: Any, **kwargs: Any) -> PatternResult:
        bundle: EvidenceBundle = kwargs["evidence_bundle"]
        plan: RAGExecutionPlan = kwargs["plan"]
        query_tokens = _tokens(plan.query)

        if self.pattern_name == "corag":
            ranked = sorted(
                bundle.chunks,
                key=lambda chunk: chunk.score / max(1.0, len(chunk.content.split()) ** 0.2),
                reverse=True,
            )
            selected: list[str] = []
            used_tokens = 0
            for chunk in ranked:
                token_count = max(1, len(chunk.content.split()))
                if selected and used_tokens + token_count > plan.context_token_budget:
                    continue
                selected.append(chunk.chunk_id)
                used_tokens += token_count
                if used_tokens >= plan.context_token_budget:
                    break
            return PatternResult(
                pattern_name=self.pattern_name,
                selected_chunk_ids=tuple(selected),
                confidence=0.9 if selected else 0.4,
                metadata={"token_budget": plan.context_token_budget, "selected_tokens": used_tokens},
            )

        if self.pattern_name == "semantic_highlight":
            overrides: dict[str, str] = {}
            preserved_native = 0
            for chunk in bundle.chunks:
                modalities = {str(chunk.metadata.get("modality") or "").lower()}
                modalities.update(str(item.get("modality") or "").lower()
                    for item in chunk.metadata.get("provenance", []) if isinstance(item, dict))
                if (modalities.intersection({"image", "table", "visual"})
                        or "```" in chunk.content
                        or re.search(r"(?m)^\s*\|.+\|\s*$", chunk.content)):
                    # Sentence ranking cannot preserve table rows or visual state labels.
                    preserved_native += 1
                    continue
                sentences = [part.strip() for part in _SENTENCE_RE.split(chunk.content) if part.strip()]
                if len(sentences) <= 3:
                    continue
                ranked_sentences = sorted(
                    enumerate(sentences),
                    key=lambda item: (
                        len(query_tokens.intersection(_tokens(item[1]))) / max(1, len(query_tokens)),
                        -item[0],
                    ),
                    reverse=True,
                )
                keep_indexes = sorted(index for index, _text in ranked_sentences[: min(5, len(sentences))])
                compressed = " ".join(sentences[index] for index in keep_indexes)
                if compressed and len(compressed) < len(chunk.content) * 0.92:
                    overrides[chunk.chunk_id] = compressed
            return PatternResult(
                pattern_name=self.pattern_name,
                content_overrides=overrides,
                confidence=0.85,
                metadata={"compressed_chunks": len(overrides), "preserved_structured_chunks": preserved_native},
            )

        if self.pattern_name == "corrective_rag":
            needs_retry = not bundle.chunks or bundle.top_score < 0.3
            return PatternResult(
                pattern_name=self.pattern_name,
                confidence=min(1.0, max(0.0, bundle.top_score)),
                needs_second_retrieval=needs_retry,
                warnings=("weak_evidence",) if needs_retry else (),
                metadata={"top_evidence_score": round(bundle.top_score, 4)},
            )

        if self.pattern_name == "self_rag":
            return PatternResult(
                pattern_name=self.pattern_name,
                verification_required=True,
                confidence=0.9,
                metadata={"deferred_to_post_generation_quality": True},
            )

        if self.pattern_name == "code_rag":
            code_markers = ("```", "def ", "class ", "function ", "import ", "const ", "public ")
            code_chunks = [
                chunk for chunk in bundle.chunks
                if any(marker in chunk.content.lower() for marker in code_markers)
                or query_tokens.intersection(_tokens(chunk.content))
            ]
            selected = sorted(code_chunks, key=lambda chunk: chunk.score, reverse=True)[:8]
            return PatternResult(
                pattern_name=self.pattern_name,
                selected_chunk_ids=tuple(chunk.chunk_id for chunk in selected),
                confidence=0.85 if selected else 0.5,
                metadata={"code_chunks": len(selected)},
            )

        if self.pattern_name == "coral":
            return PatternResult(
                pattern_name=self.pattern_name,
                confidence=0.85,
                metadata={"conversation_reference_resolved_by_context": True},
            )

        if self.pattern_name == "reveal":
            return PatternResult(
                pattern_name=self.pattern_name,
                confidence=0.8,
                metadata={"multimodal_evidence_count": len(bundle.chunks)},
            )

        if self.pattern_name == "speculative_rag":
            return PatternResult(
                pattern_name=self.pattern_name,
                confidence=0.75,
                metadata={"final_generation_hint": "latency_optimized"},
            )

        # Adaptive RAG is the default planner. Retrieval has already happened,
        # so it records the chosen depth instead of calling retrieval or an LLM.
        return PatternResult(
            pattern_name="adaptive_rag",
            confidence=plan.router_confidence,
            metadata={
                "retrieval_depth": "deep" if plan.complexity in {"complex", "very_complex"} else "standard",
                "evidence_count": len(bundle.chunks),
            },
        )


class EvidenceFirstRAGOrchestrator:
    """Plan before retrieval and execute selected patterns over shared evidence."""

    def __init__(self):
        self.analyzer = QueryAnalyzer()
        self.router = SmartRouter()

    def build_plan(self, query: str, context: dict[str, Any] | None = None) -> RAGExecutionPlan:
        analysis = self.analyzer.analyze_with_routing(query, context or {})
        routing = self.router.route(analysis)
        patterns = list(routing.selected_patterns or ["adaptive_rag"])
        if routing.confidence < self.router.config.confidence_threshold:
            patterns = [self.router.config.fallback_pattern]

        patterns = list(dict.fromkeys(patterns))[: self.router.config.max_patterns]
        primary = patterns[0]
        verification = next(
            (name for name in patterns[1:] if name in {"corrective_rag", "self_rag"}),
            None,
        )
        chars = analysis.characteristics
        return RAGExecutionPlan(
            query=query,
            selected_patterns=tuple(patterns),
            primary_pattern=primary,
            verification_pattern=verification,
            strategy=getattr(routing.execution_strategy, "value", str(routing.execution_strategy)),
            complexity=chars.complexity.value,
            domain=chars.domain.value,
            router_confidence=routing.confidence,
            routing_reason=routing.reasoning,
            needs_query_rewrite=len(query.split()) > 5 and chars.complexity.value != "simple",
            needs_graph=chars.domain.value not in {"code"},
            needs_rerank=True,
            context_token_budget=5000 if chars.complexity.value in {"complex", "very_complex"} else 3500,
            sla_budget_ms=analysis.sla_budget_ms,
        )

    async def execute(
        self,
        plan: RAGExecutionPlan,
        bundle: EvidenceBundle,
        context: dict[str, Any] | None = None,
    ) -> tuple[EvidenceBundle, dict[str, Any]]:
        started = time.perf_counter()
        services = {
            pattern_name: EvidencePatternProcessor(pattern_name)
            for pattern_name in plan.selected_patterns
        }
        strategy = ExecutionStrategy(plan.strategy)
        result = await PatternOrchestrator().orchestrate(
            query=plan.query,
            pattern_services=services,
            strategy=strategy,
            patterns=list(plan.selected_patterns),
            context=context or {},
            evidence_bundle=bundle,
            plan=plan,
        )

        pattern_results = [
            execution.result
            for execution in result.executions
            if execution.success and isinstance(execution.result, PatternResult)
        ]
        selected_ids: tuple[str, ...] = ()
        overrides: dict[str, str] = {}
        for pattern_result in pattern_results:
            if pattern_result.selected_chunk_ids:
                selected_ids = pattern_result.selected_chunk_ids
            overrides.update(pattern_result.content_overrides)

        chunks: list[EvidenceChunk] = []
        selected_set = set(selected_ids)
        for chunk in bundle.chunks:
            if selected_set and chunk.chunk_id not in selected_set:
                continue
            replacement = overrides.get(chunk.chunk_id)
            chunks.append(replace(chunk, content=replacement) if replacement else chunk)

        if bundle.chunks and not chunks:
            chunks = list(bundle.chunks)

        updated_bundle = bundle.with_chunks(chunks)
        metadata = {
            "mode": "evidence_first",
            "mandatory": True,
            "success": result.success,
            "patterns": result.patterns_executed,
            "strategy": result.strategy.value,
            "latency_ms": round((time.perf_counter() - started) * 1000),
            "retrieval_count": bundle.retrieval_count,
            "input_evidence_count": len(bundle.chunks),
            "output_evidence_count": len(updated_bundle.chunks),
            "internal_llm_calls": 0,
            "pattern_results": [item.to_metadata() for item in pattern_results],
            "plan": plan.to_metadata(),
        }
        return updated_bundle, metadata


__all__ = ["EvidenceFirstRAGOrchestrator", "EvidencePatternProcessor"]
