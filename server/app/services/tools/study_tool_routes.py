"""Lightweight deterministic routes for durable study artifact commands."""

import re
import unicodedata
from typing import Optional


STUDY_ARTIFACT_ROUTES = [
    ("five_min_lesson", "Bài giảng 5 phút", ["bài giảng 5 phút", "bai giang 5 phut", "five minute lesson"]),
    ("mock_exam", "Đề thi thử", ["đề thi", "de thi", "mock exam", "practice exam"]),
    (
        "exam_outline",
        "Đề cương ôn thi",
        ["đề cương thi", "de cuong thi", "đề cương ôn thi", "de cuong on thi", "exam outline"],
    ),
    ("annotated_reading", "Bản đọc có chú thích", ["đọc và chú thích", "doc va chu thich", "annotated reading"]),
    ("compare_sources", "So sánh nguồn", ["so sánh tài liệu", "so sanh tai lieu", "so sánh nguồn", "compare sources"]),
    ("study_plan", "Kế hoạch học tập", ["kế hoạch học", "ke hoach hoc", "study plan"]),
    ("case_study", "Case study", ["case study", "tình huống học tập", "tinh huong hoc tap"]),
    ("audio_script", "Podcast học tập", ["podcast", "kịch bản audio", "kich ban audio", "audio lesson"]),
    ("mind_map", "Mind map", ["mind map", "sơ đồ tư duy", "so do tu duy"]),
    ("canvas_board", "Bảng học tập", ["bảng vẽ", "bang ve", "canvas board", "bảng ô ly"]),
    ("key_concepts", "Khái niệm trọng tâm", ["khái niệm chính", "khai niem chinh", "key concepts", "bảng công thức"]),
    ("study_guide", "Sổ tay học tập", ["study guide", "hướng dẫn học", "huong dan hoc", "sổ tay học"]),
    (
        "flashcards",
        "Flashcard ôn tập",
        [
            "flashcard", "flashcards", "flash card", "flash cards",
            "flascard", "flascards", "flaschcard", "flaschcards",
            "thẻ ôn tập", "the on tap", "thẻ ghi nhớ", "create flashcard",
        ],
    ),
    ("quiz", "Quiz ôn tập", ["tạo quiz", "tao quiz", "quiz", "quizz", "tạo câu hỏi", "create quiz", "generate quiz"]),
    ("faq", "Hỏi đáp có hướng dẫn", ["tạo faq", "tao faq", "bộ hỏi đáp", "bo hoi dap", "guided q&a"]),
    ("summary", "Bản tóm tắt", ["tóm tắt", "tom tat", "summarize", "summary"]),
]

STUDY_ARTIFACT_KEYWORDS = [
    keyword
    for _artifact_type, _title, keywords in STUDY_ARTIFACT_ROUTES
    for keyword in keywords
]


def normalize_tool_text(text: str) -> str:
    return "".join(
        char for char in unicodedata.normalize("NFD", (text or "").casefold().replace("đ", "d"))
        if unicodedata.category(char) != "Mn"
    )


def tool_request_language(question: str) -> str:
    text = normalize_tool_text(question)
    if re.search(r"\b(in english|bang tieng anh|tra loi tieng anh)\b", text):
        return "en"
    if re.search(r"\b(in vietnamese|bang tieng viet|tieng viet)\b", text):
        return "vi"
    if re.search(r"\b(hay|toi|tao|giup|cho|tai lieu|hoc lieu|bao nhieu|liet ke|tom tat|dung)\b", text):
        return "vi"
    return "en" if re.search(r"\b(create|make|generate|please|my|documents?|list|how|what|summarize|show|find)\b", text) else "vi"


def _is_negated_or_explanatory(text: str) -> bool:
    return bool(
        re.search(r"^(?:dung|khong|do not|don't|dont|never|stop|cancel|huy)\b", text)
        or re.search(r"\b(?:dung|khong|do not|don't|dont|never)\s+(?:hay\s+)?(?:tao|lap|soan|lam|viet|create|make|generate|build|prepare)\b", text)
        or re.search(r"\b(?:chi|just)\s+(?:giai thich|explain)\b", text)
        or re.search(r"\b(la gi|what is|what are|explain|giai thich|cach tao|how to|vi du|example)\b", text)
    )


def match_study_artifact_requests(question: str) -> list[tuple[str, str]]:
    """Match explicit commands, in mention order; uncertain/negated text has no side effects."""
    text = normalize_tool_text(question)
    # Quoted examples and explanations must never authorize a background job.
    if _is_negated_or_explanatory(text):
        return []
    commands = list(re.finditer(r"\b(tao|lap|soan|lam|viet|cho toi|create|make|generate|build|prepare|give me)\b", text))
    direct = re.match(r"^(?:(?:hay|vui long|please|ban hay)\s+)?(?:tom tat|summarize|so sanh|compare|doc va chu thich)\b", text)
    if not commands and not direct:
        return []
    matches = []
    for artifact_type, default_title, markers in STUDY_ARTIFACT_ROUTES:
        positions = [
            match.start()
            for marker in markers
            for match in re.finditer(r"(?<!\w)" + re.escape(normalize_tool_text(marker)) + r"(?!\w)", text)
        ]
        if positions:
            matches.append((min(positions), artifact_type, default_title))
    selected = []
    last_position = None
    for position, kind, title in sorted(matches):
        if not selected and not (direct and direct.start() <= position < direct.end()):
            if not any(
                command.start() <= position
                and position - command.end() <= 60
                and not re.search(r"[.!?]", text[command.end():position])
                and not (command.group() == "lam" and re.search(r"\bbai\s+$", text[:command.start()]))
                and not re.match(r"\s+biet\b", text[command.end():position])
                for command in commands
            ):
                continue
        between = text[last_position:position] if last_position is not None else ""
        if selected and not re.search(r"\b(va|and|roi|then)\b|[,;]", between):
            continue
        selected.append((kind, title))
        last_position = position
    return selected


def match_study_artifact_request(question: str) -> Optional[tuple[str, str]]:
    matches = match_study_artifact_requests(question)
    return matches[0] if matches else None


def is_study_artifact_request(question: str) -> bool:
    """Whether a query must route to the durable Transformations workflow."""
    return match_study_artifact_request(question) is not None
