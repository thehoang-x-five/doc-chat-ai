"""Lock candidate expectations before the next isolated contract measurements."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "server/evaluation/results/final_verification_campaign"
CANDIDATES = """MODEL-05 MODEL-07 MODEL-10 MODEL-14 MODEL-15 MODEL-16 MODEL-17
UPLOAD-04 UPLOAD-06 UPLOAD-12 PIPE-01 PIPE-04 PIPE-07 PIPE-08 PIPE-10 PIPE-12 PIPE-13
RAG-05 RAG-08 RAG-10 RAG-13 TOOL-03 TOOL-06 TOOL-08 MEM-16 MEM-17 MEM-18
AGENT-12 AGENT-17 STUDY-06 STUDY-09 RESEARCH-02""".split()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def prepare(label):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", label):
        raise ValueError("New simple output label required")
    plan = ROOT / "docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md"
    expected = {m[1]: (m[0], m[2]) for m in re.findall(
        r"^- \[([ x])\] `([A-Z][A-Z0-9-]+)` (.+)$", plan.read_text(encoding="utf-8"), re.M)}
    assert len(expected) == 644
    assert all(expected[c][0] == " " for c in CANDIDATES)
    output = BASE / label
    output.mkdir(exist_ok=False)
    record = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "plan_sha256": sha(plan), "starting_pass": 170, "target_pass": 200,
        "cases": [{"case_id": c, "expected": expected[c][1], "status": "NOT_RUN"} for c in CANDIDATES],
        "rule": "Candidate selection is not acceptance. Original complete expected conditions remain unchanged. Missing UI/live/fault requirements remain partial even when unit regressions pass.",
        "fixture_policy": "Only isolated acceptance DB/Redis14, temporary credential files and new owned disposable resources. No real-user data, mailbox, production fault or volume reset.",
        "budgets": {"intentional_cloud_generation": 0, "email": 0, "study_generation": 0,
                    "local_embedding_queries_max": 12, "suite_seconds_max": 1800, "suite_concurrency": 1},
        "stop": ["source_changed", "unexpected_foreign_mutation", "secret_output", "unbounded_network_or_retry"],
        "runner_sha256": sha(ROOT / "scripts/run_remaining_verification.py"),
        "dataset": "Synthetic functional controls only; no research predictions or human labels.",
    }
    (output / "manifest.json").write_text(json.dumps(record, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"candidates": len(CANDIDATES), "starting_pass": 170, "target_pass": 200}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    prepare(parser.parse_args().label)
