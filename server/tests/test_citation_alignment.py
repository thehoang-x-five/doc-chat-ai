import pytest

from app.services.quality.citation_alignment import (
    align_answer_to_citations,
    needs_crosslingual_alignment,
)
from app.services.quality.result_validator import ResultValidator, ValidationStatus


def _embed(texts):
    vectors = []
    for text in texts:
        lower = text.casefold()
        vectors.append([
            float("iris" in lower),
            float("50" in lower or "150" in lower),
            float("layer" in lower or "lớp" in lower),
        ])
    return vectors


def test_alignment_detects_english_sources_with_sparse_ocr_accents():
    answer = "Bộ Iris có ba lớp, mỗi lớp có 50 mẫu [1]."
    sources = [{"content": "The Iris dataset has 3 classes with 50 instances each. Đ"}]
    assert needs_crosslingual_alignment(answer, sources)


def test_alignment_accepts_simple_derived_count_but_rejects_fabricated_count():
    sources = [{"content": "The Iris dataset contains 3 classes of 50 instances each."}]
    supported = align_answer_to_citations(
        "Iris gồm 3 lớp, mỗi lớp 50 mẫu, tổng cộng 150 mẫu [1].", sources, embed=_embed,
    )
    fabricated = align_answer_to_citations(
        "Iris gồm 3 lớp, mỗi lớp 50 mẫu, tổng cộng 170 mẫu [1].", sources, embed=_embed,
    )
    assert supported is not None and supported.numeric_mismatches == 0
    assert fabricated is not None and fabricated.numeric_mismatches == 1
    assert fabricated.score == 0.0


def test_alignment_checks_only_cited_source():
    sources = [
        {"content": "The Iris dataset contains 3 classes of 50 instances each."},
        {"content": "Another dataset has 170 instances."},
    ]
    result = align_answer_to_citations("Iris có 170 mẫu [1].", sources, embed=_embed)
    assert result is not None and result.numeric_mismatches == 1


@pytest.mark.asyncio
async def test_validator_uses_alignment_without_changing_lexical_mode():
    validator = ResultValidator()
    sources = [{"content": "Iris has 3 classes of 50 instances each."}]
    aligned = await validator.validate(
        "Iris có bao nhiêu mẫu?", "Iris có 150 mẫu [1].", sources,
        evidence_alignment=0.8,
    )
    lexical = await validator.validate("Iris có bao nhiêu mẫu?", "Iris có 150 mẫu [1].", sources)
    assert aligned.metadata["grounding_method"] == "crosslingual_citation_alignment"
    assert lexical.metadata["grounding_method"] == "lexical_overlap"
    assert aligned.status != ValidationStatus.FAIL
