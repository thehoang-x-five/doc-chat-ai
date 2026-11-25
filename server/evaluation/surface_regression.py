"""Offline frozen-receipt quality gate. Never calls a model or invents grades."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

SURFACES = ("chat", "agent", "group", "notebook")


class FrozenManifest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    schema_version: Literal["surface-quality:v1"]
    case_ids: list[str] = Field(min_length=1, max_length=10000)
    model: str = Field(min_length=1, max_length=200)
    dataset_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    corpus_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    permissions_sha256: dict[str, str]
    max_input_tokens: int = Field(default=32000, ge=1, le=32000)
    max_output_tokens: int = Field(default=10000, ge=1, le=100000)
    min_samples_per_surface: int = Field(ge=1, le=10000)
    min_metric_mean: float = Field(ge=0, le=1)
    max_failure_rate: float = Field(ge=0, le=1)
    max_p95_latency_ms: float = Field(gt=0)

    @model_validator(mode="after")
    def validate_identifiers(self):
        import re
        if not math.isfinite(self.max_p95_latency_ms):
            raise ValueError("Latency threshold must be finite")
        if len(set(self.case_ids)) != len(self.case_ids) or any(not re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", key) for key in self.case_ids):
            raise ValueError("Case identifiers must be unique opaque IDs")
        if set(self.permissions_sha256) != set(SURFACES) or any(not re.fullmatch(r"[a-f0-9]{64}", value) for value in self.permissions_sha256.values()):
            raise ValueError("Every surface requires a permission fingerprint")
        return self


class RubricGrades(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    correctness: float = Field(ge=0, le=1)
    completeness: float = Field(ge=0, le=1)
    citation_accuracy: float = Field(ge=0, le=1)
    task_completion: float = Field(ge=0, le=1)


class SurfaceReceipt(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    case_id: str
    surface: Literal["chat", "agent", "group", "notebook"]
    status: Literal["success", "failure", "cancelled", "partial"]
    model: str
    dataset_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    corpus_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    permissions_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    response_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    input_tokens: int = Field(ge=0)
    output_tokens: int = Field(ge=0)
    latency_ms: float = Field(ge=0)
    cost_usd: float | None = Field(default=None, ge=0)
    usage_source: Literal["provider", "estimated", "unknown"]
    grades: RubricGrades | None = None
    grading_id: str | None = Field(default=None, min_length=1, max_length=100)

    @model_validator(mode="after")
    def grading_requires_provenance(self):
        if self.grades is not None and not self.grading_id:
            raise ValueError("Grades require a reviewer/annotation receipt identifier")
        for value in (self.latency_ms, self.cost_usd):
            if value is not None and not math.isfinite(value):
                raise ValueError("Measurements must be finite")
        return self


def evaluate_surface_receipts(manifest: FrozenManifest, records: list[SurfaceReceipt]) -> dict:
    expected = {(key, surface) for key in manifest.case_ids for surface in SURFACES}
    seen = set()
    for row in records:
        key = row.case_id, row.surface
        if key not in expected or key in seen:
            raise ValueError("Unexpected or duplicate case/surface receipt")
        seen.add(key)
        if (row.model != manifest.model or row.dataset_sha256 != manifest.dataset_sha256
                or row.corpus_sha256 != manifest.corpus_sha256
                or row.permissions_sha256 != manifest.permissions_sha256[row.surface]):
            raise ValueError("Receipt does not match frozen provenance")
    missing = sorted(expected - seen)
    blockers = []
    if missing:
        blockers.append("missing_receipts")
    comparable = len(set(manifest.permissions_sha256.values())) == 1
    if not comparable:
        blockers.append("unequal_effective_permissions")
    summaries = {}
    for surface in SURFACES:
        rows = [row for row in records if row.surface == surface]
        ungraded = [row.case_id for row in rows if row.status == "success" and row.grades is None]
        if ungraded:
            blockers.append(f"ungraded:{surface}")
        if len(rows) < manifest.min_samples_per_surface:
            blockers.append(f"insufficient_samples:{surface}")
        violations = [row.case_id for row in rows if row.input_tokens > manifest.max_input_tokens
                      or row.output_tokens > manifest.max_output_tokens]
        failures = sum(row.status != "success" for row in rows)
        means = {name: sum(getattr(row.grades, name) if row.status == "success" and row.grades else 0
            for row in rows) / len(rows) if rows and not ungraded else None for name in RubricGrades.model_fields}
        latency = sorted(row.latency_ms for row in rows)
        p95 = latency[math.ceil(.95 * len(latency)) - 1] if latency else None
        rate = failures / len(rows) if rows else None
        passed = bool(rows and not ungraded and not violations and rate <= manifest.max_failure_rate
            and p95 <= manifest.max_p95_latency_ms and all(value >= manifest.min_metric_mean for value in means.values()))
        summaries[surface] = {"samples": len(rows), "failures": failures, "failure_rate": rate,
            "metric_means": means, "p95_latency_ms": p95, "ungraded_case_ids": ungraded,
            "budget_violations": violations, "passed_thresholds": passed,
            "usage_sources": {kind: sum(row.usage_source == kind for row in rows) for kind in ("provider", "estimated", "unknown")},
            "total_cost_usd": sum(row.cost_usd for row in rows) if rows and all(row.cost_usd is not None for row in rows) else None}
    state = "blocked" if blockers else "passed" if all(row["passed_thresholds"] for row in summaries.values()) else "failed"
    return {"schema_version": "surface-quality-report:v1", "state": state,
        "scope": "Offline supplied receipt/rubric regression, not a live-model experiment or causal learning-gain claim",
        "fair_permissions": comparable, "blockers": blockers,
        "missing_receipts": [{"case_id": key, "surface": surface} for key, surface in missing], "surfaces": summaries}


def _strict_json(raw: str):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result
    def invalid(value):
        raise ValueError("Non-finite JSON number")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--receipts", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.manifest.stat().st_size > 1024 * 1024 or args.receipts.stat().st_size > 10 * 1024 * 1024:
        parser.error("Input exceeds bounded offline evaluation limits")
    raw = args.manifest.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != args.manifest_sha256:
        parser.error("Frozen manifest hash mismatch")
    try:
        manifest = FrozenManifest.model_validate(_strict_json(raw.decode("utf-8")))
        records = [SurfaceReceipt.model_validate(_strict_json(line)) for line in args.receipts.read_text(encoding="utf-8").splitlines() if line.strip()]
        report = evaluate_surface_receipts(manifest, records)
    except (ValueError, UnicodeError):
        parser.error("Invalid evaluation input or frozen provenance; no report was accepted")
    report.update(manifest_sha256=digest, receipts_sha256=hashlib.sha256(args.receipts.read_bytes()).hexdigest())
    # Never replace historical receipts, even when the new run fails.
    with args.output.open("x", encoding="utf-8") as output:
        output.write(json.dumps(report, ensure_ascii=True, allow_nan=False, indent=2) + "\n")
    print(json.dumps({"state": report["state"], "output": str(args.output)}))
    return 0 if report["state"] == "passed" else 2 if report["state"] == "blocked" else 1


if __name__ == "__main__":
    raise SystemExit(main())
