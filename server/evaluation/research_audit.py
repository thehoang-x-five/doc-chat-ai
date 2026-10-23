"""Paired development analysis and blind review export; never a final benchmark gate."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

from evaluation.public_dataset_pilot import (
    _binary_metrics, _jsonl, _retrieval_metrics, _unsupported_factual_claims,
)


METHODS = ("bm25", "dense", "hybrid_rrf", "weighted_text_rrf", "native_hybrid_rrf")


def paired_bootstrap(
    baseline: list[float], candidate: list[float], *, seed: int = 20261021,
    resamples: int = 10000,
) -> dict:
    if not baseline or len(baseline) != len(candidate) or resamples < 100:
        raise ValueError("Require aligned nonempty samples and at least 100 resamples")
    if any(not math.isfinite(value) for value in [*baseline, *candidate]):
        raise ValueError("Metrics must be finite")
    differences = [right - left for left, right in zip(baseline, candidate, strict=True)]
    generator = random.Random(seed)
    distribution = sorted(
        mean(generator.choices(differences, k=len(differences))) for _ in range(resamples)
    )
    low = distribution[math.floor(0.025 * (resamples - 1))]
    high = distribution[math.ceil(0.975 * (resamples - 1))]
    return {
        "count": len(differences), "baseline_mean": mean(baseline),
        "candidate_mean": mean(candidate), "mean_difference": mean(differences),
        "ci95": [low, high], "seed": seed, "resamples": resamples,
        "better": sum(value > 0 for value in differences),
        "worse": sum(value < 0 for value in differences),
        "tied": sum(value == 0 for value in differences),
        "positive_interval": low > 0,
        "scope": "question-level paired bootstrap, exploratory; shared-source dependence not corrected",
    }


def retrieval_analysis(rows: list[dict], *, seed: int, resamples: int) -> dict:
    if not rows or len({row["case_id"] for row in rows}) != len(rows):
        raise ValueError("Require nonempty uniquely identified cases")
    groups: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        candidates = {tuple(key) for key in row["candidate_keys"]}
        gold = {tuple(key) for key in row["gold"]}
        if not gold or not gold <= candidates:
            raise ValueError("Gold evidence must be nonempty and contained in the candidates")
        for method in METHODS:
            ranking = [tuple(key) for key in row[method]]
            if len(set(ranking)) != len(ranking) or not set(ranking) <= candidates:
                raise ValueError("Rankings must contain distinct candidate identities")
        groups[row["modality"]].append(row)

    def compare(selected: list[dict]) -> dict:
        scores = []
        for method in ("weighted_text_rrf", "native_hybrid_rrf"):
            scores.append([
                len({tuple(key) for key in row["gold"]} & {
                    tuple(key) for key in row[method][:5]
                }) / len({tuple(key) for key in row["gold"]})
                for row in selected
            ])
        return paired_bootstrap(*scores, seed=seed, resamples=resamples)

    return {
        "scope": "MultiModalQA dev per-question candidate retrieval, not full-corpus QA or five paper reproductions",
        "sample_count": len(rows),
        "metrics": {method: _retrieval_metrics(rows, method) for method in METHODS},
        "native_vs_weighted_text_recall5": compare(rows),
        "by_modality": {name: compare(selected) for name, selected in sorted(groups.items())},
    }


def critic_analysis(rows: list[dict]) -> dict:
    if not rows or len({row["response_id"] for row in rows}) != len(rows):
        raise ValueError("Require nonempty uniquely identified responses")
    if any(type(row["expected_hallucination"]) is not bool for row in rows):
        raise ValueError("Gold labels must be booleans")
    valid = [row for row in rows if not row.get("runtime_error")]
    if any(type(row.get("predicted_hallucination")) is not bool for row in valid):
        raise ValueError("Successful predictions must be booleans")
    gold = [row["expected_hallucination"] for row in valid]
    claim_detection = (
        [_unsupported_factual_claims(row["claim_statuses"]) for row in valid]
        if valid and all("claim_statuses" in row for row in valid) else None
    )
    return {
        "scope": "RAGTruth response-level, class-balanced train QA; not span-level or held-out",
        "sample_count": len(rows), "valid_count": len(valid),
        "error_count": len(rows) - len(valid), "complete": len(rows) == len(valid),
        "critic": _binary_metrics(gold, [row["predicted_hallucination"] for row in valid]) if valid else None,
        "factual_claim_detection": _binary_metrics(gold, claim_detection) if claim_detection is not None else None,
        "classification_note": "Stored detector and factual-only detector are separate. A citation/style revise is not itself a hallucination. Insufficient/unverifiable factual claims still count as unsupported.",
        "always_accept": _binary_metrics(gold, [False] * len(gold)) if valid else None,
        "always_reject": _binary_metrics(gold, [True] * len(gold)) if valid else None,
        "models": sorted({str(row.get("model")) for row in valid}),
        "note": "Error rows remain in the denominator above; valid-only metrics are not a complete run when errors exist.",
    }


def write_blind_review(rows: list[dict], raw_root: Path, output: Path, *, seed: int) -> None:
    """Keep model predictions and gold labels in a separate key, not the review form."""
    sources = {row["source_id"]: row for row in _jsonl(raw_root / "source_info.jsonl")}
    responses = {row["id"]: row for row in _jsonl(raw_root / "response.jsonl")}
    shuffled = list(rows)
    random.Random(seed).shuffle(shuffled)
    with (output / "blind_review.csv").open("x", encoding="utf-8-sig", newline="") as form, (
        output / "review_key.jsonl"
    ).open("x", encoding="utf-8") as key:
        writer = csv.DictWriter(form, fieldnames=[
            "review_id", "source", "response", "has_unsupported_claim",
            "unsupported_quote", "source_quote", "notes",
        ])
        writer.writeheader()
        for index, prediction in enumerate(shuffled, start=1):
            response = responses[prediction["response_id"]]
            source = sources[response["source_id"]]
            review_id = f"review-{index:04d}"
            writer.writerow({
                "review_id": review_id,
                "source": json.dumps(source["source_info"], ensure_ascii=False),
                "response": ("'" if response["response"].lstrip().startswith(
                    ("=", "+", "-", "@")
                ) else "") + response["response"],
            })
            key.write(json.dumps({"review_id": review_id, **prediction}, ensure_ascii=False) + "\n")


def score_blind_review(form_path: Path, key_path: Path, *, reviewer_kind: str = "human") -> dict:
    if reviewer_kind not in {"human", "ai"}:
        raise ValueError("Reviewer kind must be human or ai")
    with form_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    keys = list(_jsonl(key_path))
    key_map = {row["review_id"]: row for row in keys}
    ids = [row["review_id"] for row in rows]
    if (not rows or len(set(ids)) != len(ids) or len(key_map) != len(keys)
            or set(ids) != set(key_map)):
        raise ValueError("Review IDs must match the key exactly, without duplicates")
    gold, labels = [], []
    uncertain = unreviewed = 0
    for row in rows:
        label = row["has_unsupported_claim"].strip().casefold()
        if not label:
            unreviewed += 1
        elif label == "uncertain":
            uncertain += 1
        elif label in {"yes", "no"}:
            gold.append(key_map[row["review_id"]]["expected_hallucination"])
            labels.append(label == "yes")
        else:
            raise ValueError("Human labels must be yes, no, uncertain or blank")
    metric_name = "human_vs_dataset_gold" if reviewer_kind == "human" else "ai_vs_dataset_gold"
    return {
        "reviewer_kind": reviewer_kind,
        "independent_human_review": reviewer_kind == "human",
        "sample_count": len(rows), "decidable_count": len(labels),
        "uncertain_count": uncertain, "unreviewed_count": unreviewed,
        "fully_adjudicated": not uncertain and not unreviewed,
        metric_name: _binary_metrics(gold, labels) if labels else None,
        "note": "Uncertain and blank rows are not negative labels or completed adjudication. AI labels are not independent human validation. This is not learning-decision expert validation.",
    }


def write_ai_review(form_path: Path, labels_path: Path, output: Path) -> dict:
    """Apply explicit source-reviewed labels without reading a gold/prediction key."""
    packet = json.loads(labels_path.read_text(encoding="utf-8"))
    if packet.get("reviewer_kind") != "ai" or packet.get("independent_human_review") is not False:
        raise ValueError("AI review must explicitly disclaim independent human validation")
    with form_path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    decisions = packet["forms"][form_path.name]
    ids = [row["review_id"] for row in rows]
    if not rows or len(set(ids)) != len(ids) or set(ids) != set(decisions):
        raise ValueError("AI labels must cover the form IDs exactly, without duplicates")
    counts = {"yes": 0, "no": 0, "uncertain": 0}
    for row in rows:
        if row.get("has_unsupported_claim", "").strip():
            raise ValueError("Keep completed human forms unchanged; AI review requires a blank copy")
        decision = decisions[row["review_id"]]
        label = decision.get("has_unsupported_claim")
        if label not in counts or not str(decision.get("notes") or "").strip():
            raise ValueError("AI labels require yes/no/uncertain and a rationale")
        if set(decision) - (set(fields) - {"review_id", "source", "response", "question", "answer", "cited_sources"}):
            raise ValueError("AI labels cannot change source text or add unknown fields")
        quote = decision.get("unsupported_quote", "")
        if label == "yes" and not quote:
            raise ValueError("Unsupported labels require an exact answer quote")
        if quote and quote not in row.get("response", row.get("answer", "")):
            raise ValueError("Unsupported quote must be an exact span of the answer")
        row.update(decision)
        counts[label] += 1
    report = {
        "reviewer_kind": "ai", "independent_human_review": False,
        "gold_used_for_labelling": False, "sample_count": len(rows),
        "label_counts": counts, "formal_benchmark_complete": False,
        "source_form_sha256": hashlib.sha256(form_path.read_bytes()).hexdigest(),
        "labels_sha256": hashlib.sha256(labels_path.read_bytes()).hexdigest(),
        "note": "Source-only AI assessment by the coding assistant, not blinded or independent human review; labels do not certify correctness or a grade.",
    }
    output.mkdir(parents=True, exist_ok=False)
    with (output / "ai_review.csv").open("x", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    report["labelled_form_sha256"] = hashlib.sha256((output / "ai_review.csv").read_bytes()).hexdigest()
    (output / "ai_review_manifest.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    return report


def write_chat_review(summary: dict, output: Path, *, seed: int, questions: dict[str, str]) -> None:
    rows = list(summary["chat_results"])
    if not rows or len({row["case_id"] for row in rows}) != len(rows):
        raise ValueError("Chat review requires uniquely identified results")
    random.Random(seed).shuffle(rows)
    with (output / "chat_blind_review.csv").open("x", encoding="utf-8-sig", newline="") as form, (
        output / "chat_review_key.jsonl"
    ).open("x", encoding="utf-8") as key:
        writer = csv.DictWriter(form, fieldnames=[
            "review_id", "question", "answer", "cited_sources", "has_unsupported_claim",
            "unsupported_quote", "source_quote", "citation_issue", "notes",
        ])
        writer.writeheader()
        for index, row in enumerate(rows, start=1):
            sources = [{name: citation.get(name) for name in (
                "display_index", "document_title", "chunk_id", "content",
            )} for citation in (row.get("metadata") or {}).get("citations", [])]
            answer = row["answer"]
            if answer.lstrip().startswith(("=", "+", "-", "@")):
                answer = "'" + answer
            review_id = f"chat-{index:04d}"
            question = row.get("question")
            if not question and row["case_id"] == "independent_09_native_images":
                from evaluation.internet_course_e2e import LEGACY_NATIVE_IMAGE_PROMPT

                question = LEGACY_NATIVE_IMAGE_PROMPT
            if not question:
                question = questions[row["case_id"]]
            writer.writerow({
                "review_id": review_id, "question": question,
                "answer": answer, "cited_sources": json.dumps(sources, ensure_ascii=False),
            })
            key.write(json.dumps({"review_id": review_id, "case_id": row["case_id"]}) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retrieval-predictions", type=Path)
    parser.add_argument("--critic-predictions", type=Path)
    parser.add_argument("--ragtruth-root", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--seed", type=int, default=20261021)
    parser.add_argument("--resamples", type=int, default=10000)
    parser.add_argument("--review-form", type=Path)
    parser.add_argument("--review-key", type=Path)
    parser.add_argument("--chat-summary", type=Path)
    parser.add_argument("--reviewer-kind", choices=("human", "ai"), default="human")
    parser.add_argument("--review-labels", type=Path, help="Explicit AI labels; do not supply a gold key in this stage")
    args = parser.parse_args()
    if args.review_labels:
        if not args.review_form or args.reviewer_kind != "ai" or any((
            args.review_key, args.retrieval_predictions, args.critic_predictions, args.chat_summary,
        )):
            parser.error("AI label application requires form, labels and --reviewer-kind ai, without a gold key or predictions")
        write_ai_review(args.review_form, args.review_labels, args.output_dir)
        print(args.output_dir)
        return
    if args.review_form or args.review_key:
        if not args.review_form or not args.review_key or args.retrieval_predictions:
            parser.error("Review scoring requires both form and key, without retrieval predictions")
        report = score_blind_review(args.review_form, args.review_key, reviewer_kind=args.reviewer_kind)
        args.output_dir.mkdir(parents=True, exist_ok=False)
        (args.output_dir / f"{args.reviewer_kind}_review.json").write_text(
            json.dumps(report, indent=2) + "\n", encoding="utf-8",
        )
        print(args.output_dir)
        return
    if not args.retrieval_predictions and not args.critic_predictions:
        parser.error("Provide retrieval or Critic predictions, or a review form and key")
    if bool(args.critic_predictions) != bool(args.ragtruth_root):
        parser.error("Critic predictions and raw RAGTruth root must be provided together")
    report = {"development_only": True, "formal_benchmark_complete": False}
    paths = []
    if args.retrieval_predictions:
        report["retrieval"] = retrieval_analysis(
            list(_jsonl(args.retrieval_predictions)), seed=args.seed, resamples=args.resamples,
        )
        paths.append(args.retrieval_predictions)
    critic_rows = None
    if args.critic_predictions:
        critic_rows = list(_jsonl(args.critic_predictions))
        report["critic"] = critic_analysis(critic_rows)
        paths.append(args.critic_predictions)
    report["prediction_sha256"] = {
        str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in paths
    }
    args.output_dir.mkdir(parents=True, exist_ok=False)
    if critic_rows is not None:
        write_blind_review(critic_rows, args.ragtruth_root, args.output_dir, seed=args.seed)
    if args.chat_summary:
        from evaluation.internet_course_e2e import _cases

        summary = json.loads(args.chat_summary.read_text(encoding="utf-8"))
        questions = {case["id"]: case["prompt"] for case in _cases({
            row["title"]: row["id"] for row in summary["documents"]
        }, workspace_document_count=summary["database"]["documents"])}
        write_chat_review(summary, args.output_dir, seed=args.seed, questions=questions)
        report["chat_review_sha256"] = hashlib.sha256(args.chat_summary.read_bytes()).hexdigest()
    (args.output_dir / "analysis.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print(args.output_dir)


if __name__ == "__main__":
    main()
