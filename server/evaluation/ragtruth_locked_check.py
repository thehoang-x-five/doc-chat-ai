"""Fixed-model response detection on a preselected, source-independent RAGTruth test subset."""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import random
import time
from pathlib import Path
from uuid import UUID

from evaluation.public_dataset_pilot import RAW_ROOT, _binary_metrics, _jsonl
from evaluation.runner import _set_provider_scope, _source_fingerprint
from evaluation.research_audit import paired_bootstrap


def select_cases(responses: list[dict], sources: dict, *, count: int, seed: int) -> list[dict]:
    """Sample sources without consulting hallucination labels or observed outputs."""
    grouped: dict[str, list[dict]] = {}
    for row in responses:
        source = sources.get(row["source_id"], {})
        if (row.get("split") == "test" and source.get("task_type") == "QA"
                and row.get("quality") in {None, "good"}):
            grouped.setdefault(row["source_id"], []).append(row)
    if count < 1 or count > len(grouped):
        raise ValueError("Sample count must fit the distinct eligible test QA sources")
    generator = random.Random(seed)
    selected_sources = generator.sample(sorted(grouped), count)
    return [generator.choice(sorted(grouped[key], key=lambda row: row["id"]))
            for key in selected_sources]


async def run(args) -> Path:
    from sqlalchemy import select

    from app.db.models import User
    from app.db.session import AsyncSessionLocal
    from app.services.agentic.budget import BudgetTracker
    from app.services.agentic.contracts import Evidence, ExecutionContext, RunBudget
    from app.services.agentic.prompts import CRITIC_PROMPT_VERSION
    from app.services.agents.critic_agent import CriticVerificationAgent
    from app.services.infrastructure.ai_providers.cloudcode_provider_service import current_cloudcode_account_ids
    from app.services.infrastructure.ai_providers.manager import current_user_id

    if not args.model or args.model.casefold() in {"auto", "openrouter/free"}:
        raise ValueError("An explicit fixed model is required")
    root = RAW_ROOT / "ragtruth" / "dataset"
    expected = json.loads(Path(args.dataset_manifest).read_text(encoding="utf-8"))
    dataset = next(item for item in expected["datasets"] if item["name"] == "RAGTruth")
    files = {}
    for name in ("response.jsonl", "source_info.jsonl"):
        path = root / name
        checksum = hashlib.sha256(path.read_bytes()).hexdigest()
        recorded = next(item["sha256"] for item in dataset["files"] if item["path"].endswith("/" + name))
        if checksum != recorded:
            raise ValueError("RAGTruth file differs from the recorded dataset snapshot")
        files[name] = checksum
    sources = {row["source_id"]: row for row in _jsonl(root / "source_info.jsonl")}
    selected = select_cases(list(_jsonl(root / "response.jsonl")), sources,
                            count=args.count, seed=args.seed)
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=False)
    before = _source_fingerprint()
    manifest = {
        "scope": "held-out RAGTruth test QA subset, one response per sampled source; not span detection or full-system QA",
        "seed": args.seed, "count": len(selected), "model_requested": args.model,
        "critic_version": CriticVerificationAgent.version, "prompt_version": CRITIC_PROMPT_VERSION,
        "dataset_revision": dataset["revision"], "dataset_sha256": files,
        "selection": [{"response_id": row["id"], "source_id": row["source_id"]} for row in selected],
        "selection_uses_gold_labels": False, "source_before": before,
        "tool_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "context_policy": "complete source, reject if over 16000 characters; never truncate",
        "scientific_benchmark_complete": False,
    }
    (output / "selection_before_inference.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    predictions = []
    async with AsyncSessionLocal() as session:
        if await session.scalar(select(User.id).where(User.id == args.user_id)) is None:
            raise ValueError("Configured user not found")
        user_token = current_user_id.set(str(args.user_id))
        cloud_token = await _set_provider_scope(session, args.user_id)
        try:
            for row in selected:
                source = sources[row["source_id"]]
                info = source["source_info"]
                text = info if isinstance(info, str) else json.dumps(info, ensure_ascii=False)
                record = {"response_id": row["id"], "source_id": row["source_id"],
                          "model_requested": args.model, "source_sha256": hashlib.sha256(text.encode()).hexdigest()}
                started = time.perf_counter()
                try:
                    if len(text) > 16000:
                        raise ValueError("SOURCE_TOO_LONG")
                    evidence = Evidence(excerpt=text, title="RAGTruth source", access_scope="public-benchmark",
                                        content_hash=record["source_sha256"], tool_name="ragtruth_adapter", tool_version="v1")
                    critic = CriticVerificationAgent(BudgetTracker(RunBudget(
                        timeout_seconds=180, max_input_tokens=30000, max_output_tokens=3200, max_cost_usd=2.0)))
                    question = (info.get("question") if isinstance(info, dict) else None) or "Verify the response against the source."
                    result, provider, model = await critic.verify(
                        question=question, draft=row["response"], evidence=[evidence],
                        context=ExecutionContext(user_id=args.user_id, workspace_id=UUID(int=0),
                                                 chat_mode="hybrid", model_requested=args.model))
                    factual = [claim for claim in result.claims if claim.claim_type.value == "factual"]
                    record.update(model=model, provider=str(provider),
                                  predicted_hallucination=any(claim.status.value != "supported" for claim in factual),
                                  verification=result.model_dump(mode="json"), error_code=None,
                                  input_tokens=critic.last_input_tokens, output_tokens=critic.last_output_tokens)
                    if provider is None or model != args.model:
                        raise ValueError("PROVIDER_UNAVAILABLE_OR_MODEL_MISMATCH")
                    if any(claim.claim_id in {"critic-runtime", "critic-budget"} for claim in result.claims):
                        raise ValueError("VERIFICATION_UNAVAILABLE_OR_BUDGET_EXHAUSTED")
                except Exception as exc:
                    record.update(error_code=type(exc).__name__ + ":" + str(exc)[:120], predicted_hallucination=None)
                # Gold is used for scoring only, never supplied to the verifier.
                record["expected_hallucination"] = any(not label.get("implicit_true") for label in row.get("labels", []))
                record["latency_ms"] = round((time.perf_counter() - started) * 1000)
                predictions.append(record)
                with (output / "predictions.jsonl").open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                print(f"RAGTruth test {len(predictions)}/{len(selected)} error={record['error_code']}", flush=True)
        finally:
            current_cloudcode_account_ids.reset(cloud_token)
            current_user_id.reset(user_token)
    valid = [row for row in predictions if not row["error_code"]]
    after = _source_fingerprint()
    tool_unchanged = manifest["tool_sha256"] == hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    dataset_unchanged = all(hashlib.sha256((root / name).read_bytes()).hexdigest() == checksum
                            for name, checksum in files.items())
    gold = [row["expected_hallucination"] for row in valid]
    summary = {
        **manifest, "source_after": after, "source_unchanged": before == after,
        "valid_count": len(valid), "error_count": len(predictions) - len(valid),
        "tool_unchanged": tool_unchanged, "dataset_unchanged": dataset_unchanged,
        "complete": len(valid) == len(selected) and before == after and tool_unchanged and dataset_unchanged,
        "metrics": _binary_metrics(gold, [row["predicted_hallucination"] for row in valid]) if valid else None,
        "always_accept_control": _binary_metrics(gold, [False] * len(valid)) if valid else None,
        "always_reject_control": _binary_metrics(gold, [True] * len(valid)) if valid else None,
        "accuracy_vs_always_reject": paired_bootstrap(
            [float(label) for label in gold],
            [float(row["predicted_hallucination"] == row["expected_hallucination"]) for row in valid],
            seed=args.seed,
        ) if valid else None,
        "predictions_sha256": hashlib.sha256((output / "predictions.jsonl").read_bytes()).hexdigest(),
        "selection_sha256": hashlib.sha256((output / "selection_before_inference.json").read_bytes()).hexdigest(),
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(output, flush=True)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--user-id", required=True, type=UUID)
    parser.add_argument("--count", type=int, default=30)
    parser.add_argument("--seed", type=int, default=20261023)
    parser.add_argument("--dataset-manifest", default="evaluation/manifests/public_datasets.json")
    parser.add_argument("--output-dir", required=True)
    result_dir = asyncio.run(run(parser.parse_args()))
    if not json.loads((result_dir / "summary.json").read_text(encoding="utf-8"))["complete"]:
        raise SystemExit(2)
