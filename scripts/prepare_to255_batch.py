"""Freeze candidate conditions, not acceptance results or scientific preregistration."""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from run_remaining_verification import CAMPAIGN, ROOT, fingerprint

CANDIDATES = """AUTH-16 AUTH-17 MAIL-05 MAIL-07 MAIL-11 MODEL-01 MODEL-09 MODEL-11
MODEL-12 MODEL-13 MODEL-18 UPLOAD-08 UPLOAD-09 UPLOAD-10 PIPE-03 PIPE-06 PIPE-12
PIPE-14 PIPE-15 PIPE-16 PIPE-17 PIPE-18 INDEX-03 INDEX-04 INDEX-05 INDEX-07 INDEX-08
INDEX-09 INDEX-10 INDEX-11 INDEX-12 INDEX-13 RAG-02 RAG-04 RAG-10 RAG-12 RAG-14
RAG-15 RAG-16 CHAT-06 CHAT-09 CHAT-11 CHAT-17 STREAM-05 STREAM-06 STREAM-07
STREAM-08 STREAM-09 STREAM-10 AGENT-10 AGENT-12 AGENT-14 AGENT-17 APPROVAL-04
APPROVAL-05 APPROVAL-06 APPROVAL-07 APPROVAL-08 APPROVAL-09 STUDY-03 STUDY-06
STUDY-09 STUDY-11 STUDY-13 STUDY-16 MEM-07 MEM-18 OPSUI-07 RESEARCH-10
RESEARCH-11 MMQA-09 TRUTH-06 FINAL-05 FINAL-12""".split()


def prepare(label):
    import re
    assert re.fullmatch(r"[A-Za-z0-9_-]+", label)
    ledger_path = CAMPAIGN / "20261025_three_batches/case_ledger.json"
    ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
    rows = {r["case_id"]: r for r in ledger["case_records"]}
    assert ledger["summary"]["case_counts"]["PASS"] == 199
    assert len(set(CANDIDATES)) == len(CANDIDATES)
    assert all(rows[c]["status"] == "NOT_RUN" for c in CANDIDATES)
    output = CAMPAIGN / label
    output.mkdir(exist_ok=False)
    result = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "starting_pass": 199, "target_pass": 255,
        "scope": "Functional candidates only; every original condition requires its own evidence. No quota, real Google consent, human labels, production load or effectiveness is fabricated.",
        "cases": [{"case_id": c, "expected": rows[c]["expected"], "status": rows[c]["status"]} for c in CANDIDATES],
        "source_before": fingerprint(),
        "ledger_sha256": hashlib.sha256(ledger_path.read_bytes()).hexdigest(),
        "files": {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                  for folder in ("server/app", "server/tests") for p in (ROOT / folder).rglob("*.py")},
        "budgets": {"concurrent_acceptance_db_suites": 1, "suite_timeout_seconds": 1800,
                    "intentional_paid_generations": 0, "real_email_sends": 0,
                    "shared_service_restarts": 0, "local_embedding_calls_max": 12},
    }
    (output / "manifest.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"starting_pass": 199, "candidate_count": len(CANDIDATES), "target_pass": 255}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    prepare(parser.parse_args().label)
