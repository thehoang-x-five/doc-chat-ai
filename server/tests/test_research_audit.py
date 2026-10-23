import csv
import json

import pytest

from evaluation.public_dataset_pilot import _binary_metrics, _snapshot, _unsupported_factual_claims
from evaluation.multimodalqa_scoring import official_mmqa_scores
from evaluation.research_audit import (
    critic_analysis, paired_bootstrap, retrieval_analysis, score_blind_review, write_blind_review,
    write_chat_review, write_ai_review,
)


def test_bootstrap_is_paired_and_reproducible():
    result = paired_bootstrap([0, 1, 0.5], [1, 0, 0.5], resamples=500)
    assert result == paired_bootstrap([0, 1, 0.5], [1, 0, 0.5], resamples=500)
    assert result["mean_difference"] == 0
    assert (result["better"], result["worse"], result["tied"]) == (1, 1, 1)
    assert not result["positive_interval"]


@pytest.mark.parametrize("left,right", [([], []), ([1], [1, 2]), ([float("nan")], [1])])
def test_bootstrap_rejects_invalid_samples(left, right):
    with pytest.raises(ValueError):
        paired_bootstrap(left, right)


def test_bootstrap_detects_positive_constant_difference():
    assert paired_bootstrap([0] * 4, [1] * 4, resamples=100)["ci95"] == [1, 1]


def test_retrieval_validates_identity_and_support():
    row = {"case_id": "q", "modality": "text", "candidate_keys": [["text", "1"]],
           "gold": [["text", "1"]]}
    for method in ("bm25", "dense", "hybrid_rrf", "weighted_text_rrf", "native_hybrid_rrf"):
        row[method] = [["text", "1"]]
    assert retrieval_analysis([row], seed=1, resamples=100)["sample_count"] == 1
    with pytest.raises(ValueError):
        retrieval_analysis([row, row], seed=1, resamples=100)
    row["native_hybrid_rrf"] = [["text", "outside"]]
    with pytest.raises(ValueError):
        retrieval_analysis([row], seed=1, resamples=100)


def test_critic_errors_are_not_hallucinations_or_complete_success():
    rows = [
        {"response_id": "a", "expected_hallucination": False,
         "predicted_hallucination": False, "runtime_error": False},
        {"response_id": "b", "expected_hallucination": True,
         "predicted_hallucination": None, "runtime_error": True},
    ]
    result = critic_analysis(rows)
    assert not result["complete"]
    assert result["sample_count"] == 2 and result["valid_count"] == 1
    assert result["error_count"] == 1 and result["critic"]["accuracy"] == 1


def test_critic_rejects_duplicate_or_invalid_predictions():
    row = {"response_id": "a", "expected_hallucination": False,
           "predicted_hallucination": None, "runtime_error": False}
    with pytest.raises(ValueError):
        critic_analysis([row])
    row["predicted_hallucination"] = False
    with pytest.raises(ValueError):
        critic_analysis([row, row])


def test_binary_metrics_reject_empty_and_unaligned_inputs():
    with pytest.raises(ValueError):
        _binary_metrics([], [])
    with pytest.raises(ValueError):
        _binary_metrics([True], [True, False])


def test_factual_detector_does_not_confuse_revision_with_hallucination():
    assert not _unsupported_factual_claims(["supported", "supported"])
    assert _unsupported_factual_claims(["supported", "insufficient"])
    with pytest.raises(ValueError):
        _unsupported_factual_claims(["unknown"])
    rows = [{"response_id": "a", "expected_hallucination": False,
             "predicted_hallucination": True, "action": "revise",
             "claim_statuses": ["supported"], "runtime_error": False}]
    result = critic_analysis(rows)
    assert result["critic"]["accuracy"] == 0
    assert result["factual_claim_detection"]["accuracy"] == 1


def test_snapshot_hash_detects_case_or_source_change(tmp_path, monkeypatch):
    import evaluation.public_dataset_pilot as pilot

    monkeypatch.setattr(pilot, "ROOT", tmp_path)
    source = tmp_path / "source.json"
    source.write_text("{}")
    first = _snapshot([source], [{"case_id": "a"}], tmp_path / "lock.json", seed=1)
    source.write_text('{"changed":true}')
    second = _snapshot([source], [{"case_id": "b"}], tmp_path / "lock2.json", seed=1)
    assert first["files"] != second["files"]
    assert first["cases_sha256"] != second["cases_sha256"]


