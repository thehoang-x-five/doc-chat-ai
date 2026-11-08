"""Sentence-aware shot boundaries must preserve the entire spoken source."""

import pytest

from app.services.study.study_lesson_shots import narration_parts


@pytest.mark.parametrize("sentences", [
    ["A small step follows the curve.", "The estimate improves with the additional feature.",
     "However, more features can also overfit the observations."],
    ["Mô hình khớp dữ liệu ban đầu.", "Có vẻ thêm nhiều đặc trưng sẽ tốt hơn.",
     "Tuy nhiên, quá nhiều đặc trưng có thể gây quá khớp."],
    ["The source uses x = 2.5 to describe the example.", "The second example preserves y = 3.75.",
     "Neither decimal is a sentence boundary inside its expression."],
])
def test_narration_parts_keep_complete_sentences_when_shot_count_allows(sentences):
    text = " ".join(sentences)
    assert narration_parts({"narration": text}, 3) == sentences


def test_narration_parts_keep_qualifier_with_its_claim():
    sentences = [
        "Naively, it may seem that adding more features is always better.",
        "However, adding too many features introduces the danger of overfitting.",
    ]
    assert narration_parts({"narration": " ".join(sentences)}, 2) == sentences


@pytest.mark.parametrize("count", [1, 2, 3, 5, 12])
def test_narration_parts_preserve_every_word_and_count_with_uneven_sentences(count):
    text = "One short sentence. " + "a considerably longer sentence with several important words " * 8 + ". End."
    parts = narration_parts({"narration": text}, count)
    assert len(parts) == count
    assert all(part.strip() for part in parts)
    assert " ".join(parts) == " ".join(text.split())


def test_narration_parts_prefer_clause_boundaries_if_too_few_sentences():
    text = "Start with selected data; next fit the supported model; finally review the source evidence."
    assert narration_parts({"narration": text}, 3) == [
        "Start with selected data;", "next fit the supported model;", "finally review the source evidence.",
    ]


def test_narration_parts_reject_insufficient_text_without_duplicating_it():
    with pytest.raises(ValueError, match="too short"):
        narration_parts({"narration": "Only words"}, 3)
