"""Run reproducible development pilots on MultiModalQA and RAGTruth.

The MultiModalQA pilot measures candidate-scoped text retrieval and the native
CLIP visual channel used by the product. Tables retain their flattened text
representation because the product table index uses the text embedding model.
The RAGTruth pilot evaluates the current Critic on a balanced development sample.
Neither result is a final test-set claim.
"""

from __future__ import annotations

import argparse
import asyncio
import gzip
import hashlib
import json
import math
import platform
import random
import re
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from typing import Iterable
from uuid import UUID


ROOT = Path(__file__).resolve().parent
RAW_ROOT = ROOT / "datasets" / "raw"


def _snapshot(paths: list[Path], cases: list[dict], output: Path, **config) -> dict:
    """Freeze inputs before any embedding or provider inference."""
    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "development_only": True,
        "config": config,
        "files": {
            str(path.relative_to(ROOT.parent)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in paths
        },
        "case_ids": [case["case_id"] for case in cases],
        "cases_sha256": hashlib.sha256(
            json.dumps(cases, sort_keys=True, ensure_ascii=False).encode()
        ).hexdigest(),
    }
    output.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def _jsonl(path: Path) -> Iterable[dict]:
    handle = (
        gzip.open(path, "rt", encoding="utf-8")
        if path.suffix == ".gz"
        else path.open("rt", encoding="utf-8")
    )
    with handle:
        for line in handle:
            if line.strip():
                yield json.loads(line)


def _tokens(value: str) -> list[str]:
    return re.findall(r"\w+", (value or "").casefold(), flags=re.UNICODE)


def _table_text(item: dict) -> str:
    table = item.get("table") or {}
    header = " | ".join(
        str(cell.get("column_name") or "") for cell in table.get("header") or []
    )
    rows = [
        " | ".join(str(cell.get("text") or "") for cell in row)
        for row in table.get("table_rows") or []
    ]
    return "\n".join(
        value
        for value in (item.get("title"), table.get("table_name"), header, *rows)
        if value
    )


def _bm25_scores(query: str, documents: list[str]) -> list[float]:
    tokenized = [_tokens(document) for document in documents]
    query_tokens = _tokens(query)
    if not documents:
        return []
    average_length = mean([len(tokens) for tokens in tokenized]) or 1.0
    document_frequency = Counter()
    for tokens in tokenized:
        document_frequency.update(set(tokens))
    scores = []
    for tokens in tokenized:
        frequencies = Counter(tokens)
        score = 0.0
        for token in query_tokens:
            frequency = frequencies[token]
            if not frequency:
                continue
            df = document_frequency[token]
            inverse = math.log(1 + (len(documents) - df + 0.5) / (df + 0.5))
            denominator = frequency + 1.5 * (
                1 - 0.75 + 0.75 * len(tokens) / average_length
            )
            score += inverse * frequency * 2.5 / denominator
        scores.append(score)
    return scores


def _rank(
    keys: list[tuple[str, str]],
    scores: list[float],
    *,
    minimum_score: float | None = None,
) -> list[tuple[str, str]]:
    indexed = [
        (index, key)
        for index, key in enumerate(keys)
        if minimum_score is None or scores[index] >= minimum_score
    ]
    return [
        key
        for _index, key in sorted(
            indexed, key=lambda item: (-scores[item[0]], item[0])
        )
    ]


def _rrf(*rankings: list[tuple[str, str]]) -> list[tuple[str, str]]:
    scores: dict[tuple[str, str], float] = defaultdict(float)
    for ranking in rankings:
        for position, key in enumerate(ranking, start=1):
            scores[key] += 1 / (60 + position)
    return sorted(scores, key=lambda key: (-scores[key], key))


def _weighted_rrf(
    *rankings: tuple[list[tuple[str, str]], float],
) -> list[tuple[str, str]]:
    """Mirror the product's weighted reciprocal-rank fusion."""
    scores: dict[tuple[str, str], float] = defaultdict(float)
    for ranking, weight in rankings:
        for position, key in enumerate(ranking, start=1):
            scores[key] += float(weight) / (60 + position)
    return sorted(scores, key=lambda key: (-scores[key], key))


