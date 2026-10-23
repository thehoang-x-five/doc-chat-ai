"""Build a workspace-scoped learner profile from canonical and legacy signals."""

from __future__ import annotations

import re
import unicodedata
from collections import defaultdict
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import (
    LearnerMastery,
    LearningConcept,
    LearningGoal,
    LearningObservation,
    StudyFlashcardDeck,
    StudyQuizSet,
)
from app.services.agentic.contracts import (
    LearnerConceptState,
    LearnerGoalState,
    LearnerProfile,
    LearningSignal,
)


def concept_key(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value or "")
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii").lower()
    return re.sub(r"[^a-z0-9]+", "-", ascii_value).strip("-")[:160] or "general"


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=timezone.utc)


def _attempt_time(raw: object, fallback: datetime) -> datetime:
    if isinstance(raw, str):
        try:
            return _aware(datetime.fromisoformat(raw.replace("Z", "+00:00"))) or fallback
        except ValueError:
            pass
    return fallback


class LearnerProfileService:
    """Read-only aggregation; all queries are constrained by user and workspace."""

    def __init__(self, session: AsyncSession):
        self.session = session

    @staticmethod
    def estimate_mastery(mean_score: float, attempts: int) -> float:
        """Beta(1, 1) observation smoothing, not a calibrated mastery probability."""
        count = max(0, attempts)
        return round((max(0.0, min(1.0, mean_score)) * count + 1.0) / (count + 2.0), 4)

    async def load(self, *, user_id: UUID, workspace_id: UUID) -> LearnerProfile:
        mastery_rows = list(
            (
                await self.session.execute(
                    select(LearnerMastery, LearningConcept)
                    .join(LearningConcept, LearningConcept.id == LearnerMastery.concept_id)
                    .where(
                        LearnerMastery.user_id == user_id,
                        LearnerMastery.workspace_id == workspace_id,
                        LearningConcept.workspace_id == workspace_id,
                    )
                )
            ).all()
        )
        observations = list(
            (
                await self.session.execute(
                    select(LearningObservation, LearningConcept)
                    .outerjoin(LearningConcept, LearningConcept.id == LearningObservation.concept_id)
                    .where(
                        LearningObservation.user_id == user_id,
                        LearningObservation.workspace_id == workspace_id,
                    )
                    .order_by(LearningObservation.observed_at.desc())
                    .limit(200)
                )
            ).all()
        )
        # The profile only materializes the latest observations, but legacy
        # quiz/deck fallback must consider every canonicalized source. Otherwise
        # a source older than the display window is counted a second time.
        canonical_source_ids = set(
            (
                await self.session.execute(
                    select(LearningObservation.source_id)
                    .where(
                        LearningObservation.user_id == user_id,
                        LearningObservation.workspace_id == workspace_id,
                        LearningObservation.source_id.is_not(None),
                    )
                    .distinct()
                )
            ).scalars().all()
        )
        goals = list(
            (
                await self.session.execute(
                    select(LearningGoal).where(
                        LearningGoal.user_id == user_id,
                        LearningGoal.workspace_id == workspace_id,
                        LearningGoal.status == "active",
                    )
                )
            ).scalars().all()
        )
        quizzes = list(
            (
                await self.session.execute(
                    select(StudyQuizSet).where(
                        StudyQuizSet.created_by == user_id,
                        StudyQuizSet.workspace_id == workspace_id,
                    )
                )
            ).scalars().all()
        )
        flashcard_decks = list(
            (
                await self.session.execute(
                    select(StudyFlashcardDeck).where(
                        StudyFlashcardDeck.created_by == user_id,
                        StudyFlashcardDeck.workspace_id == workspace_id,
                    )
                )
            ).scalars().all()
        )

        signals: list[LearningSignal] = []
        for observation, concept in observations:
            title = concept.title if concept else str((observation.metadata_json or {}).get("title") or "General")
            signals.append(
                LearningSignal(
                    source_type="observation",
                    source_id=observation.id,
                    concept_key=concept.concept_key if concept else concept_key(title),
                    title=title,
                    score=max(0.0, min(1.0, observation.score)),
                    weight=max(0.01, min(10.0, observation.weight)),
                    observed_at=_aware(observation.observed_at) or datetime.now(timezone.utc),
                )
            )

        for quiz in quizzes:
            if quiz.id in canonical_source_ids:
                continue
            attempts = list((quiz.meta_json or {}).get("attempts") or [])
            fallback = _aware(quiz.updated_at or quiz.created_at) or datetime.now(timezone.utc)
            for attempt in attempts[-20:]:
                total = max(1, int(attempt.get("total") or 0))
                score = max(0, min(total, int(attempt.get("score") or 0)))
                signals.append(
                    LearningSignal(
                        source_type="quiz",
                        source_id=quiz.id,
                        concept_key=concept_key(quiz.title),
                        title=quiz.title,
                        score=score / total,
                        observed_at=_attempt_time(attempt.get("completed_at"), fallback),
                    )
                )

        for deck in flashcard_decks:
            if deck.id in canonical_source_ids:
                continue
            fallback = _aware(deck.updated_at or deck.created_at) or datetime.now(timezone.utc)
            for card in deck.cards_json or []:
                reviewed_at = card.get("last_reviewed_at")
                if not reviewed_at:
                    continue
                title = str(card.get("front") or card.get("question") or deck.title)
                signals.append(
                    LearningSignal(
                        source_type="flashcard",
                        source_id=deck.id,
                        concept_key=concept_key(title),
                        title=title,
                        score=1.0 if card.get("status") == "known" else 0.25,
                        observed_at=_attempt_time(reviewed_at, fallback),
                    )
                )

        concepts: dict[str, LearnerConceptState] = {
            concept.concept_key: LearnerConceptState(
                concept_key=concept.concept_key,
                title=concept.title,
                mastery=max(0.0, min(1.0, mastery.mastery)),
                confidence=max(0.0, min(1.0, mastery.confidence)),
                attempts=max(0, mastery.attempts_count),
                last_observed_at=_aware(mastery.last_observed_at),
                next_review_at=_aware(mastery.next_review_at),
                source_ids=[],
            )
            for mastery, concept in mastery_rows
        }

        grouped: dict[str, list[LearningSignal]] = defaultdict(list)
        canonical_keys = set(concepts)
        for signal in signals:
            grouped[signal.concept_key].append(signal)
        for key, items in grouped.items():
            if key in concepts:
                concepts[key].source_ids = list(dict.fromkeys(item.source_id for item in items))
                legacy_items = [item for item in items if item.source_type != "observation"]
                if legacy_items:
                    prior_weight = max(1, concepts[key].attempts)
                    signal_weight = sum(item.weight for item in legacy_items)
                    concepts[key].mastery = round(
                        (
                            concepts[key].mastery * prior_weight
                            + sum(item.score * item.weight for item in legacy_items)
                        )
                        / (prior_weight + signal_weight),
                        4,
                    )
                    concepts[key].attempts += len(legacy_items)
                    concepts[key].confidence = round(
                        min(1.0, (prior_weight + signal_weight) / 5.0),
                        4,
                    )
                    concepts[key].last_observed_at = max(
                        filter(
                            None,
                            [concepts[key].last_observed_at, *[item.observed_at for item in legacy_items]],
                        )
                    )
                continue
            weighted_total = sum(item.score * item.weight for item in items)
            total_weight = sum(item.weight for item in items)
            # Beta(1, 1) smoothing avoids false certainty after one attempt.
            mastery = (weighted_total + 1.0) / (total_weight + 2.0)
            concepts[key] = LearnerConceptState(
                concept_key=key,
                title=items[0].title,
                mastery=round(mastery, 4),
                confidence=round(min(1.0, total_weight / 5.0), 4),
                attempts=len(items),
                last_observed_at=max(item.observed_at for item in items),
                source_ids=list(dict.fromkeys(item.source_id for item in items)),
            )

        confidence = 0.0
        for key, concept in concepts.items():
            if key in canonical_keys:
                concept.mastery = self.estimate_mastery(concept.mastery, concept.attempts)
        if concepts:
            confidence = sum(item.confidence for item in concepts.values()) / len(concepts)
        return LearnerProfile(
            user_id=user_id,
            workspace_id=workspace_id,
            concepts=sorted(concepts.values(), key=lambda item: (item.mastery, item.title.lower())),
            goals=[
                LearnerGoalState(
                    id=goal.id,
                    title=goal.title,
                    target_date=_aware(goal.target_at),
                    available_minutes_per_day=goal.available_minutes_per_day,
                    constraints=goal.constraints_json or {},
                )
                for goal in goals
            ],
            signals=sorted(signals, key=lambda item: item.observed_at, reverse=True),
            profile_confidence=round(confidence, 4),
        )