def test_review_form_does_not_disclose_model_or_gold(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "source_info.jsonl").write_text(json.dumps({
        "source_id": "s", "source_info": {"question": "What?", "passage": "Evidence"},
    }) + "\n")
    (raw / "response.jsonl").write_text(json.dumps({
        "id": "r", "source_id": "s", "response": "A response",
    }) + "\n")
    write_blind_review([{
        "response_id": "r", "expected_hallucination": True,
        "predicted_hallucination": False, "model": "secret-model",
    }], raw, tmp_path, seed=1)
    form = (tmp_path / "blind_review.csv").read_text(encoding="utf-8-sig")
    assert "secret-model" not in form and "expected_hallucination" not in form
    rows = list(csv.DictReader(form.splitlines()))
    assert rows[0]["has_unsupported_claim"] == ""
    assert "secret-model" in (tmp_path / "review_key.jsonl").read_text()
    assert score_blind_review(tmp_path / "blind_review.csv", tmp_path / "review_key.jsonl")["unreviewed_count"] == 1


def test_human_review_does_not_count_uncertain_or_blank_as_negative(tmp_path):
    form = tmp_path / "review.csv"
    key = tmp_path / "key.jsonl"
    form.write_text("review_id,has_unsupported_claim\na,yes\nb,uncertain\nc,\n")
    key.write_text("\n".join(json.dumps({
        "review_id": value, "expected_hallucination": True,
    }) for value in ("a", "b", "c")))
    result = score_blind_review(form, key)
    assert result["decidable_count"] == 1
    assert result["uncertain_count"] == result["unreviewed_count"] == 1
    assert not result["fully_adjudicated"]
    form.write_text("review_id,has_unsupported_claim\na,yes\na,no\n")
    with pytest.raises(ValueError):
        score_blind_review(form, key)


def test_ai_review_scoring_cannot_claim_human_validation(tmp_path):
    form = tmp_path / "review.csv"
    key = tmp_path / "key.jsonl"
    form.write_text("review_id,has_unsupported_claim\na,yes\n")
    key.write_text(json.dumps({"review_id": "a", "expected_hallucination": True}))
    result = score_blind_review(form, key, reviewer_kind="ai")
    assert result["ai_vs_dataset_gold"]["accuracy"] == 1
    assert "human_vs_dataset_gold" not in result
    assert not result["independent_human_review"]
    with pytest.raises(ValueError):
        score_blind_review(form, key, reviewer_kind="unknown")


def test_ai_review_preserves_blank_form_and_source_hashes(tmp_path):
    form = tmp_path / "review.csv"
    form.write_text("review_id,response,has_unsupported_claim,unsupported_quote,notes\na,Unsupported detail,,,\n")
    before = form.read_bytes()
    labels = tmp_path / "labels.json"
    labels.write_text(json.dumps({
        "reviewer_kind": "ai", "independent_human_review": False,
        "forms": {"review.csv": {"a": {
            "has_unsupported_claim": "yes", "unsupported_quote": "Unsupported detail",
            "notes": "No source support.",
        }}},
    }))
    result = write_ai_review(form, labels, tmp_path / "result")
    assert result["label_counts"] == {"yes": 1, "no": 0, "uncertain": 0}
    assert not result["independent_human_review"]
    assert form.read_bytes() == before
    assert (tmp_path / "result/ai_review.csv").exists()


@pytest.mark.parametrize("mutation", ["claim_human", "missing_id", "wrong_quote", "source_change", "no_reason", "already_labelled"])
def test_ai_review_rejects_misattribution_or_invalid_labels(tmp_path, mutation):
    form = tmp_path / "review.csv"
    form.write_text("review_id,response,has_unsupported_claim,unsupported_quote,notes\na,Detail,,,\n")
    decision = {"has_unsupported_claim": "yes", "unsupported_quote": "Detail", "notes": "Not supported."}
    packet = {"reviewer_kind": "ai", "independent_human_review": False,
              "forms": {"review.csv": {"a": decision}}}
    if mutation == "claim_human":
        packet["independent_human_review"] = True
    elif mutation == "missing_id":
        packet["forms"]["review.csv"] = {}
    elif mutation == "wrong_quote":
        decision["unsupported_quote"] = "Invented quote"
    elif mutation == "source_change":
        decision["response"] = "Changed answer"
    elif mutation == "no_reason":
        decision["notes"] = ""
    else:
        form.write_text("review_id,response,has_unsupported_claim,unsupported_quote,notes\na,Detail,no,,\n")
    labels = tmp_path / "labels.json"
    labels.write_text(json.dumps(packet))
    with pytest.raises(ValueError):
        write_ai_review(form, labels, tmp_path / "result")


