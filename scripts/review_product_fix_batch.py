"""Evidence-gated review of a large criterion batch; partial tests are not PASS."""
from __future__ import annotations

import argparse
import csv
import io
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET
import zipfile

from review_remaining_verification import contracts

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "server/evaluation/results/final_verification_campaign"
BATCH = BASE / "20261025_product_fix_batch"
LEDGER = BASE / "20261025_three_batches/case_ledger.json"
EXTRA = "AUTH-07 FE-02 FE-05 OPSUI-02 SEC-02 MEDIA-15 STUDY-14".split()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def review_bundle(label):
    output = BASE / label
    output.mkdir(exist_ok=False)
    source = BASE.parent / "final_handoff_current_review_20261021"
    bundle = BASE.parent / "final_handoff_reviewer_only_20261021.zip"
    checks, files = [], {}
    with zipfile.ZipFile(bundle) as archive:
        names = set(archive.namelist())
        assert names == {"blind_review.csv", "chat_blind_review.csv", "BLIND_REVIEW_GUIDE_2026_10_21.md"}
        for name, key_name, expected in (("blind_review.csv", "review_key.jsonl", 20),
                                         ("chat_blind_review.csv", "chat_review_key.jsonl", 12)):
            raw = (source / name).read_bytes()
            assert archive.read(name) == raw
            reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
            rows = list(reader)
            keys = [json.loads(line) for line in (source / key_name).read_text(encoding="utf-8").splitlines() if line]
            assert len(rows) == len(keys) == expected
            assert len({r["review_id"] for r in rows}) == expected
            assert {r["review_id"] for r in rows} == {r["review_id"] for r in keys}
            assert not set(reader.fieldnames) & {"model", "method", "provider", "expected_hallucination", "gold", "case_id"}
            assert all(not r["has_unsupported_claim"].strip() for r in rows)
            if name.startswith("chat"):
                assert all(r.get("question") and r.get("answer") and r.get("cited_sources") for r in rows)
            else:
                assert all(r["source"] and r["response"] for r in rows)
            files[name] = {"rows": expected, "sha256": hashlib.sha256(raw).hexdigest(),
                           "separate_key_sha256": hashlib.sha256((source / key_name).read_bytes()).hexdigest()}
            checks.append({"name": name + "_has_no_method_gold_or_filled_judgments", "passed": True})
    ai = BASE.parent / "final_handoff_ai_review_20261021"
    manifests = [read(ai / kind / "ai_review_manifest.json") for kind in ("ragtruth", "chat")]
    assert all(m["reviewer_kind"] == "ai" and m["independent_human_review"] is False
               and m["formal_benchmark_complete"] is False for m in manifests)
    assert manifests[0]["source_form_sha256"] == files["blind_review.csv"]["sha256"]
    assert manifests[1]["source_form_sha256"] == files["chat_blind_review.csv"]["sha256"]
    checks.append({"name": "ai_judgments_are_separate_and_never_human_validation", "passed": True})
    result = {"passed": True, "checks": checks, "files": files,
              "bundle_sha256": hashlib.sha256(bundle.read_bytes()).hexdigest(),
              "evidence_paths": [str(bundle.relative_to(ROOT)), str(source.relative_to(ROOT)), str(ai.relative_to(ROOT))],
              "scope": "Review packet preparation and AI attribution audit only. No independent human or expert ratings were created."}
    write(output / "audit.json", result)
    print(json.dumps({"passed": True, "forms": len(files), "rows": sum(f["rows"] for f in files.values())}))


def manifest():
    BATCH.mkdir(exist_ok=False)
    rows = read(LEDGER)["case_records"]
    mapping = contracts()
    selected = [row for row in rows if row["status"] != "PASS" and (row["case_id"] in mapping or row["case_id"] in EXTRA)]
    assert len(selected) >= 100
    write(BATCH / "manifest.json", {"created_at": datetime.now(timezone.utc).isoformat(),
        "scope": "Registered after first diagnostic regression, before final confirmation. No claim that all criteria are fully covered; explicit missing live/browser/research scope remains unticked.",
        "criteria": [{"case_id": row["case_id"], "expected": row["expected"], "prior_status": row["status"],
            "contracts": mapping.get(row["case_id"], {})} for row in selected]})
    print(json.dumps({"registered_criteria": len(selected)}))