def _retrieval_metrics(rows: list[dict], method: str) -> dict:
    metrics: dict[str, list[float]] = defaultdict(list)
    by_modality: dict[str, dict[str, list[float]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for row in rows:
        gold = {tuple(key) for key in row["gold"]}
        ranking = row[method]
        signature = row["modality"]
        for k in (1, 5):
            selected = {tuple(key) for key in ranking[:k]}
            recall = len(gold & selected) / len(gold) if gold else 0.0
            hit = float(bool(gold & selected))
            metrics[f"recall_at_{k}"].append(recall)
            metrics[f"hit_at_{k}"].append(hit)
            by_modality[signature][f"recall_at_{k}"].append(recall)
            by_modality[signature][f"hit_at_{k}"].append(hit)
    return {
        "overall": {name: mean(values) for name, values in metrics.items()},
        "by_modality": {
            modality: {
                "count": len(next(iter(values.values()))),
                **{name: mean(items) for name, items in values.items()},
            }
            for modality, values in sorted(by_modality.items())
        },
    }


def _candidate_image_paths(root: Path, names: list[str]) -> dict[str, Path]:
    """Resolve known dataset names without a costly recursive stat on 57K bind-mounted files."""
    directories = [root, root / "final_dataset_images"]
    found = {}
    for name in dict.fromkeys(names):
        if not name or Path(name).name != name:
            continue
        for directory in directories:
            candidate = directory / name
            if candidate.is_file():
                found[name.casefold()] = candidate
                break
    return found


def run_multimodalqa(*, per_group: int, seed: int, output_dir: Path) -> dict:
    dataset = RAW_ROOT / "multimodalqa" / "dataset"
    dev_rows = list(_jsonl(dataset / "MMQA_dev.jsonl.gz"))
    grouped: dict[str, list[dict]] = defaultdict(list)
    for row in dev_rows:
        signature = "+".join(sorted(row["metadata"].get("modalities") or []))
        grouped[signature].append(row)
    generator = random.Random(seed)
    selected = []
    for signature, rows in sorted(grouped.items()):
        chosen = generator.sample(rows, min(per_group, len(rows)))
        selected.extend((signature, row) for row in chosen)

    text_items = {row["id"]: row for row in _jsonl(dataset / "MMQA_texts.jsonl.gz")}
    table_items = {row["id"]: row for row in _jsonl(dataset / "MMQA_tables.jsonl.gz")}
    image_items = {row["id"]: row for row in _jsonl(dataset / "MMQA_images.jsonl.gz")}

    def representation(part: str, item_id: str) -> str:
        if part == "text":
            item = text_items[item_id]
            return f"{item.get('title', '')}\n{item.get('text', '')}"
        if part == "table":
            return _table_text(table_items[item_id])
        item = image_items[item_id]
        return f"{item.get('title', '')}\n{item.get('path', '')}"

    cases = []
    all_keys: set[tuple[str, str]] = set()
    for signature, row in selected:
        metadata = row["metadata"]
        keys = [("text", value) for value in metadata.get("text_doc_ids", [])]
        keys.extend(("image", value) for value in metadata.get("image_doc_ids", []))
        if metadata.get("table_id"):
            keys.append(("table", metadata["table_id"]))
        keys = list(dict.fromkeys(keys))
        gold = [
            (str(item["doc_part"]), str(item["doc_id"]))
            for item in row.get("supporting_context", [])
        ]
        all_keys.update(keys)
        cases.append(
            {
                "case_id": row["qid"],
                "question": row["question"],
                "modality": signature,
                "candidate_keys": keys,
                "gold": gold,
            }
        )

    representations = {key: representation(*key) for key in sorted(all_keys)}
    from app.core.config import settings

    snapshot = _snapshot(
        [dataset / name for name in (
            "MMQA_dev.jsonl.gz", "MMQA_texts.jsonl.gz",
            "MMQA_tables.jsonl.gz", "MMQA_images.jsonl.gz",
        )],
        cases, output_dir / "multimodalqa_selection.json",
        seed=seed, per_group=per_group, candidate_scope="per-question",
        embedding_model=settings.EMBEDDING_MODEL,
        fusion_weights={
            "bm25": settings.HYBRID_RAG_BM25_WEIGHT,
            "vector": settings.HYBRID_RAG_VECTOR_WEIGHT,
            "visual": settings.HYBRID_RAG_VISUAL_WEIGHT,
            "table": settings.HYBRID_RAG_TABLE_WEIGHT,
        },
        minimum_scores={
            "visual": settings.MULTIMODAL_VISUAL_MIN_SCORE,
            "table": settings.MULTIMODAL_TABLE_MIN_SCORE,
        },
    )
    for case in cases:
        documents = [representations[key] for key in case["candidate_keys"]]
        bm25_scores = _bm25_scores(case["question"], documents)
        # Product BM25 emits only positive matches. Keeping zero-score
        # candidates would grant unrelated documents an artificial RRF vote.
        case["bm25"] = _rank(
            case["candidate_keys"], bm25_scores, minimum_score=1e-12
        )

    from PIL import Image
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(settings.EMBEDDING_MODEL)
    ordered_keys = sorted(representations)
    document_vectors = model.encode(
        [representations[key] for key in ordered_keys],
        batch_size=32,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    vector_by_key = dict(zip(ordered_keys, document_vectors, strict=True))
    question_vectors = model.encode(
        [case["question"] for case in cases],
        batch_size=32,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    for case, question_vector in zip(cases, question_vectors, strict=True):
        scores = [float(question_vector @ vector_by_key[key]) for key in case["candidate_keys"]]
        case["dense"] = _rank(case["candidate_keys"], scores)
        table_keys = [key for key in case["candidate_keys"] if key[0] == "table"]
        table_scores = [
            float(question_vector @ vector_by_key[key]) for key in table_keys
        ]
        case["native_table"] = _rank(
            table_keys,
            table_scores,
            minimum_score=settings.MULTIMODAL_TABLE_MIN_SCORE,
        )
        case["hybrid_rrf"] = _rrf(case["bm25"], case["dense"])

    # Native visual retrieval uses the same CLIP model as production. Encode
    # only candidate-scoped images in bounded batches to avoid loading the
    # complete 2+ GB image collection into memory.
    from app.services.documents.multimodal_index_service import (
        NativeVisualEmbeddingService,
    )

    visual_service = NativeVisualEmbeddingService()
    visual_model = visual_service._model()
    image_root = ROOT / "datasets" / "raw" / "multimodalqa" / "images"
    image_keys = [key for key in ordered_keys if key[0] == "image"]
    image_paths = _candidate_image_paths(
        image_root, [Path(str(image_items[key[1]].get("path") or "")).name for key in image_keys],
    )
    visual_by_key = {}
    image_hashes = {}
    missing_images = []
    batch_size = 32
    for offset in range(0, len(image_keys), batch_size):
        batch_keys = image_keys[offset : offset + batch_size]
        loaded_keys = []
        loaded_images = []
        for key in batch_keys:
            image_item = image_items[key[1]]
            image_path = image_paths.get(Path(str(image_item.get("path") or "")).name.casefold())
            if image_path is None:
                missing_images.append(key)
                continue
            try:
                image_hashes[key[1]] = hashlib.sha256(image_path.read_bytes()).hexdigest()
                with Image.open(image_path) as image:
                    loaded_images.append(image.convert("RGB").copy())
                loaded_keys.append(key)
            except Exception:
                missing_images.append(key)
        if loaded_images:
            vectors = visual_model.encode(
                loaded_images,
                batch_size=min(batch_size, len(loaded_images)),
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            visual_by_key.update(zip(loaded_keys, vectors, strict=True))
            for image in loaded_images:
                image.close()

    visual_question_vectors = visual_model.encode(
        [case["question"] for case in cases],
        batch_size=32,
        normalize_embeddings=True,
        show_progress_bar=False,
    )
    for case, question_vector in zip(cases, visual_question_vectors, strict=True):
        visual_keys = [
            key
            for key in case["candidate_keys"]
            if key[0] == "image" and key in visual_by_key
        ]
        visual_scores = [
            float(question_vector @ visual_by_key[key]) for key in visual_keys
        ]
        case["native_visual"] = _rank(
            visual_keys,
            visual_scores,
            minimum_score=settings.MULTIMODAL_VISUAL_MIN_SCORE,
        )
        case["native_hybrid_rrf"] = _weighted_rrf(
            (case["bm25"], settings.HYBRID_RAG_BM25_WEIGHT),
            (case["dense"], settings.HYBRID_RAG_VECTOR_WEIGHT),
            (case["native_visual"], settings.HYBRID_RAG_VISUAL_WEIGHT),
            (case["native_table"], settings.HYBRID_RAG_TABLE_WEIGHT),
        )
        case["weighted_text_rrf"] = _weighted_rrf(
            (case["bm25"], settings.HYBRID_RAG_BM25_WEIGHT),
            (case["dense"], settings.HYBRID_RAG_VECTOR_WEIGHT),
        )

    predictions_path = output_dir / "multimodalqa_retrieval_predictions.jsonl"
    (output_dir / "multimodalqa_image_hashes.json").write_text(
        json.dumps(image_hashes, sort_keys=True, indent=2) + "\n", encoding="utf-8",
    )
    with predictions_path.open("w", encoding="utf-8") as handle:
        for case in cases:
            handle.write(json.dumps(case, ensure_ascii=False) + "\n")
    return {
        "dataset": "MultiModalQA",
        "split": "dev",
        "sample_count": len(cases),
        "sampling": f"up to {per_group} cases per modality signature",
        "seed": seed,
        "candidate_scope": "official per-question candidate contexts",
        "image_representation": "native CLIP image embedding plus title/path text baseline",
        "embedding_model": settings.EMBEDDING_MODEL,
        "visual_embedding_model": visual_service.model_name,
        "native_image_count": len(visual_by_key),
        "missing_image_count": len(missing_images),
        "selection_sha256": snapshot["cases_sha256"],
        "metrics": {
            method: _retrieval_metrics(cases, method)
            for method in (
                "bm25",
                "dense",
                "hybrid_rrf",
                "weighted_text_rrf",
                "native_visual",
                "native_table",
                "native_hybrid_rrf",
            )
        },
    }


def _binary_metrics(gold: list[bool], predicted: list[bool]) -> dict:
    if not gold or len(gold) != len(predicted):
        raise ValueError("Binary metrics require nonempty aligned predictions")
    true_positive = sum(expected and value for expected, value in zip(gold, predicted))
    false_positive = sum(not expected and value for expected, value in zip(gold, predicted))
    false_negative = sum(expected and not value for expected, value in zip(gold, predicted))
    true_negative = sum(not expected and not value for expected, value in zip(gold, predicted))
    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else 0.0
    recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "accuracy": (true_positive + true_negative) / len(gold),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "confusion": {"tp": true_positive, "fp": false_positive, "fn": false_negative, "tn": true_negative},
    }


def _unsupported_factual_claims(statuses: list[str]) -> bool:
    """Citation/style revisions alone are not hallucination labels."""
    allowed = {"supported", "contradicted", "insufficient", "unverifiable"}
    if any(status not in allowed for status in statuses):
        raise ValueError("Unknown factual claim status")
    return any(status != "supported" for status in statuses)


async def run_ragtruth(
    *, sample_per_class: int, seed: int, output_dir: Path,
    model: str | None = None, user_id: UUID | None = None,
) -> dict:
    from sqlalchemy import select

    from app.db.models import User
    from app.db.session import AsyncSessionLocal
    from app.services.agentic.budget import BudgetTracker
    from app.services.agentic.contracts import Evidence, ExecutionContext, RunBudget
    from app.services.agents.critic_agent import CriticVerificationAgent
    from app.services.agentic.prompts import CRITIC_PROMPT_VERSION
    from app.services.infrastructure.ai_providers.cloudcode_provider_service import (
        current_cloudcode_account_ids,
    )
    from app.services.infrastructure.ai_providers.manager import current_user_id
    from evaluation.runner import _set_provider_scope

    root = RAW_ROOT / "ragtruth" / "dataset"
    sources = {row["source_id"]: row for row in _jsonl(root / "source_info.jsonl")}
    candidates = []
    for row in _jsonl(root / "response.jsonl"):
        source = sources.get(row["source_id"])
        if row.get("split") != "train" or not source or source.get("task_type") != "QA":
            continue
        if row.get("quality") not in {None, "good"}:
            continue
        hallucinated = bool(
            [label for label in row.get("labels", []) if not label.get("implicit_true")]
        )
        candidates.append((hallucinated, row, source))
    generator = random.Random(seed)
    selected = []
    for label in (False, True):
        pool = [item for item in candidates if item[0] is label]
        selected.extend(generator.sample(pool, min(sample_per_class, len(pool))))
    generator.shuffle(selected)

    snapshot = _snapshot(
        [root / "source_info.jsonl", root / "response.jsonl"],
        [{"case_id": row["id"], "source_id": row["source_id"]} for _, row, _ in selected],
        output_dir / "ragtruth_selection.json",
        seed=seed, per_class=sample_per_class, split="train", model=model,
        critic_version=CriticVerificationAgent.version, prompt_version=CRITIC_PROMPT_VERSION,
    )
    predictions_path = output_dir / "ragtruth_critic_predictions.jsonl"

    predictions = []
    async with AsyncSessionLocal() as session:
        if user_id is None:
            user_id = (await session.execute(select(User.id).order_by(User.id))).scalars().first()
        if user_id is None:
            raise RuntimeError("RAGTruth pilot requires one configured application user")
        user_token = current_user_id.set(str(user_id))
        cloudcode_token = await _set_provider_scope(session, user_id)
        try:
            for expected, response, source in selected:
                started = time.perf_counter()
                info = source.get("source_info")
                evidence_text = info if isinstance(info, str) else json.dumps(info, ensure_ascii=False)
                # Never silently remove evidence and score the resulting refusal as hallucination.
                oversized = len(evidence_text) > 16000
                content_hash = hashlib.sha256(evidence_text.encode("utf-8")).hexdigest()
                evidence = Evidence(
                    source_type="document",
                    modality="text",
                    title=f"RAGTruth {source['source_id']}",
                    excerpt=evidence_text,
                    content_hash=content_hash,
                    access_scope="public-benchmark",
                    tool_name="ragtruth_adapter",
                    tool_version="v1",
                )
                question = (
                    info.get("question") if isinstance(info, dict) else source.get("prompt")
                ) or "Verify the response against the supplied evidence."
                critic = CriticVerificationAgent(
                    BudgetTracker(
                        RunBudget(
                            timeout_seconds=180,
                            max_input_tokens=30000,
                            max_output_tokens=3200,
                            max_cost_usd=2.0,
                        )
                    )
                )
                prediction = {
                    "response_id": response["id"], "source_id": source["source_id"],
                    "expected_hallucination": expected, "model_requested": model,
                    "source_sha256": content_hash, "source_truncated": False,
                }
                try:
                    if oversized:
                        raise ValueError("SOURCE_EXCEEDS_PILOT_CONTEXT_LIMIT")
                    result, provider, model_used = await critic.verify(
                        question=question, draft=response["response"], evidence=[evidence],
                        context=ExecutionContext(
                            user_id=user_id, workspace_id=UUID(int=0),
                            chat_mode="hybrid", model_requested=model,
                        ),
                    )
                    factual = [claim for claim in result.claims if claim.claim_type.value == "factual"]
                    mismatch = bool(model and model_used != model)
                    prediction.update({
                        "predicted_hallucination": _unsupported_factual_claims(
                            [claim.status.value for claim in factual]
                        ),
                        "predicted_policy_rejection": result.action.value != "accept",
                        "detection_rule": "unsupported-factual-claims:v1",
                        "action": result.action.value,
                        "claim_statuses": [claim.status.value for claim in factual],
                        "provider": provider, "model": model_used,
                        "runtime_error": provider is None or mismatch,
                        "error_code": "MODEL_MISMATCH" if mismatch else (
                            "PROVIDER_UNAVAILABLE" if provider is None else None
                        ),
                    })
                except Exception as exc:
                    prediction.update({
                        "runtime_error": True, "predicted_hallucination": None,
                        "provider": None, "model": None,
                        "error_code": "SOURCE_TOO_LONG" if oversized else type(exc).__name__,
                    })
                prediction["latency_ms"] = round((time.perf_counter() - started) * 1000)
                predictions.append(prediction)
                with predictions_path.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(prediction, ensure_ascii=False) + "\n")
                print(f"RAGTruth {len(predictions)}/{len(selected)} error={prediction['runtime_error']}", flush=True)
        finally:
            current_cloudcode_account_ids.reset(cloudcode_token)
            current_user_id.reset(user_token)

    valid = [item for item in predictions if not item["runtime_error"]]
    return {
        "dataset": "RAGTruth",
        "source_split": "train",
        "sample_count": len(predictions),
        "valid_prediction_count": len(valid),
        "sampling": f"balanced QA sample, {sample_per_class} per class",
        "seed": seed,
        "selection_sha256": snapshot["cases_sha256"],
        "model_requested": model,
        "fixed_model_complete": bool(model) and len(valid) == len(selected) and bool(selected),
        "metric_scope": "response-level detection on class-balanced train QA; not span-level or held-out",
        "critic": (
            f"CriticVerificationAgent {CriticVerificationAgent.version} "
            f"with {CRITIC_PROMPT_VERSION}"
        ),
        "metrics": _binary_metrics(
            [item["expected_hallucination"] for item in valid],
            [item["predicted_hallucination"] for item in valid],
        ) if valid else None,
        "runtime_error_count": len(predictions) - len(valid),
        "providers": sorted({str(item["provider"]) for item in valid}),
        "models": sorted({str(item["model"]) for item in valid}),
    }


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=20260927)
    parser.add_argument("--mmqa-per-group", type=int, default=20)
    parser.add_argument("--ragtruth-per-class", type=int, default=10)
    parser.add_argument("--skip-mmqa", action="store_true")
    parser.add_argument("--skip-ragtruth", action="store_true")
    parser.add_argument("--model", help="Explicit Critic model; mismatches are errors, not valid predictions")
    parser.add_argument("--user-id", type=UUID, help="User whose configured provider credentials may be used")
    parser.add_argument("--output-dir", default="evaluation/results/public_dataset_pilot")
    args = parser.parse_args()
    if min(args.mmqa_per_group, args.ragtruth_per_class) < 1:
        parser.error("Sample sizes must be positive")
    if args.model and args.model.casefold() in {"auto", "openrouter/free"}:
        parser.error("Use an explicit fixed model, not Auto or a dynamic provider router")

    output_dir = Path(args.output_dir) / datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    output_dir.mkdir(parents=True, exist_ok=False)
    runtime_files = [Path(__file__), *sorted((ROOT.parent / "app").rglob("*.py"))]
    before = _snapshot(
        runtime_files, [], output_dir / "runtime_before.json",
        python=platform.python_version(), seed=args.seed, model=args.model,
    )
    started = datetime.now(timezone.utc)
    multimodalqa = None
    if not args.skip_mmqa:
        multimodalqa = run_multimodalqa(
            per_group=args.mmqa_per_group,
            seed=args.seed,
            output_dir=output_dir,
        )
    ragtruth = None
    if not args.skip_ragtruth:
        ragtruth = await run_ragtruth(
            sample_per_class=args.ragtruth_per_class,
            seed=args.seed,
            output_dir=output_dir,
            model=args.model,
            user_id=args.user_id,
        )
    summary = {
        "schema_version": "public-dataset-pilot:v1",
        "started_at": started.isoformat(),
        "completed_at": datetime.now(timezone.utc).isoformat(),
        "development_only": True,
        "multimodalqa": multimodalqa,
        "ragtruth": ragtruth,
    }
    after = _snapshot(
        runtime_files, [], output_dir / "runtime_after.json",
        python=platform.python_version(), seed=args.seed, model=args.model,
    )
    summary["runtime_source_unchanged"] = before["files"] == after["files"]
    (output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(output_dir)


if __name__ == "__main__":
    asyncio.run(main())
