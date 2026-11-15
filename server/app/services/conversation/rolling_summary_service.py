"""
Rolling summary service for conversation memory.

This is the doc-chat-ai adaptation of the ChatBotRAG rolling summary flow:
- create a new summary version after each saved user + assistant pair;
- keep all versions for audit and long-range recall;
- mark one latest version for fast prompt building;
- search older versions semantically when embeddings are available, then fall
  back to lexical matching.
"""
import asyncio
import hashlib
import json
import logging
import math
import re
from dataclasses import dataclass, field
from typing import List, Optional
from uuid import UUID

from sqlalchemy import desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

ROLLING_INTERVAL = 2
MIN_MESSAGES_FOR_SUMMARY = 2


def summary_lineage(messages) -> str:
    """Fingerprint public inputs so a later edit cannot revive stale context."""
    values = []
    for row in messages:
        metadata = row.message_metadata if isinstance(row.message_metadata, dict) else {}
        public = {key: metadata.get(key) for key in ("collaboration", "responding_agent", "edit_staged", "input_blocked", "status")}
        quality = metadata.get("quality") if isinstance(metadata.get("quality"), dict) else {}
        public["quality_input_blocked"] = quality.get("input_blocked")
        values.append([str(row.id), str(row.created_by), str(row.role), row.content, public])
    return hashlib.sha256(json.dumps(values, sort_keys=True, default=str, ensure_ascii=False).encode()).hexdigest()


@dataclass
class SummaryVersion:
    version: int
    summary_text: str
    message_count: int
    relevance_score: float = 0.0


@dataclass
class RollingSummaryContext:
    latest_summary: Optional[SummaryVersion] = None
    relevant_old_summaries: List[SummaryVersion] = field(default_factory=list)

    def to_context_string(self) -> str:
        parts: List[str] = []
        if self.latest_summary:
            parts.append(
                "[Rolling conversation summary - latest]\n"
                f"{self.latest_summary.summary_text}"
            )
        if self.relevant_old_summaries:
            parts.append("[Relevant older conversation summaries]")
            for summary in self.relevant_old_summaries:
                parts.append(
                    f"- v{summary.version} (score={summary.relevance_score:.2f}): "
                    f"{summary.summary_text}"
                )
        return "\n\n".join(parts)


