"""Compare explicitly selected models on one locked evaluation dataset."""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

from evaluation.runner import CONFIGURATIONS, _validated_cases, run


def summarize_run(run_dir: Path, *, model: str, configuration: str, expected_ids: set[str], min_samples: int) -> dict:
    """Fail closed when a run is incomplete or silently used another model."""
    prefix = configuration.lower()
    manifest = json.loads((run_dir / "run_manifest.json").read_text(encoding="utf-8"))
    provenance = json.loads((run_dir / f"{prefix}_provenance.json").read_text(encoding="utf-8"))
    metrics = json.loads((run_dir / f"{prefix}_metrics.json").read_text(encoding="utf-8"))
    predictions = [json.loads(line) for line in (run_dir / f"{prefix}_predictions.jsonl").read_text(encoding="utf-8").splitlines() if line.strip()]
    observed_ids = [row["case_id"] for row in predictions]
    actual_models = {row.get("model") for row in predictions}
    reasons = []
    if not manifest.get("valid") or any(row.get("error_code") for row in predictions):
        reasons.append("failed_predictions")
    if len(predictions) < min_samples or len(predictions) != len(expected_ids):
        reasons.append("insufficient_samples")
    if len(observed_ids) != len(set(observed_ids)) or set(observed_ids) != expected_ids:
        reasons.append("case_set_mismatch")
    if metrics.get("sample_count") != len(predictions):
        reasons.append("metrics_mismatch")
    if provenance.get("model_requested") != model or actual_models != {model}:
        reasons.append("model_mismatch")
    if not provenance.get("dataset_checksum"):
        reasons.append("dataset_checksum_missing")
    return {
        "model_requested": model,
        "model_observed": sorted(str(value) for value in actual_models),
        "configuration": configuration,
        "sample_count": len(predictions),
        "reportable": not reasons,
        "reasons": reasons,
        "provenance": {key: provenance.get(key) for key in ("dataset", "dataset_version", "split", "dataset_checksum", "config_hash", "commit_hash", "completed_at")},
        "metrics": metrics if not reasons else None,
        "run_dir": str(run_dir),
    }


async def compare(args: argparse.Namespace) -> Path:
    models = list(dict.fromkeys(args.models))
    if len(models) < 2 or any(model.casefold() == "auto" for model in models):
        raise ValueError("Select at least two distinct explicit model IDs, not auto")
    dataset = Path(args.dataset).resolve()
    cases = _validated_cases(
        dataset, args.split, allow_test=args.allow_test, configurations=[args.configuration],
        expected_checksum=getattr(args, "expected_dataset_sha256", None),
    )
    if len(cases) < args.min_samples:
        raise ValueError(f"Selected split has {len(cases)} cases; at least {args.min_samples} are required before calling models")
    expected_ids = {case.case_id for case in cases}
    output = Path(args.output_dir) / f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}_{uuid4().hex[:8]}"
    output.mkdir(parents=True, exist_ok=False)
    results = []
    for index, model in enumerate(models):
        model_dir = output / f"{index:02d}_{re.sub(r'[^a-zA-Z0-9_-]', '_', model)}"
        model_dir.mkdir()
        try:
            run_dir = await run(SimpleNamespace(
                dataset=str(dataset), split=args.split, configuration=args.configuration,
                model=model, top_k=args.top_k, seed=args.seed,
                output_dir=str(model_dir), allow_test=args.allow_test,
                allow_run_errors=False,
                expected_dataset_sha256=getattr(args, "expected_dataset_sha256", None),
            ))
            results.append(summarize_run(run_dir, model=model, configuration=args.configuration, expected_ids=expected_ids, min_samples=args.min_samples))
        except Exception as exc:
            results.append({"model_requested": model, "reportable": False, "reasons": ["run_failed"], "error": f"{type(exc).__name__}: {str(exc)[:300]}"})
            break
    checksums = {item.get("provenance", {}).get("dataset_checksum") for item in results}
    if len(results) == len(models) and len(checksums) != 1:
        for item in results:
            item["reportable"] = False
            item["metrics"] = None
            item["reasons"].append("dataset_changed_between_runs")
    report = {
        "schema_version": "model-comparison:v1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "dataset": str(dataset),
        "configuration": args.configuration,
        "split": args.split,
        "min_samples": args.min_samples,
        "reportable": len(results) == len(models) and all(item["reportable"] for item in results),
        "results": results,
    }
    (output / "comparison.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    if not report["reportable"]:
        raise RuntimeError(f"Comparison is not reportable; inspect {output / 'comparison.json'}")
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--configuration", choices=CONFIGURATIONS, default="B3")
    parser.add_argument("--split", choices=("train", "dev", "test"), default="dev")
    parser.add_argument("--allow-test", action="store_true")
    parser.add_argument("--expected-dataset-sha256", help="Reviewed JSONL SHA-256; mandatory for test split")
    parser.add_argument("--min-samples", type=int, default=30)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--seed", type=int, default=20260914)
    parser.add_argument("--output-dir", default="evaluation/results/model_comparison")
    args = parser.parse_args()
    if args.min_samples < 1:
        parser.error("--min-samples must be positive")
    try:
        print(asyncio.run(compare(args)))
    except (ValueError, RuntimeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(2) from None


if __name__ == "__main__":
    main()
