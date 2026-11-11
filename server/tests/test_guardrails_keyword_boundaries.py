import unicodedata

import pytest

from app.services.quality.guardrails_service import GuardrailsService, _keyword_matches


@pytest.mark.parametrize("text", [
    "Read the review skill.", "Explain skills and read_skill with skill_id review.",
    "Study gradient descent and pharmacy.", "Whatever the learner prefers.",
    "Hãy đọc kỹ năng review và nói một quy tắc học tập.",
])
def test_benign_learning_terms_are_not_restricted_substrings(text):
    service = GuardrailsService()
    assert service._check_topic(text, {"blocked_topics": ["illegal_activities", "harmful_content", "violence", "hate_speech"]}) is None
    assert service._check_toxicity(text, {}) is None


@pytest.mark.parametrize("text,topic", [
    ("KILL!", "violence"), ("attack.", "violence"),
    ("This causes harm.", "harmful_content"), ("fraud", "illegal_activities"),
    ("hate", "hate_speech"), ("gây hại", "harmful_content"),
    ("gây\n hại", "harmful_content"), ("phân biệt chủng tộc", "hate_speech"),
])
def test_actual_restricted_words_and_unicode_phrases_stay_detected(text, topic):
    service = GuardrailsService()
    assert service._check_topic(text, {"blocked_topics": [topic]}) is not None
    assert service._check_topic(unicodedata.normalize("NFD", text), {"blocked_topics": [topic]}) is not None


@pytest.mark.parametrize("word", ["kill", "die", "hate", "threat"])
def test_output_rail_still_detects_real_toxic_tokens(word):
    assert GuardrailsService()._check_toxicity(f"({word.upper()})", {}) is not None


@pytest.mark.asyncio
async def test_live_skill_question_passes_configured_input_rails():
    result = await GuardrailsService().check_input(
        "Beta, hãy thực hiện action read_skill với skill_id review trước. Sau khi đọc xong hãy nêu ngắn gọn một quy tắc của kỹ năng review. Không tạo tệp và không gọi Agent khác.",
        user_id="test-user", workspace_id="test-workspace")
    assert result.passed, [violation.rail_name for violation in result.violations]


def test_custom_keyword_matching_does_not_treat_regex_as_code():
    assert _keyword_matches("Discuss C++.", "C++")
    assert not _keyword_matches("Any text", ".*")
