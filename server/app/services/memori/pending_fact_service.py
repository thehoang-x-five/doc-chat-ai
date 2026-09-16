"""Review queue for memory candidates extracted from conversations."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from typing import Any, Iterable, Mapping
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import MemoriEntity, MemoriEntityFact, MemoriPendingFact
from app.services.memori.manager_service import MemoriManager
from app.services.memori.models import MemoriConfig, detect_text_language


class PendingFactNotFoundError(LookupError):
    """Raised when a candidate does not exist in the requested memory scope."""


@dataclass(frozen=True)
class ApprovedPendingFact:
    fact_ids: list[int]
    conversation_id: UUID | None


class PendingFactService:
    """Persist extracted candidates separately until the user approves them."""

    def __init__(self, session: AsyncSession):
        self.session = session

    @staticmethod
    def normalize_content(content: str) -> str:
        return " ".join(content.split()).strip()

    @classmethod
    def content_hash(cls, content: str) -> str:
        return hashlib.sha256(cls.normalize_content(content).casefold().encode("utf-8")).hexdigest()

    @staticmethod
    def estimate_importance(content: str) -> float:
        normalized = content.casefold()
        score = 5.0
        durable_markers = (
            "prefer", "favorite", "always", "never", "remember",
            "\u01b0u ti\u00ean", "y\u00eau th\u00edch", "lu\u00f4n", "kh\u00f4ng bao gi\u1edd", "ghi nh\u1edb",
            "m\u1ee5c ti\u00eau", "goal", "\u0111ang h\u1ecdc", "learning",
        )
        sensitive_markers = (
            "email", "phone", "address", "birthday", "\u0111\u1ecba ch\u1ec9", "s\u1ed1 \u0111i\u1ec7n tho\u1ea1i", "sinh nh\u1eadt",
        )
        if any(marker in normalized for marker in durable_markers):
            score += 1.5
        if any(marker in normalized for marker in sensitive_markers):
            score += 1.0
        if len(content) > 180:
            score -= 0.5
        return max(0.0, min(10.0, score))

    async def create_candidates(
        self,
        *,
        entity_id: str,
        workspace_id: UUID,
        conversation_id: UUID | None,
        facts: Iterable[str | Mapping[str, Any]],
    ) -> list[int]:
        manager = MemoriManager(
            self.session,
            MemoriConfig(entity_id=entity_id, workspace_id=workspace_id),
        )
        internal_id = await manager.get_or_create_entity(entity_id, workspace_id)
        created_ids: list[int] = []

        for raw_fact in facts:
            if isinstance(raw_fact, Mapping):
                content = self.normalize_content(str(raw_fact.get("content") or ""))
                content_vi = self.normalize_content(str(raw_fact.get("content_vi") or "")) or None
                content_en = self.normalize_content(str(raw_fact.get("content_en") or "")) or None
                source_language = str(raw_fact.get("source_language") or "").lower()
            else:
                content = self.normalize_content(str(raw_fact))
                content_vi = None
                content_en = None
                source_language = ""
            if not content:
                content = content_vi or content_en or ""
            if len(content) < 10:
                continue
            if source_language not in {"vi", "en"}:
                if content_vi == content:
                    source_language = "vi"
                elif content_en == content:
                    source_language = "en"
                else:
                    source_language = detect_text_language(content)
            digest = self.content_hash(content)
            approved_fact = await self.session.scalar(
                select(MemoriEntityFact).where(
                    MemoriEntityFact.entity_id == internal_id,
                    MemoriEntityFact.content == content,
                    MemoriEntityFact.memory_type == "memory",
                )
            )
            if approved_fact:
                approved_fact.content_vi = approved_fact.content_vi or content_vi
                approved_fact.content_en = approved_fact.content_en or content_en
                approved_fact.source_language = approved_fact.source_language or source_language
                continue

            existing_candidate = await self.session.scalar(
                select(MemoriPendingFact).where(
                    MemoriPendingFact.entity_id == internal_id,
                    MemoriPendingFact.content_hash == digest,
                )
            )
            if existing_candidate:
                existing_candidate.content_vi = existing_candidate.content_vi or content_vi
                existing_candidate.content_en = existing_candidate.content_en or content_en
                existing_candidate.source_language = (
                    existing_candidate.source_language or source_language
                )
                continue

            candidate_id = await self.session.scalar(
                insert(MemoriPendingFact)
                .values(
                    entity_id=internal_id,
                    conversation_id=conversation_id,
                    content=content,
                    content_vi=content_vi,
                    content_en=content_en,
                    source_language=source_language,
                    content_hash=digest,
                    importance_score=self.estimate_importance(content),
                )
                .on_conflict_do_nothing(
                    constraint="uq_memori_pending_fact_entity_content",
                )
                .returning(MemoriPendingFact.id)
            )
            if candidate_id is not None:
                created_ids.append(candidate_id)
        return created_ids

    async def list_candidates(
        self,
        *,
        entity_id: str,
        workspace_id: UUID,
        limit: int = 100,
    ) -> list[MemoriPendingFact]:
        result = await self.session.scalars(
            select(MemoriPendingFact)
            .join(MemoriEntity, MemoriPendingFact.entity_id == MemoriEntity.id)
            .where(
                MemoriEntity.external_id == entity_id,
                MemoriEntity.workspace_id == workspace_id,
            )
            .order_by(MemoriPendingFact.created_at.desc())
            .limit(limit)
        )
        return list(result.all())

    async def approve(
        self,
        *,
        candidate_id: int,
        entity_id: str,
        workspace_id: UUID,
        importance_score: float,
    ) -> ApprovedPendingFact:
        candidate = await self._get_candidate(candidate_id, entity_id, workspace_id)
        manager = MemoriManager(
            self.session,
            MemoriConfig(entity_id=entity_id, workspace_id=workspace_id),
        )
        fact_ids = await manager.add_facts(
            entity_id=entity_id,
            facts=[candidate.content],
            conversation_id=candidate.conversation_id,
            importance_score=importance_score,
            memory_type="memory",
            source_type="conversation",
            defer_enrichment=True,
            localized_facts=[{
                "content_vi": candidate.content_vi,
                "content_en": candidate.content_en,
                "source_language": candidate.source_language,
            }],
        )
        conversation_id = candidate.conversation_id
        await self.session.delete(candidate)
        await self.session.flush()
        return ApprovedPendingFact(fact_ids=fact_ids, conversation_id=conversation_id)

    async def reject(self, *, candidate_id: int, entity_id: str, workspace_id: UUID) -> None:
        candidate = await self._get_candidate(candidate_id, entity_id, workspace_id)
        await self.session.delete(candidate)
        await self.session.flush()

    async def _get_candidate(
        self,
        candidate_id: int,
        entity_id: str,
        workspace_id: UUID,
    ) -> MemoriPendingFact:
        candidate = await self.session.scalar(
            select(MemoriPendingFact)
            .join(MemoriEntity, MemoriPendingFact.entity_id == MemoriEntity.id)
            .where(
                MemoriPendingFact.id == candidate_id,
                MemoriEntity.external_id == entity_id,
                MemoriEntity.workspace_id == workspace_id,
            )
            .with_for_update()
        )
        if candidate is None:
            raise PendingFactNotFoundError(f"Pending memory {candidate_id} not found")
        return candidate
