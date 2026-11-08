"""Run existing isolated-principal HTTP probes, preserving every receipt/failure."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from datetime import datetime, timezone

from run_remaining_verification import fingerprint

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "server/evaluation/results/final_verification_campaign"
PROBES = [
    ("surface", "campaign_surface_probe"),
    ("pagination", "campaign_remaining_api_probe"),
    ("operations", "campaign_operations_probe"),
    ("personal", "campaign_personal_probe"),
    ("agent_scope", "campaign_agent_scope_probe"),
    ("upload_boundary", "campaign_upload_boundary_probe"),
    ("study_lifecycle", "campaign_study_lifecycle_probe"),
]


def run(label):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", label):
        raise ValueError("Unique simple label required")
    out = BASE / label
    out.mkdir(exist_ok=False)
    prior = json.loads((BASE / "20261025_three_batches/case_ledger.json").read_text(encoding="utf-8"))
    before = fingerprint()
    manifest = {"started_at": datetime.now(timezone.utc).isoformat(), "source_before": before,
                "pending_cases": [row for row in prior["case_records"] if row["status"] != "PASS"],
                "commands": [], "scope": "Fresh API probes using owned synthetic accounts and fixtures. No blind invocation of protected mutations or provider generation. Pending inventory is not execution or acceptance of every criterion."}
    stages = []
    for name, module in PROBES:
        command = ["docker", "exec", "thedocai-backend", "python", "-u", "-m", "evaluation." + module,
                   "--output-dir", f"/app/evaluation/results/final_verification_campaign/{label}/{name}"]
        manifest["commands"].append(command)
        (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        stage = {"name": name, "module": module, "started_at": datetime.now(timezone.utc).isoformat()}
        try:
            with (out / (name + ".log")).open("w", encoding="utf-8") as log:
                stage["exit_code"] = subprocess.run(command, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, timeout=240).returncode
        except subprocess.TimeoutExpired:
            stage.update(exit_code=None, error_type="TimeoutExpired")
        receipt = out / name / ("summary.json" if name == "surface" else "api.json")
        if receipt.exists():
            data = json.loads(receipt.read_text(encoding="utf-8"))
            stage["receipt_sha256"] = hashlib.sha256(receipt.read_bytes()).hexdigest()
            checks = data.get("checks", data.get("results", []))
            stage["passed_subchecks"] = sum(row.get("status") == "PASS" for row in checks)
            stage["failed_subchecks"] = sum(row.get("status") == "FAIL" for row in checks)
            stage["covered_case_ids"] = sorted({case for row in checks for case in row.get("case_ids", [])})
        stages.append(stage)
        summary = {"source_before": before, "source_after": fingerprint(), "stages": stages,
                   "all_stage_exit_codes_zero": all(row.get("exit_code") == 0 for row in stages),
                   "all_644_accepted": False, "finished_at": datetime.now(timezone.utc).isoformat(), "scope": manifest["scope"]}
        (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        print(json.dumps(stage), flush=True)
        if before != summary["source_after"]:
            raise RuntimeError("Source changed; stop without mixing versions")
    return 0 if summary["all_stage_exit_codes_zero"] else 1


def reconcile(label):
    out = BASE / label
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    for stage in summary["stages"]:
        receipt = out / stage["name"] / ("summary.json" if stage["name"] == "surface" else "api.json")
        data = json.loads(receipt.read_text(encoding="utf-8"))
        checks = data.get("checks", data.get("results", []))
        stage.update(passed_subchecks=sum(row.get("status") == "PASS" for row in checks),
                     failed_subchecks=sum(row.get("status") == "FAIL" for row in checks),
                     receipt_sha256=hashlib.sha256(receipt.read_bytes()).hexdigest(),
                     covered_case_ids=sorted({case for row in checks for case in row.get("case_ids", [])}))
    (out / "summary_reconciled.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    parser.add_argument("--reconcile-only", action="store_true")
    args = parser.parse_args()
    raise SystemExit(reconcile(args.label) if args.reconcile_only else run(args.label))
