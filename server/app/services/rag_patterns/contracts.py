"""Typed contracts shared by evidence-first RAG orchestration stages."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Any


@dataclass(frozen=True)
class RAGExecutionPlan:
    """Immutable router output consumed by retrieval and pattern processors."""

    query: str
    selected_patterns: tuple[str, ...]
    primary_pattern: str
    verification_pattern: str | None
    strategy: str
    complexity: str
    domain: str
    router_confidence: float
    routing_reason: str
    needs_query_rewrite: bool = False
    needs_graph: bool = True
    needs_rerank: bool = True
    context_token_budget: int = 4000
    sla_budget_ms: int = 5000

    def to_metadata(self) -> dict[str, Any]:
        return {
            "selected_patterns": list(self.selected_patterns),
            "primary_pattern": self.primary_pattern,
            "verification_pattern": self.verification_pattern,
            "strategy": self.strategy,
            "complexity": self.complexity,
            "domain": self.domain,
            "router_confidence": round(self.router_confidence, 3),
            "routing_reason": self.routing_reason,
            "needs_query_rewrite": self.needs_query_rewrite,
            "needs_graph": self.needs_graph,
            "needs_rerank": self.needs_rerank,
            "context_token_budget": self.context_token_budget,
            "sla_budget_ms": self.sla_budget_ms,
        }


@dataclass(frozen=True)
class EvidenceChunk:
    """Normalized retrieved evidence independent from a retriever implementation."""

    chunk_id: str
    document_id: str
    document_title: str
    content: str
    score: float
    page: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_citation(cls, citation: dict[str, Any]) -> "EvidenceChunk":
        return cls(
            chunk_id=str(citation.get("chunk_id") or ""),
            document_id=str(citation.get("document_id") or ""),
            document_title=str(citation.get("document_title") or ""),
            content=str(citation.get("content") or ""),
            score=float(citation.get("score") or 0.0),
            page=citation.get("page"),
            metadata={
                key: value
                for key, value in citation.items()
                if key not in {
                    "chunk_id", "document_id", "document_title", "content", "score", "page"
                }
            },
        )

    def to_citation(self) -> dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "document_id": self.document_id,
            "document_title": self.document_title,
            "content": self.content,
            "score": self.score,
            "page": self.page,
            **self.metadata,
        }


@dataclass(frozen=True)
class EvidenceBundle:
    """Single retrieval result reused by every selected RAG pattern."""

    query: str
    chunks: tuple[EvidenceChunk, ...]
    retrieval_count: int = 1
    retrieval_query: str | None = None
    trace: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_citations(
        cls,
        query: str,
        citations: list[dict[str, Any]],
        *,
        retrieval_query: str | None = None,
        retrieval_count: int = 1,
    ) -> "EvidenceBundle":
        return cls(
            query=query,
            chunks=tuple(EvidenceChunk.from_citation(item) for item in citations),
            retrieval_count=retrieval_count,
            retrieval_query=retrieval_query,
        )

    @property
    def top_score(self) -> float:
        return max((chunk.score for chunk in self.chunks), default=0.0)

    def with_chunks(self, chunks: list[EvidenceChunk] | tuple[EvidenceChunk, ...]) -> "EvidenceBundle":
        return replace(self, chunks=tuple(chunks))

    def to_citations(self) -> list[dict[str, Any]]:
        return [chunk.to_citation() for chunk in self.chunks]


@dataclass(frozen=True)
class PatternResult:
    """A pattern decision over evidence; never a user-facing generated answer."""

    pattern_name: str
    selected_chunk_ids: tuple[str, ...] = ()
    content_overrides: dict[str, str] = field(default_factory=dict)
    confidence: float = 1.0
    needs_second_retrieval: bool = False
    verification_required: bool = False
    warnings: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_metadata(self) -> dict[str, Any]:
        return {
            "pattern": self.pattern_name,
            "selected_chunk_count": len(self.selected_chunk_ids),
            "content_override_count": len(self.content_overrides),
            "confidence": round(self.confidence, 3),
            "needs_second_retrieval": self.needs_second_retrieval,
            "verification_required": self.verification_required,
            "warnings": list(self.warnings),
            **self.metadata,
        }
