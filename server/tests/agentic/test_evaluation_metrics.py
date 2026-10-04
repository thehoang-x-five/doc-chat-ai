from uuid import uuid4

import pytest

from evaluation.metrics import aggregate_metrics, citation_scores, exact_match, token_f1
from evaluation.runner import _is_refusal, _select_numbered_citations, _validated_cases
from evaluation.schema import BenchmarkCase, BenchmarkPrediction, GoldEvidenceLocator, PredictionCitation


def test_answer_and_citation_metrics_are_deterministic():
    document_id = uuid4()
    case = BenchmarkCase(
        case_id="c1",
        question="Q?",
        reference_answer="Mạng neural học từ dữ liệu",
        answerable=True,
        question_type="qa",
        required_evidence=[
            GoldEvidenceLocator(source_id=str(document_id), document_id=document_id, page_start=2, page_end=2)
        ],
        split="dev",
        dataset="test",
        dataset_version="v1",
    )
    prediction = BenchmarkPrediction(
        run_id=uuid4(),
        case_id="c1",
        configuration="P1",
        answer="Mạng neural học từ dữ liệu.",
        refused=False,
        citations=[
            PredictionCitation(document_id=document_id, locator={"page_start": 2, "page_end": 2})
        ],
        verification={"claims": [{"status": "supported"}]},
        latency_ms=100,
    )
    assert exact_match(prediction.answer, case.reference_answer) == 1.0
    assert token_f1(prediction.answer, case.reference_answer) == 1.0
    assert citation_scores(case, prediction) == (1.0, 1.0, 1.0)
    metrics = aggregate_metrics([case], [prediction])
    assert metrics.faithfulness == 1.0
    assert metrics.hallucination_rate == 0.0
    assert metrics.refusal_accuracy == 1.0


def test_citation_metric_distinguishes_bbox_and_modality():
    document_id = uuid4()
    case = BenchmarkCase(
        case_id="bbox",
        question="What is shown?",
        reference_answer="A chart.",
        answerable=True,
        question_type="image_qa",
        required_evidence=[
            GoldEvidenceLocator(
                source_id=str(document_id),
                document_id=document_id,
                modality="image",
                page_start=1,
                page_end=1,
                bbox=[0.1, 0.1, 0.9, 0.9],
            )
        ],
        split="dev",
        dataset="test",
        dataset_version="v1",
    )
    prediction = BenchmarkPrediction(
        run_id=uuid4(),
        case_id="bbox",
        configuration="P1",
        answer="A chart [1].",
        refused=False,
        citations=[
            PredictionCitation(
                document_id=document_id,
                modality="text",
                locator={
                    "page_start": 1,
                    "page_end": 1,
                    "bbox": [0.0, 0.0, 0.2, 0.2],
                },
            )
        ],
        latency_ms=10,
    )

    assert citation_scores(case, prediction) == (0.0, 0.0, 0.0)


def test_citation_metric_allows_prediction_to_have_more_locator_detail_than_gold():
    document_id = uuid4()
    case = BenchmarkCase(
        case_id="page-only",
        question="Where is it?",
        reference_answer="Page two.",
        answerable=True,
        question_type="qa",
        required_evidence=[
            GoldEvidenceLocator(
                source_id=str(document_id),
                document_id=document_id,
                page_start=2,
            )
        ],
        split="dev",
        dataset="test",
        dataset_version="v1",
    )
    prediction = BenchmarkPrediction(
        run_id=uuid4(),
        case_id="page-only",
        configuration="P1",
        answer="Page two [1].",
        refused=False,
        citations=[
            PredictionCitation(
                document_id=document_id,
                locator={
                    "page_start": 2,
                    "page_end": 2,
                    "bbox": [0.1, 0.1, 0.9, 0.9],
                },
            )
        ],
        latency_ms=10,
    )

    assert citation_scores(case, prediction) == (1.0, 1.0, 1.0)
    assert exact_match(prediction.answer, case.reference_answer) == 1.0


def test_refusal_detection_is_consistent_for_vietnamese_and_english():
    assert _is_refusal("Không đủ bằng chứng trong tài liệu để trả lời câu hỏi này.")
    assert _is_refusal("I cannot answer based on the available documents.")
    assert _is_refusal("The available context contains insufficient information.")
    assert _is_refusal("A normal evidence-grounded answer.", no_evidence=True)
    assert not _is_refusal("Có đủ bằng chứng để kết luận mô hình đạt 90%.")


def test_baseline_citations_only_publish_sources_referenced_by_answer():
    citations = [
        (1, PredictionCitation(score=0.9)),
        (2, PredictionCitation(score=0.8)),
        (3, PredictionCitation(score=0.7)),
    ]

    selected = _select_numbered_citations("Supported by [2] and [3].", citations)

    assert selected == [citations[1][1], citations[2][1]]


