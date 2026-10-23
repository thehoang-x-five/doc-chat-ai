"""Plot saved submission measurements without rerunning or relabelling predictions."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


def save(figure, output: Path, name: str) -> None:
    figure.savefig(output / name, dpi=180, bbox_inches="tight")
    plt.close(figure)


def plot(critic: Path, comparison: Path, output: Path, mmqa: Path | None, learning: Path | None = None) -> None:
    output.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    report = json.loads(critic.read_text(encoding="utf-8"))
    if not report["complete"] or report["valid_count"] != 30:
        raise ValueError("This figure requires the complete, locked 30-case Critic run")
    confusion = report["metrics"]["confusion"]
    matrix = [[confusion["tn"], confusion["fp"]], [confusion["fn"], confusion["tp"]]]
    figure, axis = plt.subplots(figsize=(7, 4.7))
    axis.imshow(matrix, cmap="Blues", vmin=0, vmax=30)
    for row in range(2):
        for col in range(2):
            axis.text(col, row, str(matrix[row][col]), ha="center", va="center", fontsize=21)
    axis.set(xticks=[0, 1], yticks=[0, 1], xticklabels=["Accept", "Flag unsupported"],
             yticklabels=["Supported (24)", "Unsupported (6)"], xlabel="Critic prediction",
             ylabel="Dataset gold", title="RAGTruth: 30 test QA responses, 30 distinct sources")
    figure.text(.5, .01, "Precision 35.7% | Recall 83.3% | F1 50.0% | response-level subset, not full-system QA",
                ha="center", fontsize=9)
    figure.tight_layout(rect=(0, .05, 1, 1))
    save(figure, output, "ragtruth_test_confusion.png")

    names = ["B0", "B1", "B2", "B3", "P0", "P1", "P2", "P3"]
    metrics = [json.loads((comparison / f"{name.lower()}_metrics.json").read_text(encoding="utf-8")) for name in names]
    if any(item["sample_count"] != 3 for item in metrics):
        raise ValueError("Smoke figure expects three cases per configuration")
    figure, axes = plt.subplots(1, 2, figsize=(12, 4.4))
    axes[0].bar(names, [item["token_f1"] for item in metrics], color="#167D8D")
    axes[0].set(ylabel="Token F1 (0-1)", ylim=(0, 1), title="Lexical overlap, not factual accuracy")
    axes[1].bar(names, [item["latency_p50_ms"] / 1000 for item in metrics], color="#B45F18")
    axes[1].set(ylabel="Median seconds", title="Latency on the same three local questions")
    figure.suptitle("Local configuration smoke: n=3 per method, fixed Lite model, NOT a research benchmark")
    figure.text(.5, .01, "24 runtime outputs; two refusals. No confidence or superiority claim from three questions.", ha="center")
    figure.tight_layout(rect=(0, .06, 1, .94))
    save(figure, output, "local_smoke_quality_latency.png")

    if mmqa:
        report = json.loads(mmqa.read_text(encoding="utf-8"))
        data = report.get("multimodalqa", report)
        methods = ["bm25", "dense", "weighted_text_rrf", "native_hybrid_rrf"]
        values = [data["metrics"][name]["overall"]["recall_at_5"] for name in methods]
        figure, axis = plt.subplots(figsize=(8.5, 4.6))
        bars = axis.bar(["BM25", "Text vector", "Weighted text", "Text + image/table"], values,
                        color=["#657789", "#167D8D", "#3E7D45", "#B45F18"])
        axis.bar_label(bars, labels=[f"{value:.1%}" for value in values], padding=4)
        axis.set(ylim=(0, 1), ylabel="Recall@5 (0-1)",
                 title=f"MultiModalQA: {data['sample_count']} dev questions, per-question candidates")
        figure.text(.5, .01, "Retrieval component only; not end-to-end QA, not the held-out test or a superiority claim.",
                    ha="center", fontsize=9)
        figure.tight_layout(rect=(0, .05, 1, 1))
        save(figure, output, "multimodalqa_dev_retrieval.png")

    if learning:
        report = json.loads(learning.read_text(encoding="utf-8"))
        metrics = report["next_response_metrics"]["test"]
        names = ["global_prior", "skill_prior", "last_response", "product_empirical", "beta_smoothed", "logistic_history"]
        labels = ["Global", "Skill prior", "Last", "Old mean", "Beta", "Logistic"]
        figure, axes = plt.subplots(1, 2, figsize=(12, 4.5))
        axes[0].bar(labels, [metrics[m]["brier"] for m in names], color="#167D8D")
        axes[0].set(title="Next-answer Brier (lower is better)", ylim=(0, .5))
        axes[0].tick_params(axis="x", rotation=25)
        methods = ["weakest_only", "due_first", "llm_only", "product_agent"]
        values = [report["scenario_metrics"][m]["all_constraints_rate"] for m in methods]
        bars = axes[1].bar(["Weakest", "Due-first", "LLM", "Agent/tools"], values, color="#3E7D45")
        axes[1].bar_label(bars, labels=[f"{round(v*32)}/32" for v in values], padding=3)
        axes[1].set(title="AI-authored policy constraints (NOT expert utility)", ylim=(0, 1.15))
        figure.suptitle("Learner replay: 3,200 responses, 118 held-out students | Policy: 32 dev scenarios, 8 templates")
        figure.text(.5, .01, "Predictive quality and action constraints are different tasks; no causal learning-gain claim.", ha="center")
        figure.tight_layout(rect=(0, .06, 1, .94))
        save(figure, output, "learning_state_and_decision_constraints.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--critic", required=True, type=Path)
    parser.add_argument("--comparison", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--mmqa", type=Path)
    parser.add_argument("--learning", type=Path)
    args = parser.parse_args()
    plot(args.critic, args.comparison, args.output, args.mmqa, args.learning)
