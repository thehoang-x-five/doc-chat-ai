"""Semantic context compression must never download resources during a query."""
from unittest.mock import Mock

import pytest

from app.services.rag_patterns.patterns.optimization import semantic


def test_missing_local_nltk_uses_fallback_without_download(monkeypatch):
    import nltk

    download = Mock(side_effect=AssertionError("runtime downloads forbidden"))
    monkeypatch.setattr(nltk, "download", download)
    monkeypatch.setattr(semantic, "NLTK_AVAILABLE", True)
    monkeypatch.setattr(semantic, "sent_tokenize", Mock(side_effect=LookupError("missing local tokenizer")))
    splitter = semantic.SentenceSplitter()
    assert not splitter.use_nltk
    assert [s.text for s in splitter.split("Train Iris. Evaluate Iris.")] == ["Train Iris.", "Evaluate Iris."]
    download.assert_not_called()


@pytest.mark.parametrize("text,expected", [
    ("Huấn luyện Iris. Đánh giá Iris! Ôn tập tiếp.", ["Huấn luyện Iris.", "Đánh giá Iris!", "Ôn tập tiếp."]),
    ("Dr. Smith dùng 3.14 điểm. Đúng rồi.", ["Dr. Smith dùng 3.14 điểm.", "Đúng rồi."]),
    ("Iris có e.g. một ví dụ. Tiếp theo.", ["Iris có e.g. một ví dụ.", "Tiếp theo."]),
])
def test_offline_sentence_offsets_and_spelling_are_preserved(monkeypatch, text, expected):
    monkeypatch.setattr(semantic, "NLTK_AVAILABLE", False)
    sentences = semantic.SentenceSplitter().split(text, chunk_id=7)
    assert [s.text for s in sentences] == expected
    assert all(text[s.start_pos:s.end_pos] == s.text and s.chunk_id == 7 for s in sentences)


def test_available_local_tokenizer_remains_enabled(monkeypatch):
    tokenize = Mock(return_value=["Train Iris.", "Evaluate Iris."])
    monkeypatch.setattr(semantic, "NLTK_AVAILABLE", True)
    monkeypatch.setattr(semantic, "sent_tokenize", tokenize)
    splitter = semantic.SentenceSplitter()
    assert splitter.use_nltk
    assert len(splitter.split("Train Iris. Evaluate Iris.")) == 2
    assert tokenize.call_count == 2
