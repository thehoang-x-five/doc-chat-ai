"""Multimodal evidence collection with bounded retrieval decisions."""

from __future__ import annotations

import re

from app.services.agentic.budget import BudgetTracker
from app.services.agentic.contracts import Evidence, EvidenceBundle, ExecutionContext, ToolResult
from app.services.agentic.tool_registry import ToolRegistry


class MultimodalEvidenceAgent:
    version = "multimodal-evidence:v1"
    tool_name = "search_multimodal_evidence:v1"

    def __init__(self, registry: ToolRegistry, budget: BudgetTracker):
        self.registry = registry
        self.budget = budget

    @staticmethod
    def _channels(query: str) -> list[str]:
        query_lower = query.lower()
        channels = ["vector", "bm25"]
        if re.search(r"\b(so sánh|tổng quan|quan hệ|liên quan|global|compare|relationship)\b", query_lower):
            channels.append("graph")
        return channels

    @staticmethod
    def _merge(existing: list[Evidence], incoming: list[Evidence]) -> list[Evidence]:
        merged: dict[str, Evidence] = {}
        for evidence in [*existing, *incoming]:
            key = str(evidence.chunk_id or evidence.content_hash)
            current = merged.get(key)
            if current is None:
                merged[key] = evidence
                continue
            seen = {repr(item) for item in current.provenance}
            combined_provenance = [
                *current.provenance,
                *(item for item in evidence.provenance if repr(item) not in seen),
            ]
            if (evidence.rerank_score or evidence.retrieval_score) > (
                current.rerank_score or current.retrieval_score
            ):
                evidence.provenance = combined_provenance
                merged[key] = evidence
            else:
                current.provenance = combined_provenance
        return sorted(
            merged.values(),
            key=lambda item: item.rerank_score or item.retrieval_score,
            reverse=True,
        )

    async def collect(
        self,
        *,
        context: ExecutionContext,
        step_key: str,
        query: str,
        top_k: int,
        existing: list[Evidence] | None = None,
    ) -> tuple[EvidenceBundle, list[tuple[ToolResult, str]]]:
        self.budget.consume_tool_call()
        tool_input = {"query": query, "top_k": top_k, "channels": self._channels(query)}
        result, key = await self.registry.execute(
            self.tool_name,
            context=context,
            step_key=step_key,
            tool_input=tool_input,
            timeout_seconds=self.budget.remaining_seconds(),
        )
        evidence = self._merge(existing or [], result.evidence)
        strong = [item for item in evidence if (item.rerank_score or item.retrieval_score) >= 0.3]
        coverage = min(1.0, len(strong) / max(1, min(top_k, 4)))
        return EvidenceBundle(
            query=query,
            evidence=evidence[:top_k],
            coverage_score=coverage,
            retrieval_queries=[query],
            exhausted=not result.success or not evidence,
        ), [(result, key)]
