"""Lightweight deterministic routes for durable study artifact commands."""

from typing import Optional


STUDY_ARTIFACT_ROUTES = [
    ("five_min_lesson", "Bài giảng 5 phút", ["bài giảng 5 phút", "bai giang 5 phut", "five minute lesson"]),
    ("mock_exam", "Đề thi thử", ["đề thi", "de thi", "mock exam", "practice exam"]),
    ("exam_outline", "Đề cương ôn thi", ["đề cương thi", "de cuong thi", "exam outline"]),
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


def match_study_artifact_request(question: str) -> Optional[tuple[str, str]]:
    """Return the artifact type/title for an explicit study command."""
    question_lower = (question or "").casefold()
    for artifact_type, default_title, markers in STUDY_ARTIFACT_ROUTES:
        if any(marker.casefold() in question_lower for marker in markers):
            return artifact_type, default_title
    return None


def is_study_artifact_request(question: str) -> bool:
    """Whether a query must route to the durable Transformations workflow."""
    return match_study_artifact_request(question) is not None
