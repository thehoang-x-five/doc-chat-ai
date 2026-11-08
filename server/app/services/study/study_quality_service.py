"""Deterministic quality gates and evidence mapping for study artifacts."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any, Iterable


@dataclass
class StudyQualityReport:
    status: str
    score: float
    structure_score: float
    grounding_score: float
    completeness_score: float
    warnings: list[str] = field(default_factory=list)
    failures: list[str] = field(default_factory=list)
    evidence_map: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class StudyArtifactQualityService:
    """Validate output contracts without another expensive LLM call."""

    @staticmethod
    def narration_matches_language(text: str, language: str) -> bool:
        """Reject predominantly English narration labeled Vietnamese and vice versa."""
        words = re.findall(r"[A-Za-zÀ-ỹ]+", text.casefold())
        accented = sum(bool(re.search(r"[ăâđêôơưà-ỹ]", word)) for word in words)
        vietnamese_connectors = sum(
            word in {"và", "của", "trong", "những", "được", "các", "với", "một", "cho", "từ", "khi", "để", "này", "như", "là", "có", "không"}
            for word in words
        )
        vietnamese_prose = accented >= max(3, len(words) // 6) and vietnamese_connectors >= 2
        return vietnamese_prose if language == "vi" else not vietnamese_prose

    @staticmethod
    def scene_text_matches_language(scene: dict[str, Any], language: str) -> bool:
        """Check the spoken script and all scene text shown on lesson frames."""
        narration = str(scene.get("narration") or "").strip()
        if not narration or not StudyArtifactQualityService.narration_matches_language(narration, language):
            return False
        labels = [scene.get("title"), scene.get("message"), *(scene.get("bullets") or [])]
        for value in labels:
            words = re.findall(r"[A-Za-zÀ-ỹ]+", str(value or "").casefold())
            if len(words) < 3:
                continue  # Short technical names can be shared across languages.
            has_vietnamese = bool(re.search(r"[ăâđêôơưà-ỹ]", " ".join(words)))
            if language == "vi" and not has_vietnamese:
                return False
            if language == "en" and has_vietnamese:
                return False
        return True

    REQUIRED_MARKER_GROUPS: dict[str, tuple[tuple[str, ...], ...]] = {
        "study_guide": (
            ("muc tieu hoc tap", "learning objectives"),
            ("noi dung cot loi", "core content"),
            ("tu kiem tra", "self-check"),
            ("checklist", "completion checklist"),
        ),
        "faq": (
            ("goi y", "hint"),
            ("dap an", "answer"),
            ("giai thich sau", "deep explanation"),
            ("vi du", "example"),
        ),
        "mock_exam": (
            ("phan i", "part i"),
            ("phan ii", "part ii"),
            ("dap an", "answer key"),
        ),
        "study_plan": (
            ("ngay", "day"),
            ("muc tieu", "objective"),
            ("thoi luong", "duration"),
        ),
        "audio_script": (
            ("giang vien", "instructor"),
            ("nguoi hoc", "learner"),
        ),
        "five_min_lesson": (
            ("canh", "scene"),
            ("thoi luong", "duration"),
            ("loi dan", "narration"),
        ),
        "compare_sources": (
            ("dong thuan", "agreement"),
            ("khac biet", "differences", "conflicts"),
            ("ket luan", "learning conclusion"),
        ),
        "case_study": (
            ("boi canh", "context"),
            ("nhiem vu", "task"),
            ("goi y", "hint"),
        ),
        "annotated_reading": (
            ("trich", "excerpt", "quote"),
            ("chu thich", "annotation"),
            ("vi sao quan trong", "why it matters"),
        ),
        "exam_outline": (
            ("chu de", "topic"),
            ("uu tien", "priority"),
            ("trong so", "weight"),
            ("cach on", "review method"),
        ),
    }

    @classmethod
    def validate(
        cls,
        artifact_type: str,
        output: Any,
        source_chunks: list[dict[str, Any]],
        requested_count: int | None = None,
    ) -> StudyQualityReport:
        if artifact_type == "quiz":
            return cls._validate_quiz(output.questions_json or [], source_chunks, requested_count)
        if artifact_type == "flashcards":
            return cls._validate_flashcards(output.cards_json or [], source_chunks, requested_count)
        return cls._validate_markdown(
            artifact_type,
            output.content_markdown or "",
            source_chunks,
            (output.meta_json or {}).get("render_payload") or {},
            str((output.meta_json or {}).get("output_language") or ""),
            str((output.meta_json or {}).get("prompt") or ""),
        )

    @classmethod
    def _validate_quiz(
        cls,
        questions: list[dict[str, Any]],
        source_chunks: list[dict[str, Any]],
        requested_count: int | None,
    ) -> StudyQualityReport:
        failures: list[str] = []
        warnings: list[str] = []
        expected = requested_count or len(questions)
        if len(questions) < min(3, expected):
            failures.append("Quiz has fewer than three valid questions.")
        if len(questions) < expected:
            warnings.append(f"Quiz returned {len(questions)}/{expected} requested questions.")

        normalized_questions: set[str] = set()
        valid = 0
        for index, question in enumerate(questions):
            text = str(question.get("question") or "").strip()
            options = [str(option).strip() for option in question.get("options") or []]
            answer = question.get("correct_index")
            key = cls._normalize(text)
            if not text or len(options) != 4 or not isinstance(answer, int) or not 0 <= answer < 4:
                failures.append(f"Question {index + 1} violates the four-option answer contract.")
                continue
            if len({cls._normalize(option) for option in options}) != 4:
                failures.append(f"Question {index + 1} contains duplicate options.")
                continue
            if key in normalized_questions:
                failures.append(f"Question {index + 1} duplicates another question.")
                continue
            normalized_questions.add(key)
            valid += 1

        structure = valid / max(1, len(questions))
        evidence = cls._evidence_map(
            [str(question.get("question") or "") + " " + str(question.get("explanation") or "") for question in questions],
            source_chunks,
        )
        grounding = cls._evidence_score(evidence, source_chunks)
        completeness = min(1.0, len(questions) / max(1, expected))
        return cls._report(structure, grounding, completeness, warnings, failures, evidence)

    @classmethod
    def _validate_flashcards(
        cls,
        cards: list[dict[str, Any]],
        source_chunks: list[dict[str, Any]],
        requested_count: int | None,
    ) -> StudyQualityReport:
        failures: list[str] = []
        warnings: list[str] = []
        expected = requested_count or len(cards)
        fronts: set[str] = set()
        valid = 0
        for index, card in enumerate(cards):
            front = str(card.get("front") or "").strip()
            back = str(card.get("back") or "").strip()
            key = cls._normalize(front)
            if not front or not back:
                failures.append(f"Flashcard {index + 1} has an empty side.")
                continue
            if key in fronts:
                failures.append(f"Flashcard {index + 1} duplicates another card.")
                continue
            fronts.add(key)
            valid += 1
        if len(cards) < expected:
            warnings.append(f"Flashcards returned {len(cards)}/{expected} requested cards.")

        evidence = cls._evidence_map(
            [str(card.get("front") or "") + " " + str(card.get("back") or "") for card in cards],
            source_chunks,
        )
        return cls._report(
            valid / max(1, len(cards)),
            cls._evidence_score(evidence, source_chunks),
            min(1.0, len(cards) / max(1, expected)),
            warnings,
            failures,
            evidence,
        )

    @classmethod
    def _validate_markdown(
        cls,
        artifact_type: str,
        content: str,
        source_chunks: list[dict[str, Any]],
        render_payload: dict[str, Any],
        output_language: str,
        instruction: str = "",
    ) -> StudyQualityReport:
        failures: list[str] = []
        warnings: list[str] = []
        plain = cls._normalize(content)
        if len(content.strip()) < 120:
            failures.append("Generated artifact is too short to be useful.")
        if not render_payload or not render_payload.get("kind"):
            failures.append("Artifact renderer payload is missing.")

        marker_groups = cls.REQUIRED_MARKER_GROUPS.get(artifact_type, ())
        if artifact_type == "annotated_reading" and len(re.findall(r"^>\s*\S", content, re.MULTILINE)) >= 2:
            # The canonical prompt uses blockquotes, not a literal "excerpt" label.
            # The renderer contract still requires two excerpts with annotations.
            marker_groups = tuple(group for group in marker_groups if group != ("trich", "excerpt", "quote"))
        matched_groups = [
            aliases
            for aliases in marker_groups
            if any(cls._normalize(alias) in plain for alias in aliases)
        ]
        if marker_groups and len(matched_groups) < len(marker_groups):
            missing = [
                aliases[0]
                for aliases in marker_groups
                if not any(cls._normalize(alias) in plain for alias in aliases)
            ]
            failures.append("Artifact is missing required sections: " + ", ".join(missing))

        sections = cls._markdown_sections(content)
        evidence = cls._evidence_map(sections, source_chunks)
        structure = 1.0 if not marker_groups else len(matched_groups) / len(marker_groups)
        if len(sections) < 2 and artifact_type not in {"summary", "key_concepts"}:
            warnings.append("Artifact has limited section structure.")
            structure = min(structure, 0.65)
        contract_score = cls._validate_render_contract(
            artifact_type,
            render_payload,
            failures,
            warnings,
            output_language,
        )
        if artifact_type == "exam_outline":
            requested_range = re.search(
                r"(?<!\d)(\d{1,2})\s*(?:[-\u2013\u2014]|to|đến)\s*(\d{1,2})\s*(?:chủ\s+đề|topics?)\b",
                instruction, re.IGNORECASE,
            )
            if requested_range:
                lower, upper = map(int, requested_range.groups())
                actual = len((render_payload.get("exam_outline") or {}).get("topics") or [])
                if 1 <= lower <= upper <= 20 and not lower <= actual <= upper:
                    failures.append(f"Exam outline must honor the requested topic range {lower}-{upper}; received {actual}.")
                    contract_score = min(contract_score, 0.35)
        structure = min(structure, contract_score)
        return cls._report(
            structure,
            cls._evidence_score(evidence, source_chunks),
            1.0 if len(content.strip()) >= 300 else 0.7,
            warnings,
            failures,
            evidence,
        )

    @staticmethod
    def _validate_render_contract(
        artifact_type: str,
        payload: dict[str, Any],
        failures: list[str],
        warnings: list[str],
        output_language: str,
    ) -> float:
        """Check the persisted renderer contract used by ArtifactViewer."""
        if not payload:
            return 0.0

        score = 1.0
        if artifact_type == "mind_map":
            nodes = payload.get("nodes") or []
            roots = [node for node in nodes if not node.get("parent_id")]
            branches = [node for node in nodes if int(node.get("depth") or 0) == 1]
            if len(roots) != 1 or len(branches) < 3:
                failures.append("Mind map must contain one root and at least three main branches.")
                score = 0.35
        elif artifact_type == "canvas_board":
            columns = payload.get("columns") or []
            if len(columns) < 2 or not all(column.get("cards") for column in columns):
                failures.append("Canvas board must contain at least two non-empty columns.")
                score = 0.35
        elif artifact_type == "compare_sources":
            comparison = payload.get("comparison") or {}
            if len(comparison.get("headers") or []) < 3 or len(comparison.get("rows") or []) < 3:
                failures.append("Source comparison must contain a multi-source matrix with at least three criteria.")
                score = 0.35
        elif artifact_type == "annotated_reading":
            annotations = payload.get("annotations") or []
            valid = [item for item in annotations if item.get("excerpt") and item.get("annotation")]
            if len(valid) < 2:
                failures.append("Annotated reading must contain at least two excerpts with annotations.")
                score = 0.35
        elif artifact_type == "audio_script":
            turns = ((payload.get("podcast") or {}).get("turns") or [])
            speakers = {turn.get("speaker") for turn in turns}
            if len(turns) < 4 or len(speakers) < 2:
                failures.append("Podcast must contain a real two-speaker dialogue with at least four turns.")
                score = 0.35
        elif artifact_type == "study_plan":
            schedule = payload.get("study_schedule") or {}
            days = schedule.get("days") or []
            if len(days) < 3:
                failures.append("Study plan must contain at least three structured study days.")
                score = 0.35
            elif any(int(day.get("duration_minutes") or 0) <= 0 for day in days):
                failures.append("Every study day must have a positive numeric duration.")
                score = 0.35
        elif artifact_type == "exam_outline":
            outline = payload.get("exam_outline") or {}
            topics = outline.get("topics") or []
            if len(topics) < 3:
                failures.append("Exam outline must contain at least three structured topics.")
                score = 0.35
            if topics and int(outline.get("total_weight") or 0) != 100:
                warnings.append("Exam outline topic weights do not total 100 percent.")
                score = min(score, 0.7)
        elif artifact_type == "five_min_lesson":
            lesson = payload.get("lesson_video") or {}
            scenes = lesson.get("scenes") or lesson.get("slides") or []
            duration = int(lesson.get("total_seconds") or 0)
            language = output_language.lower()
            if language in {"vi", "en"}:
                wrong_language = [
                    index + 1 for index, scene in enumerate(scenes)
                    if not StudyArtifactQualityService.scene_text_matches_language(scene, language)
                ]
                if wrong_language:
                    failures.append(
                        f"Lesson narration or visible scene text does not match requested language {language} "
                        f"in scenes {wrong_language}."
                    )
                    score = min(score, 0.35)
            if not 6 <= len(scenes) <= 8:
                failures.append("Five-minute lesson must contain six to eight scenes.")
                score = 0.35
            if not 240 <= duration <= 360:
                warnings.append("Five-minute lesson duration is outside the four-to-six-minute product range.")
                score = min(score, 0.7)
            spoken_words = sum(len(str(scene.get("narration") or "").split()) for scene in scenes)
            short_scenes = [
                index + 1 for index, scene in enumerate(scenes)
                if len(str(scene.get("narration") or "").split())
                < int(1.6 * int(scene.get("duration_seconds") or 40))
            ]
            if spoken_words < max(480, 2 * duration) or short_scenes:
                failures.append(
                    "Lesson narration is too short for the claimed duration: "
                    f"{spoken_words} spoken words; need at least {max(480, 2 * duration)} overall "
                    "and 1.6 words per planned second in every scene. "
                    f"Short scenes: {short_scenes}."
                )
                score = min(score, 0.35)
        elif artifact_type == "mock_exam":
            questions = ((payload.get("exam") or {}).get("questions") or [])
            if len(questions) < 3:
                failures.append("Mock exam must contain at least three parsed questions.")
                score = 0.35
            elif any(not (question.get("correct_option") or question.get("explanation")) for question in questions):
                failures.append("Every mock-exam question must have an answer or scoring guide.")
                score = 0.35
        elif artifact_type == "faq":
            questions = payload.get("explanations") or []
            if isinstance(questions, dict):
                questions = questions.get("items") or []
            if len(questions) < 3:
                failures.append("Guided Q&A must contain at least three parsed questions.")
                score = 0.35
            incomplete = [
                index + 1
                for index, question in enumerate(questions)
                if not all(
                    str(question.get(field) or "").strip()
                    for field in ("question", "hint", "answer", "explanation", "example")
                )
            ]
            if incomplete:
                failures.append(
                    "Guided Q&A items are missing question, hint, answer, explanation, or example: "
                    + ", ".join(str(index) for index in incomplete)
                )
                score = 0.35
        elif artifact_type == "case_study":
            case = payload.get("case") or {}
            if not case.get("context") or not case.get("tasks") or not case.get("hints"):
                failures.append("Case study must contain context, tasks, and progressive hints.")
                score = 0.35
        elif artifact_type == "key_concepts":
            sections = payload.get("sections") or []
            if len(sections) < 2:
                warnings.append("Key concepts have limited structure for study review.")
                score = min(score, 0.7)
        return score

    @staticmethod
    def _report(
        structure: float,
        grounding: float,
        completeness: float,
        warnings: list[str],
        failures: list[str],
        evidence: list[dict[str, Any]],
    ) -> StudyQualityReport:
        score = round(0.4 * structure + 0.35 * grounding + 0.25 * completeness, 4)
        if failures or score < 0.45:
            status = "fail"
        elif warnings or score < 0.7:
            status = "warning"
        else:
            status = "pass"
        return StudyQualityReport(
            status=status,
            score=score,
            structure_score=round(structure, 4),
            grounding_score=round(grounding, 4),
            completeness_score=round(completeness, 4),
            warnings=warnings,
            failures=failures,
            evidence_map=evidence,
        )

    @classmethod
    def _evidence_map(
        cls,
        sections: Iterable[str],
        source_chunks: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        if not source_chunks:
            return []
        mapped: list[dict[str, Any]] = []
        chunk_tokens = [cls._tokens(str(chunk.get("content") or "")) for chunk in source_chunks]
        for index, section in enumerate(sections):
            section_tokens = cls._tokens(section)
            if not section_tokens:
                continue
            ranked: list[tuple[float, int]] = []
            for chunk_index, tokens in enumerate(chunk_tokens):
                overlap = len(section_tokens & tokens) / max(1, len(section_tokens))
                ranked.append((overlap, chunk_index))
            overlap, best_index = max(ranked, default=(0.0, 0))
            supported = overlap >= 0.03
            chunk = source_chunks[best_index] if supported else {}
            mapped.append(
                {
                    "section_index": index,
                    "supported": supported,
                    "chunk_id": chunk.get("chunk_id"),
                    "document_id": chunk.get("document_id"),
                    "document_title": chunk.get("document_title"),
                    "page": chunk.get("page"),
                    "overlap": round(overlap, 4),
                }
            )
        return mapped

    @staticmethod
    def _evidence_score(evidence: list[dict[str, Any]], source_chunks: list[dict[str, Any]]) -> float:
        if not source_chunks:
            return 1.0
        if not evidence:
            return 0.0
        supported = [item for item in evidence if item.get("supported")]
        if not supported:
            return 0.0
        coverage = len(supported) / len(evidence)
        overlap = sum(float(item.get("overlap") or 0.0) for item in supported) / len(supported)
        return min(1.0, 0.65 * coverage + 0.35 * min(1.0, overlap * 3.0))

    @staticmethod
    def _markdown_sections(content: str) -> list[str]:
        parts = re.split(r"(?m)^#{1,6}\s+", content)
        return [part.strip() for part in parts if part.strip()]

    @staticmethod
    def _tokens(value: str) -> set[str]:
        return {
            token
            for token in re.findall(r"[\w]+", StudyArtifactQualityService._normalize(value), flags=re.UNICODE)
            if len(token) >= 3
        }

    @staticmethod
    def _normalize(value: str) -> str:
        import unicodedata

        normalized = unicodedata.normalize("NFKD", (value or "").replace("Đ", "D").replace("đ", "d"))
        return "".join(char for char in normalized if not unicodedata.combining(char)).casefold()
