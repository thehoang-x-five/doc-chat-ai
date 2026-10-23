"""Strict adapter for the locally checked-out official MultiModalQA list scorer."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

from evaluation.public_dataset_pilot import _jsonl


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError(f"Cannot load scorer module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def official_mmqa_scores(predictions: dict, gold_rows: list[dict], scorer_root: Path) -> dict:
    """Require explicit answer spans; never split natural prose into invented list answers."""
    if not gold_rows or len({row["qid"] for row in gold_rows}) != len(gold_rows):
        raise ValueError("Gold cases must be nonempty with unique question IDs")
    gold = {}
    for row in gold_rows:
        spans = [str(item["answer"]) for item in row["answers"]]
        if not spans:
            raise ValueError("Gold answers are missing; do not score the unlabelled test set")
        gold[row["qid"]] = [spans]
    if set(predictions) != set(gold):
        raise ValueError("Predictions must cover exactly the locked gold case set")
    if any(not isinstance(value, list) or any(not isinstance(span, str) for span in value)
           for value in predictions.values()):
        raise ValueError("Each prediction must be an explicit list of answer strings")
    scorer_root = scorer_root.resolve()
    previous = sys.modules.get("common_utils")
    try:
        sys.modules["common_utils"] = _load_module(
            "_mmqa_common_utils", scorer_root / "common_utils.py",
        )
        scorer = _load_module("_mmqa_official_scorer", scorer_root / "evaluate.py")
    finally:
        if previous is None:
            sys.modules.pop("common_utils", None)
        else:
            sys.modules["common_utils"] = previous
    scores, per_case = scorer.evaluate_predictions(predictions, gold)
    return {
        "metric_scope": "Official MultiModalQA list EM/F1, 0-100; not citation entailment",
        "sample_count": len(gold),
        "scores": {name: float(value) for name, value in scores.items()},
        "per_case": per_case,
        "scorer_sha256": {
            name: hashlib.sha256((scorer_root / name).read_bytes()).hexdigest()
            for name in ("evaluate.py", "common_utils.py")
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--gold", required=True, type=Path)
    parser.add_argument("--selection-manifest", required=True, type=Path)
    parser.add_argument("--scorer-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.selection_manifest.read_text(encoding="utf-8"))
    selected = manifest["case_ids"]
    if not selected or len(selected) != len(set(selected)):
        parser.error("Selection manifest must have unique nonempty case IDs")
    gold = [row for row in _jsonl(args.gold) if row["qid"] in set(selected)]
    if len(gold) != len(selected):
        parser.error("Selected gold questions are missing")
    predictions = json.loads(args.predictions.read_text(encoding="utf-8"))
    result = official_mmqa_scores(predictions, gold, args.scorer_root)
    result["input_sha256"] = {
        str(path): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (args.predictions, args.gold, args.selection_manifest)
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        handle.write(json.dumps(result, indent=2) + "\n")
    print(args.output)


if __name__ == "__main__":
    main()
