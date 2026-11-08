"""Publish only complete original conditions backed by explicit scoped controls."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import xml.etree.ElementTree as ET

from review_to145_contracts import ROOT, BASE, PLAN, fingerprint, runtime_fingerprint
from verification_source_impact import verify_impact


def spec(module, names, scope):
    return {"selectors": [f"tests.test_{module}::{name}" for name in names.split()], "scope": scope}


SPECS = {
    "MODEL-05": spec("product_security_contracts", "", "Four real independent credential writers preserve four users/rotation keys under concurrent save/delete in encrypted temporary files; not production key or browser mutation."),
    "MODEL-07": spec("cloudcode_account_access", "test_concurrent_first_links_do_not_replace_another_users_credentials test_cloudcode_same_email_different_subject_cannot_replace_identity test_cloudcode_grants_do_not_expand_transitively", "Account identity/grant merge guarded by verified subject and concurrent link ownership; duplicate normalized email views consolidate without granting foreign subject access. OAuth exchanges are labelled doubles, not new consent."),
    "MODEL-08": spec("cloudcode_account_access", "test_unlink_preserves_google_owner_and_revokes_existing_worker_scope test_google_owner_revoke_sharing_retains_identity_connection test_cloudcode_default_is_private_to_each_user_and_survives_reload test_google_disconnect_fences_inflight_relink_without_recreating_file", "Real temporary account stores exercise default/unlink/revoke/disconnect and stale request scope fencing; no production account modified."),
    "MODEL-10": spec("cloudcode_auto_router", "test_auto_classifies_task_and_uses_only_real_upstream_ids test_study_source_and_previous_draft_do_not_classify_the_task test_study_semantic_refinement_never_reads_source_or_previous_output", "Shared capability routing separates Study text envelope from image tasks and ignores quoted source/draft task signals; catalog/image aliases verified separately. No new generated image/text claimed."),
    "MODEL-14": spec("cloudcode_auto_router", "test_auto_completion_falls_back_to_different_model_on_503 test_auto_retry_budget_stops_new_attempts test_model_specific_403_blocks_only_that_account_model_and_preserves_quota test_subscription_403_blocks_account_instead_of_one_model test_ambiguous_403_cools_account_without_permanent_ban test_auto_stream_switches_model_only_before_first_token", "Deterministic upstream error controls test bounded retry, quota/access/retirement/payment distinction and prohibit stream fallback after output; shared-provider deadline tests also required. Not a live-provider load/SLO claim."),
    "MODEL-15": spec("cloudcode_usage_tracking", "test_cloudcode_model_usage_survives_concurrent_managers_and_token_refresh test_cloudcode_token_update_preserves_usage_from_another_manager test_inflight_cloudcode_usage_does_not_recreate_deleted_account", "Concurrent token/usage updates retain account-model counters, stale updates cannot resurrect removed accounts; alias access/quota evaluated on exact upstream identity."),
    "MODEL-16": spec("provider_availability", "test_concurrent_probes_share_work_but_users_and_key_changes_do_not test_stale_key_validation_does_not_validate_new_credentials", "Catalog/probe cache boundaries separate user/key revision, refresh bypasses stale probes and retired/missing upstream IDs cannot reappear as selectable models; no real credential probe performed."),
    "UPLOAD-04": spec("product_security_contracts", "test_upload_validation_rejects_spoofed_pdf_and_archive_bomb", "Both real multipart endpoints reject spoofed signatures, MIME, double-extension and NUL-name controls before DB/version/job/object writes. Safe markers only."),
    "UPLOAD-06": spec("product_security_contracts", "test_required_malware_scan_fails_closed_and_restores_stream", "Actual scanner adapter in process-isolated disabled/optional/required modes with unreachable-socket double: required fails closed, optional reports unavailable, disabled does not connect; stream position restored. Not production ClamAV/EICAR verification."),
    "UPLOAD-12": spec("video_upload_policy", "test_existing_video_document_is_read_only_for_reindex test_multipart_video_upload_endpoints_return_415 test_presigned_video_upload_endpoint_returns_415 test_presigned_confirm_video_endpoint_returns_415 test_direct_video_url_is_rejected_before_document_creation", "Explicitly seeded legacy MP4 has real object bytes: authenticated download matches, foreign/anonymous denied, reindex rejected without new version/job/object. New-video admission paths remain blocked. Not historical personal video or new ingestion."),
    "PIPE-01": spec("document_preprocessing", "test_every_allowed_upload_extension_has_an_extraction_route test_parse_method_records_the_actual_extraction_engine test_quality_gate_rejects_incomplete_multi_page_extraction test_video_keyframe_becomes_visual_asset_with_temporal_locator", "Parser/MIME/quality routing is deterministic Tool/Service logic, not an autonomous agent. Engine provenance and incomplete extraction rejection checked; not every-format live OCR accuracy."),
    "PIPE-04": spec("document_preprocessing", "test_cleaner_removes_repeated_margins_and_preserves_lists test_numeric_equation_is_not_removed_as_a_page_number test_fenced_and_typed_code_preserve_indentation", "Real cleaner golden controls remove repeated margins while preserving negation, decimals, signs/operators, units and table boundaries."),
    "PIPE-07": spec("document_preprocessing", "test_structure_aware_chunks_never_exceed_embedding_token_budget", "Configured cached embedding tokenizer produces bounded chunks, full fixture token/45 numeric-marker coverage and tokenizer provenance; measured overlap/truncation is explicit. This is functional golden text, not corpus QA quality."),
    "PIPE-08": spec("document_preprocessing", "test_chunking_preserves_provenance_and_splits_long_tables", "Actual tokenizer splits 30 golden table rows into five chunks with repeated headers, signed values, sheet/cell-range/block provenance and no missing row. Does not certify arbitrary spreadsheets."),
    "PIPE-10": spec("context_and_transcript_boundaries", "test_invalid_or_reversed_transcript_fails_before_publication test_timestamp_component_ranges_are_validated test_ordered_and_equal_timestamps_preserve_text_and_original_sequence", "Source fix rejects invalid/decreasing transcript timestamps before publication, preserves ordered/equal timestamps and carries start/end into actual chunks. Last end remains unknown, not fabricated; no new ASR codec/accuracy claim."),
    "PIPE-13": spec("document_preprocessing", "test_structure_aware_chunks_never_exceed_embedding_token_budget", "Actual cached-tokenizer fixture reports count/min/max/mean/median, source versus chunk token totals, bound and full golden-marker coverage; no status-only inference."),
    "INDEX-01": spec("document_preprocessing", "test_structure_aware_chunks_never_exceed_embedding_token_budget", "Local runtime confirms sentence-transformers model/revision, XLMRoberta tokenizer, max input 128, native/output dimension 768 and finite actual vector; not document ingestion or index migration."),
    "RAG-05": spec("native_multimodal_rag", "test_native_rrf_preserves_artifact_identity_and_modality test_retrieval_adapter_keeps_native_artifact_id_and_locator", "RRF/dedup and adapter preserve distinct chunk/asset identity/modality/locator under synthetic colliding titles; not semantic relevance or neutral native discovery."),
    "RAG-08": spec("chat_modes_matrix", "test_rag_followup_keeps_bounded_untrusted_context_without_new_evidence test_natural_followup_resolves_topic_without_promoting_old_answer test_document_only_allows_grounded_transformation_not_external_facts", "Follow-up resolves bounded untrusted prior dialogue, never promotes old assistant assertions/markers into fresh factual evidence. Source policy remains RAG-only; no live answer-quality benchmark."),
    "TOOL-03": spec("tool_product_contracts", "test_document_tools_search_vietnamese_without_accents_and_keep_real_citations", "Actual in-process ChatPipeline uses selected canonical context-tool chunks/page, performs one deterministic generation, zero duplicate retrieval/Memory, and records order-preserving rerank bypass. Model and task delivery doubles labelled; not live cloud quality."),
    "TOOL-06": spec("tool_product_contracts", "test_partial_failure_reports_each_task_and_keeps_context test_two_successful_study_tasks_return_one_combined_answer test_partial_study_batch_summarizes_success_and_failure_once", "Labelled executor outcomes test partial-success retention, single natural presentation, distinct idempotency keys and one tracking list. Separate durable outbox transaction tests required; not generated Study completion."),
    "MEM-16": spec("personal_surface_acceptance", "test_recall_defaults_to_authenticated_entity_not_workspace test_recall_foreign_conversation_rejected_before_search", "Recall defaults to authenticated entity, rejects mismatched conversation; shared-user Redis keys and RAG-only/LLM-only mode contracts prevent personal graph becoming another caller's factual source. Synthetic actors only."),
    "MEM-17": spec("05_memory", "test_memory_cache_keeps_complete_context_bundle test_memory_cache_isolates_users_in_shared_conversation test_parallel_memory_timeout_drains_cancelled_tasks test_combined_graph_search_does_not_share_session_concurrently", "Real Redis atomic bundle/user separation and shared-conversation invalidation plus cancellation/session-drain controls. Does not certify all application caches or production connection-soak behavior."),
    "OAUTH-02": spec("product_security_contracts", "test_google_login_rejects_missing_oauth_client_before_creating_state test_google_oauth_configuration_requires_client_id_and_secret", "Missing OAuth config returns useful local login error, with no state/session grant or endless spinner; fresh browser checks both local origins using labelled not-configured return."),
    "OAUTH-07": spec("product_security_contracts", "test_google_callback_exchanges_one_time_code_without_tokens_in_url", "Fresh real local browser clears callback code/nonce and has no app access/refresh token in navigation or outgoing query on success/failure. Password fixture session + Google exchange double; not new Google consent or arbitrary browser history forensics."),
    "OAUTH-09": spec("cloudcode_account_access", "test_cloudcode_grants_do_not_expand_transitively test_concurrent_first_links_do_not_replace_another_users_credentials test_cloudcode_same_email_different_subject_cannot_replace_identity", "CloudCode linking scope and verified subject ownership checked on temporary account stores; identical email/other subject or transitive grant cannot steal existing identity. Not new upstream consent."),
    "OAUTH-10": spec("google_login_return", "test_google_login_binds_tab_origin_in_state test_google_origin_rejects_untrusted_redirects_before_state test_google_state_stores_origin_in_redis_payload", "Allowlisted origin/return path, tab verifier and existing consent-preserving redirect policy checked with strict rejection controls and browser return. No relaxed nonce, open redirect or fabricated real consent."),
    "RESEARCH-02": spec("", "", "Document-only review: proposed contribution is evidence/verification/bounded orchestration, not a new foundation model or first multimodal Hybrid RAG. This closes wording/scope only, not novelty, effectiveness, papers or experiments."),
    "RESEARCH-01": spec("", "", "Document-only review: three research questions map multimodal QA, verification/bounded re-plan and constrained learning decisions to tasks, public/specification gold, metrics and explicit missing expert evidence. This closes problem/protocol definition only, not experiment execution, optimal-action labels or learning gain."),
}
# This assertion lives in native multimodal tests, not preprocessing.
SPECS["PIPE-01"]["selectors"][-1] = "tests.native_multimodal_rag::test_video_keyframe_becomes_visual_asset_with_temporal_locator"
PATHS = {
    "full": "20261101_to200_fixed_full_v1/receipt.json",
    "data": "20261101_to200_data_fixed_v3/probe.json",
    "credentials": "20261101_to200_credentials_v1/probe.json",
    "upload": "20261101_to200_upload_v1/summary.json",
    "upload_api": "20261101_to200_upload_v1/api.json",
    "context": "20261101_to200_context_v2/summary.json",
    "context_api": "20261101_to200_context_v2/api.json",
    "scanner": "20261101_to200_scanner_v1/probe.json",
    "study_batch": "20261101_to200_study_batch_v3/probe.json",
    "browser": "20261101_to200_google_browser_v3/probe.json",
    "preflight": "20261101_to200_preflight_v1/manifest.json",
}


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def validate_controls(data):
    for key in ("data", "credentials", "upload", "context", "scanner", "browser"):
        assert data[key]["passed"], key
    for key in ("upload", "context"):
        assert data[key]["error_type"] is None
        from verification_source_impact import source_matches
        assert data[key]["source_before"] == data[key]["source_after"]
        assert source_matches(data[key]["source_after"], runtime_fingerprint(), "runtime")
        api = data[key + "_api"]
        assert api["failed_subchecks"] == 0 and api["error_type"] is None
        assert all(r["status"] == "PASS" for r in api["results"])
    assert len(data["upload_api"]["results"]) == 20
    assert len(data["context_api"]["results"]) == 6
    assert len(data["data"]["checks"]) == 11 and all(c["status"] == "PASS" for c in data["data"]["checks"])
    assert data["data"]["source_before"] == data["data"]["source_after"]
    app_hash = hashlib.sha256()
    for file in sorted((ROOT / "server/app").rglob("*.py")):
        app_hash.update(file.relative_to(ROOT / "server").as_posix().encode())
        app_hash.update(file.read_bytes())
    if data["data"]["source_after"] != app_hash.hexdigest():
        from verification_study_request_impact import verify_extension
        verify_extension()
        # The pinned pre-fix receipt's app hash is retained; the full app/test
        # snapshot and exact sole Study edit are validated by the extension.
        assert data["data"]["source_after"] == "d769eaaa6d845513e8dc5d26720d8ebfa7354f52d966c3ad8c13db120d2f5124"
        assert hashlib.sha256((BASE / PATHS["data"]).read_bytes()).hexdigest() == "561d1a9054b3eb010ccf3f70a7dcbade89ae70af33e77fa510d31af3326b2c90"
    stats = next(c["stats"] for c in data["data"]["checks"] if "stats" in c)
    assert stats["found_markers"] == stats["gold_markers"] == 45
    assert stats["chunk_tokens_sum"] == stats["source_tokens"] and stats["maximum"] <= stats["budget"]
    assert len(data["credentials"]["checks"]) == 3 and all(c["passed"] for c in data["credentials"]["checks"])
    assert data["credentials"]["temporary_store_removed"]
    assert len(data["scanner"]["checks"]) == 3 and all(c["passed"] for c in data["scanner"]["checks"])
    batch = data["study_batch"]
    assert batch["passed"] and batch["error_type"] is None and len(batch["checks"]) == 4
    assert batch["database"] == 'thedocai_acceptance_20261024_r1' and all(c["passed"] for c in batch["checks"])
    browser = data["browser"]
    assert browser["sessions_revoked"] and browser["error_type"] is None and len(browser["phases"]) == 14
    assert len(browser["checks"]) == 86 and all(c["passed"] for c in browser["checks"])
    h = hashlib.sha256()
    for file in browser["source_files"]:
        h.update(file.encode()); h.update((ROOT / file).read_bytes())
    assert h.hexdigest() == browser["source_before"] == browser["source_after"]
    assert data["preflight"]["starting_pass"] == 170 and all(r["status"] == "NOT_RUN" for r in data["preflight"]["cases"])
    assert data["full"]["source_before"] == data["full"]["source_after"]
    assert source_matches(data["full"]["source_after"], fingerprint(), "backend")


def verify():
    impact = verify_impact()
    data = {key: load(BASE / path) for key, path in PATHS.items()}
    validate_controls(data)
    tests = ET.parse(BASE / "20261101_to200_fixed_full_v1/tests.xml").getroot().findall(".//testcase")
    extra = {
        "MODEL-07": ["tests.cloudcode_usage_tracking::test_duplicate_google_accounts_are_exposed_as_one_identity"],
        "MODEL-14": ["tests.provider_availability::test_runtime_error_classification_keeps_quota_payment_and_retirement_distinct", "tests.ai_provider_manager_auto::test_auto_completion_deadline_cancels_slow_provider_without_fallback", "tests.product_security_contracts::test_provider_stream_does_not_fallback_after_partial_output"],
        "MODEL-15": ["tests.model_availability::test_alias_quota_and_recent_access_are_checked_on_upstream"],
        "MODEL-16": ["tests.model_availability::test_provider_probe_refresh_bypasses_cached_model_list", "tests.model_availability::test_provider_list_missing_model_is_removed_from_catalog", "tests.cloudcode_auto_router::test_retired_cloudcode_models_are_not_selectable_or_auto_candidates"],
        "TOOL-06": ["tests.product_security_contracts::test_study_outbox_broker_failure_remains_pending_for_retry", "tests.product_security_contracts::test_committed_study_outbox_dispatches_and_records_task"],
        "TOOL-08": ["tests.tool_product_contracts::test_tools_api_all_routes_authorize_and_execute"],
        "MEM-16": ["tests.05_memory::test_memory_cache_isolates_users_in_shared_conversation", "tests.chat_modes_matrix::test_llm_only_skips_tool_layer", "tests.chat_modes_matrix::test_document_only_allows_grounded_transformation_not_external_facts"],
        "MEM-17": ["tests.product_security_contracts::test_memori_cache_invalidation_covers_shared_conversation_authors"],
        "OAUTH-10": ["tests.product_security_contracts::test_google_login_stores_tab_nonce_without_forcing_repeat_consent"],
    }
    expected = {case: text for _, case, text in re.findall(r"^- \[([ x])\] `([^`]+)` (.+)$", PLAN.read_text(encoding="utf-8"), re.M)}
    records = []
    for case, entry in SPECS.items():
        hits = {}
        for selector in entry["selectors"] + extra.get(case, []):
            module, name = selector.split("::")
            prefix, tail = module.rsplit(".", 1)
            module = prefix + "." + (tail if tail.startswith("test_") else "test_" + tail)
            selector = module + "::" + name
            found = [t for t in tests if t.attrib["classname"] == module and t.attrib["name"].split("[")[0] == name]
            assert found and all(not any(t.find(tag) is not None for tag in ("skipped", "error", "failure")) for t in found), selector
            hits[selector] = len(found)
        records.append({"case_id": case, "expected": expected[case], "scope": entry["scope"], "assertions": hits})
    protocol_path = ROOT / "docs/RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md"
    protocol = protocol_path.read_text(encoding="utf-8")
    assert "Nhóm không huấn luyện foundation model mới" in protocol
    assert "Khoảng trống chính không phải" in protocol and "MuRAG (EMNLP 2022)" in protocol
    assert "### 6.4. Điểm mới cần ablation" in protocol
    assert all(label in protocol for label in ("### RQ1", "### RQ2", "### RQ3", "#### D1 - MultiModalQA", "#### D2 - RAGTruth"))
    learner_protocol_path = ROOT / "docs/research/LEARNING_DECISION_PROTOCOL.md"
    learner_protocol = learner_protocol_path.read_text(encoding="utf-8")
    assert all(label in learner_protocol for label in ("accuracy/AUC", "Brier", "log loss", "AI-authored specification", "Chưa có ground truth"))
    return {"passed": True, "case_records": records, "impact": impact,
            "receipt_hashes": {key: hashlib.sha256((BASE / path).read_bytes()).hexdigest() for key, path in PATHS.items()},
            "protocol_sha256": hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
            "learner_protocol_sha256": hashlib.sha256(learner_protocol_path.read_bytes()).hexdigest(),
            "excluded": {"OAUTH-08": "Labelled browser denial/offline controls are partial; existing real-consent blocker is not closed by doubles."},
            "scope": "Twenty-nine explicit original criterion conditions, with labelled component/integration/browser controls. Not twenty-nine live AI generations, held-out research or production certification. Source fixes not automatically deployed."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    args = parser.parse_args()
    assert re.fullmatch(r"[A-Za-z0-9_-]+", args.label)
    result = verify()
    output = BASE / args.label
    output.mkdir(exist_ok=False)
    (output / "review.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": True, "criteria": len(result["case_records"]), "full_tests": result["impact"]["full_test_count"]}))
