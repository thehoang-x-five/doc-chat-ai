"""Link reviewed contract assertions to pending criteria; never infer live coverage."""
from __future__ import annotations

import argparse
import ast
import hashlib
import json
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "server/evaluation/results/final_verification_campaign"


def contracts():
    rows = {}

    def add(ids, file, names, *, complete=False, gap="Live/browser, full boundary combinations or end-to-end checks in the criterion remain unverified."):
        for case in ids.split():
            rows.setdefault(case, {"tests": [], "complete_contract": complete, "remaining": gap})["tests"].extend(
                {"file": file, "name": name} for name in names.split())

    add("MAIL-06", "test_product_security_contracts", "test_otp_request_fails_closed_without_redis test_otp_request_redis_outage_returns_503", complete=True, gap="")
    add("MAIL-08", "test_otp_atomicity", "test_verified_marker_cannot_authorize_an_unrelated_code test_parallel_direct_consumption_is_single_use test_wrong_attempt_budget_also_applies_to_verified_proofs test_expired_proof_does_not_regain_default_lifetime test_public_verify_api_rejects_foreign_email_and_intent", complete=True, gap="")
    add("MAIL-05 MAIL-07 MAIL-11", "test_email_transport", "test_connection_is_closed_on_auth_failure test_refused_recipient_is_failure_and_logs_hide_pii test_smtp_exception_log_does_not_expose_password_or_recipient test_concurrent_otp_delivery_does_not_report_sent_early")
    add("AUTH-13 AUTH-14 AUTH-15 AUTH-17", "test_auth_identity_acceptance", "test_password_flow_revokes_old_session_and_allows_new_login")
    add("OAUTH-02", "test_product_security_contracts", "test_google_login_rejects_missing_oauth_client_before_creating_state test_google_oauth_configuration_requires_client_id_and_secret")
    add("OAUTH-05", "test_product_security_contracts", "test_google_login_requires_verified_identity_and_rejects_conflicting_link", complete=True, gap="")
    add("OAUTH-07 OAUTH-08 OAUTH-10", "test_google_login_return", "test_google_login_binds_tab_origin_in_state test_google_origin_rejects_untrusted_redirects_before_state test_request_logging_does_not_store_oauth_query_values")
    add("OAUTH-09 MODEL-07", "test_product_security_contracts", "test_google_cloudcode_link_cannot_replace_another_owners_token")
    add("ACL-05 ACL-08 ACL-12 ACL-18", "test_category_authorization", "test_category_workspace_role_matrix test_all_category_mutations_deny_before_side_effects test_assignment_filters_foreign_category_and_does_not_commit")
    add("ADMIN-06", "test_admin_avatar_service", "*", gap="Service tests do not replace browser upload and storage/profile reload through the live API.")
    add("MODEL-03", "test_provider_availability", "test_stale_key_validation_does_not_validate_new_credentials", complete=True, gap="")
    add("MODEL-01 MODEL-04 MODEL-05", "test_product_security_contracts", "test_user_api_key_store_preserves_other_users_and_encrypts_secrets test_credential_key_rotation_reads_retired_key_and_reencrypts test_unreadable_user_api_key_is_quarantined_instead_of_breaking_catalog")
    add("MODEL-02 MODEL-09 MODEL-11 MODEL-16", "test_provider_availability", "test_capacity_percentage_requires_a_real_denominator test_runtime_error_classification_keeps_quota_payment_and_retirement_distinct test_concurrent_probes_share_work_but_users_and_key_changes_do_not test_transient_probe_retains_only_previous_source_report_and_success_removes_it")
    add("MODEL-10", "test_provider_availability", "test_image_catalog_uses_unified_status_and_required_response_fields test_catalog_does_not_build_routes_without_account_access")
    add("MODEL-12", "test_cloudcode_auto_router", "test_auto_selection_respects_scope_quota_and_rotates_model test_dynamic_auto_filters_reported_quota_access_and_output_capacity")
    add("MODEL-13 MODEL-14", "test_cloudcode_auto_router", "test_auto_completion_falls_back_to_different_model_on_503 test_auto_retry_budget_stops_new_attempts test_auto_completion_can_recover_after_two_model_429s test_model_specific_403_blocks_only_that_account_model_and_preserves_quota test_subscription_403_blocks_account_instead_of_one_model test_ambiguous_403_cools_account_without_permanent_ban test_auto_stream_switches_model_only_before_first_token")
    add("MODEL-15", "test_cloudcode_usage_tracking", "test_cloudcode_model_usage_survives_concurrent_managers_and_token_refresh test_inflight_cloudcode_usage_does_not_recreate_deleted_account")
    add("MODEL-17 OPSUI-03", "test_product_security_contracts", "test_cloudcode_usage_metadata_is_parsed_for_agent_cost_accounting test_provider_usage_survives_asyncio_wait_for_context_boundary")
    add("MODEL-18", "test_cloudcode_auto_router", "test_study_source_and_previous_draft_do_not_classify_the_task test_unknown_or_malformed_study_envelope_keeps_existing_classification test_study_semantic_refinement_never_reads_source_or_previous_output", gap="Source/previous draft cannot classify the model task; malicious source attempts against permissions/tool dispatch still need separate coverage.")
    add("UPLOAD-03 UPLOAD-04 UPLOAD-05 UPLOAD-06", "test_product_security_contracts", "test_upload_validation_rejects_spoofed_pdf_and_archive_bomb test_required_malware_scan_fails_closed_and_restores_stream")
    add("UPLOAD-08 UPLOAD-09 UPLOAD-10", "test_document_upload_conflicts", "test_concurrent_duplicate_conflict_during_flush_is_cleaned_and_translated test_every_supported_extension_completes_presigned_control_plane")
    add("UPLOAD-11", "test_video_upload_policy", "test_video_upload_extensions_are_rejected_but_audio_remains_supported test_multipart_video_upload_endpoints_return_415 test_presigned_video_upload_endpoint_returns_415 test_presigned_confirm_video_endpoint_returns_415 test_direct_video_url_is_rejected_before_document_creation")
    add("UPLOAD-12", "test_video_upload_policy", "test_existing_video_document_is_read_only_for_reindex")
    add("UPLOAD-16", "test_document_preprocessing", "test_youtube_detection_requires_a_domain_boundary")
    add("FORMAT-03 FORMAT-04 FORMAT-05 FORMAT-14 FORMAT-15 FORMAT-16 FORMAT-17 FORMAT-18 FORMAT-19 FORMAT-20 FORMAT-21", "test_document_preprocessing", "test_every_allowed_upload_extension_has_an_extraction_route test_direct_text_formats_preserve_visible_unicode test_odt_direct_extraction_preserves_vietnamese test_csv_is_normalized_as_a_table_without_breaking_quoted_cells", gap="Parser fixture contracts only; every-format upload/chunk/embed/view/grounded-question live journey is not closed.")
    add("FORMAT-06 FORMAT-07 FORMAT-08 FORMAT-09 FORMAT-10 FORMAT-11 FORMAT-12 FORMAT-13", "test_document_preprocessing", "test_every_image_extension_uses_the_lightweight_ocr_path", gap="Routing tested with parser doubles; actual per-format bytes, extraction and UI/QA journey still required.")
    add("FORMAT-22 FORMAT-23 FORMAT-24 FORMAT-25 FORMAT-26 FORMAT-27 FORMAT-28", "test_document_preprocessing", "test_missing_user_groq_key_falls_back_without_crashing test_local_whisper_reports_segment_progress test_local_whisper_keeps_quiet_decoded_speech", gap="ASR adapter tests do not demonstrate each real codec or bilingual recording end to end.")
    add("FORMAT-30 PIPE-18", "test_document_preprocessing", "test_quality_gate_rejects_serialized_docling_model_output test_quality_gate_rejects_incomplete_multi_page_extraction test_empty_image_placeholder_does_not_bypass_quality_gate")
    add("PIPE-01 PIPE-02 PIPE-03 PIPE-06", "test_document_preprocessing", "test_parse_method_records_the_actual_extraction_engine test_normalize_prefers_layout_and_keeps_page_bbox_and_section_path test_incomplete_layout_is_reconciled_with_full_page_text test_reconciliation_does_not_repeat_heading_and_preserves_reading_order")
    add("PIPE-04", "test_document_preprocessing", "test_cleaner_removes_repeated_margins_and_preserves_lists test_numeric_equation_is_not_removed_as_a_page_number test_fenced_and_typed_code_preserve_indentation")
    add("PIPE-05", "test_document_preprocessing", "test_cleaner_normalizes_unicode_controls_and_pdf_line_wraps test_direct_text_formats_preserve_visible_unicode", complete=True, gap="")
    add("PIPE-07 PIPE-08 PIPE-11 PIPE-13", "test_document_preprocessing", "test_chunking_preserves_provenance_and_splits_long_tables test_structure_aware_chunks_never_exceed_embedding_token_budget test_duplicate_content_merges_all_provenance_locations test_cleaner_dedup_provenance_sets_chunk_page_range")
    add("PIPE-09", "test_native_multimodal_rag", "test_caption_without_image_bytes_stays_out_of_native_visual_index test_captionless_image_gets_a_citation_anchor_chunk test_standalone_image_upload_anchors_original_object_for_native_search", complete=True, gap="")
    add("PIPE-10", "test_document_preprocessing", "test_normalize_media_creates_timestamped_segments")
    add("PIPE-12", "test_document_preprocessing", "test_chunking_deduplicates_identical_blocks test_image_asset_with_null_caption_fields_gets_a_safe_anchor_chunk test_equation_with_null_text_fields_is_ignored_without_crashing test_structure_aware_chunks_never_exceed_embedding_token_budget", gap="Null/dedup/length fixtures pass; exhaustive empty-block omission diagnostics are not verified.")
    add("PIPE-14 PIPE-15 PIPE-16", "test_document_preprocessing", "test_index_worker_holds_cross_transaction_lock_and_publishes_atomically test_enrichment_worker_retries_when_execution_lock_is_unavailable")
    add("PIPE-17", "test_document_upload_conflicts", "test_ingestion_dispatch_failure_remains_durably_queued test_ingestion_dispatcher_terminalizes_job_without_document_version")
    add("INDEX-03 INDEX-04 INDEX-07 INDEX-08 INDEX-09 INDEX-10", "test_graph_processing_status", "test_graph_reader_fails_closed_while_publication_is_unresolved test_wrong_workspace_or_backend_is_not_completed test_failed_marker_is_not_treated_as_completed test_multimodal_chunks_are_committed_before_document_status")
    add("INDEX-05", "test_hybrid_retriever_graph", "test_bm25_fallback_tokenizer_removes_unicode_punctuation test_postgres_fts_query_is_bounded_and_uses_or_semantics test_bm25_prefers_indexed_postgres_fts")
    add("INDEX-06", "test_native_multimodal_rag", "test_asset_specs_preserve_native_locator_and_are_deterministic test_caption_without_image_bytes_stays_out_of_native_visual_index test_asset_specs_ignore_expired_parser_temp_image_paths")
    add("RAG-04", "agentic.test_evaluation_metrics", "test_single_retriever_baselines_disable_native_and_other_channels", gap="Sparse-only and dense-only baseline flags verified; isolated graph-only/native-only executions still required.")
    add("RAG-05", "test_native_multimodal_rag", "test_native_rrf_preserves_artifact_identity_and_modality test_retrieval_adapter_keeps_native_artifact_id_and_locator")
    add("RAG-06", "test_native_multimodal_rag", "test_evidence_agent_selects_native_modality_tools")
    add("RAG-08", "test_05d_orchestration", "test_follow_up_retrieval_query_contains_prior_grounded_context")
    add("RAG-12", "test_hybrid_retriever_graph", "test_graph_timeout_keeps_warmup_running test_hybrid_candidate_pool_is_deep_but_bounded_for_agent_reranking")
    add("RAG-13", "test_05_memory", "test_context_budget_allocation")
    add("CHAT-07 CHAT-08", "agentic.test_contracts_router_budget", "test_router_preserves_chat_mode_policy_and_routes_complex_goals test_router_sends_personalized_learning_decisions_to_multi_agent")
    add("CHAT-11", "test_chat_modes_matrix", "*")
    add("STREAM-07 STREAM-08 STREAM-09", "test_product_security_contracts", "test_failed_staged_edit_preserves_the_existing_branch test_successful_staged_edit_replaces_branch_only_at_done test_second_edit_on_same_conversation_is_rejected test_edit_pipeline_uses_flush_only_until_branch_publication")
    add("STREAM-02 STREAM-03 STREAM-04 STREAM-05 STREAM-06", "test_e2e_pipeline", "*", gap="Database/Redis pipeline tests use deterministic provider doubles; all live browser/disconnect/cache-side-effect boundaries are not covered.")
    add("CITE-08 CITE-09 CITE-10 CITE-11 CITE-12 CITE-13 CITE-14 CITE-15", "agentic.test_evidence_and_critic", "*", gap="Typed claim/release regression, including explicit provider doubles. No independent entailment or semantic gold judgment for arbitrary generated responses.")
    add("CITE-06", "agentic.test_chat_citation_metadata", "test_agent_citations_without_chunks_survive_message_reload test_relational_citation_position_wins_over_metadata_fallback test_sparse_agent_markers_are_remapped_to_dense_public_indices")
    add("TOOL-01 TOOL-03 TOOL-05 TOOL-06 TOOL-08", "test_tool_product_contracts", "*")
    add("TOOL-02", "test_tool_product_contracts", "test_non_commands_do_not_call_tools test_polite_creation_requests_call_tools test_valid_negative_constraint_does_not_cancel_creation", complete=True, gap="")
    add("TOOL-04", "test_tool_product_contracts", "test_metadata_failure_never_becomes_rag_noop", gap="Failure short-circuit tested; separate live timeout and bounded error presentation still required.")
    add("TOOL-09", "test_provider_availability", "test_image_api_generates_only_inside_authenticated_provider_scope test_authenticated_image_key_cannot_publish_unreported_model")
    add("AGENT-01 AGENT-02 AGENT-03 AGENT-04 AGENT-05", "agentic.test_contracts_router_budget", "*")
    add("AGENT-07", "agentic.test_evidence_and_critic", "test_critic_repairs_minor_json_syntax_but_typed_parser_remains_fail_closed test_critic_retries_one_invalid_provider_contract_without_visual_payload test_critic_rejects_supported_claim_without_claim_text", complete=True, gap="")
    add("AGENT-09", "agentic.test_workflow_integration", "test_retrieve_more_at_tool_budget_returns_verified_partial_answer test_revision_input_budget_exhaustion_releases_verified_partial test_retrieval_failure_is_not_reported_as_missing_evidence", complete=True, gap="")
    add("AGENT-10 AGENT-12 AGENT-14 AGENT-15 AGENT-17", "agentic.test_persistence", "*")
    add("AGENT-14 RECOVER-09", "agentic.test_outbox_dispatcher", "*")
    add("AGENT-16", "agentic.test_workflow_integration", "test_runtime_failure_closes_the_active_step test_client_cancellation_uses_independent_terminal_session test_stale_run_reconciliation_closes_steps_and_emits_failure", complete=True, gap="")
    add("AGENT-18 APPROVAL-04 APPROVAL-05 APPROVAL-07", "agentic.test_agent_runs_api", "*")
    add("APPROVAL-01 APPROVAL-02 DECISION-05 DECISION-08 DECISION-09 DECISION-10 DECISION-11 DECISION-13", "agentic.test_learning_decision", "*", gap="Synthetic scoped learner contracts; browser/user journey, exhaustive clock boundaries and expert utility are separate.")
    add("DECISION-01 DECISION-12 DECISION-14", "test_personal_surface_acceptance", "*")
    add("STUDY-03 STUDY-06 STUDY-09 STUDY-11 STUDY-12", "test_personal_surface_acceptance", "*")
    add("STUDY-05 STUDY-13", "test_study_quality_service", "*")
    add("STUDY-15", "test_study_artifact_render_contract", "*")
    add("STUDY-16 TASK-PLAN-04", "test_study_notebook_atomicity", "*",
        gap="Independent DB sessions cover duplicate notebook saves, rollback and unknown output IDs. Live API/browser AI edits, source/version retention and the rest of the full criterion remain separate.")
    add("TASK-SUM-01 TASK-SUM-02 TASK-GUIDE-01 TASK-GUIDE-02 TASK-CONCEPT-01 TASK-CONCEPT-02 TASK-OUTLINE-01", "test_study_quality_service", "test_strict_study_shapes_match_render_contract test_long_structured_artifacts_reserve_space_for_required_final_sections", gap="Task shape/prompt boundaries only. New real generation and independent content/gold review are not closed.")
    add("TASK-FAQ-01", "test_study_quality_service", "test_faq_selects_source_supported_examples_without_claiming_global_absence test_english_faq_labels_are_parsed_and_pass_the_bilingual_contract test_faq_contract_rejects_an_item_with_missing_learning_fields")
    add("TASK-QUIZ-01", "test_study_quality_service", "test_quiz_contract_accepts_complete_grounded_questions test_quiz_contract_rejects_invalid_options_and_duplicate_questions")
    add("TASK-CARD-01", "test_study_flashcard_response", "*")
    add("TASK-EXAM-01", "test_study_quality_service", "test_mock_exam_counts_and_repair_failures_are_system_owned test_mock_exam_accepts_equivalent_complete_answer_keys test_mock_exam_does_not_infer_an_absent_answer")
    add("TASK-CASE-01 TASK-CASE-02", "test_study_artifact_render_contract", "test_case_study_payload_separates_learning_workspace", gap="Structured case/hint payload only, not live generated case quality or browser progressive disclosure.")
    add("TASK-MAP-01", "test_study_artifact_render_contract", "test_mind_map_payload_preserves_hierarchy")
    add("TASK-CANVAS-01", "test_study_artifact_render_contract", "test_canvas_payload_creates_columns")
    add("TASK-COMPARE-02", "test_study_artifact_render_contract", "test_comparison_payload_builds_source_matrix_and_synthesis")
    add("TASK-ANNOTATE-01 TASK-ANNOTATE-02", "test_study_artifact_render_contract", "test_annotated_reading_payload_preserves_excerpt_and_margin_notes")
    add("TASK-POD-01", "test_study_quality_service", "test_podcast_requires_two_speakers test_english_podcast_preserves_actual_speakers_and_turns")
    add("TASK-VIDEO-01 TASK-VIDEO-02", "test_study_lesson_video", "test_export_rejects_missing_shots test_duplicate_provider_image_does_not_complete_video test_export_rejects_stale_shot_narration test_lesson_frames_are_distinct_and_keep_scene_content")
    add("TASK-PLAN-01 TASK-PLAN-02", "test_study_artifact_render_contract", "test_study_plan_separates_source_answers_from_progress_tasks test_english_study_plan_preserves_days_duration_and_reference_answers")
    add("TASK-OUTLINE-02", "test_study_quality_service", "test_outline_review_groups_topics_without_dropping_lines_or_numbers")
    add("MEDIA-04", "test_study_audio_export", "test_synthesis_preserves_long_text_and_publishes_only_completed_output test_synthesis_retries_transient_errors_with_fresh_client test_synthesis_bounds_retries_and_cleans_partial_output test_synthesis_does_not_retry_permanent_http_errors test_synthesis_propagates_cancellation_without_retry", complete=True, gap="")
    add("MEDIA-07 MEDIA-08 MEDIA-09 MEDIA-10 MEDIA-11 MEDIA-12 MEDIA-14 MEDIA-18", "test_study_lesson_video", "*", gap="Media contract/renderer regressions include synthetic audio/images/provider doubles; no newly generated product MP3/MP4 end-to-end export acceptance.")
    add("MEDIA-11 MEDIA-12", "test_study_export_recovery", "*")
    add("MEM-01 MEM-02 MEM-04 MEM-05", "test_personal_surface_acceptance", "*")
    add("MEM-06 MEM-07", "test_product_security_contracts", "test_memory_extraction_signal_only_accepts_durable_user_facts")
    add("MEM-08 MEM-09 MEM-10 MEM-11 MEM-12 MEM-13", "test_08_postprocess", "*")
    add("MEM-16 MEM-17", "test_05_memory", "test_memory_cache_isolates_users_in_shared_conversation test_memory_cache_keeps_complete_context_bundle test_parallel_memory_timeout_drains_cancelled_tasks")
    add("MEM-18 STUDY-11", "test_product_security_contracts", "test_background_ai_scope_sets_and_resets_user_providers")
    add("OPSUI-01", "test_workspace_overview", "*")
    add("OPSUI-07 OPSUI-09", "test_notifications_product", "*")
    add("OPSUI-10", "test_account_activity", "*")
    add("SEC-08", "test_video_upload_policy", "test_server_errors_never_expose_internal_exception_details")
    add("SEC-11", "test_product_security_contracts", "test_user_api_key_store_preserves_other_users_and_encrypts_secrets test_credential_key_rotation_reads_retired_key_and_reencrypts")
    add("RECOVER-10", "test_document_upload_conflicts", "test_ingestion_dispatch_failure_remains_durably_queued test_ingestion_dispatcher_terminalizes_job_without_document_version test_index_reconciles_graph_completed_before_vector_publish")
    add("RECOVER-11", "test_cloudcode_auto_router", "test_auto_retry_budget_stops_new_attempts test_auto_stream_switches_model_only_before_first_token")
    add("RESEARCH-10 RESEARCH-11", "test_model_comparison", "*", gap="Runner rejection/coverage contracts tested; this is not a newly completed official benchmark with locked corpus/index and all predictions.")
    add("MMQA-01 MMQA-09", "test_research_audit", "test_official_adapter_fails_before_import_for_invalid_or_unlabelled_gold test_official_adapter_uses_upstream_alignment_and_numeric_rules")
    add("TRUTH-02", "test_ragtruth_locked_check", "*", complete=True, gap="")
    add("TRUTH-06 TRUTH-10", "test_research_audit", "test_critic_errors_are_not_hallucinations_or_complete_success test_critic_rejects_duplicate_or_invalid_predictions test_binary_metrics_reject_empty_and_unaligned_inputs")
    add("LEARN-10 LEARN-11 LEARN-13", "test_learning_decision_benchmark", "*")
    add("STAT-01", "agentic.test_evaluation_metrics", "test_answer_and_citation_metrics_are_deterministic test_unanswerable_cases_do_not_inflate_answer_or_citation_metrics", complete=True, gap="")
    add("STAT-01", "test_research_audit", "test_binary_metrics_reject_empty_and_unaligned_inputs test_official_adapter_uses_upstream_alignment_and_numeric_rules", complete=True, gap="")
    add("STAT-03 STAT-04 STAT-10", "test_research_audit", "test_bootstrap_is_paired_and_reproducible test_bootstrap_rejects_invalid_samples test_bootstrap_detects_positive_constant_difference", gap="Statistical primitives tested; actual confirmatory cluster units, repeated model runs, multiplicity and a complete benchmark remain open.")
    add("HUMAN-01 HUMAN-05", "test_research_audit", "test_review_form_does_not_disclose_model_or_gold test_ai_review_scoring_cannot_claim_human_validation test_ai_review_preserves_blank_form_and_source_hashes test_ai_review_rejects_misattribution_or_invalid_labels", gap="Exporter/attribution safeguards are tested, not actual independent human grading or expert utility.")
    return rows


