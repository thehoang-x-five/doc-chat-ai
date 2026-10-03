"""Deterministic metrics computed only from saved benchmark outputs."""

from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter
from statistics import mean
from typing import Iterable

from evaluation.schema import (
    BenchmarkCase,
    BenchmarkPrediction,
    EvaluationMetrics,
    PredictionCitation,
)


def _tokens(value: str) -> list[str]:
    without_citations = re.sub(
        r"\[\s*\d+(?:\s*[-,]\s*\d+)*\s*\]",
        " ",
        value or "",
    )
    normalized = unicodedata.normalize("NFC", without_citations).lower()
    return re.findall(r"\w+", normalized, flags=re.UNICODE)


def exact_match(prediction: str, reference: str) -> float:
    return float(_tokens(prediction) == _tokens(reference))


def token_f1(prediction: str, reference: str) -> float:
    predicted = Counter(_tokens(prediction))
    expected = Counter(_tokens(reference))
    overlap = sum((predicted & expected).values())
    if not predicted and not expected:
        return 1.0
    if overlap == 0:
        return 0.0
    precision = overlap / sum(predicted.values())
    recall = overlap / sum(expected.values())
    return 2 * precision * recall / (precision + recall)


_LOCATOR_FIELDS = (
    "page_start",
    "page_end",
    "paragraph",
    "paragraph_index",
    "slide_index",
    "bbox",
    "sheet_name",
    "cell_range",
    "row_start",
    "row_end",
    "columns",
    "timestamp_start_ms",
    "timestamp_end_ms",
    "source_url",
    "span_start",
    "span_end",
)


def _source_matches(gold, predicted: PredictionCitation) -> bool:
    if gold.document_id is not None:
        return predicted.document_id == gold.document_id

    source_id = str(gold.source_id or "")
    if not source_id:
        return True
    candidates = {
        str(predicted.document_id or ""),
        str(predicted.locator.get("source_id") or ""),
        str(predicted.locator.get("source_url") or ""),
    }
    return source_id in candidates


def _locator_matches(gold, predicted: PredictionCitation) -> bool:
    if not _source_matches(gold, predicted) or predicted.modality != gold.modality:
        return False

    gold_values = gold.model_dump()
    for field in _LOCATOR_FIELDS:
        expected = gold_values.get(field)
        if expected is None or expected == []:
            continue
        if predicted.locator.get(field) != expected:
            return False
    return True


def _maximum_locator_matches(gold_items, predicted_items) -> int:
    """Return a one-to-one maximum matching between gold and predicted locators."""
    edges = [
        [index for index, predicted in enumerate(predicted_items) if _locator_matches(gold, predicted)]
        for gold in gold_items
    ]
    assigned_gold: dict[int, int] = {}

    def assign(gold_index: int, visited: set[int]) -> bool:
        for predicted_index in edges[gold_index]:
            if predicted_index in visited:
                continue
            visited.add(predicted_index)
            previous = assigned_gold.get(predicted_index)
            if previous is None or assign(previous, visited):
                assigned_gold[predicted_index] = gold_index
                return True
        return False

    return sum(assign(index, set()) for index in range(len(gold_items)))


def citation_scores(case: BenchmarkCase, prediction: BenchmarkPrediction) -> tuple[float, float, float]:
    gold = case.required_evidence
    predicted = prediction.citations
    if not gold and not predicted:
        return 1.0, 1.0, 1.0
    overlap = _maximum_locator_matches(gold, predicted)
    precision = overlap / len(predicted) if predicted else 0.0
    recall = overlap / len(gold) if gold else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def _percentile(values: list[int], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    rank = max(0, min(len(ordered) - 1, math.ceil(percentile * len(ordered)) - 1))
    return float(ordered[rank])


def aggregate_metrics(
    cases: Iterable[BenchmarkCase],
    predictions: Iterable[BenchmarkPrediction],
) -> EvaluationMetrics:
    case_map = {case.case_id: case for case in cases}
    rows = [prediction for prediction in predictions if prediction.case_id in case_map]
    if not rows:
        return EvaluationMetrics(
            sample_count=0,
            answerable_count=0,
            citation_evaluable_count=0,
            verification_claim_count=0,
            exact_match=0,
            token_f1=0,
            citation_precision=0,
            citation_recall=0,
            citation_f1=0,
            refusal_accuracy=0,
            latency_p50_ms=0,
            latency_p95_ms=0,
            average_prompt_tokens=0,
            average_completion_tokens=0,
            average_cost_usd=0,
        )
    em_values, f1_values, citation_values, refusal_values = [], [], [], []
    supported = total_claims = unsupported = 0
    for prediction in rows:
        case = case_map[prediction.case_id]
        if case.answerable:
            em_values.append(exact_match(prediction.answer, case.reference_answer))
            f1_values.append(token_f1(prediction.answer, case.reference_answer))
        if case.required_evidence:
            citation_values.append(citation_scores(case, prediction))
        refusal_values.append(float(prediction.refused == (not case.answerable)))
        verification = prediction.verification or {}
        for claim in verification.get("claims") or []:
            total_claims += 1
            if claim.get("status") == "supported":
                supported += 1
            else:
                unsupported += 1
    return EvaluationMetrics(
        sample_count=len(rows),
        answerable_count=len(em_values),
        citation_evaluable_count=len(citation_values),
        verification_claim_count=total_claims,
        exact_match=mean(em_values) if em_values else 0.0,
        token_f1=mean(f1_values) if f1_values else 0.0,
        citation_precision=mean(item[0] for item in citation_values) if citation_values else 0.0,
        citation_recall=mean(item[1] for item in citation_values) if citation_values else 0.0,
        citation_f1=mean(item[2] for item in citation_values) if citation_values else 0.0,
        refusal_accuracy=mean(refusal_values),
        faithfulness=(supported / total_claims) if total_claims else None,
        hallucination_rate=(unsupported / total_claims) if total_claims else None,
        latency_p50_ms=_percentile([item.latency_ms for item in rows], 0.5),
        latency_p95_ms=_percentile([item.latency_ms for item in rows], 0.95),
        average_prompt_tokens=mean(item.prompt_tokens for item in rows),
        average_completion_tokens=mean(item.completion_tokens for item in rows),
        average_cost_usd=mean(item.cost_usd for item in rows),
    )