def test_unanswerable_cases_do_not_inflate_answer_or_citation_metrics():
    document_id = uuid4()
    answerable = BenchmarkCase(
        case_id="answerable",
        question="Q1",
        reference_answer="correct",
        answerable=True,
        question_type="qa",
        required_evidence=[GoldEvidenceLocator(source_id=str(document_id), document_id=document_id)],
        split="dev",
        dataset="test",
        dataset_version="v1",
    )
    unanswerable = BenchmarkCase(
        case_id="unanswerable",
        question="Q2",
        reference_answer="",
        answerable=False,
        question_type="unanswerable",
        split="dev",
        dataset="test",
        dataset_version="v1",
    )
    predictions = [
        BenchmarkPrediction(
            run_id=uuid4(),
            case_id="answerable",
            configuration="B3",
            answer="wrong",
            refused=False,
            latency_ms=10,
        ),
        BenchmarkPrediction(
            run_id=uuid4(),
            case_id="unanswerable",
            configuration="B3",
            answer="Not enough evidence.",
            refused=True,
            latency_ms=20,
        ),
    ]

    metrics = aggregate_metrics([answerable, unanswerable], predictions)

    assert metrics.sample_count == 2
    assert metrics.answerable_count == 1
    assert metrics.citation_evaluable_count == 1
    assert metrics.exact_match == 0.0
    assert metrics.citation_f1 == 0.0
    assert metrics.refusal_accuracy == 1.0


def test_benchmark_validation_rejects_duplicate_case_ids(tmp_path):
    document_id = uuid4()
    row = BenchmarkCase(
        case_id="duplicate",
        question="Q",
        reference_answer="A",
        answerable=True,
        question_type="qa",
        required_evidence=[GoldEvidenceLocator(source_id=str(document_id), document_id=document_id)],
        split="dev",
        dataset="test",
        dataset_version="v1",
    ).model_dump_json()
    dataset = tmp_path / "benchmark.jsonl"
    dataset.write_text(f"{row}\n{row}\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Duplicate case_id"):
        _validated_cases(dataset, "dev")


def test_benchmark_validation_rejects_mixed_dataset_versions(tmp_path):
    rows = []
    for index, version in enumerate(("v1", "v2"), start=1):
        document_id = uuid4()
        rows.append(BenchmarkCase(
            case_id=f"case-{index}",
            question="Q",
            reference_answer="A",
            answerable=True,
            question_type="qa",
            required_evidence=[GoldEvidenceLocator(source_id=str(document_id), document_id=document_id)],
            split="dev",
            dataset="test",
            dataset_version=version,
        ).model_dump_json())
    dataset = tmp_path / "benchmark.jsonl"
    dataset.write_text("\n".join(rows) + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="one dataset and one dataset_version"):
        _validated_cases(dataset, "dev")


@pytest.mark.parametrize("configuration", ["P0", "P1", "P2", "P3"])
def test_benchmark_execution_gate_rejects_missing_runtime_scope(tmp_path, configuration):
    document_id = uuid4()
    row = BenchmarkCase(
        case_id="missing-scope",
        question="Q",
        reference_answer="A",
        answerable=True,
        question_type="qa",
        required_evidence=[GoldEvidenceLocator(source_id=str(document_id), document_id=document_id)],
        split="dev",
        dataset="test",
        dataset_version="v1",
    ).model_dump_json()
    dataset = tmp_path / "benchmark.jsonl"
    dataset.write_text(row + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="require user_id"):
        _validated_cases(dataset, "dev", configurations=[configuration])


@pytest.mark.parametrize("configuration", ["P2", "P3"])
def test_prediction_schema_accepts_learning_agent_variants(configuration):
    prediction = BenchmarkPrediction(
        run_id=uuid4(),
        case_id="learning-agent",
        configuration=configuration,
        answer="A grounded answer.",
        refused=False,
        latency_ms=10,
    )

    assert prediction.configuration == configuration


def test_benchmark_execution_gate_rejects_template_rows(tmp_path):
    row = BenchmarkCase(
        case_id="template",
        question="Q",
        reference_answer="A",
        answerable=True,
        question_type="qa",
        required_evidence=[GoldEvidenceLocator(source_id="replace-document-id")],
        split="dev",
        dataset="test",
        dataset_version="v1",
        notes="Template only",
    ).model_dump_json()
    dataset = tmp_path / "benchmark.jsonl"
    dataset.write_text(row + "\n", encoding="utf-8")

    with pytest.raises(ValueError, match="Template benchmark cases"):
        _validated_cases(dataset, "dev", configurations=["B0"])
