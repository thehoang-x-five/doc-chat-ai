import json
from types import SimpleNamespace

import pytest

from evaluation import model_comparison
from evaluation.model_comparison import summarize_run


def _run_files(tmp_path, *, requested="model-a", observed="model-a", valid=True):
    (tmp_path / "run_manifest.json").write_text(json.dumps({"valid": valid}), encoding="utf-8")
    (tmp_path / "b3_provenance.json").write_text(json.dumps({
        "model_requested": requested, "dataset_checksum": "sha256-test", "config_hash": "config-test",
    }), encoding="utf-8")
    (tmp_path / "b3_metrics.json").write_text(json.dumps({"sample_count": 2, "token_f1": 0.7}), encoding="utf-8")
    (tmp_path / "b3_predictions.jsonl").write_text("\n".join(json.dumps({"case_id": case, "model": observed, "error_code": None}) for case in ("a", "b")), encoding="utf-8")


def test_model_comparison_reports_only_complete_exact_model_runs(tmp_path):
    _run_files(tmp_path)
    result = summarize_run(tmp_path, model="model-a", configuration="B3", expected_ids={"a", "b"}, min_samples=2)
    assert result["reportable"]
    assert result["metrics"]["token_f1"] == 0.7


def test_model_comparison_refuses_fallback_and_small_sample(tmp_path):
    _run_files(tmp_path, observed="model-b")
    result = summarize_run(tmp_path, model="model-a", configuration="B3", expected_ids={"a", "b"}, min_samples=30)
    assert not result["reportable"]
    assert set(result["reasons"]) == {"model_mismatch", "insufficient_samples"}
    assert result["metrics"] is None


def test_model_comparison_refuses_incomplete_run(tmp_path):
    _run_files(tmp_path, valid=False)
    result = summarize_run(tmp_path, model="model-a", configuration="B3", expected_ids={"a", "b"}, min_samples=2)
    assert result["reasons"] == ["failed_predictions"]


def test_model_comparison_requires_dataset_checksum(tmp_path):
    _run_files(tmp_path)
    provenance_path = tmp_path / "b3_provenance.json"
    provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    provenance.pop("dataset_checksum")
    provenance_path.write_text(json.dumps(provenance), encoding="utf-8")
    result = summarize_run(tmp_path, model="model-a", configuration="B3", expected_ids={"a", "b"}, min_samples=2)
    assert not result["reportable"]
    assert result["reasons"] == ["dataset_checksum_missing"]


@pytest.mark.asyncio
async def test_model_comparison_rejects_small_split_before_provider_calls(tmp_path, monkeypatch):
    monkeypatch.setattr(model_comparison, "_validated_cases", lambda *_args, **_kwargs: [SimpleNamespace(case_id="one")])
    async def unexpected_run(_args):
        raise AssertionError("Provider must not be called")

    monkeypatch.setattr(model_comparison, "run", unexpected_run)
    args = SimpleNamespace(
        models=["model-a", "model-b"], dataset=str(tmp_path / "cases.jsonl"),
        split="dev", configuration="B3", allow_test=False, min_samples=30,
        output_dir=str(tmp_path / "runs"), top_k=5, seed=1,
    )
    with pytest.raises(ValueError, match="at least 30"):
        await model_comparison.compare(args)


@pytest.mark.asyncio
async def test_model_comparison_rejects_dataset_changed_between_models(tmp_path, monkeypatch):
    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()
    _run_files(first, requested="model-a", observed="model-a")
    _run_files(second, requested="model-b", observed="model-b")
    provenance_path = second / "b3_provenance.json"
    provenance = json.loads(provenance_path.read_text(encoding="utf-8"))
    provenance["dataset_checksum"] = "different-checksum"
    provenance_path.write_text(json.dumps(provenance), encoding="utf-8")
    monkeypatch.setattr(model_comparison, "_validated_cases", lambda *_args, **_kwargs: [SimpleNamespace(case_id="a"), SimpleNamespace(case_id="b")])

    async def fake_run(args):
        return first if args.model == "model-a" else second

    monkeypatch.setattr(model_comparison, "run", fake_run)
    args = SimpleNamespace(
        models=["model-a", "model-b"], dataset=str(tmp_path / "cases.jsonl"),
        split="dev", configuration="B3", allow_test=False, min_samples=2,
        output_dir=str(tmp_path / "runs"), top_k=5, seed=1,
    )
    with pytest.raises(RuntimeError, match="not reportable"):
        await model_comparison.compare(args)
    report_path = next((tmp_path / "runs").glob("*/comparison.json"))
    report = json.loads(report_path.read_text(encoding="utf-8"))
    assert not report["reportable"]
    assert all("dataset_changed_between_runs" in item["reasons"] for item in report["results"])
