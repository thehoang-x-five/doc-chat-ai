"""Synthetic grades test the gate implementation, not measured model quality."""
import hashlib
import json
import subprocess
import sys

import pytest
from pydantic import ValidationError

from evaluation.surface_regression import (FrozenManifest, SurfaceReceipt, SURFACES,
    _strict_json, evaluate_surface_receipts)


def manifest(**changes):
    return FrozenManifest.model_validate({"schema_version": "surface-quality:v1", "case_ids": ["case1"],
        "model": "fixture-model", "dataset_sha256": "a" * 64, "corpus_sha256": "b" * 64,
        "permissions_sha256": {surface: "c" * 64 for surface in SURFACES},
        "min_samples_per_surface": 1, "min_metric_mean": .8,
        "max_failure_rate": .1, "max_p95_latency_ms": 1000.0, **changes})


def receipt(surface="chat", **changes):
    return SurfaceReceipt.model_validate({"case_id": "case1", "surface": surface, "status": "success",
        "model": "fixture-model", "dataset_sha256": "a" * 64, "corpus_sha256": "b" * 64,
        "permissions_sha256": "c" * 64, "response_sha256": "d" * 64,
        "input_tokens": 100, "output_tokens": 20, "latency_ms": 100.0,
        "usage_source": "estimated", "grades": {key: 1.0 for key in (
            "correctness", "completeness", "citation_accuracy", "task_completion")}, "grading_id": "synthetic-test-only", **changes})


def test_complete_synthetic_records_pass_without_claiming_real_provider_quality():
    report = evaluate_surface_receipts(manifest(), [receipt(surface) for surface in SURFACES])
    assert report["state"] == "passed" and "Offline supplied" in report["scope"]
    assert report["surfaces"]["group"]["total_cost_usd"] is None
    assert report["surfaces"]["group"]["usage_sources"] == {"provider": 0, "estimated": 1, "unknown": 0}


@pytest.mark.parametrize("missing", ["receipts", "grades", "samples", "permissions"])
def test_missing_or_unfair_data_is_blocked_never_passed(missing):
    config = manifest(min_samples_per_surface=2) if missing == "samples" else manifest()
    rows = [receipt(surface) for surface in SURFACES]
    if missing == "receipts": rows.pop()
    if missing == "grades": rows[2] = receipt("group", grades=None, grading_id=None)
    if missing == "permissions":
        config = manifest(permissions_sha256={surface: ("e" if surface == "group" else "c") * 64 for surface in SURFACES})
        rows[2] = receipt("group", permissions_sha256="e" * 64)
    report = evaluate_surface_receipts(config, rows)
    assert report["state"] == "blocked" and report["blockers"]


@pytest.mark.parametrize("change", [{"status": "failure", "grades": None}, {"status": "partial"},
    {"status": "cancelled"}, {"input_tokens": 32001}, {"output_tokens": 10001}, {"latency_ms": 1001.0},
    {"grades": {"correctness": 0.0, "completeness": 1.0, "citation_accuracy": 1.0, "task_completion": 1.0}}])
def test_failure_quota_partial_low_quality_and_budget_overrun_remain_failures(change):
    rows = [receipt(surface, **(change if surface == "group" else {})) for surface in SURFACES]
    report = evaluate_surface_receipts(manifest(), rows)
    assert report["state"] == "failed" and not report["surfaces"]["group"]["passed_thresholds"]


@pytest.mark.parametrize("change", [{"model": "silent-fallback"}, {"dataset_sha256": "e" * 64},
    {"corpus_sha256": "e" * 64}, {"permissions_sha256": "e" * 64}, {"case_id": "different"}])
def test_mismatched_frozen_provenance_is_rejected(change):
    with pytest.raises(ValueError):
        evaluate_surface_receipts(manifest(), [receipt(**change)])
    with pytest.raises(ValueError, match="duplicate"):
        evaluate_surface_receipts(manifest(), [receipt(), receipt()])


@pytest.mark.parametrize("raw", ['{"key":1,"key":2}', '{"cost":NaN}', '{"cost":Infinity}'])
def test_json_does_not_silently_accept_duplicates_or_nonfinite_values(raw):
    with pytest.raises(ValueError): _strict_json(raw)


@pytest.mark.parametrize("change", [{"latency_ms": float("inf")}, {"cost_usd": float("nan")},
    {"input_tokens": "32000"}, {"grading_id": None}, {"cost_usd": -1.0}])
def test_invalid_measurements_and_unattributed_labels_are_rejected(change):
    with pytest.raises(ValidationError): receipt(**change)


def test_cli_requires_frozen_hash_and_never_overwrites_old_receipt(tmp_path):
    config = tmp_path / "manifest.json"
    records = tmp_path / "receipts.jsonl"
    output = tmp_path / "report.json"
    config.write_text(json.dumps(manifest().model_dump()), encoding="utf-8")
    records.write_text("\n".join(json.dumps(receipt(surface).model_dump()) for surface in SURFACES), encoding="utf-8")
    digest = hashlib.sha256(config.read_bytes()).hexdigest()
    command = [sys.executable, "-m", "evaluation.surface_regression", "--manifest", str(config),
        "--manifest-sha256", digest, "--receipts", str(records), "--output", str(output)]
    result = subprocess.run(command, capture_output=True, text=True, timeout=20)
    assert result.returncode == 0, result.stderr
    before = output.read_bytes()
    again = subprocess.run(command, capture_output=True, text=True, timeout=20)
    assert again.returncode != 0 and output.read_bytes() == before
    command[command.index(digest)] = "0" * 64
    assert subprocess.run(command, capture_output=True, text=True, timeout=20).returncode != 0
