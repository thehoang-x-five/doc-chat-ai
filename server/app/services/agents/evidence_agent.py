"""Multimodal evidence collection with bounded retrieval decisions."""

from __future__ import annotations

import re

from app.services.agentic.budget import BudgetTracker
from app.services.agentic.contracts import Evidence, EvidenceBundle, ExecutionContext, ToolResult
from app.services.agentic.tool_registry import ToolRegistry


class MultimodalEvidenceAgent:
    version = "multimodal-evidence:v3"
    compatibility_tool = "search_multimodal_evidence:v2"

    def __init__(self, registry: ToolRegistry, budget: BudgetTracker):
        self.registry = registry
        self.budget = budget

    @staticmethod
    def _wants_source_table(query: str) -> bool:
        """Distinguish source-table lookup from a requested table output format."""
        normalized = query.casefold()
        source_signals = (
            r"\b(?:csv|xlsx?|spreadsheet|worksheet|sheet|row|column|cell)\b",
            r"\b(?:in|from|according to|inside|read|inspect)\s+(?:the\s+)?table\b",
            r"\btable\s*(?:no\.?|number|#)?\s*\d+\b",
            r"\b(?:result|data|source)\s+table\b",
            r"\b(?:trong|từ|theo|đọc|xem|kiểm tra)\s+bảng\b",
            r"\bbảng\s*(?:số|dữ liệu|nguồn)?\s*\d+\b",
            r"\b(?:hàng|cột|ô dữ liệu|trang tính)\b",
        )
        if any(re.search(pattern, normalized) for pattern in source_signals):
            return True

        output_only = (
            r"\b(?:create|make|build|produce|format|present|summari[sz]e)\b.{0,30}\btable\b",
            r"\btabulate\b",
            r"\b(?:tạo|lập|dựng|trình bày|tóm tắt|xuất)\b.{0,30}\bbảng\b",
            r"\b(?:dạng|định dạng)\s+bảng\b",
        )
        if any(re.search(pattern, normalized) for pattern in output_only):
            return False
        return bool(re.search(r"\btable\b", normalized) or "bảng" in normalized)

    @staticmethod
    def _wants_visual_source(query: str) -> bool:
        """Detect visual-source intent without treating Vietnamese 'model' as an image."""
        normalized = query.casefold()
        if re.search(
            r"\b(image|figure|chart|diagram|slide|screenshot|photo|visual)\b",
            normalized,
        ):
            return True
        # "mô hình" means model, not figure. Remove it before matching the
        # standalone Vietnamese visual nouns used by real image questions.
        vietnamese = re.sub(r"\bmô\s+hình\b", " ", normalized)
        return bool(re.search(r"\b(?:hình|ảnh|biểu đồ|sơ đồ|vùng ảnh)\b", vietnamese))

    @staticmethod
    def _focused_retrieval_query(query: str) -> str:
        """Use a compact concept list when presentation instructions dilute search.

        This is intentionally deterministic. It only activates for a colon-led
        list with at least three short items, so ordinary prose and source
        locators keep their original wording.
        """
        current_request_marker = "\n\nCurrent request:\n"
        retrieval_source = (
            query.rsplit(current_request_marker, 1)[-1]
            if current_request_marker in query
            else query
        )
        for match in re.finditer(r":\s*([^.!?\n]{3,240})(?:[.!?]|$)", retrieval_source):
            segment = match.group(1).strip()
            parts = [
                re.sub(r"^[\s\-*\d.)]+|[\s;:]+$", "", item).strip()
                for item in re.split(r"\s*,\s*|\s+\b(?:and|or|và|hoặc)\b\s+", segment, flags=re.IGNORECASE)
            ]
            parts = [item for item in parts if item]
            if not 3 <= len(parts) <= 8:
                continue
            if any(len(item.split()) > 5 or len(item) > 60 for item in parts):
                continue
            return "; ".join(parts)
        return retrieval_source

    @staticmethod
    def _channels(query: str) -> list[str]:
        query_lower = query.lower()
        channels = ["vector", "bm25"]
        if MultimodalEvidenceAgent._wants_visual_source(query_lower):
            channels.append("visual")
        if MultimodalEvidenceAgent._wants_source_table(query_lower):
            channels.append("table")
        if re.search(
            r"\b(so sánh|đối chiếu|mâu thuẫn|khác biệt|tổng quan|quan hệ|liên quan|"
            r"global|compare|contrast|contradiction|relationship)\b",
            query_lower,
        ):
            channels.append("graph")
        return channels

    @staticmethod
    def _select_tool(query: str) -> tuple[str, list[str], str]:
        normalized = query.casefold()
        wants_multimodal = bool(
            re.search(r"\b(multimodal|cross-modal|all modalities)\b", normalized)
            or any(term in normalized for term in ("đa phương thức", "nhiều phương thức"))
        )
        wants_visual = MultimodalEvidenceAgent._wants_visual_source(normalized)
        wants_table = MultimodalEvidenceAgent._wants_source_table(normalized)
        wants_temporal = bool(
            re.search(r"\b(video|audio|timestamp|minute|second|transcript)\b", normalized)
            or any(term in normalized for term in ("video", "âm thanh", "mốc thời gian", "bản chép lời"))
        )
        if wants_multimodal:
            return (
                "search_multimodal_evidence:v2",
                ["vector", "bm25", "visual", "table"],
                "explicit_multimodal_goal",
            )
        if wants_visual and wants_table:
            return (
                "search_multimodal_evidence:v2",
                ["visual", "table", "vector", "bm25"],
                "cross_modal_visual_table_goal",
            )
        if wants_visual:
            return "search_visual_evidence:v2", ["visual", "vector"], "visual_goal"
        if wants_table:
            return "search_table_evidence:v2", ["table", "bm25", "vector"], "table_goal"
        if wants_temporal:
            return "search_temporal_evidence:v2", ["vector", "bm25"], "temporal_goal"
        if re.search(
            r"\b(compare|compares|compared|comparing|comparison|contrast|contradiction|relationship|relation|graph|global|cross-source)\b",
            normalized,
        ) or any(
            term in normalized
            for term in (
                "so sánh",
                "đối chiếu",
                "mâu thuẫn",
                "khác biệt",
                "quan hệ",
                "liên quan",
                "tổng quan",
                "giữa các nguồn",
                "nhiều tài liệu",
                "nhiều nguồn",
            )
        ):
            return (
                "search_relational_evidence:v2",
                ["vector", "bm25", "graph"],
                "relational_or_comparative_goal",
            )
        if re.search(r"\b(exact|quote|number|value|date|formula|definition)\b", normalized) or any(
            term in normalized for term in ("chính xác", "trích dẫn", "con số", "công thức", "định nghĩa")
        ):
            return "search_lexical_evidence:v2", ["bm25"], "exact_or_lexical_goal"
        return "search_semantic_evidence:v2", ["vector", "bm25"], "semantic_text_goal"

    @staticmethod
    def _merge(existing: list[Evidence], incoming: list[Evidence]) -> list[Evidence]:
        merged: dict[str, Evidence] = {}
        for evidence in [*existing, *incoming]:
            key = str(evidence.artifact_id or evidence.chunk_id or evidence.content_hash)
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
    ) -> tuple[EvidenceBundle, list[tuple[str, ToolResult, str, dict]]]:
        self.budget.consume_tool_call()
        tool_name, channels, reason = self._select_tool(query)
        retrieval_query = self._focused_retrieval_query(query)
        has_tool = getattr(self.registry, "has_tool", None)
        if callable(has_tool) and not has_tool(tool_name):
            tool_name = self.compatibility_tool
            channels = self._channels(query)
            reason = "compatibility_registry"
        tool_input = {
            "query": retrieval_query,
            "original_query": query,
            "top_k": top_k,
            "channels": channels,
            "selection_reason": reason,
        }
        result, key = await self.registry.execute(
            tool_name,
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
            retrieval_queries=[retrieval_query],
            exhausted=not result.success or not evidence,
        ), [(tool_name, result, key, tool_input)]
