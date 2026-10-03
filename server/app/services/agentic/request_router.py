"""Deterministic complexity routing that preserves chat-mode policy."""

from __future__ import annotations

import re
from dataclasses import dataclass

from app.services.agentic.contracts import ExecutionMode
from app.services.learner.policy import LearningDecisionPolicy


@dataclass(frozen=True)
class RouteDecision:
    route: ExecutionMode
    score: int
    reasons: tuple[str, ...]
    policy_version: str = "complexity-router:v2"


class ComplexityRouter:
    """Choose fast, one-step RAG, or P1 without an intermediate LLM call."""

    _SOCIAL = re.compile(
        r"^\s*(xin chào|chào|hello|hi|cảm ơn|thanks|thank you|tạm biệt|bye|bạn là ai)\s*[.!?]*\s*$",
        re.IGNORECASE,
    )
    _MULTI_STEP = re.compile(
        r"\b(sau đó|rồi|đồng thời|và (?:sau đó|hãy)|first|then|after that|compare.+and|"
        r"phân tích.+(?:lập|tạo|đề xuất)|tổng hợp.+(?:so sánh|kiểm chứng))\b",
        re.IGNORECASE,
    )
    _MULTI_SOURCE = re.compile(
        r"\b(nhiều (?:tài liệu|nguồn)|các tài liệu|giữa .* và .*|cross[- ]?document|"
        r"(?:đối chiếu|so sánh) (?:hai |các )?(?:tài liệu|nguồn)|"
        r"(?:đối chiếu|so sánh).+(?:pdf|audio|slide|ảnh|tài liệu|nguồn)|"
        r"(?:video|audio).+(?:pdf|slide|tài liệu)|bảng.+(?:ảnh|video|tài liệu))\b",
        re.IGNORECASE,
    )
    _VERIFICATION = re.compile(
        r"\b(kiểm chứng|xác minh|mâu thuẫn|đối chiếu|bằng chứng|verify|fact[- ]?check|conflict)\b",
        re.IGNORECASE,
    )
    _COMPLEX_OUTPUT = re.compile(
        r"\b(lập kế hoạch|phân tích chuyên sâu|báo cáo|study plan|multi[- ]?step|đánh giá toàn diện)\b",
        re.IGNORECASE,
    )

    def route(
        self,
        question: str,
        *,
        requested_mode: ExecutionMode = ExecutionMode.AUTO,
        chat_mode: str = "hybrid",
        document_count: int = 0,
        has_image: bool = False,
        image_generation_mode: bool = False,
    ) -> RouteDecision:
        if image_generation_mode:
            return RouteDecision(ExecutionMode.FAST, 0, ("image_generation_uses_existing_flow",))
        if chat_mode == "llm_only":
            return RouteDecision(ExecutionMode.FAST, 0, ("llm_only_policy",))
        if requested_mode != ExecutionMode.AUTO:
            if requested_mode == ExecutionMode.FAST and chat_mode == "rag_only":
                return RouteDecision(ExecutionMode.RAG, 0, ("rag_only_policy_overrides_fast",))
            return RouteDecision(requested_mode, 0, ("explicit_execution_mode",))

        normalized = " ".join((question or "").split())
        if self._SOCIAL.match(normalized):
            return RouteDecision(ExecutionMode.FAST, 0, ("social_or_system_chitchat",))

        score = 0
        reasons: list[str] = []
        if LearningDecisionPolicy().requires_decision(normalized):
            score += 4
            reasons.append("personalized_learning_decision")
        for points, label, pattern in (
            (3, "multi_step", self._MULTI_STEP),
            (2, "multi_source_or_modality", self._MULTI_SOURCE),
            (2, "explicit_verification", self._VERIFICATION),
            (2, "complex_output", self._COMPLEX_OUTPUT),
        ):
            if pattern.search(normalized):
                score += points
                reasons.append(label)
        if document_count > 1:
            score += 1
            reasons.append("multiple_selected_documents")
        if has_image:
            score += 1
            reasons.append("attached_image")
        if len(normalized) > 420:
            score += 1
            reasons.append("long_request")

        route = ExecutionMode.MULTI_AGENT if score >= 4 else ExecutionMode.RAG
        return RouteDecision(route, score, tuple(reasons or ("single_step_document_query",)))
