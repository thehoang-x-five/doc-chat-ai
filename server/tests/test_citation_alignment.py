import pytest

from app.services.quality.citation_alignment import (
    align_answer_to_citations,
    needs_crosslingual_alignment,
    _semantic_text,
    _windows,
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


def test_alignment_normalizes_latex_and_recognizes_source_style_citations():
    embedded = []

    def embed(texts):
        embedded.extend(texts)
        return [[1.0, 0.0] for _ in texts]

    result = align_answer_to_citations(
        r"Tốc độ học $\alpha$ cập nhật $\theta_j$ [Source 1].",
        [{"content": "The learning rate α updates θ j."}], embed=embed,
    )
    assert result is not None and result.statement_count == 1
    assert all("\\alpha" not in text and "\\theta" not in text for text in embedded)
    assert all("α" in text and "θ" in text for text in embedded)
    assert _semantic_text(r"\theta_j - \alpha + 1") == "θ j - α + 1"


def test_number_must_match_a_source_number_not_a_substring():
    result = align_answer_to_citations(
        "Bộ Iris có 50 mẫu [1].", [{"content": "Iris has 150 samples."}], embed=_embed,
    )
    assert result is not None and result.numeric_mismatches == 1
    assert result.score == 0.0


def test_group_total_cannot_square_one_count_while_ignoring_the_other():
    result = align_answer_to_citations(
        "Có 3 lớp, mỗi lớp 50 mẫu, tổng cộng 2500 mẫu [1].",
        [{"content": "There are 3 classes of 50 samples each."}], embed=_embed,
    )
    assert result.numeric_mismatches == 1


@pytest.mark.parametrize("total,operands,source,expected", [
    (150, "50 + 50 + 50", "3 classes of 50 instances each", 0),
    (170, "50 + 50 + 50", "3 classes of 50 instances each", 1),
    (150, "50 + 50 + 50", "2 classes of 50 instances each", 1),
    (150, "50 + 50 + 50", "50 instances in one group", 1),
    (153, "51 + 51 + 51", "3 classes of 50 instances each", 1),
])
def test_explicit_table_total_requires_cited_group_multiplicity(total, operands, source, expected):
    result = align_answer_to_citations(
        f"| Total | {total} ({operands}) [1] |", [{"content": source}], embed=_embed,
    )
    assert result.numeric_mismatches == expected


def test_chunked_json_keeps_field_values_as_semantic_windows():
    content = '"description": "A dataset with various metadata.",\n\n"num_instances": 240,\n\n"num_features": 7,'
    windows = _windows(content)
    assert '"num_instances": 240,' in windows
    assert '"num_features": 7,' in windows
    assert all(window in content or window == content.replace("\n", " ") for window in windows[1:])
    result = align_answer_to_citations("Dữ liệu có 250 mẫu [1].", [{"content": content}], embed=_embed)
    assert result.numeric_mismatches == 1


def test_checklist_structure_count_does_not_require_a_source_number():
    sources = [{"content": "Train the Iris model, then evaluate it."}]
    answer = "Checklist 2 bước cho Iris:\n1. Huấn luyện Iris [1].\n2. Đánh giá Iris [1]."
    result = align_answer_to_citations(answer, sources, embed=_embed)
    assert result.statement_count == 2
    assert result.numeric_mismatches == 0
    wrong_count = align_answer_to_citations(answer.replace("2 bước", "3 bước"), sources, embed=_embed)
    assert wrong_count.numeric_mismatches == 1


@pytest.mark.parametrize("count,quantity,ordinals,expected", [
    (2, "", (1, 2), 0),
    (3, "", (1, 2), 1),
    (2, "170 mẫu", (1, 2), 1),
    (2, "", (1, 1), 1),
])
def test_cited_checklist_count_is_structure_only_when_the_list_matches(count, quantity, ordinals, expected):
    answer = (
        f"Checklist {count} bước để đánh giá Iris {quantity} [1]:\n"
        f"{ordinals[0]}. Huấn luyện Iris [1].\n"
        f"{ordinals[1]}. Đánh giá Iris [1]."
    )
    result = align_answer_to_citations(
        answer, [{"content": "Train and evaluate Iris with 150 samples."}],
        embed=lambda texts: [[1.0, 0.0] for _ in texts],
    )
    assert result.numeric_mismatches == expected


def test_uncited_checklist_header_cannot_hide_a_factual_quantity():
    result = align_answer_to_citations(
        "Checklist 2 bước đánh giá Iris với 170 mẫu:\n"
        "1. Huấn luyện Iris [1].\n2. Đánh giá Iris [1].",
        [{"content": "Train and evaluate Iris with 150 samples."}], embed=_embed,
    )
    assert result.numeric_mismatches == 1


def test_step_ordinals_are_not_source_quantities_but_data_counts_still_are():
    result = align_answer_to_citations(
        "- Bước 1: Huấn luyện Iris [1].\n- Bước 2: Đánh giá Iris với 170 mẫu [1].",
        [{"content": "Train and evaluate Iris with 150 samples."}], embed=_embed,
    )
    assert result.statement_count == 2
    assert result.numeric_mismatches == 1


@pytest.mark.parametrize("prefix", ["", "- ", "1. ", "> - "])
def test_claims_starting_with_a_number_keep_the_factual_quantity(prefix):
    result = align_answer_to_citations(
        prefix + "170 mẫu thuộc tập dữ liệu này [1].",
        [{"content": "The dataset has 150 samples."}], embed=_embed,
    )
    assert result.numeric_mismatches == 1
    assert result.score == 0.0


def test_normalization_does_not_move_a_claim_to_an_uncited_source():
    result = align_answer_to_citations(
        r"Tốc độ học $\alpha$ là 20 [Source 1].",
        [{"content": "learning rate α is 2"}, {"content": "learning rate α is 20"}], embed=_embed,
    )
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


@pytest.mark.parametrize("header", ["Buổi", "Session", "Bước", "Step", "STT"])
def test_verified_table_ordinals_are_structure_not_factual_quantities(header):
    answer = (
        "### Kế hoạch đề xuất (2 buổi)\n\n"
        f"| {header} | Nội dung |\n| --- | --- |\n"
        "| 1 | Huấn luyện Iris [1] |\n| 2 | Đánh giá Iris [1] |"
    )
    result = align_answer_to_citations(
        answer, [{"content": "Train and evaluate the Iris model."}],
        embed=lambda texts: [[1.0, 0.0] for _ in texts],
    )
    assert result.numeric_mismatches == 0
    assert result.statement_count == 2


@pytest.mark.parametrize("heading,rows,expected", [
    ("Kế hoạch đề xuất (3 buổi)", ((1, 150), (2, 150)), 1),
    ("Kế hoạch đề xuất (2 buổi)", ((1, 170), (2, 150)), 1),
    ("Kế hoạch đề xuất (2 buổi)", ((1, 150), (1, 150)), 3),
    ("Kế hoạch đề xuất (2 buổi)", ((1, 150), (3, 150)), 3),
    ("Kế hoạch đề xuất (2 buổi) với 170 mẫu", ((1, 150), (2, 150)), 1),
])
def test_table_structure_cannot_hide_bad_counts_or_factual_numbers(heading, rows, expected):
    answer = f"### {heading}\n\n| Buổi | Nội dung |\n| --- | --- |\n" + "\n".join(
        f"| {ordinal} | Iris có {quantity} mẫu [1] |" for ordinal, quantity in rows
    )
    result = align_answer_to_citations(
        answer, [{"content": "The Iris dataset has 150 samples."}],
        embed=lambda texts: [[1.0, 0.0] for _ in texts],
    )
    assert result.numeric_mismatches == expected


def test_numeric_data_column_is_not_an_ordinal_column():
    result = align_answer_to_citations(
        "| Mẫu | Nội dung |\n| --- | --- |\n| 1 | Iris samples [1] |\n| 2 | Iris samples [1] |",
        [{"content": "The Iris dataset has 150 samples."}], embed=_embed,
    )
    assert result.numeric_mismatches == 2


def test_sparse_display_index_cannot_rebind_a_claim_to_array_position():
    sources = [{"display_index": 2, "content": "Iris has 150 samples."},
        {"display_index": 5, "content": "Another dataset has 170 instances."}]
    correct = align_answer_to_citations("Iris có 150 mẫu [2].", sources, embed=_embed)
    wrong = align_answer_to_citations("Iris có 170 mẫu [2].", sources, embed=_embed)
    unknown = align_answer_to_citations("Iris có 150 mẫu [1].", sources, embed=_embed)
    assert correct.numeric_mismatches == 0 and correct.score > 0
    assert wrong.numeric_mismatches == 1 and wrong.score == 0
    assert unknown.score == 0 and unknown.low_similarity_count == 1


def test_source_requirement_heading_is_not_a_suggested_schedule():
    result = align_answer_to_citations(
        "### Tài liệu bắt buộc học đủ 2 buổi [1]\n\n"
        "| Buổi | Nội dung |\n| --- | --- |\n"
        "| 1 | Huấn luyện Iris [1] |\n| 2 | Đánh giá Iris [1] |",
        [{"content": "Train and evaluate the Iris model."}],
        embed=lambda texts: [[1.0, 0.0] for _ in texts],
    )
    assert result.numeric_mismatches == 1


@pytest.mark.parametrize("display_index", [None, "2", True, 0])
def test_invalid_explicit_source_index_does_not_fall_back_to_position(display_index):
    result = align_answer_to_citations(
        "Iris có 170 mẫu [1].",
        [{"display_index": display_index, "content": "Iris has 170 samples."},
            {"display_index": 5, "content": "Another dataset has 150 instances."}],
        embed=_embed,
    )
    assert result.score == 0 and result.low_similarity_count == 1


def test_duplicate_display_indices_do_not_union_conflicting_sources():
    result = align_answer_to_citations(
        "Iris có 170 mẫu [2].",
        [{"display_index": 2, "content": "Iris has 150 samples."},
            {"display_index": 2, "content": "Another dataset has 170 instances."},
            {"display_index": 5, "content": "Iris is a dataset."}],
        embed=_embed,
    )
    assert result.score == 0 and result.low_similarity_count == 1