class RollingSummaryService:
    """Create and retrieve versioned rolling summaries."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self._llm_provider = None

    def _estimate_tokens(self, text: str) -> int:
        return max(1, len(text) // 3)

    async def _get_llm_provider(self):
        if self._llm_provider is None:
            from app.services.core.rag import RAGService

            self._llm_provider = await RAGService.get_instance(self.session)
        return self._llm_provider

    async def should_create_new_version(self, conversation_id: UUID) -> bool:
        from app.db.models import Message

        total_messages = await self.session.scalar(
            select(func.count(Message.id)).where(Message.conversation_id == conversation_id)
        )
        total_messages = total_messages or 0
        if total_messages < MIN_MESSAGES_FOR_SUMMARY:
            return False

        latest = await self._get_latest_summary(conversation_id)
        if not latest:
            return True

        return (total_messages - latest.messages_summarized) >= ROLLING_INTERVAL

    async def create_new_version(self, conversation_id: UUID, force: bool = False) -> Optional[str]:
        from app.db.models import ConversationSummary, Message

        if not force and not await self.should_create_new_version(conversation_id):
            return None

        messages_result = await self.session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc(), Message.id.asc())
        )
        messages = list(messages_result.scalars().all())
        if len(messages) < MIN_MESSAGES_FOR_SUMMARY:
            return None
        lineage = summary_lineage(messages)

        latest = await self._get_latest_summary(conversation_id)
        previous_valid = bool(latest and 0 < latest.messages_summarized <= len(messages)
            and (latest.meta_json or {}).get("source_lineage") == summary_lineage(messages[:latest.messages_summarized]))
        new_messages = messages[(latest.messages_summarized if previous_valid else 0):]
        if not new_messages and previous_valid:
            return latest.summary_text

        prompt = self._build_prompt(
            previous_summary=latest.summary_text if previous_valid else None,
            new_messages=new_messages or messages[-ROLLING_INTERVAL:],
        )

        try:
            llm = await self._get_llm_provider()
            result = await llm._generate_answer_with_fallback(question=prompt, context="")
            summary_text = result[0].strip() if result and result[0] else ""
        except Exception as exc:
            logger.warning("Rolling summary generation failed: %s", exc)
            return None

        if not summary_text:
            return None

        next_version = (latest.version + 1) if latest else 1

        await self.session.execute(
            update(ConversationSummary)
            .where(ConversationSummary.conversation_id == conversation_id)
            .values(is_latest=False)
        )

        summary = ConversationSummary(
            conversation_id=conversation_id,
            summary_text=summary_text,
            messages_summarized=len(messages),
            version=next_version,
            parent_version=latest.version if latest else None,
            is_latest=True,
            summary_type="rolling",
            token_count=self._estimate_tokens(summary_text),
            meta_json={
                "source": "rolling_summary_service",
                "new_message_count": len(new_messages),
                "interval": ROLLING_INTERVAL,
                "retrieval": "latest_plus_semantic_old_versions",
                "source_lineage": lineage,
            },
        )
        self.session.add(summary)
        await self.session.commit()
        logger.info(
            "Created rolling summary v%s for conversation %s (%s messages)",
            next_version,
            conversation_id,
            len(messages),
        )
        return summary_text

    async def get_verified_actor_summary(self, context, anchor) -> str:
        """Legacy summaries without a source fingerprint are not actor context."""
        if context.request_source == "edit_reprocess":
            return ""
        from app.db.models import Message
        from app.services.agentic.chat_context import before_message, blocked_history
        from app.services.agentic.citation_markers import strip_citation_markers

        latest = await self._get_latest_summary(context.conversation_id)
        if latest is None or not (latest.meta_json or {}).get("source_lineage"):
            return ""
        count = latest.messages_summarized
        if not 1 <= count <= 2000:
            return ""
        query = select(Message).where(Message.conversation_id == context.conversation_id)
        if anchor is not None:
            query = query.where(before_message(anchor))
        rows = list(await self.session.scalars(query.order_by(Message.created_at, Message.id).limit(count)
            .execution_options(populate_existing=True)))
        if (len(rows) != count or any(row.created_by != context.user_id or blocked_history(row) for row in rows)
                or summary_lineage(rows) != latest.meta_json["source_lineage"]):
            return ""
        return strip_citation_markers(latest.summary_text)[:6000]

    async def get_summary_context(
        self,
        conversation_id: UUID,
        current_query: str,
        top_k_old: int = 2,
    ) -> RollingSummaryContext:
        from app.db.models import ConversationSummary

        latest = await self._get_latest_summary(conversation_id)
        if not latest:
            return RollingSummaryContext()

        latest_version = SummaryVersion(
            version=latest.version,
            summary_text=latest.summary_text,
            message_count=latest.messages_summarized,
        )

        old_result = await self.session.execute(
            select(ConversationSummary)
            .where(ConversationSummary.conversation_id == conversation_id)
            .where(ConversationSummary.version != latest.version)
            .order_by(desc(ConversationSummary.created_at))
            .limit(20)
        )
        old_summaries = list(old_result.scalars().all())

        relevant = await self._rank_old_summaries(current_query, old_summaries)
        return RollingSummaryContext(
            latest_summary=latest_version,
            relevant_old_summaries=relevant[:top_k_old],
        )

    async def _get_latest_summary(self, conversation_id: UUID):
        from app.db.models import ConversationSummary

        result = await self.session.execute(
            select(ConversationSummary)
            .where(ConversationSummary.conversation_id == conversation_id)
            .where(ConversationSummary.is_latest.is_(True))
            .order_by(desc(ConversationSummary.version), desc(ConversationSummary.created_at))
            .limit(1)
            .execution_options(populate_existing=True)
        )
        latest = result.scalar_one_or_none()
        if latest:
            return latest

        fallback = await self.session.execute(
            select(ConversationSummary)
            .where(ConversationSummary.conversation_id == conversation_id)
            .order_by(desc(ConversationSummary.version), desc(ConversationSummary.created_at))
            .limit(1)
        )
        return fallback.scalar_one_or_none()

    async def _rank_old_summaries(self, query: str, summaries: List) -> List[SummaryVersion]:
        if not summaries:
            return []

        semantic_scores: dict[int, float] = {}
        try:
            semantic_scores = await asyncio.to_thread(self._semantic_scores, query, summaries)
        except Exception as exc:
            logger.debug("Semantic summary search unavailable, using lexical fallback: %s", exc)

        ranked: List[SummaryVersion] = []
        for summary in summaries:
            lexical_score = self._lexical_similarity(query, summary.summary_text)
            semantic_score = semantic_scores.get(summary.version, 0.0)
            score = max(semantic_score, lexical_score)
            if score > 0:
                ranked.append(
                    SummaryVersion(
                        version=summary.version,
                        summary_text=summary.summary_text,
                        message_count=summary.messages_summarized,
                        relevance_score=score,
                    )
                )

        ranked.sort(key=lambda item: item.relevance_score, reverse=True)
        return ranked

    def _semantic_scores(self, query: str, summaries: List) -> dict[int, float]:
        from app.services.core.embedding_service import get_embedding_service

        embedding_service = get_embedding_service()
        texts = [query] + [summary.summary_text for summary in summaries]
        vectors = embedding_service.embed_batch_simple(texts)
        if not vectors or len(vectors) != len(texts):
            return {}

        query_vector = vectors[0]
        scores: dict[int, float] = {}
        for summary, vector in zip(summaries, vectors[1:]):
            score = self._cosine_similarity(query_vector, vector)
            if score > 0.2:
                scores[summary.version] = score
        return scores

    def _cosine_similarity(self, left: List[float], right: List[float]) -> float:
        if not left or not right:
            return 0.0
        size = min(len(left), len(right))
        dot = sum(left[i] * right[i] for i in range(size))
        left_norm = math.sqrt(sum(left[i] * left[i] for i in range(size)))
        right_norm = math.sqrt(sum(right[i] * right[i] for i in range(size)))
        if left_norm == 0 or right_norm == 0:
            return 0.0
        return dot / (left_norm * right_norm)

    def _build_prompt(self, previous_summary: Optional[str], new_messages: List) -> str:
        messages_text = []
        for msg in new_messages:
            role = msg.role.value if hasattr(msg.role, "value") else str(msg.role)
            label = "Người dùng" if role == "user" else "Trợ lý"
            messages_text.append(f"{label}: {msg.content}")

        new_block = "\n".join(messages_text)
        if previous_summary:
            return f"""Bạn là bộ nhớ tóm tắt hội thoại. Hãy CẬP NHẬT tóm tắt cũ bằng các tin nhắn mới.

