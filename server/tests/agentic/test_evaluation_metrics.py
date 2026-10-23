from uuid import uuid4
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from evaluation.metrics import aggregate_metrics, citation_scores, exact_match, token_f1
from evaluation.runner import _is_refusal, _select_numbered_citations, _validated_cases
from evaluation.schema import BenchmarkCase, BenchmarkPrediction, GoldEvidenceLocator, PredictionCitation


@pytest.mark.asyncio
@pytest.mark.parametrize("configuration", ["B1", "B2"])
async def test_single_retriever_baselines_disable_native_and_other_channels(monkeypatch, configuration):
    from app.db import session as db_session
    from app.services.infrastructure.ai_providers import manager
    from app.services.infrastructure.ai_providers.cloudcode_provider_service import current_cloudcode_account_ids
    from app.services.search.hybrid_retriever_service import HybridRetriever
    from evaluation import runner

    class SessionContext:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

    async def set_scope(*args):
        return current_cloudcode_account_ids.set(frozenset())

    retrieve = AsyncMock(return_value=[])
    completion = AsyncMock(return_value=("Insufficient evidence.", "test", "fixed-model"))
    monkeypatch.setattr(db_session, "AsyncSessionLocal", SessionContext)
    monkeypatch.setattr(runner, "_set_provider_scope", set_scope)
    monkeypatch.setattr(HybridRetriever, "retrieve", retrieve)
    monkeypatch.setattr(manager, "get_ai_provider_manager", lambda: SimpleNamespace(generate_completion=completion))
    case = BenchmarkCase(
        case_id="isolated-channels", question="Q?", reference_answer="A", answerable=True,
        question_type="qa", split="dev", dataset="test", dataset_version="v1",
        user_id=uuid4(), workspace_id=uuid4(),
        required_evidence=[GoldEvidenceLocator(source_id="fixture-source")],
    )

    prediction = await runner._generate_baseline(case, configuration, "fixed-model", 5)

    assert retrieve.await_args.kwargs == {
        "query": case.question, "workspace_id": case.workspace_id, "top_k": 5,
        "document_ids": None, "use_graph": False,
        "use_vector": configuration == "B2", "use_bm25": configuration == "B1",
        "use_hyde": False, "use_visual": False, "use_table": False,
    }
    assert prediction.configuration == configuration
    assert completion.await_args.kwargs["model"] == "fixed-model"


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


def test_final_split_requires_opt_in_and_reviewed_checksum(tmp_path):
    import hashlib

    case = BenchmarkCase(
        case_id="held-out", question="Q", reference_answer="A", answerable=True,
        required_evidence=[GoldEvidenceLocator(source_id="source-1")],
        question_type="qa", split="test", dataset="test", dataset_version="v1",
    )
    dataset = tmp_path / "held_out.jsonl"
    dataset.write_text(case.model_dump_json() + "\n", encoding="utf-8")
    checksum = hashlib.sha256(dataset.read_bytes()).hexdigest()
    with pytest.raises(ValueError, match="Test split is locked"):
        _validated_cases(dataset, "test", expected_checksum=checksum)
    with pytest.raises(ValueError, match="expected-dataset-sha256"):
        _validated_cases(dataset, "test", allow_test=True)
    with pytest.raises(ValueError, match="64 hexadecimal"):
        _validated_cases(dataset, "test", allow_test=True, expected_checksum="invalid")
    with pytest.raises(ValueError, match="does not match"):
        _validated_cases(dataset, "test", allow_test=True, expected_checksum="0" * 64)
    assert _validated_cases(dataset, "test", allow_test=True, expected_checksum=checksum) == [case]
    dataset.write_text(dataset.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="does not match"):
        _validated_cases(dataset, "test", allow_test=True, expected_checksum=checksum)


@pytest.mark.asyncio
@pytest.mark.parametrize("model", [None, "auto", "Auto"])
async def test_final_run_rejects_auto_before_loading_services(tmp_path, model):
    from evaluation.runner import run

    args = SimpleNamespace(dataset=str(tmp_path / "unused.jsonl"), split="test", model=model)
    with pytest.raises(ValueError, match="explicit model ID"):
        await run(args)


def test_evaluation_agentic_budget_matches_current_chat_settings(monkeypatch):
    from app.core.config import settings
    from evaluation.runner import _agentic_budget

    expected = {
        "max_steps": 10, "max_replans": 2, "max_tool_calls": 6,
        "max_input_tokens": 35000, "max_output_tokens": 9000, "timeout_seconds": 250.0,
    }
    for field, value in expected.items():
        monkeypatch.setattr(settings, "AGENTIC_" + field.upper(), value)
    budget = _agentic_budget().model_dump(mode="json")
    assert all(budget[field] == value for field, value in expected.items())
    assert budget["max_cost_usd"] == 1.0