def test_official_adapter_fails_before_import_for_invalid_or_unlabelled_gold(tmp_path):
    with pytest.raises(ValueError, match="missing"):
        official_mmqa_scores({"q": []}, [{"qid": "q", "answers": []}], tmp_path)
    gold = [{"qid": "q", "answers": [{"answer": "10"}]}]
    with pytest.raises(ValueError, match="exactly"):
        official_mmqa_scores({}, gold, tmp_path)
    with pytest.raises(ValueError, match="explicit list"):
        official_mmqa_scores({"q": "10"}, gold, tmp_path)


def test_chat_review_preserves_sources_without_runtime_scores(tmp_path):
    summary = {"chat_results": [{
        "case_id": "q", "answer": "An answer [1]", "passed": True,
        "metadata": {"model": "secret-model", "citations": [{
            "display_index": 1, "document_title": "Book", "content": "Source quote",
        }]},
    }]}
    write_chat_review(summary, tmp_path, seed=1, questions={"q": "Question"})
    form = (tmp_path / "chat_blind_review.csv").read_text(encoding="utf-8-sig")
    assert "Source quote" in form and "Question" in form
    assert "secret-model" not in form and "passed" not in form


@pytest.mark.parametrize("stored_question", [None, "Describe only the visible scene."])
def test_image_review_preserves_actual_or_legacy_question(tmp_path, stored_question):
    from evaluation.internet_course_e2e import LEGACY_NATIVE_IMAGE_PROMPT

    row = {"case_id": "independent_09_native_images", "answer": "A scene", "metadata": {}}
    if stored_question:
        row["question"] = stored_question
    write_chat_review({"chat_results": [row]}, tmp_path, seed=1,
                      questions={row["case_id"]: "Changed current question"})
    with (tmp_path / "chat_blind_review.csv").open(encoding="utf-8-sig", newline="") as handle:
        result = next(csv.DictReader(handle))
    assert result["question"] == (stored_question or LEGACY_NATIVE_IMAGE_PROMPT)


def test_official_adapter_uses_upstream_alignment_and_numeric_rules():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1] / "evaluation/datasets/raw/multimodalqa/baselines"
    if not (root / "evaluate.py").exists():
        pytest.skip("Official dataset checkout is local-only")
    pytest.importorskip("word2number")
    gold = [
        {"qid": "list", "answers": [{"answer": "Alpha"}, {"answer": "Beta"}]},
        {"qid": "numeric", "answers": [{"answer": "10 cats"}]},
    ]
    result = official_mmqa_scores({"list": ["Beta", "Alpha"], "numeric": ["11 cats"]}, gold, root)
    assert result["per_case"]["list"] == {"list_em": 1, "list_f1": 1}
    assert result["per_case"]["numeric"] == {"list_em": 0, "list_f1": 0}
    assert result["scores"] == {"list_em": 50, "list_f1": 50}


def test_runner_versions_are_runtime_versions_not_stale_copies():
    from app.services.agentic.contracts import (
        P0_P1_WORKFLOW_VERSION, P3_WORKFLOW_VERSION, WORKFLOW_VERSION,
    )
    from evaluation.runner import _workflow_version

    assert _workflow_version("P0") == _workflow_version("P1") == P0_P1_WORKFLOW_VERSION
    assert _workflow_version("P2") == WORKFLOW_VERSION
    assert _workflow_version("P3") == P3_WORKFLOW_VERSION
    assert _workflow_version("B1") == "baseline:v1"


def test_runner_source_hash_tracks_code_not_generated_results(tmp_path):
    from evaluation.runner import _source_fingerprint

    (tmp_path / "app").mkdir()
    (tmp_path / "evaluation").mkdir()
    (tmp_path / "evaluation/runner.py").write_text("# runner")
    source = tmp_path / "app/module.py"
    source.write_text("VERSION = 1")
    before = _source_fingerprint(tmp_path)
    (tmp_path / "evaluation/result.json").write_text("{}")
    assert _source_fingerprint(tmp_path) == before
    source.write_text("VERSION = 2")
    assert _source_fingerprint(tmp_path) != before
