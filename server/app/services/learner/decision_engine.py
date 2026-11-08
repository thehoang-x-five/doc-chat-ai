"""Deterministic and versioned ranking for personalized learning actions."""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timezone

from app.services.agentic.contracts import (
    LearnerConceptState,
    LearnerProfile,
    LearningActionCandidate,
    LearningActionType,
    LearningDecision,
)


class LearningDecisionEngine:
    version = "learning-decision-ranker:v11"
    diagnostic_version = "learning-gap-diagnostic:v9"
    min_reliable_attempts = 2
    min_reliable_confidence = 0.4

    _GENERIC_ACTIVITY = re.compile(
        r"^(?:(?:bo-)?quiz|(?:bai-)?kiem-tra|test)(?:-on-tap)?(?:-\d{1,4})*$",
        re.IGNORECASE,
    )
    _PLAN_REQUEST = re.compile(
        r"\b(study plan|learning plan|schedule|roadmap|ke hoach|lich hoc|lo trinh)\b",
        re.IGNORECASE,
    )
    _GENERAL_LEARNER_REQUEST = re.compile(
        r"\b(what next|learn next|what should i learn|weakest|weak topic|my progress|"
        r"my scores|study plan|learning plan|hoc tiep|hoc gi tiep|yeu nhat|diem yeu|"
        r"tien do|diem cua toi|ke hoach hoc|lo trinh hoc)\b",
        re.IGNORECASE,
    )

    @staticmethod
    def _minutes(profile: LearnerProfile, default: int = 25, goal: str = "") -> int:
        values = [goal.available_minutes_per_day for goal in profile.goals if goal.available_minutes_per_day]
        limits = [int(value) for value in re.findall(
            r"\b(\d{1,3})\s*(?:minutes?|mins?|phut)\b",
            LearningDecisionEngine._normalize(goal),
        ) if int(value) > 0]
        return max(1, min(180, min([*values, *limits]) if values or limits else default))

    @staticmethod
    def _difficulty(concept: LearnerConceptState) -> str:
        if concept.mastery < 0.45:
            return "foundation"
        if concept.mastery < 0.8:
            return "standard"
        return "advanced"

    @staticmethod
    def _normalize(value: str) -> str:
        normalized = unicodedata.normalize("NFKD", (value or "").replace("đ", "d").replace("Đ", "D"))
        return " ".join(normalized.encode("ascii", "ignore").decode("ascii").lower().split())

    @classmethod
    def _is_vietnamese(cls, value: str) -> bool:
        normalized = cls._normalize(value)
        return bool(
            re.search(r"[À-ỹ]", value or "")
            or re.search(
                r"\b(toi|hay|hoc|ke hoach|lo trinh|tien do|ket qua|chu de|yeu nhat)\b",
                normalized,
            )
        )

    @classmethod
    def is_reliable_concept(cls, concept: LearnerConceptState) -> bool:
        return (
            concept.attempts >= cls.min_reliable_attempts
            and concept.confidence >= cls.min_reliable_confidence
            and bool(concept.source_ids)
        )

    @classmethod
    def has_reliable_profile(cls, profile: LearnerProfile) -> bool:
        return profile.profile_confidence >= cls.min_reliable_confidence and any(
            cls.is_reliable_concept(concept) for concept in profile.concepts
        )

    @classmethod
    def _concepts_relevant_to_goal(
        cls,
        profile: LearnerProfile,
        goal: str,
    ) -> list[LearnerConceptState]:
        normalized_goal = cls._normalize(goal)
        explicit_topic = re.search(
            r"\b(?:(?:about|on|for) (?!(?:what|my|me|our|your)\b)|"
            r"ve (?!tien do\b|ket qua\b|diem\b|toi\b)|chu de (?!toi\b|yeu\b|nao\b))",
            normalized_goal,
        )
        general_request = cls._GENERAL_LEARNER_REQUEST.search(normalized_goal) and len(goal) <= 180
        goal_tokens = set(re.findall(r"[a-z0-9]+", normalized_goal))
        relevant: list[LearnerConceptState] = []
        for concept in profile.concepts:
            normalized_concept = cls._normalize(
                f"{concept.concept_key} {concept.title}"
            )
            ordered_tokens = re.findall(r"[a-z0-9]+", normalized_concept)
            concept_tokens = set(ordered_tokens)
            meaningful = {
                token
                for token in concept_tokens
                if len(token) >= 3
                and token
                not in {
                    "hoc", "quiz", "test", "cau", "hoi", "buoc", "quy", "trinh",
                    "du", "lieu", "data", "learning", "mastery", "progress", "khai",
                    "niem", "trong", "cua", "ten", "goi", "nao",
                    "hoa", "hien", "tai", "muc", "do", "phan", "ca", "nhan",
                    "quyet", "dinh", "nen", "truoc", "duoc", "dua", "tren",
                    "neu", "khong", "lam", "gi", "nguoi", "ket", "qua", "tot",
                    "muon", "chi", "khi", "voi",
                }
            }
            overlap = meaningful.intersection(goal_tokens)
            phrase_match = any(
                " ".join(ordered_tokens[index:index + width]) in normalized_goal
                for width in (3, 2)
                for index in range(len(ordered_tokens) - width + 1)
                if any(token in meaningful for token in ordered_tokens[index:index + width])
            )
            if (
                (len(meaningful) <= 2 and bool(overlap))
                or phrase_match
                or any(len(token) >= 6 for token in overlap)
            ):
                relevant.append(concept)
        if relevant or explicit_topic or not general_request:
            return relevant
        return list(profile.concepts)

    @classmethod
    def has_reliable_profile_for_goal(
        cls,
        profile: LearnerProfile,
        goal: str,
    ) -> bool:
        # The same overall-confidence gate is enforced by Critic verification.
        # Do not produce a personalized action that verification must refuse.
        return profile.profile_confidence >= cls.min_reliable_confidence and any(
            cls.is_reliable_concept(concept)
            for concept in cls._concepts_relevant_to_goal(profile, goal)
        )

    def rank(self, profile: LearnerProfile, *, goal: str, as_of: datetime | None = None) -> LearningDecision:
        minutes = self._minutes(profile, goal=goal)
        normalized_goal = self._normalize(goal)
        vietnamese = self._is_vietnamese(goal)
        wants_plan = bool(self._PLAN_REQUEST.search(normalized_goal))

        if not self.has_reliable_profile_for_goal(profile, goal):
            return self.diagnose(profile, goal=goal)

        now = as_of or datetime.now(timezone.utc)
        topic_concepts = [
            concept
            for concept in self._concepts_relevant_to_goal(profile, goal)
            if self.is_reliable_concept(concept)
            if not self._GENERIC_ACTIVITY.fullmatch(concept.concept_key)
            and not concept.title.rstrip().endswith("?")
        ]
        reliable_concepts = [
            concept
            for concept in self._concepts_relevant_to_goal(profile, goal)
            if self.is_reliable_concept(concept)
        ]
        ranked_concepts = sorted(
            topic_concepts or reliable_concepts,
            key=lambda concept: (
                -(
                    (1.0 - concept.mastery) * 0.65
                    + (1.0 - concept.confidence) * 0.2
                    + (0.15 if concept.next_review_at and concept.next_review_at <= now else 0.0)
                ),
                concept.title.lower(),
            ),
        )
        candidates: list[LearningActionCandidate] = []
        for concept in ranked_concepts[:3]:
            gap = 1.0 - concept.mastery
            uncertainty = 1.0 - concept.confidence
            due = bool(concept.next_review_at and concept.next_review_at <= now)
            priority = min(1.0, gap * 0.65 + uncertainty * 0.2 + (0.15 if due else 0.0))
            action = LearningActionType.REVIEW_FLASHCARDS if due else (
                LearningActionType.REVIEW_CONCEPT if concept.mastery < 0.55 else LearningActionType.PRACTICE_QUIZ
            )
            candidates.append(
                LearningActionCandidate(
                    action_type=action,
                    title=(f"Ôn lại {concept.title}" if vietnamese else f"Review {concept.title}"),
                    concept_key=concept.concept_key,
                    priority_score=round(priority, 4),
                    expected_benefit=round(min(1.0, 0.35 + gap * 0.55), 4),
                    estimated_minutes=minutes,
                    difficulty=self._difficulty(concept),
                    rationale_summary=(
                        (
                            f"Mức độ thành thạo ước tính {concept.mastery:.0%}; độ tin cậy hồ sơ "
                            f"{concept.confidence:.0%}; dựa trên {concept.attempts} lần quan sát."
                        )
                        if vietnamese
                        else (
                            f"Estimated mastery {concept.mastery:.0%}; profile confidence "
                            f"{concept.confidence:.0%}; based on {concept.attempts} observations."
                        )
                    ),
                    evidence_ids=concept.source_ids,
                )
            )

        if wants_plan:
            weakest = ranked_concepts[0]
            candidates.insert(
                0,
                LearningActionCandidate(
                    action_type=LearningActionType.CREATE_STUDY_PLAN,
                    title=(
                        f"Tạo kế hoạch học có giới hạn, bắt đầu từ {weakest.title}"
                        if vietnamese
                        else f"Create a bounded study plan starting with {weakest.title}"
                    ),
                    concept_key=weakest.concept_key,
                    priority_score=min(1.0, candidates[0].priority_score + 0.05),
                    expected_benefit=candidates[0].expected_benefit,
                    estimated_minutes=minutes,
                    difficulty=self._difficulty(weakest),
                    rationale_summary=candidates[0].rationale_summary,
                    evidence_ids=weakest.source_ids,
                    approval_required=True,
                ),
            )

        primary, *alternatives = candidates
        primary_concept = next(
            (item for item in ranked_concepts if item.concept_key == primary.concept_key),
            ranked_concepts[0],
        )
        evidence_confidence = min(profile.profile_confidence, primary_concept.confidence)
        confidence = min(0.95, 0.35 + evidence_confidence * 0.6)
        return LearningDecision(
            primary_action=primary,
            alternatives=alternatives[:3],
            confidence=round(confidence, 4),
            rationale_summary=primary.rationale_summary,
            profile_confidence=profile.profile_confidence,
            algorithm_version=self.version,
            approval_required=primary.approval_required,
        )

    def diagnose(self, profile: LearnerProfile, *, goal: str) -> LearningDecision:
        """Select an assessment action from profile coverage, not action priority."""
        minutes = min(20, self._minutes(profile, goal=goal))
        vietnamese = self._is_vietnamese(goal)
        target = min(
            self._concepts_relevant_to_goal(profile, goal),
            key=lambda concept: (concept.confidence, concept.attempts, concept.title.lower()),
            default=None,
        )
        if target is None:
            title = (
                "Hoàn thành bài chẩn đoán ngắn cho chủ đề được yêu cầu"
                if vietnamese
                else "Complete a short diagnostic quiz for the requested topic"
            )
            rationale = (
                "Chưa có quan sát học tập đáng tin cậy liên quan trực tiếp đến chủ đề được yêu cầu; cần chẩn đoán trước khi cá nhân hóa."
                if vietnamese
                else "No reliable learner observations directly match the requested topic; diagnose before personalizing."
            )
            concept = None
            evidence_ids = []
            confidence = 0.45
        else:
            title = (
                f"Chẩn đoán mức độ hiểu hiện tại về {target.title}"
                if vietnamese
                else f"Diagnose current understanding of {target.title}"
            )
            rationale = (
                (
                    f"Ước tính về {target.title} chưa đủ tin cậy "
                    f"({target.confidence:.0%} từ {target.attempts} lần quan sát)."
                )
                if vietnamese
                else (
                    f"The estimate for {target.title} is not reliable enough "
                    f"({target.confidence:.0%} from {target.attempts} observations)."
                )
            )
            concept = target.concept_key
            evidence_ids = target.source_ids
            confidence = min(0.8, 0.4 + profile.profile_confidence * 0.4)

        candidate = LearningActionCandidate(
            action_type=LearningActionType.DIAGNOSTIC_QUIZ,
            title=title,
            concept_key=concept,
            priority_score=0.9,
            expected_benefit=0.65,
            estimated_minutes=minutes,
            difficulty="foundation",
            rationale_summary=rationale,
            evidence_ids=evidence_ids,
        )
        return LearningDecision(
            primary_action=candidate,
            alternatives=[],
            confidence=round(confidence, 4),
            rationale_summary=rationale,
            profile_confidence=profile.profile_confidence,
            algorithm_version=self.diagnostic_version,
        )
