"""Criterion-to-assertion map for the 125-to-145 contract batch.

Missing, skipped, failed or stale evidence cannot promote a criterion. These are
contract checks with labelled doubles, not independent AI quality measurements.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "server/evaluation/results/final_verification_campaign"
PLAN = ROOT / "docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md"
LEDGER = BASE / "20261025_three_batches/case_ledger.json"


def selectors(module, *names):
    return [f"{module}::{name}" for name in names]


DECISION = "tests.agentic.test_learning_decision"
BOUNDARY = "tests.test_acceptance_decision_boundaries"
CRITIC = "tests.agentic.test_evidence_and_critic"
FLOW = "tests.agentic.test_workflow_integration"
TOOLS = "tests.test_tool_product_contracts"
SPECS = {
    "READY-08": ([], "Ledger/plan consistency, evidence paths, expected statements and explicit blockers audited; no waiver or blanket PASS."),
    "CHAT-07": (selectors("tests.agentic.test_contracts_router_budget", "test_router_preserves_chat_mode_policy_and_routes_complex_goals", "test_router_sends_personalized_learning_decisions_to_multi_agent") + selectors("tests.agentic.test_user_scenario_matrix", "test_user_prompt_equivalence_classes_follow_router_and_learning_policy"), "Deterministic router covers simple/social, normal RAG, complex and learner requests; not every provider answer."),
    "CHAT-08": (selectors(BOUNDARY, "test_explicit_mode_still_obeys_llm_only_and_rag_only_policy") + selectors("tests.agentic.test_contracts_router_budget", "test_rag_only_agent_rejects_personal_and_attachment_evidence", "test_p3_plan_validator_rejects_cycles_and_unregistered_tools"), "All execution modes preserve LLM-only/RAG-only and image policy; typed plan rejects invalid tools/capabilities. No separate runtime feature flag is advertised."),
    "AGENT-05": (selectors(BOUNDARY, "test_typed_evidence_retains_locator_scope_and_treats_source_as_data", "test_critic_keeps_injected_excerpt_out_of_system_message") + selectors(CRITIC, "test_retrieval_adapter_preserves_typed_multimodal_locators"), "Text/image/table/assessment provenance and locator round trips; injected source stays user data, never system message. Not proof every model resists injection."),
    "DECISION-05": (selectors(BOUNDARY, "test_cold_start_attempt_and_source_boundary") + selectors(DECISION, "test_ranker_and_critic_agree_when_overall_profile_is_weaker_than_one_concept", "test_overall_profile_at_reliability_boundary_can_receive_a_personalized_action"), "Zero/one/two/fifty observations and missing-source/confidence boundaries select diagnosis versus personalization; synthetic profiles only."),
    "DECISION-08": (selectors(BOUNDARY, "test_session_uses_tightest_explicit_and_goal_limit") + selectors(DECISION, "test_short_time_limit_is_respected_even_without_reliable_history"), "2/5/20-minute VI/EN requests honor tighter 1/10-minute profile limits; cold-start five-minute control retained."),
    "DECISION-09": (selectors(BOUNDARY, "test_due_review_uses_pinned_instant_not_wall_clock"), "Pinned as_of instant covers overdue/equal/future and UTC/-07/+07 equivalent instants; not scheduler delivery or deadline-optimization research."),
    "DECISION-10": (selectors(BOUNDARY, "test_ranked_candidates_keep_sources_difficulty_and_heuristic_semantics"), "Primary and alternatives preserve source IDs, duration, difficulty and rationale, with heuristic_not_probability semantics."),
    "DECISION-11": (selectors(DECISION, "test_learning_agent_links_recommendation_to_run_evidence"), "Actual learner agent remaps raw assessment IDs into run Evidence; mixed-source top-k retains primary learner evidence. Registry boundary is a labelled double."),
    "DECISION-12": (selectors(BOUNDARY, "test_action_changes_after_more_assessment_without_claiming_causality"), "One failed observation diagnoses, two weak observations review, reliable improved state practices; rule responsiveness, not causal learning gain."),
    "DECISION-13": (selectors(DECISION, "test_learning_policy_is_accent_insensitive_and_avoids_plain_document_questions", "test_learning_evidence_scope_preserves_all_selected_and_learner_only") + selectors(FLOW, "test_p3_learner_timeout_degrades_to_document_evidence", "test_p2_uses_learner_profile_when_document_retrieval_crashes", "test_p2_p3_add_learning_decision_without_changing_p1_contract"), "Learner-only/selected/all-document policy and workflow degradation tested with real DB plus labelled retrieval/provider doubles; no new live generation."),
    "APPROVAL-01": (selectors(BOUNDARY, "test_auto_action_risk_table_requires_approval_only_for_plan_write") + selectors(DECISION, "test_decision_engine_ranks_weakest_concept_and_gates_study_plan"), "Risk table distinguishes read/diagnosis/review/practice suggestions from durable plan creation; engine does not perform writes itself."),
    "APPROVAL-02": (selectors(DECISION, "test_learning_agent_selects_diagnostic_tool_and_honors_approval_mode") + selectors(BOUNDARY, "test_auto_action_risk_table_requires_approval_only_for_plan_write"), "Auto suggestions do not require approval; explicit manual mode does. Plan creation remains gated in Auto; no implied completion of approval-to-job journey."),
    "CITE-11": (selectors(CRITIC, "test_document_wide_absence_is_a_factual_claim_not_an_exempt_limitation", "test_scoped_retrieval_gaps_remain_limitations") + selectors("tests.test_chat_modes_matrix", "test_source_absence_guard_does_not_publish_metadata_global_negative"), "Global absence remains factual; bounded excerpt gaps are scoped. Deterministic safeguards, not a new entailment score."),
    "CITE-12": (selectors(CRITIC, "test_scoped_evidence_reference_does_not_exempt_a_negative_scientific_fact", "test_refusing_to_assert_global_absence_is_itself_a_limitation") + selectors("tests.test_chat_modes_matrix", "test_absence_guard_preserves_scoped_gaps_factual_negatives_and_code", "test_absence_guard_keeps_table_columns_and_supported_cells"), "Scientific negatives/code/table cells are preserved while excerpt limitations are classified separately; not blanket deletion of negative words."),
    "CITE-13": (selectors(CRITIC, "test_table_partial_does_not_release_an_unverified_clause_in_a_supported_row", "test_table_release_rejects_truncated_rows_even_when_critic_marks_supported", "test_verified_table_partial_redacts_only_the_unsafe_row"), "Insufficient/unverifiable/contradicted clauses and truncated rows cannot be published via a supported neighbor; typed verifier verdicts are explicit test inputs."),
    "CITE-14": (selectors(CRITIC, "test_critic_releases_supported_partial_answer_with_explicit_limits_and_advice", "test_critic_never_accepts_a_cited_limitation_as_a_factual_answer") + selectors(FLOW, "test_p1_revision_is_reverified_before_release", "test_critic_refusal_never_publishes_durable_learning_decision"), "Supported partial output, limitation-only draft and refusal have distinct release/state effects; revision reverified, refusal cannot publish a learning recommendation."),
    "CITE-15": (selectors(BOUNDARY, "test_matching_citation_and_self_verdict_are_not_independent_truth"), "A deliberately wrong answer can match a source locator and receive a synthetic supported verdict; test explicitly shows these metrics are not independent semantic truth."),
    "TOOL-01": (selectors(TOOLS, "test_tools_api_all_routes_authorize_and_execute", "test_document_tools_search_vietnamese_without_accents_and_keep_real_citations"), "Six real metadata tools on owned PostgreSQL fixtures, DB provenance not chunk citations; five HTTP routes also checked as owner/outsider/anonymous in separate receipt."),
    "TOOL-04": (selectors(BOUNDARY, "test_metadata_timeout_or_failure_is_terminal_not_rag_fallthrough") + selectors(TOOLS, "test_metadata_failure_never_becomes_rag_noop"), "VI/EN timeout and execution failures short-circuit with no context/citations, no token usage and sanitized error; not live provider or outage SLA."),
}


def fingerprint():
    digest = hashlib.sha256()
    for folder in ("server/app", "server/tests"):
        for path in sorted((ROOT / folder).rglob("*.py")):
            digest.update(path.relative_to(ROOT).as_posix().encode())
            digest.update(path.read_bytes())
    return digest.hexdigest()


def runtime_fingerprint():
    digest = hashlib.sha256()
    server = ROOT / "server"
    for path in [*sorted((server / "app").rglob("*.py")), server / "evaluation/runner.py"]:
        digest.update(path.relative_to(server).as_posix().encode())
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def audit_plan():
    ledger = load(LEDGER)["case_records"]
    text = PLAN.read_text(encoding="utf-8")
    ticks = {case_id: mark for mark, case_id in re.findall(r"^- \[([ x])\] `([^`]+)`", text, re.M)}
    assert len(ledger) == len(ticks) == len({r["case_id"] for r in ledger}) == 644
    assert "### B. Principal, tài nguyên và quyền kỳ vọng" in text
    assert "| Tài nguyên/thao tác | UO | UE | UV | UX |" in text
    assert "không tự miễn" in text and "BLOCKED" in text
    for row in ledger:
        assert row.get("expected") and row.get("actual")
        assert not re.search(r"^(?:TODO|TBD)\b|[:;]\s*(?:TODO|TBD)\s*$|^\.{3}$", row["expected"], re.I)
        assert (ticks[row["case_id"]] == "x") == (row["status"] == "PASS")
        if row["status"] == "BLOCKED":
            assert row.get("blocker_or_fix_required")
        if row["status"] == "PASS":
            assert row.get("evidence_kind") and row.get("evidence_paths")
            assert all((ROOT / p.replace("\\", "/")).is_file() for p in row["evidence_paths"])
    return {"criteria": 644, "ticked": sum(r["status"] == "PASS" for r in ledger),
            "blockers_with_unlock_condition": sum(r["status"] == "BLOCKED" for r in ledger),
            "scope": "Presence/consistency audit; does not automatically revalidate scientific truth or the full contents of every historical receipt."}


def verify(label):
    from verification_source_impact import source_matches
    directory = BASE / label
    receipt = load(directory / "receipt.json")
    manifest = load(directory / "manifest.json")
    assert receipt["exit_code"] == 0 and receipt["error_type"] is None
    assert receipt["source_before"] == receipt["source_after"]
    assert source_matches(receipt["source_after"], fingerprint(), "backend")
    assert manifest["database"] == "thedocai_acceptance_20261024_r1" and manifest["redis_db"] == 14
    assert manifest["suite"] == "to145"
    tests = ET.parse(directory / "tests.xml").getroot().findall(".//testcase")
    assert tests and all(not any(t.find(tag) is not None for tag in ("failure", "error", "skipped")) for t in tests)
    metadata_dir = BASE / "20261031_to145_metadata_v1"
    metadata = load(metadata_dir / "summary.json")
    api = load(metadata_dir / "api.json")
    assert metadata["passed"] and metadata["source_before"] == metadata["source_after"]
    assert source_matches(metadata["source_after"], runtime_fingerprint(), "runtime")
    assert metadata["fixture_seeded_not_ingested"] and metadata["provider_calls"] == 0
    assert api["failed_subchecks"] == 0 and api["error_type"] is None
    assert len(api["results"]) == 27 and all(r["status"] == "PASS" for r in api["results"])
    assert {r["name"] for r in api["results"] if r["name"].startswith("metadata_") and not r["name"].startswith("metadata_http_")} == {
        "metadata_count_documents", "metadata_list_documents", "metadata_search_documents",
        "metadata_get_document_info", "metadata_get_recent_documents", "metadata_get_document_stats"}
    assert len([r for r in api["results"] if r["name"].startswith("metadata_http_")]) == 15
    checked = []
    for case_id, (required, scope) in SPECS.items():
        hits = {}
        for selector in required:
            module, name = selector.split("::")
            found = [t for t in tests if t.attrib["classname"] == module and t.attrib["name"].split("[")[0] == name]
            assert found, f"Missing assertion: {selector}"
            hits[selector] = len(found)
        checked.append({"case_id": case_id, "scope": scope, "assertions": hits})
    minimums = {"test_cold_start_attempt_and_source_boundary": 8,
                "test_session_uses_tightest_explicit_and_goal_limit": 18,
                "test_due_review_uses_pinned_instant_not_wall_clock": 9,
                "test_metadata_timeout_or_failure_is_terminal_not_rag_fallthrough": 4}
    for name, count in minimums.items():
        assert len([t for t in tests if t.attrib["name"].split("[")[0] == name]) == count
    return {"passed": True, "test_count": len(tests), "source_sha256": receipt["source_after"],
            "receipt_sha256": hashlib.sha256((directory / "receipt.json").read_bytes()).hexdigest(),
            "junit_sha256": hashlib.sha256((directory / "tests.xml").read_bytes()).hexdigest(),
            "metadata_sha256": hashlib.sha256((metadata_dir / "summary.json").read_bytes()).hexdigest(),
            "plan_audit": audit_plan(), "case_records": checked,
            "scope": "Twenty separately mapped contract/preflight criteria. Labelled provider doubles and synthetic learners, not twenty live journeys or independent benchmark results."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.label):
        raise SystemExit("Use a simple run label")
    output = BASE / args.label / "criterion_review.json"
    if output.exists():
        raise SystemExit("Review exists; use a new run instead of overwriting evidence")
    result = verify(args.label)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"criteria": len(result["case_records"]), "tests": result["test_count"], "passed": result["passed"]}))