def validate():
    errors = []
    for case, mapping in contracts().items():
        for required in mapping["tests"]:
            path = ROOT / "server/tests" / (required["file"].replace(".", "/") + ".py")
            tree = ast.parse(path.read_text(encoding="utf-8"))
            names = {node.name for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}
            if required["name"] != "*" and required["name"] not in names:
                errors.append({"case_id": case, **required})
    if errors:
        raise ValueError(json.dumps(errors))
    print(json.dumps({"validated_criteria": len(contracts())}))


def review(label, name):
    validate()
    directory = BASE / label
    receipt_path = directory / "receipt.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    if receipt["source_before"] != receipt["source_after"] or receipt["error_type"]:
        raise RuntimeError("Changed or incomplete test snapshot")
    xml_path = directory / "tests.xml"
    tests = ET.parse(xml_path).getroot().findall(".//testcase")
    snapshot = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    pending = {row["case_id"]: row for row in snapshot["pending_cases"]}
    rows = []
    for case, mapping in contracts().items():
        if case not in pending:
            continue
        selected, missing = {}, []
        for required in mapping["tests"]:
            found = [test for test in tests if test.attrib["classname"].endswith(required["file"])
                and (required["name"] == "*" or test.attrib["name"].split("[")[0] == required["name"])]
            if not found:
                missing.append(required)
            for test in found:
                key = test.attrib["classname"] + "::" + test.attrib["name"]
                selected[key] = "FAIL" if test.find("failure") is not None or test.find("error") is not None else "SKIP" if test.find("skipped") is not None else "PASS"
        failures = [key for key, status in selected.items() if status == "FAIL"]
        status = ("FAIL" if failures else "NOT_RUN" if not selected else "PARTIAL"
            if missing or "SKIP" in selected.values() or not mapping["complete_contract"] else "PASS")
        rows.append({"case_id": case, "expected": pending[case]["expected"], "status": status,
            "evidence_kind": "UNIT/INTEGRATION (provider/fault doubles labelled in source)",
            "tests": selected, "missing_selectors": missing, "remaining": mapping["remaining"],
            "evidence_paths": [str(xml_path.relative_to(ROOT)), str(receipt_path.relative_to(ROOT))]})
    if "FINAL-02" in pending:
        rows.append({"case_id": "FINAL-02", "expected": pending["FINAL-02"]["expected"],
            "status": "PASS" if receipt["exit_code"] == 0 else "FAIL", "tests": {}, "missing_selectors": [],
            "evidence_kind": "FULL BACKEND UNIT/INTEGRATION", "remaining": "Not all live/browser/research acceptance gates.",
            "skips": [{"name": test.attrib["name"], "reason": test.find("skipped").get("message")} for test in tests if test.find("skipped") is not None],
            "evidence_paths": [str(xml_path.relative_to(ROOT)), str(receipt_path.relative_to(ROOT))]})
    result = {"scope": "Manual criterion-to-assertion mapping. PARTIAL is not product acceptance and remains unticked. No count inferred from test names alone or borrowed live-generation claims.",
        "backend_tests": len(tests), "test_counts": dict(Counter("FAIL" if t.find("failure") is not None or t.find("error") is not None else "SKIP" if t.find("skipped") is not None else "PASS" for t in tests)),
        "case_counts": dict(Counter(row["status"] for row in rows)), "case_records": rows,
        "source_before": receipt["source_before"], "source_after": receipt["source_after"],
        "junit_sha256": hashlib.sha256(xml_path.read_bytes()).hexdigest()}
    if not name.replace("_", "").isalnum():
        raise ValueError("Use a simple review label")
    target = directory / (name + ".json")
    if target.exists():
        raise FileExistsError(target)
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: result[key] for key in ("backend_tests", "test_counts", "case_counts")}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label")
    parser.add_argument("--validate", action="store_true")
    parser.add_argument("--review-name", default="criterion_review")
    args = parser.parse_args()
    if args.validate:
        validate()
    elif args.label:
        review(args.label, args.review_name)
    else:
        parser.error("--label or --validate is required")
