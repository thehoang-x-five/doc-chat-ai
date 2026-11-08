"""Golden counterexamples for budget allocation and timestamp publication."""
import pytest

from app.services.core.context_budget import ContextBudgetManager
from app.services.documents.document_cleaner import DocumentCleaner, parse_timestamp_seconds


@pytest.mark.parametrize("maximum,query_chars", [(8000, 28000), (3000, 10000), (1000, 3200), (100, 200)])
def test_chunks_cannot_spend_reserved_query_or_prompt_budget(maximum, query_chars):
    manager = ContextBudgetManager(maximum)
    query = "q" * query_chars
    result = manager.allocate_context(query, ["m" * 80], ["c" * 1200] * 12, ["h" * 40] * 12)
    reserve = min(500, max(50, int(maximum * 0.1)))
    assert result.total_tokens <= max(0, maximum - manager._estimate_tokens(query) - reserve)
    assert result.total_tokens == sum(manager._estimate_tokens(x) for x in result.memory + result.chunks + result.history)


def test_exhausted_query_budget_selects_no_optional_context():
    result = ContextBudgetManager(1000).allocate_context("q" * 6000, ["memory"], ["chunk"], ["history"])
    assert result.memory == result.chunks == result.history == []
    assert result.total_tokens == 0


@pytest.mark.parametrize("text", ["[00:07] First\n[00:02] Earlier", "[00:99] Invalid seconds", "[01:99:00] Invalid minutes"])
def test_invalid_or_reversed_transcript_fails_before_publication(text):
    with pytest.raises(ValueError, match="timestamp"):
        DocumentCleaner().media_segments(text)


@pytest.mark.parametrize("text", ["00:60", "01:60:00", "-01:00", "not-time"])
def test_timestamp_component_ranges_are_validated(text):
    assert parse_timestamp_seconds(text) is None


def test_ordered_and_equal_timestamps_preserve_text_and_original_sequence():
    blocks = DocumentCleaner().media_segments("[00:02] First\n[00:02] Same instant\n[01:01] Last")
    assert [b["text"] for b in blocks] == ["First", "Same instant", "Last"]
    assert [b["timestamp_start"] for b in blocks] == [2, 2, 61]
    assert [b.get("timestamp_end") for b in blocks] == [2, 61, None]
