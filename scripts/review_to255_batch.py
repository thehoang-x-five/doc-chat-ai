"""Only evidence-complete conditions close; a numeric target never waives gaps."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import xml.etree.ElementTree as ET

from review_to145_contracts import ROOT, BASE, PLAN, runtime_fingerprint
from verification_study_request_impact import verify_extension


def spec(module, names, scope):
    return dict(selectors=[f"{module}::{name}" for name in names.split()], scope=scope)


SPECS = {
    "AUTH-16": spec("tests.test_auth_identity_acceptance", "test_password_flow_revokes_old_session_and_allows_new_login",
        "Retained owned HTTP/Redis lifecycle explicitly seeds a Google-linked user with no local password: empty current-password change is rejected, scoped reset works, old sessions/password/OTP are denied. Fixture identity, not new upstream consent or email delivery."),
    "AUTH-17": spec("tests.test_auth_identity_acceptance", "test_password_flow_revokes_old_session_and_allows_new_login",
        "Two fresh independent Chrome form sessions are invalidated by a real password-change API call; both old access/refresh sessions return 401 and reload returns login with local tokens cleared. OTP intentionally issued without mail; not all application caches."),
    "MODEL-12": spec("tests.test_cloudcode_auto_router", "test_auto_selection_respects_scope_quota_and_rotates_model test_auto_rejects_when_only_unscoped_accounts_have_quota test_dynamic_auto_filters_reported_quota_access_and_output_capacity",
        "Actual Auto router with labelled upstream responses filters caller scope/quota/capability and rotates eligible account/model. Metadata resolver chooses actual provider model, not requested alias. No new funded-provider inference, UI badge or SLO claim."),
    "MODEL-18": spec("tests.test_cloudcode_auto_router", "test_study_source_and_previous_draft_do_not_classify_the_task test_study_semantic_refinement_never_reads_source_or_previous_output",
        "Task envelope keeps quoted source/draft/provider instructions out of model routing; immutable system format guidance and typed tool capability gates remain authoritative. Bounded deterministic controls, not proof every LLM resists arbitrary injection."),
    "INDEX-03": spec("tests.test_document_preprocessing", "test_index_worker_holds_cross_transaction_lock_and_publishes_atomically",
        "Actual sync Index worker on isolated PostgreSQL rejects embedding cardinality mismatch; an injected transaction-local chunk insert and second-insert failure roll back without publishing partial chunks. Reindex failure preserves old chunk identity. Storage/embedding/retry doubles; no native graph publication claim."),
    "INDEX-09": spec("tests.test_chat_modes_matrix", "test_rag_only_rejects_synthetic_graph_source",
        "Canonical graph adapter preserves scoped explicit source identity and rejects incomplete provenance; nonpersistable synthetic source IDs cannot become citation FK candidates. Actual LightRAG SDK source/delete isolation test rerun, no new graph-extraction-quality score."),
    "APPROVAL-04": spec("tests.agentic.test_agent_runs_api", "test_run_owner_can_resolve_learning_decision_approval",
        "Fresh real isolated DB approval has zero Job before consent, then one scoped durable Study Job with requested model/source snapshot. Dispatcher is doubled; not Study completion or approval-to-Hoc-ngay journey."),
    "APPROVAL-05": spec("tests.agentic.test_agent_runs_api", "test_run_owner_can_resolve_learning_decision_approval",
        "Two concurrent real ASGI requests use independent DB sessions: both return the same execution_job_id; exactly one Job and one dispatch. Later retry returns that same Job. No upstream charge or browser-tab concurrency claim."),
    "STUDY-09": spec("tests.test_study_request_idempotency", "test_reused_key_rejects_different_work test_replay_keeps_original_work_when_trace_changes test_all_ready_retry_uses_original_source_snapshot test_concurrent_different_payloads_have_one_winner test_legacy_job_cannot_silently_change_payload",
        "Seven pre-fix silent-reuse defects corrected. Same scoped key/payload reuses immutable Job; different work rejects, concurrent conflicting submissions have one winner, all-ready retry retains its first source snapshot, legacy mismatch rejects. DB/service and ASGI schema controls; no generated artifact inferred."),
    "FINAL-05": spec("", "", "Scope-only crosswalk maps all 55 historical rows to existing IDs in the 644-row plan, without inheriting AUTO/LIVE/partial as PASS or equating test functions with criteria."),
    "FINAL-12": spec("", "", "Publication conclusion distinguishes functional, operational and research gates; all remain incomplete. No acceptance signature, 100% guarantee or product/research effectiveness is fabricated."),
}
PATHS = {
    "preflight": "20261101_to255_preflight_v1/manifest.json",
    "contracts": "20261101_to255_contracts_v2/receipt.json",
    "study_before": "20261101_to255_study_before_v1/probe.json",
    "study_after": "20261101_to255_study_after_v1/probe.json",
    "approval": "20261101_to255_approval_v1/probe.json",
    "browser": "20261101_to255_password_browser_v3/probe.json",
    "index": "20261101_to255_index_faults_v1/probe.json",
    "password": "20261025_password_lifecycle/api.json",
    "crosswalk": "20261101_to255_legacy55_v1/crosswalk.json",
}
PARTIAL = {
    "PIPE-06": ("tests.test_document_preprocessing::test_normalize_prefers_layout_and_keeps_page_bbox_and_section_path", "Page/bbox/section controls do not cover a complete multi-column caption/table layout gold fixture."),
    "PIPE-12": ("tests.test_document_preprocessing::test_equation_with_null_text_fields_is_ignored_without_crashing", "Nullable/dedup/long-chunk controls do not prove all batch omissions are diagnosed."),
    "PIPE-14": ("tests.test_document_preprocessing::test_enrichment_worker_retries_when_execution_lock_is_unavailable", "Fresh Index duplicate/lock controls do not certify OCR and Enrichment distributed ownership together."),
    "PIPE-15": ("tests.test_document_upload_conflicts::test_index_reconciles_graph_completed_before_vector_publish", "Failed reindex preserves old chunks, but API reprocess/new-version and stale worker status matrix is incomplete."),
    "PIPE-17": ("tests.test_document_upload_conflicts::test_ingestion_dispatch_failure_remains_durably_queued", "Broker failure persists queued state; fresh full lifecycle/reconciler retry is not proved by this isolated assertion."),
    "PIPE-18": ("tests.test_document_upload_conflicts::test_ingestion_dispatcher_terminalizes_job_without_document_version", "Index cardinality/storage-transaction faults are covered; all extract/chunk/embed error API boundaries remain broader."),
    "INDEX-08": ("tests.test_document_preprocessing::test_enrichment_builds_graph_in_staging_namespace_before_retiring_old_graph", "Source-order check is not a new staging-publication fault run."),
    "INDEX-11": ("tests.test_graph_processing_status::test_completed_workspace_graph_requires_processed_status", "Capability/status controls do not certify every real modality asset and UI badge."),
    "RAG-04": ("tests.agentic.test_evaluation_metrics::test_single_retriever_baselines_disable_native_and_other_channels", "B1/B2 channel-isolation controls do not run every graph/native channel independently."),
    "RAG-12": ("tests.test_hybrid_retriever_graph::test_graph_timeout_keeps_warmup_running", "Graph timeout alone does not prove reranker-model failure and shared-deadline/top-k behavior."),
    "STREAM-07": ("tests.test_product_security_contracts::test_successful_staged_edit_replaces_branch_only_at_done", "Atomic branch replacement is rerun; complete future-summary/memory cutoff is not certified by this selector."),
    "STREAM-08": ("tests.test_product_security_contracts::test_failed_staged_edit_preserves_the_existing_branch", "Error rollback controls are not every edit-cancel/disconnect state."),
    "STREAM-09": ("tests.test_product_security_contracts::test_second_edit_on_same_conversation_is_rejected", "Competing edit conflict does not cover simultaneous send plus edit across all model/mode variants."),
    "AGENT-12": ("tests.agentic.test_persistence::test_exhausted_delivery_cannot_fail_a_newly_claimed_run", "Recovery CAS/replayed evidence tests do not close all expired step-worker writes and duplicate actions."),
    "AGENT-14": ("tests.agentic.test_outbox_dispatcher::test_outbox_publishes_only_next_sequence_per_run", "Outbox ordering/retry does not certify browser event dedup and crash-after-publish recovery."),
    "APPROVAL-06": ("tests.agentic.test_agent_runs_api::test_run_owner_can_resolve_learning_decision_approval", "Fresh reject/resolved controls pass; expiry policy/UI disabled state not fully exercised."),
    "APPROVAL-07": ("tests.agentic.test_agent_runs_api::test_run_owner_can_resolve_learning_decision_approval", "Fresh member/outsider/revoked/removed-source API checks pass; post-approval worker-revocation publication remains open."),
    "APPROVAL-08": ("tests.agentic.test_agent_runs_api::test_run_owner_can_resolve_learning_decision_approval", "Removed source rejects atomically; source-version/model/policy drift snapshot semantics remain unverified."),
    "STUDY-03": ("tests.test_study_request_idempotency::test_all_ready_retry_uses_original_source_snapshot", "API/schema/source controls do not exercise FE selection matrix."),
    "STUDY-06": ("tests.test_study_quality_service::test_mock_exam_counts_and_repair_failures_are_system_owned", "Fresh count bounds/forwarding do not certify FE stepper parity, generated count or essay+MCQ UI."),
    "STUDY-11": ("tests.test_product_security_contracts::test_background_ai_scope_sets_and_resets_user_providers", "Scope-set/reset contract does not replace a fresh revoked-owner worker journey."),
    "STUDY-13": ("tests.test_study_quality_service::test_original_source_review_requires_complete_quoted_support", "Quality functions fail closed, but no fresh complete generation-to-persisted-quality-trace probe here."),
    "MEM-18": ("tests.test_product_security_contracts::test_background_ai_scope_sets_and_resets_user_providers", "Provider context reset is not a new AIConfig-change-to-Memory-worker run."),
    "OPSUI-07": ("tests.test_notifications_product::test_terminal_job_notifications_are_stable_and_hide_internal_errors", "Stable SQL IDs/recipient controls are not a new actual notification delivery/retry run."),
    "RESEARCH-10": ("tests.agentic.test_evaluation_metrics::test_final_split_requires_opt_in_and_reviewed_checksum", "Runner checksum/strictness guards do not lock all corpus/index artifacts for a new benchmark."),
    "RESEARCH-11": ("tests.test_internet_course_e2e::test_interrupted_evaluation_preserves_incomplete_progress", "Interrupted-output/error controls do not constitute a fresh complete prediction set/coverage report."),
    "TRUTH-06": ("tests.test_public_dataset_pilot::test_binary_metrics_report_confusion_and_f1", "Metric unit test is not a newly executed full response/span evaluation."),
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def passing(tests, selector):
    module, name = selector.split("::")
    found = [t for t in tests if t.get("classname") == module and t.get("name").split("[")[0] == name]
    assert found and all(not any(t.find(tag) is not None for tag in ("failure", "error", "skipped")) for t in found), selector
    return len(found)


def verify():
    impact = verify_extension()
    data = {key: load(BASE / path) for key, path in PATHS.items()}
    preflight = data["preflight"]
    assert preflight["starting_pass"] == 199 and preflight["target_pass"] == 255
    expected = {r["case_id"]: r["expected"] for r in preflight["cases"]}
    assert set(SPECS) <= set(expected) and set(PARTIAL) <= set(expected) and not set(SPECS) & set(PARTIAL)
    for key, count in (("study_after", 22), ("approval", 11), ("browser", 10), ("index", 5)):
        receipt = data[key]
        assert receipt["passed"] and receipt["error_type"] is None
        assert len(receipt["checks"]) == count and all(c["passed"] for c in receipt["checks"])
        assert receipt["source_before"] == receipt["source_after"]
        if key != "browser":
            assert receipt["source_after"] == runtime_fingerprint()
            assert receipt["database"] == "thedocai_acceptance_20261024_r1"
    browser = data["browser"]
    h = hashlib.sha256()
    for filename in browser["source_files"]:
        h.update(filename.encode()); h.update((ROOT / filename).read_bytes())
    assert browser["source_after"] == h.hexdigest() and browser["sessions_revoked"]
    old = data["password"]
    assert old["passed"] and old["error_type"] is None and old["fixture"]["google_identity_is_seeded"]
    assert all(c["status"] == "PASS" for c in old["checks"])
    from map_legacy55_acceptance import build
    assert data["crosswalk"] == build()
    tests = ET.parse(BASE / "20261101_to255_fixed_full_v1/tests.xml").getroot().findall(".//testcase")
    extra = {
        "MODEL-12": ["tests.test_product_security_contracts::test_runtime_model_prefers_provider_selected_model"],
        "MODEL-18": ["tests.test_study_quality_service::test_internal_json_operation_cannot_choose_image_route_from_quoted_data", "tests.test_study_quality_service::test_system_contract_cannot_be_replaced_by_custom_user_instruction"],
        "INDEX-09": ["tests.test_graph_source_identity::test_incomplete_graph_provenance_fails_closed", "tests.test_graph_source_identity::test_actual_lightrag_sdk_preserves_duplicate_sources_and_delete_isolation"],
    }
    records = []
    for case, entry in SPECS.items():
        selectors = entry["selectors"] + extra.get(case, [])
        records.append(dict(case_id=case, expected=expected[case], scope=entry["scope"],
                            assertions={s: passing(tests, s) for s in selectors}))
    partial = [dict(case_id=case, expected=expected[case], remaining=remaining,
                    assertions={selector: passing(tests, selector)}) for case, (selector, remaining) in PARTIAL.items()]
    return dict(passed=True, case_records=records, partial_records=partial, source_impact=impact,
        receipt_hashes={k: hashlib.sha256((BASE / p).read_bytes()).hexdigest() for k, p in PATHS.items()},
        gates={"functional": "INCOMPLETE", "operations": "INCOMPLETE", "research": "INCOMPLETE"},
        scope="Eleven scoped conditions only; 74 candidates are not 74 executions. Partial conditions remain unticked. The target of 255 was not reached, and no live email/consent, media generation, official benchmark or production certification is fabricated.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    args = parser.parse_args()
    assert re.fullmatch(r"[A-Za-z0-9_-]+", args.label)
    result = verify()
    out = BASE / args.label
    out.mkdir(exist_ok=False)
    (out / "review.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(passed=True, new_accepted=len(result["case_records"]), partial=len(result["partial_records"]))))