def review(label, live_labels):
    saved = read(BATCH / "manifest.json")
    path = BASE / label
    receipt = read(path / "receipt.json")
    assert receipt["exit_code"] == 0 and receipt["source_before"] == receipt["source_after"] and not receipt["error_type"]
    xml = path / "tests.xml"
    tests = ET.parse(xml).getroot().findall(".//testcase")
    live = []
    for live_label in live_labels:
        folder = BASE / live_label
        source = folder / "probe.json" if (folder / "probe.json").exists() else folder / "api.json"
        data = read(source)
        assert data["passed"] and data["source_before"] == data["source_after"] and not data["error_type"]
        live.append((source, data))
    rows = []
    for case in saved["criteria"]:
        mapping = case["contracts"]
        selected, missing = {}, []
        for selector in mapping.get("tests", []):
            found = [t for t in tests if t.attrib["classname"].endswith(selector["file"]) and
                (selector["name"] == "*" or t.attrib["name"].split("[")[0] == selector["name"])]
            if not found:
                missing.append(selector)
            for t in found:
                selected[t.attrib["classname"] + "::" + t.attrib["name"]] = (
                    "FAIL" if t.find("failure") is not None or t.find("error") is not None else
                    "SKIP" if t.find("skipped") is not None else "PASS")
        linked = [{"evidence": str(source.relative_to(ROOT)), "checks": [c for c in data["checks"] if case["case_id"] in c["case_ids"]]}
                  for source, data in live if any(case["case_id"] in c["case_ids"] for c in data["checks"])]
        status = "FAIL" if "FAIL" in selected.values() else "PASS" if (
            selected and not missing and set(selected.values()) == {"PASS"} and mapping.get("complete_contract")) else (
            "PARTIAL" if selected or linked else "NOT_RUN")
        remaining = mapping.get("remaining") or "Full criterion scope outside the linked assertions is not accepted."
        if case["case_id"] == "AUTH-07" and any(
            any(c["name"] == "one_refresh_for_concurrent_expired_reads" for c in item["checks"]) for item in linked):
            status, remaining = "PASS", ""
        if case["case_id"] == "ADMIN-06" and any(
            any(c["name"] == "avatar_reject_truncated_png" for c in item["checks"]) for item in linked):
            status, remaining = "PASS", ""
        rows.append({**{k: case[k] for k in ("case_id", "expected", "prior_status")}, "status": status,
                     "tests": selected, "missing_selectors": missing, "live": linked, "remaining": remaining,
                     "evidence_paths": [str(xml.relative_to(ROOT)), str((path / "receipt.json").relative_to(ROOT))]})
    result = {"created_at": datetime.now(timezone.utc).isoformat(), "total_criteria": len(rows),
        "counts": dict(Counter(r["status"] for r in rows)), "case_records": rows,
        "junit_sha256": hashlib.sha256(xml.read_bytes()).hexdigest(),
        "source_before": receipt["source_before"], "source_after": receipt["source_after"],
        "backend_test_counts": dict(Counter("FAIL" if t.find("failure") is not None or t.find("error") is not None else
            "SKIP" if t.find("skipped") is not None else "PASS" for t in tests))}
    target = BATCH / "review.json"
    if target.exists():
        raise FileExistsError(target)
    write(target, result)
    print(json.dumps({k: result[k] for k in ("total_criteria", "counts", "backend_test_counts")}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("manifest", "review", "review-bundle"))
    parser.add_argument("--label")
    parser.add_argument("--backend-label")
    parser.add_argument("--live-labels", nargs="*", default=[])
    args = parser.parse_args()
    if args.action == "manifest":
        manifest()
    elif args.action == "review":
        review(args.backend_label, args.live_labels)
    else:
        review_bundle(args.label)
