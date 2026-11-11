"""Publish evidence-linked acceptance records without equating subtests to cases."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = ROOT / "server/evaluation/results/final_verification_campaign/20261025_three_batches"
PLAN = ROOT / "docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md"


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def relocate_ledger_evidence(records):
    """Resolve only manifest-owned moved documents; preserve old provenance."""
    manifest = read(ROOT / "docs/documentation_manifest.json")
    entries = manifest.get("files", manifest.get("relocations", []))
    moved = {entry["original"]: entry for entry in entries}
    for row in records:
        paths = []
        for original in row.get("evidence_paths", []):
            key = original.replace("\\", "/")
            entry = moved.get(key)
            if not (ROOT / key).is_file() and entry is not None:
                target = ROOT / entry["current"]
                assert target.is_file(), f"Missing relocated evidence: {key}"
                assert hashlib.sha256(target.read_bytes()).hexdigest() == entry["relocated_sha256"]
                row.setdefault("evidence_relocations", []).append({"original": key,
                    "current": entry["current"], "relocated_sha256": entry["relocated_sha256"]})
                original = entry["current"]
            paths.append(original)
        if "evidence_paths" in row:
            row["evidence_paths"] = paths


def apply_decision_contract_followup(records):
    from review_to145_contracts import SPECS, verify

    label = "20261031_to145_contracts_v2"
    root = CAMPAIGN.parent / label
    path = root / "criterion_review.json"
    if not path.exists():
        return
    saved = read(path)
    checked = verify(label)
    for key in ("case_records", "source_sha256", "receipt_sha256", "junit_sha256", "metadata_sha256", "test_count"):
        assert saved[key] == checked[key], f"Acceptance evidence changed: {key}"
    assert saved["passed"] and len(saved["case_records"]) == len(SPECS) == 20
    by_id = {row["case_id"]: row for row in records}
    for result in checked["case_records"]:
        row = by_id[result["case_id"]]
        assert row["status"] not in {"FAIL", "BLOCKED"}, "Contract tests cannot silently override a live failure/blocker"
        evidence = [path, root / "receipt.json", root / "tests.xml"]
        if row["case_id"] == "TOOL-01":
            evidence += [CAMPAIGN.parent / "20261031_to145_metadata_v1/summary.json",
                         CAMPAIGN.parent / "20261031_to145_metadata_v1/api.json"]
        row.update(status="PASS", coverage="criterion_contract_verified",
            actual=result["scope"], assertion_selectors=result["assertions"],
            evidence_kind=["OFFLINE (ledger/plan audit)" if row["case_id"] == "READY-08" else
                           "UNIT/INTEGRATION (real isolated DB; labelled provider doubles)"],
            blocker_or_fix_required=None)
        row.setdefault("evidence_paths", []).extend(p.relative_to(ROOT).as_posix() for p in evidence)


def apply_personal_scope_followup(records):
    from review_to170_batch import PATHS, verify

    review_path = CAMPAIGN.parent / "20261101_to170_review_v3/review.json"
    if not review_path.exists():
        return
    saved, checked = read(review_path), verify()
    assert saved == checked and len(checked["case_records"]) == 25
    by_id = {row["case_id"]: row for row in records}
    evidence = [review_path, *(CAMPAIGN.parent / p for p in PATHS.values()),
                CAMPAIGN.parent / "20261101_to170_contracts_v1/tests.xml"]
    for result in checked["case_records"]:
        row = by_id[result["case_id"]]
        assert row["status"] not in {"FAIL", "BLOCKED"}
        assert row["expected"] == result["expected"]
        row.update(status="PASS", coverage="criterion_scope_verified", actual=result["scope"],
            evidence_kind=[result["evidence_kind"]], blocker_or_fix_required=None)
        row.setdefault("evidence_paths", []).extend(p.relative_to(ROOT).as_posix() for p in evidence)


def apply_to200_followup(records):
    from review_to200_batch import PATHS, verify

    review_path = CAMPAIGN.parent / "20261101_to200_review_v2/review.json"
    if not review_path.exists():
        return
    saved, checked = read(review_path), verify()
    assert saved == checked and len(checked["case_records"]) == 29
    by_id = {row["case_id"]: row for row in records}
    evidence = [review_path, *(CAMPAIGN.parent / p for p in PATHS.values()),
                CAMPAIGN.parent / "20261101_to200_fixed_full_v1/tests.xml"]
    for result in checked["case_records"]:
        row = by_id[result["case_id"]]
        assert row["status"] not in {"FAIL", "BLOCKED"}, result["case_id"]
        assert row["expected"] == result["expected"]
        row.update(status="PASS", coverage="criterion_contract_verified", actual=result["scope"],
                   assertion_selectors=result["assertions"], blocker_or_fix_required=None,
                   evidence_kind=["SCOPED UNIT/INTEGRATION/BROWSER (explicit doubles; see original condition and receipt)"])
        row.setdefault("evidence_paths", []).extend(p.relative_to(ROOT).as_posix() for p in evidence)
    for row in records:
        if row["status"] == "PASS":
            row["source_impact_review"] = checked["impact"]
            row.setdefault("evidence_paths", []).append(review_path.relative_to(ROOT).as_posix())
    # The helper fix alone does not close the complete Chat context budget criterion.
    by_id["OAUTH-08"]["coverage"] = "partial"
    by_id["OAUTH-08"]["partial_run_notes"] = checked["excluded"]["OAUTH-08"]
    by_id["OAUTH-08"].setdefault("evidence_paths", []).extend(
        (p.relative_to(ROOT).as_posix() for p in (review_path, CAMPAIGN.parent / PATHS["browser"]))
    )
    by_id["RAG-13"]["coverage"] = "partial"
    by_id["RAG-13"]["partial_run_notes"] = (
        "Context helper now caps chunks by remaining query/prompt budget; new boundary regressions pass. "
        "Complete system/history/evidence packing and use of empty allocations in Chat are not closed. "
        "The original 28k-character helper counterexample exceeds the public 10k request limit; "
        "it is not presented as an observed public Chat request failure."
    )


def apply_to255_followup(records):
    from review_to255_batch import PATHS, verify

    path = CAMPAIGN.parent / "20261101_to255_review_v1/review.json"
    if not path.exists():
        return
    saved, checked = read(path), verify()
    assert saved == checked and len(checked["case_records"]) == 11
    by_id = {row["case_id"]: row for row in records}
    evidence = [path, *(CAMPAIGN.parent / p for p in PATHS.values()),
                CAMPAIGN.parent / "20261101_to255_fixed_full_v1/receipt.json",
                CAMPAIGN.parent / "20261101_to255_fixed_full_v1/tests.xml"]
    for result in checked["case_records"]:
        row = by_id[result["case_id"]]
        assert row["status"] not in {"FAIL", "BLOCKED"}, result["case_id"]
        assert row["expected"] == result["expected"]
        row.update(status="PASS", coverage="criterion_scope_verified", actual=result["scope"],
                   assertion_selectors=result["assertions"], blocker_or_fix_required=None,
                   evidence_kind=["SCOPED DB/BROWSER/CONTRACT; explicit fixture/provider/broker doubles where stated"])
        row.setdefault("evidence_paths", []).extend(p.relative_to(ROOT).as_posix() for p in evidence)
    for partial in checked["partial_records"]:
        row = by_id[partial["case_id"]]
        if row["status"] == "NOT_RUN":
            row.update(coverage="partial", partial_run_notes=partial["remaining"])
            row.setdefault("evidence_paths", []).append(path.relative_to(ROOT).as_posix())
    for row in records:
        if row["status"] == "PASS":
            row["source_extension_review"] = checked["source_impact"]
            row.setdefault("evidence_paths", []).append(path.relative_to(ROOT).as_posix())


def apply_release_followup(records):
    base = CAMPAIGN.parent
    followup = base / "20261026_tool_contract_after_v2/probe.json"
    if not followup.exists():
        return
    tool = read(followup)
    assert tool["passed"] and tool["source_before"] == tool["source_after"]
    assert len(tool["checks"]) == 7 and all(c["passed"] for c in tool["checks"])
    graph_path = base / "20261026_graph_identity_live_v4/summary.json"
    graph = read(graph_path)
    assert graph["passed"] and len(graph["checks"]) == 12
    assert graph["source_before"] == graph["source_after"]
    ingest_path = base / "20261026_ingestion_release_v1/summary.json"
    ingest = read(ingest_path)
    assert ingest["all_enriched"] and ingest["all_original_downloads_match"] and len(ingest["results"]) == 10
    assert ingest["source_unchanged"] and ingest["error_type"] is None
    release_path = base / "20261026_security_release_v1/release.json"
    release = read(release_path)
    assert release["deployed"] and not release["audit_clean"]
    assert len({row["image_id"] for row in release["after"]}) == 1
    oauth_path = base / "20261026_oauth_replicas_v2/api.json"
    oauth = read(oauth_path)
    assert oauth["passed"] and len(oauth["checks"]) == 18
    assert oauth["source_before"] == oauth["source_after"]
    bundle_path = base / "20261026_review_bundle_audit_v2/audit.json"
    bundle = read(bundle_path)
    assert bundle["passed"] and len(bundle["files"]) == 2
    accepted = {
        "OAUTH-03": (oauth_path, "LIVE-API + REDIS", "Missing, invalid, actually expired and replayed callback states return controlled errors. Owned refresh-session count and visible CloudCode grants are unchanged. No upstream consent was faked."),
        "OAUTH-04": (oauth_path, "INTEGRATION (independent processes + Redis)", "The state creator exits; three fresh Python processes load the actual auth module and compete for the shared Redis key. Exactly one consumes its bound payload. This is process/replica persistence, not an HTTP load-balancer or production restart test."),
        "HUMAN-01": (bundle_path, "OFFLINE (packet preparation)", "The reviewer-only ZIP has exactly two blank forms (20 source/response and 12 Chat pairs) plus the guide. IDs match separately stored keys; no method/model/gold columns or key files are distributed. ZIP bytes match the current-review source forms, not the stale alternate Chat copy. This does not certify that anyone graded it."),
        "HUMAN-05": (bundle_path, "OFFLINE (AI attribution)", "Separate AI manifests retain reviewer_kind=ai, independent_human_review=false and formal_benchmark_complete=false. Their source hashes match the untouched blank forms. No independent reviewer or expert score is invented."),
    }
    plan_path = base / "20261026_plan_contracts_v1/probe.json"
    if plan_path.exists():
        planning = read(plan_path)
        assert planning["passed"] and planning["source_before"] == planning["source_after"]
        assert len(planning["checks"]) == 24
        accepted.update({
            "AGENT-02": (plan_path, "UNIT (actual validator, nonexecuted handler doubles)", "Sixteen explicit invalid plan controls reject empty/oversized/schema-invalid, duplicate keys/sequences, unknown agents/tools/dependencies, cycles, unsupported capabilities, risk/timeout/parallel escalation and LLM-only tools before handler side effects."),
            "AGENT-03": (plan_path, "UNIT (actual scheduler)", "Actual validated two-branch DAG admits only ready acquisition tasks within width two, blocks Draft until both dependencies complete, orders Critic after Draft and rejects repeated completion. Repeated polls never reclaim running tasks; no distributed restart claim is inferred."),
        })
    final_receipt = base / "20261026_backend_tool_final_v3/receipt.json"
    if final_receipt.exists():
        backend = read(final_receipt)
        assert backend["exit_code"] == 0 and backend["source_before"] == backend["source_after"]
        tests = ET.parse(final_receipt.parent / "tests.xml").getroot().findall(".//testcase")
        assert len(tests) == 1685 and sum(t.find("skipped") is not None for t in tests) == 2
        assert all(t.find("error") is None and t.find("failure") is None for t in tests)
    generated_path = base / "20261026_generated_learning_after_v1/probe.json"
    if generated_path.exists():
        generated = read(generated_path)
        assert generated["passed"] and generated["source_before"] == generated["source_after"]
        assert len(generated["checks"]) == 16 and not generated["blocked_writes"]
        accepted["JOURNEY-04"] = (generated_path, "BROWSER (explicit synthetic learner)", "Opened a newly provider-generated three-question quiz in the real browser, intentionally selected wrong options and submitted 0/3. Controls confirm blank submission is disabled and failure does not fabricate a saved result; no direct DB answer/score edit or independent learner claim.")
    audit_path = base / "20261026_dependency_release_scan_v5/python.json"
    if not audit_path.exists():
        audit_path = base / "20261026_dependency_release_scan_v4/python.json"
    if not audit_path.exists():
        audit_path = base / "20261026_dependency_release_scan_v1/python.json"
    audit = read(audit_path)
    vulnerable = [row for row in audit["dependencies"] if row.get("vulns")]
    advisory_count = sum(len(row["vulns"]) for row in vulnerable)
    learning_paths = []
    learning_path = base / "20261026_learning_agent_live_v2/summary.json"
    if learning_path.exists():
        learning = read(learning_path)
        assert learning["protocol_passed"] and learning["decision_contract_passed"]
        assert learning["source_before"] == learning["source_after"]
        assert len(learning["checks"]) == 9 and all(c["passed"] for c in learning["checks"])
        focused_path = base / "20261026_confidence_agent_after_v1/receipt.json"
        focused = read(focused_path)
        assert focused["exit_code"] == 0 and focused["source_before"] == focused["source_after"]
        focused_tests = ET.parse(focused_path.parent / "tests.xml").getroot().findall(".//testcase")
        assert len(focused_tests) == 283 and all(
            all(t.find(tag) is None for tag in ("failure", "error", "skipped")) for t in focused_tests)
        deployment_path = base / "20261026_final_release_v4/release.json"
        deployment = read(deployment_path)
        assert deployment["deployed"] and deployment["source_before"] == focused["source_after"]
        assert deployment["image_source_fingerprint"] == focused["source_after"]
        learning_paths = [learning_path, focused_path, deployment_path,
                          base / "20261026_learning_agent_live_v1/summary.json",
                          base / "20261026_learning_replay_v11/summary.json"]
        replay = read(learning_paths[-1])
        assert replay["source_unchanged"] and replay["dataset_unchanged"] and replay["runner_unchanged"]
        assert replay["scenario_metrics"]["product_agent"]["count"] == 32
        assert replay["scenario_metrics"]["product_agent"]["all_constraints_rate"] == 1.0
    learning_browser_path = base / "20261026_learning_chat_browser_v2/probe.json"
    if learning_browser_path.exists():
        learning_browser = read(learning_browser_path)
        assert learning_browser["passed"] and len(learning_browser["checks"]) == 20
        assert learning_browser["source_before"] == learning_browser["source_after"]
    for row in records:
        case = row["case_id"]
        if case in accepted:
            path, kind, actual = accepted[case]
            row.update(status="PASS", coverage="criterion_scope_verified", actual=actual,
                       evidence_kind=[kind], blocker_or_fix_required=None,
                       evidence_paths=[str(path.relative_to(ROOT))])
        elif case in {"OAUTH-02", "OAUTH-07", "OAUTH-09", "OAUTH-10"} and row["status"] == "BLOCKED":
            row.update(status="NOT_RUN", coverage="partial", blocker_or_fix_required=None,
                       actual="Existing negative/configuration/owner/origin assertions are partial. The remaining local/browser scope is not blocked solely by unavailable Google consent and still requires explicit checks.")
        elif case == "FINAL-01":
            row.update(status="NOT_RUN", coverage="partial", blocker_or_fix_required=None,
                       actual="Observed equal-content graph defect fixed: two fresh PPTX sources retain separate chunk IDs/provenance; deleting the first preserves the second. Ten new uploads all reach Enriched and download with unchanged hashes. Full advertised export/identity/ownership acceptance remains broader than these probes.")
            row.setdefault("evidence_paths", []).extend(str(p.relative_to(ROOT)) for p in (graph_path, ingest_path))
        elif case in {"AGENT-04", "AGENT-10"}:
            row.update(coverage="partial", blocker_or_fix_required=None,
                       actual="New negative controls exposed missing schema enforcement, duplicate local calls, underscoped cache and raw handler exception text. Post-fix controls pass; full tool ACL/version/retry and persisted-trace coverage remains separate.")
            row.setdefault("evidence_paths", []).extend(str(p.relative_to(ROOT)) for p in (
                followup, base / "20261026_tool_contract_before/probe.json"))
        elif case in {"JOURNEY-05", "JOURNEY-09", "DECISION-01", "TASK-QUIZ-02", "TASK-QUIZ-04", "TASK-CARD-03", "TASK-CARD-04"} and generated_path.exists():
            row.update(coverage="partial")
            row.setdefault("evidence_paths", []).append(str(generated_path.relative_to(ROOT)))
            row["partial_run_notes"] = "Actual generated quiz/card browser flow passes after fixing premature results and retry keys. Read-only DB review links two quiz observations and one card review to the scoped profile. The API still stores client-calculated score summaries, not per-question answers or independent server grading; full criterion remains unticked."
            record_path = base / "20261026_learning_records_v2/review.json"
            if record_path.exists():
                record = read(record_path)
                assert record["passed"] and record["source_before"] == record["source_after"]
                row["evidence_paths"].append(str(record_path.relative_to(ROOT)))
        elif case in {"SEC-12", "GATE-E"}:
            row.update(status="FAIL", actual=f"Compatible shared-image update passes pip check/CPU assertion. The full post-registry snapshot has 1,683 passing tests and two skips; v11 confidence follow-up has 283 passing Agent tests. Actual immutable release scan still has {advisory_count} advisory records in {len(vulnerable)} packages; no clean-audit or production/SLO claim.",
                       blocker_or_fix_required="Remaining packages require an explicit compatibility/migration plan; dependency audit and unmeasured security/recovery/capacity gates are not waived.")
            row.setdefault("evidence_paths", []).extend(str(p.relative_to(ROOT)) for p in (audit_path, release_path))
            if learning_paths:
                row["evidence_paths"].append(str((base / "20261026_final_release_v4/release.json").relative_to(ROOT)))
        if learning_paths and case in {"DECISION-05", "DECISION-08", "DECISION-10", "DECISION-11", "DECISION-13", "AGENT-09"}:
            if row["status"] == "NOT_RUN":
                row["coverage"] = "partial"
            row.setdefault("evidence_paths", []).extend(str(p.relative_to(ROOT)) for p in learning_paths)
            row["learning_followup"] = "Actual browser practice created the scoped observations. A subsequent live Agent refusal exposed a ranker/Critic overall-confidence mismatch; v11 diagnoses below 0.4 instead of inflating confidence. Nine post-fix HTTP/DB checks and 283 focused Agent tests pass. The 32 reused AI-authored constraints are development replay, not expert utility or learning gain. The preceding full 1,683-test snapshot predates v11."
        if learning_browser_path.exists() and case in {"DECISION-15", "APPROVAL-09", "FE-09"}:
            if row["status"] == "NOT_RUN":
                row["coverage"] = "partial"
            row.setdefault("evidence_paths", []).append(str(learning_browser_path.relative_to(ROOT)))
            row["learning_ui_followup"] = "Actual saved learner-only decision reloaded in four desktop/mobile VI/EN theme combinations; confidence, five-minute limit and citations preserved without approval buttons. Narrow AI-answer width improved. Not cross-user profile-cache, every trace control or every unrelated prompt coverage."


def apply_quiz_grading_followup(records):
    base = CAMPAIGN.parent
    browser_path = base / "20261026_generated_server_grading_v1/probe.json"
    if not browser_path.exists():
        return
    paths = {
        "browser": browser_path,
        "api": base / "20261026_quiz_grading_live_v1/probe.json",
        "records": base / "20261026_server_grading_records_v1/review.json",
        "analytics": base / "20261026_analytics_server_grading_v1/probe.json",
    }
    for name, count in {"browser": 20, "api": 15, "records": 7, "analytics": 8}.items():
        receipt = read(paths[name])
        assert receipt["passed"] and receipt["source_before"] == receipt["source_after"]
        assert len(receipt["checks"]) == count and all(c["passed"] for c in receipt["checks"])
    regression_path = base / "20261026_server_grading_regression_v1/receipt.json"
    regression = read(regression_path)
    assert regression["exit_code"] == 0 and regression["source_before"] == regression["source_after"]
    tests = ET.parse(regression_path.parent / "tests.xml").getroot().findall(".//testcase")
    assert len(tests) == 344 and all(all(t.find(tag) is None for tag in ("failure", "error", "skipped")) for t in tests)
    deployment_path = base / "20261026_final_release_v5/release.json"
    deployment = read(deployment_path)
    assert deployment["deployed"] and deployment["image_source_fingerprint"] == regression["source_after"]
    frontend_path = base / "20261026_frontend_server_grading_final/receipt.json"
    frontend = read(frontend_path)
    assert frontend["source_before"] == frontend["source_after"] and all(code == 0 for code in frontend["exit_codes"].values())
    failure_copy_path = base / "20261026_quiz_failure_copy_final/probe.json"
    failure_copy = read(failure_copy_path)
    assert failure_copy["passed"] and len(failure_copy["checks"]) == 7
    assert failure_copy["source_before"] == failure_copy["source_after"]
    accepted = {
        "TASK-QUIZ-02": "Actual generated quiz: blank submission disabled; changed selections, four distinct A/B/C/D rows, result and every explanation reviewed in browser. Backend grades the locked stored key, not forged client summaries; invalid answers and old summary-only payloads fail closed. New per-question answers and grading version persist. This is self-study, not proctored or independent content validation.",
        "JOURNEY-05": "Actual generated quiz submitted intentionally wrong and then correctly through browser. Stored answers, server scores, explanations and exactly one observation per attempt reconcile read-only with DB/mastery/profile; labelled failed submission adds none. No DB score/answer adjustment was made.",
        "JOURNEY-06": "Actual learner-only Chat after synthetic browser practice returns a cited five-minute diagnostic for the low-confidence profile, preserves its 30% score, and persists exactly one scoped recommendation/decision without an unnecessary approval. Nine HTTP/DB checks and four browser views verify the saved result. A later quiz grading change does not reinterpret that historical profile or claim learning gain.",
    }
    for row in records:
        case = row["case_id"]
        if case in accepted:
            row.update(status="PASS", coverage="criterion_scope_verified", actual=accepted[case],
                       evidence_kind=["BROWSER + LIVE-API + READ-ONLY DB (synthetic learner)"], blocker_or_fix_required=None)
        if case in {"TASK-QUIZ-02", "TASK-QUIZ-04", "JOURNEY-05", "JOURNEY-09", "DECISION-01", "DECISION-02"}:
            row.setdefault("evidence_paths", []).extend(str(p.relative_to(ROOT)) for p in [*paths.values(), regression_path, deployment_path, frontend_path, failure_copy_path])
            row["server_grading_followup"] = "New API requires an ordered answer vector; server-quiz-grading:v1 persists it in attempt/observation metadata. Historical client-summary rows remain unchanged. Both frontend callers send answers and use returned scores; retry keys are stable and changed-payload reuse rejects. Broader download, every role/format and educational effectiveness still need their own evidence."
            row["partial_run_notes"] = row["server_grading_followup"]
        if case == "JOURNEY-06":
            row.setdefault("evidence_paths", []).extend(str(p.relative_to(ROOT)) for p in (
                base / "20261026_learning_agent_live_v2/summary.json", base / "20261026_learning_chat_browser_v2/probe.json"))
        if case in {"SEC-12", "GATE-E"}:
            row.setdefault("evidence_paths", []).append(str(deployment_path.relative_to(ROOT)))


def apply_study_live_followup(records):
    base = CAMPAIGN.parent
    admission_path = base / "20261026_comparison_admission_v2.json"
    media_path = base / "20261026_podcast_export_v2/evidence.json"
    if not admission_path.exists() or not media_path.exists():
        return
    admission, media = read(admission_path), read(media_path)
    assert admission["passed"] and len(admission["checks"]) == 4
    assert all(check["passed"] for check in admission["checks"])
    assert media["passed"] and all(media["checks"].values())
    media_file = media_path.parent / Path(media["media_path"]).name
    assert media_file.stat().st_size == media["bytes"]
    assert hashlib.sha256(media_file.read_bytes()).hexdigest() == media["sha256"]
    assert media["artifact_type"] == "audio_script" and media["mean_volume_db"] > -70
    accepted = {
        "TASK-COMPARE-01": (admission_path, "Live API rejects one source or repeated IDs with 422 and creates no Job. The two-source run snapshots exactly the selected document IDs, without a third source. This closes admission only, not comparison content quality."),
        "TASK-POD-04": (media_path, "New generated podcast exported by the live Celery worker: real MP3 downloaded (2241957 bytes), matching SHA-256, decoded with FFmpeg, audible mean -18.8 dB and approximately 300 seconds within the requested range. This does not certify browser playback or voice naturalness."),
    }
    by_id = {row["case_id"]: row for row in records}
    for case, (path, actual) in accepted.items():
        by_id[case].update(status="PASS", coverage="criterion_scope_verified", actual=actual,
            evidence_kind=["LIVE-API + READ-ONLY DB" if case == "TASK-COMPARE-01" else "LIVE-MEDIA + FFPROBE + DECODE"],
            blocker_or_fix_required=None)
        by_id[case].setdefault("evidence_paths", []).append(str(path.relative_to(ROOT)))
    latest = {}
    for name in (
        "20261026_all_tasks_live_v1.json", "20261026_failed_tasks_live_v2.json",
        "20261026_remaining_tasks_live_v3.json", "20261027_native_lesson_live_v4.json",
        "20261027_native_lesson_retry_v5.json", "20261027_native_lesson_live_v6.json",
        "20261027_native_lesson_retry_v7.json", "20261028_native_lesson_live_v8.json",
        "20261028_native_lesson_retry_v9.json", "20261028_outline_live_v4.json",
        "20261028_native_lesson_live_v10.json",
        "20261030_native_lesson_retry_v11.json", "20261030_outline_retry_v5.json",
        "20261030_native_lesson_live_v12.json",
        "20261030_native_lesson_retry_v13.json",
        "20261030_native_lesson_live_v14.json",
        "20261030_native_lesson_retry_v15.json",
    ):
        path = base / name
        if not path.exists():
            continue
        result = read(path)
        outcomes = result.get("results")
        if outcomes is None:
            final = result.get("final", {})
            outcomes = {final.get("artifact_type", "five_min_lesson"):
                        {"run_id": result["run_id"], "status": final.get("status")}}
        for kind, outcome in outcomes.items():
            if outcome.get("status") in {"DONE", "ERROR"}:
                assert result["source_unchanged"]
                latest[kind] = (outcome, path)
    shape_cases = {"flashcards": "TASK-CARD-01", "compare_sources": "TASK-COMPARE-02",
                   "audio_script": "TASK-POD-01", "study_plan": "TASK-PLAN-01", "five_min_lesson": "TASK-VIDEO-01"}
    for kind, case in shape_cases.items():
        if kind not in latest:
            continue
        outcome, path = latest[kind]
        row = by_id[case]
        row.setdefault("evidence_paths", []).append(str(path.relative_to(ROOT)))
        if outcome["status"] == "ERROR":
            row.update(status="FAIL", coverage="observed_live_failure", actual=f"Latest completed generation for {kind} ended ERROR; retained run {outcome['run_id']}. No success inferred from regression tests.",
                       blocker_or_fix_required="Fix the actual failure and finish the remaining task-specific acceptance evidence.")
        else:
            row.update(coverage="partial", partial_run_notes=f"Latest {kind} generation and reload succeed. Content, every UI interaction and export requirements are not all closed by that fact.")
    plan_path = base / "20261027_plan_activity_progress_v3/probe.json"
    if plan_path.exists():
        plan = read(plan_path)
        assert plan["passed"] and not plan["errors"] and not plan["blocked_writes"]
        assert len(plan["checks"]) == 15 and all(check["passed"] for check in plan["checks"])
        assert plan["plan_snapshot"]["artifact_type"] == "study_plan"
        assert len(plan["plan_snapshot"]["days"]) == 7
        assert all(day["activity_count"] > 0 and day["deliverable_count"] > 0 for day in plan["plan_snapshot"]["days"])
        for case, actual in {
            "TASK-PLAN-01": "Real generated seven-day plan reloads as a study_schedule, each day has a topic, objective, positive duration, activities and deliverable. Browser desktop/mobile opens this saved plan without video tabs. Shape acceptance only, not expert educational utility or mastery correctness.",
            "TASK-PLAN-03": "Real generated plan in desktop EN/mobile VI renders each activity as its own checkbox, source-based reference answers are not checkbox buttons, progress matches only nonempty activity IDs, and save/API/reload preserve the exact state and percentage. No video tab is present.",
        }.items():
            by_id[case].update(status="PASS", coverage="criterion_scope_verified", actual=actual,
                evidence_kind=["GENERATED OUTPUT + LIVE API + BROWSER"], blocker_or_fix_required=None)
            by_id[case].setdefault("evidence_paths", []).append(str(plan_path.relative_to(ROOT)))
        persistence_path = base / "20261027_generated_planning_persistence_v1/api.json"
        if persistence_path.exists():
            persistence = read(persistence_path)
            assert persistence["passed"] and persistence["source_before"] == persistence["source_after"]
            assert persistence["fixture"]["artifacts"]["study_plan"] == plan["fixture"]["artifact_id"]
            checks = {check["name"]: check for check in persistence["checks"]}
            for name in ("exact_progress_source_payload_and_marker_survive_reload",
                         "viewer_outsider_anonymous_cannot_write_progress_or_notebook",
                         "notebook_exact_content_one_fact_and_idempotent_marker",
                         "download_exact_generated_utf8_after_save"):
                assert checks["study_plan_" + name]["status"] == "PASS"
            by_id["TASK-PLAN-04"].update(status="PASS", coverage="criterion_scope_verified",
                actual="The same real generated plan passes desktop/mobile tick-save-reload, exact API progress/source payload persistence, one exact notebook fact and idempotent marker, and exact UTF-8 Markdown download. Workspace viewer, outsider and anonymous progress/notebook writes are denied by the backend. Original progress restored; no enrichment-completion or expert-utility claim.",
                evidence_kind=["GENERATED OUTPUT + LIVE API + BROWSER + READ-ONLY DB"], blocker_or_fix_required=None)
            by_id["TASK-PLAN-04"].setdefault("evidence_paths", []).extend(
                str(path.relative_to(ROOT)) for path in (plan_path, persistence_path))
            by_id["TASK-OUTLINE-04"].setdefault("evidence_paths", []).append(str(persistence_path.relative_to(ROOT)))
            if by_id["TASK-OUTLINE-04"]["status"] == "NOT_RUN":
                by_id["TASK-OUTLINE-04"]["coverage"] = "partial"
            outline_path = base / "20261028_generated_outline_progress_v1/probe.json"
            if outline_path.exists():
                outline = read(outline_path)
                assert outline["passed"] and len(outline["checks"]) == 11
                assert not outline["errors"] and not outline["blocked_writes"]
                assert all(check["passed"] for check in outline["checks"])
                assert outline["fixture"]["artifact_id"] == persistence["fixture"]["artifacts"]["exam_outline"]
                for name in ("exact_progress_source_payload_and_marker_survive_reload",
                             "viewer_outsider_anonymous_cannot_write_progress_or_notebook",
                             "notebook_exact_content_one_fact_and_idempotent_marker",
                             "download_exact_generated_utf8_after_save"):
                    assert checks["exam_outline_" + name]["status"] == "PASS"
                by_id["TASK-OUTLINE-04"].update(status="PASS", coverage="criterion_scope_verified",
                    actual="The real generated outline passes desktop/mobile mastery-toggle/save/reload and exact API progress/source payload persistence. Notebook stores one exact fact, repeated save is idempotent, Markdown download matches all UTF-8 bytes. Viewer, outsider and anonymous writes are rejected. Original progress and membership restored; content presentation and expert assessment remain separate.",
                    evidence_kind=["GENERATED OUTPUT + LIVE API + BROWSER + READ-ONLY DB"], blocker_or_fix_required=None)
                by_id["TASK-OUTLINE-04"].setdefault("evidence_paths", []).append(str(outline_path.relative_to(ROOT)))
    outline_before = base / "20261028_generated_outline_completeness_v3/probe.json"
    if outline_before.exists():
        observed = read(outline_before)
        shape_check = next(check for check in observed["checks"] if check["name"] == "structured_outline_has_prioritized_topics_not_an_exam")
        if not shape_check["passed"]:
            by_id["TASK-OUTLINE-01"].update(status="FAIL", coverage="observed_live_failure",
                actual="The saved default-prompt generated outline has only three topics although its saved prompt requests five to ten. Browser progress controls pass separately; the quantity failure is retained.",
                blocker_or_fix_required="Generate and verify a corrected outline through the normal durable workflow.")
            by_id["TASK-OUTLINE-01"].setdefault("evidence_paths", []).append(str(outline_before.relative_to(ROOT)))
    if "exam_outline" in latest:
        outcome, path = latest["exam_outline"]
        if outcome["status"] == "ERROR":
            by_id["TASK-OUTLINE-01"].update(
                actual=f"The earlier saved outline had three topics instead of five to ten. A later source-gated generation still ended ERROR; latest retained run {outcome['run_id']}. The quantity guard is implemented, but there is no accepted replacement from this run. Browser progress passing does not close the failed generation.",
                blocker_or_fix_required="Finish a source-supported durable outline and its task-specific browser checks.",
            )
        by_id["TASK-OUTLINE-01"].setdefault("evidence_paths", []).append(str(path.relative_to(ROOT)))
    outline_after = base / "20261028_generated_outline_completeness_v4/probe.json"
    generation_path = base / "20261028_outline_live_v4.json"
    if (base / "20261030_generated_outline_completeness_v5/probe.json").exists():
        outline_after = base / "20261030_generated_outline_completeness_v5/probe.json"
        generation_path = base / "20261030_outline_retry_v5.json"
    if outline_after.exists() and generation_path.exists():
        after, generation = read(outline_after), read(generation_path)
        if after["passed"]:
            assert generation["source_unchanged"]
            if "results" in generation:
                assert generation["results"]["exam_outline"]["verified"]
                output_id = generation["results"]["exam_outline"]["output_id"]
            else:
                assert generation["passed"] and generation["output_verified"]
                assert generation["final"]["artifact_type"] == "exam_outline" and generation["final"]["status"] == "DONE"
                output_id = generation["final"]["result"]["output_id"]
            assert after["fixture"]["artifact_id"] == output_id
            assert len(after["checks"]) == 18 and all(check["passed"] for check in after["checks"])
            assert not after["errors"] and not after["blocked_writes"]
            topics = after["outline_snapshot"]["topics"]
            assert 5 <= len(topics) <= 10 and all(topic["complete_fields"] for topic in topics)
            by_id["TASK-OUTLINE-01"].update(status="PASS", coverage="criterion_scope_verified",
                actual="Corrected durable generation returns five to ten prioritized topics with weights, knowledge, question types, common errors, review methods and mastery checks. Real browser opens every title and last-topic content without video tabs or turning the outline into an exam. Structure only, not expert factual coverage.",
                evidence_kind=["GENERATED OUTPUT + LIVE API + BROWSER"], blocker_or_fix_required=None)
            by_id["TASK-OUTLINE-01"].setdefault("evidence_paths", []).extend(str(path.relative_to(ROOT)) for path in (outline_after, generation_path))
    presentation_path = base / "20261030_generated_outline_presentation_v6/probe.json"
    if presentation_path.exists():
        presentation = read(presentation_path)
        generation = read(base / "20261030_outline_retry_v5.json")
        assert presentation["passed"] and len(presentation["checks"]) == 20
        assert all(check["passed"] for check in presentation["checks"])
        assert not presentation["errors"] and not presentation["blocked_writes"]
        assert generation["passed"] and generation["output_verified"] and generation["source_unchanged"]
        assert presentation["fixture"]["artifact_id"] == generation["final"]["result"]["output_id"]
        by_id["TASK-OUTLINE-03"].update(status="PASS", coverage="criterion_scope_verified",
            actual="The owned generated outline renders readable bullets and mastery controls in desktop EN/mobile VI. No repeated field labels or raw Markdown, no video tab; source math fits, all topic titles and the last bullet are reachable. Twenty browser assertions pass, progress is restored. Content/gold assessment remains separate.",
            evidence_kind=["GENERATED OUTPUT + BROWSER + LIVE API"], blocker_or_fix_required=None)
        by_id["TASK-OUTLINE-03"].setdefault("evidence_paths", []).append(str(presentation_path.relative_to(ROOT)))
    for label in ("20261030_storyboard_correction_context_v1", "20261030_storyboard_cardinality_v2",
                  "20261030_translation_contract_after_v2", "20261030_shot_boundaries_after_v2",
                  "20261030_fallback_sentence_after_v2", "20261030_study_sentence_final_v3",
                  "20261030_native_edit_fidelity_after_v2", "20261030_study_fidelity_final_v5"):
        path = base / label / "receipt.json"
        if not path.exists():
            continue
        receipt = read(path)
        assert receipt["exit_code"] == 0 and receipt["source_before"] == receipt["source_after"]
        for case in ("TASK-VIDEO-01", "MEDIA-07", "MEDIA-08", "MEDIA-09"):
            row = by_id[case]
            row.setdefault("evidence_paths", []).append(str(path.relative_to(ROOT)))
            row["storyboard_followup"] = "Bounded correction receives rejected drafts as untrusted data; layout/count errors, sentence-aware shot boundaries and whole-sentence fallback have focused regressions. Provider doubles and synthetic encoder tests are not a successful live media export."
            if row["status"] == "NOT_RUN":
                row["coverage"] = "partial"
    fidelity_path = base / "20261030_reference_fidelity_real_pair_v1.json"
    if fidelity_path.exists():
        fidelity = read(fidelity_path)
        assert fidelity["source_unchanged"] and fidelity["persisted_metadata_unchanged"]
        assert not fidelity["calls"] and fidelity["reference_fidelity"]["passed"] is False
        row = by_id["TASK-VIDEO-01"]
        row.setdefault("evidence_paths", []).append(str(fidelity_path.relative_to(ROOT)))
        row["image_fidelity_followup"] = "Read-only appearance proxies reject the observed native edit that erased part of a curve despite passing OCR. This assisted diagnostic is not a successful end-to-end video. Image policy v3 requires the fidelity attestation on repairs; MP4 cache v3 rejects older policy exports. The latest ordinary generation remains failed."
    cache_path = base / "20261031_video_cache_live_v2.json"
    contracts_path = base / "20261031_media_contracts_after_v2/receipt.json"
    release_path = base / "20261031_study_release_v22/release.json"
    if all(path.exists() for path in (cache_path, contracts_path, release_path)):
        cache, contracts, release = read(cache_path), read(contracts_path), read(release_path)
        assert cache["passed"] and not cache.get("error_type")
        assert cache["source_before"] == cache["source_after"]
        assert len(cache["artifacts"]) == 2 and len({a["artifact_id"] for a in cache["artifacts"]}) == 2
        assert len(cache["checks"]) == 10 and all(check["passed"] for check in cache["checks"])
        assert all(a["stored_policy"] == "lesson-mp4:v2" and a["current_policy"] == "lesson-mp4:v3"
                   and a["status_http"] == 200 and a["download_http"] == 409
                   and a["metadata_before"] == a["metadata_after"] for a in cache["artifacts"])
        assert contracts["exit_code"] == 0 and contracts["source_before"] == contracts["source_after"]
        assert release["deployed"] and release["image_source_fingerprint"] == contracts["source_after"]
        tests = ET.parse(contracts_path.parent / "tests.xml").getroot().findall(".//testcase")
        for name in ("test_distinct_shots_merge_fresh_locked_metadata", "test_force_replaces_existing_slot_and_cleans_only_previous_assets",
                     "test_same_slot_reuses_concurrent_winner_without_erasing_others", "test_legacy_video_cache_is_not_reported_ready_or_downloaded"):
            matched = [test for test in tests if test.attrib["name"].split("[")[0] == name]
            assert matched and all(all(test.find(tag) is None for tag in ("failure", "error", "skipped")) for test in matched)
        row = by_id["MEDIA-11"]
        row.update(status="PASS", coverage="criterion_scope_verified", blocker_or_fix_required=None,
            actual="Actual-service deterministic image regeneration interleavings invalidate old MP4 metadata while preserving unrelated audio and a concurrent winner's new export; provider/storage/transaction doubles are labelled. On deployed v22, two real owned MP4 v2 objects remain stored and metadata unchanged, export status requires regeneration and authenticated download returns 409 under v3. This cache/invalidation gate is not a new MP4 render, visual accuracy or complete video acceptance.",
            evidence_kind=["LIVE API + READ-ONLY DB/OBJECT + LABELLED CONTRACT REGRESSION"])
        row.setdefault("evidence_paths", []).extend(str(path.relative_to(ROOT))
            for path in (cache_path, contracts_path, contracts_path.parent / "tests.xml", release_path))
    for filename in ("20261026_generated_task_views_initial_v1/probe.json", "20261026_generated_task_views_retry_v2/probe.json"):
        path = base / filename
        if not path.exists():
            continue
        probe = read(path)
        assert probe["passed"]
        for case in ("STUDY-15", "FE-08", "FE-09", "FE-10"):
            row = by_id[case]
            row.setdefault("evidence_paths", []).append(str(path.relative_to(ROOT)))
            if row["status"] == "NOT_RUN":
                row["coverage"] = "partial"


def apply_latest_backend_review(records):
    directory = CAMPAIGN.parent / "20261027_all_backend_study_final_v1"
    newer = CAMPAIGN.parent / "20261027_all_backend_offline_final_v2"
    if (newer / "criterion_review_v1.json").exists():
        directory = newer
    final = CAMPAIGN.parent / "20261027_all_backend_storyboard_final_v3"
    if (final / "criterion_review_v1.json").exists():
        directory = final
    path = directory / "criterion_review_v1.json"
    if not path.exists():
        return
    receipt, review = read(directory / "receipt.json"), read(path)
    assert receipt["exit_code"] == 0 and receipt["source_before"] == receipt["source_after"]
    assert review["junit_sha256"] == hashlib.sha256((directory / "tests.xml").read_bytes()).hexdigest()
    by_id = {row["case_id"]: row for row in records}
    for checked in review["case_records"]:
        row = by_id[checked["case_id"]]
        assert checked["expected"] == row["expected"]
        row.setdefault("evidence_paths", []).extend(checked["evidence_paths"] + [str(path.relative_to(ROOT))])
        row["latest_backend_assertion_status"] = checked["status"]
        if row["status"] == "NOT_RUN":
            row["coverage"] = "partial"
            row["remaining_followup"] = checked["remaining"]
    # A regression receipt is linked, not converted into additional live acceptances.


def apply_remaining_review(records):
    review_path = CAMPAIGN.parent / "20261025_remaining_backend/criterion_review_v2.json"
    review = read(review_path)
    xml_path = review_path.parent / "tests.xml"
    receipt = read(review_path.parent / "receipt.json")
    assert review["junit_sha256"] == hashlib.sha256(xml_path.read_bytes()).hexdigest()
    assert receipt["exit_code"] == 0 and receipt["source_before"] == receipt["source_after"]
    assert review["test_counts"] == {"PASS": 1629, "SKIP": 2}
    by_id = {row["case_id"]: row for row in records}
    for checked in review["case_records"]:
        row = by_id[checked["case_id"]]
        assert checked["expected"] == row["expected"]
        row.setdefault("evidence_paths", []).extend(checked["evidence_paths"] + [str(review_path.relative_to(ROOT))])
        if row["status"] != "NOT_RUN":
            continue
        if checked["status"] == "PASS":
            row.update(status="PASS", coverage="criterion_contract_verified", actual="Reviewed assertions pass in the current full backend run; see criterion_review_v2 for exact tests and labelled dependency doubles.",
                evidence_kind=[checked["evidence_kind"]], blocker_or_fix_required=None)
        else:
            row.update(coverage="partial", remaining_followup=checked["remaining"],
                partial_run_notes="Focused contract assertions executed; the full criterion is not accepted. " + checked["remaining"])
    paths = {
        "api": CAMPAIGN.parent / "20261025_remaining_api_v2/api.json",
        "oauth": CAMPAIGN.parent / "20261025_remaining_oauth_v2/api.json",
        "agent": CAMPAIGN.parent / "20261025_remaining_agent_scope/api.json",
    }
    evidence = {}
    for name, path in paths.items():
        result = read(path)
        assert result["passed"] and result["error_type"] is None
        assert result["source_before"] == result["source_after"]
        assert all(check["status"] == "PASS" for check in result["checks"])
        evidence[name] = result
    accepted = {
        "SETUP-04": ("api", "Fresh API-created owned workspace has zero documents/conversations/artifacts/facts/observations/jobs before explicit labelled seeding."),
        "SETUP-10": ("api", "Labelled conversation fixtures at 0/1/20/21/100/101; live pagination preserves actual totals and page boundaries. Fixture rows are not generated conversations."),
        "OAUTH-06": ("oauth", "Real Redis TTL and local HTTP exchange enforce wrong-tab rejection, actual expiry and single consumption across three simultaneous requests. Exchange payload uses a disposable account's real password session; this is not Google consent."),
        "AGENT-18": ("agent", "All six run/step/event/decision/recommendation/approval read endpoints checked for owner, workspace owner/editor/viewer/outsider/anonymous and revoked run owner. Membership alone cannot read another user's run. Fixture run was explicitly seeded, not model-generated."),
    }
    for case, (name, actual) in accepted.items():
        row = by_id[case]
        if row["status"] == "NOT_RUN" or case == "OAUTH-06" and row["status"] == "BLOCKED":
            row.update(status="PASS", coverage="criterion_scope_verified", actual=actual, evidence_kind=["LIVE-API (labelled fixtures)"], blocker_or_fix_required=None)
        row.setdefault("evidence_paths", []).append(str(paths[name].relative_to(ROOT)))
    for name, result in evidence.items():
        for case in {case for check in result["checks"] for case in check["case_ids"]}:
            row = by_id[case]
            row.setdefault("evidence_paths", []).append(str(paths[name].relative_to(ROOT)))
            if row["status"] == "NOT_RUN":
                row["coverage"] = "partial"
                row["live_partial_notes"] = result["scope"]
    conversations_path = CAMPAIGN.parent / "20261025_remaining_conversation_browser_v2/probe.json"
    conversations = read(conversations_path)
    assert conversations["error_type"] is None and not conversations["errors"]
    assert conversations["source_before"] == conversations["source_after"]
    failures = [check["name"] for check in conversations["checks"] if not check["passed"]]
    assert failures == ["failed_pin_rolls_back_display_to_server"]
    assert all(check["passed"] for check in conversations["checks"] if "STREAM-11" in check["case_ids"])
    by_id["STREAM-11"].update(status="PASS", coverage="criterion_scope_verified", actual="Owned live API checked pagination at 0/1/20/21/100/101, rename/pin/archive/restore/note/bulk boundaries and mixed-scope denial. Browser loaded 101 unique rows, archived/restored across caches, cancelled bulk delete with Escape, deleted exactly one and reloaded 100 remaining. Separate pin-failure rollback defect remains FE-05.", evidence_kind=["LIVE-API + BROWSER (seeded empty conversations)"], blocker_or_fix_required=None)
    by_id["STREAM-11"].setdefault("evidence_paths", []).append(str(conversations_path.relative_to(ROOT)))
    by_id["FE-05"].update(status="FAIL", coverage="observed_unresolved_issue", actual="Labelled browser HTTP 503 on pin leaves the row visibly pinned while a real API read confirms is_pinned=false. UI recovers after reload; successful pin/archive/bulk flows still pass.", evidence_kind=["BROWSER (labelled HTTP 503)"],
        blocker_or_fix_required="S2: roll back or reconcile optimistic pin state on request failure. Deferred at the user's request; not fixed in this testing batch.")
    by_id["FE-05"].setdefault("evidence_paths", []).append(str(conversations_path.relative_to(ROOT)))
    inbox_path = CAMPAIGN.parent / "20261025_remaining_notification_browser/probe.json"
    inbox = read(inbox_path)
    assert inbox["passed"] and inbox["error_type"] is None and len(inbox["checks"]) == 10
    assert inbox["source_before"] == inbox["source_after"] and all(check["passed"] for check in inbox["checks"])
    by_id["OPSUI-08"].update(status="PASS", coverage="criterion_scope_verified", actual="Live API checked 101-notification paging, actual totals/unread counts, idempotent read-one, read-all and foreign UUID denials without foreign writes. Browser desktop EN/light and mobile VI/dark opened the inbox, persisted read-one, followed the exact owned workspace/conversation deep link, read all and reloaded with zero unread badge. Notifications were explicitly seeded, not delivery evidence.", evidence_kind=["LIVE-API + BROWSER (seeded notifications)"], blocker_or_fix_required=None)
    by_id["OPSUI-08"].setdefault("evidence_paths", []).append(str(inbox_path.relative_to(ROOT)))
    apply_remaining_operations_review(records)
    if (CAMPAIGN.parent / "20261025_study_interactions_v2/probe.json").exists():
        apply_study_lifecycle_review(records)
    for row in records:
        row["evidence_paths"] = list(dict.fromkeys(row.get("evidence_paths", [])))


def apply_remaining_operations_review(records):
    by_id = {row["case_id"]: row for row in records}
    root = CAMPAIGN.parent
    environment_path = root / "20261025_remaining_environment_v2/environment.json"
    environment = read(environment_path)
    release_path = root / "20261025_remaining_environment_release/release_snapshot.json"
    release = read(release_path)
    assert environment["passed"] and len(environment["checks"]) == 6
    assert environment["source_before"] == environment["source_after"]
    assert environment["embedding_probe"]["dimension"] == 768 and environment["embedding_probe"]["finite_nonzero"]
    assert len(release["containers"]) == 13 and all(row["health"] == "healthy" for row in release["containers"])
    assert len(release["file_hashes"]) == 4 and release["secrets_or_env_contents_included"] is False
    for case, actual in {
        "ENV-03": "Sanitized current image/mount/health and package-lock/requirements/Compose hashes retained with model/provider/dimension, worker queues, timeout limits, boolean flags and scanner mode. No credentials or .env contents exported.",
        "ENV-07": "Resource inventory records CPU/RAM/disk, OCR packages/cache and Tesseract eng/vie/osd, FFmpeg/FFprobe and a real offline cached sentence-transformers embedding with 768 finite nonzero components. This is readiness/resource inventory, not every OCR format or capacity/SLO certification. Available disk is only about 4.4 GB and is explicitly a capacity warning.",
    }.items():
        by_id[case].update(status="PASS", coverage="criterion_inventory_verified", actual=actual,
            evidence_kind=["LIVE-READ + LOCAL-INFERENCE"], blocker_or_fix_required=None)
        by_id[case].setdefault("evidence_paths", []).extend(str(path.relative_to(ROOT)) for path in (environment_path, release_path))
    for case in ("ENV-05", "INDEX-01"):
        by_id[case].setdefault("evidence_paths", []).append(str(environment_path.relative_to(ROOT)))
        if by_id[case]["status"] == "NOT_RUN":
            by_id[case]["coverage"] = "partial"
            by_id[case]["environment_scope"] = "Actual worker queues/registered tasks and one local embedding, not full reconciler liveness or all indexing paths. Empty Celery beat_schedule is not a missing reconciler: the four dispatch/recovery loops are ASGI lifespan tasks in app/main.py."
    operations_path = root / "20261025_remaining_operations_v2/api.json"
    operations = read(operations_path)
    assert operations["error_type"] is None and len(operations["checks"]) == 135
    assert operations["source_before"] == operations["source_after"]
    assert [row["name"] for row in operations["checks"] if row["status"] == "FAIL"] == ["avatar_reject_truncated_png"]
    for case in {case for checked in operations["checks"] for case in checked["case_ids"]}:
        by_id[case].setdefault("evidence_paths", []).append(str(operations_path.relative_to(ROOT)))
        if by_id[case]["status"] == "NOT_RUN":
            by_id[case]["coverage"] = "partial"
    by_id["OPSUI-05"].update(status="PASS", coverage="criterion_scope_verified", actual="Live like/dislike/report each checked for owner/editor/viewer, outsider/anonymous, mismatched message-conversation, foreign target and missing target. Soft-deleted conversation is denied. Summary is admin-only; synthetic feedback is not a research judgment or durable telemetry proof.", evidence_kind=["LIVE-API (labelled message fixtures)"], blocker_or_fix_required=None)
    by_id["ADMIN-06"].update(status="FAIL", coverage="observed_unresolved_issue", actual="Live admin upload accepts a PNG signature followed by undecodable junk with HTTP 200 and changes avatar_url. Empty/HTML/MIME mismatch/oversize/admin-only and valid upload/read/delete paths pass. Only the disposable account avatar was touched and subsequently deleted.",
        evidence_kind=["LIVE-API"], blocker_or_fix_required="S2: decode and validate complete image bytes before object-store/profile mutation; signature-only detection is insufficient. Deferred, no product fix in this batch.")
    frontend_path = root / "20261025_remaining_frontend_resilience_v2/probe.json"
    frontend = read(frontend_path)
    assert frontend["error_type"] is None and not frontend["errors"] and not frontend["blocked_writes"]
    assert len(frontend["checks"]) == 18 and frontend["source_before"] == frontend["source_after"]
    assert {row["name"] for row in frontend["checks"] if not row["passed"]} == {
        "dashboard_read_failure_is_not_silent_empty_success", "analytics_read_failure_is_not_silent_empty_success",
        "knowledge_read_failure_is_not_silent_empty_success", "eight_expired_reads_recover_correct_principal",
        "one_refresh_for_concurrent_expired_reads"}
    for case, actual, fix in (
        ("AUTH-07", "Eight simultaneous actual getMe calls with an explicitly signed expired owned access token trigger two real refresh calls; only three requests resolve, five reject. Rotation, reload and invalid-refresh logout work separately. Same result reproduced on a second new account.", "S2: coordinate stale-401 retries with the current token generation; do not rotate again for an already refreshed burst or revoke the token used by in-flight retries."),
        ("OPSUI-01", "Dashboard has three actual API-created conversations before a labelled HTTP 503 control. Failed reads then render zero conversations and empty activity without an unavailable/error notice. Normal counts and API ACL checks pass.", "S2: surface partial/unavailable data instead of presenting fallback zero values as successful metrics."),
        ("OPSUI-02", "Analytics read failures render zero KPIs/empty charts without an unavailable notice. Backend date/UTC-offset/provider/model/daily sums pass on labelled rows, but that does not close the misleading frontend failure state.", "S2: retain/mark stale or unavailable metrics and show a scoped error/retry state."),
        ("FE-02", "Dashboard, Analytics and Knowledge Base show silent empty/zero success when their panel GET requests return labelled HTTP 503. Recovery after reload works, but no error/partial state is presented.", "S2: implement visible error/partial states on these routes; do not equate fetch rejection with genuinely empty data."),
    ):
        by_id[case].update(status="FAIL", coverage="observed_unresolved_issue", actual=actual,
            evidence_kind=["BROWSER + LIVE-API (labelled read/expiry controls)"], blocker_or_fix_required=fix + " Deferred by the test-first request.")
        by_id[case].setdefault("evidence_paths", []).append(str(frontend_path.relative_to(ROOT)))


def apply_study_lifecycle_review(records):
    by_id = {row["case_id"]: row for row in records}
    root = CAMPAIGN.parent
    lifecycle_path = root / "20261025_study_lifecycle/api.json"
    lifecycle = read(lifecycle_path)
    assert lifecycle["error_type"] is None and len(lifecycle["checks"]) == 95
    assert lifecycle["source_before"] == lifecycle["source_after"]
    assert {row["name"] for row in lifecycle["checks"] if row["status"] == "FAIL"} == {
        "client_metadata_cannot_read_foreign_storage", "client_metadata_cannot_delete_foreign_storage"}
    browser_path = root / "20261025_study_interactions_v2/probe.json"
    browser = read(browser_path)
    assert browser["passed"] and len(browser["checks"]) == 85 and len(browser["views"]) == 28
    assert browser["source_before"] == browser["source_after"] and not browser["errors"] and not browser["blocked_writes"]
    password_path = root / "20261025_password_lifecycle/api.json"
    password = read(password_path)
    assert password["passed"] and len(password["checks"]) == 28 and password["source_before"] == password["source_after"]
    admin_path = root / "20261025_admin_browser_v6/probe.json"
    admin = read(admin_path)
    assert admin["passed"] and len(admin["checks"]) == 8 and admin["source_before"] == admin["source_after"]
    assert admin["fixture_roles_and_names_restored"] and not admin["blocked_writes"]
    for path, result in ((lifecycle_path, lifecycle), (browser_path, browser), (password_path, password), (admin_path, admin)):
        for case in {case for checked in result["checks"] for case in checked["case_ids"]}:
            row = by_id[case]
            row.setdefault("evidence_paths", []).append(str(path.relative_to(ROOT)))
            if row["status"] == "NOT_RUN":
                row["coverage"] = "partial"
                row["lifecycle_scope"] = result["scope"]
    for case, path, actual in (
        ("AUTH-13", password_path, "Real change-password HTTP with correct current password and service-issued scoped OTP succeeds. Old password and two prior access/refresh sessions fail; new password logs into the same principal. OTP issuance intentionally disables sending mail, so this is not inbox evidence."),
        ("AUTH-14", password_path, "Wrong current password, wrong OTP and weak new password reject while the password hash and second live session remain unchanged. Reuse after successful transition is denied. Only disposable identities changed; real DB/Redis/HTTP, no SMTP claim."),
        ("TASK-FAQ-02", browser_path, "Actual Học ngay opens with hidden answer, accepts optional draft text, reveals a specific hint before the answer, then reveals the correct fixture answer. Uses explicitly manual fixture content, not AI-generation quality evidence."),
        ("TASK-EXAM-02", browser_path, "Actual mixed MCQ/essay fixture shows both sections and no answer key before submission. Browser chooses MCQ and types essay, submits via real progress API, persists both responses and opens the answer/rubric section. Not expert grading or generation correctness."),
        ("ADMIN-09", admin_path, "Actual Users screen receives delayed real GETs in both A-to-B and B-to-A order. After the stale response arrives, the final user's name and full owned workspace list still match the independently queried API. All principals are disposable; temporary role/names restored."),
    ):
        assert by_id[case]["status"] == "NOT_RUN"
        by_id[case].update(status="PASS", coverage="criterion_scope_verified", actual=actual,
            evidence_kind=["LIVE-API + BROWSER" if case.startswith(("TASK", "ADMIN")) else "LIVE-API + DB/REDIS (undelivered OTP)"], blocker_or_fix_required=None)
        by_id[case].setdefault("evidence_paths", []).append(str(path.relative_to(ROOT)))
    for case in ("SEC-02", "ACL-12", "MEDIA-15", "STUDY-14"):
        by_id[case].update(status="FAIL", coverage="observed_unresolved_issue", evidence_kind=["LIVE-API + OBJECT-STORE (owned two-account control)"],
            actual="Direct foreign artifact access is denied, but caller-supplied meta.export_assets on a newly created owned manual artifact can point at another user's object key. Download returns the foreign marker and deleting the owned artifact deletes that foreign object. Both identities/objects were exclusively disposable test fixtures; no real-user object was accessed. 93 other manual lifecycle checks pass.",
            blocker_or_fix_required="S1: never trust client-controlled storage manifests; validate object ownership/namespace on read/delete and reserve internal metadata for server writes. Deferred under the test-first instruction. Do not deploy this version to untrusted users until fixed and retested.")
        by_id[case].setdefault("evidence_paths", []).append(str(lifecycle_path.relative_to(ROOT)))
    by_id["GATE-E"]["additional_security_blocker"] = "Confirmed S1 manual artifact storage-manifest read/delete authorization bypass; see SEC-02. Other Python dependency failures remain open independently."
    for kind, item in lifecycle["fixture"]["artifacts"].items():
        prefix = {"summary": "SUM", "study_guide": "GUIDE", "key_concepts": "CONCEPT", "faq": "FAQ", "mock_exam": "EXAM", "case_study": "CASE",
            "mind_map": "MAP", "canvas_board": "CANVAS", "compare_sources": "COMPARE", "annotated_reading": "ANNOTATE", "audio_script": "POD",
            "five_min_lesson": "VIDEO", "study_plan": "PLAN", "exam_outline": "OUTLINE"}[kind]
        row = by_id[f"TASK-{prefix}-04"]
        row.setdefault("evidence_paths", []).append(str(lifecycle_path.relative_to(ROOT)))
        if row["status"] == "NOT_RUN":
            row["coverage"] = "partial"
            row["manual_lifecycle_note"] = f"Manual artifact {item['id']} created/reloaded/progress-saved. Text exports match bytes; audio/video download correctly rejects missing native export. This is not generation, notebook enrichment, independent factual grading or successful MP3/MP4 evidence."
    extra_path = root / "20261025_study_progress_extra_v3/probe.json"
    if extra_path.exists():
        extra = read(extra_path)
        assert extra["passed"] and len(extra["checks"]) == 8 and extra["source_before"] == extra["source_after"]
        for checked in extra["checks"]:
            for case in checked["case_ids"]:
                by_id[case].setdefault("evidence_paths", []).append(str(extra_path.relative_to(ROOT)))
                if by_id[case]["status"] == "NOT_RUN":
                    by_id[case]["coverage"] = "partial"
                    by_id[case]["extra_progress_scope"] = "Plan/outline tick-save-browser-reload, keyboard focus and real Markdown browser download hash match pass. Notebook save/version and all authorization variants remain separate; not a full task-generation acceptance."
    scorer = root / "20261025_official_scorer"
    if (scorer / "receipt.json").exists():
        receipt = read(scorer / "receipt.json")
        assert receipt["exit_code"] == 0 and receipt["source_before"] == receipt["source_after"]
        tests = ET.parse(scorer / "tests.xml").getroot().findall(".//testcase")
        assert len(tests) == 1 and tests[0].attrib["name"] == "test_official_adapter_uses_upstream_alignment_and_numeric_rules"
        assert all(tests[0].find(tag) is None for tag in ("skipped", "failure", "error"))
        by_id["STAT-01"].update(status="PASS", coverage="criterion_contract_verified", actual="Existing full-suite assertions check deterministic answer/citation gold, refusal and answerable-only denominators, empty/misaligned inputs and strict gold/list validation. The previously skipped upstream MMQA list alignment/numeric adapter case now passes in a disposable evaluation process with word2number 1.1. Not a new dataset inference or model-superiority result.", evidence_kind=["UNIT (actual local upstream scorer)"], blocker_or_fix_required=None)
        by_id["STAT-01"].setdefault("evidence_paths", []).extend(str(path.relative_to(ROOT)) for path in (scorer / "tests.xml", scorer / "receipt.json"))


def apply_product_fix_review(records):
    """Apply new receipts after historical failures, without erasing history."""
    path = CAMPAIGN.parent / "20261025_product_fix_batch/review.json"
    if not path.exists():
        return
    reviewed = read(path)
    assert reviewed["total_criteria"] >= 100
    assert reviewed["source_before"] == reviewed["source_after"]
    assert not reviewed["backend_test_counts"].get("FAIL")
    by_id = {row["case_id"]: row for row in records}
    fixed = {"AUTH-07", "ADMIN-06", "FE-02", "FE-05", "OPSUI-01", "OPSUI-02",
             "ACL-12", "SEC-02", "MEDIA-15", "STUDY-14"}
    live_files = {
        "20261025_product_fixes_study_v3/api.json": "legacy_metadata_delete_preserves_foreign_object",
        "20261025_product_fixes_operations_v1/api.json": "avatar_reject_truncated_png",
        "20261025_product_fixes_conversations_v2/probe.json": "failed_note_rolls_back_display_and_server",
        "20261025_product_fixes_resilience_v5/probe.json": "one_refresh_for_concurrent_expired_reads",
    }
    for name, expected in live_files.items():
        data = read(CAMPAIGN.parent / name)
        assert data["passed"] and data["source_before"] == data["source_after"]
        assert any(check["name"] == expected for check in data["checks"])
    for check in reviewed["case_records"]:
        row = by_id[check["case_id"]]
        row.setdefault("evidence_paths", []).extend(check["evidence_paths"] + [str(path.relative_to(ROOT))])
        row["latest_batch_review"] = {"status": check["status"], "remaining": check["remaining"]}
        if check["status"] == "PASS":
            if row["status"] == "FAIL":
                row["historical_failure"] = {"actual": row["actual"], "evidence_paths": list(row["evidence_paths"])}
            row.update(status="PASS", coverage="criterion_scope_verified",
                actual="Post-fix criterion assertions pass; exact test selectors and live checks are in the large-batch review. Provider doubles and disposable fixtures are explicitly labelled.",
                evidence_kind=row.get("evidence_kind") or ["UNIT/INTEGRATION (labelled provider doubles; linked selectors in review)"],
                blocker_or_fix_required=None)
        elif check["case_id"] in fixed and row["status"] == "FAIL":
            row["historical_failure"] = {"actual": row["actual"], "evidence_paths": list(row["evidence_paths"])}
            row.update(status="NOT_RUN", coverage="partial", blocker_or_fix_required=None,
                actual="The reproduced defect is fixed and its post-fix control passes. This broader criterion still has unverified scope and remains unticked.",
                remaining_followup=check["remaining"])
        elif row["status"] == "NOT_RUN" and check["status"] == "PARTIAL":
            row.update(coverage="partial", remaining_followup=check["remaining"])
    by_id["GATE-E"].pop("additional_security_blocker", None)
    by_id["GATE-E"]["resolved_security_issue"] = "Manual Study storage-manifest bypass fixed and retested on new and legacy disposable rows. Python dependency gate is independently still open."
    by_id["FINAL-02"].setdefault("evidence_paths", []).append(str(path.relative_to(ROOT)))


def frontend_checks(label=None):
    if label and not re.fullmatch(r"[A-Za-z0-9_-]+", label):
        raise ValueError("A simple unique evidence label is required")
    directory = CAMPAIGN.parent / label if label else CAMPAIGN / "frontend_after_layout_fix"
    directory.mkdir(exist_ok=False)
    tests = sorted((ROOT / "fe/src").rglob("*.test.ts"))
    if not tests:
        raise RuntimeError("Current FE test tree is missing")
    commands = {
        "tests": ["node", "--experimental-strip-types", "--test", *[str(p.relative_to(ROOT / "fe")) for p in tests]],
        "lint": ["npm.cmd", "run", "lint"],
        "typecheck": ["npm.cmd", "run", "typecheck"],
        "parity": ["npm.cmd", "run", "test:parity"],
        "build": ["npm.cmd", "run", "build"],
    }
    receipts = {}
    def fingerprint():
        files = sorted((ROOT / "fe/src").rglob("*"))
        files += [ROOT / f"fe/{name}" for name in ("package.json", "package-lock.json", "tailwind.config.ts", "tsconfig.app.json")]
        digest = hashlib.sha256()
        for source in files:
            if source.is_file():
                digest.update(str(source.relative_to(ROOT)).replace("\\", "/").encode())
                digest.update(source.read_bytes())
        return digest.hexdigest()
    before = fingerprint()
    for name, command in commands.items():
        with (directory / (name + ".log")).open("w", encoding="utf-8") as handle:
            result = subprocess.run(command, cwd=ROOT / "fe", stdout=handle,
                stderr=subprocess.STDOUT, timeout=600)
        receipts[name] = result.returncode
        print(name, result.returncode, flush=True)
    save(directory / "receipt.json", {"exit_codes": receipts, "source_before": before,
        "source_after": fingerprint(), "scope": "Current fe/ tests/lint/typecheck/parity/build; does not revalidate historical frontend/ receipts or every acceptance criterion."})
    if any(receipts.values()) or before != fingerprint():
        raise RuntimeError("Frontend verification failed or source changed during the run")


def snapshot(label=None):
    directory = CAMPAIGN
    if label:
        if not re.fullmatch(r"[A-Za-z0-9_-]+", label):
            raise ValueError("A simple unique evidence label is required")
        directory = CAMPAIGN.parent / label
        directory.mkdir(exist_ok=False)
    containers = json.loads(subprocess.check_output(["docker", "ps", "-aq"], text=True).strip() and
        subprocess.check_output(["docker", "inspect", *subprocess.check_output(["docker", "ps", "-aq"], text=True).split()], text=True) or "[]")
    rows = [{"name": row["Name"].lstrip("/"), "image_id": row["Image"],
        "status": row["State"]["Status"], "health": row["State"].get("Health", {}).get("Status"),
        "mounts": [{"type": mount["Type"], "destination": mount["Destination"]} for mount in row["Mounts"]]}
        for row in containers if row["Name"].startswith("/thedocai-")]
    tracked = [ROOT / "fe/package-lock.json", ROOT / "server/requirements.txt",
               ROOT / "server/requirements-extra.txt", ROOT / "docker-compose.yml"]
    save(directory / "release_snapshot.json", {"measured_at": datetime.now(timezone.utc).isoformat(),
        "containers": rows, "file_hashes": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in tracked},
        "secrets_or_env_contents_included": False})


def apply_settings_route_followup(records):
    base = CAMPAIGN.parent

    def browser_receipt(label, count, source_files):
        path = base / label / "probe.json"
        if not path.exists():
            return None
        receipt = read(path)
        assert receipt["passed"] and not receipt.get("error_type")
        assert not receipt["errors"] and not receipt["blocked_writes"]
        checks = receipt["checks"]
        assert len(checks) == count and all(c["passed"] for c in checks)
        assert len({c["name"] for c in checks}) == count
        digest = hashlib.sha256()
        for name in source_files:
            digest.update(name.encode())
            digest.update((ROOT / name).read_bytes())
        assert receipt["source_before"] == receipt["source_after"] == digest.hexdigest()
        return path, receipt

    accepted = {}
    settings = browser_receipt("20261031_settings_after_v12", 25, [
        "frontend/src/routes/Settings.tsx", "frontend/src/lib/authStore.ts", "frontend/src/lib/api.ts",
        "frontend/src/App.tsx", "frontend/src/lib/i18n/translations/en.ts", "frontend/src/lib/i18n/translations/vi.ts",
    ])
    if settings:
        path, receipt = settings
        scopes = {
            "OPSUI-10": (4, "Real profile creation/last-login dates and exact activity time elements; separate membership joined_at differs from workspace creation in owned seeded fixtures."),
            "OPSUI-11": (8, "Actual mounted auth-store request/user/token fences discard older same-user response/error and delayed A after switch to B or logout. Settings clears old panels/password/OTP on user change; labelled partial panel failure preserves unsaved current-user draft and retry recovers."),
            "OPSUI-12": (9, "Real locale/theme controls persist across reload at desktop EN/dark and mobile VI/light; account/help redirect and AI Config/Knowledge/Memory links navigate correctly. Not a whole-app responsive audit."),
            "OPSUI-13": (4, "Settings reports API liveness only even when a labelled HTTP-200 payload says providers are not ready; network outage and hung request leave a retryable state after the eight-second timeout, then real retry succeeds."),
        }
        for case_id, (count, actual) in scopes.items():
            assert sum(case_id in c.get("cases", []) for c in receipt["checks"]) == count
            accepted[case_id] = (path, actual, "BROWSER + LIVE-API (labelled network/race controls)")
    routes = browser_receipt("20261031_routes_live_v2", 52, [
        "frontend/src/App.tsx", "frontend/src/components/auth/ProtectedRoute.tsx", "frontend/src/routes/AuthCallback.tsx",
    ])
    if routes:
        path, receipt = routes
        assert receipt["cleanup"]
        declared = re.findall(r'<Route path="([^"]+)"', (ROOT / "frontend/src/App.tsx").read_text(encoding="utf-8"))
        assert receipt["declared_routes"] == declared
        accepted["FE-01"] = (path,
            "All declared static routes opened directly and refreshed through local Vite; owned user/admin sessions, anonymous protected-route gates and both unknown-route 404 states verified with actual rendered DOM and bounded redirects. Disposable admin role restored. HTTP 304 is valid only with matching rendered DOM. Not production reverse-proxy fallback or Google consent.",
            "BROWSER + LIVE-API (owned fixture sessions)")
    video = browser_receipt("20261031_disabled_video_v5", 50, [
        "frontend/src/routes/KnowledgeBase.tsx", "frontend/src/components/common/DocumentViewer.tsx",
        "frontend/src/utils/file.ts", "frontend/src/utils/sourceUrls.ts", "frontend/src/lib/api.ts",
        "frontend/src/types.ts", "server/app/api/v1/documents.py",
        "server/app/services/documents/document_service.py", "server/app/utils/validation.py",
    ])
    if video:
        path, receipt = video
        assert receipt["extensions"] == ["mp4", "webm", "mov", "mkv", "avi", "mpeg", "mpg", "3gp", "3g2"]
        assert not receipt["upload_requests"] and receipt["before"] == receipt["after"]
        accepted["UPLOAD-11"] = (path,
            "Every disabled video extension is absent from the actual file-input accept list. Injected nonempty files are rejected by the UI without a POST; nine forced real multipart requests return HTTP 415. Owned workspace document/version/job counts and object listing stay unchanged. This does not certify audio processing or generated video.",
            "BROWSER + LIVE-API + DB/OBJECT-STORE readback")
    frontend_path = base / "20261031_midterm_url_after_v2/receipt.json"
    if accepted:
        frontend = read(frontend_path)
        assert frontend["exit_codes"] == {"tests": 0, "lint": 0, "typecheck": 0, "build": 0}
        assert frontend["source_before"] == frontend["source_after"]
    for row in records:
        if video and row["case_id"] == "UPLOAD-16":
            path, _ = video
            row.setdefault("evidence_paths", []).extend([str(path.relative_to(ROOT)), str(frontend_path.relative_to(ROOT))])
            row["partial_run_notes"] = "Frontend YouTube hostname/protocol classification fixed; actual browser outgoing source_type/workspace checked through labelled intercepted HTTP 503 with no upstream URL fetch. This is not a live transcript/ingestion success and does not close UPLOAD-16."
            if row["status"] == "NOT_RUN":
                row["coverage"] = "partial"
        if row["case_id"] not in accepted:
            continue
        path, actual, kind = accepted[row["case_id"]]
        row.update(status="PASS", coverage="criterion_scope_verified", actual=actual,
            evidence_kind=[kind], evidence_paths=[str(path.relative_to(ROOT)), str(frontend_path.relative_to(ROOT))],
            blocker_or_fix_required=None)


def apply_fixture_boundary_followup(records):
    base = CAMPAIGN.parent
    setup_path = base / "20261031_to125_setup_v3/setup.json"
    if not setup_path.exists():
        return
    setup = read(setup_path)
    api_path = setup_path.parent / "api.json"
    api = read(api_path)
    assert setup["passed"] and setup["admin_restored"] and setup["error_type"] is None
    assert setup["source_before"] == setup["source_after"]
    assert api["error_type"] is None and api["failed_subchecks"] == 0 and api["passed_subchecks"] == 46
    assert len(api["results"]) == 46 and all(row["status"] == "PASS" for row in api["results"])
    actors = setup["fixture"]["actors"]
    assert set(actors) == {"UO", "UE", "UV", "UX", "UL", "UD", "UA"} and len(set(actors.values())) == 7
    assert set(api["retained_browser_actor_ids"]) == {"UE", "UV", "UX"}
    assert setup["upload_before"] == setup["upload_after"] == {"documents": 0, "versions": 0, "jobs": 0, "objects": []}
    runtime = hashlib.sha256()
    server = ROOT / "server"
    for path in [*sorted((server / "app").rglob("*.py")), server / "evaluation/runner.py"]:
        runtime.update(path.relative_to(server).as_posix().encode())
        runtime.update(hashlib.sha256(path.read_bytes()).digest())
    from verification_source_impact import source_matches
    assert source_matches(setup["source_after"], runtime.hexdigest(), "runtime")

    review_path = base / "20261031_to125_fixtures_v2/fixture_review.json"
    review = read(review_path)
    assert review["passed"] and len(review["checks"]) == 4 and all(review["checks"].values())
    assert review["source_before"] == review["source_after"] == setup["source_after"]
    manifest_path = review_path.parent / "fixtures/manifest.json"
    manifest = read(manifest_path)
    assert manifest["generation_calls"] == 0 and manifest["frozen_before_requests"]
    assert len(manifest["files"]) == 15
    fixture_root = manifest_path.parent.resolve()
    for entry in manifest["files"]:
        path = (fixture_root / entry["path"]).resolve()
        assert path.is_relative_to(fixture_root)
        assert path.stat().st_size == entry["bytes"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"]
        assert all(entry[key] for key in ("source", "license", "modality", "purpose", "gold_locator"))
    assert any(len(entry["path"]) > 180 and any(ord(char) > 127 for char in entry["path"]) for entry in manifest["files"])
    assert manifest["gold_sha256"] == hashlib.sha256((fixture_root / "gold.json").read_bytes()).hexdigest()
    assert len(read(fixture_root / "gold.json")) == 6

    browser_path = base / "20261031_to125_browser_v2/probe.json"
    inventory_path = base / "20261031_to125_inventory_v1/probe.json"
    for path, count in ((browser_path, 12), (inventory_path, 4)):
        receipt = read(path)
        assert receipt["passed"] and not receipt.get("error_type") and not receipt["errors"] and not receipt["blocked_writes"]
        assert receipt["source_before"] == receipt["source_after"]
        assert len(receipt["checks"]) == count and all(row["passed"] for row in receipt["checks"])
    browser = read(browser_path)
    assert browser["browser_sessions_revoked"] and len(browser["contexts"]) == 3
    for context in browser["contexts"]:
        assert context["role"] in {"UE", "UV", "UX"}
        assert context["principal"] == context["stored_principal"] == actors[context["role"]]
        assert context["initially_empty"] and context["marker"]
    inventory = read(inventory_path)
    assert len(inventory["conditional_dependencies"]) == 4
    for dependency in inventory["conditional_dependencies"]:
        assert dependency["symbol_present"]
        assert hashlib.sha256((ROOT / dependency["source"]).read_bytes()).hexdigest() == dependency["sha256"]
    environment_path = base / "20261031_to125_environment_v1/environment.json"
    environment = read(environment_path)
    assert environment["passed"] and len(environment["checks"]) == 6 and all(c["passed"] for c in environment["checks"])
    assert environment["source_before"] == environment["source_after"] == setup["source_after"]
    assert len(environment["workers"]) == 6
    assert environment["config"]["MAX_FILE_SIZE"] == 50 * 1024 * 1024

    frontend_path = base / "20261031_to125_frontend_after_v2/receipt.json"
    frontend = read(frontend_path)
    assert frontend["exit_codes"] == {"tests": 0, "lint": 0, "typecheck": 0, "build": 0}
    assert frontend["source_before"] == frontend["source_after"]
    node_log = (frontend_path.parent / "tests.log").read_text(encoding="utf-8")
    assert "# tests 75" in node_log and "# pass 75" in node_log and "# fail 0" in node_log
    chat_path = base / "20261031_to125_chat_sources_v1/probe.json"
    chat = read(chat_path)
    assert chat["passed"] and not chat.get("error_type") and not chat["errors"] and not chat["blocked_writes"]
    assert chat["source_before"] == chat["source_after"]
    assert len(chat["checks"]) == 172 and len(chat["views"]) == 20 and all(c["passed"] for c in chat["checks"])
    accepted = {
        "SETUP-01": ([setup_path, api_path], "LIVE-API + DB", "Seven fresh principals: owner/editor/viewer/outsider/learner/inactive and a fixture-only temporary admin. Roles/membership and inactive denial checked; admin restored. No real-user admin mutation."),
        "SETUP-02": ([setup_path, api_path], "LIVE-API + DB", "Separate fresh learner owns a separate API-created workspace with zero observations/mastery. No existing learner rows were seeded or changed. This is preparation, not an educational outcome."),
        "SETUP-05": ([setup_path, api_path, browser_path], "LIVE-API + BROWSER", "Owner adds editor/viewer through real API; outsider has a distinct workspace. Three independent browser contexts start with empty local/session storage and verify real principals/workspace visibility. Injected valid sessions are not a new login/OAuth test; test sessions revoked afterward."),
        "SETUP-06": ([review_path, manifest_path], "FIXTURE", "Six locked self-authored gold questions cover definition, quantities/units, table, deliberate same-version conflict and absent answer with line locators. No generation or public-benchmark gold claim."),
        "SETUP-09": ([review_path, manifest_path], "FIXTURE", "Corrupt/empty/duplicate bytes, same filename with different bytes, long Unicode filename and bounded oversized/safe archive controls are prepared and rehashed outside research corpora."),
        "SETUP-11": ([review_path, manifest_path], "FIXTURE", "All fifteen files in this functional fixture corpus have source, project-fixture licensing, SHA-256, modality, size, purpose and gold locator/rejection expectation. Not a claim that every advertised format has completed ingestion."),
        "UPLOAD-03": ([setup_path, api_path, browser_path], "LIVE-API + BROWSER + DB/OBJECT-STORE", "Empty/no-extension and actual 50MiB+1 byte uploads reject through both multipart endpoints. Browser rejects actual File objects with visible errors before POST. Document/version/job/object snapshots remain empty; no valid ingestion or scanner deployment claimed."),
        "UPLOAD-05": ([setup_path, api_path], "LIVE-API + DB/OBJECT-STORE", "Safe Office archives exercising traversal, macro marker, embedded executable marker and excessive compression ratio reject through both multipart endpoints before extraction. No document/version/job/object remains. No real malware or production scanner claim."),
        "CITE-04": ([frontend_path, chat_path], "UNIT + BROWSER regression", "Grouped/range/semicolon, reversed/excessive ranges and legacy filename identity checked. Explicit file extensions cannot cross-match equal basenames; ambiguous extensionless names refuse. 75 frontend tests and 172 saved-output browser checks pass. This is deterministic attribution, not entailment grading."),
        "ENV-05": ([environment_path, inventory_path], "READ-ONLY RUNTIME + SOURCE inventory", "Six actual Celery workers/queues/task routes, startup reconciler declarations, mounted admin/legacy APIs and floating Chat source inventoried. Dependencies include DB/broker/cache/object/graph/providers/scanner plus conditional SMTP, Google consent, web/YouTube and Edge TTS. Not recovery/load or upstream availability certification."),
    }
    for row in records:
        if row["case_id"] in accepted:
            paths, kind, actual = accepted[row["case_id"]]
            row.update(status="PASS", coverage="criterion_scope_verified", actual=actual,
                evidence_kind=[kind], evidence_paths=[str(path.relative_to(ROOT)) for path in paths], blocker_or_fix_required=None)


def closeout(update_plan):
    manifest = read(CAMPAIGN / "campaign_manifest.json")
    prior_path = ROOT / "server/evaluation/results/final_verification_round3/20261024_closeout/case_ledger.json"
    prior = {row["case_id"]: row for row in read(prior_path)["case_records"]}
    parsed = re.findall(r"^- \[([ x])\] `([^`]+)` (.+)$", PLAN.read_text(encoding="utf-8"), re.M)
    assert len(parsed) == len(manifest["cases"]) == len(prior) == 644
    assert {row[1]: row[2] for row in parsed} == {row["case_id"]: row["expected"] for row in manifest["cases"]}
    api_paths = [CAMPAIGN / name / "api.json" for name in ("api_all_before", "admin_api_v3")]
    personal_path = CAMPAIGN.parent / "20261025_personal_after_v2/api.json"
    personal = read(personal_path)
    assert personal["error_type"] is None and personal["failed_subchecks"] == 0
    assert personal["passed_subchecks"] == 77
    api_paths.append(personal_path)
    upload_path = CAMPAIGN.parent / "20261025_upload_boundaries_v3/api.json"
    upload = read(upload_path)
    assert upload["error_type"] is None and upload["failed_subchecks"] == 0
    assert upload["passed_subchecks"] == 52
    upload_source = read(upload_path.parent / "source_check.json")
    assert upload_source["source_before"] == upload_source["source_after"]
    api_paths.append(upload_path)
    api_rows = [(str(path.relative_to(ROOT)), row) for path in api_paths for row in read(path)["results"]]
    admin = read(CAMPAIGN / "admin_api_v3/api.json")
    assert admin["error_type"] is None and admin["failed_subchecks"] == 0
    guard = read(CAMPAIGN / "admin_guard_after/receipt.json")
    assert guard["exit_code"] == 0 and guard["source_before"] == guard["source_after"]
    guard_cases = ET.parse(CAMPAIGN / "admin_guard_after/tests.xml").getroot().findall(".//testcase")
    assert len(guard_cases) == 43 and all(row.find("failure") is None and row.find("error") is None for row in guard_cases)
    review = read(CAMPAIGN / "ingestion_read_review_final/review.json")
    assert len(review["rows"]) == 10
    vector_ok = all(row["vector_checks"]["chunks"] == row["vector_checks"]["vectors"] > 0
        and row["vector_checks"]["dimensions"] == [768] and row["vector_checks"]["all_finite_nonzero"] for row in review["rows"])
    approved = {
        "ACL-04": ("LIVE-API + INTEGRATION", "Owner self-protection, three independent live transfer races, stale-owner denial and owned DB regressions.", "admin_api_v3/api.json"),
        "ADMIN-02": ("LIVE-API", "Owned exact-user search, offset 0/1 totals compared with DB, sanitized user DTO fields.", "admin_api_v3/api.json"),
        "ADMIN-03": ("LIVE-API", "Admin-created inactive user, activation changes, profile/list persistence and denied/re-enabled auth.", "admin_api_v3/api.json"),
        "ADMIN-04": ("LIVE-API", "Role changes affect existing session; reset rejects old password/session; explicit revocation checked.", "admin_api_v3/api.json"),
        "ADMIN-05": ("INTEGRATION", "Inactive admins do not waive last-active protection; independent cross-demote/deactivate races on owned isolated DB rows. No sole-production-admin mutation.", "admin_guard_after/tests.xml"),
        "ADMIN-07": ("LIVE-API + INTEGRATION", "Admin workspace create/list/rename/delete, membership update/remove, owner protection and concurrent transfer DB invariant.", "admin_api_v3/api.json"),
        "SETUP-07": ("FIXTURE", "Locked 1000x600 self-authored PNG contains ALFA 3, one red square and two blue circles; exact coordinates and SHA-256 retained.", "fresh_ingestion/manifest.json"),
    }
    if vector_ok:
        approved["INDEX-02"] = ("INTEGRATION", "All twelve canonical chunks in ten fresh synthetic uploads have 768-dimensional finite nonzero vectors. Native vectors reported separately. Scope is this fixture corpus, not every format.", "ingestion_read_review_final/review.json")
    # These deterministic ranking criteria do not require pretending fixture
    # judgments are independent experts or causal learning outcomes.
    approved.update({
        "DECISION-06": ("UNIT", "Actual decision ranker keeps an explicitly requested topic and excludes unrelated weak alternatives in synthetic profile fixtures.", "backend_full/tests.xml"),
        "DECISION-07": ("UNIT", "English Based on my quiz/progress and Vietnamese general-progress requests preserve the assessed profile.", "backend_full/tests.xml"),
    })
    expanded = CAMPAIGN.parent / "20261025_contracts_expanded"
    expanded_receipt = read(expanded / "receipt.json")
    assert expanded_receipt["exit_code"] == 0
    assert expanded_receipt["source_before"] == expanded_receipt["source_after"]
    expanded_cases = ET.parse(expanded / "tests.xml").getroot().findall(".//testcase")
    assert len(expanded_cases) == 624
    assert all(t.find("failure") is None and t.find("error") is None for t in expanded_cases)
    notebook = read(CAMPAIGN.parent / "20261025_notebook_after_v2/probe.json")
    assert notebook["passed"] and len(notebook["views"]) == 16
    assert all(c["passed"] for c in notebook["checks"])
    assert len(notebook["checks"]) == 71
    url_regression = CAMPAIGN.parent / "20261025_url_admission_regression_v2"
    url_receipt = read(url_regression / "receipt.json")
    assert url_receipt["exit_code"] == 0
    assert url_receipt["source_before"] == url_receipt["source_after"]
    url_cases = ET.parse(url_regression / "tests.xml").getroot().findall(".//testcase")
    assert len(url_cases) == 213
    assert all(t.find("failure") is None and t.find("error") is None for t in url_cases)
    dialogue_path = CAMPAIGN.parent / "20261025_three_modes_live/summary.json"
    dialogue = read(dialogue_path)
    assert dialogue["protocol_passed"] and dialogue["completed_cases"] == 8
    assert dialogue["source_before"] == dialogue["source_after"]
    selection_path = CAMPAIGN.parent / "20261025_chat_selection_live_v3/summary.json"
    selection = read(selection_path)
    assert selection["error_type"] is None and selection["protocol_passed"] and selection["completed_cases"] == 11
    assert selection["source_before"] == selection["source_after"]
    selection_review_path = CAMPAIGN.parent / "20261025_chat_selection_source_review/review.json"
    selection_review = read(selection_review_path)
    assert selection_review["passed"] and len(selection_review["rows"]) == 11
    assert selection_review["input_sha256"] == hashlib.sha256(selection_path.read_bytes()).hexdigest()
    indexed_path = CAMPAIGN.parent / "20261025_chat_indexed_selection_live/summary.json"
    indexed = read(indexed_path)
    assert indexed["error_type"] is None and indexed["protocol_passed"] and indexed["completed_cases"] == 2
    assert indexed["source_before"] == indexed["source_after"]
    control_path = CAMPAIGN.parent / "20261025_chat_indexed_foreign_control_v2/review.json"
    control = read(control_path)
    assert control["passed"] and control["rows"][0]["count"] == 1 and control["rows"][1]["count"] == 0
    alignment = CAMPAIGN.parent / "20261025_alignment_after_v5"
    alignment_receipt = read(alignment / "receipt.json")
    assert alignment_receipt["exit_code"] == 0
    assert alignment_receipt["source_before"] == alignment_receipt["source_after"]
    alignment_cases = ET.parse(alignment / "tests.xml").getroot().findall(".//testcase")
    assert len(alignment_cases) == 225 and all(t.find("failure") is None and t.find("error") is None for t in alignment_cases)
    chat_browser_path = CAMPAIGN.parent / "20261025_chat_sources_browser_after_v6/probe.json"
    chat_browser = read(chat_browser_path)
    assert chat_browser["passed"] and not chat_browser["layout_only"]
    assert len(chat_browser["views"]) == 20 and len(chat_browser["checks"]) == 172
    assert all(check["passed"] for check in chat_browser["checks"])
    assert chat_browser["source_before"] == chat_browser["source_after"]
    assert chat_browser["unused_source_fixture"]["labelled"] and chat_browser["unused_source_fixture"]["source_count"] > 0
    frontend_chat_path = CAMPAIGN.parent / "20261025_frontend_chat_responsive_v2/receipt.json"
    frontend_chat = read(frontend_chat_path)
    assert frontend_chat["source_before"] == frontend_chat["source_after"] and all(code == 0 for code in frontend_chat["exit_codes"].values())
    node_receipt = read(CAMPAIGN.parent / "20261025_frontend_personal/receipt.json")
    assert node_receipt["node_tests_exit_code"] == 0
    approved.update({
        "DECISION-02": ("LIVE-API + INTEGRATION", "Three concurrent identical quiz submissions and card reviews each persist one observation. Independent stale-session writes preserve best score, two distinct attempts and successive card review intervals after locked-row refresh.", "../20261025_contracts_expanded/tests.xml"),
        "DECISION-03": ("INTEGRATION", "Canonical quiz/card observations match raw rows and mastery; legacy sources already represented outside the recent window are not reimported. Synthetic owned assessment, not real learners.", "../20261025_contracts_expanded/tests.xml"),
        "DECISION-04": ("INTEGRATION", "Two reads of the actual profile apply Beta smoothing once (0.6) and preserve the stored raw observation mean (0.7).", "../20261025_contracts_expanded/tests.xml"),
        "MEM-03": ("BROWSER + LIVE-API", "Owned manual note edited with added/removed text, saved, reopened/reloaded; Escape cancels without a save. Labelled 503 keeps draft and unchanged DB. Shared modal fixes focus return/trapping, landscape clipping and collapsed editor height; 16 viewport/locale/theme combinations. Async enrichment is not claimed complete by content save.", "../20261025_notebook_after_v2/probe.json"),
        "MEM-19": ("LIVE-API", "Legacy preferences/attributes CRUD and cleanup tested with own entity, another member, foreign item ID with own entity and wrong workspace. Denied mutations preserve facts. No implicit all-workspace recall when entity omitted.", "../20261025_personal_after_v2/api.json"),
        "RAG-11": ("UNIT + INTEGRATION", "Evidence-first plan/pattern contracts exercise the shared EvidenceBundle without hidden retrieval/generation; degraded orchestration falls back to unmodified evidence. Not retrieval relevance research.", "../20261025_contracts_expanded/tests.xml"),
        "AGENT-06": ("UNIT", "Actual tracker rejects step, tool, replan, input/output token, monotonic deadline and projected-cost overruns, with preserved counters; workflow checks before subsequent persisted steps. Synthetic provider boundary, not production billing/SLO.", "../20261025_contracts_expanded/tests.xml"),
        "AGENT-08": ("INTEGRATION (labelled provider double)", "Real workflow/DB tests explicitly exercise accept, retrieve-more, revise and refuse; revised factual claims are reverified before release within bounded loops.", "../20261025_contracts_expanded/tests.xml"),
        "AGENT-11": ("INTEGRATION", "PostgreSQL state_version CAS rejects stale checkpoint, step lease blocks worker B, heartbeat preserves ownership, and two independent recovery deliveries have one winner.", "../20261025_contracts_expanded/tests.xml"),
        "AGENT-13": ("INTEGRATION (labelled provider double)", "Deferred finalizer failure rolls back message and terminal run together; nonpublishable statuses are rejected. Valid finalization persists citation/recommendation/approval/outbox in the same transaction. Not a killed-process live fault test.", "../20261025_contracts_expanded/tests.xml"),
        "APPROVAL-03": ("INTEGRATION (labelled provider double)", "Critic-refused workflow cannot publish durable learning decision, recommendation or approval; source facts/partial-answer gates stay independent.", "../20261025_contracts_expanded/tests.xml"),
        "CITE-02": ("UNIT", "Frontend parser tests sparse/reordered/grouped/duplicate markers and exact identity with first-appearance renumbering; no fallback to an unrelated array position.", "../20261025_frontend_personal/node_tests.log"),
        "CITE-03": ("UNIT + INTEGRATION", "Parser refuses unknown source indices instead of positional fallback; canonical citation filters reject synthetic zero/missing UUIDs before database citation persistence.", "../20261025_contracts_expanded/tests.xml"),
        "CITE-05": ("UNIT", "Frontend tests exclude code, array indices, numbered Markdown links and masking literals from attribution; unbounded ranges cannot stall parsing.", "../20261025_frontend_personal/node_tests.log"),
        "CITE-01": ("UNIT + BROWSER (labelled GET-response control)", "Parser rejects attribution based only on lexical overlap. Actual saved uncited answers have no inline/footer sources in twenty viewport/locale/theme combinations. A browser-only control retains a real stored source and the original answer words while removing markers; both desktop and narrow views show no fabricated source footer. No DB/provider output was altered.", "../20261025_chat_sources_browser_after_v6/probe.json"),
        "UPLOAD-14": ("LIVE-API + UNIT", "Loopback, localhost, private, metadata/link-local, IPv6 loopback and userinfo URLs are rejected at API admission before creating any document/job; actual DB counts remain unchanged. Bounded DNS timeout regression also creates no durable work. Worker target/redirect validation remains required and separate.", "../20261025_upload_boundaries_v3/api.json"),
        "CHAT-04": ("LIVE-API + source/route review", "RAG-only greeting, thanks, identity and goodbye return the deterministic social/system route with no retrieval metadata or citations; no false source refusal. Full message reload and lazy citations match. Facts remain a separate scoped RAG path.", "../20261025_chat_selection_source_review/review.json"),
        "RAG-03": ("LIVE-API + INTEGRATION", "All-source and explicit empty-selection dialogue retained separately. Single-source and mixed owned/foreign requests publish only the selected owned source; foreign-only returns no sources. Indexed foreign positive control retrieves its real seeded canonical chunk/vector in its own workspace and zero in the caller workspace. Seeded control is not upload/enrichment evidence. Reload identities match.", "../20261025_chat_indexed_selection_live/summary.json"),
    })
    records = []
    for scheduled in manifest["cases"]:
        row = dict(prior[scheduled["case_id"]])
        row.update(batch=scheduled["batch"], prior_round_status=row["status"], retest_run_id=manifest["campaign_id"])
        matches = [(path, result) for path, result in api_rows if row["case_id"] in result.get("case_ids", [])]
        row["new_subchecks"] = [{"evidence_path": path, **result} for path, result in matches]
        row["coverage"] = "carried_with_impact_review" if row["status"] == "PASS" else "partial" if matches else "none"
        if row["status"] == "BLOCKED" and row["case_id"].split("-")[0] not in {"OAUTH", "HUMAN"}:
            row.update(status="NOT_RUN", blocker_or_fix_required=None,
                actual="Earlier blanket phase/provider block is not a current demonstrated blocker. Full criterion still unexecuted; only explicitly linked subchecks may be claimed.")
        if row["status"] == "PASS":
            row["impact_review"] = "Preserved scope from round3; ownership/admin guards and Transformations layout do not invalidate mail, identity or learner evidence. New affected ownership/admin evidence is linked separately; not a fresh rerun of every prior check."
        if row["case_id"] in approved:
            kind, actual, path = approved[row["case_id"]]
            row.update(status="PASS", coverage="criterion_scope_verified", actual=actual,
                evidence_kind=[kind], evidence_paths=[str((CAMPAIGN / path).relative_to(ROOT))], blocker_or_fix_required=None)
        if row["case_id"] == "FINAL-01":
            row.update(status="FAIL", coverage="observed_unresolved_issue", actual="One fresh PPTX graph enrichment job exhausted retries; Basic index/download remain correct, but advertised full graph enrichment is not accepted.",
                evidence_paths=[str((CAMPAIGN / "ingestion_read_review_final/review.json").relative_to(ROOT))],
                blocker_or_fix_required="Resolve explicit document identity versus LightRAG duplicate admission without falsifying graph status or damaging other sources.")
        if row["case_id"] == "OAUTH-01":
            confirmation_path = CAMPAIGN.parent / "20261025_google_user_confirmation.json"
            confirmation = read(confirmation_path)
            assert confirmation["case_id"] == "OAUTH-01"
            assert confirmation["result"] == "success"
            assert confirmation["evidence_kind"] == "USER-REPORT"
            assert confirmation["origin"] == "http://localhost:5173"
            alias_path = CAMPAIGN.parent / "20261025_google_user_confirmation_127.json"
            alias = read(alias_path)
            assert alias["result"] == "success" and alias["origin"] == "http://127.0.0.1:5173"
            row.update(status="PASS", coverage="user_confirmed_real_login_both_loopback_origins",
                actual="After the return-flow fix, the user separately confirmed real Google login succeeded on localhost:5173 and 127.0.0.1:5173. Historical failure retained; other OAuth security criteria remain separate.",
                evidence_kind=["USER-REPORT"],
                evidence_paths=[str(confirmation_path.relative_to(ROOT)), str(alias_path.relative_to(ROOT))],
                blocker_or_fix_required=None)
        if row["case_id"] in {"RAG-03", "RAG-08", "RAG-09", "RAG-14", "CHAT-01", "CHAT-02", "CHAT-03", "CHAT-05", "CHAT-06", "CHAT-13", "CHAT-17", "CHAT-18"}:
            row["partial_run_notes"] = "Separate eight-case dialogue, eleven-case selection/mode/reload pilot, and two-case indexed foreign-source pilot pass their pinned checks. Source identity/quote/route checks are separate from semantic grading. Not every language, model, adversarial prompt or claim has been covered. Only explicitly approved full criteria are promoted."
            row.setdefault("evidence_paths", []).extend(str(p.relative_to(ROOT)) for p in (dialogue_path, selection_path, indexed_path, selection_review_path))
            if row["status"] == "NOT_RUN":
                row["coverage"] = "partial"
        if row["case_id"] == "RAG-03":
            row["evidence_paths"].append(str(control_path.relative_to(ROOT)))
        if row["case_id"] in {"CITE-01", "CITE-07", "FE-09", "FE-10", "FE-11"}:
            row.setdefault("evidence_paths", []).extend(str(path.relative_to(ROOT)) for path in (chat_browser_path, frontend_chat_path))
            if row["case_id"] != "CITE-01":
                row["partial_run_notes"] = "Chat answer/composer and three auxiliary drawers checked at five viewports, VI/EN and light/dark; text citation modal/source popover opens the matching quote. This does not cover every route/control, keyboard workflow, locator or original download."
                if row["status"] == "NOT_RUN":
                    row["coverage"] = "partial"
        if row["case_id"] in {"CITE-02", "CITE-03", "CITE-10", "CITE-15"}:
            row.setdefault("evidence_paths", []).append(str((alignment / "tests.xml").relative_to(ROOT)))
            row["alignment_followup"] = "225 focused regressions pass; explicit source-index and verified table ordinal handling corrected. This proxy is not entailment grading and does not by itself close CITE-10/CITE-15."
        records.append(row)
    if (CAMPAIGN.parent / "20261025_remaining_backend/criterion_review_v2.json").exists():
        apply_remaining_review(records)
    apply_product_fix_review(records)
    apply_release_followup(records)
    apply_quiz_grading_followup(records)
    apply_study_live_followup(records)
    apply_latest_backend_review(records)
    apply_settings_route_followup(records)
    apply_fixture_boundary_followup(records)
    relocate_ledger_evidence(records)
    apply_decision_contract_followup(records)
    apply_personal_scope_followup(records)
    apply_to200_followup(records)
    apply_to255_followup(records)
    counts = dict(Counter(row["status"] for row in records))
    summary = {"run_id": manifest["campaign_id"], "measured_at": datetime.now(timezone.utc).isoformat(),
        "total_cases": len(records), "case_counts": counts, "new_pass_ids": sorted(row["case_id"] for row in records if row["status"] == "PASS" and prior[row["case_id"]]["status"] != "PASS"),
        "batch_sizes": manifest["batches"], "all_644_fully_executed": False, "all_acceptance_gates_passed": False,
        "not_run_partially_checked": sum(row["status"] == "NOT_RUN" and row["coverage"] == "partial" for row in records),
        "scope": "All 644 records reconciled, NOT all 644 flows executed. Subcheck/test totals never substituted for acceptance criteria. Earlier harness failures remain preserved."}
    save(CAMPAIGN / "case_ledger.json", {"summary": summary, "case_records": records})
    save(CAMPAIGN / "summary.json", summary)
    with (CAMPAIGN / "case_ledger.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["case_id", "batch", "status", "coverage", "expected", "actual", "blocker_or_fix_required"])
        writer.writeheader()
        writer.writerows({key: row.get(key) for key in writer.fieldnames} for row in records)
    if update_plan:
        statuses = {row["case_id"]: row["status"] for row in records}
        text = PLAN.read_text(encoding="utf-8")
        text = re.sub(r"^- \[[ x]\] `([^`]+)`", lambda match: f"- [{'x' if statuses[match[1]] == 'PASS' else ' '}] `{match[1]}`", text, flags=re.M)
        text = re.sub(r"(?m)^\*\*Hiện tại sau chiến dịch 25/10:\*\* .+$",
            f"**Hiện tại sau chiến dịch 25/10:** {counts.get('PASS', 0)} PASS, {counts.get('FAIL', 0)} FAIL, {counts.get('BLOCKED', 0)} BLOCKED, {counts.get('NOT_RUN', 0)} NOT_RUN / 644 mã.", text)
        text = re.sub(r"(?m)^Trong các mã chưa đạt đủ phạm vi, \d+ mã đã kiểm một phần và vẫn để trống;",
            f"Trong các mã chưa đạt đủ phạm vi, {summary['not_run_partially_checked']} mã đã kiểm một phần và vẫn để trống;", text)
        PLAN.write_text(text, encoding="utf-8", newline="\n")
    print(json.dumps(summary, ensure_ascii=True))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("frontend", "snapshot", "closeout"))
    parser.add_argument("--update-plan", action="store_true")
    parser.add_argument("--label", help="Unique directory for a new frontend or sanitized snapshot evidence run")
    args = parser.parse_args()
    if args.action == "closeout" and not (ROOT / "frontend/src/App.tsx").is_file():
        parser.error("Historical frontend/ closeout is retired in this checkout. Replay in its dated legacy checkout; use the frontend action for current fe/ gates. No ledger or checklist was changed.")
    {"frontend": lambda: frontend_checks(args.label), "snapshot": lambda: snapshot(args.label), "closeout": lambda: closeout(args.update_plan)}[args.action]()
