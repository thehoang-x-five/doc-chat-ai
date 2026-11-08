"""Retain historical scoped evidence only after an explicit narrow impact gate."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "server/evaluation/results/final_verification_campaign"
BASELINE = {
    "backend": "ea71b2fbfa15a375a52b93d4442991ca659eaa4d7b2368be88713c69f2e71ebc",
    "runtime": "81424b23dc59f1089acb3f6ee5587b14bfa294192b995a5fd95fc4b93bab2bd4",
}
CHANGED = {"server/app/services/core/context_budget.py", "server/app/services/documents/document_cleaner.py"}
ADDED = {"server/tests/test_context_and_transcript_boundaries.py"}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_impact():
    from review_to145_contracts import fingerprint, runtime_fingerprint
    prior_path = BASE / "20261101_to200_source_before_v1/snapshot.json"
    second_path = BASE / "20261101_to200_source_before_v2/snapshot.json"
    assert digest(prior_path) == "4bc1cd99360c7c9e71a9f52e11845a6f6bae6ec6ac93304327f733c14cc45c48"
    assert digest(second_path) == "248d3834b3b8130d93eb3bc97e7215f523a0a0df84051e40724c2cf6985b9696"
    before, second = load(prior_path), load(second_path)
    assert before["backend_fingerprint"] == BASELINE["backend"]
    assert before["runtime_fingerprint"] == second["runtime_fingerprint"] == BASELINE["runtime"]
    assert second["runner_sha256"] == digest(ROOT / "server/evaluation/runner.py")
    current = {p.relative_to(ROOT).as_posix(): digest(p)
               for folder in ("server/app", "server/tests") for p in (ROOT / folder).rglob("*.py")}
    from verification_study_request_impact import PREVIOUS, frozen_files, verify_extension
    backend, runtime = fingerprint(), runtime_fingerprint()
    if backend != PREVIOUS["backend"]:
        verify_extension(digest)
        # Revalidate the historical review against its pinned file snapshot.
        # The new revision is verified separately, never written into old receipts.
        current = frozen_files()
        backend, runtime = PREVIOUS["backend"], PREVIOUS["runtime"]
    assert set(current) - set(before["files"]) == ADDED
    assert not set(before["files"]) - set(current)
    assert {p for p, h in before["files"].items() if current[p] != h} == CHANGED
    directory = BASE / "20261101_to200_fixed_full_v1"
    receipt, manifest = load(directory / "receipt.json"), load(directory / "manifest.json")
    assert receipt["exit_code"] == 0 and receipt["error_type"] is None
    assert receipt["source_before"] == receipt["source_after"] == backend
    assert manifest["suite"] == "backend" and manifest["database"] == "thedocai_acceptance_20261024_r1" and manifest["redis_db"] == 14
    tests = ET.parse(directory / "tests.xml").getroot().findall(".//testcase")
    assert len(tests) >= 1800
    assert all(t.find("failure") is None and t.find("error") is None for t in tests)
    assert {(t.attrib["classname"], t.attrib["name"]) for t in tests if t.find("skipped") is not None} == {
        ("tests.test_research_audit", "test_official_adapter_uses_upstream_alignment_and_numeric_rules"),
        ("tests.test_study_audio_export", "test_live_existing_huhuhu_podcast_export_and_download"),
    }
    fixes = [t for t in tests if t.attrib["classname"] == "tests.test_context_and_transcript_boundaries"]
    assert len(fixes) == 13 and all(t.find("skipped") is None for t in fixes)
    # Critical prior gates are re-executed, not retained solely on file existence.
    from review_to145_contracts import SPECS
    for required, _ in SPECS.values():
        for selector in required:
            module, name = selector.split("::")
            found = [t for t in tests if t.attrib["classname"] == module and t.attrib["name"].split("[")[0] == name]
            assert found and all(t.find("skipped") is None for t in found), selector
    return {"passed": True, "changed_files": sorted(CHANGED), "added_files": sorted(ADDED),
            "current_backend": backend, "current_runtime": runtime,
            "full_test_count": len(tests), "skip_count": sum(t.find("skipped") is not None for t in tests),
            "full_receipt_sha256": digest(directory / "receipt.json"), "junit_sha256": digest(directory / "tests.xml"),
            "scope": "Historical receipts retained with explicit narrow source-impact review and fresh full regression. No claim old live requests were rerun or fixed immutable serving images deployed."}


def source_matches(recorded, current, kind):
    if recorded == current:
        return True
    from verification_study_request_impact import PREVIOUS, verify_extension
    if recorded == PREVIOUS[kind]:
        return current == verify_extension()["current_" + kind]
    if recorded != BASELINE[kind]:
        return False
    result = verify_impact()
    return current == result["current_" + kind] or current == verify_extension()["current_" + kind]
