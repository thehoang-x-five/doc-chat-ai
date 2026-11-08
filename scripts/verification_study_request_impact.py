"""Retain old scoped evidence only after a pinned Study-only source extension."""
from __future__ import annotations

import hashlib
import json
import xml.etree.ElementTree as ET

from review_to145_contracts import ROOT, BASE, fingerprint, runtime_fingerprint

PREVIOUS = {"backend": "57d588ac4ab1f240732eb66b8060f2513f90e83958308deb88319333e5136d9d",
            "runtime": "209c4018b3d2a5926bc73d12d3866698a38ec5648219e255f1090593edf39b4e"}
CHANGED = {"server/app/services/study/study_transformation_service.py"}
ADDED = {"server/tests/test_study_request_idempotency.py"}


def frozen_files():
    path = BASE / "20261101_to255_preflight_v1/manifest.json"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == "dda61a5f0cc6b8910303543bf1a126c72e1bb8572e8b7964f1417fa89a553165"
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["source_before"] == PREVIOUS["backend"] and data["starting_pass"] == 199
    return data["files"]


def verify_extension(digest=None):
    digest = digest or (lambda p: hashlib.sha256(p.read_bytes()).hexdigest())
    before = frozen_files()
    current = {p.relative_to(ROOT).as_posix(): digest(p)
               for folder in ("server/app", "server/tests") for p in (ROOT / folder).rglob("*.py")}
    assert set(current) - set(before) == ADDED and not set(before) - set(current)
    assert {p for p in before if current[p] != before[p]} == CHANGED
    full = BASE / "20261101_to255_fixed_full_v1"
    receipt = json.loads((full / "receipt.json").read_text())
    manifest = json.loads((full / "manifest.json").read_text(encoding="utf-8"))
    assert receipt["exit_code"] == 0 and receipt["error_type"] is None
    assert receipt["source_before"] == receipt["source_after"] == fingerprint()
    assert manifest["suite"] == "backend" and manifest["database"] == "thedocai_acceptance_20261024_r1" and manifest["redis_db"] == 14
    tests = ET.parse(full / "tests.xml").getroot().findall(".//testcase")
    assert len(tests) >= 1895 and all(t.find("failure") is None and t.find("error") is None for t in tests)
    assert {(t.get("classname"), t.get("name")) for t in tests if t.find("skipped") is not None} == {
        ("tests.test_research_audit", "test_official_adapter_uses_upstream_alignment_and_numeric_rules"),
        ("tests.test_study_audio_export", "test_live_existing_huhuhu_podcast_export_and_download"),
    }
    fixes = [t for t in tests if t.get("classname") == "tests.test_study_request_idempotency"]
    assert len(fixes) == 11 and all(t.find("skipped") is None for t in fixes)
    old_tests = ET.parse(BASE / "20261101_to200_fixed_full_v1/tests.xml").getroot().findall(".//testcase")
    passed = {(t.get("classname"), t.get("name")) for t in tests if t.find("skipped") is None}
    assert {(t.get("classname"), t.get("name")) for t in old_tests if t.find("skipped") is None} <= passed
    before_probe = json.loads((BASE / "20261101_to255_study_before_v1/probe.json").read_text())
    after_probe = json.loads((BASE / "20261101_to255_study_after_v1/probe.json").read_text())
    assert not before_probe["passed"] and before_probe["error_type"] is None
    assert len([c for c in before_probe["checks"] if not c["passed"]]) == 7
    assert after_probe["passed"] and len(after_probe["checks"]) == 22 and all(c["passed"] for c in after_probe["checks"])
    assert after_probe["source_before"] == after_probe["source_after"] == runtime_fingerprint()
    return dict(passed=True, current_backend=fingerprint(), current_runtime=runtime_fingerprint(),
                changed_files=sorted(CHANGED), added_files=sorted(ADDED),
                full_test_count=len(tests), skip_count=2, full_receipt_sha256=digest(full / "receipt.json"),
                junit_sha256=digest(full / "tests.xml"),
                scope="Explicit Study idempotency source extension and full regression, not retrospective live-flow rerun, deployment or research effectiveness.")
