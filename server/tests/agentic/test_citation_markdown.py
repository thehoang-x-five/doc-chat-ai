"""Numeric programming examples are not evidence citations."""
import pytest

from app.services.agentic.citation_markers import citation_indices, remap_citation_markers, strip_citation_markers


@pytest.mark.parametrize("sample", [
    "Use `[8, 9, 10]` for the input.",
    "Use ``values[1]`` and `[1]`.",
    "```python\nvalues = [1, 2, 3]\nprint(values[1])\n```",
    "~~~python\nvalues = [1, 2]\n~~~",
    "    values = [1, 2]\n    print(values[1])\n",
    "Read [1](https://example.test/source) and ![2](image.png).",
    r"Escaped \[1] is not a source.",
    '<span title="[1]">code</span>',
    "> ```python\n> numbers = [1, 2]\n> ```\n",
])
def test_code_links_and_escaped_text_are_preserved(sample):
    assert citation_indices(sample) == set()
    assert strip_citation_markers(sample) == sample
    assert remap_citation_markers(sample, {1: 7, 2: 8}) == sample


def test_rewrite_only_prose_and_keep_unicode_line_endings():
    sample = "Nguồn [2].\r\n\r\n```python\r\nnums = [1, 2]\r\n```\r\nDùng `nums[1]` [1, 2]."
    assert citation_indices(sample) == {1, 2}
    assert remap_citation_markers(sample, {2: 1}) == "Nguồn [1].\r\n\r\n```python\r\nnums = [1, 2]\r\n```\r\nDùng `nums[1]` [1]."


def test_invalid_prose_citation_remains_detectable():
    assert citation_indices("Code `[99]`, but unsupported assertion [99].") == {99}