TÓM TẮT CŨ:
{previous_summary}

TIN NHẮN MỚI:
{new_block}

YÊU CẦU:
- Kết hợp tóm tắt cũ với tin nhắn mới.
- Giữ lại mục tiêu, quyết định, ràng buộc, dữ kiện và câu hỏi còn mở.
- Nếu có mâu thuẫn, ưu tiên thông tin mới hơn và ghi rõ thay đổi.
- Viết tiếng Việt có dấu, ngắn gọn, tối đa 400 từ.
- Dùng bullet khi phù hợp.

TÓM TẮT CẬP NHẬT:"""

        return f"""Bạn là bộ nhớ tóm tắt hội thoại. Hãy tóm tắt các tin nhắn sau để dùng làm ngữ cảnh ở lượt chat tiếp theo.

HỘI THOẠI:
{new_block}

YÊU CẦU:
- Ghi lại chủ đề chính, mục tiêu người dùng, dữ kiện quan trọng, quyết định đã thống nhất và câu hỏi còn mở.
- Không thêm thông tin ngoài hội thoại.
- Viết tiếng Việt có dấu, tối đa 400 từ.
- Dùng bullet khi phù hợp.

TÓM TẮT:"""

    def _lexical_similarity(self, query: str, text: str) -> float:
        query_terms = self._terms(query)
        text_terms = self._terms(text)
        if not query_terms or not text_terms:
            return 0.0
        overlap = query_terms & text_terms
        return len(overlap) / max(1, len(query_terms))

    def _terms(self, text: str) -> set[str]:
        return {
            term
            for term in re.findall(r"[\wÀ-ỹ]+", text.lower())
            if len(term) > 2
        }
