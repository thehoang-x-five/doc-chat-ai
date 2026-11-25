# TheDocAI Codebase Inventory

> Generated mechanically from the current source tree. Do not describe removed files here.
> Regenerate with `python scripts/generate_codebase_inventory.py`.

## Documentation and maintenance artifacts

### docs/uml/reference_repos/
- Three reference-only Chat/Agent/group full-flow activity diagrams: DeepTutor,
  xiajiao and OpenAgents Workspace; source-map README,42-file SHA-256 manifest
  and verified SVG/PNG previews. These are upstream source reviews, not TheDocAI
  runtime modules or evidence that the remaining UAG plan is implemented.

### AGENTS.md
- Repository structure, dependency rules and mandatory coding-agent workflow.

### docs/README.md
- Canonical documentation index and maintenance rules.

### docs/MANUAL_CHAT_TEST_PLAN.md
- Current manual regression plan for chat modes, citations, tools, media and edit flows.

### docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md
- Full-project plan v1.1 with fixed scope, ACL expectations, fixture/gold data, static route inventory, execution budgets and research design. Round-one partial checkboxes are evidence-gated; not overall product acceptance.

### docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_ROUND1_2026_10_24.md
- Round-one API/browser/contracts/offline evidence and per-case ledger; records category ACL, real OTP delivery failure and dependency audit findings without claiming all acceptance gates passed.

### docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_ROUND2_2026_10_24.md
- Focused category/OTP/SMTP/frontend safety repairs, current-image targeted tests, impact-reviewed preserved results and the unresolved installed Python advisory scan; not full-project acceptance.

### docs/DOCUMENT_PREPROCESSING_PIPELINE.md
- Current Extract, Clean, Normalize, Structure, Chunk and publication contract.

### docs/AGENTIC_RUNTIME_AUDIT.md
- Current P0-P3 implementation status, recovery guarantees, test evidence and open research gates.

### docs/FOUR_AGENT_PRODUCT_ARCHITECTURE_REPORT.md
- Current four-Agent architecture, learner model, approval flow, migration, verification and limitations.

### docs/RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md
- Thesis problem, hypotheses, datasets, baselines, metrics and controlled experiment protocol.

### docs/uml/
- Ten source-current PlantUML flows, one detailed flow per runtime domain.

### docs/uml/report_sources/ and docs/uml/report/
- Twenty-eight Vietnamese domain/type diagrams with source coverage, full technical SVG/PDF, 300-dpi plates, one-image full ERD, Word and source hashes.
- ERD is derived offline from ORM metadata; JSON IDs are not invented SQL FKs and no live database is inspected.

### docs/uml/targets/
- Proposed telemetry ERD, delta JSON, full/three detail renders and target dictionary. Not implemented; separate from 57-table current ORM.

### docs/specifications/
- Source/OpenAPI-checked API tables (238 operations/203 URLs), 202 reusable schemas, 54 detailed use cases, 16 Study variants and 13 Vietnamese use-case diagrams; Word plus reviewable Markdown/JSON. Not runtime acceptance.

### scripts/generate_api_usecase_docs.py
- Functions: digest, read_json, write_json, dependencies, router_mounts, source_routes, capture, schema_label, resolve, md_cell, overview_description, operations, usecase_operations, document, table, diagram_source, write_diagrams, write_api, write_usecases, source_hashes, output_hashes, build, verify, main.
- Follows mounted routers, enforces exhaustive API/UC coverage, extracts dependency auth/errors, writes native Word tables and offline diagrams, checks source/output hashes. No business API, model or DB calls.

### scripts/test_api_usecase_docs.py
- SpecificationTests: route parity, retired/public/admin exceptions, mandatory descriptions, complete/valid UC selectors, all Study types, schema formatting, native Word table/image bounds, source links, render coverage/pixels and manifest integrity.

### scripts/render_target_erd.py and scripts/test_target_erd.py
- Design-only functions: column, target_schema, diagram_source, validate_text_bounds, write_dictionary, build, main. Validate proposed FK/types/unique/tenant keys, text bounds and no base mutation; never write a live DB.

### docs/reports/
- Dated weekly/runtime reports, generated paper matrix and explicitly archived report template.

### docs/reports/midterm/
- Two-member Vietnamese CNTT midterm manuscript/DOCX/PDF: primary-template typography/layout, seven chapters, UC integrated in chapter 3, full schema/ERD in chapter 4 and API in chapter 5; V4 preserves reviewed front matter from V3 and adds ingestion/Docling/OCR/Neo4j, scoring/top-k/rerank, nine evidence-first patterns and scoped Memori lifecycle explanations with four detailed diagrams. Research methods, scoped UI figures and evaluation plans remain distinct from measured results. Authoring/reproduction notes stay outside the report. Not a new product acceptance run.

### scripts/build_midterm_report.py and scripts/test_midterm_report.py
- Template inspection, style/layout copying, native tables, captions/TOC, domain ERD and 655-column dictionary, source manifests, isolated Word COM finalization and PDF verification. Tests cover chapter allocation, editorial prose, two identities/advisor, full UC/API/ORM coverage, image bounds, evidence interpretation and Word/PDF fields.
- Functions: paragraph_info, inspect_templates, sha, font, configure_styles, page_layout, field, page_numbers, body, cover, front_page, front_matter, signature, native_table, report_inputs, schema_domain_descriptions, presentation_sources, render_midterm_figures, preserved_front_document, build_report, finalize_word, check_report, preview_report, main. ReportBuilder: heading, caption, table, image, usecases, apis, schema, markdown.

### docs/DOCUMENTATION_STATUS.md
- Source-reviewed contract table, per-document scope and explicit unresolved acceptance gates.

### docs/DOCUMENTATION_CATALOG.md and docs/documentation_manifest.json
- Complete generated file index plus original/relocated paths and SHA-256; preserves dated content and binaries.

### docs/research/
- General research notes; not a runtime source of truth.

### scripts/generate_codebase_inventory.py
- Regenerates this source inventory from the current backend and frontend trees.

### scripts/capture_agent_reference_provenance.mjs
- Read-only selected Agent reference inspection: commit/source hashes, original root licenses, dirty-diff fingerprints and implemented/proposed destination mapping. Exclusive receipt creation, no archive, repo mutation or deletion.

### scripts/archive_agent_reference_repos.mjs
- Recoverable private archives of xiajiao/openagents outside GitHub, including .git/local/ignored data. Verifies restored byte hashes and Git state; excludes only untracked reinstallable dependencies/caches, rejects links and existing output. Never deletes references or touches DeepTutor.
- Functions: hash, within, plainDirectory, fileHash, snapshot, git.

### scripts/package_local_fe_bundle.mjs
- Offline fallback: rebuild Vite locally, reject links/source drift, package content-addressed assets over the serving Nginx image, verify config/index hash and retain rollback tag. Writes an exclusive receipt; never restarts services or changes ports/dependencies.
- Functions: run, files, fingerprint, sourceFingerprint.

### scripts/maintain_documentation.py
- AST literal version checks, Markdown parser link audit, classified relocation and historical-content preservation.
- Functions: checked_path, digest, read_literal, audit_contracts, planned_moves, destinations, local_target, rewrite_references, reorganize, verify_preservation, archive_index, repair_relocated_links, write_catalog, main.

### scripts/test_documentation_maintenance.py
- DocumentationMaintenanceTests: isolated path/link/parser/classification/preservation/AST regressions; no product/provider calls.

### scripts/test_midterm_acceptance_plan.py
- MidtermPlanTests: all 49 numbered findings/architecture areas, W00-W10 coverage, unchanged 644 acceptance IDs, valid cross-references and two narrow source-derived diagram contracts. Offline documentation checks, not runtime or research acceptance.

### scripts/finalize_verification_campaign.py and scripts/test_ui_acceptance_followup.py
- Evidence-linked 644-case closeout; frontend/route/upload receipts require complete passing checks, stable source hashes, cleanup and no orphans. UiAcceptanceFollowupTests reject stale/incomplete/failed receipts and prevent a URL network double from passing live transcript acceptance.

### scripts/test_fixture_boundary_followup.py
- FixtureBoundaryFollowupTests: exactly ten scoped setup/upload/parser/inventory gates; actor separation, cleanup, runtime hashes, fixture hashes/licensing, upload orphans, browser session cleanup and frontend/browser regression. No runtime mutation or human-research claims.

### scripts/review_to145_contracts.py and scripts/test_to145_contracts.py
- Twenty explicit routing/learner/approval/verification/metadata/preflight criterion-to-assertion mappings. Require current fingerprints, isolated database, complete passing JUnit selectors, metadata receipts and ledger consistency; preserve manifest-verified document relocations. Contract tests and synthetic learners are not independent semantic or scientific validation.

### scripts/prepare_to170_batch.py, scripts/review_to170_batch.py and scripts/test_to170_batch.py
- Twenty-five scoped readiness/API/browser/Memory/Agent mappings, ten explicitly preparation. Operation/route inventory, budgets, hashes, exact regressions, session cleanup and corrected harness controls gate publication. No automatic all-product or research acceptance.

### scripts/verify_acceptance_backup.py
- Fixed disposable acceptance DB pg_dump/isolated restore, private dump hash and selected row/schema comparison. Reject an existing restore target; never reset serving DBs/volumes. Not full-stack disaster recovery; never distribute the private dump.

### scripts/prepare_to200_batch.py and scripts/capture_to200_source.py
- Snapshot original candidate conditions, bounded resources and per-file pre-fix hashes. Candidate selection or a late expansion is not benchmark preregistration or acceptance.

### scripts/review_to200_batch.py and scripts/test_to200_batch.py
- Twenty-nine accepted conditions; OAUTH-08 remains blocked despite labelled browser controls. Exact selector/receipt hashes and negative publication controls; no independent research or deployment guarantee.

### scripts/verification_source_impact.py
- Retain known historical source snapshots only when the exact two helper edits and one added regression file match, runner unchanged and full isolated regressions pass. Reject other drift; never relabel old live receipts as new execution.

### scripts/prepare_to255_batch.py, scripts/review_to255_batch.py and scripts/test_to255_batch.py
- Freeze 74 functional candidates, check per-criterion evidence and retain partial conditions unticked. The numeric target of 255 is not a waiver. Includes fresh password-browser, Study key and approval controls; no email/consent or benchmark inference claim.

### scripts/verification_study_request_impact.py
- Pins the pre-fix file snapshot, allows only the Study request identity correction and its new test file, and requires fresh full regressions plus preserved before/after negative controls. Retains historical review hashes without pretending they are fresh live requests.

### scripts/map_legacy55_acceptance.py
- Maps all 55 historical criterion rows to current 644-row plan IDs without inheriting their old AUTO/LIVE/partial results as PASS.

### scripts/render_report_diagrams.py
- Offline schema/diagram renderer. Functions: sha, report_coverage, load_schema, schema_snapshot, validate_groups, column_label, erd_source, write_schema, render_svg, vector_pdf, normalized, svg_metrics, page_tiles, export_detail, insert_vi_label, make_figure, write_gallery, write_coverage, write_word, export_erd_poster, find_tools, build, verify_pack, main.

### scripts/test_report_diagrams.py
- ReportDiagramTests: ten-domain Vietnamese coverage/source references, Unicode PDF/font preservation, ORM/FK cardinality, all fields, complete tiles and isolated settings.

### scripts/generate_paper_review_workbook.py
- Generates and validates `docs/reports/submission/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx` from reviewable source metadata.

### scripts/export_submission_report.py
- Exports parsed Markdown to DOCX with native headings and tables; functions: `inline`, `export`.

### scripts/plot_submission_evidence.py
- Plots saved component and local-smoke measurements with explicit sample scope; functions: `save`, `plot`.

## Backend (Python) - 893 files

### server/alembic/__init__.py
- No top-level classes or functions.

### server/alembic/env.py
- **Top-level functions:**
  - `run_migrations_offline`, `run_migrations_online`

### server/alembic/versions/29309ad81fea_increase_document_processing_step_.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/5da3eb5bca07_initial_schema.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/798aaed39fa5_add_pgvector_extension_and_embedding_.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/__init__.py
- No top-level classes or functions.

### server/alembic/versions/add_agent_appearance.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_agent_markdown_skills.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_agent_recovery_lease_and_idempotency.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_agent_run_response_message.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_agent_team_task_store.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_agentic_workflow_tables.py
- **Top-level functions:**
  - `upgrade`, `downgrade`
- **Purpose:**
  - Adds persistent P0/P1 runs, steps, idempotent tool calls, evidence, decisions, approvals and versioned workflow events.

### server/alembic/versions/add_central_execution_telemetry.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_chunk_fts_index.py
- **Top-level functions:**
  - `upgrade`, `downgrade`
- **Purpose:**
  - Adds the GIN expression index used by workspace/document-scoped PostgreSQL full-text lexical retrieval.

### server/alembic/versions/add_chunk_provenance_metadata.py
- **Top-level functions:**
  - `upgrade`, `downgrade`
- **Purpose:**
  - Adds page-layout, section, media timestamp, parser and source provenance to canonical chunks.

### server/alembic/versions/add_citation_position.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_conversation_agent_groups.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_document_categories.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_dynamic_agent_definitions.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_google_auth_user_fields.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_graph_chunk_mappings.py
- **Top-level functions:**
  - `upgrade`, `downgrade`
- **Purpose:**
  - Persists workspace-scoped LightRAG chunk references to canonical PostgreSQL chunks for citation-safe Graph RAG retrieval.

### server/alembic/versions/add_graph_publication_fence.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_ingestion_product_guards.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_learner_decision_models.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_learning_observation_source_index.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_learning_planner.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_memori_fact_localization_and_graph_links.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_memori_pending_facts.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_memori_pin_state.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_memori_prefs_attrs.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_memori_tables.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_memori_type_fields.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_message_metadata.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_message_updated_at.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_native_multimodal_index.py
- **Top-level functions:**
  - `upgrade`, `downgrade`
- **Purpose:**
  - Adds stable image/table assets, separate pgvector embeddings and per-version text/visual/table/temporal/graph capability state.

### server/alembic/versions/add_notebook_assistant.py
- **Top-level functions:**
  - `upgrade`, `downgrade`
- **Purpose:** additive notebook_assistant_v1 following reviewed_agent_memory_v1; upgrade/downgrade verification requires isolated storage, never downgrade serving history.

### server/alembic/versions/add_notebook_evidence.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_notebook_threads_proposals.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_notifications.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_personal_preferences.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_processing_progress.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_reviewed_agent_memory.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_rolling_conversation_summaries.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_scoped_memory_notebook_context.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_study_artifacts.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_study_practice_tables.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_temporal_fields.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_transformation_job_runtime.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_user_admin_and_message_audit.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_workspace_tool_policy.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/align_model_schema_quality_gate.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/cdaba46904f0_add_chunk_metadata_fields.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/merge_agents_personal_preferences.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/remove_document_tags.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/scope_memori_entities_by_workspace.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/app/__init__.py
- No top-level classes or functions.

### server/app/api/__init__.py
- No top-level classes or functions.

### server/app/api/deps.py
- **Top-level functions:**
  - `get_redis`, `get_current_user`, `require_admin`, `ensure_workspace_member`, `get_current_user_optional`, `get_storage_path`, `get_max_file_size`, `resolve_workspace_id`, `get_workspace_id`

### server/app/api/v1/__init__.py
- No top-level classes or functions.

### server/app/api/v1/admin.py
- **Top-level functions:**
  - `get_ai_execution_metrics`, `_count_admins`, `_lock_admin_changes`, `_build_user_response`, `list_users`, `create_user`, `get_user_avatar`, `upload_user_avatar`, `delete_user_avatar`, `update_user`, `update_user_role`, `reset_user_password`, `revoke_user_sessions`, `_raise_admin_workspace_error`, `list_user_workspaces`, `create_user_workspace`, `update_workspace`, `delete_workspace`, `update_user_workspace_membership`, `remove_user_workspace_membership`, `transfer_workspace_owner`

### server/app/api/v1/agent_runs.py
- **Top-level functions:**
  - `list_conversation_runs`, `stop_agent_run`, `_stage_approved_study_job`, `_authorized_run`, `get_run_contract`, `get_team_tasks`, `get_actor_wait`, `reply_to_actor`, `decide_actor_action`, `get_agent_run`, `get_agent_run_steps`, `get_agent_run_events`, `get_agent_run_decisions`, `get_agent_run_recommendations`, `get_agent_run_approvals`, `resolve_agent_approval`

### server/app/api/v1/agents.py
- **Classes:**
  - `MemoryRecallPreview`
- **Top-level functions:**
  - `recall_memory`, `list_memory`, `create_memory`, `review_memory`, `merge_memories`, `restore_memory`, `undo_memory_merge`, `memory_history`, `update_memory`, `memory_repository`, `list_groups`, `create_group`, `list_skills`, `create_skill`, `get_skill`, `update_skill`, `delete_skill`, `get_group`, `save_group`, `agent_files`, `pin_group_answer`, `unpin_group_answer`, `agent_catalog`, `list_agents`, `create_agent`, `conversation_agents`, `add_conversation_agent`, `update_conversation_agent`, `agent_revisions`, `start_agent_chat`, `agent_chat_history`, `get_agent`, `update_agent`, `clone_agent`, `delete_agent`

### server/app/api/v1/analytics.py
- **Top-level functions:**
  - `get_usage_summary`, `get_usage_by_provider`, `get_usage_by_model`, `get_daily_usage`, `get_dashboard_stats`, `get_recent_activity`, `get_cost_breakdown`

### server/app/api/v1/apikeys.py
- **Classes:**
  - `ApiKeyInfo`
  - `SaveApiKeyRequest`
  - `TestApiKeyResponse`
- **Top-level functions:**
  - `get_api_keys`, `save_api_key`, `delete_api_key`, `test_api_key`

### server/app/api/v1/auth.py
- **Top-level functions:**
  - `_check_auth_rate_limit`, `_google_auth_state_key`, `_google_exchange_key`, `_store_google_auth_state`, `_consume_google_auth_state`, `_store_google_exchange`, `_consume_google_exchange`, `get_client_ip`, `_backend_redirect_uri`, `_validated_frontend_origin`, `_frontend_auth_redirect`, `google_login`, `google_callback`, `exchange_google_login`, `register`, `login`, `refresh_token`, `logout`, `request_otp`, `verify_otp`, `forgot_password`, `change_password`, `get_current_user_info`, `get_recent_account_activity`

### server/app/api/v1/categories.py
- **Classes:**
  - `CategoryCreate`
  - `CategoryUpdate`
  - `CategoryResponse`
  - `CategoryListResponse`
  - `SetCategoryRequest`
- **Top-level functions:**
  - `_require_workspace_access`, `list_categories`, `create_category`, `update_category`, `delete_category`, `refresh_category_summary`, `categorize_document`, `set_document_category`

### server/app/api/v1/chat.py
- **Classes:**
  - `MessageSearchResult`
- **Top-level functions:**
  - `surface_capabilities`, `_conversation_write_lock_key`, `_acquire_conversation_write_lock`, `_release_conversation_write_lock`, `_get_cloudcode_account_scope`, `_optional_uuid`, `_metadata_agent_citations`, `_check_rate_limit_local`, `_release_stream_local`, `_check_rate_limit`, `_release_stream`, `_reset_context_token`, `check_workspace_access`, `get_conversation_message_count`, `create_conversation`, `list_conversations`, `get_conversation`, `update_conversation`, `_build_send_message_response`, `bulk_delete_conversations`, `delete_conversation`, `toggle_pin_conversation`, `toggle_archive_conversation`, `update_conversation_note`, `get_messages`, `get_message_citations`, `edit_message_and_reprocess`, `send_message`, `stream_query`, `get_workspace_images`, `get_conversation_stats`, `search_workspace_messages`

### server/app/api/v1/cloudcode.py
- **Classes:**
  - `OAuthUrlResponse`
  - `OAuthStartResponse`
  - `OAuthStatusResponse`
  - `OAuthCallbackRequest`
  - `AddRefreshTokenRequest`
  - `AccountResponse`
  - `AccountListResponse`
  - `StatisticsResponse`
  - `GenerateRequest`
  - `GenerateResponse`
- **Top-level functions:**
  - `_oauth_key`, `_oauth_redis`, `_oauth_set`, `_oauth_get`, `_oauth_claim`, `_oauth_delete`, `_change_account_access`, `_require_cloudcode_admin`, `start_oauth`, `browser_oauth_callback`, `_oauth_result_html`, `_process_oauth_callback`, `check_oauth_status`, `cancel_oauth`, `get_oauth_url`, `oauth_callback`, `add_account_from_refresh_token`, `list_accounts`, `add_account`, `remove_account`, `revoke_account_sharing`, `set_default_account`, `refresh_account`, `get_account_details`, `refresh_all_accounts`, `get_statistics`, `generate_content`, `list_available_models`, `reload_accounts`

### server/app/api/v1/dashboard.py
- **Classes:**
  - `DashboardRequest`
  - `PatternDashboardRequest`
  - `ComparisonDashboardRequest`
  - `ChartDataResponse`
  - `AlertResponse`
  - `DashboardResponse`
- **Top-level functions:**
  - `get_pattern_dashboard`, `get_system_dashboard`, `get_comparison_dashboard`, `export_pattern_dashboard_json`, `export_pattern_dashboard_html`, `export_system_dashboard_json`, `export_system_dashboard_html`, `get_health_summary`, `list_patterns`

### server/app/api/v1/documents.py
- **Top-level functions:**
  - `upload_document`, `upload_from_url`, `list_documents`, `get_document`, `rename_document`, `confirm_presigned_upload_url`, `delete_document`, `archive_document`, `restore_document`, `reindex_document`, `retry_document_enrichment`, `get_document_versions`, `get_document_chunks`, `get_document_text`, `normalize_media_mime_type`, `build_content_disposition`, `download_document`

### server/app/api/v1/execution_diagnostics.py
- **Top-level functions:**
  - `response`, `summary`, `spans`, `trace`, `acknowledge`

### server/app/api/v1/feedback.py
- **Classes:**
  - `FeedbackTarget` (methods: validate_source)
  - `LikeFeedbackRequest`
  - `DislikeFeedbackRequest`
  - `ReportFeedbackRequest`
  - `FeedbackResponse`
  - `FeedbackSummaryResponse`
- **Top-level functions:**
  - `_get_feedback_collector`, `_ensure_feedback_target`, `like_response`, `dislike_response`, `report_response`, `get_feedback_summary`

### server/app/api/v1/health.py
- **Classes:**
  - `ComponentHealth`
  - `ProviderHealthInfo`
  - `HealthResponse`
  - `DetailedHealthResponse`
  - `ReadinessResponse`
  - `LivenessResponse`
- **Top-level functions:**
  - `set_startup_time`, `get_uptime`, `check_database`, `check_redis`, `check_celery_broker`, `check_minio`, `check_celery`, `check_rag_cache`, `check_evaluation_service`, `check_timeline_service`, `get_provider_health_info`, `health_check`, `detailed_health_check`, `readiness_probe`, `liveness_probe`, `provider_health`, `provider_health_history`

### server/app/api/v1/images.py
- **Classes:**
  - `ImageGenerateRequest`
  - `ImageGenerateResponse`
  - `ImageModelInfo`
  - `ImageModelsResponse`
- **Top-level functions:**
  - `generate_image`, `get_image_models`

### server/app/api/v1/learning_planner.py
- **Top-level functions:**
  - `access`, `scoped`, `row`, `payload`, `validate_link`, `create_once`, `get_goal`, `create_goal`, `update_goal`, `tasks`, `create_task`, `update_task`, `delete_task`, `validate_task`, `timing`, `create_event`, `occurrence`, `update_event`, `delete_event`, `bounds`, `calendar_items`, `calendar`, `export_calendar`, `reminders`, `deliver_calendar_reminders`

### server/app/api/v1/memori.py
- **Classes:**
  - `FactCreate`
  - `FactContentUpdate`
  - `FactBulkDeleteRequest`
  - `FactResponse`
  - `PendingFactResponse`
  - `PendingFactApproval`
  - `TripleCreate`
  - `TripleResponse`
  - `RecallRequest`
  - `RecallResponse`
  - `ActivityBucketResponse`
  - `MemoryStatsResponse`
  - `PreferenceCreate`
  - `PreferenceResponse`
  - `AttributeCreate`
  - `AttributeResponse`
  - `HealthScoreResponse`
  - `UsageAnalyticsResponse`
- **Top-level functions:**
  - `_queue_memory_cache_invalidation`, `require_memori_access`, `list_pending_facts`, `approve_pending_fact`, `reject_pending_fact`, `recall_facts`, `list_facts`, `bulk_delete_facts`, `add_facts`, `add_triples`, `get_knowledge_graph`, `get_memory_stats`, `delete_fact`, `update_fact_content`, `cleanup_facts`, `add_preferences`, `get_preferences`, `update_preference`, `delete_preference`, `add_attributes`, `get_attributes`, `update_attribute`, `delete_attribute`, `get_health_score`, `get_usage_analytics`, `get_top_facts`, `update_fact_importance`, `pin_fact`

### server/app/api/v1/models.py
- **Classes:**
  - `ModelInfo`
  - `ModelsListResponse`
- **Top-level functions:**
  - `_recent_retired_model_failure`, `_cloudcode_catalog_for_accounts`, `_has_provider_key`, `_provider_model_probe`, `_provider_model_ids`, `_model_info`, `list_all_models`, `list_available_models`, `list_models_by_provider`, `list_models_by_type`

### server/app/api/v1/notebook_assistant.py
- **Classes:**
  - `_NotebookStream` (methods: __init__, __call__)
- **Top-level functions:**
  - `_session_id`, `_sse`, `_service`, `_workspace`, `threads`, `create_thread`, `proposals`, `suggest`, `resolve`, `history`, `reset`, `send`

### server/app/api/v1/notifications.py
- **Top-level functions:**
  - `sync_inbox`, `review_reminder`, `get_inbox`, `create_notification`, `mark_read`, `mark_all_read`

### server/app/api/v1/oauth.py
- **Classes:**
  - `OAuthCallbackResponse`
- **Top-level functions:**
  - `google_login`, `google_callback`, `list_accounts`

### server/app/api/v1/preferences.py
- **Top-level functions:**
  - `read_preferences`, `get_preferences`, `update_preferences`

### server/app/api/v1/providers.py
- **Classes:**
  - `AccountDetailResponse`
  - `ProviderStatsResponse`
  - `CloudCodeAccountResponse`
- **Top-level functions:**
  - `get_provider_statistics`, `list_provider_accounts`, `enable_account`, `disable_account`, `list_cloudcode_accounts`, `get_cloudcode_statistics`, `get_cloudcode_available_models`

### server/app/api/v1/rag.py
- **Top-level functions:**
  - `ingest_document`, `query_rag`, `get_rag_status`

### server/app/api/v1/search.py
- **Classes:**
  - `ChunkIndex`
  - `SearchQueryParams` (methods: validate_query, validate_limit)
  - `TimelineItemSchema`
  - `ChunkDetail`
  - `GetDetailsRequest`
- **Top-level functions:**
  - `search_index`, `get_timeline`, `get_details`

### server/app/api/v1/study.py
- **Top-level functions:**
  - `_artifact_export_extension`, `_artifact_export_status`, `_raise_provider_http_error`, `_ensure_workspace_access`, `_quiz_response`, `_response_flashcards`, `_deck_response`, `_artifact_response`, `create_transformation_run`, `list_transformation_runs`, `get_transformation_run`, `cancel_transformation_run`, `retry_transformation_run`, `delete_transformation_run`, `list_quizzes`, `create_quiz`, `ai_edit_study_text`, `get_learner_profile`, `list_artifacts`, `list_artifact_summaries`, `generate_artifact`, `create_artifact`, `get_artifact`, `bulk_delete_study_results`, `delete_artifact`, `_delete_artifact_with_visuals`, `generated_files`, `create_document_file`, `download_artifact`, `prepare_artifact_export`, `get_artifact_export_status`, `_generate_and_persist_artifact_visual`, `generate_artifact_visual`, `get_artifact_visual`, `generate_artifact_shot`, `get_artifact_shot`, `update_artifact_progress`, `save_output_to_notebook`, `get_quiz`, `record_quiz_attempt`, `delete_quiz`, `list_flashcards`, `create_flashcards`, `get_flashcards`, `update_flashcard_status`, `reset_flashcards`, `delete_flashcards`

### server/app/api/v1/tools.py
- **Classes:**
  - `DocumentCountResponse`
  - `DocumentListItem`
  - `DocumentListResponse`
  - `DocumentStatsResponse`
  - `StorageUsageResponse`
  - `ChatStatsResponse`
  - `MostCitedDocument`
  - `MostCitedResponse`
- **Top-level functions:**
  - `require_tool_workspace`, `count_documents`, `list_documents`, `get_document_stats`, `search_documents_by_name`, `get_recent_uploads`, `get_largest_documents`, `get_documents_by_type`, `search_by_date_range`, `get_chat_statistics`, `get_most_cited_documents`, `get_storage_usage`

### server/app/api/v1/voice.py
- **Classes:**
  - `TranscriptionResponse`
- **Top-level functions:**
  - `_get_model`, `transcribe_audio`, `voice_status`

### server/app/api/v1/web_research.py
- **Classes:**
  - `ResearchConsent` (methods: bounded_queries, explicit_boolean_consent, bounded_domains, paired_agent)
- **Top-level functions:**
  - `capabilities`, `research`, `revoke`

### server/app/api/v1/workspaces.py
- **Top-level functions:**
  - `create_workspace`, `list_workspaces`, `get_workspace`, `get_workspace_overview`, `update_workspace`, `delete_workspace`, `leave_workspace`, `add_member`, `remove_member`, `update_member_role`, `list_members`, `create_presigned_upload_url`, `upload_document_to_workspace`, `list_workspace_documents`

### server/app/core/__init__.py
- No top-level classes or functions.

### server/app/core/config.py
- **Classes:**
  - `Settings`

### server/app/core/email.py
- **Classes:**
  - `EmailService` (methods: __init__, _create_connection, send_email, send_otp_email)

### server/app/core/engines/__init__.py
- No top-level classes or functions.

### server/app/core/engines/ocr.py
- **Classes:**
  - `DocumentEngine` (methods: __init__, process_document, _process_with_docling, _extract_pages_from_docling, _extract_layout_from_docling, _extract_bbox, _build_lines_from_text, _decode_text_bytes, _extract_rtf_text, _extract_odt_text, _extract_text_like_file, _process_text_file, _extract_picture_info, _detect_document_type)

### server/app/core/engines/paddleocr_engine.py
- **Classes:**
  - `PaddleOCREngine` (methods: __init__, _ensure_initialized, process_document, _predict_scanned_pdf, _predict_structure, ocr_image, _predict_ocr, _predict_tesseract, _languages_for_hint, _looks_vietnamese, _detected_language, _tesseract_vertical_coverage, _merge_ocr_tail, _parse_tesseract_tsv, _predict_paddleocr, process_crops)
- **Top-level functions:**
  - `should_use_paddleocr`

### server/app/core/engines/pdf_routing.py
- **Top-level functions:**
  - `detect_pdf_content_type`

### server/app/core/engines/surya_engine.py
- **Classes:**
  - `SuryaEngine` (methods: __init__, _ensure_initialized, process_document, _assemble_output, _find_lines_in_region, _build_layout_pages, _calc_avg_confidence, _bbox_overlap, process_crops)
- **Top-level functions:**
  - `should_use_surya`

### server/app/core/jobs.py
- **Classes:**
  - `JobStatus`
  - `JobStep`
  - `Job` (methods: __init__, update, to_dict)
  - `JobStore` (methods: __init__, create_job, get_job, update_job, delete_job, cleanup_old_jobs, cleanup_all, start_cleanup_task, stop_cleanup_task, _cleanup_loop)

### server/app/core/processors/__init__.py
- No top-level classes or functions.

### server/app/core/processors/vietnamese.py
- **Classes:**
  - `VietnameseProcessor` (methods: __init__, has_vietnamese_chars, is_vietnamese_text, restore_tones_basic, normalize_vietnamese, tokenize, process_vietnamese_text)

### server/app/core/security.py
- **Classes:**
  - `TokenPayload`
  - `TokenPair`
- **Top-level functions:**
  - `_prepare_password`, `hash_password`, `verify_password`, `create_access_token`, `create_refresh_token`, `verify_access_token`, `verify_refresh_token_hash`, `generate_otp`, `hash_otp`, `verify_otp_hash`, `create_token_pair`

### server/app/db/__init__.py
- No top-level classes or functions.

### server/app/db/execution_models.py
- **Classes:**
  - `AIExecutionSpan`
  - `AIExecutionInstance`
  - `AIExecutionAlert`
  - `AIExecutionMaintenance`

### server/app/db/models.py
- **Classes:**
  - `Base`
  - `User`
  - `UserPreference`
  - `RefreshToken`
  - `Notification`
  - `Workspace`
  - `WorkspaceUser`
  - `DocumentCategory`
  - `Document`
  - `DocumentVersion`
  - `Chunk`
  - `GraphChunkMapping`
  - `WorkspaceGraphPublication`
  - `MultimodalAsset`
  - `MultimodalAssetEmbedding`
  - `DocumentIndexCapability`
  - `Job`
  - `Conversation`
  - `Message`
  - `Citation`
  - `AgentDefinition`
  - `AgentConfigRevision`
  - `ConversationAgentMembership`
  - `AgentSkill`
  - `ConversationAgentGroup`
  - `AgentMemoryEntry`
  - `AgentMemoryAudit`
  - `AgentMemoryEmbedding`
  - `AgentRun`
  - `AgentStep`
  - `AgentToolCall`
  - `AgentEvidence`
  - `AgentDecision`
  - `HumanApproval`
  - `WorkflowOutbox`
  - `LearningConcept`
  - `LearnerMastery`
  - `LearningObservation`
  - `LearningGoal`
  - `LearningTask`
  - `LearningCalendarEvent`
  - `StudyRecommendation`
  - `StudyQuizSet`
  - `StudyFlashcardDeck`
  - `StudyArtifact`
  - `AIUsage`
  - `UserRole`
  - `WorkspaceRole`
  - `DocumentStatus`
  - `JobType`
  - `JobStatus`
  - `AnswerPolicy`
  - `MessageRole`
  - `EmbeddingModel`
  - `ChunkEmbedding`
  - `EmbeddingProvider`
  - `ExtractionTemplate`
  - `ExtractionResult`
  - `ConversationSummary`
  - `Summary`
  - `FunctionCallLog`
  - `FunctionCallStatus`
  - `MemoriEntity`
  - `MemoriEntityFact`
  - `MemoriPendingFact`
  - `MemoriEntityPreference`
  - `MemoriEntityAttribute`
  - `MemoriKnowledgeGraph`
  - `MemoriFactGraphLink`
  - `MemoriProcess`
  - `MemoriProcessAttribute`
  - `MemoriSession`
  - `MemoriConversation`
  - `MemoriConversationMessage`
  - `PatternFeedback`
  - `PatternMetricsAggregate`
  - `RoutingAdjustmentRecord`
  - `MetaPatternUsage`

### server/app/db/notebook_assistant_models.py
- **Classes:**
  - `NotebookAssistantThread`
  - `NotebookAssistantTurn`
  - `NotebookEditProposal`
- **Purpose:** additive Notebook assistant threads/turns separate from Conversation/Message, with owner/workspace/page uniqueness, bounded completed text and retained reset idempotency tombstones.

### server/app/db/repos/__init__.py
- No top-level classes or functions.

### server/app/db/repos/base.py
- **Classes:**
  - `BaseRepository` (methods: __init__, create, get, get_by, get_all, update, delete, count, exists)

### server/app/db/session.py
- **Top-level functions:**
  - `get_db`

### server/app/db/team_task_models.py
- **Classes:**
  - `AgentTeamTask`
  - `AgentTeamTaskAttempt`

### server/app/main.py
- **Top-level functions:**
  - `lifespan`, `health_check`

### server/app/middleware/__init__.py
- No top-level classes or functions.

### server/app/middleware/error_handler.py
- **Classes:**
  - `APIError` (methods: __init__)
  - `NotFoundError` (methods: __init__)
  - `ValidationError` (methods: __init__)
  - `AuthenticationError` (methods: __init__)
  - `AuthorizationError` (methods: __init__)
  - `RateLimitError` (methods: __init__)
  - `ServiceUnavailableError` (methods: __init__)
- **Top-level functions:**
  - `create_error_response`, `setup_error_handlers`

### server/app/middleware/logging.py
- **Classes:**
  - `JsonLogFormatter` (methods: format)
  - `RequestLoggingMiddleware` (methods: dispatch)
  - `CorrelationIDFilter` (methods: filter)
- **Top-level functions:**
  - `get_correlation_id`, `safe_request_correlation_id`, `setup_logging`

### server/app/middleware/rate_limit.py
- **Classes:**
  - `RateLimitConfig` (methods: get_limit)
  - `RateLimiter` (methods: __init__, get_redis, close, _get_key, is_allowed, get_usage, reset)
  - `RateLimitMiddleware` (methods: __init__, _default_get_identifier, dispatch)
- **Top-level functions:**
  - `get_rate_limiter`, `check_rate_limit`

### server/app/models/__init__.py
- No top-level classes or functions.

### server/app/models/enums.py
- **Classes:**
  - `ProviderName`
  - `ProviderConfig`
  - `ProviderStatus`
  - `EnhancementResult`
  - `TestResult`

### server/app/models/schemas.py
- **Classes:**
  - `PreprocessSettings`
  - `ExtractSettings`
  - `OcrSettings`
  - `OCRRequest`
  - `BoundingBox`
  - `LayoutWord`
  - `LayoutLine`
  - `LayoutBlock`
  - `LayoutPage`
  - `Layout`
  - `Page`
  - `Structured`
  - `Timings`
  - `Meta`
  - `OcrResult`
  - `JobResponse`
  - `AsyncJobResponse`
  - `PdfOptions`
  - `ConvertRequest`
  - `RagIngestRequest`
  - `RagQueryRequest`
  - `RagQueryResponse`
  - `HealthResponse`

### server/app/queue/__init__.py
- No top-level classes or functions.

### server/app/queue/celery_app.py
- **Top-level functions:**
  - `start_execution_exporter`, `stop_execution_exporter`

### server/app/queue/tasks/__init__.py
- **Top-level functions:**
  - `__getattr__`, `__dir__`

### server/app/queue/tasks/agentic.py
- **Top-level functions:**
  - `_session_factory`, `resume_agent_run`, `_resume_agent_run`, `resume_independent_wait`, `_resume_independent_wait`, `_fail_exhausted_run`
- **Runtime contract:** restores stale P3 runs under authenticated user provider scope from result checkpoints or idempotent phase replay.

### server/app/queue/tasks/enrichment.py
- **Top-level functions:**
  - `_successful_enrichment_document_state`, `_acquire_enrichment_lock`, `_release_enrichment_lock`, `_get_sync_session`, `_acquire_graph_publish_lock`, `_release_graph_publish_lock`, `_get_worker_event_loop`, `_materialize_image_assets`, `_process_enrichment_impl`, `process_enrichment`, `delete_document_graph`

### server/app/queue/tasks/index.py
- **Top-level functions:**
  - `_index_lock_key`, `_document_version_for_update_stmt`, `_make_sync_session`, `process_index`

### server/app/queue/tasks/memori_tasks.py
- **Top-level functions:**
  - `_async_database_url`, `_run_with_isolated_session`, `create_rolling_summary_task`, `auto_title_conversation_task`, `queue_memori_fact_enrichment`, `_invalidate_user_memory_caches`, `invalidate_memori_cache_task`, `_invalidate_memori_cache_async`, `enrich_memori_facts_task`, `_enrich_memori_facts_async`, `extract_memori_facts_task`, `_extract_memori_async`, `_determine_preference_category`, `_determine_attribute_category`

### server/app/queue/tasks/normalize.py
- **Top-level functions:**
  - `_detect_language`, `_page_idx`, `_page_idx_from`, `_block_type`, `_block_content`, `_normalize_bbox`, `_base_block`, `_split_markdown_sections`, `_remove_represented_content`, `_reconcile_page_blocks`, `_blocks_from_pages`, `_append_structured_assets`, `_add_section_paths`, `_stable_block_id`, `_render_markdown`, `normalize_parser_output`, `ensure_standalone_image_asset`, `quality_check`

### server/app/queue/tasks/ocr.py
- **Classes:**
  - `NonRetryableOCRTaskError`
- **Top-level functions:**
  - `_ocr_lock_key`, `_resolve_parse_method`, `_safe_enhanced_text`, `_get_sync_session`, `_load_pdf_page_images`, `_load_pdf_page_image_map`, `_pdf_embedded_image_regions`, `_bbox_measurements`, `_bbox_iou`, `_merge_pdf_image_regions`, `_picture_image`, `_persist_scanned_pdf_page_assets`, `_decode_text_bytes`, `_extract_rtf_text`, `_extract_html_text`, `_extract_odt_text`, `_extract_direct_text`, `_parse_csv_document`, `_extract_office_media_ocr`, `_extract_image_text_tesseract`, `_get_whisper_model`, `_format_media_time`, `_normalize_asr_text`, `_is_probably_asr_hallucination`, `_clean_asr_transcript`, `_format_groq_transcript`, `_prepare_media_for_transcription`, `_extract_video_subtitles`, `_extract_video_frame_text`, `_transcribe_media_file_with_groq`, `_transcribe_media_file`, `_extract_mixed_pdf_page_ocr`, `process_ocr`, `_process_ocr_impl`

### server/app/queue/tasks/study.py
- **Top-level functions:**
  - `_task_session_factory`, `process_study_transformation`, `_process_study_transformation`, `_export_lock_key`, `render_study_artifact_export`, `_render_study_artifact_export`

### server/app/schemas/__init__.py
- No top-level classes or functions.

### server/app/schemas/admin.py
- **Classes:**
  - `AdminUserResponse`
  - `AdminUserListResponse`
  - `AdminCreateUserRequest` (methods: normalize_role)
  - `AdminUpdateUserRequest`
  - `AdminUpdateRoleRequest` (methods: normalize_role)
  - `AdminResetPasswordRequest`
  - `AdminWorkspaceResponse`
  - `AdminWorkspaceListResponse`
  - `AdminCreateWorkspaceRequest` (methods: normalize_name)
  - `AdminUpdateWorkspaceRequest` (methods: normalize_name)
  - `AdminUpdateWorkspaceMembershipRequest` (methods: normalize_role)
  - `AdminTransferWorkspaceOwnerRequest`

### server/app/schemas/agentic.py
- **Classes:**
  - `AgentRunResponse`
  - `AgentRunControlResponse`
  - `AgentStepResponse`
  - `AgentEventResponse`
  - `AgentEventListResponse`
  - `AgentDecisionResponse`
  - `HumanApprovalResponse`
  - `ResolveApprovalRequest`
  - `StudyRecommendationResponse`

### server/app/schemas/agents.py
- **Classes:**
  - `StrictAgentModel`
  - `AgentConfig` (methods: registered_tools_only)
  - `AgentAppearance` (methods: raster_avatar)
  - `AgentWrite`
  - `AgentCreate`
  - `AgentUpdate`
  - `AgentClone`
  - `AgentChatStart`
  - `AgentResponse`
  - `AgentListResponse`
  - `AgentRevisionResponse`
  - `AgentRevisionListResponse`
  - `AgentMemberCreate`
  - `AgentMemberUpdate`
  - `AgentMemberResponse`
  - `AgentMemberListResponse`
  - `GroupWhiteboardEntry` (methods: validate_source)
  - `AgentMemoryCreate`
  - `AgentMemoryResolve`
  - `AgentMemoryUpdate`
  - `AgentMemoryRestore`
  - `AgentMemoryUndoMerge`
  - `AgentMemoryMergeSource`
  - `AgentMemoryMerge` (methods: distinct_sources)
  - `GroupWhiteboardPin` (methods: validate_source)
  - `AgentGroupConfig` (methods: valid_group)
  - `AgentGroupUpdate`
  - `AgentGroupCreate` (methods: distinct_members)
  - `SkillCreate` (methods: markdown_package)
  - `SkillUpdate`

### server/app/schemas/analytics.py
- **Classes:**
  - `UsagePeriod`
  - `UsageTotals`
  - `UsageSummaryResponse`
  - `ProviderUsage`
  - `ModelUsage`
  - `DailyUsage`
  - `UsageByProviderResponse`
  - `UsageByModelResponse`
  - `DailyUsageResponse`
  - `DocumentStats`
  - `JobStats`
  - `ConversationStats`
  - `MessageStats`
  - `Usage24h`
  - `DashboardStatsResponse`
  - `ActivityItem`
  - `RecentActivityResponse`
  - `CostBreakdownResponse`

### server/app/schemas/auth.py
- **Classes:**
  - `EmailRequest` (methods: canonical_email)
  - `RegisterRequest`
  - `LoginRequest`
  - `RefreshRequest`
  - `OTPRequestRequest`
  - `OTPVerifyRequest`
  - `ForgotPasswordRequest`
  - `ChangePasswordRequest`
  - `UserResponse`
  - `RecentAccountActivityItem`
  - `RecentAccountActivityResponse`
  - `AuthTokenResponse`
  - `OAuthExchangeRequest`
  - `RegisterResponse`
  - `OTPResponse`
  - `OTPVerifyResponse`

### server/app/schemas/chat.py
- **Classes:**
  - `ConversationCreate`
  - `ConversationUpdate`
  - `ConversationResponse`
  - `ConversationNoteUpdate`
  - `ConversationBulkDeleteRequest`
  - `BulkDeleteResponse`
  - `ConversationListResponse`
  - `CitationResponse`
  - `MessageCreate` (methods: validate_request)
  - `MessageResponse` (methods: project_public_run)
  - `MessageListResponse`
  - `SendMessageResponse`
  - `ChatStreamRequest` (methods: validate_request)
  - `ConversationStatsResponse`
- **Top-level functions:**
  - `_validate_agent_dispatch`, `_validate_chat_image`

### server/app/schemas/common.py
- **Classes:**
  - `ErrorResponse`
  - `SuccessResponse`

### server/app/schemas/document.py
- **Classes:**
  - `UploadFromUrlRequest`
  - `DocumentTitleUpdate` (methods: validate_title)
  - `PresignedUploadRequest`
  - `DocumentFilters`
  - `PresignedUploadResponse`
  - `IndexCapabilityResponse`
  - `DocumentVersionResponse`
  - `ChunkResponse`
  - `DocumentResponse`
  - `DocumentDetailResponse`
  - `DocumentListResponse`

### server/app/schemas/document_files.py
- **Classes:**
  - `DocumentExportRequest` (methods: scope_pair)

### server/app/schemas/job.py
- **Classes:**
  - `JobResponse`
  - `JobListResponse`
  - `JobCancelRequest`

### server/app/schemas/learning_planner.py
- **Classes:**
  - `GoalWrite` (methods: aware_target)
  - `GoalCreate`
  - `GoalUpdate` (methods: aware_revision)
  - `TaskWrite` (methods: link_pair)
  - `TaskCreate`
  - `TaskUpdate`
  - `EventWrite` (methods: valid_reminders, validate_timing)
  - `EventCreate`
  - `EventUpdate`

### server/app/schemas/notebook_assistant.py
- **Classes:**
  - `NotebookAssistantSend` (methods: validate_image, distinct_documents, nonempty_question, clean_model)
  - `NotebookAssistantMessage`
  - `NotebookAssistantHistory`
  - `NotebookThreadCreate`
  - `NotebookProposalCreate` (methods: anchor_order)
  - `NotebookProposalResolve`
- **Top-level functions:**
  - `validate_page_key`

### server/app/schemas/notifications.py
- **Classes:**
  - `NotificationCreateRequest`
  - `NotificationResponse`
  - `NotificationListResponse`

### server/app/schemas/preferences.py
- **Classes:**
  - `DisplayPreferences`
  - `ReminderPreferences` (methods: valid_zone)
  - `PersonalPreferences`
  - `PreferenceUpdate`
  - `PreferenceResponse`

### server/app/schemas/run_contract.py
- **Classes:**
  - `PublicRunContract`
- **Top-level functions:**
  - `public_error_code`, `make_run_contract`, `message_run_contract`, `stored_run_contract`

### server/app/schemas/study.py
- **Classes:**
  - `QuizQuestion`
  - `FlashcardItem`
  - `StudySourceChunk`
  - `CreateQuizRequest`
  - `CreateFlashcardDeckRequest`
  - `StudyAIEditRequest`
  - `StudyAIEditResponse`
  - `CreateStudyArtifactRequest`
  - `GenerateStudyArtifactRequest`
  - `CreateStudyTransformationRunRequest`
  - `StudyTransformationRunResponse`
  - `StudyTransformationRunListResponse`
  - `SaveStudyOutputToNotebookRequest`
  - `SaveStudyOutputToNotebookResponse`
  - `QuizAttemptRequest` (methods: validate_score)
  - `StudyArtifactProgressRequest`
  - `GenerateStudyArtifactVisualRequest`
  - `StudyArtifactVisualResponse`
  - `FlashcardStatusRequest`
  - `StudyQuizSetResponse`
  - `StudyQuizListResponse`
  - `StudyFlashcardDeckResponse`
  - `StudyFlashcardListResponse`
  - `StudyArtifactResponse`
  - `StudyArtifactExportStatusResponse`
  - `StudyArtifactListResponse`
  - `StudyArtifactSummary`
  - `StudyArtifactSummaryListResponse`
  - `StudyResultBulkDeleteItem`
  - `StudyResultBulkDeleteRequest`
  - `StudyResultBulkDeleteResponse`

### server/app/schemas/workspace.py
- **Classes:**
  - `CreateWorkspaceRequest` (methods: normalize_name)
  - `UpdateWorkspaceRequest` (methods: normalize_name)
  - `AddMemberRequest` (methods: normalize_email)
  - `UpdateMemberRoleRequest`
  - `MemberResponse`
  - `WorkspaceResponse`
  - `WorkspaceDetailResponse`
  - `WorkspaceListResponse`
  - `WorkspaceOverviewResponse`

### server/app/services/__init__.py
- **Top-level functions:**
  - `__getattr__`, `__dir__`

### server/app/services/agentic/__init__.py
- No top-level classes or functions.

### server/app/services/agentic/actor_approval.py
- **Top-level functions:**
  - `action_hash`, `prepare`, `validate_sources`, `public_action`, `resume_action`

### server/app/services/agentic/actor_execution.py
- **Classes:**
  - `ActorDeliveryError`
  - `ActorCapacityError`
  - `StrictAction`
  - `ToolAction`
  - `RequestApprovalAction`
  - `PeerAction`
  - `TeamAssignment`
  - `TeamAction`
  - `TeamMessageAction`
  - `QueuedAssignment`
  - `CreateTasksAction`
  - `WaitTasksAction`
  - `ReadSkillAction`
  - `FinishAction`
  - `AgentActor` (methods: __init__, checkpoint, public_metrics, load_history, evidence_view, messages, bound_skills, read_skill, generate, use_tool, repair_sources, run)
  - `IndependentAgentExecution` (methods: __init__, sequence, sequence, peer_calls, peer_calls, repair_calls, repair_calls, mailbox, send_team_message, assign_tasks, publication_reserve, can_delegate, activity, documents, provenance, message, task_update, add_evidence, deliver, initial_actor, drive, prepare_budget_handoff, context_usage, stream)
- **Top-level functions:**
  - `journal_operation`, `parse_action`

### server/app/services/agentic/actor_wait.py
- **Classes:**
  - `ActorReplyRequest` (methods: text)
  - `ActorApprovalRequest`
- **Top-level functions:**
  - `now`, `digest`, `capture`, `current`, `public_wait`, `arm`, `owned_root`, `inspect_wait`, `safe_reply`, `submit_reply`, `submit_decision`, `_submit_response`, `dispatch_reply`, `claim`, `restore`, `mark_answered`, `close_wait`, `_sync_question`, `retire_superseded_wait`, `reconcile_waits`

### server/app/services/agentic/adapters/__init__.py
- No top-level classes or functions.

### server/app/services/agentic/adapters/actor_files.py
- **Top-level functions:**
  - `register_actor_file_tools`, `list_actor_files`

### server/app/services/agentic/adapters/actor_image_generation.py
- **Top-level functions:**
  - `image_receipt`, `image_query`, `raster_url`, `register_actor_image_tool`

### server/app/services/agentic/adapters/actor_memory.py
- **Top-level functions:**
  - `register_actor_memory_tools`

### server/app/services/agentic/adapters/actor_study.py
- **Top-level functions:**
  - `prepared_acknowledgement`, `register_actor_study_tool`, `stage_study_jobs`

### server/app/services/agentic/adapters/actor_vision.py
- **Top-level functions:**
  - `attachment_hash`, `is_attachment_evidence`, `validate_attachment_evidence`, `register_actor_vision_tool`

### server/app/services/agentic/adapters/actor_workspace.py
- **Top-level functions:**
  - `digest_state`, `remember_reads`, `source_query`, `source_receipt`, `chunk_receipt`, `file_receipt`, `file_query`, `file_metadata`, `validate_workspace_reads`, `register_actor_workspace_tools`

### server/app/services/agentic/adapters/learner_tools.py
- **Top-level functions:**
  - `register_learner_tools`

### server/app/services/agentic/adapters/personal_memori.py
- **Top-level functions:**
  - `fact_digest`, `scoped_facts`, `validate_personal_memori_reads`, `register_personal_memori_tool`

### server/app/services/agentic/adapters/retrieval_tools.py
- **Top-level functions:**
  - `structured_source_prefix`, `_uuid`, `_milliseconds`, `_first_value`, `_section_label`, `_columns`, `_source_type`, `_calibrated_retrieval_score`, `_result_to_evidence`, `register_retrieval_tools`

### server/app/services/agentic/adapters/web_research.py
- **Top-level functions:**
  - `register_web_research_tool`

### server/app/services/agentic/agent_registry.py
- **Classes:**
  - `AgentCapability`
  - `AgentCapabilityRegistry` (methods: __init__, register, get, list)
- **Top-level functions:**
  - `build_product_agent_registry`
- **Purpose:** versioned capability registry used by the P3 Supervisor before execution.

### server/app/services/agentic/approval_policy.py
- **Top-level functions:**
  - `_evidence`, `_payload_hash`, `bind_study_approval`, `verify_study_approval`, `public_approval`

### server/app/services/agentic/avatar.py
- **Top-level functions:**
  - `normalize_avatar`

### server/app/services/agentic/budget.py
- **Classes:**
  - `BudgetExceeded` (methods: __init__)
  - `BudgetUsage`
  - `BudgetTracker` (methods: __init__, check_deadline, remaining_seconds, consume_step, consume_replan, consume_tool_call, consume_tokens, reconcile_generation_tokens, remaining_output_tokens, consume_cost, ensure_cost_capacity)
- **Top-level functions:**
  - `estimate_generation_cost`

### server/app/services/agentic/chat_context.py
- **Top-level functions:**
  - `blocked_history`, `before_message`, `history_anchor`, `public_chat_context`, `public_work_context`, `team_reply_context`

### server/app/services/agentic/citation_markers.py
- **Top-level functions:**
  - `_protect_inline`, `_prose_markers`, `_rewrite`, `_expanded_marker_indices`, `citation_indices`, `remap_citation_markers`, `strip_citation_markers`

### server/app/services/agentic/contracts.py
- **Classes:**
  - `ExecutionMode`
  - `WorkflowVariant`
  - `VerificationStatus`
  - `VerificationAction`
  - `ClaimKind`
  - `LearningActionType`
  - `EvidenceLocator`
  - `Evidence`
  - `EvidenceBundle`
  - `LearningSignal`
  - `LearnerConceptState`
  - `LearnerGoalState`
  - `LearnerChatRequest`
  - `LearnerRecentActivity`
  - `LearnerContext`
  - `LearnerQuizTrend`
  - `LearnerSuggestedStep`
  - `LearnerProfile`
  - `LearningActionCandidate`
  - `LearningDecision`
  - `Claim`
  - `ClaimVerification`
  - `VerificationResult` (methods: validate_action_payload)
  - `AgentAction`
  - `ToolResult`
  - `AgentStepPlan`
  - `TypedExecutionPlan`
  - `RunBudget`
  - `AgentExecutionSnapshot` (methods: public_identity)
  - `GroupExecutionSnapshot`
  - `WorkspaceReadReceipt`
  - `ExecutionContext` (methods: validate_source_constraint)
  - `RunProvenance`
  - `AgentEventEnvelope`
  - `BudgetContinuation`
  - `WorkflowResult`

### server/app/services/agentic/definitions.py
- **Classes:**
  - `AgentDefinitionRepository` (methods: __init__, access, agent, dispatch_snapshot, conversation, check_revision, append_revision, validate_configuration, list, start_chat, chat_history, create, save, clone, remove, revisions, members, add_member, save_member)
- **Top-level functions:**
  - `model_catalog`, `catalog`, `snapshot`, `agent_payload`, `member_payload`

### server/app/services/agentic/dispatch.py
- **Top-level functions:**
  - `ensure_dispatch_valid`, `validate_memory_reads`

### server/app/services/agentic/finalizer.py
- **Classes:**
  - `FinalizedAgentResponse`
  - `AgenticResultFinalizer` (methods: __init__, _source_only_claim_contract_ok, _canonical_publication, _event_summaries, finalize)
- **Runtime contract:** atomically and idempotently commits the assistant message, citations, deferred learning rows, terminal AgentRun and terminal outbox event.

### server/app/services/agentic/group_context.py
- **Top-level functions:**
  - `assemble_group_context`

### server/app/services/agentic/group_execution.py
- **Classes:**
  - `Delegation`
  - `CoordinatorChoice`
  - `PeerReply`
  - `FinalReview`
  - `GroupExecution` (methods: __init__, _payload, _call, _message, _structured_call, _target, _documents, _retrieve, _reader, _read_step, _research, stream)
- **Top-level functions:**
  - `parse_json`

### server/app/services/agentic/group_whiteboard.py
- **Top-level functions:**
  - `public_answer`, `source_answer`, `make_entry`, `validate_entries`

### server/app/services/agentic/groups.py
- **Classes:**
  - `AgentGroupRepository` (methods: validate_member_instructions, directory, create_group, group, read, save_group, pin_answer, unpin_answer, _members, execution_snapshot)
- **Top-level functions:**
  - `validate_documents`

### server/app/services/agentic/lifecycle.py
- **Top-level functions:**
  - `check_run_active`, `stop_independent_run`
- **Runtime contract:** refreshed root cancellation fence; atomic root/child/outbox Stop rechecks authenticated owner, membership and non-deleted owned room under locks retained through ACK. No durable wait/resume claim.

### server/app/services/agentic/memory_context.py
- **Top-level functions:**
  - `select_memory_context`, `preview_memory_context`, `recall_actor_memory`

### server/app/services/agentic/memory_index.py
- **Top-level functions:**
  - `entities`, `valid_vector`, `recall_candidates`
- **Runtime contract:** scope/revision/hash/model-bound private pgvector recall using only already-warm local embeddings; bounded entity co-occurrence links are context hints, never factual evidence or cross-scope personal graph access.

### server/app/services/agentic/memory_lineage.py
- **Top-level functions:**
  - `memory_source_valid`

### server/app/services/agentic/memory_proposals.py
- **Top-level functions:**
  - `durable_memory_request`, `stage_memory_proposal`

### server/app/services/agentic/memory_repository.py
- **Classes:**
  - `AgentMemoryRepository` (methods: __init__, access, query, list, _lock, _audit, _remember_current, _invalidate, _erase_superseded, create, resolve, update, history, restore, merge, undo_merge)
- **Top-level functions:**
  - `payload`
- **Runtime contract:** owner-only reviewed memory lifecycle with CAS revision snapshots/restore, explicit merge/undo, source/expiry checks and erasure of hidden merged originals, snapshots and vectors; audit metadata remains immutable.

### server/app/services/agentic/outbox_dispatcher.py
- **Classes:**
  - `WorkflowOutboxDispatcher` (methods: dispatch_once)

### server/app/services/agentic/persistence.py
- **Classes:**
  - `StateConflict`
  - `LeaseConflict`
  - `AgentRunRepository` (methods: __init__, _locked_run, _event_by_idempotency_key, _new_event, create_run, start_step, merge_checkpoint, claim_recovery_run, resume_run, heartbeat_recovery_lease, release_recovery_lease, fail_queued_recovery, latest_step, complete_step, record_tool_call, persist_evidence, record_verification, record_learning_decision, record_replan, record_approval_resolution, complete_run, _close_team_execution, _close_running_steps, fail_run, reconcile_stale_runs, terminal_event, cancel_run, checkpoint, acquire_step_lease, heartbeat_step_lease)
- **Top-level functions:**
  - `_now`, `_terminal_team_tasks`
- **Runtime contract:** persists owner-scoped runs, versioned step attempts, evidence, decisions and outbox events; stale fixed P3 supports bounded recovery, while independent/actor runs fail visibly without DAG replay. Terminal checkpoints and fail/cancel preserve terminal state/events.

### server/app/services/agentic/plan_validator.py
- **Classes:**
  - `PlanValidationError`
  - `ValidatedPlan`
  - `DagScheduler` (methods: __init__, claim_ready, complete, completed)
  - `PlanValidator` (methods: __init__, validate, _topological_levels)
- **Purpose:** validates P3 typed DAG dependencies, cycles, capabilities and budget fit before any step runs.

### server/app/services/agentic/prompts.py
- No top-level classes or functions.

### server/app/services/agentic/request_router.py
- **Classes:**
  - `RouteDecision`
  - `ComplexityRouter` (methods: route)

### server/app/services/agentic/response_preferences.py
- **Top-level functions:**
  - `response_preferences_prompt`

### server/app/services/agentic/skill_repository.py
- **Classes:**
  - `SkillRepository` (methods: list_skills, get_skill, write_skill, remove_skill)
- **Top-level functions:**
  - `summary`

### server/app/services/agentic/skills.py
- **Classes:**
  - `UniqueKeysLoader` (methods: construct_mapping)
- **Top-level functions:**
  - `parse_skill`, `validate_skill_ids`, `resolve_skills`, `skill_instructions`, `skill_manifest`, `check_skill_snapshot`

### server/app/services/agentic/team_budget.py
- **Classes:**
  - `TeamCapacityError`
- **Top-level functions:**
  - `reserve_team_budget`, `settle_team_budget`

### server/app/services/agentic/team_collaboration.py
- **Top-level functions:**
  - `repeated_public_reply`

### server/app/services/agentic/team_scheduler.py
- **Classes:**
  - `TeamTask`
  - `TeamScheduler` (methods: __init__, descriptor, snapshot, pending, enqueue, wake, notify_task, start_ready, restore_context, extend_input, execute, drive, next_results, close, pause_remaining)

### server/app/services/agentic/team_task_store.py
- **Classes:**
  - `TeamTaskConflict` (methods: __init__)
  - `TeamTaskRepository` (methods: __init__, scope, task, attempt, declare, claim, fence, activity, record_result, control, _finish, record_failure, close_root)
- **Top-level functions:**
  - `now`, `reason_code`, `enabled`, `validate_task_lease`, `task_snapshot`

### server/app/services/agentic/token_usage.py
- **Top-level functions:**
  - `_encoding`, `estimate_tokens`, `generation_usage`, `prepare_generation_usage`

### server/app/services/agentic/tool_registry.py
- **Classes:**
  - `ToolDefinition` (methods: versioned_name)
  - `ToolRegistry` (methods: __init__, register, definition, has_tool, idempotency_key, execute, _execute)

### server/app/services/agentic/workflow_engine.py
- **Classes:**
  - `AgenticWorkflowExecution` (methods: __init__, _turn_executor, _canonicalize_evidence, _remap_learning_decision, _analyze_attached_image, _contextual_question, _hash, _terminalize_run, _draft_system_prompt, _provenance, _evidence_context, _retrieved_visual_parts, _draft, _citation_indices, _deduplicate_adjacent_citation_markers, _substantive_segments, _normalized_tokens, _retain_primary_learning_evidence, _citation_contract_ok, _claim_citation_contract_ok, _clean_partial_item, _repair_verified_citations, _build_verified_partial_answer, _build_verified_table_partial, _verified_partial_contract_ok, _verified_answer_candidate, _verification_unavailable, _revision_preserves_structure, _answer_structure_complete, _normalize_request_text, _request_shape_requirements, _answer_matches_question_shape, _answer_satisfies_request_shape, _mixed_verification_needs_revision, _refusal, _start, _complete_step, stream)
- **Top-level functions:**
  - `select_cited_evidence`
- **Runtime contract:** executes P0/P1/P2/P3 with hard step/tool/token/time/estimated-cost budgets, sentence-level claim citation gates, bounded re-plan, user-scoped conversation context and structured trace only.
- P3 validates a typed capability DAG, leases each step attempt, checkpoints the typed result and supports bounded worker recovery without storing provider credentials.
- Hybrid multi-Agent requests may convert an attached image into request-scoped typed Evidence through a bounded vision tool; raw image data is not persisted in workflow trace/provenance.

### server/app/services/agents/__init__.py
- No top-level classes or functions.

### server/app/services/agents/coordinator_agent.py
- **Classes:**
  - `CoordinatorAgent` (methods: _goal_strategy, create_plan, create_typed_plan, replan_for_retrieval, replan_for_revision)

### server/app/services/agents/critic_agent.py
- **Classes:**
  - `CriticVerificationAgent` (methods: __init__, _bounded_refusal, _confidence, _as_list, _extract_json, _evidence_text, _infer_claim_type, draft_claims, _parse_result, verify, _decision_issues)

### server/app/services/agents/evidence_agent.py
- **Classes:**
  - `MultimodalEvidenceAgent` (methods: __init__, _wants_source_table, _wants_visual_source, _focused_retrieval_query, _channels, _select_tool, _merge, collect)

### server/app/services/agents/learning_decision_agent.py
- **Classes:**
  - `LearningDecisionAgent` (methods: __init__, decide, _profile_evidence)

### server/app/services/analytics/__init__.py
- No top-level classes or functions.

### server/app/services/analytics/analytics_service.py
- **Classes:**
  - `AnalyticsService` (methods: __init__, get_usage_summary, get_usage_by_provider, get_usage_by_model, get_daily_usage, get_dashboard_stats, get_recent_activity, calculate_estimated_cost)

### server/app/services/analytics/job_service.py
- **Classes:**
  - `JobServiceError`
  - `JobNotFoundError`
  - `JobService` (methods: __init__, create, get, list, update_status, cancel, update_status_sync, get_sync, enqueue, get_queued_jobs)

### server/app/services/analytics/learning_pipeline_service.py
- **Classes:**
  - `AdjustmentStatus`
  - `RoutingAdjustment` (methods: to_dict)
  - `PatternAnalysis` (methods: to_dict)
  - `LearningPipeline` (methods: __init__, run_learning_cycle, _get_patterns_with_feedback, _analyze_pattern, _generate_adjustment, start_ab_test, is_in_test_group, evaluate_ab_test, promote_adjustment, reject_adjustment, get_pattern_priority, get_active_tests, get_adjustment)

### server/app/services/analytics/metrics_collector_service.py
- **Classes:**
  - `MetricType`
  - `ExecutionMetric`
  - `PatternMetrics` (methods: to_dict)
  - `AnomalyResult`
  - `MetricsCollector` (methods: __init__, record_execution, get_metrics, detect_anomaly, get_all_patterns, get_trend, _percentile)

### server/app/services/analytics/workspace_service.py
- **Classes:**
  - `WorkspaceServiceError`
  - `WorkspaceNotFoundError`
  - `PermissionDeniedError`
  - `MemberExistsError`
  - `MemberNotFoundError`
  - `WorkspaceService` (methods: __init__, create, get, list_for_user, get_overview, update, delete, add_member, remove_member, leave, update_member_role, get_members, _lock_for_mutation, _get_membership, _check_permission, check_permission)

### server/app/services/auth/__init__.py
- No top-level classes or functions.

### server/app/services/auth/account_activity_service.py
- **Classes:**
  - `AccountActivityService` (methods: __init__, list_recent)

### server/app/services/auth/admin_avatar_service.py
- **Classes:**
  - `AvatarValidationError`
  - `AdminAvatarService` (methods: __init__, object_key, detect_media_type, validate, upload, download, delete)

### server/app/services/auth/admin_workspace_service.py
- **Classes:**
  - `AdminWorkspaceError`
  - `AdminWorkspaceNotFoundError`
  - `AdminWorkspaceConflictError`
  - `AdminWorkspaceService` (methods: __init__, list_for_user, create_for_user, rename, delete, update_membership, remove_membership, transfer_owner, _get_user, _get_workspace, _get_membership)

### server/app/services/auth/api_key_service.py
- **Classes:**
  - `AccountStatus`
  - `ModelQuota` (methods: update_usage, is_low)
  - `KeyStatus` (methods: is_available, overall_quota_percentage, mark_error, mark_success)
  - `APIKeyManager` (methods: __init__, _load_keys, _parse_keys, _get_user_keys_for_request, get_key, get_best_key, mark_success, mark_error, get_stats, get_account_details)
- **Top-level functions:**
  - `get_key_manager`

### server/app/services/auth/auth_service.py
- **Classes:**
  - `AuthServiceError`
  - `UserExistsError`
  - `InvalidCredentialsError`
  - `InvalidTokenError`
  - `OTPRequiredError`
  - `OTPCooldownError`
  - `OTPMaxAttemptsError`
  - `AuthService` (methods: __init__, register, login, login_with_google, refresh, logout, _normalize_email, _otp_key, _otp_attempts_key, _otp_cooldown_key, _otp_email_cooldown_key, _otp_verified_key, request_otp, _request_otp_locked, verify_otp_details, _evaluate_otp, verify_otp, _consume_verified_otp_or_verify, forgot_password, change_password, _revoke_all_tokens, get_user_by_id, get_user_by_email)

### server/app/services/auth/credential_crypto.py
- **Classes:**
  - `CredentialDecryptionError`
- **Top-level functions:**
  - `_installation_key_material`, `_key`, `_key_id`, `_keyring`, `_active_key_material`, `_decode_payload`, `_decrypt_with_material`, `encrypt_secret`, `decrypt_secret`, `needs_rotation`

### server/app/services/auth/oauth_callback_server.py
- **Classes:**
  - `OAuthCallbackServer` (methods: __init__, start, _serve, _handle_connection, _success_html, _error_html, wait_for_code, stop)
- **Top-level functions:**
  - `start_oauth_flow`, `wait_for_oauth_code`, `cancel_oauth_flow`, `get_oauth_redirect_uri`

### server/app/services/auth/user_api_key_store.py
- **Top-level functions:**
  - `_interprocess_store_lock`, `_encrypt_value`, `_decrypt_value`, `_load`, `_save`, `_refresh`, `split_configured_keys`, `_merge_new_keys_first`, `_migrate_plaintext_keys`, `list_user_api_key_metadata`, `save_user_api_key`, `delete_user_api_key`, `set_user_api_key_validity`, `get_user_provider_credentials`, `get_user_api_key`

### server/app/services/conversation/__init__.py
- **Top-level functions:**
  - `__getattr__`, `__dir__`

### server/app/services/conversation/action_policy.py
- **Top-level functions:**
  - `tool_policy_error`

### server/app/services/conversation/answer_assistance.py
- **Classes:**
  - `Assistance`
  - `Review`
- **Top-level functions:**
  - `parse`, `checked_assistance`, `add_assistance`

### server/app/services/conversation/chat_pipeline.py
- **Classes:**
  - `StreamEventType`
  - `StreamEvent` (methods: to_sse)
  - `ProgressData`
  - `TokenData`
  - `MetadataData`
  - `ChatPipeline` (methods: __init__, cancel, _commit_or_flush, _load_shared_context, _has_memory_signal, _should_run_tools, _bounded_provider_stream, _turn_executor, _emit_saved_and_schedule_summary, _build_dedup_cache_query, _collect_output_safety_warnings, _sanitize_output_content, _with_output_safety, _normalize_citation_scores, _citation_query_overlap, _rerank_candidate_limit, _diversify_rerank_candidates, _requires_native_retrieval_order, _select_native_diverse_citations, _requires_adjacent_chunk_context, _structured_overview_citations, _preserve_adjacent_chunk_context, _expand_adjacent_chunk_citations, _merge_retrieval_citations, _relevant_citations, _format_stream_citations, _cited_sources, _scope_absence_claims, _rag_followup_prompt, _build_contextual_retrieval_query, _filter_persistable_citations, _normalize_metadata_value, _current_user_uuid, _new_message, _is_blocked_history_message, _short_hash, _hash_list, _build_request_metadata, _metadata_event, stream_response, _stream_agentic_response, _stream_with_context, _retrieve_hybrid_chunks, _run_mandatory_rag_orchestration)
- **Top-level functions:**
  - `resolve_runtime_model`, `has_memory_signal`
- **Runtime contract:** evidence-first orchestration selects RAG behavior without an
  intermediate LLM call; retrieval and reranking run once, then the final prompt is
  streamed through the shared `TurnRuntime` and existing `AIProviderManager`. Legacy `RAGService.query_stream()`
  is not re-entered from the normal Chat path. Unified Chat receives a
  source-aware prompt with natural model-written explanations and reviewed
  uncited assistance for weak evidence; no fixed AI label or mode selector.

### server/app/services/conversation/context_ranking.py
- **Classes:**
  - `ContextItem`
- **Top-level functions:**
  - `terms`, `lexical_relevance`, `ranked`, `local_semantic_scores`, `pack`

### server/app/services/conversation/context_service.py
- **Classes:**
  - `ContextScope` (methods: __post_init__)
  - `ContextBundle` (methods: text, history, receipt)
  - `ContextService` (methods: __init__, access, build, verified_summaries, validate)
- **Top-level functions:**
  - `message_digest`, `is_continuation_request`, `select_context_items`, `validate_context_receipt`

### server/app/services/conversation/conversation_service.py
- **Classes:**
  - `ConversationService` (methods: __init__, _ensure_valid_session, create_conversation, list_conversations, count_conversations, get_conversation, update_conversation, delete_conversation, delete_conversations, get_messages, add_user_message, add_assistant_message, track_usage, auto_title_conversation, get_conversation_stats)

### server/app/services/conversation/dedup_cache.py
- **Classes:**
  - `DedupCache` (methods: __init__, _hash_query, _make_key, get, set, check_and_set_processing, clear_processing)

### server/app/services/conversation/document_answer_repair.py
- **Top-level functions:**
  - `repair_document_answer`
- **Runtime contract:** one metered same-model/evidence retry for an incomplete document reply; independent supported-only publication, no retrieval/grant/budget expansion or retry on review outage.

### server/app/services/conversation/evidence_access.py
- **Top-level functions:**
  - `validate_document_evidence`

### server/app/services/conversation/evidence_policy.py
- **Classes:**
  - `SourceIntent`
  - `EvidenceDecision`
  - `PublishedAnswer`
- **Top-level functions:**
  - `unaudited_absence`, `normalized_query`, `supported_markdown`, `requested_source_identifiers`, `matches_source_identifier`, `source_intent`, `limitation`, `publish_answer`, `source_references`, `citations_to_evidence`, `repair_queries`, `failed_retrieval`

### server/app/services/conversation/evidence_review.py
- **Top-level functions:**
  - `citation_repair_hints`, `review_answer`

### server/app/services/conversation/execution_exporter.py
- **Classes:**
  - `PostgresWriter` (methods: __init__, __call__, close)
  - `ExecutionExporter` (methods: __init__, start, offer, health, _run, close)
- **Top-level functions:**
  - `safe_event`, `_after_fork`, `get_exporter`, `export_event`, `close_exporter`

### server/app/services/conversation/execution_store.py
- **Top-level functions:**
  - `persist_batch`, `maintain_store`, `evaluate_alerts`, `span_statement`, `dashboard`

### server/app/services/conversation/intent_cache.py
- **Classes:**
  - `IntentCache` (methods: __init__, _get_key, get, set, clear, close)
- **Top-level functions:**
  - `get_intent_cache`

### server/app/services/conversation/intent_detector.py
- **Classes:**
  - `QueryIntent`
  - `IntentResult`
  - `IntentResultWithMetrics`
  - `IntentMetrics`
  - `IntentDetector` (methods: __init__, set_category_context, set_category_context_string, set_document_context, _ensure_router, detect, detect_with_caching, _cache_result, _classify_deterministic, _is_obvious_chitchat, get_metrics, add_vietnamese_patterns, _classify_by_semantic, _classify_with_free_llm, _classify_with_groq, _build_classification_prompt, _parse_llm_response)
- **Top-level functions:**
  - `get_intent_detector`

### server/app/services/conversation/memory_cache.py
- **Classes:**
  - `MemoryCacheManager` (methods: __init__, _hash_query, get_memory, set_memory, get_memori, set_memori, get_context_bundle, set_context_bundle, invalidate_conversation, get_stats)

### server/app/services/conversation/memory_service.py
- **Classes:**
  - `Entity`
  - `FactWithEntities`
  - `PruningResult`
  - `MemoryEntry`
  - `ConversationMemory` (methods: to_context_string)
  - `MemoryManager` (methods: __init__, _estimate_tokens, _get_nlp_model, _get_embedder, extract_facts_with_ner, deduplicate_facts, prune_memory, score_fact_importance, _score_with_llm, _score_with_heuristics, _get_llm_provider, get_memory, should_summarize, summarize_conversation, truncate_to_budget, get_context_for_query, clear_memory)

### server/app/services/conversation/parallel_executor.py
- **Classes:**
  - `ParallelMemoryExecutor` (methods: __init__, execute_memory_recall, _cancel_and_drain, _get_memory_context, _get_memori_context, _get_graph_context)
- **Top-level functions:**
  - `_import_module`
- **Runtime note:** optional heavy imports are offloaded so recall timeouts cannot block the async event loop.

### server/app/services/conversation/quality_contract.py
- **Top-level functions:**
  - `has_literal_field_echo`

### server/app/services/conversation/rolling_summary_service.py
- **Classes:**
  - `SummaryVersion`
  - `RollingSummaryContext` (methods: to_context_string)
  - `RollingSummaryService` (methods: __init__, _estimate_tokens, _get_llm_provider, should_create_new_version, create_new_version, get_verified_actor_summary, get_summary_context, _get_latest_summary, _rank_old_summaries, _semantic_scores, _cosine_similarity, _build_prompt, _lexical_similarity, _terms)
- **Top-level functions:**
  - `summary_lineage`

### server/app/services/conversation/semantic_router.py
- **Classes:**
  - `RouteMatch`
  - `SemanticRouter` (methods: __init__, _initialize, _cosine_similarity, classify, get_greeting_response, get_chitchat_response)
- **Top-level functions:**
  - `get_semantic_router`

### server/app/services/conversation/surface_capabilities.py
- **Classes:**
  - `SurfaceCapabilities` (methods: payload)
- **Top-level functions:**
  - `supports_input_media`, `capability_catalog`

### server/app/services/conversation/turn_observability.py
- **Classes:**
  - `ExecutionError`
  - `ExecutionSpan` (methods: reject)
  - `ExecutionMetrics` (methods: __init__, start, finish, prometheus)
- **Top-level functions:**
  - `correlation_id`, `classify_error`, `classify_tool_error`, `_log`, `execution_span`

### server/app/services/conversation/turn_runtime.py
- **Classes:**
  - `TurnScope` (methods: __post_init__)
  - `TurnRuntime` (methods: __init__, check, execute, _deadline, manager, invoke, _invoke, completion, completion_stream, bounded_stream, safe_output)
- **Top-level functions:**
  - `matches_requested_model`, `bounded_turn_stream`, `select_turn_capability`
- **Runtime contract:** shared per-delivery scope, capability hosting, strict model normalization, provider deadlines/cancellation and iterator cleanup for Chat, independent actors, research and Notebook. No global history or implicit tool grants; domain publication stays separate.

### server/app/services/conversation/web_fetch.py
- **Classes:**
  - `PinnedResolver` (methods: __init__, resolve, close)
  - `PageText` (methods: __init__, handle_starttag, handle_endtag, handle_data)
- **Top-level functions:**
  - `public_ip`, `public_url`, `fetch_page`, `search_public`

### server/app/services/conversation/web_research.py
- **Top-level functions:**
  - `configured`, `scope_stamp`, `require_web_grants`, `room_access`, `snapshots`, `redis_required`, `create_pack`, `grant_lock`, `load_pack`, `revoke_pack`

### server/app/services/core/__init__.py
- **Top-level functions:**
  - `__getattr__`, `__dir__`

### server/app/services/core/base_service.py
- **Classes:**
  - `BaseService` (methods: __init__, health_check, __repr__)
  - `BaseLLMService` (methods: __init__, health_check)
  - `BaseCacheService` (methods: __init__, health_check)
  - `BaseAsyncService` (methods: __init__, get_job_status, cancel_job)

### server/app/services/core/context_budget.py
- **Classes:**
  - `AllocatedContext` (methods: __init__)
  - `ContextBudgetManager` (methods: __init__, allocate_context, _select_within_budget, _estimate_tokens)
- **Top-level functions:**
  - `get_context_budget_manager`

### server/app/services/core/embedding_service.py
- **Classes:**
  - `EmbeddingModelInfo` (methods: __init__)
  - `EmbeddingService` (methods: __init__, _resolve_model_name, _check_sentence_transformers_available, _infer_native_dimension, _build_default_model_info, ensure_model_loaded, get_tokenizer_functions, get_max_input_tokens, _compute_cache_key, get_model_info, register_model, embed_text, embed_text_simple, embed_batch, embed_batch_simple, _normalize_embedding_dim, _get_st_model, _embed_with_st, _embed_batch_with_st, _embed_with_openai, _embed_batch_with_openai, delete_document_vectors, clear_cache, cache_size, default_model_info)
- **Top-level functions:**
  - `get_embedding_service`, `init_embedding_service`

### server/app/services/core/latency_budget_service.py
- **Classes:**
  - `QueryComplexity`
  - `UserTier`
  - `BudgetAllocation`
  - `BudgetConfig`
  - `LatencyBudgetManager` (methods: __init__, allocate_budget, adjust_for_user_tier, check_budget, get_remaining_budget, _distribute_budget, update_node_budget, get_budget_summary)

### server/app/services/core/rag/__init__.py
- No top-level classes or functions.

### server/app/services/core/rag/factory.py
- **Top-level functions:**
  - `graph_workspace_namespace`, `graph_workspace_lock_key`, `initialize_raganything`, `initialize_patterns`, `initialize_orchestration`

### server/app/services/core/rag/response_validation.py
- **Top-level functions:**
  - `is_provider_control_error`, `validate_internal_llm_answer`, `purge_invalid_lightrag_cache`

### server/app/services/core/rag/service.py
- **Classes:**
  - `GraphPublicationUnavailable`
  - `RAGService` (methods: __new__, __init__, get_instance, _ensure_valid_session, _initialize, _ensure_legacy_initialized, query, query_stream, graph_query, graph_query_data, warm_workspace_graph, _finalize_pipeline, _get_workspace_graph_pipeline, shutdown, _generate_answer_with_fallback, query_with_corrective_rag, query_with_self_rag, query_with_adaptive_rag, query_with_corag, query_with_coral)
- **Top-level functions:**
  - `_workspace_graph_read_lock`
- **Runtime contract:** core embedding/Graph dependencies initialize eagerly; the
  legacy RAGAnything/pattern facade initializes only when an explicit legacy API
  calls it. Chat evidence-first generation does not pay this initialization cost.

### server/app/services/core/rag/status.py
- **Top-level functions:**
  - `graph_processing_error`, `has_completed_workspace_graph`

### server/app/services/core/rag/types.py
- **Classes:**
  - `PolicyEvaluationResult`
  - `Citation`
  - `RAGResponse`

### server/app/services/core/rag/utils.py
- **Top-level functions:**
  - `convert_to_response`

### server/app/services/core/rag/wrappers.py
- **Top-level functions:**
  - `create_llm_wrapper`, `create_vision_wrapper`, `create_embedding_wrapper`, `create_retriever_wrapper`

### server/app/services/core/reranker_service.py
- **Classes:**
  - `RerankerService` (methods: __init__, _load_model, _normalize, rerank, warmup, rerank_with_metadata, is_available)
- **Top-level functions:**
  - `get_reranker_service`
- **Runtime contract:** model loading is lazy/local-only, inference runs off the
  async loop, candidates are capped before cross-encoder scoring, and deterministic
  RRF order is retained when the model is unavailable or exceeds its timeout.

### server/app/services/core/retriever_service.py
- **Classes:**
  - `RetrievalResult`
  - `RetrieverService` (methods: __init__, search, _search_with_pgvector, _search_basic, get_chunk_by_id)
- **Top-level functions:**
  - `resolve_chunk_provenance`

### server/app/services/core/service_registry.py
- **Classes:**
  - `ServiceRegistry` (methods: register, get_class, get_instance, list_services, clear, unregister, health_check_all)
- **Top-level functions:**
  - `register_core_services`, `register_conversation_services`, `register_document_services`, `register_all_services`

### server/app/services/core/tokenizer_cache.py
- **Top-level functions:**
  - `load_encoding`

### server/app/services/documents/__init__.py
- No top-level classes or functions.

### server/app/services/documents/category_service.py
- **Classes:**
  - `CategorySuggestion`
  - `DocumentSummary`
  - `CategoryService` (methods: __init__, get_or_create_category, auto_categorize_document, update_category_summary, list_categories, get_category_names, get_category_context_for_intent, _get_document_content_sample, _call_llm_categorize, _call_llm_summary, _slugify)

### server/app/services/documents/chunking_service.py
- **Classes:**
  - `ChunkingStrategy`
  - `ChunkMetadata`
  - `TextChunk`
  - `ChunkingService` (methods: __init__, _estimate_tokens, _tokenize, _detokenize, _compute_hash, _extract_section_title, _normalize_chunk, _split_table, _split_code, _merge_provenance_lists, _block_provenance, _page_range_from_provenance, _coalesce_content_blocks, _deduplicate_chunks, _enforce_chunk_budget, chunk_content_list, chunk_text, chunk_by_paragraphs, _clean_text, _find_page_range, chunk_semantic, _split_sentences, _find_semantic_boundaries, _cosine_similarity, _create_chunks_from_boundaries, chunk_by_sentences, chunk_adaptive)

### server/app/services/documents/document_cleaner.py
- **Classes:**
  - `DocumentCleaner` (methods: clean_blocks, clean_text, measure_quality, is_noise, is_parser_artifact, media_segments, _text_key_for_type, _canonical_text, _canonical_margin, _provenance_entry, _combined_provenance, _merge_provenance, _find_repeated_margins, _repair_mojibake, _should_dehyphenate, _should_join_wrapped_line, _page_quality)
- **Top-level functions:**
  - `parse_timestamp_seconds`
- **Runtime contract:** shared non-generative cleanup preserves document structure while removing encoding, repeated margin and OCR noise before chunking.

### server/app/services/documents/document_service.py
- **Classes:**
  - `DocumentServiceError`
  - `DocumentNotFoundError`
  - `InvalidFileError`
  - `DuplicateDocumentError` (methods: __init__)
  - `DocumentService` (methods: __init__, upload, create_presigned_upload, confirm_presigned_upload, upload_from_url, _dispatch_ocr, get, list, count, rename, delete, archive, restore, reindex, retry_enrichment, get_versions, get_chunks)

### server/app/services/documents/ingestion_dispatcher.py
- **Classes:**
  - `IngestionJobDispatcher` (methods: __init__, _task_for, dispatch_pending)

### server/app/services/documents/malware_scanner.py
- **Classes:**
  - `MalwareScanError`
  - `MalwareDetectedError`
- **Top-level functions:**
  - `ensure_scanner_available`, `scan_upload`

### server/app/services/documents/media_transcription.py
- **Top-level functions:**
  - `_env_int`, `_env_float`, `faster_whisper_options`, `transcription_metrics`

### server/app/services/documents/multimodal_index_service.py
- **Classes:**
  - `AssetSpec`
  - `NativeVisualEmbeddingService` (methods: __init__, _model, encode_image, encode_query)
- **Top-level functions:**
  - `_text`, `build_asset_specs`, `normalize_storage_vector`, `_upsert_capability`, `set_index_capability`, `ensure_index_capability`, `_asset_bytes`, `_prune_stale_assets`, `index_multimodal_assets`
- **Runtime contract:** creates deterministic image/table assets with canonical parent chunks; text publication remains fail-closed while native modality failures degrade independently.
- CLIP image vectors and table vectors use a separate storage table; audio/video remain timestamped ASR text.

### server/app/services/documents/source_extraction_service.py
- **Classes:**
  - `SourceExtractionError`
  - `SourceExtractionResult`
  - `SourceExtractionService` (methods: extract_url, build_markdown, _try_content_core, _extract_web_basic, _extract_html_text, _try_youtube_transcript, _try_transcribe_remote_media, _fetch_public_bytes, _download_audio_with_ytdlp, _get_whisper_model, _try_groq_transcribe_file, _format_groq_transcript, _transcribe_file, _normalize_asr_text, _is_probably_asr_hallucination, _clean_asr_transcript, _format_time, _validate_public_http_url, _is_youtube_url, _host_matches, _is_direct_media_url, _youtube_video_id, _fallback_title, _clean_text)

### server/app/services/generation/__init__.py
- No top-level classes or functions.

### server/app/services/generation/cloudflare_image_provider.py
- **Top-level functions:**
  - `_reference_png`, `_image_data_uri`, `generate_cloudflare_image`

### server/app/services/generation/image_generation_service.py
- **Classes:**
  - `ImageGenerationResult`
  - `ImageGenerationService` (methods: __init__, _get_dimensions, generate, _generate_with_cloudflare, _generate_with_pollinations, _generate_with_cloudcode, _generate_with_stability)
- **Top-level functions:**
  - `get_image_generation_service`

### server/app/services/generation/prompt_builder.py
- **Classes:**
  - `PromptType`
  - `Citation` (methods: to_string)
  - `PromptContext`
  - `PromptBuilder` (methods: __init__, get_system_prompt, build_rag_prompt, build_ocr_prompt, build_compare_prompt, build_extract_prompt, build_summarize_prompt, format_citations, estimate_tokens)

### server/app/services/generation/response_formatter.py
- **Classes:**
  - `ResponseType`
  - `FormattedCitation`
  - `FormattedResponse`
  - `FormattedChunk`
  - `Source`
  - `ResponseFormatter` (methods: __init__, format_ocr_result, format_compare_result, format_extract_result, format_summary_result, format_rag_response, format_table, format_image_metadata, format_streaming, format_citations, format_table_export, _export_to_csv, _export_to_excel, format_image_with_lazy_loading, _generate_responsive_sizes, _clean_text, _text_to_html, _markdown_to_html, _highlight_quotes)

### server/app/services/infrastructure/__init__.py
- No top-level classes or functions.

### server/app/services/infrastructure/ai_providers/__init__.py
- No top-level classes or functions.

### server/app/services/infrastructure/ai_providers/base_provider.py
- **Classes:**
  - `ProviderException`
  - `QuotaExceededException`
  - `RateLimitException`
  - `BaseAIProvider` (methods: __init__, chat_completion, stream_chat_completion, vision_completion, check_health, supports_vision, get_name)

### server/app/services/infrastructure/ai_providers/cloudcode.py
- **Classes:**
  - `CloudCodeProvider` (methods: __init__, _ensure_initialized, chat_completion, stream_chat_completion, vision_completion, check_health, supports_vision, get_name, close)

### server/app/services/infrastructure/ai_providers/cloudcode_provider_service.py
- **Classes:**
  - `AutoTaskProfile`
  - `ModelQuota` (methods: is_available, effective_percentage, from_dict)
  - `GoogleToken` (methods: is_expired, to_dict, from_dict)
  - `CloudCodeLinkAuthorization`
  - `CloudCodeAccount` (methods: is_available, get_model_quota, has_quota_for_model, is_model_access_blocked, has_recent_model_success, observed_model_latency_ms, get_best_available_model, update_quota_after_use, daily_requests, weekly_requests, avg_latency_ms, record_request)
  - `CloudCodeResponse`
  - `GoogleOAuth` (methods: is_configured, get_auth_url, exchange_code, refresh_token, get_user_info)
  - `CloudCodeClient` (methods: __init__, _get_client, close, _post_auxiliary, fetch_project_id, fetch_quota, generate_content, _convert_messages_to_gemini, _extract_content, _extract_usage, _handle_stream_response)
  - `CloudCodeProviderManager` (methods: __init__, add_account_from_oauth, add_account_from_google_token, add_account_from_refresh_token, change_account_access, _change_account_access_json, remove_account, list_accounts, _refresh_local_accounts_from_disk, _delete_account_files, _merge_duplicate_account, load_accounts, load_antigravity_accounts_from_dir, _load_accounts_from_dir, _load_antigravity_accounts, _parse_antigravity_account, _parse_local_account, _parse_optional_datetime, _save_account, _serialize_account, _merge_and_write_account_json, _sync_account_usage, _record_account_json, _record_account_request, _is_subscription_error, _is_model_access_error, _mark_account_unavailable, _quota_reset_from_error, _is_account_quota_error, _is_transient_429, _is_quota_or_route_error, _model_unavailable_response, _inspect_stream_prefix, _mark_generation_failure, _generation_attempt_limit, _ensure_fresh_token, _accounts_for_request, _get_best_account_for_model, _best_available_model_for_account, _get_best_account_any_model, _get_best_account, _detect_request_type, resolve_model, generate, stream_generate, close, refresh_account_quota, refresh_all_quotas, get_statistics, get_available_models, generate_image, _generate_image_once)
- **Top-level functions:**
  - `_is_auto_model`, `_prefer_cloudcode_error`, `_account_file_lock`, `_encrypt_credential`, `_decrypt_credential`, `_should_try_next_endpoint`, `_stream_payload_error`, `_normalize_auto_text`, `_auto_task_input`, `_auto_task_profile`, `_auto_task_profile_with_semantics`, `_auto_route_tier`, `_auto_model_candidates`, `_auto_candidate_score`, `cloudcode_upstream_id`, `_build_generation_config`, `get_cloudcode_manager`, `init_cloudcode_manager`

### server/app/services/infrastructure/ai_providers/cloudflare.py
- **Classes:**
  - `CloudflareProvider` (methods: __init__, _http_error, _payload, _record_usage, chat_completion, stream_chat_completion, vision_completion, check_health, supports_vision, get_name, close)
- **Top-level functions:**
  - `cloudflare_base_url`

### server/app/services/infrastructure/ai_providers/config_loader.py
- **Classes:**
  - `AIProviderConfigLoader` (methods: load_provider_configs, _parse_priorities, validate_config)

### server/app/services/infrastructure/ai_providers/gemini.py
- **Classes:**
  - `GeminiProvider` (methods: __init__, _rotate_key, _convert_messages_to_gemini_format, chat_completion, vision_completion, check_health, supports_vision, get_name, close)

### server/app/services/infrastructure/ai_providers/groq.py
- **Classes:**
  - `GroqProvider` (methods: __init__, _create_client, _rotate_key, chat_completion, vision_completion, check_health, supports_vision, get_name, close)

### server/app/services/infrastructure/ai_providers/manager.py
- **Classes:**
  - `AIProviderManager` (methods: __init__, _load_providers, _create_provider, _get_default_base_url, _get_default_model, _get_default_vision_model, _get_provider_for_request, enhance_text, get_specific_provider, generate_completion, stream_chat_completion, _create_enhancement_prompt, _create_vision_prompt, _detect_improvements, _get_available_providers, _mark_provider_quota_exceeded, _mark_provider_rate_limited, _mark_provider_error, _periodic_health_check, get_provider_status, get_active_provider, close)
- **Top-level functions:**
  - `reset_generation_usage`, `record_generation_usage`, `_record_observed_model_result`, `normalize_requested_model`, `_select_cloudflare_model`, `get_ai_provider_manager`

### server/app/services/infrastructure/ai_providers/openrouter.py
- **Classes:**
  - `OpenRouterProvider` (methods: __init__, _error, _usage, _payload, chat_completion, stream_chat_completion, vision_completion, check_health, supports_vision, get_name, close)

### server/app/services/infrastructure/ai_providers/provider_availability.py
- **Classes:**
  - `ProviderProbe`
  - `ProviderCapacity`
- **Top-level functions:**
  - `classify_model_runtime_error`, `_model_runtime_key`, `record_model_runtime_status`, `get_model_runtime_status`, `_bounded_percentage`, `_cloudflare_free_capacity`, `get_provider_capacity`, `_probe_keys`, `probe_provider_keys`, `get_provider_probe`

### server/app/services/infrastructure/ai_providers/user_scope.py
- **Top-level functions:**
  - `owns_cloudcode_identity`, `can_use_cloudcode_account`, `cloudcode_account_permissions`, `visible_cloudcode_accounts`, `user_ai_provider_scope`

### server/app/services/infrastructure/config_loader.py
- **Classes:**
  - `ConfigChange`
  - `ConfigValidationError`
  - `PipelineConfigLoader` (methods: __init__, load_config, reload_if_changed, get, set, save_config, is_enabled, add_change_listener, remove_change_listener, get_change_history, _validate_config, _detect_changes, _record_change, _notify_listeners, _start_auto_reload, _get_nested, _get_default_config)
- **Top-level functions:**
  - `get_config_loader`, `set_config_loader`

### server/app/services/infrastructure/health_monitor.py
- **Classes:**
  - `HealthCheckResult`
  - `HealthMonitor` (methods: __init__, start, stop, _monitor_loop, _run_all_checks, _record_result, _check_cloudcode, get_status, get_history)
- **Top-level functions:**
  - `get_health_monitor`, `start_health_monitor`, `stop_health_monitor`

### server/app/services/infrastructure/logging_service.py
- **Classes:**
  - `LogEntry`
  - `PerformanceMetrics`
  - `LoggingService` (methods: __init__, generate_correlation_id, should_log, log_stage, log_error, trace_stage, track_performance, emit_performance_alert, get_metrics_summary, _sanitize_data, export_metrics_prometheus)
- **Top-level functions:**
  - `get_logging_service`, `set_logging_service`

### server/app/services/infrastructure/phoenix_tracer.py
- **Classes:**
  - `Span` (methods: duration_ms, to_dict)
  - `Anomaly`
  - `PhoenixTracer` (methods: __init__, start_trace, trace_span, trace_llm_call, trace_retrieval, _check_span_anomalies, _record_anomaly, detect_anomalies, get_trace, get_stats, export_traces, clear_traces, end_trace)

### server/app/services/infrastructure/redis_manager.py
- **Classes:**
  - `RedisManager` (methods: __new__, get_client, close, is_connected)
- **Top-level functions:**
  - `get_redis`

### server/app/services/infrastructure/retry_handler.py
- **Classes:**
  - `RetryExhaustedError` (methods: __init__)
  - `RetryHandler` (methods: __init__, get_delay, is_retryable, execute, last_attempt_count, last_total_time)
- **Top-level functions:**
  - `with_retry`

### server/app/services/infrastructure/trace_collector.py
- **Classes:**
  - `SpanKind`
  - `SpanStatus`
  - `SpanEvent`
  - `Span`
  - `Trace` (methods: add_span, get_total_latency_ms, get_spans_by_kind, to_dict)
  - `TraceCollector` (methods: __init__, _generate_id, start_trace, start_span, add_event, set_attribute, set_status, _add_completed_trace, get_trace, get_recent_traces, get_traces_summary, clear_traces)
  - `OpenTelemetryExporter` (methods: __init__, _init_tracer, export, _map_span_kind)
  - `LangSmithExporter` (methods: __init__, _init_client, export)

### server/app/services/learner/__init__.py
- No top-level classes or functions.

### server/app/services/learner/calendar_recurrence.py
- **Classes:**
  - `Instance`
  - `Timing` (methods: from_api, api_start, api_end, first, duration, rule, key, at_key, instance, starts, is_instance, first_key, count_before, span)
- **Top-level functions:**
  - `zone`, `parse_date`, `parse_instant`, `format_instant`, `to_wall`, `from_wall`, `parse_rule`, `format_rule`, `_parse_until`, `_until_text`, `shift_weekdays`, `_as_utc`, `_rule_bound`, `normalize_rule`, `expand`, `truncate_before`, `continuation`

### server/app/services/learner/context_service.py
- **Classes:**
  - `LearnerContextService` (methods: __init__, load)
- **Top-level functions:**
  - `explicit_requests`

### server/app/services/learner/decision_engine.py
- **Classes:**
  - `LearningDecisionEngine` (methods: _minutes, _difficulty, _normalize, _is_vietnamese, is_reliable_concept, has_reliable_profile, _concepts_relevant_to_goal, has_reliable_profile_for_goal, rank, diagnose)

### server/app/services/learner/policy.py
- **Classes:**
  - `LearningDecisionPolicy` (methods: requires_decision, _normalize, evidence_scope)

### server/app/services/learner/profile_service.py
- **Classes:**
  - `LearnerProfileService` (methods: __init__, estimate_mastery, load)
- **Top-level functions:**
  - `concept_key`, `_aware`, `_attempt_time`, `quiz_trend`

### server/app/services/memori/__init__.py
- **Top-level functions:**
  - `__getattr__`

### server/app/services/memori/analytics_service.py
- **Classes:**
  - `MemoriAnalytics` (methods: __init__, get_memory_health_score, _calculate_coverage_score, _calculate_quality_score, _calculate_freshness_score, _calculate_diversity_score, _has_records, _generate_recommendations, get_usage_analytics, _classify_activity, get_top_facts)

### server/app/services/memori/augmentation_processors_service.py
- **Classes:**
  - `FactAugmentationProcessor` (methods: __init__, process)
  - `PreferenceAugmentationProcessor` (methods: process)
  - `AttributeAugmentationProcessor` (methods: process)
  - `AugmentationPipeline` (methods: __init__, process_all)

### server/app/services/memori/augmentation_service.py
- **Classes:**
  - `WriteTask` (methods: __post_init__)
  - `AugmentationContext` (methods: __init__, add_write)
  - `DbWriterRuntime` (methods: __init__, configure, ensure_started, stop, enqueue_write, _run_loop, _collect_batch, _process_batch, _execute_batch_async, _execute_write_task)
  - `AugmentationRuntime` (methods: __init__, ensure_started, _run_loop)
  - `AugmentationManager` (methods: __init__, start, enqueue, _handle_result, _process_augmentations, wait)
- **Top-level functions:**
  - `get_db_writer`, `get_runtime`

### server/app/services/memori/auto_cognify_service.py
- **Classes:**
  - `AutoCognifyService` (methods: __init__, _get_ai_provider, cognify_message, _extract_facts, _extract_facts_with_llm, _extract_facts_rule_based, _score_facts_importance, cognify_conversation)

### server/app/services/memori/entity_resolver_service.py
- **Classes:**
  - `EntityResolver` (methods: __init__, resolve_pronouns_with_llm, resolve_entity_aliases, merge_entity_triples, auto_detect_canonical_name, resolve_and_merge)

### server/app/services/memori/extraction.py
- **Classes:**
  - `LLMService` (methods: generate)
  - `FactExtractor` (methods: __init__, extract_from_conversation, calculate_importance)
- **Top-level functions:**
  - `format_embedding_for_db`, `parse_embedding_from_db`, `embed_texts_sync`, `embed_texts_async`

### server/app/services/memori/graph_search_service.py
- **Classes:**
  - `SearchType`
  - `SearchResult` (methods: to_dict)
  - `GraphSearchService` (methods: __init__, _get_memori_recall, search, _detect_best_strategy, _vector_search, _triplet_search, _graph_traversal, _combined_search, format_results_for_prompt)

### server/app/services/memori/manager_service.py
- **Classes:**
  - `MemoriManager` (methods: __init__, get_or_create_entity, add_facts, update_fact_importance, remove_graph_evidence_for_fact, add_semantic_triples, get_knowledge_graph, _has_explicit_negative_preference, _sanitize_extracted_triples, _extract_triples_from_facts, get_or_create_session, _get_or_create_process, extract_facts_from_messages, add_preference, get_preferences, update_preference, delete_preference, add_attribute, get_attributes, update_attribute, delete_attribute, recall_for_query, format_recalled_facts, cleanup_old_facts)

### server/app/services/memori/memify_service.py
- **Classes:**
  - `EnrichmentResult` (methods: to_dict)
  - `MemifyService` (methods: __init__, _get_memori_manager, _get_ai_provider, memify, _infer_relationships, _create_fact_summaries, _generate_summary, _merge_duplicate_entities, schedule_periodic_enrichment)

### server/app/services/memori/models.py
- **Classes:**
  - `SemanticTriple`
  - `Conversation` (methods: __init__, configure_from_advanced_augmentation)
  - `Entity` (methods: __init__, configure_from_advanced_augmentation, _parse_semantic_triple)
  - `Process` (methods: __init__, configure_from_advanced_augmentation)
  - `Memories` (methods: __init__, configure_from_advanced_augmentation)
  - `RecalledFact`
  - `AugmentationInput`
  - `MemoriCache`
  - `MemoriEmbeddings`
  - `MemoriConfig` (methods: reset_cache, is_test_mode, from_conversation)
- **Top-level functions:**
  - `detect_text_language`, `normalize_predicate`, `validate_predicate`, `get_allowed_predicates`, `suggest_predicate`

### server/app/services/memori/pending_fact_service.py
- **Classes:**
  - `PendingFactNotFoundError`
  - `ApprovedPendingFact`
  - `PendingFactService` (methods: __init__, normalize_content, content_hash, estimate_importance, create_candidates, list_candidates, approve, reject, _get_candidate)

### server/app/services/memori/recall_service.py
- Unable to parse: SyntaxError

### server/app/services/memori/search.py
- **Top-level functions:**
  - `find_similar_embeddings`, `_find_similar_numpy`, `_tokenize`, `_lexical_scores_for_ids`, `_rerank_by_lexical_overlap`, `search_entity_facts`

### server/app/services/memori/temporal_operations.py
- **Classes:**
  - `EdgeDates`
  - `ContradictedFacts`
- **Top-level functions:**
  - `extract_edge_dates`, `get_edge_contradictions`, `invalidate_contradicted_edges`

### server/app/services/memori/triple_validator_service.py
- **Classes:**
  - `TripleAction`
  - `TripleDecision`
  - `TripleValidator` (methods: __init__, is_literal_attribute, validate_with_llm_critic, apply_decisions, filter_invalid_triples, deduplicate_triples, process_triples)

### server/app/services/notifications/__init__.py
- No top-level classes or functions.

### server/app/services/notifications/notification_service.py
- **Top-level functions:**
  - `_insert_notification`, `_job_notification`, `notify_terminal_job_sync`, `notify_terminal_job`, `notify_pending_approvals`, `create_review_reminder`, `_card_due`, `_label`, `_progress_started`, `sync_personal_reminders`, `create_learning_reminders`

### server/app/services/quality/__init__.py
- **Top-level functions:**
  - `__getattr__`

### server/app/services/quality/citation_alignment.py
- **Classes:**
  - `CitationAlignment`
- **Top-level functions:**
  - `needs_crosslingual_alignment`, `_without_verified_table_ordinals`, `_statements`, `_windows`, `_semantic_text`, `_numbers_supported`, `align_answer_to_citations`

### server/app/services/quality/confidence_scorer.py
- **Classes:**
  - `ConfidenceComponents` (methods: to_dict)
  - `ConfidenceResult` (methods: to_dict)
  - `ConfidenceScorer` (methods: __init__, compute_confidence, compute_from_validation, should_retry, get_confidence_level)

### server/app/services/quality/deepeval_tester.py
- **Classes:**
  - `DeepEvalMetric`
  - `DeepEvalTestCase`
  - `DeepEvalResult` (methods: to_dict)
  - `DeepEvalTester` (methods: __init__, _check_deepeval_available, test_single, test_batch, _deepeval_test, _fallback_test, create_test_cases_from_samples, get_summary_report)

### server/app/services/quality/evaluation_service.py
- **Classes:**
  - `TestCase`
  - `EvaluationReport`
  - `EvaluationMetrics`
  - `Alert`
  - `TimeSeriesMetrics`
  - `EvaluationService` (methods: get_status, __init__, evaluate_rag_quality, create_test_case, evaluate_realtime, _store_metrics, check_and_alert, get_metrics_timeseries, _trigger_retraining, set_alert_callback, get_alerts)

### server/app/services/quality/fact_checker.py
- **Classes:**
  - `NumericalClaim`
  - `FactCheckResult` (methods: to_dict)
  - `SafeExpressionEvaluator` (methods: __init__, evaluate, _eval_node)
  - `FactChecker` (methods: __init__, verify_numerical_claims, _extract_claims, _verify_match, _approximately_equal, verify_expression)

### server/app/services/quality/feedback_collector.py
- **Classes:**
  - `FeedbackType`
  - `IssueType`
  - `FeedbackEntry` (methods: to_dict)
  - `FeedbackSummary`
  - `FeedbackStorage` (methods: store, get_by_trace, get_by_pattern, get_summary)
  - `InMemoryFeedbackStorage` (methods: __init__, store, get_by_trace, get_by_pattern, get_summary)
  - `FeedbackCollector` (methods: __init__, _generate_id, like, dislike, rate, edit, report, _record_feedback, get_by_trace, get_by_pattern, get_summary, analyze_for_improvement)

### server/app/services/quality/grounding_verifier_service.py
- **Classes:**
  - `GroundingResult`
  - `EnhancedGroundingResult`
  - `EntailmentResult`
  - `GroundingVerifier` (methods: __init__, _get_embedder, _get_nli_model, verify, verify_with_semantics, compute_semantic_similarity, check_entailment, _extract_tokens)
- **Top-level functions:**
  - `get_grounding_verifier`

### server/app/services/quality/guardrails_service.py
- **Classes:**
  - `GuardrailViolation`
  - `GuardrailResult`
  - `GuardrailsService` (methods: __init__, reload_config, _get_default_config, check_input, check_output, _check_jailbreak, _check_pii, _check_topic, _check_toxic, _check_prompt_injection, _check_sql_injection, _check_toxicity, _check_bias, _check_factuality, _check_pii_leakage, _check_hallucination, _get_error_message, get_violations_log, get_stats)
- **Top-level functions:**
  - `_keyword_matches`

### server/app/services/quality/hallucination_checker.py
- **Classes:**
  - `EntailmentResult`
  - `HallucinationCheckResult` (methods: to_dict)
  - `HallucinationChecker` (methods: __init__, check_faithfulness, _check_sentence, _check_with_llm, _check_with_heuristic, _split_sentences)

### server/app/services/quality/output_safety.py
- **Top-level functions:**
  - `collect_output_safety_warnings`, `sanitize_output_content`

### server/app/services/quality/policy_service.py
- **Classes:**
  - `AnswerPolicy`
  - `PolicyEvaluation`
  - `PolicyDecision`
  - `ThresholdAdjustment`
  - `PolicyConfig`
  - `ABTestResult`
  - `PolicyService` (methods: __init__, evaluate, _evaluate_strict, _evaluate_balanced, _evaluate_open, from_workspace_settings, evaluate_with_dynamic_thresholds, adjust_thresholds, track_accuracy, get_workspace_threshold, get_threshold_history, get_policy_decisions, log_policy_decision, run_ab_test, record_ab_test_result, _calculate_statistical_significance, get_ab_test_status, notify_threshold_change, set_notification_callback, _send_notification)

### server/app/services/quality/ragas_evaluator.py
- **Classes:**
  - `RagasMetric`
  - `RagasSample`
  - `RagasResult` (methods: to_dict)
  - `RagasEvaluator` (methods: __init__, _check_ragas_available, evaluate_single, evaluate_batch, _ragas_evaluation, _fallback_evaluation, get_summary_report)

### server/app/services/quality/result_validator.py
- **Classes:**
  - `ValidationStatus`
  - `HallucinationType`
  - `ValidationIssue`
  - `ValidationResult` (methods: is_valid, to_dict)
  - `ResultValidator` (methods: __init__, validate, _calculate_retrieval_confidence, _detect_hallucination, _calculate_relevance, _calculate_groundedness, _calculate_answer_confidence, _calculate_overall_confidence, validate_with_llm, _parse_llm_scores)

### server/app/services/quality/safety_checker.py
- **Classes:**
  - `PIIType`
  - `ToxicityLevel`
  - `ToneType`
  - `PIIMatch`
  - `PIIResult` (methods: to_dict)
  - `ToxicityResult` (methods: to_dict)
  - `ToneResult` (methods: to_dict)
  - `SafetyCheckResult` (methods: to_dict)
  - `SafetyChecker` (methods: __init__, check_all, check_pii, _redact_text, check_toxicity, _keyword_toxicity_check, check_tone)

### server/app/services/rag_patterns/__init__.py
- No top-level classes or functions.

### server/app/services/rag_patterns/contracts.py
- **Classes:**
  - `RAGExecutionPlan` (methods: to_metadata)
  - `EvidenceChunk` (methods: from_citation, to_citation)
  - `EvidenceBundle` (methods: from_citations, top_score, with_chunks, to_citations)
  - `PatternResult` (methods: to_metadata)

### server/app/services/rag_patterns/monitoring.py
- **Classes:**
  - `MetricType`
  - `AlertSeverity`
  - `MetricSnapshot`
  - `Alert`
  - `ChartData`
  - `Dashboard`
  - `PatternMonitor` (methods: __new__, __init__, record_query, get_snapshot, get_health_summary, clear)
  - `DashboardGenerator` (methods: __init__, generate_pattern_dashboard, generate_system_overview, generate_comparison_dashboard, export_to_json, export_to_html)
- **Top-level functions:**
  - `get_monitor`, `get_dashboard_generator`

### server/app/services/rag_patterns/orchestration/__init__.py
- No top-level classes or functions.

### server/app/services/rag_patterns/orchestration/analyzer.py
- **Classes:**
  - `RoutingMode`
  - `QueryComplexity`
  - `ExecutionStrategy`
  - `QueryDomain`
  - `QueryIntent`
  - `QueryCharacteristics`
  - `QueryAnalysisResult`
  - `QueryAnalyzer` (methods: __init__, analyze, _detect_code, _detect_technical_terms, _detect_numbers, _classify_domain, _classify_complexity, _classify_intent, _requires_accuracy, _requires_speed, _requires_cost_optimization, _requires_multimodal, _requires_conversation_context, _calculate_confidence, _generate_reasoning, recommend_patterns, analyze_with_routing, _rewrite_query_if_needed, _determine_routing_mode, _check_composition_need, _assign_sla_budget, _recommend_strategy)

### server/app/services/rag_patterns/orchestration/combinations.py
- **Classes:**
  - `CombinationType`
  - `CombinationMetadata`
- **Top-level functions:**
  - `recommend_combination`, `get_combination`, `list_combinations`, `validate_combination`, `get_execution_order`, `estimate_latency`, `estimate_cost`

### server/app/services/rag_patterns/orchestration/evidence_first.py
- **Classes:**
  - `EvidencePatternProcessor` (methods: __init__, process_query)
  - `EvidenceFirstRAGOrchestrator` (methods: __init__, build_plan, execute)
- **Top-level functions:**
  - `_tokens`

### server/app/services/rag_patterns/orchestration/orchestrator.py
- **Classes:**
  - `ExecutionStrategy`
  - `PatternExecution`
  - `OrchestrationResult`
  - `PatternOrchestrator` (methods: __init__, orchestrate, _normalize_strategy, _execute_sequential, _execute_parallel, _execute_conditional, _execute_layered, _execute_pattern, _should_execute_pattern, _is_critical_failure, _aggregate_results, _select_best_result, select_optimal_strategy, execute_workflow, _execute_dag, _execute_dag_node, _aggregate_dag_results, get_trace_collector, set_trace_collector)

### server/app/services/rag_patterns/orchestration/planner.py
- **Classes:**
  - `WorkflowNode`
  - `WorkflowPlan`
  - `PlannerConfig`
  - `WorkflowPlanner` (methods: __init__, plan, _plan_from_meta_pattern, _matches_meta_pattern, _create_plan_from_combination, _select_patterns_by_rules, _build_dag, _create_nodes, _allocate_budgets, _add_fallback_nodes, _validate_dag, _has_cycle, _calculate_max_depth, _find_entry_nodes, _find_exit_nodes, _estimate_metrics, _create_fallback_plan)

### server/app/services/rag_patterns/orchestration/registry.py
- **Classes:**
  - `PatternCapability`
  - `PatternDomain`
  - `PatternComplexity`
  - `PatternMetadata`
  - `PatternRegistry` (methods: __init__, _register_builtin_patterns, register_pattern, get_pattern, list_patterns, find_by_capability, find_by_domain, are_compatible, check_requirements, get_conflicts, validate_combination, estimate_combination_metrics)
- **Top-level functions:**
  - `get_registry`

### server/app/services/rag_patterns/orchestration/router.py
- **Classes:**
  - `RoutingDecision`
  - `RouterConfig`
  - `SmartRouter` (methods: __init__, route, _match_meta_pattern, _matches_meta_pattern, _select_patterns_by_rules, _rank_by_heuristics, _determine_strategy, _estimate_metrics, _calculate_confidence, _generate_reasoning)

### server/app/services/rag_patterns/patterns/__init__.py
- No top-level classes or functions.

### server/app/services/rag_patterns/patterns/accuracy/__init__.py
- No top-level classes or functions.

### server/app/services/rag_patterns/patterns/accuracy/corrective.py
- **Classes:**
  - `RelevanceScorer` (methods: score_relevance)
  - `ConflictResolver` (methods: __init__, resolve_conflicts)
  - `WebSearchFallback` (methods: web_search_fallback)
  - `CorrectiveRAGService` (methods: __init__, retrieve_and_correct, get_audit_trail)

### server/app/services/rag_patterns/patterns/accuracy/models.py
- **Classes:**
  - `Document`
  - `CorrectionStep`
  - `CorrectedRetrievalResult`
  - `HallucinationCheck`
  - `RefinementStep`
  - `QualityDelta`
  - `SelfRAGResult`
- **Top-level functions:**
  - `compute_similarity`, `docs_to_context`, `get_doc_content`

### server/app/services/rag_patterns/patterns/accuracy/self_rag.py
- **Classes:**
  - `QualityChecker` (methods: __init__, check_relevance, detect_hallucinations)
  - `ResponseRefiner` (methods: track_iteration, calculate_quality_delta)
  - `QueryRewriter` (methods: rewrite_query)
  - `SelfRAGService` (methods: __init__, generate_with_refinement, get_refinement_summary)

### server/app/services/rag_patterns/patterns/hybrid.py
- **Classes:**
  - `HybridRAGService` (methods: __init__, query, _build_system_prompt, _build_messages, query_stream)

### server/app/services/rag_patterns/patterns/optimization/__init__.py
- No top-level classes or functions.

### server/app/services/rag_patterns/patterns/optimization/adaptive.py
- **Classes:**
  - `ConfidenceAssessor` (methods: __init__, assess_confidence)
  - `StrategySelector` (methods: __init__, select_retrieval_strategy)
  - `QueryRouter` (methods: __init__, route_query, _process_without_retrieval, _process_with_lightweight_retrieval, _process_with_full_retrieval)
  - `AdaptiveRAGService` (methods: __init__, process_query)

### server/app/services/rag_patterns/patterns/optimization/corag.py
- **Classes:**
  - `Chunk`
  - `OptimizationStep`
  - `OptimizationMetrics`
  - `CORAGResult`
  - `MCTSNode` (methods: __init__, is_terminal, get_total_tokens, ucb1)
  - `UtilityOptimizer` (methods: __init__, compute_utility, compute_utilities)
  - `ChunkSelector` (methods: __init__, greedy_selection)
  - `MCTSSearch` (methods: __init__, mcts_search, _select, _expand, _simulate, _backpropagate)
  - `CORAGService` (methods: __init__, select_optimal_chunks, _track_optimization)
- **Top-level functions:**
  - `normalize_token_count`

### server/app/services/rag_patterns/patterns/optimization/models.py
- **Classes:**
  - `ConfidenceAssessment`
  - `RetrievalStrategy`
  - `AdaptiveRAGResult`
  - `Draft`
  - `VerificationResult`
  - `SpeculativeRAGResult`
  - `Chunk`
  - `OptimizationStep`
  - `OptimizationMetrics`
  - `CORAGResult`
  - `Sentence`
  - `SemanticHighlightResult`
  - `SemanticFragment`
  - `HighlightResult`
- **Top-level functions:**
  - `estimate_confidence_heuristic`, `calculate_latency_savings`, `calculate_token_savings`

### server/app/services/rag_patterns/patterns/optimization/semantic.py
- **Classes:**
  - `Sentence`
  - `CompressionMetrics`
  - `SemanticHighlightResult`
  - `SentenceSplitter` (methods: __init__, split, _split_multilingual, _split_with_regex, _preprocess_text, _postprocess_text)
  - `SemanticScorer` (methods: __init__, score_batch, _get_query_embedding, _get_sentence_embeddings, _calculate_similarities, _normalize_scores)
  - `EvidenceSelector` (methods: __init__, select)
  - `ContextCompressor` (methods: __init__, _count_tokens, compress)
  - `SemanticHighlightRAGService` (methods: __init__, compress_context, _create_fallback_result)

### server/app/services/rag_patterns/patterns/optimization/speculative.py
- **Classes:**
  - `Timer` (methods: __init__, __aenter__, __aexit__)
  - `Drafter` (methods: __init__, generate_drafts, _generate_single, estimate_baseline_time)
  - `Verifier` (methods: __init__, verify_drafts, _verify_single, _parse_verification, select_best_draft)
  - `Merger` (methods: __init__, merge_drafts, _apply_corrections)
  - `SpeculativeRAGService` (methods: __init__, generate_with_speculation, _prepare_context, get_config)
- **Top-level functions:**
  - `run_parallel`, `count_tokens_simple`, `estimate_cost`, `calculate_speedup`, `calculate_cost_savings`

### server/app/services/rag_patterns/patterns/specialized/__init__.py
- No top-level classes or functions.

### server/app/services/rag_patterns/patterns/specialized/code_rag.py
- **Classes:**
  - `CodeParser` (methods: parse_file, _detect_language, _extract_signature, _extract_imports)
  - `SymbolResolver` (methods: __init__, add_symbols, resolve_symbol, find_related_symbols, clear)
  - `DocExtractor` (methods: extract_from_symbol, extract_code_examples, summarize_documentation)
  - `CodeRAGService` (methods: __init__, analyze_file, analyze_codebase, query, _build_code_context, _find_relevant_symbols, _format_context_for_generation, _generate_default_answer, _calculate_confidence, clear_cache)

### server/app/services/rag_patterns/patterns/specialized/coral.py
- **Classes:**
  - `ContextManager` (methods: __init__, get_or_create_context, get_context, add_turn, delete_context, get_active_conversations, get_context_stats)
  - `HistoryManager` (methods: __init__, get_context_for_generation, summarize_context)
  - `ConversationRetriever` (methods: __init__, retrieve_with_context)
  - `CORALService` (methods: __init__, process_turn, _format_context_for_generation, _estimate_coherence, get_conversation_context, delete_conversation, get_active_conversations)

### server/app/services/rag_patterns/patterns/specialized/models.py
- **Classes:**
  - `TurnType`
  - `ContextPruningStrategy`
  - `Turn` (methods: __post_init__)
  - `ConversationContext` (methods: add_turn, get_recent_turns)
  - `CORALResult`
  - `ModalityType`
  - `VisualContext`
  - `TextContext`
  - `MultimodalResult` (methods: total_results)
  - `REVEALResult` (methods: is_multimodal)
  - `FusionConfig`
  - `SymbolType`
  - `Symbol`
  - `CodeContext`
  - `CodeAnalysis`
  - `CodeRAGResult`

### server/app/services/rag_patterns/patterns/specialized/reveal.py
- **Classes:**
  - `FusionStrategy`
  - `VisionEncoder` (methods: __init__, extract_visual_features, encode_images)
  - `MultimodalRetrieval` (methods: __init__, retrieve_multimodal)
  - `VisualTextFusion` (methods: __init__, fuse_results, fuse_hybrid, _late_fusion, _early_fusion, _hybrid_fusion)
  - `REVEALService` (methods: __init__, query, _generate_response, _determine_modality_type, _calculate_confidence)

### server/app/services/rag_patterns/pipeline/__init__.py
- No top-level classes or functions.

### server/app/services/rag_patterns/pipeline/batch.py
- **Classes:**
  - `BatchProcessingResult` (methods: success_count, failure_count, success_rate, summary)
  - `BatchParser` (methods: __init__, _get_parser, get_supported_extensions, is_supported_file, filter_supported_files, _parse_single_file, process_batch, process_batch_async)
  - `BatchProcessor` (methods: __post_init__, _get_batch_parser, get_supported_extensions, filter_supported_files, process_folder, process_documents_batch, process_documents_batch_async, process_documents_with_rag)

### server/app/services/rag_patterns/pipeline/callbacks.py
- **Classes:**
  - `ProcessingEvent` (methods: to_dict)
  - `ProcessingCallback` (methods: on_parse_start, on_parse_complete, on_parse_error, on_text_insert_start, on_text_insert_complete, on_multimodal_start, on_multimodal_item_complete, on_multimodal_complete, on_query_start, on_query_complete, on_query_error, on_document_complete, on_document_error, on_batch_start, on_batch_complete)
  - `MetricsCallback` (methods: __init__, on_parse_complete, on_text_insert_complete, on_multimodal_complete, on_document_complete, on_document_error, on_query_complete, on_query_error, summary, reset)
  - `CallbackManager` (methods: __init__, register, unregister, enable_event_log, event_log, clear_event_log, dispatch)

### server/app/services/rag_patterns/pipeline/config.py
- **Classes:**
  - `RAGConfig` (methods: storage_dir, default_device, default_lang, __post_init__, from_server_settings, to_dict)

### server/app/services/rag_patterns/pipeline/parsers.py
- **Classes:**
  - `MineruExecutionError` (methods: __init__)
  - `BaseParser` (methods: __init__, parse, supports_format, check_installation, get_file_extension, convert_office_to_pdf, convert_text_to_pdf, convert_image_format)
  - `MineruParser` (methods: parse, _parse_pdf, _parse_image, _parse_office_doc, _parse_text_file, _run_mineru_command, _read_output_files, supports_format, check_installation)
  - `DoclingParser` (methods: parse, _parse_pdf, _parse_office_doc, _parse_html, _run_docling_command, _read_output_files, _read_from_block_recursive, _read_from_block, supports_format, check_installation)
  - `ParserFactory` (methods: create_parser, get_best_parser_for_file)

### server/app/services/rag_patterns/pipeline/pipeline.py
- **Classes:**
  - `RAGPipeline` (methods: __post_init__, _get_parser, check_parser_installation, _get_file_reference, _generate_cache_key, _generate_content_based_doc_id, _get_cached_result, _store_cached_result, parse_document, _create_context_config, _create_context_extractor, _initialize_processors, set_content_source_for_context, _ensure_lightrag_initialized, aquery, aquery_data, aquery_with_multimodal, aquery_vlm_enhanced, _process_image_paths_for_vlm, _build_vlm_messages_with_images, _call_vlm_with_multimodal_content, _process_multimodal_content, _process_multimodal_content_individual, _process_multimodal_content_batch, _process_multimodal_with_lightrag, _update_doc_status_with_chunks, _mark_multimodal_processing_complete, process_document, insert_content_list, is_document_fully_processed, get_document_processing_status, get_processor_info, finalize_storages)
- **Top-level functions:**
  - `compute_mdhash_id`

### server/app/services/rag_patterns/pipeline/processors.py
- **Classes:**
  - `ContextConfig` (methods: __post_init__)
  - `ContextExtractor` (methods: __init__, extract_context, _extract_from_content_list, _extract_page_context, _extract_chunk_context, _extract_text_from_item, _extract_from_dict_source, _extract_from_text_source, _extract_from_text_chunks, _truncate_context)
  - `BaseModalProcessor` (methods: __init__, set_content_source, _get_context_for_item, process, supports_type, _encode_image_to_base64, _robust_json_parse, _extract_all_json_candidates, _try_parse_json, _basic_json_cleanup, _progressive_quote_fix, _extract_fields_with_regex, _parse_response)
  - `ImageModalProcessor` (methods: process, supports_type, format_chunk)
  - `TableModalProcessor` (methods: process, supports_type, format_chunk)
  - `EquationModalProcessor` (methods: process, supports_type, format_chunk)
  - `GenericModalProcessor` (methods: process, supports_type, format_chunk)
  - `ProcessorFactory` (methods: create_processor, create_all_processors, get_processor_for_content)
- **Top-level functions:**
  - `compute_hash_id`

### server/app/services/rag_patterns/pipeline/prompt_manager.py
- **Classes:**
  - `PromptManager` (methods: __init__, register_language, switch_language, get_current_language)
- **Top-level functions:**
  - `initialize_prompts`

### server/app/services/rag_patterns/pipeline/prompts.py
- **Classes:**
  - `PromptRegistry` (methods: __init__, swap, snapshot, __getitem__, __setitem__, __delitem__, __contains__, __iter__, __len__, get, keys, items, values, __repr__)

### server/app/services/rag_patterns/pipeline/resilience.py
- **Classes:**
  - `CircuitBreaker` (methods: __init__, state, record_success, record_failure, _acquire_permission, __call__, async_call)
- **Top-level functions:**
  - `retry`, `async_retry`

### server/app/services/rag_patterns/pipeline/types.py
- **Classes:**
  - `DocStatus`
  - `ContentType`
  - `ParserType`
  - `ParseMethod`
  - `ProcessingResult`
  - `ModalContent`
  - `BatchProcessingResult`

### server/app/services/rag_patterns/pipeline/utils.py
- **Top-level functions:**
  - `_collect_item_text`, `separate_content`, `insert_text_content`, `_persist_explicit_source_path`, `insert_text_content_with_multimodal_content`, `get_processor_for_type`, `get_processor_supports`, `encode_image_to_base64`, `validate_image_file`, `get_image_mime_type`, `compute_mdhash_id`, `compute_file_hash`, `get_file_extension`, `get_file_basename`, `ensure_directory`, `is_supported_document`, `truncate_text`, `clean_text`, `count_tokens_approximate`, `format_table_body`

### server/app/services/search/__init__.py
- No top-level classes or functions.

### server/app/services/search/graph_evidence_service.py
- **Classes:**
  - `GraphEvidenceResolver` (methods: resolve, _extract_document_id, _best_chunk_match, _content_similarity)
- **Purpose:** enforces workspace/document scope and converts structured LightRAG graph evidence into real, persistable chunk citations.

### server/app/services/search/hybrid_retriever_service.py
- **Classes:**
  - `ExpandedQuery`
  - `QueryExpander` (methods: __init__, _detect_language, expand_with_hyde)
  - `BM25Result`
  - `BM25Index` (methods: __init__, _get_tokenizer, tokenize, search, _fts_websearch_query, _search_postgres_fts, _search_python, _get_chunks)
  - `HybridResult`
  - `HybridRetriever` (methods: __init__, _init_query_expander, retrieve, _consume_background_graph_result, _track_background_graph_task, drain_background_graph_tasks, retrieve_intersection, _rerank_results, _preserve_lexical_results, _graph_search, _vector_search, _bm25_search, _reciprocal_rank_fusion, to_retrieval_results, _candidate_pool_size)
- **Runtime contract:** PostgreSQL GIN full-text search is the production lexical path; pure-Python BM25 remains a fail-soft isolated-test/degraded fallback. Weighted RRF still preserves the existing `bm25` channel contract.

### server/app/services/search/multimodal_retriever_service.py
- **Classes:**
  - `NativeMultimodalResult`
  - `MultimodalRetriever` (methods: __init__, _query_vector, search, search_visual, search_tables)
- **Top-level functions:**
  - `_split_markdown_row`, `_is_markdown_separator`, `build_table_profile`
- **Runtime contract:** applies workspace/document scope before native visual/table cosine search and returns artifact identity, locator and a real parent chunk citation anchor.

### server/app/services/search/query_rewriter_service.py
- **Classes:**
  - `RewriteStrategy`
  - `RewriteResult`
  - `QueryRewriterService` (methods: __init__, _detect_language, rewrite, _rewrite_multi_query, _rewrite_step_back, _rewrite_hyde, _rewrite_decompose, _rewrite_all, _parse_lines)

### server/app/services/search/rag_cache_service.py
- **Classes:**
  - `RAGCache` (methods: initialize, get, set, clear, get_status)

### server/app/services/search/search_cache_service.py
- **Classes:**
  - `SearchCache` (methods: __init__, _make_key, get, set, invalidate, clear_all)
- **Top-level functions:**
  - `get_search_cache`

### server/app/services/search/timeline_service.py
- **Classes:**
  - `TimelineItem` (methods: __init__)
  - `TimelineService` (methods: __init__, get_timeline, _get_chunk)

### server/app/services/study/__init__.py
- **Top-level functions:**
  - `__getattr__`, `__dir__`

### server/app/services/study/document_file_repository.py
- **Top-level functions:**
  - `answer_file_unavailable`, `stage_answer_document`, `stage_document`, `_documents`, `export_source`, `validate_file_source`, `validate_actor_file_source`, `list_generated_files`
- **Runtime contract:** idempotent source/hash-bound file receipts staged in publication transactions, authenticated saved-reply export and download revalidation of owner/workspace/branch/page/session/source; Notebook reset purges copies.

### server/app/services/study/document_files.py
- **Classes:**
  - `DocumentFile`
  - `Block`
- **Top-level functions:**
  - `filename_for`, `requested_file`, `content_hash`, `blocks_from_markdown`, `_table`, `_safe_cell`, `_font`, `render_document`, `_render_document`
- **Runtime contract:** bounded native MD/TXT/CSV/DOCX/XLSX/PDF/PPTX rendering from parsed Markdown, Unicode PDF, formula-safe spreadsheets; no model-code execution, remote resource fetching or arbitrary paths.

### server/app/services/study/notebook_assistant_service.py
- **Classes:**
  - `NotebookAssistantError` (methods: __init__)
  - `SavedNotebookTurn` (methods: saved_event, metadata)
  - `NotebookAssistantService` (methods: __init__, check_cancelled, authorize, _write_lock, _read_lock, _page_lock, _thread, _receipt, _check_revision, admit, _messages, _source_context, _turn_context, _validate_sources, _validate_context_images, _turns, _context, _validate_context_sources, history, reset, _guardrails, _require_safe, _prompt, send)
- **Top-level functions:**
  - `digest`, `request_hash`
- **Runtime contract:** page-scoped private assistant history, session/membership/study-note ACL rechecks, transaction advisory lock, revision CAS and durable completed-turn idempotency; uses TurnRuntime, never hidden Chat conversations or auto Memori extraction.

### server/app/services/study/notebook_context.py
- **Top-level functions:**
  - `summary_entries`, `turn_digest`, `summary_item`, `advance_summary`
- **Runtime contract:** bounded extractive page summaries with original-turn receipts, reset/source validation and no personal Memori or raw-pixel replay.

### server/app/services/study/notebook_edit_contract.py
- **Top-level functions:**
  - `apply_notebook_edit`

### server/app/services/study/notebook_evidence.py
- **Top-level functions:**
  - `validate_selection`, `retrieve_sources`, `source_prompt`, `evidence_receipt`, `validate_receipt`, `context_evidence`

### server/app/services/study/notebook_vision.py
- **Top-level functions:**
  - `image_url`, `observe`
- **Runtime contract:** explicit raster observation under page TurnRuntime/model/32k budget, producing hash-bound image Evidence for shared review; no automatic image generation or external actions.

### server/app/services/study/notebook_workspace.py
- **Classes:**
  - `NotebookWorkspaceService` (methods: _saved_page, threads, create_thread, _live_turn, proposals, suggest, resolve)
- **Top-level functions:**
  - `thread_dto`, `proposal_dto`

### server/app/services/study/study_ai_scope.py
- **Top-level functions:**
  - `study_user_ai_scope`

### server/app/services/study/study_artifact_export_service.py
- **Classes:**
  - `StudyArtifactExport`
  - `StudyArtifactExportService` (methods: __init__, render, cache_key, _render_podcast, _render_lesson_video, _lesson_timing_target, _validate_lesson_video, _podcast_duration_range, _audio_seconds, _pace_audio, _synthesize, _concat_audio, _render_video_segment, _concat_video, _run_ffmpeg, _plain_speech_text, _narration_parts, _image_extension)

### server/app/services/study/study_asset_policy.py
- **Top-level functions:**
  - `owns_artifact_asset`

### server/app/services/study/study_lesson_frames.py
- **Top-level functions:**
  - `_font`, `_lines`, `_write`, `_encode`, `render_scene_card`, `render_narration_frame`

### server/app/services/study/study_lesson_shots.py
- **Top-level functions:**
  - `lesson_shot_counts`, `narration_parts`

### server/app/services/study/study_lesson_slide.py
- **Top-level functions:**
  - `_normalized`, `slide_text_candidates`, `resolve_slide_spec`, `validate_slide_spec`, `_font`, `_wrap`, `_text`, `render_lesson_slide`

### server/app/services/study/study_practice_service.py
- **Classes:**
  - `StudyPracticeService` (methods: __init__, _record_learning_observation, create_quiz, create_flashcards, validate_comparison_sources, generate_artifact, _generate_comparison_content, _render_comparison_json, _generate_lesson_content, list_quizzes, list_flashcards, get_quiz, get_flashcards, record_quiz_attempt, update_flashcard_status, reset_flashcards, delete_quiz, delete_flashcards, ai_edit_text, _build_context, _collect_source_chunks, _generate_quiz_questions, _generate_flashcards, _normalize_output_language, _build_system_prompt, _build_user_message, _call_llm, _clean_generated_markdown, _normalize_artifact_markdown, _content_sections, _labeled_fields, _split_checklist_items, _split_plan_check_items, _build_render_payload, _parse_json_object, _normalize_questions, _normalize_cards, _sentences, _fallback_questions, _fallback_cards, _concept)
- **Runtime contract:** quiz attempts and flashcard reviews append scoped LearningObservation rows and update a transaction-locked LearnerMastery snapshot.

### server/app/services/study/study_quality_service.py
- **Classes:**
  - `StudyQualityReport` (methods: to_dict)
  - `StudyArtifactQualityService` (methods: narration_matches_language, scene_text_matches_language, validate, _validate_quiz, _validate_flashcards, _validate_markdown, _validate_render_contract, _report, _evidence_map, _evidence_score, _markdown_sections, _tokens, _normalize)

### server/app/services/study/study_transformation_service.py
- **Classes:**
  - `StudyRunCapacityError`
  - `StudyTransformationService` (methods: __init__, create_run, enqueue, dispatch_pending, get_run, list_runs, cancel, retry, delete_run, execute, mark_failed, _generate, _attach_runtime_metadata, _repair_five_min_lesson, _repair_source_translation, _record_event, _check_not_canceled, _delete_generated, _store_checkpoint, _clear_checkpoint, _load_checkpoint, _generated_text, _run_semantic_quality, _review_source_support, _semantic_failures, _citation_map, _validate_documents, _request_fingerprint, _check_replayed_request, _find_idempotent, _enforce_capacity, _get_any_run, _result_reference, _safe_error)
- **Top-level functions:**
  - `transformation_run_payload`

### server/app/services/study/study_visual_service.py
- **Classes:**
  - `StudyImageQuotaError`
  - `StudyVisualService` (methods: __init__, prepare_lesson_visuals, _validated_plan_prefix, _parse_visual_plan, generate_lesson_shot, _shot_revision, _shot_response, generate_lesson_scene, image_quality_is_current, _reference_edit_fidelity, _check_image_text, scene_image_prompt, scene_hash, _response)

### server/app/services/tools/__init__.py
- **Top-level functions:**
  - `__getattr__`, `__dir__`

### server/app/services/tools/function_calling_service.py
- **Classes:**
  - `FunctionCallingService` (methods: __init__, _validated_call, _select_tool_calls, _select_tool_call, should_use_function_calling, process_question)
- **Top-level functions:**
  - `_workspace_allows_tools`

### server/app/services/tools/function_registry.py
- **Classes:**
  - `FunctionStatus`
  - `FunctionParameter`
  - `FunctionDefinition` (methods: to_openai_schema, to_claude_schema)
  - `FunctionCall`
  - `FunctionCallResult`
  - `FunctionRegistry` (methods: __init__, register, register_decorator, unregister, get_function, list_functions, get_schemas_for_provider, execute, execute_sequential, _add_to_history, get_call_history, clear_history)
- **Top-level functions:**
  - `get_function_registry`, `register_builtin_functions`, `_builtin_calculate`, `_builtin_get_current_time`, `_builtin_format_text`

### server/app/services/tools/study_tool_routes.py
- **Top-level functions:**
  - `normalize_tool_text`, `tool_request_language`, `_is_negated_or_explanatory`, `match_study_artifact_requests`, `match_study_artifact_request`, `is_study_artifact_request`

### server/app/services/tools/tool_presentation.py
- **Top-level functions:**
  - `study_title`, `_safe_text`, `_number`, `_file_type_label`, `_size_label`, `format_tool_batch_answer`, `format_tool_answer`

### server/app/services/tools/tools_service_v2.py
- **Classes:**
  - `CountDocumentsInput`
  - `CountDocumentsOutput`
  - `ListDocumentsInput`
  - `DocumentInfo`
  - `ListDocumentsOutput`
  - `SearchDocumentsInput`
  - `GetDocumentInfoInput`
  - `GetDocumentChunksInput`
  - `SearchDocumentContentInput`
  - `RecentDocumentsInput`
  - `DocumentStatsInput`
  - `CreateQuizInput`
  - `CreateFlashcardsInput`
  - `CreateStudyArtifactInput`
  - `ToolsServiceV2` (methods: __init__, _get_models, _count_chunks_for_document, _document_to_info, _find_document, count_documents, _document_query, list_document_records, list_documents, search_documents, get_document_info, get_recent_documents, get_document_stats, get_storage_usage, get_chat_statistics, get_most_cited_documents, _chunk_citation, get_document_chunks, search_document_content, create_quiz, create_flashcards, create_study_artifact)
- **Top-level functions:**
  - `normalize_document_search_text`, `_normalized_sql_text`, `_search_terms`, `get_tools_definitions`, `execute_tool`

### server/app/storage/__init__.py
- No top-level classes or functions.

### server/app/storage/object_store.py
- **Classes:**
  - `ObjectStoreError`
  - `LocalFileStore` (methods: __init__, _get_path, upload, download, download_to_file, delete, exists)
  - `ObjectStore` (methods: __init__, _init_storage, client, ensure_bucket, upload, download, download_to_file, delete, exists, get_presigned_url, get_presigned_upload_url, generate_key, compute_checksum)

### server/app/utils/__init__.py
- No top-level classes or functions.

### server/app/utils/time.py
- **Top-level functions:**
  - `utc_now`

### server/app/utils/validation.py
- **Classes:**
  - `FileValidationError`
  - `SecurityViolation`
  - `PIIMatch`
  - `ValidationResult`
- **Top-level functions:**
  - `get_file_extension`, `validate_file_type`, `validate_file_size`, `_sniff_mime_type`, `detect_mime_type`, `get_document_type`, `validate_file`, `validate_file_content`, `detect_sql_injection`, `detect_prompt_injection`, `detect_and_mask_pii`, `validate_text_input`

### server/drafts/agent-build-2026-11-13/add_notebook_threads.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/drafts/agent-build-2026-11-13/app/db/agent_memory_models.py
- **Classes:**
  - `AgentMemoryEntry`
  - `AgentMemoryAudit`

### server/drafts/agent-build-2026-11-13/app/db/notebook_models.py
- **Classes:**
  - `NotebookPageState`
  - `NotebookThread`
  - `NotebookProposal`

### server/drafts/agent-build-2026-11-13/app/schemas/agent_memory.py
- **Classes:**
  - `MemoryWrite`
  - `MemoryDecision`
  - `MemoryConsolidation` (methods: matching_sources)

### server/drafts/agent-build-2026-11-13/app/schemas/notebook.py
- **Classes:**
  - `StrictNotebookModel`
  - `NotebookPageSave`
  - `NotebookThreadCreate`
  - `NotebookSuggestion` (methods: meaningful)

### server/drafts/agent-build-2026-11-13/app/services/agentic/memory.py
- **Classes:**
  - `MemoryRepository` (methods: __init__, query, access, entry, audit, reap, list, add, validate_provenance, decide, consolidate, audits, recall)
- **Top-level functions:**
  - `now`, `memory_hash`, `payload`

### server/drafts/agent-build-2026-11-13/scripts/archive_reference_sources.py
- **Top-level functions:**
  - `digest_file`, `digest`, `git`, `git_state`, `inventory`, `inside`, `archive_one`, `main`

### server/evaluation/__init__.py
- No top-level classes or functions.

### server/evaluation/actor_vision_acceptance.py
- **Classes:**
  - `VisionAcceptance` (methods: protected, vision_case, run)
- **Top-level functions:**
  - `main`

### server/evaluation/agent_build_live_smoke.py
- **Classes:**
  - `SmokeFailure`
  - `Smoke` (methods: __init__, check, request, seed, authenticate, create_conversation, agents, direct_dispatch, source_policy, cleanup, run)
- **Top-level functions:**
  - `main`

### server/evaluation/agent_directory_live_smoke.py
- **Classes:**
  - `DirectorySmoke` (methods: agents)
- **Top-level functions:**
  - `main`

### server/evaluation/agent_group_live_smoke.py
- **Classes:**
  - `GroupSmoke` (methods: agents, source_policy)
- **Top-level functions:**
  - `main`

### server/evaluation/agent_group_provider_smoke.py
- **Top-level functions:**
  - `run`, `main`

### server/evaluation/agent_lifecycle_live_smoke.py
- **Classes:**
  - `LifecycleSmoke` (methods: agents, source_policy)
- **Top-level functions:**
  - `main`
- **Probe scope:** serving HTTP/login/PostgreSQL with exact-ID synthetic root/child cleanup; no model generation.

### server/evaluation/agent_memory_live_smoke.py
- **Classes:**
  - `MemorySmoke` (methods: agents, source_policy)
- **Top-level functions:**
  - `main`

### server/evaluation/agent_workspace_acceptance.py
- **Classes:**
  - `Acceptance` (methods: __init__, save, check, headers, request, scope, setup, wait_for_documents, room, stream, case, run)
- **Top-level functions:**
  - `main`

### server/evaluation/agent_workspace_followup_acceptance.py
- **Classes:**
  - `FollowupAcceptance` (methods: context_turn, run)
- **Top-level functions:**
  - `main`

### server/evaluation/campaign_admin_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_agent_scope_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_chat_probe.py
- Unable to parse: SyntaxError

### server/evaluation/campaign_environment_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_export_cache_policy_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_generated_planning_persistence.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_generated_text_downloads.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_graph_identity_live.py
- **Top-level functions:**
  - `save`, `run`

### server/evaluation/campaign_ingestion_probe.py
- **Top-level functions:**
  - `save`, `fixtures`, `run`

### server/evaluation/campaign_ingestion_review.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_learning_agent_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_learning_record_review.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_lesson_shot_boundaries.py
- **Top-level functions:**
  - `metadata_hash`, `run`

### server/evaluation/campaign_lesson_translation_diagnosis.py
- **Classes:**
  - `DraftOnlySession` (methods: commit, refresh)
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_notebook_race_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_oauth_state_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_operations_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_password_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_personal_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_plan_contract_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_quiz_grading_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_rag_dialogue_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_remaining_api_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_server_grading_records.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_startup_health_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_study_format_diagnosis.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_study_lifecycle_probe.py
- **Top-level functions:**
  - `content_fixtures`, `run`

### server/evaluation/campaign_study_retry_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_study_run_review.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_study_source_boundary.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_surface_probe.py
- **Top-level functions:**
  - `parameter_value`, `run`

### server/evaluation/campaign_three_modes_probe.py
- **Top-level functions:**
  - `run`, `main`

### server/evaluation/campaign_to125_fixture_probe.py
- **Top-level functions:**
  - `fixture_pack`, `upload_snapshot`, `run`

### server/evaluation/campaign_to145_metadata_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_to170_cleanup.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_to170_contract_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_to170_graph_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_to170_pending_review.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_to170_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_to170_supplement.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_to200_context_probe.py
- **Classes:**
  - `LocalModel` (methods: __init__, stream_chat_completion, generate_completion)
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_to200_credentials.py
- **Top-level functions:**
  - `writer`, `run`

### server/evaluation/campaign_to200_data_probe.py
- **Top-level functions:**
  - `source_hash`, `run`

### server/evaluation/campaign_to200_scanner_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_to200_study_batch_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_to200_upload_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_to255_approval_contracts.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_to255_index_faults.py
- **Classes:**
  - `SyntheticRetry`
  - `FixtureStorage` (methods: download)
  - `FixtureEmbedding` (methods: __init__, get_tokenizer_functions, get_max_input_tokens, embed_batch)
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_to255_study_contracts.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_tool_contract_probe.py
- **Top-level functions:**
  - `run`

### server/evaluation/campaign_upload_boundary_probe.py
- **Top-level functions:**
  - `office_archive`, `run`

### server/evaluation/campaign_visual_plan_diagnosis.py
- **Top-level functions:**
  - `run`

### server/evaluation/chat_file_serving_acceptance.py
- **Top-level functions:**
  - `main`

### server/evaluation/cleanup_failed_full55_runs.py
- **Top-level functions:**
  - `run`, `parse_args`

### server/evaluation/complex_prompt_smoke.py
- **Top-level functions:**
  - `_resolve_scope`, `_resolve_documents`, `_parse_sse`, `_answer_from`, `_audit`, `_answer_structure_complete`, `_run_case`, `run`, `parse_args`

### server/evaluation/datasets/raw/multimodalqa/baselines/common_utils.py
- **Top-level functions:**
  - `process_question_for_implicit_decomp`, `extract_numbers_from_str`, `read_jsonl`

### server/evaluation/datasets/raw/multimodalqa/baselines/evaluate.py
- **Top-level functions:**
  - `_remove_articles`, `_white_space_fix`, `_remove_punc`, `_lower`, `_tokenize`, `_normalize_answer`, `_is_number`, `_is_word_number`, `_normalize_number`, `_answer_to_bags`, `_align_bags`, `_compute_f1`, `_match_numbers_if_present`, `list_em`, `list_f1`, `metric_max_over_ground_truths`, `evaluate_predictions`, `evaluate_prediction_file`

### server/evaluation/datasets/raw/multimodalqa/baselines/image_qa/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/baselines/image_qa/dataset.py
- **Classes:**
  - `VQADataset` (methods: __init__, __getitem__, __len__, collate)
- **Top-level functions:**
  - `get_img_features`, `process_raw_question`, `process_question`, `get_raw_dataset`, `process_raw_inputs`, `collate`

### server/evaluation/datasets/raw/multimodalqa/baselines/image_qa/image_features.py
- **Classes:**
  - `FeatureExtractor` (methods: __init__, get_parser, _build_detection_model, _image_transform, _process_feature_extraction, get_detectron_features, _chunks, _save_feature, extract_features)

### server/evaluation/datasets/raw/multimodalqa/baselines/image_qa/inference.py
- **Classes:**
  - `InferenceModel` (methods: __init__, predict)
- **Top-level functions:**
  - `levenshtein_distance`, `get_closest`, `get_answers`

### server/evaluation/datasets/raw/multimodalqa/baselines/image_qa/main.py
- **Top-level functions:**
  - `f1_score`, `exact_match`, `analyse`, `parse_args`

### server/evaluation/datasets/raw/multimodalqa/baselines/image_qa/model.py
- **Classes:**
  - `VilbertForMQA` (methods: __init__, forward, freeze, unfreeze)
- **Top-level functions:**
  - `get_config`

### server/evaluation/datasets/raw/multimodalqa/baselines/image_qa/train_and_eval.py
- **Top-level functions:**
  - `train`, `validate`, `train_and_eval`

### server/evaluation/datasets/raw/multimodalqa/baselines/pipeline.py
- **Top-level functions:**
  - `add_qtype_clf_args`, `add_text_qa_args`, `add_table_qa_args`, `add_image_qa_args`, `add_inference_args`, `predict`, `main`

### server/evaluation/datasets/raw/multimodalqa/baselines/qtype_clf/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/baselines/qtype_clf/convert_to_qtype_data.py
- **Top-level functions:**
  - `read_jsonlines`, `convert_qa_data_into_qtype_data`, `main`

### server/evaluation/datasets/raw/multimodalqa/baselines/qtype_clf/inference.py
- **Classes:**
  - `QuestionClassificationInferenceModel` (methods: __init__, predict)
- **Top-level functions:**
  - `main`

### server/evaluation/datasets/raw/multimodalqa/baselines/qtype_clf/preprocess.py
- **Classes:**
  - `QtypeClassifier` (methods: get_example_from_tensor_dict, get_train_examples, get_dev_examples, get_test_examples, get_labels, _create_examples)
- **Top-level functions:**
  - `glue_convert_examples_to_features`, `glue_compute_metrics`

### server/evaluation/datasets/raw/multimodalqa/baselines/qtype_clf/run_qtype_classifier.py
- **Top-level functions:**
  - `set_seed`, `train`, `evaluate`, `load_and_cache_examples`, `main`

### server/evaluation/datasets/raw/multimodalqa/baselines/qtype_clf/utils.py
- **Classes:**
  - `InputExample` (methods: __init__, __repr__, to_dict, to_json_string)
  - `InputFeatures` (methods: __init__, __repr__, to_dict, to_json_string)
  - `DataProcessor` (methods: get_example_from_tensor_dict, get_train_examples, get_dev_examples, get_labels, tfds_map, _read_tsv)
  - `SingleSentenceClassificationProcessor` (methods: __init__, __len__, __getitem__, create_from_csv, create_from_examples, add_examples_from_csv, add_examples, get_features)

### server/evaluation/datasets/raw/multimodalqa/baselines/table_qa/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/baselines/table_qa/data_reader.py
- **Classes:**
  - `TableQaExample` (methods: __init__)
  - `TableQaProcessor` (methods: __init__, get_train_examples, get_dev_examples, create_examples)
  - `TableQaFeatures` (methods: __init__)
- **Top-level functions:**
  - `load_and_cache_table_examples`, `extract_answer`, `extract_first_hop_table_answer`, `convert_examples_to_features`, `linearize_table_row_with_tokenization`, `convert_example_to_features_init`, `convert_tableqa_example_to_features`

### server/evaluation/datasets/raw/multimodalqa/baselines/table_qa/inference.py
- **Classes:**
  - `TableInferenceModel` (methods: __init__, predict)
- **Top-level functions:**
  - `parse_args`, `main`

### server/evaluation/datasets/raw/multimodalqa/baselines/table_qa/models.py
- **Classes:**
  - `BertQaWithYesNoHead` (methods: __init__, forward)
  - `BertQaForTable` (methods: __init__, forward)
  - `RobertaQaForTable` (methods: __init__, forward)

### server/evaluation/datasets/raw/multimodalqa/baselines/table_qa/run_table_qa.py
- **Top-level functions:**
  - `set_seed`, `to_list`, `train`, `evaluate`, `main`

### server/evaluation/datasets/raw/multimodalqa/baselines/table_qa/table_qa_utils.py
- **Classes:**
  - `PredictionResultForCells` (methods: __init__)
- **Top-level functions:**
  - `compute_predictions_with_cell_logits`

### server/evaluation/datasets/raw/multimodalqa/baselines/text_qa/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/baselines/text_qa/convert_data_into_squad_format.py
- **Top-level functions:**
  - `read_jsonlines`, `convert_qa_data_into_squad_format_implicit_decomp_final`, `main`

### server/evaluation/datasets/raw/multimodalqa/baselines/text_qa/inferece.py
- **Classes:**
  - `TextInferenceModel` (methods: __init__, convert_question_paragraph_input, predict)
- **Top-level functions:**
  - `read_jsonlines`, `to_list`, `load_input_examples`, `main`

### server/evaluation/datasets/raw/multimodalqa/baselines/text_qa/modeling_bert.py
- **Classes:**
  - `BertForQuestionAnsweringYesNo` (methods: __init__, forward)

### server/evaluation/datasets/raw/multimodalqa/baselines/text_qa/modeling_roberta.py
- **Classes:**
  - `RobertaForQuestionAnsweringYesNo` (methods: __init__, forward)

### server/evaluation/datasets/raw/multimodalqa/baselines/text_qa/run_text_qa.py
- **Top-level functions:**
  - `set_seed`, `to_list`, `train`, `evaluate`, `load_and_cache_examples`, `main`

### server/evaluation/datasets/raw/multimodalqa/baselines/text_qa/squad_metrics.py
- **Top-level functions:**
  - `normalize_answer`, `get_tokens`, `compute_exact`, `compute_f1`, `get_raw_scores`, `apply_no_ans_threshold`, `make_eval_dict`, `merge_eval`, `find_best_thresh_v2`, `find_all_best_thresh_v2`, `find_best_thresh`, `find_all_best_thresh`, `squad_evaluate`, `get_final_text`, `_get_best_indexes`, `_compute_softmax`, `compute_predictions_logits`, `compute_predictions_logits_inference`, `switch_answers`, `compute_predictions_log_probs`

### server/evaluation/datasets/raw/multimodalqa/baselines/text_qa/squad_preprocess.py
- **Classes:**
  - `SquadProcessor` (methods: __init__, get_train_examples, get_dev_examples, _create_examples)
  - `SquadV1Processor`
  - `SquadV2Processor`
  - `SquadExample` (methods: __init__)
  - `SquadFeatures` (methods: __init__)
  - `SquadResult` (methods: __init__)
- **Top-level functions:**
  - `_improve_answer_span`, `_check_is_max_context`, `_new_check_is_max_context`, `_is_whitespace`, `squad_convert_example_to_features`, `squad_convert_example_to_features_init`, `squad_convert_examples_to_features`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/eval_retrieval.py
- **Top-level functions:**
  - `main`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/eval_tasks.py
- **Top-level functions:**
  - `main`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/evaluation/eval_coco_retrieval.py
- **Top-level functions:**
  - `main`, `evaluate`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/evaluation/eval_concap_retrieval.py
- **Top-level functions:**
  - `main`, `evaluate`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/evaluation/eval_refer_expression.py
- **Top-level functions:**
  - `main`, `evaluate`, `instance_bce_with_logits`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/evaluation/eval_vqa.py
- **Classes:**
  - `TBlogger` (methods: __init__, linePlot)
- **Top-level functions:**
  - `main`, `evaluate`, `instance_bce_with_logits`, `compute_score_with_logits`, `lr_lambda_update`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/script/VCR_Q_AR_evaluation.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/script/VCR_submission.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/script/convert_h5_refcoco.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/script/convert_to_lmdb.py
- **Top-level functions:**
  - `get_parser`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/script/extract_features.py
- **Classes:**
  - `FeatureExtractor` (methods: __init__, get_parser, _build_detection_model, _image_transform, _process_feature_extraction, get_detectron_features, _chunks, _save_feature, extract_features)

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/script/extract_features_from_gt.py
- **Classes:**
  - `FeatureExtractor` (methods: __init__, get_parser, _build_detection_model, get_batch_proposals, _image_transform, _process_feature_extraction, get_detectron_features, _chunks, _save_feature, extract_features)

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/script/generate_demo.py
- Unable to parse: SyntaxError

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/script/generate_pool.py
- **Top-level functions:**
  - `get_neighbors`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/script/preprocess_sequential_train_segment.py
- **Classes:**
  - `ConceptCapLoaderTrain` (methods: __init__, __iter__, __len__)

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/setup.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/coco/PythonAPI/pycocotools/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/coco/PythonAPI/pycocotools/coco.py
- **Classes:**
  - `COCO` (methods: __init__, createIndex, info, getAnnIds, getCatIds, getImgIds, loadAnns, loadCats, loadImgs, showAnns, loadRes, download, loadNumpyAnnotations, annToRLE, annToMask)
- **Top-level functions:**
  - `_isArrayLike`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/coco/PythonAPI/pycocotools/cocoeval.py
- **Classes:**
  - `COCOeval` (methods: __init__, _prepare, evaluate, computeIoU, computeOks, evaluateImg, accumulate, summarize, __str__)
  - `Params` (methods: setDetParams, setKpParams, __init__)

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/coco/PythonAPI/pycocotools/mask.py
- **Top-level functions:**
  - `encode`, `decode`, `area`, `toBbox`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/coco/PythonAPI/setup.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/evaluation/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/evaluation/bleu/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/evaluation/bleu/bleu.py
- **Classes:**
  - `Bleu` (methods: __init__, compute_score, method)

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/evaluation/bleu/bleu_scorer.py
- Unable to parse: SyntaxError

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/evaluation/cider/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/evaluation/cider/cider.py
- **Classes:**
  - `Cider` (methods: __init__, compute_score, method)

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/evaluation/cider/cider_scorer.py
- **Classes:**
  - `CiderScorer` (methods: copy, __init__, cook_append, size, __iadd__, compute_doc_freq, compute_cider, compute_score)
- **Top-level functions:**
  - `precook`, `cook_refs`, `cook_test`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/evaluation/meteor/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/evaluation/meteor/meteor.py
- **Classes:**
  - `Meteor` (methods: __init__, compute_score, method, _stat, _score, __exit__)

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/evaluation/refEvaluation.py
- Unable to parse: SyntaxError

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/evaluation/rouge/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/evaluation/rouge/rouge.py
- **Classes:**
  - `Rouge` (methods: __init__, calc_score, compute_score, method)
- **Top-level functions:**
  - `my_lcs`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/evaluation/tokenizer/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/evaluation/tokenizer/ptbtokenizer.py
- **Classes:**
  - `PTBTokenizer` (methods: tokenize)

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/external/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/external/mask.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/refer.py
- **Classes:**
  - `REFER` (methods: __init__, createIndex, getRefIds, getAnnIds, getImgIds, getCatIds, loadRefs, loadAnns, loadImgs, loadCats, getRefBox, showRef, getMask, showMask)

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/tools/refer/setup.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/train_concap.py
- **Top-level functions:**
  - `main`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/train_tasks.py
- **Top-level functions:**
  - `main`, `evaluate`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/basebert.py
- **Classes:**
  - `BertPreTrainedModel` (methods: __init__, init_bert_weights, from_pretrained)
  - `BertEmbeddings` (methods: __init__, forward)
  - `BertImageEmbeddings` (methods: __init__, forward)
  - `BertSelfAttention` (methods: __init__, transpose_for_scores, forward)
  - `BertSelfOutput` (methods: __init__, forward)
  - `BertAttention` (methods: __init__, forward)
  - `BertIntermediate` (methods: __init__, forward)
  - `BertOutput` (methods: __init__, forward)
  - `BertLayer` (methods: __init__, forward)
  - `BertEncoder` (methods: __init__, forward)
  - `BertPooler` (methods: __init__, forward)
  - `BertPredictionHeadTransform` (methods: __init__, forward)
  - `BertLMPredictionHead` (methods: __init__, forward)
  - `BertOnlyMLMHead` (methods: __init__, forward)
  - `BertOnlyNSPHead` (methods: __init__, forward)
  - `BertPredictionHeadTransform` (methods: __init__, forward)
  - `BertLMPredictionHead` (methods: __init__, forward)
  - `BertImagePredictionHead` (methods: __init__, forward)
  - `BertPreTrainingHeads` (methods: __init__, forward)
  - `BertModel` (methods: __init__, forward)
  - `BertForMultiModalPreTraining` (methods: __init__, forward)
  - `BaseBertForVLTasks` (methods: __init__, forward)
  - `SimpleClassifier` (methods: __init__, forward)
- **Top-level functions:**
  - `gelu`, `swish`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/_image_features_reader.py
- **Classes:**
  - `ImageFeaturesH5Reader` (methods: __init__, __len__, __getitem__, keys)

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/concept_cap_dataset.py
- **Classes:**
  - `InputExample` (methods: __init__)
  - `InputFeatures` (methods: __init__)
  - `ConceptCapLoaderTrain` (methods: __init__, __iter__, __len__)
  - `ConceptCapLoaderVal` (methods: __init__, __iter__, __len__)
  - `BertPreprocessBatch` (methods: __init__, __call__, random_cap, get_random_caption, convert_example_to_features, _truncate_seq_pair, random_word, random_region)
  - `ConceptCapLoaderRetrieval` (methods: __init__, __iter__, __len__)
  - `BertPreprocessRetrieval` (methods: __init__, __call__, convert_example_to_features, _truncate_seq_pair)
- **Top-level functions:**
  - `iou`, `deserialize_lmdb`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/flickr_grounding_dataset.py
- **Classes:**
  - `FlickrGroundingDataset` (methods: __init__, _load_annotations, tokenize, tensorize, __getitem__, __len__)
- **Top-level functions:**
  - `iou`, `assert_eq`, `get_sentence_data`, `get_annotations`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/foil_dataset.py
- **Classes:**
  - `FoilClassificationDataset` (methods: __init__, tokenize, tensorize, __getitem__, __len__)
- **Top-level functions:**
  - `assert_eq`, `_load_annotations`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/gqa_dataset.py
- **Classes:**
  - `GQAClassificationDataset` (methods: __init__, tokenize, tensorize, __getitem__, __len__)
- **Top-level functions:**
  - `assert_eq`, `_create_entry`, `_load_dataset`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/guesswhat_dataset.py
- **Classes:**
  - `GuessWhatDataset` (methods: __init__, tokenize, tensorize, __getitem__, __len__)
- **Top-level functions:**
  - `assert_eq`, `_create_entry`, `_load_dataset`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/guesswhat_pointing_dataset.py
- **Classes:**
  - `GuessWhatPointingDataset` (methods: __init__, _load_annotations, tokenize, tensorize, __getitem__, __len__)
- **Top-level functions:**
  - `iou`, `assert_eq`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/nlvr2_dataset.py
- **Classes:**
  - `NLVR2Dataset` (methods: __init__, tokenize, tensorize, __getitem__, __len__)
- **Top-level functions:**
  - `assert_eq`, `_create_entry`, `_load_dataset`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/refer_dense_caption.py
- **Classes:**
  - `ReferDenseCpationDataset` (methods: __init__, _load_annotations, tokenize, tensorize, __getitem__, __len__)
- **Top-level functions:**
  - `iou`, `assert_eq`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/refer_expression_dataset.py
- **Classes:**
  - `ReferExpressionDataset` (methods: __init__, _load_annotations, tokenize, tensorize, __getitem__, __len__)
- **Top-level functions:**
  - `iou`, `assert_eq`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/retreival_dataset.py
- **Classes:**
  - `RetreivalDataset` (methods: __init__, tokenize, tensorize, __getitem__, __len__)
  - `RetreivalDatasetVal` (methods: __init__, tokenize, tensorize, __getitem__, __len__)
- **Top-level functions:**
  - `assert_eq`, `_load_annotations`, `_load_annotationsVal`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/vcr_dataset.py
- **Classes:**
  - `VCRDataset` (methods: __init__, tokenize, tensorize, generate_random_name, replace_det_with_name, _truncate_seq_pair, __getitem__, __len__)
- **Top-level functions:**
  - `assert_eq`, `_converId`, `_load_annotationsQ_A`, `_load_annotationsQA_R`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/visdial_dataset.py
- **Classes:**
  - `VisDialDataset` (methods: __init__, tokenizeQA, _truncate_seq, __getitem__, __len__)
- **Top-level functions:**
  - `assert_eq`, `_load_dataset`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/vismadlibs_dataset.py
- **Classes:**
  - `VMMultipleChoiceDataset` (methods: __init__, tokenize, tensorize, __getitem__, __len__)
- **Top-level functions:**
  - `assert_eq`, `_create_entry`, `_load_dataset`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/visual7w_pointing_dataset.py
- **Classes:**
  - `Visual7wPointingDataset` (methods: __init__, _load_annotations, tokenize, tensorize, __getitem__, __len__)
- **Top-level functions:**
  - `iou`, `assert_eq`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/visual_entailment_dataset.py
- **Classes:**
  - `VisualEntailmentDataset` (methods: __init__, tokenize, tensorize, __getitem__, __len__)
- **Top-level functions:**
  - `assert_eq`, `_create_entry`, `_load_dataset`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/visual_genome_dataset.py
- **Classes:**
  - `GenomeQAClassificationDataset` (methods: __init__, tokenize, tensorize, __getitem__, __len__)
- **Top-level functions:**
  - `assert_eq`, `_create_entry`, `_load_dataset`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/vqa_dataset.py
- **Classes:**
  - `VQAClassificationDataset` (methods: __init__, tokenize, tensorize, __getitem__, __len__)
- **Top-level functions:**
  - `assert_eq`, `_create_entry`, `_load_dataset`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/datasets/vqa_mc_dataset.py
- **Classes:**
  - `VQAMultipleChoiceDataset` (methods: __init__, _truncate_seq_pair, tokenize, tensorize, __getitem__, __len__)
- **Top-level functions:**
  - `assert_eq`, `_create_entry`, `_load_dataset`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/optimization.py
- **Classes:**
  - `RAdam` (methods: __init__, __setstate__, step)
  - `PlainRAdam` (methods: __init__, __setstate__, step)

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/task_utils.py
- **Top-level functions:**
  - `ForwardModelsVal`, `ForwardModelsTrain`, `LoadLosses`, `LoadDatasets`, `LoadDatasetEval`, `compute_score_with_logits`, `EvaluatingModel`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/utils.py
- **Classes:**
  - `MultiTaskStopOnPlateau` (methods: __init__, _reset, step, in_cooldown, _cmp, _init_is_better, _init_continue_is_better)
  - `tbLogger` (methods: __init__, __getstate__, __setstate__, txt_close, linePlot, step_train, step_train_CC, step_val, step_val_CC, showLossValAll, getValScore, showLossVal, showLossTrain, showLossValCC, showLossTrainCC)
  - `PreTrainedModel` (methods: __init__, _get_resized_embeddings, _tie_or_clone_weights, resize_token_embeddings, prune_heads, save_pretrained, from_pretrained)
- **Top-level functions:**
  - `url_to_filename`, `filename_to_url`, `cached_path`, `split_s3_path`, `s3_request`, `s3_etag`, `s3_get`, `http_get`, `get_from_cache`, `read_set_from_file`, `get_file_extension`

### server/evaluation/datasets/raw/multimodalqa/deps/vilbert-multi-task/vilbert/vilbert.py
- **Classes:**
  - `GeLU` (methods: __init__, forward)
  - `BertConfig` (methods: __init__, from_dict, from_json_file, __repr__, to_dict, to_json_string)
  - `BertEmbeddings` (methods: __init__, forward)
  - `RobertaEmbeddings` (methods: __init__, forward)
  - `BertSelfAttention` (methods: __init__, transpose_for_scores, forward)
  - `BertSelfOutput` (methods: __init__, forward)
  - `BertAttention` (methods: __init__, forward)
  - `BertIntermediate` (methods: __init__, forward)
  - `BertOutput` (methods: __init__, forward)
  - `BertLayer` (methods: __init__, forward)
  - `BertImageSelfAttention` (methods: __init__, transpose_for_scores, forward)
  - `BertImageSelfOutput` (methods: __init__, forward)
  - `BertImageAttention` (methods: __init__, forward)
  - `BertImageIntermediate` (methods: __init__, forward)
  - `BertImageOutput` (methods: __init__, forward)
  - `BertImageLayer` (methods: __init__, forward)
  - `BertBiAttention` (methods: __init__, transpose_for_scores, forward)
  - `BertBiOutput` (methods: __init__, forward)
  - `BertConnectionLayer` (methods: __init__, forward)
  - `BertEncoder` (methods: __init__, forward)
  - `BertTextPooler` (methods: __init__, forward)
  - `BertImagePooler` (methods: __init__, forward)
  - `BertPredictionHeadTransform` (methods: __init__, forward)
  - `BertImgPredictionHeadTransform` (methods: __init__, forward)
  - `BertLMPredictionHead` (methods: __init__, forward)
  - `BertOnlyMLMHead` (methods: __init__, forward)
  - `BertOnlyNSPHead` (methods: __init__, forward)
  - `BertPreTrainingHeads` (methods: __init__, forward)
  - `BertImagePredictionHead` (methods: __init__, forward)
  - `BertPreTrainedModel` (methods: __init__, init_weights)
  - `BertModel` (methods: __init__, forward)
  - `BertImageEmbeddings` (methods: __init__, forward)
  - `BertForMultiModalPreTraining` (methods: __init__, tie_weights, forward)
  - `VILBertForVLTasks` (methods: __init__, tie_weights, forward)
  - `SimpleClassifier` (methods: __init__, forward)
- **Top-level functions:**
  - `load_tf_weights_in_bert`, `gelu`, `swish`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/create_json.py
- Unable to parse: SyntaxError

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/demo/predictor.py
- **Classes:**
  - `COCODemo` (methods: __init__, build_transform, run_on_opencv_image, compute_prediction, select_top_predictions, compute_colors_for_labels, overlay_boxes, overlay_mask, create_mask_montage, overlay_class_names)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/demo/webcam.py
- **Top-level functions:**
  - `main`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/docker/docker-jupyter/jupyter_notebook_config.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/config/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/config/defaults.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/config/paths_catalog.py
- **Classes:**
  - `DatasetCatalog` (methods: get)
  - `ModelCatalog` (methods: get, get_c2_imagenet_pretrained, get_c2_detectron_12_2017_baselines)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/engine/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/engine/inference.py
- **Top-level functions:**
  - `process_feature_extraction`, `compute_on_dataset`, `_accumulate_predictions_from_multiple_gpus`, `inference`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/engine/trainer.py
- **Top-level functions:**
  - `reduce_loss_dict`, `do_train`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/layers/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/layers/_utils.py
- **Top-level functions:**
  - `_load_C_extensions`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/layers/batch_norm.py
- **Classes:**
  - `FrozenBatchNorm2d` (methods: __init__, forward)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/layers/misc.py
- **Classes:**
  - `_NewEmptyTensorOp` (methods: forward, backward)
  - `Conv2d` (methods: forward)
  - `ConvTranspose2d` (methods: forward)
- **Top-level functions:**
  - `interpolate`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/layers/nms.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/layers/roi_align.py
- **Classes:**
  - `_ROIAlign` (methods: forward, backward)
  - `ROIAlign` (methods: __init__, forward, __repr__)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/layers/roi_pool.py
- **Classes:**
  - `_ROIPool` (methods: forward, backward)
  - `ROIPool` (methods: __init__, forward, __repr__)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/layers/smooth_l1_loss.py
- **Top-level functions:**
  - `smooth_l1_loss`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/backbone/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/backbone/backbone.py
- **Top-level functions:**
  - `build_resnet_backbone`, `build_resnet_fpn_backbone`, `build_backbone`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/backbone/fpn.py
- **Classes:**
  - `FPN` (methods: __init__, forward)
  - `LastLevelMaxPool` (methods: forward)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/backbone/resnet.py
- **Classes:**
  - `ResNet` (methods: __init__, _freeze_backbone, forward)
  - `ResNetHead` (methods: __init__, forward)
  - `BottleneckWithFixedBatchNorm` (methods: __init__, forward)
  - `StemWithFixedBatchNorm` (methods: __init__, forward)
- **Top-level functions:**
  - `_make_stage`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/balanced_positive_negative_sampler.py
- **Classes:**
  - `BalancedPositiveNegativeSampler` (methods: __init__, __call__)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/box_coder.py
- **Classes:**
  - `BoxCoder` (methods: __init__, encode, decode)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/detector/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/detector/detectors.py
- **Top-level functions:**
  - `build_detection_model`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/detector/generalized_rcnn.py
- **Classes:**
  - `GeneralizedRCNN` (methods: __init__, forward)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/matcher.py
- **Classes:**
  - `Matcher` (methods: __init__, __call__, set_low_quality_matches_)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/poolers.py
- **Classes:**
  - `LevelMapper` (methods: __init__, __call__)
  - `Pooler` (methods: __init__, convert_to_roi_format, forward)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/registry.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/roi_heads/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/roi_heads/box_head/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/roi_heads/box_head/box_head.py
- **Classes:**
  - `ROIBoxHead` (methods: __init__, forward)
- **Top-level functions:**
  - `build_roi_box_head`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/roi_heads/box_head/inference.py
- **Classes:**
  - `PostProcessor` (methods: __init__, forward, prepare_boxlist, filter_results)
- **Top-level functions:**
  - `make_roi_box_post_processor`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/roi_heads/box_head/loss.py
- **Classes:**
  - `FastRCNNLossComputation` (methods: __init__, match_targets_to_proposals, prepare_targets, subsample, __call__)
- **Top-level functions:**
  - `make_roi_box_loss_evaluator`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/roi_heads/box_head/roi_box_feature_extractors.py
- **Classes:**
  - `ResNet50Conv5ROIFeatureExtractor` (methods: __init__, forward)
  - `FPN2MLPFeatureExtractor` (methods: __init__, forward)
- **Top-level functions:**
  - `make_roi_box_feature_extractor`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/roi_heads/box_head/roi_box_predictors.py
- **Classes:**
  - `FastRCNNPredictor` (methods: __init__, forward)
  - `FPNPredictor` (methods: __init__, forward)
- **Top-level functions:**
  - `make_roi_box_predictor`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/roi_heads/mask_head/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/roi_heads/mask_head/inference.py
- **Classes:**
  - `MaskPostProcessor` (methods: __init__, forward)
  - `MaskPostProcessorCOCOFormat` (methods: forward)
  - `Masker` (methods: __init__, forward_single_image, __call__)
- **Top-level functions:**
  - `expand_boxes`, `expand_masks`, `paste_mask_in_image`, `make_roi_mask_post_processor`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/roi_heads/mask_head/loss.py
- **Classes:**
  - `MaskRCNNLossComputation` (methods: __init__, match_targets_to_proposals, prepare_targets, __call__)
- **Top-level functions:**
  - `project_masks_on_boxes`, `make_roi_mask_loss_evaluator`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/roi_heads/mask_head/mask_head.py
- **Classes:**
  - `ROIMaskHead` (methods: __init__, forward)
- **Top-level functions:**
  - `keep_only_positive_boxes`, `build_roi_mask_head`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/roi_heads/mask_head/roi_mask_feature_extractors.py
- **Classes:**
  - `MaskRCNNFPNFeatureExtractor` (methods: __init__, forward)
- **Top-level functions:**
  - `make_roi_mask_feature_extractor`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/roi_heads/mask_head/roi_mask_predictors.py
- **Classes:**
  - `MaskRCNNC4Predictor` (methods: __init__, forward)
- **Top-level functions:**
  - `make_roi_mask_predictor`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/roi_heads/roi_heads.py
- **Classes:**
  - `CombinedROIHeads` (methods: __init__, forward)
- **Top-level functions:**
  - `build_roi_heads`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/rpn/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/rpn/anchor_generator.py
- **Classes:**
  - `BufferList` (methods: __init__, extend, __len__, __iter__)
  - `AnchorGenerator` (methods: __init__, num_anchors_per_location, grid_anchors, add_visibility_to, forward)
- **Top-level functions:**
  - `make_anchor_generator`, `generate_anchors`, `_generate_anchors`, `_whctrs`, `_mkanchors`, `_ratio_enum`, `_scale_enum`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/rpn/inference.py
- **Classes:**
  - `RPNPostProcessor` (methods: __init__, add_gt_proposals, forward_for_single_feature_map, forward, select_over_all_levels)
- **Top-level functions:**
  - `make_rpn_postprocessor`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/rpn/loss.py
- **Classes:**
  - `RPNLossComputation` (methods: __init__, match_targets_to_anchors, prepare_targets, __call__)
- **Top-level functions:**
  - `make_rpn_loss_evaluator`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/rpn/rpn.py
- **Classes:**
  - `RPNHead` (methods: __init__, forward)
  - `RPNModule` (methods: __init__, forward, _forward_train, _forward_test)
- **Top-level functions:**
  - `build_rpn`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/modeling/utils.py
- **Top-level functions:**
  - `cat`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/solver/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/solver/build.py
- **Top-level functions:**
  - `make_optimizer`, `make_lr_scheduler`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/solver/lr_scheduler.py
- **Classes:**
  - `WarmupMultiStepLR` (methods: __init__, get_lr)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/structures/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/structures/bounding_box.py
- **Classes:**
  - `BoxList` (methods: __init__, add_field, get_field, has_field, fields, _copy_extra_fields, convert, _split_into_xyxy, resize, transpose, crop, to, __getitem__, __len__, clip_to_image, area, copy_with_fields, __repr__)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/structures/boxlist_ops.py
- **Top-level functions:**
  - `boxlist_nms`, `remove_small_boxes`, `boxlist_iou`, `_cat`, `cat_boxlist`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/structures/image_list.py
- **Classes:**
  - `ImageList` (methods: __init__, to)
- **Top-level functions:**
  - `to_image_list`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/structures/segmentation_mask.py
- **Classes:**
  - `Mask` (methods: __init__, transpose, crop, resize)
  - `Polygons` (methods: __init__, transpose, crop, resize, convert, __repr__)
  - `SegmentationMask` (methods: __init__, transpose, crop, resize, to, __getitem__, __iter__, __repr__)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/utils/__init__.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/utils/c2_model_loading.py
- **Top-level functions:**
  - `_rename_basic_resnet_weights`, `_rename_fpn_weights`, `_rename_weights_for_resnet`, `_load_c2_pickled_weights`, `load_resnet_c2_format`, `load_c2_format`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/utils/checkpoint.py
- **Classes:**
  - `Checkpointer` (methods: __init__, save, load, has_checkpoint, get_checkpoint_file, tag_last_checkpoint, _load_file, _load_model)
  - `DetectronCheckpointer` (methods: __init__, _load_file)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/utils/collect_env.py
- **Top-level functions:**
  - `get_pil_version`, `collect_env_info`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/utils/comm.py
- **Top-level functions:**
  - `get_world_size`, `get_rank`, `is_main_process`, `synchronize`, `_encode`, `_decode`, `scatter_gather`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/utils/env.py
- **Top-level functions:**
  - `setup_environment`, `setup_custom_environment`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/utils/imports.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/utils/logger.py
- **Top-level functions:**
  - `setup_logger`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/utils/metric_logger.py
- **Classes:**
  - `SmoothedValue` (methods: __init__, update, median, avg, global_avg)
  - `MetricLogger` (methods: __init__, update, __getattr__, __str__)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/utils/miscellaneous.py
- **Top-level functions:**
  - `mkdir`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/utils/model_serialization.py
- **Top-level functions:**
  - `align_and_update_state_dicts`, `strip_prefix_if_present`, `load_state_dict`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/utils/model_zoo.py
- **Top-level functions:**
  - `cache_url`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/maskrcnn_benchmark/utils/registry.py
- **Classes:**
  - `Registry` (methods: __init__, register)
- **Top-level functions:**
  - `_register_generic`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/setup.py
- **Top-level functions:**
  - `get_extensions`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/tests/checkpoint.py
- **Classes:**
  - `TestCheckpointer` (methods: create_model, create_complex_model, test_from_last_checkpoint_model, test_from_name_file_model, test_complex_model_loaded)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/tests/test_data_samplers.py
- **Classes:**
  - `SubsetSampler` (methods: __init__, __iter__, __len__)
  - `TestGroupedBatchSampler` (methods: test_respect_order_simple, test_respect_order, test_respect_order_drop_uneven, test_subset_sampler, test_permute_subset_sampler, test_permute_subset_sampler_drop_uneven, test_len)
  - `TestIterationBasedBatchSampler` (methods: test_number_of_iters_and_elements)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/tests/test_metric_logger.py
- **Classes:**
  - `TestMetricLogger` (methods: test_update, test_no_attr)

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/tools/c2_to_pt.py
- No top-level classes or functions.

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/tools/cityscapes/convert_cityscapes_to_coco.py
- **Top-level functions:**
  - `parse_args`, `convert_coco_stuff_mat`, `getLabelID`, `convert_cityscapes_instance_only`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/tools/cityscapes/instances2dict_with_polygons.py
- **Top-level functions:**
  - `instances2dict_with_polygons`, `main`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/tools/extract_vqa_feat.py
- **Top-level functions:**
  - `main`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/tools/test_net.py
- **Top-level functions:**
  - `main`

### server/evaluation/datasets/raw/multimodalqa/deps/vqa-maskrcnn-benchmark/tools/train_net.py
- **Top-level functions:**
  - `train`, `test`, `main`

### server/evaluation/datasets/raw/ragtruth/baseline/dataset.py
- **Classes:**
  - `CaseDetectDataset` (methods: __init__, __len__, __getitem__)
- **Top-level functions:**
  - `process_dialog`, `process_dialog_to_single_turn`

### server/evaluation/datasets/raw/ragtruth/baseline/predict_and_evaluate.py
- **Top-level functions:**
  - `generate_response`, `main`

### server/evaluation/datasets/raw/ragtruth/baseline/prepare_dataset.py
- **Top-level functions:**
  - `get_json_data`, `read_ragtruth_split`, `get_id`, `get_data`

### server/evaluation/datasets/raw/ragtruth/baseline/train.py
- **Classes:**
  - `ModelArguments`
  - `DataArguments`
  - `TrainingArguments`
  - `ProfCallback` (methods: __init__, on_step_end)
- **Top-level functions:**
  - `merge_dataclasses`, `main`

### server/evaluation/full_flow_55_api_probe.py
- **Top-level functions:**
  - `_foreign_user`, `run`, `parse_args`

### server/evaluation/full_flow_55_learning_probe.py
- **Top-level functions:**
  - `run`, `parse_args`

### server/evaluation/group_research_browser_fixture.py
- **Top-level functions:**
  - `bootstrap`

### server/evaluation/huhuhu_workspace_acceptance.py
- **Classes:**
  - `HuhuhuAcceptance` (methods: room, setup, source_case, notebook_case, team_case, prose_overlap, budget_cases, continue_budget_room, run)
- **Top-level functions:**
  - `digest`, `protected_snapshot`, `main`

### server/evaluation/internet_course_e2e.py
- **Top-level functions:**
  - `_save_checkpoint`, `_new_conversation`, `_actionable_steps`, `_run_turn`, `_cases`, `run`, `parse_args`

### server/evaluation/learning_decision_benchmark.py
- **Top-level functions:**
  - `write_json`, `prepare`, `load_rows`, `student_split`, `history_features`, `binary_metrics`, `learner_interval`, `scenario_cases`, `agent_decision`, `llm_action`, `run`

### server/evaluation/learning_planner_smoke.py
- **Top-level functions:**
  - `main`

### server/evaluation/lesson_art_direction_probe.py
- **Classes:**
  - `SampleSession` (methods: refresh, commit, rollback)
- **Top-level functions:**
  - `run`

### server/evaluation/lesson_video_shot_smoke.py
- **Classes:**
  - `SmokeSession` (methods: commit, refresh)
- **Top-level functions:**
  - `main`

### server/evaluation/live_auth_browser_probe_20261019.py
- **Classes:**
  - `Probe` (methods: __init__, record, skip, request, pair)
  - `ProbeTests` (methods: test_no_mutation_outside_auth, test_error_body_and_request_secrets_not_recorded, test_422_does_not_pass_acl, test_local_origin_only)
- **Top-level functions:**
  - `local_url`, `metadata`, `verify_foreign`, `browser_evidence`, `run`

### server/evaluation/metrics.py
- **Top-level functions:**
  - `_tokens`, `exact_match`, `token_f1`, `_source_matches`, `_locator_matches`, `_maximum_locator_matches`, `citation_scores`, `_percentile`, `aggregate_metrics`

### server/evaluation/model_comparison.py
- **Top-level functions:**
  - `summarize_run`, `compare`, `main`

### server/evaluation/multimodalqa_scoring.py
- **Top-level functions:**
  - `_load_module`, `official_mmqa_scores`, `main`

### server/evaluation/notebook_assistant_http_smoke.py
- **Classes:**
  - `NotebookSmoke` (methods: agents, source_policy)
- **Top-level functions:**
  - `main`

### server/evaluation/personal_settings_smoke.py
- **Top-level functions:**
  - `main`

### server/evaluation/prepare_public_benchmarks.py
- **Top-level functions:**
  - `_jsonl`, `_sha256`, `_git_revision`, `_file`, `multimodalqa_manifest`, `ragtruth_manifest`, `main`

### server/evaluation/product_acceptance_round.py
- **Classes:**
  - `AcceptanceProbe` (methods: __init__, record, request, account, workspace, auth_checks, acl_checks, identity_checks, workspace_checks, category_checks, input_checks, category_family_checks, save)
- **Top-level functions:**
  - `write_json`, `preflight`, `run`

### server/evaluation/public_dataset_pilot.py
- **Top-level functions:**
  - `_snapshot`, `_jsonl`, `_tokens`, `_table_text`, `_bm25_scores`, `_rank`, `_rrf`, `_weighted_rrf`, `_retrieval_metrics`, `_candidate_image_paths`, `run_multimodalqa`, `_binary_metrics`, `_unsupported_factual_claims`, `run_ragtruth`, `main`

### server/evaluation/ragtruth_locked_check.py
- **Top-level functions:**
  - `select_cases`, `run`

### server/evaluation/research_audit.py
- **Top-level functions:**
  - `paired_bootstrap`, `retrieval_analysis`, `critic_analysis`, `write_blind_review`, `score_blind_review`, `write_ai_review`, `write_chat_review`, `main`

### server/evaluation/response_actions_http_smoke.py
- **Classes:**
  - `ResponseActionsSmoke` (methods: agents, source_policy)

### server/evaluation/results/unified_chat_20261102/docs_followup_v1/verify_docs.py
- **Top-level functions:**
  - `hashes`

### server/evaluation/results/unified_chat_20261102/render_previews.py
- No top-level classes or functions.

### server/evaluation/results/unified_chat_20261102/run_tests.py
- **Top-level functions:**
  - `hashes`

### server/evaluation/runner.py
- **Top-level functions:**
  - `_is_refusal`, `_cited_source_numbers`, `_select_numbered_citations`, `_sha256`, `_git_commit`, `_source_fingerprint`, `_workflow_version`, `_agentic_budget`, `_load_cases`, `_validated_cases`, `_citation`, `_set_provider_scope`, `_generate_baseline`, `_run_agentic`, `run`, `parse_args`
- **Purpose:** runs B0-B3/P0-P3 on the same locked JSONL split and writes predictions, metrics and reproducibility provenance; support is not evidence of scientific superiority.

### server/evaluation/schema.py
- **Classes:**
  - `GoldEvidenceLocator`
  - `BenchmarkCase` (methods: validate_answerability)
  - `PredictionCitation`
  - `BenchmarkPrediction`
  - `EvaluationRunProvenance`
  - `EvaluationMetrics`

### server/evaluation/scoped_context_acceptance.py
- **Classes:**
  - `ScopedAcceptance` (methods: snapshot, lifecycle, run)

### server/evaluation/seed_agent_review_database.py
- **Top-level functions:**
  - `main`

### server/evaluation/seed_learning_ui_demo.py
- **Top-level functions:**
  - `seed`

### server/evaluation/source_policy_http_smoke.py
- **Classes:**
  - `SourcePolicySmoke` (methods: agents, source_policy)
- **Top-level functions:**
  - `main`

### server/evaluation/study_all_types_e2e.py
- **Top-level functions:**
  - `source_fingerprint`, `run`, `parse_args`

### server/evaluation/study_media_export_e2e.py
- **Top-level functions:**
  - `run`, `parse_args`

### server/evaluation/surface_regression.py
- **Classes:**
  - `FrozenManifest` (methods: validate_identifiers)
  - `RubricGrades`
  - `SurfaceReceipt` (methods: grading_requires_provenance)
- **Top-level functions:**
  - `evaluate_surface_receipts`, `_strict_json`, `main`

### server/evaluation/team_activity_http_smoke.py
- **Classes:**
  - `TeamActivitySmoke` (methods: agents, request)

### server/evaluation/upload_chat_e2e.py
- **Top-level functions:**
  - `_fixture_paths`, `_auth`, `_refresh_auth`, `_upload_files`, `_active_job_count`, `_wait_for_ingestion`, `_parse_sse`, `_answer`, `_run_chat_case`, `_database_audit`, `run`, `parse_args`

### server/scripts/admin/backfill_document_checksums.py
- **Top-level functions:**
  - `backfill`, `main`

### server/scripts/admin/check_docs.py
- **Top-level functions:**
  - `check`

### server/scripts/admin/check_users.py
- **Top-level functions:**
  - `check`

### server/scripts/admin/requeue_stuck.py
- **Top-level functions:**
  - `requeue_stuck_documents`

### server/scripts/backfill_multimodal_indexes.py
- **Top-level functions:**
  - `_sync_url`, `_candidate_versions`, `_repair_stuck_backfill_documents`, `queue_backfill`, `main`

### server/scripts/backfill_workspace_graph.py
- **Top-level functions:**
  - `_sync_database_url`, `enqueue_backfill`, `main`
- **Purpose:** dry-run or enqueue idempotent workspace-scoped Graph RAG enrichment for existing latest document versions.

### server/scripts/bootstrap_agent_test_database.py
- **Top-level functions:**
  - `bootstrap`
- **Test helper only:** refuses non-`agent_review_*` databases; creates synthetic legacy-fixture scope, never serving data or provider calls.

### server/scripts/cloudcode/add_cloudcode_account.py
- **Top-level functions:**
  - `add_account_interactive`, `list_accounts`, `remove_account`, `main`

### server/scripts/cloudcode/check_cloudcode_accounts.py
- **Top-level functions:**
  - `check_accounts`, `test_account`, `refresh_quotas`, `main`

### server/scripts/db/check_messages.py
- **Top-level functions:**
  - `check_serialization`

### server/scripts/db/check_table.py
- **Top-level functions:**
  - `check_table`

### server/scripts/db/ensure_tables.py
- **Top-level functions:**
  - `check_table_exists`, `ensure_tables`

### server/scripts/db/fix_db_transaction.py
- **Top-level functions:**
  - `main`

### server/scripts/db/reset_db.py
- **Top-level functions:**
  - `reset_db`

### server/scripts/db/run_migration.py
- No top-level classes or functions.

### server/scripts/db/seed_user.py
- **Top-level functions:**
  - `seed`

### server/scripts/debug/verify_system.py
- **Top-level functions:**
  - `test_all`

### server/scripts/memori/check_facts_and_triples.py
- **Top-level functions:**
  - `check_entity_memory`, `list_all_entities`, `main`

### server/scripts/memori/check_memori.py
- **Top-level functions:**
  - `main`

### server/scripts/memori/extract_triples_from_existing_facts.py
- **Top-level functions:**
  - `extract_triples_for_entity`, `extract_all_entities`, `main`

### server/scripts/memori/resolve_entities.py
- **Top-level functions:**
  - `resolve_entity`, `list_entities`, `main`

### server/scripts/memori/validate_triples.py
- **Top-level functions:**
  - `validate_entity_triples`, `main`

### server/scripts/query_triples.py
- **Top-level functions:**
  - `main`

### server/scripts/regenerate_embeddings.py
- **Top-level functions:**
  - `regenerate_embeddings`, `show_stats`

### server/start_server.py
- No top-level classes or functions.

### server/tests/agentic/__init__.py
- No top-level classes or functions.

### server/tests/agentic/actor_wait_worker_fixture.py
- **Top-level functions:**
  - `scope`, `main`

### server/tests/agentic/test_action_policy.py
- **Top-level functions:**
  - `tool`, `test_notebook_cannot_execute_side_effects_even_if_a_tool_is_registered`, `test_group_never_unions_peer_grants_or_accepts_a_client_surface_override`, `test_notebook_only_the_explicit_source_adapter_is_allowed`

### server/tests/agentic/test_actor_actions_http.py
- **Top-level functions:**
  - `test_study_dispatch_observes_only_committed_message_and_edit_branch`

### server/tests/agentic/test_actor_approval.py
- **Top-level functions:**
  - `waiting_approval`, `decision`, `test_approval_resumes_same_actor_and_prepares_one_job_only_after_approve`, `test_rejection_blocks_changed_payload_and_does_not_create_job`, `test_approval_checks_payload_scope_sources_and_lifecycle_before_queue`, `test_decision_endpoint_owner_only_no_store_and_no_client_payload`, `test_approval_cannot_enable_other_tools`, `test_change_after_approval_stops_before_tool_or_model`, `test_approval_binds_public_contract_and_ttl_without_allowing_text_reply`

### server/tests/agentic/test_actor_image_generation.py
- **Top-level functions:**
  - `setup`, `images`, `execute`, `test_actual_image_action_preserves_actor_and_publishes_persisted_pixels`, `test_same_request_nonce_replays_completed_image_without_second_charge`, `test_image_failures_do_not_publish_or_automatically_retry`, `test_same_nonce_different_prompt_is_conflict_not_another_generation`, `test_generated_image_publication_rechecks_artifact_receipt`, `test_real_pipeline_image_action_checks_actual_recipient_not_peer_grants`

### server/tests/agentic/test_actor_lifecycle.py
- **Top-level functions:**
  - `test_peer_response_rechecks_revoked_membership_before_publication`, `test_stop_freezes_root_checkpoints_even_with_current_state_version`, `test_stop_between_child_admission_and_first_checkpoint_finds_child`, `test_interrupted_actor_root_is_never_queued_as_fixed_dag`, `test_stop_during_provider_fences_late_file_and_publication`, `test_stop_after_draft_before_finalizer_rejects_cached_session_result`, `test_stop_is_atomic_idempotent_and_cannot_overwrite_completed`, `test_control_api_owner_acl_cursor_and_no_private_snapshot`, `test_stop_run_erased_after_authorization_is_404`, `test_stop_rechecks_access_after_initial_authorization`, `test_stop_cannot_substitute_owner_after_run_authorization`, `test_stop_holds_membership_until_its_ack_commits`

### server/tests/agentic/test_actor_study.py
- **Top-level functions:**
  - `setup`, `action`, `run`, `test_study_job_and_answer_publish_atomically_once_without_early_dispatch`, `test_study_needs_actual_grant_explicit_current_command_and_sources`, `test_prepared_study_cannot_publish_after_scope_or_receipt_change`, `test_repeated_study_preparation_creates_one_job`, `test_edit_study_job_rolls_back_with_answer`, `test_same_nonce_across_roots_reuses_durable_job`, `test_failed_peer_preparation_never_queues_study_or_poison_root`

### server/tests/agentic/test_actor_vision.py
- **Top-level functions:**
  - `direct`, `critic`, `execute`, `test_send_edit_accept_media_but_not_malformed_images`, `test_vision_real_actor_critic_and_publication_preserve_identity_without_raw_checkpoint`, `test_vision_failure_never_publishes_draft_or_falls_back_to_chat`, `test_finalizer_rechecks_attachment_and_grant`, `test_group_ungranted_peer_gets_public_contribution_not_image_bytes`, `test_chat_pipeline_routes_image_to_actual_agent_not_standard_vision`, `test_repeat_image_tool_reuses_observation_not_another_provider_call`, `test_vision_observed_provider_overspend_cannot_publish`, `test_pipeline_media_rejection_precedes_user_persistence_and_provider`, `test_vision_edit_finalization_stays_staged_and_rollback_preserves_old_branch`, `test_real_edit_endpoint_commits_image_and_branch_together_or_preserves_both`

### server/tests/agentic/test_actor_wait.py
- **Top-level functions:**
  - `no_provider_scope`, `waiting`, `reply`, `test_wait_closes_request_then_new_worker_resumes_same_actor_and_budget`, `test_reply_idempotency_and_revision_conflicts`, `test_pending_reply_rechecks_question_scope_and_checkpoint`, `test_stale_worker_and_old_publication_cannot_act_after_reply`, `test_wait_endpoint_owner_only_metadata_and_no_store`, `test_queued_delivery_survives_broker_failure_and_is_not_legacy_recovery`, `test_claim_is_exclusive_and_dead_worker_is_not_replayed`, `test_wait_expiry_closes_children_without_ai`, `test_second_question_has_new_revision_and_does_not_accept_old_reply`, `test_revoked_or_modified_reply_stops_before_provider`, `test_exhausted_budget_is_not_reset_on_resume`, `test_fresh_subprocess_can_resume_committed_wait`, `test_completed_team_tasks_are_restored_without_replaying_workers`, `test_runtime_upgrade_fences_checkpoint_instead_of_silent_replay`, `test_unsafe_reply_is_not_saved_or_dispatched`, `test_new_turn_retires_old_wait_once_without_replaying_actor`, `test_closed_wait_purges_private_checkpoint_and_updates_history_atomically`, `test_accepted_reply_is_not_superseded_by_its_own_user_message`, `test_terminal_wait_projection_rolls_back_with_root_and_outbox`

### server/tests/agentic/test_actor_workspace.py
- **Top-level functions:**
  - `setup`, `invoke`, `draft`, `test_exact_source_order_latest_version_pagination_and_canonical_evidence`, `test_sources_never_escape_selection_or_workspace`, `test_source_read_changes_fence_even_uncited_context_and_cache`, `test_source_tool_rejects_paths_ranges_and_client_scope`, `test_file_list_search_read_are_public_room_scoped_and_not_evidence`, `test_file_changed_or_branch_removed_blocks_publication`, `test_edit_cannot_read_file_from_future_branch`, `test_actor_can_create_inspect_and_review_real_file_without_raw_read_replay`, `test_no_grant_and_empty_selection_hide_or_deny_tools`, `test_json_schema_integral_numbers_work_for_every_pagination_tool`, `test_actor_exact_read_reaches_claim_gate_and_real_chunk_citation`, `test_file_read_dependency_is_shared_to_root_and_blocks_finalizer_after_change`, `test_publication_read_locks_hold_concurrent_change_until_commit`, `test_group_member_reads_public_file_without_sharing_private_tool_history`

### server/tests/agentic/test_agent_definitions.py
- **Top-level functions:**
  - `agent_scope`, `body`, `create`, `test_crud_retry_revision_clone_soft_delete_and_history`, `test_owner_private_scopes_roles_and_revocation`, `test_membership_public_identity_cas_disabled_and_deleted`, `test_simultaneous_create_and_revision_update_are_serialized`, `test_catalog_model_scope_and_invalid_manual_selections`, `test_model_discovery_uses_authenticated_user_and_filters_image_models`, `test_saved_manual_model_survives_quota_loss_and_create_retry`, `test_database_revisions_immutable_and_tenant_foreign_keys`, `test_strict_configuration_schema`

### server/tests/agentic/test_agent_directory_skills.py
- **Top-level functions:**
  - `test_skill_package_rejects_invalid_or_executable_metadata`, `test_builtins_are_real_markdown_packages_with_content_hashes`, `test_skill_crud_revision_acl_retry_catalog_and_snapshot`, `test_group_directory_creation_is_atomic_private_and_retryable`, `test_personal_chat_targets_exact_owned_agent_without_group`, `test_custom_markdown_reaches_runtime_not_public_metadata`

### server/tests/agentic/test_agent_groups.py
- **Top-level functions:**
  - `room`, `fake_provider`, `test_private_resource_validation`, `test_group_config_is_strict`, `test_assignment_limit_is_not_the_concurrency_limit_or_a_migration`, `test_group_admission_owner_acl_and_cas`, `test_group_current_scope_is_rechecked`, `test_real_peer_question_and_final_publication_with_private_memory_isolation`, `test_forged_handoff_is_not_a_model_call`, `test_no_evidence_does_not_force_source_only_and_fake_citation_fails`, `test_revocation_after_generation_blocks_atomic_publication`, `test_pipeline_routes_configured_group_without_explicit_mode`, `test_bound_documents_cannot_cross_workspace`, `test_group_citations_require_scoped_retrieval_and_claim_verification`, `test_group_budget_is_shared_not_reset_per_agent`, `test_coordinator_finishing_early_still_searches_original_request`, `test_focused_research_is_scoped_deduplicated_and_bounded`, `test_retrieval_outage_is_not_silently_reported_as_missing_evidence`, `test_explicit_source_constraint_can_publish_honest_missing_source_limitation`, `test_incidental_source_citation_cannot_bypass_answer_review`, `test_plain_provider_reply_gets_one_typed_repair_within_original_budget`

### server/tests/agentic/test_agent_identity_skills_v3.py
- **Top-level functions:**
  - `avatar`, `test_avatar_rejects_active_remote_and_invalid_images`, `test_avatar_normalization_is_small_idempotent_and_strips_metadata`, `test_avatar_persists_clones_and_snapshot_prevents_forgery`, `test_history_is_owner_scoped_and_deleted_rooms_are_absent`, `test_new_skills_require_standard_names`, `test_legacy_skills_stay_readable_but_new_writes_are_standard`, `test_bound_skill_loads_on_demand_without_new_tool_grants`

### server/tests/agentic/test_agent_response_preferences.py
- **Top-level functions:**
  - `test_response_preferences_reject_free_form_directives`, `test_default_preferences_preserve_existing_behavior`, `test_preferences_persist_clone_snapshot_and_actor_context`, `test_group_appearance_persists_without_becoming_actor_prompt`

### server/tests/agentic/test_agent_runs_api.py
- **Top-level functions:**
  - `workspace_membership`, `_provenance`, `test_agent_run_trace_api_enforces_acl_and_event_cursor`, `test_run_owner_can_resolve_learning_decision_approval`

### server/tests/agentic/test_answer_assistance.py
- **Classes:**
  - `Executor` (methods: __init__, completion)
- **Top-level functions:**
  - `assist`, `test_safe_model_written_guidance_replaces_only_the_canned_limitation`, `test_partial_help_preserves_verified_fact_and_does_not_seed_citation_markers`, `test_independent_review_must_accept_every_dimension`, `test_uncited_help_cannot_add_or_launder_source_markers`, `test_assistance_cannot_restore_an_unproved_corpus_audit`, `test_boundary_repair_is_once_and_new_text_still_needs_independent_review`, `test_boundary_repair_cannot_spend_the_caller_step_reserve`, `test_compound_source_waivers_do_not_force_general_help_into_missing_sources`, `test_strict_source_and_reserved_capacity_never_call_model`, `test_provider_or_review_failure_cannot_publish_unreviewed_text`, `test_no_assistance_call_or_label_for_ordinary_background`, `test_explicit_unsafe_private_fact_is_rejected_not_accepted_as_general`, `test_last_resort_does_not_demand_an_upload_or_prescribe_a_lead_in`, `test_model_can_help_when_concept_is_missing_from_material`, `test_repetition_veto_even_when_reviewer_calls_candidate_useful`, `test_old_or_incomplete_review_contract_cannot_admit_assistance`

### server/tests/agentic/test_approval_contract.py
- **Top-level functions:**
  - `proposal`, `assert_no_job`, `test_bound_approval_is_public_expiring_and_execute_once_under_concurrency`, `test_payload_change_requires_new_approval`, `test_invalid_or_legacy_binding_never_executes`, `test_deleted_conversation_cannot_apply_approval`, `test_source_changes_require_fresh_approval`, `test_binding_is_idempotent_and_cannot_extend_expiry`, `test_approval_cannot_be_rebound_by_request_or_another_member`, `test_public_run_projection_enforces_owner_and_hides_private_state`

### server/tests/agentic/test_automatic_memory_proposals.py
- **Top-level functions:**
  - `scope_context`, `prepare`, `test_suggestion_is_pending_scoped_exact_quote_and_idempotent`, `test_no_implicit_grant_negated_transient_or_pii_proposal`, `test_group_suggestion_is_shared_scope_not_private_agent_memory`, `test_suggestion_rolls_back_with_uncommitted_answer`, `test_source_change_after_suggestion_prevents_approval`, `test_optional_memory_capacity_does_not_discard_successful_answer`, `test_stale_source_duplicate_is_not_reused_for_new_suggestion`

### server/tests/agentic/test_budget_continuation.py
- **Top-level functions:**
  - `partial_run`, `test_budget_handoff_publishes_once_and_new_user_turn_sees_only_public_work`, `test_other_failures_and_observed_overspend_are_not_masked_as_handoff`, `test_edit_handoff_stays_staged_and_rollback_leaves_no_published_message`, `test_handoff_revalidates_public_sources_stop_and_exchange_receipts`

### server/tests/agentic/test_chat_actor_context.py
- **Top-level functions:**
  - `message`, `test_group_peer_sees_public_branch_and_addressed_task_not_private_trace`, `test_private_actor_history_requires_surviving_published_parent`, `test_edit_missing_or_foreign_boundary_fails_before_provider`, `test_shared_context_helper_uses_same_edit_cutoff_as_actor`, `test_chat_and_actor_outputs_share_redaction_before_events_and_draft_storage`, `test_secret_only_response_is_redacted_without_needing_another_warning`

### server/tests/agentic/test_chat_citation_metadata.py
- **Top-level functions:**
  - `test_agent_citations_without_chunks_survive_message_reload`, `test_relational_citation_position_wins_over_metadata_fallback`, `test_sparse_agent_markers_are_remapped_to_dense_public_indices`

### server/tests/agentic/test_citation_markdown.py
- **Top-level functions:**
  - `test_code_links_and_escaped_text_are_preserved`, `test_rewrite_only_prose_and_keep_unicode_line_endings`, `test_invalid_prose_citation_remains_detectable`

### server/tests/agentic/test_contracts_router_budget.py
- **Top-level functions:**
  - `test_router_routes_complex_goals_and_honors_execution_choice`, `test_router_sends_personalized_learning_decisions_to_multi_agent`, `test_budget_hard_limits_are_enforced`, `test_budget_tracker_exposes_remaining_global_deadline`, `test_budget_tracker_caps_each_generation_by_remaining_output_tokens`, `test_budget_tracker_does_not_record_rejected_provider_input`, `test_budget_tracker_rejects_generation_before_projected_cost_overrun`, `test_tool_registry_reuses_result_for_same_idempotency_key`, `test_verification_contract_rejects_incomplete_action_payloads`, `test_release_gate_rejects_an_uncited_or_unverified_second_claim`, `test_p2_plan_cannot_truncate_the_verification_step`, `_registry_with_product_tools`, `test_p3_supervisor_builds_valid_parallel_dag_with_mandatory_critic`, `test_p3_plan_validator_rejects_cycles_and_unregistered_tools`, `test_conversation_history_is_context_not_factual_evidence`, `test_attached_image_becomes_scoped_evidence_without_persisting_raw_data`

### server/tests/agentic/test_direct_agent_dispatch.py
- **Top-level functions:**
  - `coordinator`, `test_direct_request_rejects_ambiguous_or_unsupported_input`, `test_dispatch_snapshot_is_private_and_scoped_to_owner`, `test_all_agent_roles_keep_their_configured_identity`, `test_dispatch_rechecks_revoke_and_snapshot_at_execution`, `test_direct_pipeline_allows_background_without_forcing_source_only`, `test_direct_supported_answer_uses_config_and_finalizer_rejects_removed_member`, `test_invalid_target_does_not_persist_a_turn`, `test_recovery_rejects_losing_or_replacing_private_agent_snapshot`

### server/tests/agentic/test_document_answer_repair.py
- **Top-level functions:**
  - `test_document_retry_is_bounded_and_never_publishes_unreviewed_content`

### server/tests/agentic/test_document_files.py
- **Top-level functions:**
  - `assert_file`, `test_real_unicode_files_reopen_and_preserve_data_without_macros`, `test_file_names_cannot_escape_or_spoof_native_type`, `test_only_explicit_single_format_creation_intent`, `test_render_bounds_no_remote_image_or_html_execution`, `file_scope`, `request_body`, `test_export_all_formats_download_native_and_retry_is_idempotent`, `test_other_owner_workspace_deleted_branch_reset_and_session_are_denied`, `test_export_rejects_client_content_code_and_wrong_scope_fields`, `test_auto_document_stage_flushes_only_and_rollback_erases_artifact`, `test_excel_multiple_tables_and_powerpoint_long_heading_preserve_content`, `test_group_member_tool_creates_real_file_and_download_requires_published_branch`, `test_old_markdown_grant_does_not_grant_office_or_peer_permission`, `test_json_file_current_direct_and_shared_queue_runtime`, `test_export_rechecks_citation_content_and_current_membership`, `test_render_timeout_is_explicit_and_never_creates_a_receipt`, `test_finalizer_auto_file_metadata_survives_reload_and_no_second_response`, `test_ordinary_chat_auto_files_follow_publication_and_cancel`, `test_failed_answer_never_calls_renderer_or_creates_file`, `test_file_library_filters_native_types_page_scope_pagination_and_owner`, `test_library_hides_invalid_history_and_download_export_recheck`, `test_library_never_lists_or_downloads_unpublished_legacy_agent_files`, `test_file_library_conversation_scope_excludes_other_rooms_and_notes`, `test_image_library_conversation_filter_keeps_owner_and_room_scope`, `test_agent_library_matches_actual_author_not_room_or_coordinator`, `test_agent_image_library_never_inherits_user_uploads_or_peer_images`

### server/tests/agentic/test_document_json.py
- **Top-level functions:**
  - `test_json_is_a_versioned_unicode_document_with_exact_markdown_and_typed_blocks`, `test_json_does_not_execute_fetch_or_guess_custom_data_schema`, `test_json_creation_requires_explicit_unambiguous_command`, `test_json_is_advertised_and_validated_without_a_new_grant_or_client_content`

### server/tests/agentic/test_evaluation_metrics.py
- **Top-level functions:**
  - `test_single_retriever_baselines_disable_native_and_other_channels`, `test_answer_and_citation_metrics_are_deterministic`, `test_citation_metric_distinguishes_bbox_and_modality`, `test_citation_metric_allows_prediction_to_have_more_locator_detail_than_gold`, `test_refusal_detection_is_consistent_for_vietnamese_and_english`, `test_baseline_citations_only_publish_sources_referenced_by_answer`, `test_unanswerable_cases_do_not_inflate_answer_or_citation_metrics`, `test_benchmark_validation_rejects_duplicate_case_ids`, `test_benchmark_validation_rejects_mixed_dataset_versions`, `test_benchmark_execution_gate_rejects_missing_runtime_scope`, `test_prediction_schema_accepts_learning_agent_variants`, `test_benchmark_execution_gate_rejects_template_rows`, `test_final_split_requires_opt_in_and_reviewed_checksum`, `test_final_run_rejects_auto_before_loading_services`, `test_evaluation_agentic_budget_matches_current_chat_settings`

### server/tests/agentic/test_evidence_and_critic.py
- **Top-level functions:**
  - `_evidence`, `test_evidence_merge_deduplicates_chunk_and_keeps_provenance`, `test_evidence_agent_selects_tools_from_goal_semantics`, `test_vietnamese_model_word_does_not_route_to_visual_retrieval`, `test_evidence_agent_distinguishes_table_output_from_source_table`, `test_evidence_agent_routes_explicit_spreadsheet_formats_to_table_channel`, `test_evidence_agent_uses_native_assets_only_for_explicit_multimodal_goal`, `test_time_budget_is_not_misrouted_as_audio_timestamp_search`, `test_semantic_tool_alias_executes_text_channels`, `test_retrieval_preserves_explicit_document_scope`, `test_evidence_agent_focuses_colon_led_concept_list_for_retrieval`, `test_evidence_agent_never_uses_prior_answer_list_as_current_retrieval_query`, `test_evidence_agent_keeps_normal_instruction_as_retrieval_query`, `test_coordinator_plan_exposes_the_goal_selected_evidence_strategy`, `test_critic_downgrades_supported_claim_without_evidence`, `test_critic_rejects_out_of_range_evidence_index`, `test_critic_normalizes_provider_scalar_collections_and_confidence_labels`, `test_critic_invalid_confidence_variants_fail_to_zero`, `test_critic_rejects_supported_claim_without_claim_text`, `test_claim_catalog_splits_contrasting_clauses_without_splitting_table_rows`, `test_claim_catalog_keeps_question_mark_inside_markdown_table_row`, `test_claim_catalog_keeps_short_cited_answers`, `test_short_cited_answers_still_require_claim_level_support`, `test_short_citation_without_text_or_valid_source_cannot_pass`, `test_compound_citation_markers_map_to_every_evidence_item`, `test_claim_catalog_classifies_plan_duration_and_profile_gap_safely`, `test_claim_catalog_treats_source_policy_and_future_personalization_as_limitations`, `test_claim_catalog_treats_runtime_source_gap_phrases_as_limitations`, `test_document_wide_absence_is_a_factual_claim_not_an_exempt_limitation`, `test_scoped_retrieval_gaps_remain_limitations`, `test_vietnamese_excerpt_gap_does_not_claim_global_document_absence`, `test_scoped_evidence_reference_does_not_exempt_a_negative_scientific_fact`, `test_refusing_to_assert_global_absence_is_itself_a_limitation`, `test_visual_identification_policy_is_a_recommendation_not_a_source_fact`, `test_claim_catalog_treats_runtime_partial_answer_gaps_as_limitations`, `test_claim_catalog_classifies_single_and_ranged_timed_activities_as_recommendations`, `test_claim_catalog_classifies_minute_first_schedule_as_recommendation`, `test_critic_does_not_refuse_grounded_table_with_provisional_plan`, `test_critic_accepts_when_typed_factual_contract_is_fully_supported`, `test_critic_treats_explicit_revised_answer_as_revision`, `test_critic_never_accepts_a_cited_limitation_as_a_factual_answer`, `test_mixed_table_row_keeps_its_facts_under_the_critic_gate`, `test_table_containing_only_cited_limitations_is_not_a_factual_answer`, `test_critic_keeps_bounded_recovery_for_limitation_only_draft`, `test_critic_extracts_json_after_provider_preamble_and_wrapper_object`, `test_critic_repairs_minor_json_syntax_but_typed_parser_remains_fail_closed`, `test_critic_retries_one_invalid_provider_contract_without_visual_payload`, `test_claim_gate_uses_stable_ids_instead_of_provider_paraphrase`, `test_citation_repair_preserves_semicolon_claim_boundaries_and_ids`, `test_critic_releases_supported_partial_answer_with_explicit_limits_and_advice`, `test_partial_answer_rebuilds_missing_inline_citations_and_drops_false_approval`, `test_verified_partial_release_does_not_rehash_normalized_markdown_table_claims`, `test_citation_repair_targets_each_repeated_claim_occurrence_once`, `test_markdown_table_header_is_not_treated_as_a_factual_claim`, `test_missing_source_definition_is_a_limitation_and_preserves_table_shape`, `test_citation_release_removes_unverified_extras_even_when_one_source_matches`, `test_table_partial_does_not_release_an_unverified_clause_in_a_supported_row`, `test_table_release_rejects_truncated_rows_even_when_critic_marks_supported`, `test_table_release_accepts_escaped_pipes_and_closed_rows`, `test_verified_table_partial_redacts_only_the_unsafe_row`, `test_verified_table_partial_keeps_limitations_and_requested_plan_duration`, `test_revision_guard_rejects_collapsed_table_and_accepts_preserved_structure`, `test_release_integrity_gate_rejects_truncated_answers`, `test_release_integrity_gate_accepts_balanced_cited_answer`, `test_revision_can_replace_an_incomplete_unrequested_table_with_complete_prose`, `test_request_shape_gate_rejects_short_multi_part_and_missing_table`, `test_request_shape_gate_allows_explicitly_limited_partial`, `test_request_shape_gate_accepts_vietnamese_confidence_synonym`, `test_request_shape_gate_requires_requested_plan_and_duration`, `test_cited_limitation_alone_does_not_satisfy_factual_release_contract`, `test_critic_turns_provider_output_overrun_into_controlled_refusal`, `test_critic_receives_the_same_labeled_visual_evidence`, `test_agent_context_cannot_be_supplied_by_tool_input`, `test_only_evidence_explicitly_cited_by_the_answer_is_published`, `test_parenthetical_calculation_keeps_its_sentence_citation_and_full_amount`, `test_adjacent_duplicate_citations_are_normalized_without_reordering_sources`, `test_retrieval_adapter_preserves_typed_multimodal_locators`

### server/tests/agentic/test_evidence_policy.py
- **Top-level functions:**
  - `source`, `reviewed`, `test_private_missing_never_uses_background`, `test_general_missing_preserves_model_prose_without_a_stock_label`, `test_generic_material_waiver_is_not_a_private_source_request`, `test_generic_waiver_does_not_remove_other_private_fact_constraints`, `test_latest_is_not_model_memory_or_indexed_url`, `test_outage_is_not_an_empty_corpus`, `test_citations_do_not_verify_themselves`, `test_exact_supported_claim_can_publish`, `test_verified_fact_from_another_explicit_source_id_is_not_a_substitute`, `test_delegation_cannot_change_the_explicit_original_source_identity`, `test_correct_explicit_source_or_non_identifier_code_does_not_lose_verified_facts`, `test_critic_accept_cannot_turn_silent_excerpts_into_a_source_wide_audit`, `test_absence_guard_keeps_other_verified_facts_and_rejects_only_bad_claim`, `test_literal_explicit_absence_is_not_confused_with_silent_excerpts`, `test_quote_presence_alone_cannot_exempt_a_paraphrased_negative_claim`, `test_real_but_unrelated_negative_quote_cannot_prove_an_absence_claim`, `test_refused_review_cannot_publish_an_accepted_label`, `test_partial_keeps_only_original_verified_text`, `test_partial_table_keeps_complete_verified_rows_and_native_table_structure`, `test_partial_table_does_not_publish_a_mixed_unverified_row`, `test_refused_mixed_draft_preserves_only_independently_verified_original_claims`, `test_partial_refusal_never_overrides_contract_outage_or_conflict_veto`, `test_conflict_is_explicit_not_majority_vote`, `test_strict_source_cannot_fall_back_to_background_or_web`, `test_invalid_markers_cannot_be_laundered_as_ai`, `test_verification_outage_does_not_publish_draft`, `test_repair_does_not_add_sources_or_outbound_queries`, `test_canonical_adapter_keeps_stable_hashes_and_owner_scope`, `test_greeting_does_not_need_research`, `test_exhausted_review_budget_publishes_limitation_not_unverified_draft`, `test_verification_outage_is_not_reported_as_retrieval_outage`, `test_critic_provider_outage_without_model_identity_is_not_a_model_mismatch`, `test_real_retrieval_outage_keeps_its_own_status`

### server/tests/agentic/test_group_context_whiteboard.py
- **Top-level functions:**
  - `path`, `saved_answer`, `pin`, `test_peer_pin_uses_exact_public_exchange_author_and_revalidates`, `test_peer_pin_cannot_target_requests_files_or_private_history`, `test_pin_roundtrip_server_provenance_and_cas`, `test_pin_rejects_nonpublic_or_forged_sources`, `test_whiteboard_owner_only_even_for_workspace_editor`, `test_source_change_blocks_admission_and_finalization_until_unpinned`, `test_assignment_is_recipient_local_not_private_configuration_or_tool_grant`, `test_assignments_and_whiteboard_cannot_be_forged_by_config_put`, `test_legacy_message_metadata_is_safe`, `test_existing_groups_without_new_json_fields_still_dispatch`, `test_whiteboard_total_context_limit_does_not_advance_revision`, `test_inactive_assignment_is_explicitly_removable`, `test_whiteboard_schema_caps_and_identity`

### server/tests/agentic/test_independent_actors.py
- **Top-level functions:**
  - `actors`, `provider`, `run`, `test_actual_recipient_runs_own_session_and_publishes_once`, `test_unseen_citation_gets_one_bounded_rewrite_not_implicit_source_access`, `test_repeated_unseen_citation_still_fails_closed`, `test_delegation_does_not_grant_caller_citations_to_recipient`, `test_invalid_peer_citation_is_local_but_unverified_peer_text_never_publishes`, `test_peer_citation_recovery_never_swallows_model_or_authorization_failures`, `test_peer_inherits_private_source_requirement_from_original_goal`, `test_peer_cannot_publish_a_document_archived_during_review`, `test_agent_creates_real_scoped_markdown_and_http_lists_it`, `test_unauthorized_delivery_cannot_start_another_model`, `test_grants_are_per_actor_not_skills_or_peer_grants`, `test_file_paths_and_unsupported_formats_are_rejected`, `test_own_history_survives_and_never_replays_peer_tool_transcript`, `test_budget_is_shared_across_children_and_no_user_response_on_failure`, `test_cancel_closes_parent_and_live_child`, `test_only_typed_actions_are_executable`, `test_peer_provider_failure_is_local_not_an_impersonated_reply`, `test_member_revocation_during_model_call_closes_runs_without_publication`, `test_dynamic_search_and_publication_gate_use_canonical_evidence`, `test_each_actor_uses_its_configured_model_without_substitution`, `test_peer_cannot_cycle_back_to_an_ancestor`, `test_exhausted_optional_tool_quota_keeps_room_for_spoken_answers`, `test_public_peer_has_its_own_verified_citation_payload`, `test_direct_group_target_is_published_as_recipient_not_group_leader`

### server/tests/agentic/test_learning_decision.py
- **Top-level functions:**
  - `_profile`, `test_learning_policy_is_accent_insensitive_and_avoids_plain_document_questions`, `test_learning_evidence_scope_preserves_all_selected_and_learner_only`, `test_gap_diagnosis_is_distinct_from_action_ranking`, `test_short_time_limit_is_respected_even_without_reliable_history`, `test_specific_topic_does_not_expand_to_unrelated_weak_concepts`, `test_general_progress_questions_keep_the_assessed_profile`, `test_low_evidence_profile_uses_localized_diagnostic_instead_of_personalized_plan`, `test_decision_engine_uses_diagnostic_when_no_assessment_exists`, `test_ranker_and_critic_agree_when_overall_profile_is_weaker_than_one_concept`, `test_overall_profile_at_reliability_boundary_can_receive_a_personalized_action`, `test_decision_engine_ranks_weakest_concept_and_gates_study_plan`, `test_learning_agent_links_recommendation_to_run_evidence`, `test_learning_agent_selects_diagnostic_tool_and_honors_approval_mode`, `test_learning_agent_treats_one_low_confidence_observation_as_diagnostic`, `test_diagnostic_uses_only_a_profile_concept_relevant_to_the_goal`, `test_reliable_but_unrelated_profile_does_not_drive_personalization`, `test_generic_vietnamese_personalization_words_do_not_match_unrelated_concept`, `test_incidental_single_short_token_does_not_match_unrelated_concept`, `test_non_adjacent_function_words_do_not_match_long_quiz_question`, `test_quiz_and_flashcard_observations_update_scoped_mastery`, `test_practice_updates_are_idempotent_and_schedule_mastery`, `test_profile_does_not_reimport_legacy_source_outside_recent_window`

### server/tests/agentic/test_memory_lifecycle.py
- **Top-level functions:**
  - `test_owner_update_restore_cas_delete_purges_all_text`, `test_merge_hides_sources_retry_is_idempotent_undo_restores_originals`, `test_merge_rejects_foreign_scope_and_concurrent_source_without_partial_write`, `test_snapshots_cannot_be_rewritten_to_forge_undo`, `test_persistent_pgvector_recall_reuses_rows_and_delete_purges_index`, `test_entity_graph_expands_only_approved_same_scope_related_context`, `test_deleting_merged_memory_purges_originals_and_all_snapshots`

### server/tests/agentic/test_memory_recall_preview.py
- **Top-level functions:**
  - `local_index_unavailable`, `test_preview_matches_runtime_selection_without_model_or_grant_changes`, `test_preview_denies_other_owner_workspace_and_removed_membership`, `test_preview_excludes_pending_expired_deleted_superseded_and_invalid_lineage`, `test_preview_bounds_request_and_matches_whole_memory_budget`

### server/tests/agentic/test_outbox_dispatcher.py
- **Classes:**
  - `_RedisStream` (methods: __init__, xadd)
  - `_DispatcherClock` (methods: now)
- **Top-level functions:**
  - `_isolate_dispatcher_clock`, `_provenance`, `test_outbox_publishes_and_marks_event`, `test_outbox_dead_letters_after_bounded_failures`, `test_outbox_publishes_only_next_sequence_per_run`

### server/tests/agentic/test_parallel_team.py
- **Top-level functions:**
  - `team`, `test_team_lease_count_follows_tasks_not_a_fixed_pair`, `test_more_than_group_capacity_never_reserves_anything`, `test_dynamic_team_uses_member_and_budget_capacity`, `test_disjoint_leases_reserve_and_reconcile_all_dimensions`, `test_capacity_rejection_reserves_nothing`, `test_two_member_loops_overlap_have_distinct_sessions_and_return_correlated_results`, `test_parallel_teammates_use_own_tools_and_exchange_messages_between_actions`, `test_stop_or_revocation_fences_all_parallel_workers`, `test_parallel_canonical_source_reads_keep_global_citation_indices_scoped`

### server/tests/agentic/test_peer_feedback.py
- **Top-level functions:**
  - `test_peer_footer_feedback_and_pin_are_available_before_next_actor_finishes`, `test_live_peer_target_is_public_root_owned_and_exact`, `test_pin_append_does_not_relax_config_or_consumed_source_fences`, `test_live_peer_actions_do_not_escape_edit_or_surviving_branch`, `feedback_scope`, `test_feedback_records_server_peer_identity_not_forged_or_root`, `test_feedback_rejects_foreign_or_nonpublic_peer`

### server/tests/agentic/test_persistence.py
- **Top-level functions:**
  - `_provenance`, `test_run_outbox_checkpoint_and_lease_are_persistent`, `test_failed_finalization_emits_only_failed_terminal_event`, `test_recovery_claim_is_exclusive_across_concurrent_deliveries`, `test_exhausted_delivery_cannot_fail_a_newly_claimed_run`, `test_replayed_evidence_and_verification_are_idempotent`

### server/tests/agentic/test_personal_memori_adapter.py
- **Top-level functions:**
  - `direct`, `facts`, `test_existing_semantic_recall_is_scoped_and_requires_opt_in`, `test_personal_memori_does_not_leak_into_groups_edits_or_ungranted_actors`, `test_changed_personal_fact_blocks_publication_even_after_model_returns`, `test_finalizer_rechecks_memori_and_raw_recall_is_not_next_turn_history`, `test_personal_memori_revoked_after_draft_blocks_atomic_finalizer`

### server/tests/agentic/test_public_run_integration.py
- **Top-level functions:**
  - `test_real_root_wait_and_finish_have_correct_committed_contract`

### server/tests/agentic/test_reviewed_agent_memory.py
- **Top-level functions:**
  - `endpoint`, `add`, `review`, `test_private_and_group_memory_are_independent_and_owner_only`, `test_manual_memory_retry_dedup_pagination_and_literal_search`, `test_agent_proposal_needs_review_before_recall_and_delete_erases_text`, `test_model_cannot_promote_private_or_invented_context_to_group`, `test_expired_rejected_and_deleted_memory_never_recalled`, `test_group_actor_uses_shared_memory_and_not_replays_deleted_recall`, `test_audit_rows_cannot_be_rewritten`, `test_memory_revoked_during_model_call_blocks_publication`, `test_viewer_owner_cannot_write_memory`

### server/tests/agentic/test_scoped_context_service.py
- **Top-level functions:**
  - `test_200_turn_recall_is_bounded_and_survives_new_service_instance`, `test_context_never_crosses_room_principal_or_workspace`, `test_context_receipt_rejects_changed_sources_before_publication`, `test_old_summaries_need_independent_lineage_and_edit_uses_no_future`, `test_group_prompt_and_tools_never_hydrate_private_memory`, `test_direct_agent_recall_uses_granted_approved_unexpired_target_only`, `test_group_state_uses_only_public_work_and_does_not_invent_confirmed_decisions`, `test_owner_memory_correction_is_revisioned_idempotent_and_scope_checked`, `test_ranking_and_budgets_do_not_promote_irrelevant_or_truncate_memory`, `test_semantic_recall_never_uses_remote_embedding_or_cold_model`, `test_source_linked_memory_is_not_recalled_or_approved_after_edit`, `test_memory_correction_preserves_expiry_when_not_changed`, `test_concurrent_memory_corrections_do_not_lose_an_update`, `test_chat_answer_cache_is_bound_to_turn_not_just_repeated_question`

### server/tests/agentic/test_structured_source_anchors.py
- **Top-level functions:**
  - `source`, `test_first_row_anchor_is_source_prefix_not_ranked_chunk`, `test_json_overview_prefix_is_bounded_and_selected`, `test_csv_tool_does_not_return_ranked_noninitial_rows_as_first_row`, `test_chat_uses_same_scoped_first_row_anchor`, `test_workspace_scope_does_not_scan_unretrieved_files`, `test_inactive_document_never_provides_anchor`, `test_actor_bounds_source_text_without_changing_indices_or_evidence`, `test_learning_material_exclusivity_is_not_authorized_by_silent_excerpts`

### server/tests/agentic/test_team_collaboration.py
- **Top-level functions:**
  - `test_duplicate_detector_preserves_requested_recap_and_short_confirmations`, `test_group_revises_near_verbatim_peer_copy_once_within_same_budget`

### server/tests/agentic/test_team_context_activity.py
- **Top-level functions:**
  - `test_tool_progress_reports_only_granted_identifier_and_task_link`, `test_next_peer_builds_on_actual_completed_public_work`, `test_shared_ledger_never_copies_private_or_unknown_author_data`, `test_actor_uses_only_source_verified_summary`, `test_new_summary_does_not_inherit_unverified_legacy_context`, `test_personal_extraction_hook_is_only_for_ordinary_chat`

### server/tests/agentic/test_team_continuation.py
- **Top-level functions:**
  - `test_field_echo_is_only_an_advisory_prose_check_not_a_code_rewrite`, `test_review_uses_drafting_excerpt_budget_and_accepted_help_does_not_retrieve_again`, `test_procedural_finish_does_not_force_source_search_but_facts_still_do`, `test_text_only_peer_admission_keeps_caller_reserve_without_forcing_two_calls`, `test_field_echo_gets_a_new_draft_then_independent_source_review`, `test_second_peer_and_lead_receive_prior_public_work_after_private_history`, `test_continuation_is_bounded_and_uses_only_member_public_responses`, `test_alignment_repair_regenerates_and_reverifies_without_new_retrieval`, `test_alignment_hints_never_authorize_hidden_or_unverified_evidence`

### server/tests/agentic/test_team_scheduler.py
- **Top-level functions:**
  - `task`, `setup`, `provider`, `finished`, `test_invalid_queue_plan_is_atomic_and_spends_no_quota`, `test_budget_deferral_does_not_mislabel_other_ready_tasks_as_dependency_failures`, `test_pause_discards_only_unfinished_workers_staged_study_jobs`, `test_dependency_starts_after_its_result_without_waiting_for_unrelated_worker`, `test_human_clarification_pauses_workers_and_marks_unfinished_tasks_deferred`, `test_idle_members_claim_open_tasks_exclusively_and_lead_cannot_finish_early`, `test_failed_dependency_blocks_only_its_dependents`, `test_message_wakes_finished_teammate_with_own_context_and_bounded_quota`, `test_stop_or_scope_change_cancels_queue_workers_without_late_results`, `test_queued_worker_runs_own_source_tool_and_returns_correlated_citation`

### server/tests/agentic/test_team_task_store.py
- **Top-level functions:**
  - `prepare`, `start`, `claim`, `publish`, `test_declaration_is_immutable_idempotent_and_root_scoped`, `test_two_sessions_can_never_claim_same_task`, `test_claim_replay_keeps_token_and_original_root_deadline`, `test_coordinator_cannot_claim_worker_task`, `test_internal_completion_does_not_complete_task_or_dependency`, `test_forged_envelope_without_outbox_cannot_complete`, `test_result_and_outbox_commit_together_and_receipt_is_idempotent`, `test_publication_rollback_rolls_back_result_and_outbox`, `test_invalid_lease_fences_dispatch`, `test_root_terminal_closes_attempt_child_and_json_board`, `test_stop_keeps_completed_task_result`, `test_expired_lease_reconciles_recent_root_without_replaying`, `test_stale_child_does_not_interrupt_healthy_root`, `test_task_endpoint_owner_acl_legacy_and_metadata_only`, `test_legacy_snapshot_never_backfills_and_deleted_room_is_hidden`, `test_dependency_requires_actual_correlated_public_receipt`, `test_stop_and_publication_serialize_without_late_result`, `test_task_schema_roundtrip_and_downgrade_refuses_data`, `test_deferred_peer_delivery_survives_completed_sender_without_renewal`, `test_deferred_delivery_rejects_unpublished_source`, `test_failed_publication_never_leaks_into_live_transcript`

### server/tests/agentic/test_tool_registry_boundaries.py
- **Top-level functions:**
  - `context`, `tools`, `execute`, `test_tool_input_schema_rejects_before_handler`, `test_tool_output_validation_and_success_only_cache`, `test_evidence_only_output_accepts_empty_schema_but_not_required_data`, `test_parallel_duplicate_calls_reuse_one_successful_handler`, `test_idempotency_cache_is_scoped_to_execution_context`, `test_retryable_tool_failure_is_not_cached`, `test_tool_timeout_cancels_handler_and_allows_bounded_retry`, `test_tool_exception_message_cannot_leak_input_secrets`, `test_provider_tool_budget_exhaustion_remains_a_workflow_budget_error`, `test_tool_registration_rejects_unbounded_timeout`, `test_tool_registration_checks_schema_before_publication`

### server/tests/agentic/test_user_scenario_matrix.py
- **Top-level functions:**
  - `test_user_scenario_matrix_covers_product_boundaries`, `test_user_prompt_equivalence_classes_follow_router_and_learning_policy`

### server/tests/agentic/test_web_research.py
- **Top-level functions:**
  - `web_scope`, `test_only_public_https_urls`, `test_allowlist_matches_host_boundary_not_suffix_tricks`, `test_dns_is_pinned_and_rejects_private_answers`, `test_html_scripts_forms_and_frames_are_not_page_evidence`, `test_fetch_rejects_redirect_mime_compression_and_large_bodies`, `test_consent_is_explicit_boolean`, `test_disabled_provider_never_egresses`, `test_owner_scope_and_query_boundary`, `test_no_fetched_page_means_no_source_pack`, `test_expired_pack_cannot_be_reused`, `test_ordinary_chat_uses_approved_web_instead_of_fast_or_research_shortcuts`, `test_stale_snapshot_cannot_restore_revoked_group_permission`, `test_fetch_budget_and_dedup_are_shared_across_queries`, `test_grant_revocation_orders_with_publication_lock`, `test_group_requires_every_members_explicit_web_grant`, `test_group_reuses_public_pack_and_reviews_each_answer`

### server/tests/agentic/test_workflow_integration.py
- **Classes:**
  - `_FakeProvider` (methods: __init__, generate_completion)
  - `_RevisionProvider` (methods: __init__, generate_completion)
  - `_RetrieveMoreProvider` (methods: __init__, generate_completion)
  - `_MixedRefusalProvider` (methods: __init__, generate_completion)
  - `_FailingProvider` (methods: generate_completion)
  - `_PartialAnswerProvider` (methods: __init__, generate_completion)
  - `_RefusedVerifiedRecommendationProvider` (methods: __init__, generate_completion)
  - `_ApprovedPlanProvider` (methods: __init__, generate_completion)
  - `_LearnerOnlyProvider` (methods: __init__, generate_completion)
- **Top-level functions:**
  - `test_draft_allowance_preserves_the_global_output_budget`, `test_finalizer_rejects_non_publishable_terminal_status`, `test_deferred_finalization_rolls_back_message_and_terminal_run_together`, `_register_blocking_retrieval`, `_register_fake_retrieval`, `_register_failed_retrieval`, `_register_empty_retrieval`, `test_retrieval_failure_is_not_reported_as_missing_evidence`, `test_p0_p1_workflow_persists_ordered_trace`, `test_p1_revision_is_reverified_before_release`, `test_revision_input_budget_exhaustion_releases_verified_partial`, `test_mixed_refusal_is_rewritten_and_reverified_without_flattening_table`, `selected_document_evidence`, `test_p3_incomplete_or_limitation_only_draft_uses_bounded_reverified_revision`, `test_p3_limitation_only_rewrite_preserves_verified_partial_unless_contradicted`, `test_p3_critic_timeout_reuses_last_verified_partial`, `test_retrieve_more_at_tool_budget_returns_verified_partial_answer`, `test_p2_p3_add_learning_decision_without_changing_p1_contract`, `test_p3_learner_timeout_degrades_to_document_evidence`, `test_p2_vietnamese_study_plan_requires_approval_after_verification`, `test_deferred_p2_rolls_back_decision_approval_message_and_terminal_together`, `test_p2_uses_learner_profile_when_document_retrieval_crashes`, `test_p2_does_not_publish_unverified_recommendation`, `test_critic_refusal_never_publishes_durable_learning_decision`, `test_step_budget_is_checked_before_persisting_the_next_step`, `test_runtime_failure_closes_the_active_step`, `test_client_cancellation_uses_independent_terminal_session`, `test_stale_run_reconciliation_closes_steps_and_emits_failure`, `test_p3_result_checkpoint_resumes_and_finalizes_exactly_once`, `test_stale_p3_run_is_queued_for_durable_resume`, `test_stale_p3_edit_is_failed_without_recovery_publication`, `test_recovery_worker_fails_closed_for_queued_edit_run`

### server/tests/chat_flow_contract.py
- **Top-level functions:**
  - `read`, `between`, `source_policy_values`, `test_frontend_uses_stream_endpoint_and_no_direct_chat_endpoint`, `test_backend_direct_endpoint_removed_from_chat_api_and_schema`, `test_stream_and_edit_endpoints_pass_mode_image_and_edit_user_id`, `test_cache_key_is_privacy_safe_and_mode_scoped`, `test_cache_hit_runs_output_safety_before_metadata`, `test_synthetic_graph_citation_ids_are_not_persisted_to_db`, `test_request_and_runtime_message_metadata_fields_are_persisted`, `test_empty_document_filter_uses_existing_hybrid_normalization`, `test_safe_chitchat_does_not_fall_through_to_retrieval`, `test_unified_chat_keeps_tools_and_conversation_context`, `test_function_registry_is_not_used_inside_chat_pipeline`, `test_image_generation_requires_explicit_opt_in`, `test_image_generation_mode_must_bypass_tool_layer_before_generation`, `test_rag_pipeline_contains_required_backbone_steps`, `test_evidence_first_rag_avoids_normal_path_intermediate_llm_calls`, `test_rag_citations_use_one_persisted_display_order_end_to_end`, `test_unified_chat_preserves_corrective_and_general_knowledge_attribution`, `test_main_sse_stream_owns_database_session_for_generator_lifetime`, `test_edit_sse_stream_owns_database_session_for_generator_lifetime`, `test_database_dependency_shields_connection_close_on_stream_disconnect`, `test_agent_workflow_terminalizes_async_generator_close`

### server/tests/conftest.py
- **Classes:**
  - `DeterministicTestAIManager` (methods: __init__, _get_available_providers, stream_chat_completion, generate_completion)
- **Top-level functions:**
  - `deterministic_ai_manager`, `cleanup_async_singletons`, `db_session`, `redis_client`, `workspace_id`, `user_id`, `conversation_id`, `conversation_with_messages`

### server/tests/execution_store/conftest.py
- **Top-level functions:**
  - `store`

### server/tests/execution_store/emit_fixture.py
- **Top-level functions:**
  - `write`

### server/tests/execution_store/test_store.py
- **Top-level functions:**
  - `payload`, `event`, `health`, `test_private_or_invalid_envelopes_rejected`, `test_finite_outcomes`, `test_nonblocking_bounded_export_and_drop_is_counted`, `test_failed_writer_never_retries_business_action`, `test_terminal_replay_late_start_and_foreign_collision`, `test_simultaneous_writers_only_one_span_and_terminal_stays`, `test_committed_receipts_survive_process_exit_and_distinct_instances`, `test_window_alerts_idempotent_ack_stable_and_insufficient_samples`, `test_retention_prunes_only_expired_diagnostics_and_records_counts`, `test_actual_routes_admin_boundaries_pagination_and_ack`, `test_migration_roundtrip_and_loss_refusal`

### server/tests/notebook_assistant/conftest.py
- **Classes:**
  - `ProviderDouble` (methods: __init__, generate_completion)
- **Top-level functions:**
  - `isolated_import_storage`, `provider`, `no_provider_scope`, `guard`, `isolated_scope`

### server/tests/notebook_assistant/test_context.py
- **Top-level functions:**
  - `test_200_page_turns_recall_old_decision_without_other_page_or_personal_memory`, `test_recalled_source_revoked_during_model_blocks_commit_and_is_never_a_new_citation`, `test_shared_source_dependencies_allow_two_pages_to_read_without_lock_upgrade_deadlock`

### server/tests/notebook_assistant/test_contract.py
- **Top-level functions:**
  - `payload`, `test_page_keys`, `test_invalid_page_keys`, `test_request_limits_and_no_client_authority`, `unit_service`, `test_safe_completed_pair_and_runtime`, `test_general_help_without_sources_uses_shared_policy_not_page_overlap`, `test_server_pairs_and_untrusted_page_json`, `test_prompt_history_bounded_by_complete_pairs`, `test_manual_model_cannot_fallback`, `test_failure_never_persists_partial_turn`, `test_cancel_even_when_provider_swallows_cancel`, `test_cancel_flag_after_provider_prevents_publication`, `test_missing_guardrail_config_fails_closed`, `test_sse_safe_durable_events_and_sanitized_errors`, `test_transport_disconnect_cancels_late_provider_and_releases_slot`, `test_rate_denial_never_reserves_provider_or_leaks_slot`, `test_anonymous_routes_reject_without_any_database_or_model`

### server/tests/notebook_assistant/test_migration.py
- **Top-level functions:**
  - `test_single_additive_migration_head`, `test_additive_upgrade_downgrade_in_separate_migration_database`

### server/tests/notebook_assistant/test_postgres.py
- **Top-level functions:**
  - `data`, `service`, `assert_no_turn`, `test_history_saved_ids_replay_and_no_chat_or_memory_writes`, `test_changed_fingerprint_conflicts_without_new_model`, `test_bounded_history_retains_old_idempotency_receipt`, `test_reset_cas_tombstone_and_new_turn`, `test_stale_revision_and_reset_empty_are_monotonic`, `test_owner_workspace_page_and_saved_fact_isolation`, `test_duplicate_concurrent_send_and_reset_share_write_lock`, `test_revoke_between_provider_and_publication`, `test_publication_lock_rechecks_stale_admission`, `test_cancel_rolls_back_and_releases_advisory_lock`, `test_existing_receipt_requires_current_membership`, `test_history_snapshot_serializes_with_send_and_reset`

### server/tests/notebook_assistant/test_read_concurrency.py
- **Top-level functions:**
  - `service`, `test_new_thread_history_list_and_proposals_can_overlap`, `test_create_waits_briefly_for_metadata_read_then_commits_once`, `test_shared_reads_do_not_bypass_active_writer`, `test_cancelled_wait_does_not_leak_exclusive_page_lock`

### server/tests/notebook_assistant/test_reviewed_safety.py
- **Top-level functions:**
  - `review`, `test_cross_language_review_replaces_word_overlap_not_safety`, `test_only_a_typed_review_for_exact_output_replaces_proxy`

### server/tests/notebook_assistant/test_scoped_migration.py
- **Top-level functions:**
  - `test_scoped_context_upgrade_roundtrip_preserves_legacy_and_immutable_audit`

### server/tests/notebook_assistant/test_sources.py
- **Top-level functions:**
  - `source`, `request`, `service`, `test_empty_selection_never_retrieves_and_legacy_hash_is_stable`, `test_requested_document_receipt_survives_reload_and_reset_purges_copy`, `test_unavailable_review_does_not_package_a_notebook_error_as_a_file`, `test_invalid_selection_denied_before_provider`, `test_shared_retrieval_review_citations_replay_reset_and_revocation`

### server/tests/notebook_assistant/test_summary_vision.py
- **Top-level functions:**
  - `test_420_turn_summary_recalls_old_constraint_outside_episode_window_and_reset_erases`, `test_notebook_images_validate_at_wire_boundary`, `test_notebook_vision_review_save_replay_no_raw_history_and_reset`, `test_forged_summary_is_not_replayed`, `test_malformed_summary_is_ignored`

### server/tests/notebook_assistant/test_workspace.py
- **Top-level functions:**
  - `service`, `seed_answer`, `proposal`, `no_queue`, `test_exact_edit_preserves_surrounding_children`, `test_invalid_edit_is_never_guessed`, `test_unicode_offsets_and_legacy_default_request_hash`, `test_multiple_threads_replay_default_compatibility_and_pagination`, `test_explicit_thread_cannot_read_other_page_or_owner_and_draft_does_not_create`, `test_pending_preview_accept_is_atomic_idempotent_and_keeps_children`, `test_page_conflict_retains_pending_and_reject_never_changes_page`, `test_foreign_proposal_revoked_session_and_reset_fences`, `test_sources_revalidated_before_accept_and_unavailable_preview_is_redacted`, `test_three_concurrent_accepts_apply_once_and_replay`, `test_context_is_not_shared_between_page_conversations`, `http_app`, `test_http_thread_stream_proposal_accept_and_scope`, `test_http_manual_save_cas_rejects_stale_draft`, `test_file_export_validates_image_context_in_actual_nondefault_thread`

### server/tests/notebook_assistant/test_workspace_migration.py
- **Top-level functions:**
  - `test_workspace_migration_preserves_legacy_and_refuses_lossy_downgrade`

### server/tests/test_01_dedup.py
- **Top-level functions:**
  - `test_dedup_cache_miss`, `test_dedup_cache_hit`, `test_dedup_processing_lock`

### server/tests/test_02_guardrails.py
- **Top-level functions:**
  - `test_guardrails_safe_input`, `test_guardrails_jailbreak_blocked`, `test_guardrails_sql_injection`, `test_pii_redaction_email`, `test_pii_redaction_phone`, `test_pii_no_redaction_needed`

### server/tests/test_03_intent.py
- **Top-level functions:**
  - `test_intent_greeting`, `test_intent_chitchat`, `test_intent_assistant_identity_has_direct_response`, `test_intent_document_query`, `test_intent_image_generation`, `test_intent_has_direct_response_for_greeting`, `test_intent_caching`

### server/tests/test_04_function.py
- **Top-level functions:**
  - `test_function_calling_detection`, `test_function_calling_normal_query_skip`, `test_function_registry_builtin`, `test_function_registry_calculate`, `test_function_registry_time`, `test_study_artifact_router_covers_chat_commands`, `test_document_count_router_uses_active_workspace_scope`, `test_document_tools_group_current_ready_states`, `test_document_count_answer_hides_internal_workspace_id`, `test_study_tool_inherits_chat_sources_model_and_trace`, `test_study_tool_answer_is_natural_and_links_to_shared_viewer`, `test_workspace_tool_policy_uses_explicit_boolean_setting`, `test_function_calling_recovers_failed_database_transaction`

### server/tests/test_05_memory.py
- **Top-level functions:**
  - `test_memory_cache_set_get`, `test_memory_cache_memori`, `test_memory_cache_keeps_complete_context_bundle`, `test_memory_cache_isolates_users_in_shared_conversation`, `test_parallel_memory_executor`, `test_parallel_memory_timeout_drains_cancelled_tasks`, `test_combined_graph_search_does_not_share_session_concurrently`, `test_context_budget_allocation`, `test_latency_budget_allocation`, `test_retry_handler`

### server/tests/test_05d_orchestration.py
- **Top-level functions:**
  - `test_query_analyzer_simple`, `test_query_analyzer_complex`, `test_smart_router_routing`, `test_pattern_registry`, `test_independent_query_does_not_use_conversation_pattern`, `test_follow_up_query_uses_conversation_pattern`, `test_follow_up_retrieval_query_contains_prior_grounded_context`, `test_evidence_first_patterns_reuse_one_retrieval_without_llm_generation`, `test_all_nine_patterns_follow_evidence_only_contract`

### server/tests/test_06_rag_stream.py
- **Top-level functions:**
  - `test_rag_service_init`, `test_rag_query_stream`, `test_prompt_builder_vietnamese`, `test_prompt_builder_no_memory`, `test_rag_prompt_limits_absence_and_identity_inferences`, `test_prompt_builder_hybrid_can_supplement_missing_document_evidence`, `test_reranker_service`, `test_reranker_scores_when_pool_size_equals_requested_count`

### server/tests/test_07_quality.py
- **Top-level functions:**
  - `test_hallucination_checker_faithful`, `test_hallucination_checker_unfaithful`, `test_grounding_verifier`, `test_fact_checker`, `test_confidence_scorer`, `test_confidence_scorer_low`, `test_policy_service_balanced`, `test_policy_service_low_scores`, `test_result_validator`

### server/tests/test_08_postprocess.py
- **Classes:**
  - `DummyLLMService` (methods: generate)
- **Top-level functions:**
  - `test_memory_language_detection_handles_accented_and_plain_vietnamese`, `test_memory_graph_fallback_predicates_are_localized`, `test_auto_cognify_service`, `test_augmentation_pipeline`, `test_fact_extractor`, `test_memori_manager_recall`, `test_conversation_fact_requires_approval`, `test_reject_conversation_fact_removes_candidate`, `test_fact_graph_evidence_keeps_shared_edge_until_last_fact_is_removed`, `test_knowledge_graph_hides_unlinked_legacy_edges_but_keeps_direct_edges`, `test_complementary_multi_value_edges_skip_llm_contradiction_check`, `test_graph_invalidation_is_scoped_to_one_entity`

### server/tests/test_09_monitoring.py
- **Top-level functions:**
  - `test_pattern_monitor_record`, `test_pattern_monitor_multiple_records`, `test_latency_budget_exceeded`, `test_latency_budget_within`

### server/tests/test_acceptance_decision_boundaries.py
- **Top-level functions:**
  - `concept`, `profile`, `test_cold_start_attempt_and_source_boundary`, `test_session_uses_tightest_explicit_and_goal_limit`, `test_due_review_uses_pinned_instant_not_wall_clock`, `test_ranked_candidates_keep_sources_difficulty_and_heuristic_semantics`, `test_action_changes_after_more_assessment_without_claiming_causality`, `test_execution_routes_and_image_policy_in_unified_chat`, `test_metadata_timeout_or_failure_is_terminal_not_rag_fallthrough`, `test_typed_evidence_retains_locator_scope_and_treats_source_as_data`, `test_critic_keeps_injected_excerpt_out_of_system_message`, `test_auto_action_risk_table_requires_approval_only_for_plan_write`, `test_matching_citation_and_self_verdict_are_not_independent_truth`

### server/tests/test_account_activity.py
- **Top-level functions:**
  - `test_recent_activity_uses_persisted_event_times_and_limits_results`, `test_recent_activity_queries_use_owner_and_current_membership`

### server/tests/test_admin_avatar_service.py
- **Classes:**
  - `FakeObjectStore` (methods: __init__, upload, download, delete)
- **Top-level functions:**
  - `test_avatar_validation_accepts_supported_image_signatures`, `test_avatar_rejects_signature_without_decodable_pixels`, `test_avatar_rejects_excessive_dimensions`, `test_avatar_validation_rejects_spoofed_content_type`, `test_avatar_validation_rejects_oversized_file`, `test_avatar_service_uses_one_deterministic_object_per_user`

### server/tests/test_admin_role_invariants.py
- **Top-level functions:**
  - `owned_admins`, `test_inactive_admin_does_not_waive_last_active_admin_guard`, `test_concurrent_cross_admin_changes_keep_one_active_admin`

### server/tests/test_admin_workspace_service.py
- **Top-level functions:**
  - `_create_user`, `test_admin_workspace_service_creates_and_lists_workspace`, `test_admin_workspace_service_transfers_owner_and_updates_membership`, `test_admin_workspace_service_does_not_remove_owner`, `test_admin_workspace_service_rejects_inactive_owner`, `test_workspace_member_can_leave_after_owner_transfer`, `test_workspace_owner_must_transfer_before_leaving`, `test_workspace_name_rejects_whitespace_only`

### server/tests/test_agent_preferences_migration_merge.py
- **Top-level functions:**
  - `alembic`, `test_migrations_have_one_head`, `test_agent_preferences_merge_preserves_both_parent_revisions`, `test_current_head_is_reachable_from_either_feature_branch`

### server/tests/test_ai_provider_manager_auto.py
- **Top-level functions:**
  - `test_auto_model_sentinel_uses_provider_rotation`, `test_auto_completion_and_stream_work_on_python_310`, `test_runtime_observation_records_only_scoped_model_outcomes`, `test_provider_setup_failure_preserves_original_error`, `test_byok_success_observation_uses_requested_model_not_provider_context`, `test_specific_model_is_preserved`, `test_groq_vision_route_matches_current_catalog`, `test_removed_gemini_pro_api_route_cannot_be_selected`, `test_cloudcode_without_accounts_raises_before_stream_output`, `test_auto_stream_skips_empty_chunks_and_tries_next_provider`, `test_missing_cloudcode_account_does_not_disable_provider_for_other_users`, `test_strict_stream_error_does_not_poison_shared_provider`, `test_auto_completion_returns_cloudcode_runtime_model`, `test_auto_completion_deadline_cancels_slow_provider_without_fallback`, `test_auto_deadline_also_covers_periodic_health_check`, `test_auto_stream_deadline_only_applies_before_first_chunk`, `test_cloudcode_quota_error_does_not_disable_whole_provider`

### server/tests/test_audit_2026_09_14_contracts.py
- **Top-level functions:**
  - `_read`, `test_model_catalog_excludes_retired_models_and_checks_provider_catalog`, `test_chat_and_study_recall_use_separate_memory_types`, `test_graph_search_uses_real_models_and_scoped_fields`, `test_empty_category_filter_is_rejected_before_chat_is_created`, `test_complex_formats_use_their_product_renderers`, `test_study_media_export_uses_a_background_job_with_status`, `test_transform_categories_and_personal_workspace_controls_are_wired`, `test_document_tags_are_retired_without_losing_source_scope`

### server/tests/test_auth_identity_acceptance.py
- **Top-level functions:**
  - `test_session_audit_ip_does_not_trust_raw_forwarded_header`, `test_unknown_identity_still_verifies_password`, `test_auth_schemas_share_canonical_email`, `test_otp_schema_only_accepts_six_ascii_digits`, `test_malformed_signed_claims_are_invalid_not_server_errors`, `test_auth_limit_atomic_parallel_and_header_spoof_rejected`, `test_auth_limit_fails_closed_before_login_or_mail`, `owned_identity`, `test_case_variant_registration_is_same_identity`, `test_password_flow_revokes_old_session_and_allows_new_login`, `test_refresh_race_three_rounds_one_winner_each`

### server/tests/test_bulk_delete_contracts.py
- **Top-level functions:**
  - `_post_paths`, `test_bulk_delete_routes_are_registered_before_dynamic_fact_route`, `test_bulk_delete_contract_requires_one_to_one_hundred_items`, `test_conversation_bulk_delete_uses_one_transaction_and_one_timestamp`, `test_memory_bulk_delete_removes_graph_evidence_and_commits_once`, `test_study_bulk_delete_handles_mixed_results_in_one_commit`

### server/tests/test_category_authorization.py
- **Top-level functions:**
  - `test_category_workspace_role_matrix`, `test_all_category_mutations_deny_before_side_effects`, `test_category_list_denies_outsider_before_query`, `test_assignment_filters_foreign_category_and_does_not_commit`

### server/tests/test_chat_modes_matrix.py
- **Top-level functions:**
  - `test_tools_are_available_except_during_image_generation`, `test_chat_has_one_execution_policy`, `test_cache_key_does_not_contain_raw_query`, `test_cache_hit_runs_safety_check`, `test_output_phone_safety_does_not_redact_thousand_separated_amounts`, `test_retrieval_rejects_synthetic_graph_source`, `test_cross_encoder_scores_are_relative_only_above_absolute_floor`, `test_cross_encoder_multilingual_table_query_calibrates_at_product_floor`, `test_cross_encoder_keeps_fused_recall_for_compound_questions`, `test_low_cross_encoder_batch_requires_lexical_query_evidence`, `test_reranker_candidate_pool_expands_but_remains_bounded`, `test_rerank_candidate_pool_reserves_later_sections_from_other_documents`, `test_native_table_lookup_preserves_modality_aware_retrieval_order`, `test_fallback_retrieval_merges_without_replacing_original_evidence`, `test_native_table_selection_reserves_space_for_complementary_documents`, `test_exact_formula_queries_request_adjacent_chunk_context`, `test_exact_formula_selection_preserves_bounded_adjacent_context`, `test_standard_rag_routes_only_query_relevant_retrieval_channels`, `test_rag_citations_are_published_before_post_stream_quality_checks`, `test_final_citation_filter_runs_before_prompt_build`, `test_followup_reranking_uses_contextual_retrieval_query`, `test_rag_followup_keeps_bounded_untrusted_context_without_new_evidence`, `test_natural_followup_resolves_topic_without_promoting_old_answer`, `test_document_only_allows_grounded_transformation_not_external_facts`, `test_stream_citation_payload_keeps_numbering_and_provenance`, `test_stream_citation_preserves_nonempty_evidence_identity_and_locator`, `test_public_citations_are_explicit_and_keep_sparse_identity`, `test_source_absence_guard_does_not_publish_metadata_global_negative`, `test_absence_guard_preserves_scoped_gaps_factual_negatives_and_code`, `test_absence_guard_keeps_table_columns_and_supported_cells`

### server/tests/test_citation_alignment.py
- **Top-level functions:**
  - `_embed`, `test_alignment_detects_english_sources_with_sparse_ocr_accents`, `test_alignment_accepts_simple_derived_count_but_rejects_fabricated_count`, `test_alignment_checks_only_cited_source`, `test_alignment_normalizes_latex_and_recognizes_source_style_citations`, `test_number_must_match_a_source_number_not_a_substring`, `test_group_total_cannot_square_one_count_while_ignoring_the_other`, `test_explicit_table_total_requires_cited_group_multiplicity`, `test_chunked_json_keeps_field_values_as_semantic_windows`, `test_checklist_structure_count_does_not_require_a_source_number`, `test_cited_checklist_count_is_structure_only_when_the_list_matches`, `test_uncited_checklist_header_cannot_hide_a_factual_quantity`, `test_step_ordinals_are_not_source_quantities_but_data_counts_still_are`, `test_claims_starting_with_a_number_keep_the_factual_quantity`, `test_normalization_does_not_move_a_claim_to_an_uncited_source`, `test_validator_uses_alignment_without_changing_lexical_mode`, `test_verified_table_ordinals_are_structure_not_factual_quantities`, `test_table_structure_cannot_hide_bad_counts_or_factual_numbers`, `test_numeric_data_column_is_not_an_ordinal_column`, `test_sparse_display_index_cannot_rebind_a_claim_to_array_position`, `test_source_requirement_heading_is_not_a_suggested_schedule`, `test_invalid_explicit_source_index_does_not_fall_back_to_position`, `test_duplicate_display_indices_do_not_union_conflicting_sources`

### server/tests/test_cloudcode_account_access.py
- **Top-level functions:**
  - `_user`, `_account`, `_seed`, `_api`, `test_cloudcode_grants_do_not_expand_transitively`, `test_legacy_cloudcode_account_requires_subject_reconnect`, `test_cloudcode_management_denies_unrelated_user`, `test_cloudcode_lists_details_statistics_and_models_share_scope`, `test_unlink_preserves_google_owner_and_revokes_existing_worker_scope`, `test_google_owner_revoke_sharing_retains_identity_connection`, `test_cloudcode_default_is_private_to_each_user_and_survives_reload`, `test_refresh_token_import_verifies_identity_before_persistence`, `test_revoke_fences_inflight_credential_relink`, `test_concurrent_first_links_do_not_replace_another_users_credentials`, `test_provider_context_restores_after_failure`, `test_cloudcode_direct_generation_uses_subject_scope_and_resets_context`, `test_cloudcode_refresh_all_only_touches_directly_authorized_accounts`, `test_google_disconnect_fences_inflight_relink_without_recreating_file`, `test_revoked_refresh_token_needs_fresh_google_consent_to_restore_grant`, `test_cloudcode_same_email_different_subject_cannot_replace_identity`, `test_cloudcode_refresh_import_rejects_unverified_google_identity`

### server/tests/test_cloudcode_auto_router.py
- **Top-level functions:**
  - `_account`, `test_auto_tiers_are_rules_not_catalog_scores`, `test_auto_classifies_task_and_uses_only_real_upstream_ids`, `test_auto_bilingual_task_signals`, `test_auto_document_context_accepts_vietnamese_system_prompt`, `test_study_source_and_previous_draft_do_not_classify_the_task`, `test_unknown_or_malformed_study_envelope_keeps_existing_classification`, `test_study_semantic_refinement_never_reads_source_or_previous_output`, `test_real_local_semantic_router_refines_ambiguous_auto_prompt`, `test_auto_semantic_timeout_keeps_rule_result`, `test_auto_semantic_accepts_slow_first_embedding`, `test_trivial_code_does_not_force_a_large_model`, `test_uncertain_request_uses_warm_local_semantic_router`, `test_semantic_refines_ambiguous_writing_and_mixed_task_without_downgrading`, `test_auto_attempt_limit_is_hard_capped_even_when_caller_requests_more`, `test_auto_uses_previous_turn_and_image_attachment_for_task`, `test_short_but_hard_questions_use_capable_tier`, `test_greeting_stays_fast_even_with_document_context_absent`, `test_every_published_cloudcode_model_resolves_to_its_advertised_upstream`, `test_auto_prefers_observed_fast_account_only_with_enough_samples`, `test_dynamic_auto_scores_fit_by_difficulty_not_candidate_order`, `test_dynamic_auto_uses_observed_latency_and_reliability`, `test_dynamic_auto_filters_reported_quota_access_and_output_capacity`, `test_new_catalog_model_routes_to_cloudcode_when_selected_explicitly`, `test_retired_cloudcode_models_are_not_selectable_or_auto_candidates`, `test_no_speculative_or_cross_vendor_aliases_remain_in_runtime`, `test_auto_selection_respects_scope_quota_and_rotates_model`, `test_auto_completion_falls_back_to_different_model_on_503`, `test_auto_retry_budget_stops_new_attempts`, `test_auto_cancellation_records_attempt_before_propagating`, `test_auto_completion_can_recover_after_two_model_429s`, `test_auto_stream_can_recover_after_two_model_429s`, `test_model_specific_403_blocks_only_that_account_model_and_preserves_quota`, `test_subscription_403_blocks_account_instead_of_one_model`, `test_ambiguous_403_cools_account_without_permanent_ban`, `test_model_specific_stream_403_body_rotates_before_output`, `test_model_specific_sse_error_event_rotates_before_output`, `test_auto_rejects_when_only_unscoped_accounts_have_quota`, `test_auto_stream_switches_model_only_before_first_token`

### server/tests/test_cloudcode_generation_config.py
- **Top-level functions:**
  - `test_thinking_model_respects_small_caller_output_limit_without_thinking`, `test_thinking_is_disabled_when_output_limit_cannot_fit_upstream_minimum`, `test_gemini_agent_uses_small_valid_thinking_budget_for_bounded_output`, `test_small_gemini_json_request_does_not_leave_thinking_dynamic`, `test_large_dynamic_gemini_and_non_thinking_lite_keep_their_policy`, `test_generation_config_never_exceeds_model_output_limit`, `test_study_source_data_cannot_route_text_artifact_to_image_model`, `test_catalog_exposes_direct_quota_routes_without_using_image_as_text_fallback`, `test_catalog_does_not_publish_model_quality_grades`, `test_image_generation_rotates_eligible_cloudcode_accounts_on_quota`, `test_image_token_refresh_quota_marks_account_before_rotation`, `test_cloudcode_rejects_malformed_image_even_when_upstream_returns_200`, `test_cloudcode_accepts_valid_inline_image`

### server/tests/test_cloudcode_image_aspect_ratio.py
- **Top-level functions:**
  - `test_image_service_passes_dimension_ratio_to_cloudcode`, `test_image_service_normalizes_invalid_ratio_before_cloudcode`, `test_cloudcode_image_rotation_preserves_ratio_and_model`, `test_cloudcode_image_request_contains_gemini_image_config`, `test_cloudcode_text_request_has_no_image_config`

### server/tests/test_cloudcode_upstream_compat.py
- **Classes:**
  - `FragmentedStream` (methods: __init__, __aiter__)
- **Top-level functions:**
  - `_client`, `_token`, `test_upstream_identity_matches_hub_for_metadata_and_generation`, `test_project_lookup_never_uses_model_catalog_or_placeholder`, `test_quota_refresh_repairs_project_but_requires_live_success_to_unblock`, `test_quota_refresh_does_not_probe_healthy_account`, `test_probe_timeout_keeps_account_blocked_but_preserves_refreshed_quota`, `test_relink_existing_account_repairs_project_without_losing_owner`, `test_legacy_placeholder_is_repaired_before_generation`, `test_unresolved_legacy_project_is_not_sent_as_default`, `test_nonstream_does_not_try_other_endpoints_for_client_or_account_errors`, `test_nonstream_falls_back_only_on_endpoint_errors`, `test_nonstream_http_200_error_payload_is_failure`, `test_account_metadata_falls_back_on_503_but_not_429`, `test_missing_quota_fraction_does_not_advertise_new_model`, `test_sse_decodes_split_utf8_and_rejects_error_payload`, `test_stream_does_not_fallback_on_429_and_fails_empty_success`, `test_stream_http_200_error_event_is_not_rendered_or_retried_as_endpoint`, `test_stream_endpoint_503_falls_back_before_first_token`, `test_generic_429_gets_short_cooldown_without_disabling_account`, `test_generic_429_rotates_through_bounded_account_attempts`, `test_new_model_settings_are_bounded_and_catalog_is_quota_gated`

### server/tests/test_cloudcode_usage_tracking.py
- **Top-level functions:**
  - `test_account_statistics_do_not_invent_success_or_ignore_zero_quota`, `_token`, `test_auto_route_decision_is_persisted_without_prompt_or_credential`, `test_model_quota_becomes_available_after_recorded_reset`, `test_endpoint_fallback_keeps_specific_quota_reset_error`, `test_public_auto_model_uses_cloudcode_priority_routing`, `test_explicit_model_does_not_use_cloudcode_priority_routing`, `test_cloudcode_auto_attempt_limit_covers_visible_accounts`, `test_cloudcode_detects_model_retirement_soft_errors`, `test_cloudcode_does_not_treat_normal_model_discussion_as_soft_error`, `test_cloudcode_stream_holds_and_rejects_retirement_notice_before_emitting`, `test_retired_model_is_cooled_down_for_every_visible_account`, `test_runtime_circuit_breaker_skips_retired_model`, `test_individual_quota_error_persists_account_cooldown`, `test_cloudcode_account_tracks_daily_weekly_and_failure_counts`, `test_cloudcode_usage_survives_account_reload`, `test_duplicate_google_accounts_are_exposed_as_one_identity`, `test_cloudcode_usage_updates_do_not_get_lost_between_managers`, `test_cloudcode_model_usage_survives_concurrent_managers_and_token_refresh`, `test_cloudcode_token_update_preserves_usage_from_another_manager`, `test_cloudcode_model_quota_patch_preserves_other_process_updates`, `test_inflight_cloudcode_usage_does_not_recreate_deleted_account`

### server/tests/test_cloudflare_catalog_images.py
- **Top-level functions:**
  - `image_base64`, `test_cloudflare_catalog_replaces_70b_with_reported_text_and_images`, `test_cloudflare_auto_uses_existing_complexity_policy`, `test_gpt_reasoning_effort_is_validated_for_both_protocols`, `test_flux_generation_uses_exact_account_model_and_protocol`, `test_klein_sends_bounded_binary_reference_in_multipart`, `test_flux_rejects_invalid_output_image`, `test_flux_refuses_unsupported_sources_and_reference_shapes`, `test_flux_manual_selection_is_strict_and_preserves_other_providers`, `test_flux_auto_only_calls_reported_models`

### server/tests/test_cloudflare_provider.py
- **Top-level functions:**
  - `isolated_store`, `test_cloudflare_requires_safe_account_id`, `test_cloudflare_credentials_are_encrypted_isolated_and_account_bound`, `test_cloudflare_key_api_rejects_missing_account_and_deepseek`, `test_cloudflare_probe_uses_scoped_search_and_shared_key_catalog_state`, `test_cloudflare_cache_is_bound_to_account_id`, `test_cloudflare_completion_rotates_tokens_and_preserves_model_limits`, `test_cloudflare_native_stream_never_rotates_after_output`, `test_cloudflare_auto_chooses_only_reported_models_and_manual_is_strict`, `test_cloudflare_exhausted_rate_limit_is_not_an_empty_success`, `test_cloudflare_request_provider_uses_only_explicit_users_account`, `test_cloudflare_stream_rotates_before_output_and_decodes_split_utf8`, `test_cloudflare_successful_list_with_no_supported_models_does_not_invent_access`, `test_cloudflare_malformed_or_error_payload_fails_closed`, `test_hyde_uses_scoped_provider_manager_with_original_deadline`, `test_cloudflare_snapshot_never_mixes_token_and_account_on_rotation`, `test_cloudflare_partial_model_search_denial_is_not_quota`, `test_cloudflare_invalid_secondary_token_does_not_disable_verified_models`

### server/tests/test_complex_prompt_smoke.py
- **Top-level functions:**
  - `test_audit_accepts_explicit_vietnamese_limitation_without_refusal_status`, `test_audit_rejects_truncated_answer_even_when_transport_succeeds`

### server/tests/test_context_and_transcript_boundaries.py
- **Top-level functions:**
  - `test_chunks_cannot_spend_reserved_query_or_prompt_budget`, `test_exhausted_query_budget_selects_no_optional_context`, `test_invalid_or_reversed_transcript_fails_before_publication`, `test_timestamp_component_ranges_are_validated`, `test_ordered_and_equal_timestamps_preserve_text_and_original_sequence`

### server/tests/test_document_preprocessing.py
- **Top-level functions:**
  - `test_youtube_detection_requires_a_domain_boundary`, `test_enrichment_worker_retries_when_execution_lock_is_unavailable`, `test_every_allowed_upload_extension_has_an_extraction_route`, `test_direct_text_formats_preserve_visible_unicode`, `test_odt_direct_extraction_preserves_vietnamese`, `test_csv_is_normalized_as_a_table_without_breaking_quoted_cells`, `test_office_embedded_images_use_vietnamese_ocr`, `test_office_embedded_images_are_persisted_for_enrichment`, `test_docling_bottom_left_bbox_is_normalized_to_top_left`, `test_pdf_picture_crop_uses_normalized_render_coordinates`, `test_pdf_native_image_regions_fill_docling_detection_gaps`, `test_pdf_native_composite_is_not_duplicated_when_docling_splits_figures`, `test_enrichment_materializes_object_backed_images`, `test_normalize_keeps_object_backed_pdf_image_without_caption`, `test_every_image_extension_uses_the_lightweight_ocr_path`, `test_canonical_text_blocks_do_not_enter_multimodal_enrichment`, `test_multimodal_blocks_also_expose_searchable_text_to_graph_rag`, `test_parse_method_records_the_actual_extraction_engine`, `test_persisted_parse_method_fits_database_contract`, `test_combined_docling_ocr_provenance_is_preserved`, `test_missing_user_groq_key_falls_back_without_crashing`, `test_local_whisper_reports_segment_progress`, `test_local_whisper_keeps_quiet_decoded_speech`, `test_ocr_dispatch_persists_celery_task_id`, `test_ocr_dispatch_failure_stays_queued_for_reconciler`, `test_index_worker_keeps_published_chunk_ids_immutable`, `test_index_worker_holds_cross_transaction_lock_and_publishes_atomically`, `test_enrichment_builds_graph_in_staging_namespace_before_retiring_old_graph`, `test_enrichment_waits_for_text_index_before_publishing_ready`, `test_graph_cleanup_accepts_published_staging_document_ids`, `test_standalone_image_uses_vietnamese_aware_ocr_without_structure_mode`, `test_paddleocr_v3_mapping_result_is_converted_to_text`, `test_paddleocr_inference_error_reaches_the_tesseract_fallback`, `test_tesseract_auto_mode_reruns_vietnamese_text_with_vie_model`, `test_tesseract_vietnamese_hint_uses_one_vie_pass`, `test_tesseract_normalizes_low_contrast_scan_before_ocr`, `test_tesseract_keeps_a4_resolution_and_records_word_confidence`, `test_tesseract_recovers_missing_tail_from_overlapping_strip`, `test_scanned_pdf_pages_are_persisted_for_vision`, `test_scanner_watermark_is_removed_without_dropping_page_text`, `test_multimodal_only_content_creates_lightrag_document_status`, `test_docling_dict_pages_and_body_model_are_not_serialized_as_text`, `test_quality_gate_rejects_serialized_docling_model_output`, `test_cleaner_removes_repeated_margins_and_preserves_lists`, `test_cleaner_normalizes_unicode_controls_and_pdf_line_wraps`, `test_empty_image_placeholder_does_not_bypass_quality_gate`, `test_durable_standalone_image_can_use_native_visual_index_without_ocr_text`, `test_standalone_image_metadata_without_durable_object_does_not_bypass_gate`, `test_multimodal_caption_does_not_bypass_multi_page_coverage_gate`, `test_numeric_equation_is_not_removed_as_a_page_number`, `test_fenced_and_typed_code_preserve_indentation`, `test_normalize_prefers_layout_and_keeps_page_bbox_and_section_path`, `test_incomplete_layout_is_reconciled_with_full_page_text`, `test_reconciliation_does_not_repeat_heading_and_preserves_reading_order`, `test_normalize_media_creates_timestamped_segments`, `test_source_contracts_preserve_format_for_docx_image_and_web`, `test_quality_gate_rejects_incomplete_multi_page_extraction`, `test_chunking_preserves_provenance_and_splits_long_tables`, `test_chunking_deduplicates_identical_blocks`, `test_image_caption_is_indexed_with_asset_metadata`, `test_image_asset_with_null_caption_fields_gets_a_safe_anchor_chunk`, `test_equation_with_null_text_fields_is_ignored_without_crashing`, `test_structure_aware_chunks_never_exceed_embedding_token_budget`, `test_duplicate_content_merges_all_provenance_locations`, `test_cleaner_dedup_provenance_sets_chunk_page_range`, `test_retrieval_and_rrf_preserve_chunk_provenance`, `test_query_embedding_does_not_block_async_retrieval_loop`, `test_retriever_preserves_document_scope_when_pgvector_falls_back`, `test_cleaner_dedup_keeps_page_coverage_for_quality_gate`, `test_small_adjacent_ocr_blocks_are_coalesced_within_section`

### server/tests/test_document_title_update.py
- **Top-level functions:**
  - `test_title_validation_rejects_blank_control_or_oversized`, `test_title_trims_and_rejects_other_metadata`, `test_rename_permissions_precede_write_and_keep_identity`, `test_rename_rechecks_permission_after_document_lock`, `test_title_route_maps_domain_errors_without_leaking`

### server/tests/test_document_upload_conflicts.py
- **Top-level functions:**
  - `test_form_upload_duplicate_is_cleaned_up_and_reported`, `test_workspace_form_upload_maps_duplicate_to_http_409`, `test_concurrent_duplicate_conflict_during_flush_is_cleaned_and_translated`, `test_presigned_confirm_maps_duplicate_to_http_409`, `test_committed_version_serializes_capabilities_without_lazy_io`, `test_every_supported_extension_completes_presigned_control_plane`, `test_index_lock_targets_version_when_parent_is_outer_joined`, `test_ingestion_dispatch_failure_remains_durably_queued`, `test_ingestion_dispatcher_terminalizes_job_without_document_version`, `test_index_reconciles_graph_completed_before_vector_publish`

### server/tests/test_e2e_pipeline.py
- **Top-level functions:**
  - `_collect_until_terminal`, `test_e2e_greeting_flow`, `test_greeting_short_circuits_without_retrieval`, `test_ordinary_chat_applies_shared_source_policy_before_publication`, `test_e2e_document_query_flow`, `test_e2e_guardrails_block`, `test_guardrails_failure_is_fail_closed`, `test_e2e_requires_conversation`, `test_e2e_cancel_stream`, `test_e2e_conversation_auto_title`, `test_conversation_auto_title_fallback_is_not_retried`

### server/tests/test_email_transport.py
- **Top-level functions:**
  - `synthetic_smtp_settings`, `test_only_gmail_display_group_separators_are_removed`, `test_smtp_transport_tls_and_timeout`, `test_connection_is_closed_on_auth_failure`, `test_smtp_headers_utf8_and_quit_failure_do_not_report_false_negative`, `test_refused_recipient_is_failure_and_logs_hide_pii`, `test_smtp_exception_log_does_not_expose_password_or_recipient`, `test_concurrent_otp_delivery_does_not_report_sent_early`

### server/tests/test_execution_json_logging.py
- **Top-level functions:**
  - `test_production_formatter_always_emits_one_parseable_json_line`, `test_production_exception_metadata_does_not_append_secret_traceback`, `test_real_execution_event_stays_structured_after_production_formatting`, `test_untrusted_header_never_becomes_log_or_response_correlation`, `test_parallel_http_requests_keep_own_safe_correlation_and_restore_parent`

### server/tests/test_google_login_return.py
- **Top-level functions:**
  - `request`, `test_google_login_binds_tab_origin_in_state`, `test_google_origin_rejects_untrusted_redirects_before_state`, `test_google_state_stores_origin_in_redis_payload`, `test_request_logging_does_not_store_oauth_query_values`

### server/tests/test_graph_processing_status.py
- **Top-level functions:**
  - `test_graph_reader_fails_closed_while_publication_is_unresolved`, `test_completed_workspace_graph_requires_processed_status`, `test_version_two_workspace_graph_marker_is_supported`, `test_failed_marker_is_not_treated_as_completed`, `test_processed_text_graph_does_not_require_multimodal_completion`, `test_wrong_workspace_or_backend_is_not_completed`, `test_internal_graph_llm_uses_controlled_fallback_models`, `test_internal_graph_llm_rejects_provider_control_message`, `test_invalid_lightrag_cache_entries_are_purged`, `test_explicit_request_model_never_uses_internal_fallback`, `test_vision_wrapper_forwards_image_data_to_provider`, `test_cloudcode_detects_openai_style_image_payload`, `test_multimodal_chunks_are_committed_before_document_status`

### server/tests/test_graph_source_identity.py
- **Classes:**
  - `Store` (methods: __init__, get_by_id, get_by_ids, upsert)
  - `SourceScopedSDK` (methods: __init__, ainsert_custom_chunks)
- **Top-level functions:**
  - `test_identical_text_in_two_explicit_sources_keeps_both_identities_and_paths`, `test_explicit_source_preserves_chunker_configuration_and_async_chunker`, `test_explicit_sources_reject_misaligned_or_duplicate_identity`, `test_failed_graph_insert_is_not_reported_as_success`, `test_legacy_sdk_and_content_identity_keep_existing_raw_path`, `test_incomplete_graph_provenance_fails_closed`, `test_actual_lightrag_sdk_preserves_duplicate_sources_and_delete_isolation`

### server/tests/test_guardrails_keyword_boundaries.py
- **Top-level functions:**
  - `test_benign_learning_terms_are_not_restricted_substrings`, `test_actual_restricted_words_and_unicode_phrases_stay_detected`, `test_output_rail_still_detects_real_toxic_tokens`, `test_live_skill_question_passes_configured_input_rails`, `test_custom_keyword_matching_does_not_treat_regex_as_code`

### server/tests/test_hybrid_retriever_graph.py
- **Top-level functions:**
  - `test_hybrid_candidate_pool_is_deep_but_bounded_for_agent_reranking`, `test_cross_encoder_cannot_drop_top_lexical_evidence`, `test_bm25_fallback_tokenizer_removes_unicode_punctuation`, `test_bm25_tokenizes_each_chunk_only_once_per_query`, `test_postgres_fts_query_is_bounded_and_uses_or_semantics`, `test_bm25_prefers_indexed_postgres_fts`, `test_graph_search_requests_text_context_without_intermediate_answer`, `test_graph_workspace_namespace_is_stable_and_isolated`, `test_graph_evidence_similarity_prefers_source_overlap`, `test_graph_timeout_keeps_warmup_running`

### server/tests/test_internet_course_e2e.py
- **Top-level functions:**
  - `test_table_case_scope_matches_its_declared_metadata_sources`, `test_image_case_does_not_force_a_landmark_absent_from_the_fixture`, `test_conversation_creation_refreshes_auth_before_sending_the_request`, `test_localized_markdown_steps_keep_their_content`, `test_step_heading_does_not_hide_a_missing_body`, `test_nested_items_and_duplicate_step_numbers_do_not_inflate_count`, `test_bulleted_localized_steps_are_counted_without_counting_body_bullets`, `test_interrupted_evaluation_preserves_incomplete_progress`

### server/tests/test_learner_context.py
- **Top-level functions:**
  - `test_explicit_teaching_requests_only`, `test_quiz_trend_uses_same_scale_valid_time_and_deduped_attempts`, `test_context_live_scoping_corrections_activity_and_no_grade`

### server/tests/test_learning_decision_benchmark.py
- **Top-level functions:**
  - `test_student_split_is_deterministic_and_has_no_identity_overlap`, `test_current_response_cannot_change_its_prediction_or_another_students_history`, `test_smoothed_mastery_avoids_certainty_after_single_observation`, `test_scenarios_use_real_agent_and_versioned_tools`, `test_time_limit_uses_tightest_goal_and_does_not_exceed_five_minutes`

### server/tests/test_learning_planner.py
- **Top-level functions:**
  - `event`, `test_reject_invalid_event`, `test_wallclock_dst_and_z_python310`, `test_reject_invalid_work`, `test_migration_upgrade_downgrade_in_isolated_schema`, `planner`, `test_personal_goal_settings_scope_retry_and_conflict`, `test_reject_invalid_personal_goal`, `test_work_crud_acl_retry_versions_pagination`, `test_recurring_override_series_export_and_delete`, `test_linked_work_all_day_bounds_and_reminder_dedup`

### server/tests/test_learning_reminders.py
- **Top-level functions:**
  - `evening`, `test_card_due_never_counts_new_known_future_or_corrupt_card`, `test_no_background_queries_before_opted_in_evening_check`, `test_learning_reminders_scoped_idempotent_and_do_not_expose_answers`, `test_unread_items_suppress_repeated_reminders`, `test_finished_or_never_started_artifacts_are_not_unfinished_work`, `test_reminder_queries_execute_on_postgres_without_unscoped_matches`, `test_reminder_api_uses_authenticated_user_and_commits_only_new_notifications`, `test_reminder_api_rejects_invalid_timezone_before_notifications`

### server/tests/test_model_availability.py
- **Top-level functions:**
  - `test_provider_probe_distinguishes_missing_key_from_failed_check`, `test_provider_probe_refresh_bypasses_cached_model_list`, `test_provider_probe_unions_models_across_multiple_keys`, `test_provider_probe_partial_failure_is_inconclusive_for_missing_models`, `test_model_info_keeps_legacy_boolean_and_reason`, `test_cloudcode_alias_publishes_exact_upstream_route`, `test_catalog_publishes_direct_image_ids_and_measured_capacity`, `test_capacity_failure_does_not_hide_models`, `test_alias_quota_and_recent_access_are_checked_on_upstream`, `test_retired_cloudcode_route_is_not_reported_as_exhausted_quota`, `test_model_access_block_keeps_reported_quota_but_disables_selection`, `test_cloudcode_catalog_tracks_reported_flash_ids`, `test_reported_cloudcode_flash_quota_is_listed_as_available`, `test_cloudcode_catalog_explains_availability`, `test_image_key_validation_is_shared_with_catalog`, `test_catalog_uses_generation_outcome_per_model`, `test_provider_list_missing_model_is_removed_from_catalog`, `test_cloudflare_current_upstream_ids_are_selectable`, `test_reported_provider_models_with_no_quota_remain_visible`, `test_catalog_only_contains_models_reported_by_connected_sources`, `test_unconfigured_catalog_and_available_list_are_empty`, `test_cloudcode_catalog_never_synthesizes_rows_when_account_listing_fails`, `test_configured_key_keeps_supported_model_when_probe_is_inconclusive`, `test_cloudcode_catalog_requires_reported_supported_upstream_ids`, `test_cloudcode_account_list_hides_retired_quota_rows`

### server/tests/test_model_comparison.py
- **Top-level functions:**
  - `_run_files`, `test_model_comparison_reports_only_complete_exact_model_runs`, `test_model_comparison_refuses_fallback_and_small_sample`, `test_model_comparison_refuses_incomplete_run`, `test_model_comparison_requires_dataset_checksum`, `test_model_comparison_rejects_small_split_before_provider_calls`, `test_model_comparison_rejects_dataset_changed_between_models`

### server/tests/test_native_multimodal_rag.py
- **Top-level functions:**
  - `test_asset_specs_preserve_native_locator_and_are_deterministic`, `test_table_profile_preserves_categories_from_all_rows_before_prompt_truncation`, `test_table_profile_handles_escaped_pipes_and_malformed_input`, `test_caption_without_image_bytes_stays_out_of_native_visual_index`, `test_native_asset_reconcile_prunes_rows_absent_from_canonical_content`, `test_storage_vector_normalizes_and_pads_without_changing_native_dimension`, `test_asset_specs_ignore_expired_parser_temp_image_paths`, `test_captionless_image_gets_a_citation_anchor_chunk`, `test_video_keyframe_becomes_visual_asset_with_temporal_locator`, `test_standalone_image_upload_anchors_original_object_for_native_search`, `test_evidence_agent_selects_native_modality_tools`, `test_native_rrf_preserves_artifact_identity_and_modality`, `test_retrieval_adapter_keeps_native_artifact_id_and_locator`, `test_retrieval_adapter_uses_channel_relevance_instead_of_raw_rrf_score`, `test_retrieval_adapter_prefers_cross_encoder_rerank_score`, `test_retrieval_adapter_saturates_unbounded_bm25_score`, `test_agent_hydrates_only_bounded_retrieved_visual_evidence`

### server/tests/test_notifications_product.py
- **Top-level functions:**
  - `test_terminal_job_notifications_are_stable_and_hide_internal_errors`, `test_document_job_uses_document_author_and_requires_current_membership`, `test_approval_notification_is_scoped_to_run_owner`, `test_review_reminder_requires_due_scoped_mastery_and_deduplicates`

### server/tests/test_offline_tokenizers.py
- **Top-level functions:**
  - `offline_cache`, `test_bundled_tokenizers_seed_empty_cache_without_network`, `test_corrupted_cache_is_replaced_atomically_from_bundled_asset`, `test_corrupt_or_missing_bundled_asset_never_fetches_remote`, `test_disabled_or_unprovisioned_cache_fails_closed`, `test_concurrent_cold_loads_keep_complete_verified_cache`, `test_lightrag_default_tokenizer_uses_seeded_cache_offline`

### server/tests/test_openrouter_provider.py
- **Top-level functions:**
  - `test_free_completion_uses_only_declared_route`, `test_free_stream_and_rate_limit`, `test_manual_openrouter_route_requires_user_key`

### server/tests/test_otp_atomicity.py
- **Top-level functions:**
  - `otp_fixture`, `test_verified_marker_cannot_authorize_an_unrelated_code`, `test_parallel_verification_and_proof_consumption_are_single_use`, `test_parallel_direct_consumption_is_single_use`, `test_wrong_attempt_budget_also_applies_to_verified_proofs`, `test_expired_proof_does_not_regain_default_lifetime`, `test_unbound_legacy_marker_is_not_a_reset_credential`, `test_public_verify_api_rejects_foreign_email_and_intent`, `test_resend_cannot_validate_or_delete_a_replaced_code`

### server/tests/test_personal_learning_progress.py
- **Top-level functions:**
  - `test_profile_uses_authenticated_user_and_workspace_acl`, `test_profile_denies_nonmember_before_read`, `test_summary_pagination_is_personal_and_excludes_document_bodies`, `test_study_confirmation_preserves_answers_and_does_not_create_mastery`, `test_existing_progress_save_keeps_manual_completion`, `test_foreign_artifact_returns_404_without_write`, `test_completion_cannot_be_a_client_grade`, `test_postgres_summary_and_profile_queries_execute_without_writes`

### server/tests/test_personal_settings_notifications.py
- **Top-level functions:**
  - `test_preferences_reject_unbounded_unknown_or_foreign_fields`, `test_progress_requires_actual_unfinished_response`, `test_disabled_reminders_make_no_queries`, `test_settings_api_persistence_revision_validation_and_principal_scope`, `test_specific_reminders_own_data_deadlines_replay_and_preference_categories`, `test_inbox_filters_and_read_boundary_are_scoped`, `test_calendar_reminders_across_authorized_workspaces_before_digest_hour`, `test_inbox_pagination_is_stable_for_equal_creation_times`

### server/tests/test_personal_surface_acceptance.py
- **Top-level functions:**
  - `test_recall_defaults_to_authenticated_entity_not_workspace`, `test_recall_foreign_conversation_rejected_before_search`, `test_invalid_quiz_score_rejected_by_schema`, `test_invalid_quiz_attempt_does_not_mutate_assessment`, `test_waiting_practice_write_refreshes_preloaded_state`

### server/tests/test_product_security_contracts.py
- **Top-level functions:**
  - `test_logout_revokes_current_refresh_token_from_body_or_cookie`, `test_logout_revokes_authenticated_session_without_refresh_body`, `test_access_token_requires_live_matching_refresh_session`, `test_login_and_refresh_bind_access_token_to_persisted_session`, `test_refresh_rechecks_token_after_acquiring_user_lock`, `test_change_password_revokes_sessions_under_user_lock`, `test_password_reset_revokes_sessions_under_user_lock`, `test_otp_request_fails_closed_without_redis`, `test_otp_request_redis_outage_returns_503`, `test_redis_dependency_yields_none_once_when_connection_fails`, `test_memory_extraction_signal_only_accepts_durable_user_facts`, `test_legacy_process_router_is_not_mounted`, `test_upload_validation_rejects_spoofed_pdf_and_archive_bomb`, `test_required_malware_scan_fails_closed_and_restores_stream`, `test_agent_budget_reconciles_provider_usage_after_preflight_reservation`, `test_cloudcode_usage_metadata_is_parsed_for_agent_cost_accounting`, `test_progressive_search_never_returns_foreign_workspace_chunks`, `test_memori_cache_invalidation_covers_shared_conversation_authors`, `test_p2_request_requires_room_for_all_four_agents`, `test_chat_image_validation_rejects_invalid_mime_signature_and_size`, `test_runtime_model_prefers_provider_selected_model`, `test_manual_enrichment_retry_reuses_active_job`, `test_readiness_checks_cache_and_durable_celery_broker`, `test_optional_evaluation_package_does_not_block_runtime_readiness`, `test_stream_context_cleanup_tolerates_generator_finalization_in_copied_context`, `test_chat_provider_stream_has_a_first_item_deadline`, `test_conversation_list_reports_total_beyond_the_first_page`, `test_failed_staged_edit_preserves_the_existing_branch`, `test_edit_pipeline_uses_flush_only_until_branch_publication`, `test_failed_agent_result_stops_before_edit_finalization`, `test_second_edit_on_same_conversation_is_rejected`, `test_staged_study_run_rolls_back_without_dispatch`, `test_committed_study_outbox_dispatches_and_records_task`, `test_study_outbox_broker_failure_remains_pending_for_retry`, `test_study_retry_reenters_durable_queued_dispatch_state`, `test_provider_usage_survives_asyncio_wait_for_context_boundary`, `test_google_callback_exchanges_one_time_code_without_tokens_in_url`, `test_google_login_stores_tab_nonce_without_forcing_repeat_consent`, `test_google_login_rejects_missing_oauth_client_before_creating_state`, `test_google_oauth_configuration_requires_client_id_and_secret`, `test_cloudcode_oauth_rejects_missing_google_client`, `test_google_login_requires_verified_identity_and_rejects_conflicting_link`, `test_google_cloudcode_link_cannot_replace_another_owners_token`, `test_retired_cloudcode_model_does_not_disable_other_models`, `test_successful_staged_edit_replaces_branch_only_at_done`, `test_cloudcode_account_list_serializes_visible_accounts`, `test_background_ai_scope_sets_and_resets_user_providers`, `test_chat_requests_reject_removed_mode_flags`, `test_cloudcode_sensitive_routes_require_authentication`, `test_memori_mutations_are_scoped_to_entity_and_workspace`, `test_conversation_history_returns_latest_window_in_chronological_order`, `test_provider_stream_does_not_fallback_after_partial_output`, `test_redis_rate_counter_does_not_grow_after_limit`, `test_provider_health_uses_caller_cloudcode_scope`, `test_user_api_key_store_preserves_other_users_and_encrypts_secrets`, `test_credential_key_rotation_reads_retired_key_and_reencrypts`, `test_unreadable_user_api_key_is_quarantined_instead_of_breaking_catalog`

### server/tests/test_provider_availability.py
- **Top-level functions:**
  - `isolate_probe_cache`, `test_capacity_percentage_requires_a_real_denominator`, `test_runtime_outcomes_are_scoped_to_user_model_and_credential`, `test_runtime_error_classification_keeps_quota_payment_and_retirement_distinct`, `test_cloudflare_allowance_uses_analytics_and_fails_closed`, `test_groq_daily_requests_and_stability_credits_are_distinct`, `test_key_and_model_endpoints_share_authentication_and_capacity`, `test_auth_rejection_and_transient_probe_errors_are_distinct`, `test_concurrent_probes_share_work_but_users_and_key_changes_do_not`, `test_transient_probe_retains_only_previous_source_report_and_success_removes_it`, `test_stale_key_validation_does_not_validate_new_credentials`, `test_image_aliases_publish_exact_configured_upstream`, `test_together_is_removed_and_stale_selection_cannot_dispatch`, `test_manual_image_route_calls_exact_upstream_without_fallback`, `test_catalog_does_not_build_routes_without_account_access`, `test_image_catalog_uses_unified_status_and_required_response_fields`, `test_image_api_generates_only_inside_authenticated_provider_scope`, `test_authenticated_image_key_cannot_publish_unreported_model`, `test_openrouter_free_route_rejects_paid_models`, `test_image_auto_never_calls_model_missing_from_upstream_report`

### server/tests/test_public_dataset_pilot.py
- **Top-level functions:**
  - `test_candidate_images_resolve_only_known_paths_without_recursive_scan`, `test_bm25_retrieval_ranks_matching_document_first`, `test_rrf_combines_rankings_deterministically`, `test_weighted_rrf_matches_product_channel_priorities`, `test_rank_can_exclude_channels_below_product_threshold`, `test_weighted_text_baseline_matches_native_fusion_without_native_assets`, `test_binary_metrics_report_confusion_and_f1`

### server/tests/test_public_run_contract.py
- **Top-level functions:**
  - `test_all_surfaces_share_outcome_and_cancellation_contract`, `test_handoff_is_terminal_but_not_task_completion_or_durable_resume`, `test_message_uses_actual_author_surface_and_never_private_config`, `test_only_fixed_p3_recovery_may_advertise_recovery`, `test_explicit_actor_wait_queue_is_not_p3_recovery`, `test_peer_question_is_not_inferred_as_root_wait_and_staged_is_not_committed`, `test_history_schema_projects_committed_contract_without_mutating_saved_metadata`, `test_unknown_side_effect_requires_approval_before_any_handler`, `test_closed_actor_question_does_not_advertise_waiting_or_new_turn`

### server/tests/test_quiz_server_grading.py
- **Top-level functions:**
  - `grading_quiz`, `test_public_quiz_grades_stored_key_not_forged_summary`, `test_public_invalid_quiz_answers_do_not_create_observations`, `test_public_quiz_owner_boundary_precedes_grading`, `test_public_invalid_stored_key_fails_closed`

### server/tests/test_rag_shutdown_lifecycle.py
- **Top-level functions:**
  - `test_slow_worker_is_cancelled_before_other_workers_and_stores`, `test_wrapped_priority_function_is_stopped_before_storage`, `test_storage_timeout_is_explicit_and_cancels_storage_task`, `test_caller_cancellation_is_not_swallowed`, `test_legacy_stream_uses_registered_hybrid_instead_of_full_query`

### server/tests/test_ragtruth_locked_check.py
- **Top-level functions:**
  - `test_locked_selection_is_label_independent_and_uses_distinct_test_sources`, `test_locked_selection_excludes_train_other_tasks_and_bad_quality`

### server/tests/test_research_audit.py
- **Top-level functions:**
  - `test_bootstrap_is_paired_and_reproducible`, `test_bootstrap_rejects_invalid_samples`, `test_bootstrap_detects_positive_constant_difference`, `test_retrieval_validates_identity_and_support`, `test_critic_errors_are_not_hallucinations_or_complete_success`, `test_critic_rejects_duplicate_or_invalid_predictions`, `test_binary_metrics_reject_empty_and_unaligned_inputs`, `test_factual_detector_does_not_confuse_revision_with_hallucination`, `test_snapshot_hash_detects_case_or_source_change`, `test_review_form_does_not_disclose_model_or_gold`, `test_human_review_does_not_count_uncertain_or_blank_as_negative`, `test_ai_review_scoring_cannot_claim_human_validation`, `test_ai_review_preserves_blank_form_and_source_hashes`, `test_ai_review_rejects_misattribution_or_invalid_labels`, `test_official_adapter_fails_before_import_for_invalid_or_unlabelled_gold`, `test_chat_review_preserves_sources_without_runtime_scores`, `test_image_review_preserves_actual_or_legacy_question`, `test_official_adapter_uses_upstream_alignment_and_numeric_rules`, `test_runner_versions_are_runtime_versions_not_stale_copies`, `test_runner_source_hash_tracks_code_not_generated_results`

### server/tests/test_semantic_splitter_offline.py
- **Top-level functions:**
  - `test_missing_local_nltk_uses_fallback_without_download`, `test_offline_sentence_offsets_and_spelling_are_preserved`, `test_available_local_tokenizer_remains_enabled`

### server/tests/test_source_constraint.py
- **Top-level functions:**
  - `source_principal`, `user_id`, `workspace_id`, `source_run_cleanup`, `_request`, `test_constraint_is_optional_and_does_not_restore_source_modes`, `test_source_only_rejects_unsupported_image_and_unverified_budget`, `test_source_constraint_separates_cache_and_persists_typed_recovery_scope`, `_register_result`, `test_real_pipeline_source_only_uses_p3_and_saves_truthful_no_evidence`, `test_real_pipeline_source_only_failure_is_an_error_not_missing_evidence`, `test_source_only_draft_prompt_and_provenance_are_actual_and_model_is_preserved`, `test_source_only_checkpoint_recovers_without_policy_downgrade_or_duplicate_publication`, `test_source_only_publication_rejects_unverified_or_non_document_output`, `test_source_only_supported_answer_is_verified_and_rechecks_document_access`, `test_source_only_rechecks_each_retained_fact_without_borrowing_support`, `test_source_only_allows_existing_verified_partial_builders`

### server/tests/test_structured_overview.py
- **Top-level functions:**
  - `test_structured_overview_uses_only_selected_source_version`

### server/tests/test_study_artifact_render_contract.py
- **Top-level functions:**
  - `test_comparison_requires_two_distinct_documents`, `test_comparison_accepts_two_sources`, `test_structured_comparison_preserves_source_columns_and_literal_pipes`, `test_structured_comparison_rejects_incomplete_contract`, `test_comparison_refuses_unreadable_second_source_before_generation`, `test_podcast_preserves_equivalent_labels_and_multiline_turns`, `test_podcast_never_invents_speaker_turns_from_prose`, `test_plan_recognizes_decomposed_bold_day_headings`, `test_build_context_combines_manual_text_with_selected_documents`, `test_mind_map_payload_preserves_hierarchy`, `test_audio_payload_has_chapters_and_duration`, `test_planning_payloads_are_structured_for_product_renderers`, `test_study_plan_separates_source_answers_from_progress_tasks`, `test_english_study_plan_preserves_days_duration_and_reference_answers`, `test_plan_normalization_preserves_facts_and_accepts_equivalent_markdown`, `test_english_plan_prompt_provides_exact_parser_shape`, `test_canvas_payload_creates_columns`, `test_mock_exam_payload_has_timing_questions_and_answer_key`, `test_mock_exam_payload_separates_multiple_choice_and_essay_questions`, `test_faq_payload_separates_hint_before_answer`, `test_case_study_payload_separates_learning_workspace`, `test_comparison_payload_builds_source_matrix_and_synthesis`, `test_annotated_reading_payload_preserves_excerpt_and_margin_notes`, `test_selected_model_error_does_not_silently_fallback`, `test_auto_model_can_use_deterministic_quiz_fallback`

### server/tests/test_study_asset_authorization.py
- **Top-level functions:**
  - `artifact`, `test_asset_policy_accepts_own_canonical_namespace`, `test_asset_policy_rejects_foreign_or_noncanonical_keys`, `test_manual_create_rejects_server_asset_fields_before_write`, `test_legacy_foreign_visual_metadata_is_denied_before_object_read`, `test_legacy_foreign_export_metadata_cannot_download_or_delete`, `test_export_status_does_not_advertise_foreign_media`

### server/tests/test_study_audio_export.py
- **Top-level functions:**
  - `tts_service`, `test_requested_podcast_duration_is_explicit_and_bounded`, `test_pacing_rejects_silence_padding_or_extreme_stretch`, `test_measured_audio_pacing_matches_target_without_padding`, `test_synthesis_preserves_long_text_and_publishes_only_completed_output`, `test_synthesis_retries_transient_errors_with_fresh_client`, `test_synthesis_bounds_retries_and_cleans_partial_output`, `test_synthesis_does_not_retry_permanent_http_errors`, `test_synthesis_propagates_cancellation_without_retry`, `test_live_existing_huhuhu_podcast_export_and_download`

### server/tests/test_study_evaluation_provenance.py
- **Top-level functions:**
  - `test_source_fingerprint_tracks_application_and_runner_content`, `test_study_resume_rejects_changed_model_or_instruction`, `test_study_prompt_snapshot_requires_correct_language_and_all_tasks`, `test_media_probe_preserves_download_evidence_and_rejects_non_media`

### server/tests/test_study_export_recovery.py
- **Top-level functions:**
  - `cleanup_async_singletons`, `export_env`, `set_job`, `prepare`, `asset_key`, `render`, `test_mutable_lesson_image_is_not_cached_after_regeneration`, `test_expired_claim_recovers_once_with_prepublished_task_id`, `test_fresh_claim_does_not_enqueue`, `test_unusable_timestamp_does_not_make_an_unbounded_claim`, `test_expired_processing_claim_cannot_duplicate_active_render`, `test_missing_cached_object_after_download_409_is_recoverable_by_post`, `test_existing_cached_object_stays_idempotently_completed`, `test_legacy_video_cache_is_not_reported_ready_or_downloaded`, `test_current_video_cache_remains_ready`, `test_markdown_post_is_still_immediately_ready`, `test_fast_worker_completion_is_not_overwritten_after_publish`, `test_enqueue_failure_is_retryable`, `test_publish_error_cannot_clobber_worker_or_new_claim`, `test_worker_does_not_render_when_lock_is_held`, `test_duplicate_or_superseded_delivery_does_not_render`, `test_worker_does_not_resurrect_invalidated_job`, `test_worker_completes_with_lock_held_and_preserves_metadata`, `test_worker_failure_has_bounded_retry_or_terminal_state`, `test_media_contract_failure_is_terminal_and_preserves_the_actionable_reason`, `test_superseded_render_cannot_publish_or_fail_newer_claim`, `test_workspace_denial_precedes_recovery`

### server/tests/test_study_flashcard_response.py
- **Top-level functions:**
  - `_deck`, `test_deck_response_omits_only_irrecoverable_legacy_cards`, `test_deck_response_maps_supported_legacy_card_aliases`

### server/tests/test_study_lesson_shots.py
- **Top-level functions:**
  - `test_narration_parts_keep_complete_sentences_when_shot_count_allows`, `test_narration_parts_keep_qualifier_with_its_claim`, `test_narration_parts_preserve_every_word_and_count_with_uneven_sentences`, `test_narration_parts_prefer_clause_boundaries_if_too_few_sentences`, `test_narration_parts_reject_insufficient_text_without_duplicating_it`

### server/tests/test_study_lesson_slide.py
- **Top-level functions:**
  - `test_slide_reference_choices_resolve_to_server_owned_source_spans`, `test_slide_references_reject_invalid_ids_and_generated_text`, `test_slide_label_quote_rejects_ranges_and_nontext_or_unmatched_values`, `test_slide_label_quotes_preserve_operators_and_restore_source_case`, `test_slide_labels_are_matched_from_narration_not_forced_to_presegmented_chunks`, `test_slide_label_ids_select_only_server_owned_contiguous_narration`, `test_slide_label_ids_reject_invalid_or_duplicate_references`, `test_slide_source_options_are_bounded_for_a_long_narration`, `test_slide_text_is_extractive_not_a_generated_claim`, `test_slide_rejects_unsupported_or_malformed_copy`, `test_slide_layout_enforces_label_cardinality`, `test_slide_does_not_render_unprocessed_math_markup`, `test_slide_renders_readable_bounded_text_without_truncation`, `test_slide_does_not_crop_illustration_foreground`, `test_export_frame_preserves_the_composed_preview_typography`

### server/tests/test_study_lesson_video.py
- **Top-level functions:**
  - `visual_plan_provider`, `_artifact`, `test_lesson_image_prompt_is_grounded_in_narration_and_scene`, `test_lesson_frames_are_distinct_and_keep_scene_content`, `test_lesson_frames_do_not_overlay_ui_language_artifact_title`, `test_ai_lesson_frame_preserves_all_image_pixels_without_text_overlay`, `test_image_text_gate_counts_structured_ocr_not_provider_promise`, `test_image_text_gate_fails_closed_on_engine_error`, `test_image_gate_rejects_confident_labels_and_notation`, `test_visual_plan_is_batched_cached_and_does_not_send_narration_to_images`, `test_visual_plan_corrects_bad_json_once_before_persisting`, `test_visual_plan_does_not_retry_bad_json_indefinitely`, `test_visual_plan_correction_requests_only_missing_or_invalid_shots`, `test_visual_plan_uses_valid_example_and_pinpoints_layout_cardinality`, `test_visual_plan_correction_receives_rejected_draft_without_valid_prefix`, `test_visual_plan_never_publishes_successful_prefix_when_later_batch_fails`, `test_visual_plan_rejects_written_surfaces_before_generating_images`, `test_visual_plan_syntax_repair_keeps_complete_contract`, `test_visual_plan_only_collapses_identical_provider_echoes`, `test_visual_plan_regenerates_outdated_policy_without_deleting_images`, `test_visual_plan_rejects_invalid_contract_without_image_calls`, `test_visual_plan_allows_detailed_internal_art_direction_without_expanding_slide_copy`, `test_visual_planning_detects_script_changes_before_commit`, `test_visual_planning_rejects_invalid_counts_before_provider`, `test_visual_planning_rejects_empty_narration_before_provider`, `test_export_rejects_images_from_old_quality_policy`, `_probe_payload`, `test_final_video_gate_corrects_and_remeasures_the_reported_boundary_regression`, `test_video_gate_does_not_hide_large_or_missing_narration`, `test_lesson_visual_quota_uses_local_fallback_and_reuses_it`, `test_narration_parts_preserve_every_word`, `test_lesson_shot_plan_has_fifteen_to_twenty_images`, `test_lesson_shot_plan_can_expand_to_twenty_images`, `test_shot_generation_reuses_checkpoint_but_force_regenerates`, `test_lesson_shot_retries_malformed_provider_image`, `test_dense_text_images_get_one_retry_and_are_never_persisted`, `test_video_partial_failure_is_not_hidden_by_generic_error`, `test_auto_image_text_correction_uses_native_reference_and_keeps_ocr_gate`, `test_native_reference_edit_cannot_publish_a_repaint_even_if_ocr_passes`, `test_reference_edit_fidelity_bounds_appearance_change`, `test_native_reference_edit_receipt_is_required_for_policy_and_export`, `test_duplicate_provider_image_does_not_complete_video`, `test_pollinations_requires_key_and_uses_authenticated_endpoint`, `test_lesson_shot_retries_short_provider_quota_then_succeeds`, `test_lesson_image_auto_uses_another_configured_provider_after_quota`, `test_lesson_shot_does_not_retry_hours_long_quota`, `test_export_rejects_missing_shots`, `test_export_rejects_stale_shot_narration`, `test_export_rejects_english_narration_labeled_vietnamese`, `test_export_rejects_english_scene_title_with_vietnamese_narration`, `test_podcast_export_uses_requested_language_voices`, `test_export_uses_each_of_twenty_shots_with_matching_speech`, `test_export_pairs_each_frame_with_its_spoken_part`, `test_lesson_timing_uses_measured_speech_within_the_existing_contract`, `test_lesson_timing_still_rejects_missing_or_extreme_narration`, `test_lesson_frame_and_audio_produce_playable_mp4`, `test_real_fifteen_shot_export_has_bounded_measured_audio_and_video`, `test_real_mp4_boundary_correction_keeps_audio_and_video_above_four_minutes`

### server/tests/test_study_notebook_atomicity.py
- **Top-level functions:**
  - `notebook_output`, `payload`, `test_concurrent_notebook_saves_refresh_locked_output_and_create_one_note`, `test_notebook_failure_rolls_back_fact_and_saved_marker_together`, `test_notebook_unknown_output_id_never_calls_memory_writer`

### server/tests/test_study_quality_service.py
- **Top-level functions:**
  - `test_internal_json_operation_cannot_choose_image_route_from_quoted_data`, `test_plan_review_keeps_all_days_facts_and_numbers_within_existing_unit_budget`, `test_flashcards_use_complete_original_source_review_for_translation`, `test_strict_study_shapes_match_render_contract`, `test_study_label_normalization_keeps_answer_content`, `test_faq_selects_source_supported_examples_without_claiming_global_absence`, `test_long_structured_artifacts_reserve_space_for_required_final_sections`, `test_quality_markers_normalize_vietnamese_d_stroke`, `test_mock_exam_answer_parser_accepts_essay_type_and_points`, `test_mock_exam_answer_parser_preserves_italic_explanation_and_section_boundary`, `test_lesson_visual_quota_failure_returns_retryable_message`, `test_study_generation_falls_back_to_auto_for_retired_selected_model`, `test_study_generation_falls_back_to_auto_on_selected_model_quota`, `test_five_minute_structural_fallback_builds_valid_source_bound_scenes`, `test_five_minute_fallback_uses_prose_not_plot_ocr_as_narration`, `test_five_minute_fallback_preserves_complete_source_sentences_instead_of_cutting_at_eighty_words`, `test_five_minute_fallback_does_not_pad_incomplete_source_into_the_last_scene`, `test_five_minute_fallback_rejects_long_plot_ocr_without_inventing_speech`, `test_five_minute_fallback_translates_english_source_for_vietnamese_video`, `test_five_minute_fallback_rejects_bad_source_translation`, `test_five_minute_fallback_retries_incomplete_batch_without_fabricating_passages`, `test_source_translation_repairs_only_bad_passage_contract_once`, `test_source_translation_may_reorder_but_never_change_numbers`, `test_source_translation_repairs_only_bad_numeric_passage_once`, `test_outline_honors_explicit_requested_topic_range`, `test_five_minute_english_scene_labels_are_parsed`, `test_five_minute_quality_rejects_english_narration_labeled_vietnamese`, `test_lesson_language_check_accepts_vietnamese_prose_with_english_terms`, `test_lesson_language_check_rejects_mismatched_visible_scene_text`, `test_five_minute_quality_rejects_english_image_text_with_vietnamese_speech`, `test_five_minute_fallback_rejects_source_too_short_for_real_narration`, `test_five_minute_quality_rejects_fake_duration_from_short_narration`, `source_chunks`, `test_quiz_contract_accepts_complete_grounded_questions`, `test_quiz_contract_rejects_invalid_options_and_duplicate_questions`, `test_evidence_map_does_not_claim_an_unrelated_chunk`, `test_five_minute_lesson_requires_renderable_scene_contract`, `test_podcast_requires_two_speakers`, `test_system_contract_cannot_be_replaced_by_custom_user_instruction`, `test_video_generation_has_room_for_all_scenes_without_expanding_other_tasks`, `test_lesson_scene_generation_is_bounded_and_preserves_original_evidence`, `test_lesson_rejects_incomplete_outline_without_inventing_scenes`, `test_lesson_scene_failure_does_not_publish_partial_script`, `test_mock_exam_counts_and_repair_failures_are_system_owned`, `test_repair_draft_is_bounded_untrusted_task_data_not_source`, `test_english_faq_labels_are_parsed_and_pass_the_bilingual_contract`, `test_faq_contract_rejects_an_item_with_missing_learning_fields`, `test_study_citation_map_deduplicates_sources_and_maps_units`, `test_semantic_quality_only_repairs_critical_failures`, `test_mock_exam_accepts_equivalent_complete_answer_keys`, `test_mock_exam_does_not_infer_an_absent_answer`, `test_case_parser_retains_hints_after_nested_evidence_headings`, `test_english_podcast_preserves_actual_speakers_and_turns`, `test_lesson_fallback_keeps_identifier_leading_passages_in_vietnamese`, `test_original_source_review_requires_complete_quoted_support`, `test_original_source_review_resolves_indices_to_server_owned_original_quotes`, `test_lesson_source_review_excludes_only_scene_timing_not_narration_numbers`, `test_lesson_review_preserves_every_scene_field_and_extra_text`, `test_dialogue_review_preserves_context_and_rejects_unsupported_premises`, `test_dialogue_review_batches_without_splitting_segments_or_losing_type`, `test_dialogue_contract_requires_grounded_questions_and_no_invented_psychology`, `test_plan_review_excludes_only_positive_numeric_allocation`, `test_plan_contract_requires_days_and_estimates_without_claiming_source_timing`, `test_plan_invalid_allocation_is_a_contract_failure`, `test_canonical_annotated_blockquotes_do_not_require_an_extra_excerpt_word`, `test_semantic_review_uses_original_sources_and_preserves_numeric_gate`, `test_source_review_batches_preserve_complete_global_coverage`, `test_source_quote_normalizes_escaped_json_whitespace_not_facts`, `test_source_quote_never_changes_code_escape_sequences`, `test_invalid_verifier_contract_gets_one_repair_not_unbounded_regeneration`, `test_source_review_canonicalizes_only_valid_integer_references`, `test_integer_source_adapter_never_changes_an_unsupported_verdict`, `test_outline_review_groups_topics_without_dropping_lines_or_numbers`

### server/tests/test_study_request_idempotency.py
- **Top-level functions:**
  - `config`, `test_reused_key_rejects_different_work`, `test_replay_keeps_original_work_when_trace_changes`, `test_all_ready_retry_uses_original_source_snapshot`, `test_concurrent_different_payloads_have_one_winner`, `test_legacy_job_cannot_silently_change_payload`

### server/tests/test_study_visual_concurrency.py
- **Classes:**
  - `_Session` (methods: __init__, refresh, commit, rollback)
  - `_Harness` (methods: __init__, generate, upload, delete, _assert_unlocked, start, finish)
- **Top-level functions:**
  - `verified_asset`, `visuals`, `test_distinct_shots_merge_fresh_locked_metadata`, `test_same_slot_reuses_concurrent_winner_without_erasing_others`, `test_concurrent_duplicate_image_rejected_without_erasing_winner`, `test_stale_script_or_plan_rejected_without_mutating_fresh_manifest`, `test_concurrent_final_shots_recompute_ready_count`, `test_legacy_image_preserved_but_not_counted_ready`, `test_force_replaces_existing_slot_and_cleans_only_previous_assets`, `test_failed_commit_keeps_manifest_and_cleans_unattached_upload`

### server/tests/test_surface_capabilities.py
- **Top-level functions:**
  - `test_catalog_is_a_detached_readiness_snapshot_not_an_effective_grant`, `test_media_admission_uses_connected_adapter_not_target_matrix`, `test_profiles_are_immutable_and_missing_surfaces_never_fall_back_to_chat`, `test_separate_workflows_and_partial_verification_are_not_declared_full_parity`, `test_catalog_http_requires_auth_is_read_only_and_has_no_provider_side_effects`

### server/tests/test_surface_regression.py
- **Top-level functions:**
  - `manifest`, `receipt`, `test_complete_synthetic_records_pass_without_claiming_real_provider_quality`, `test_missing_or_unfair_data_is_blocked_never_passed`, `test_failure_quota_partial_low_quality_and_budget_overrun_remain_failures`, `test_mismatched_frozen_provenance_is_rejected`, `test_json_does_not_silently_accept_duplicates_or_nonfinite_values`, `test_invalid_measurements_and_unattributed_labels_are_rejected`, `test_cli_requires_frozen_hash_and_never_overwrites_old_receipt`

### server/tests/test_tool_product_contracts.py
- **Top-level functions:**
  - `test_non_commands_do_not_call_tools`, `test_polite_creation_requests_call_tools`, `test_multiple_tasks_preserve_mention_order`, `test_valid_negative_constraint_does_not_cancel_creation`, `test_natural_content_search_routes_to_context_tool`, `test_numbered_document_list_commands_route_to_list_tool`, `test_compound_document_count_and_list_request_routes_both_tools`, `test_every_document_tool_has_a_natural_chat_route`, `test_every_study_artifact_has_a_natural_chat_route`, `test_tool_language`, `test_partial_failure_reports_each_task_and_keeps_context`, `test_two_successful_study_tasks_return_one_combined_answer`, `test_metadata_failure_never_becomes_rag_noop`, `test_list_presentation_is_localized_and_reports_truncation`, `test_multiple_study_tools_render_as_one_natural_response`, `test_partial_study_batch_summarizes_success_and_failure_once`, `test_sse_metadata_serializes_database_decimals`, `test_tool_evidence_is_persisted_in_assistant_runtime_metadata`, `test_study_bound_prevents_partial_execution`, `test_tools_api_all_routes_authorize_and_execute`, `test_document_tools_search_vietnamese_without_accents_and_keep_real_citations`

### server/tests/test_turn_observability.py
- **Top-level functions:**
  - `metrics`, `events`, `runtime`, `test_completion_is_one_execution_not_duplicate_adapter`, `test_failures_keep_original_error_without_logging_raw_detail`, `test_scope_validation_failure_and_model_mismatch_are_inside_completion_span`, `test_classification_never_compares_arbitrary_provider_objects`, `test_parallel_nested_spans_have_distinct_parents_and_no_cross_request_context`, `test_stream_has_one_terminal_event_and_closes_provider`, `test_stream_factory_failure_before_iterator_creation_is_counted`, `test_tool_returned_failures_and_policy_denial_not_misreported_success`, `test_histogram_buckets_are_cumulative_and_labels_bounded`, `test_correlation_ids_cannot_log_arbitrary_client_text`, `test_broken_optional_logger_does_not_replay_or_fail_operation`, `test_metrics_api_uses_existing_admin_auth_and_no_store`

### server/tests/test_turn_runtime.py
- **Top-level functions:**
  - `scope`, `test_all_surfaces_use_same_provider_policy_with_separate_scopes`, `test_auto_normalizes_but_manual_model_cannot_silently_fallback`, `test_revocation_after_provider_prevents_return`, `test_pre_cancel_does_not_call_provider_and_post_cancel_does_not_return`, `test_completion_deadline_cancels_provider_coroutine`, `test_provider_suppressing_timeout_cannot_return_late_completion`, `test_provider_suppressing_timeout_cannot_emit_late_stream_item`, `test_stream_deadlines_and_scope_loss_close_iterator`, `test_common_host_closes_capability_and_does_not_share_state`, `test_routing_selects_capability_without_fixed_role_chain`, `test_scope_rejects_implicit_identity_and_does_not_grant_actor_tools`, `test_full_output_safety_handles_secrets_split_between_chunks`, `test_provider_aliases_are_canonical_not_silent_model_substitutions`, `test_completion_accepts_documented_cloudcode_display_alias`

### server/tests/test_unified_chat.py
- **Top-level functions:**
  - `test_removed_flags_are_rejected_at_every_http_boundary`, `test_openapi_does_not_advertise_deleted_flows`, `test_edit_keeps_agent_and_image_validation`, `test_unified_schema_preserves_source_selection_and_model_options`, `test_recovery_cannot_reactivate_removed_policy`, `test_new_request_metadata_and_cache_are_unified_and_scoped`, `test_serving_source_contains_no_removed_mode_flags_or_selector`

### server/tests/test_url_admission_acceptance.py
- **Top-level functions:**
  - `test_private_url_rejected_before_database_storage_or_dispatch`, `test_url_admission_timeout_creates_no_job`

### server/tests/test_video_upload_policy.py
- **Top-level functions:**
  - `test_unsupported_upload_error_keeps_structured_json_details`, `test_server_errors_never_expose_internal_exception_details`, `test_video_upload_extensions_are_rejected_but_audio_remains_supported`, `test_video_mime_is_rejected_even_with_an_audio_extension`, `test_existing_video_document_is_read_only_for_reindex`, `test_multipart_video_upload_endpoints_return_415`, `test_presigned_video_upload_endpoint_returns_415`, `test_presigned_confirm_video_endpoint_returns_415`, `test_direct_video_url_is_rejected_before_document_creation`

### server/tests/test_workspace_membership_acceptance.py
- **Top-level functions:**
  - `owned_workspace`, `test_member_email_case_and_duplicate_are_canonical`, `test_missing_member_is_typed_404_not_unhandled_scalar_error`, `test_concurrent_member_creation_has_one_winner`, `test_viewer_editor_and_outsider_cannot_manage_members`, `test_simultaneous_admin_transfers_preserve_one_owner`, `test_old_owner_cannot_write_while_transfer_commits`

### server/tests/test_workspace_overview.py
- **Top-level functions:**
  - `test_workspace_list_returns_loaded_member_count`, `test_workspace_detail_overrides_serialized_member_count_once`, `test_workspace_overview_returns_normalized_counts`, `test_workspace_overview_rejects_non_member`, `test_workspace_overview_executes_against_postgres`

## Frontend (TypeScript/JavaScript) - 254 files

### fe/src/App.tsx
- **Exports:** `App`, `AppOutletContext`

### fe/src/components/agents/ActorWaitReply.tsx
- **Exports:** `ActorWaitReply`

### fe/src/components/agents/AgentActionsMenu.tsx
- **Exports:** `AgentActionsMenu`

### fe/src/components/agents/AgentAppearanceEditor.tsx
- **Exports:** `AgentAppearanceEditor`

### fe/src/components/agents/AgentAvatar.tsx
- **Exports:** `AgentAvatar`

### fe/src/components/agents/AgentFileDownload.tsx
- **Exports:** `AgentFileDownload`, `AgentFiles`

### fe/src/components/agents/AgentFilesPopover.tsx
- **Exports:** `AgentFilesPopover`

### fe/src/components/agents/AgentGroupPanel.tsx
- **Exports:** `AgentGroupPanel`

### fe/src/components/agents/AgentManager.tsx
- **Exports:** `AgentManager`

### fe/src/components/agents/AgentMemoryPanel.tsx
- **Exports:** `AgentMemoryPanel`

### fe/src/components/agents/AgentMemoryRecall.tsx
- **Exports:** `AgentMemoryRecall`

### fe/src/components/agents/AgentMention.tsx
- **Exports:** `AgentMention`

### fe/src/components/agents/AgentMultiSelect.tsx
- **Exports:** `AgentMultiSelect`, `AgentMultiSelectOption`

### fe/src/components/agents/AgentProfilePanel.tsx
- **Exports:** `AgentProfilePanel`, `AgentProfileView`

### fe/src/components/agents/AgentReplies.tsx
- **Exports:** `AgentReplies`

### fe/src/components/agents/AgentReplyMetadata.tsx
- **Exports:** `AgentReplyMetadata`

### fe/src/components/agents/AgentResources.tsx
- **Exports:** `AgentResources`

### fe/src/components/agents/AgentRuntimeMenu.tsx
- **Exports:** `AgentRuntimeMenu`

### fe/src/components/agents/AgentSidebar.tsx
- **Exports:** `AgentSidebar`

### fe/src/components/agents/ChatAgentPicker.tsx
- **Exports:** `ChatAgentPicker`

### fe/src/components/agents/ContextUsageSummary.tsx
- **Exports:** `ContextUsageSummary`

### fe/src/components/agents/GroupAnswerPin.tsx
- **Exports:** `GroupAnswerPin`

### fe/src/components/agents/GroupTasksPanel.tsx
- **Exports:** `GroupTasksPanel`

### fe/src/components/agents/GroupThinking.tsx
- **Exports:** `GroupThinking`

### fe/src/components/auth/ForgotPasswordForm.tsx
- **Exports:** `ForgotPasswordForm`

### fe/src/components/auth/OtpVerificationModal.tsx
- **Exports:** `OtpVerificationModal`

### fe/src/components/auth/ProtectedRoute.tsx
- **Exports:** `ProtectedRoute`

### fe/src/components/auth/RegisterForm.tsx
- **Exports:** `RegisterForm`

### fe/src/components/chat/AgentTracePanel.tsx
- **Exports:** `AgentTracePanel`

### fe/src/components/chat/AnswerActions.tsx
- **Exports:** `AnswerActions`

### fe/src/components/chat/ChatSidePanel.tsx
- **Exports:** `ChatSidePanel`

### fe/src/components/chat/ChatTurnNotice.tsx
- **Exports:** `ChatTurnNotice`

### fe/src/components/chat/CitationModal.tsx
- **Exports:** `CitationModal`

### fe/src/components/chat/CollapsibleCitations.tsx
- **Exports:** `CollapsibleCitations`

### fe/src/components/chat/CompletedAnswerActions.tsx
- **Exports:** `CompletedAnswerActions`

### fe/src/components/chat/DocumentExportMenu.tsx
- **Exports:** `DocumentExportMenu`, `DocumentFileLinks`

### fe/src/components/chat/FeedbackButtons.tsx
- **Exports:** `FeedbackButtons`

### fe/src/components/chat/FloatingChatBubble.tsx
- **Exports:** `FloatingChatBubble`

### fe/src/components/chat/GeneratedFilesPanel.tsx
- **Exports:** `GeneratedFilesPanel`

### fe/src/components/chat/InlineCitation.tsx
- **Exports:** `InlineCitation`

### fe/src/components/chat/LearningDecisionCard.tsx
- **Exports:** `LearningDecisionCard`

### fe/src/components/chat/MessageContent.tsx
- **Exports:** `MessageContent`

### fe/src/components/chat/SpeakerButton.tsx
- **Exports:** `SpeakerButton`

### fe/src/components/chat/ToolEvidencePopover.tsx
- **Exports:** `ToolEvidencePopover`

### fe/src/components/chat/VoiceMicButton.tsx
- **Exports:** `VoiceMicButton`

### fe/src/components/common/DocumentViewer.tsx
- **Exports:** `DocumentViewer`, `FILE_INPUT_ACCEPT`, `SUPPORTED_EXTENSIONS`

### fe/src/components/common/ImageLightbox.tsx
- **Exports:** `ImageLightbox`

### fe/src/components/common/Toast.tsx
- **Exports:** `Toast`

### fe/src/components/deeptutor/AppFrame.tsx
- **Exports:** `AppFrame`

### fe/src/components/deeptutor/ChatComposer.tsx
- **Exports:** `ChatComposer`

### fe/src/components/deeptutor/ConversationTimeline.tsx
- **Exports:** `ConversationTimeline`

### fe/src/components/deeptutor/LearningCard.tsx
- **Exports:** `LearningCard`

### fe/src/components/deeptutor/NoteDocument.tsx
- **Exports:** `NoteDocument`

### fe/src/components/layout/Header.tsx
- **Exports:** `Header`

### fe/src/components/layout/Sidebar.tsx
- **Exports:** `Sidebar`

### fe/src/components/layout/WorkspaceDialogs.tsx
- **Exports:** `CreateWorkspaceDialog`, `ManageWorkspaceDialog`

### fe/src/components/learning/LearnerAnalysis.tsx
- **Exports:** `LearnerAnalysis`

### fe/src/components/learning/LearningGoalSettings.tsx
- **Exports:** `LearningGoalSettings`

### fe/src/components/learning/LearningItemActions.tsx
- **Exports:** `LearningItemActions`

### fe/src/components/learning/LearningPlanner.tsx
- **Exports:** `LearningLink`, `LearningPlanner`

### fe/src/components/learning/LearningProfile.tsx
- **Exports:** `LearningProfile`

### fe/src/components/memori/MemoryGraph.tsx
- **Exports:** `MemoryGraph`

### fe/src/components/memori/MemorySidebar.tsx
- **Exports:** `MemorySidebar`

### fe/src/components/notebook/NoteAppearancePicker.tsx
- **Exports:** `NoteAppearancePicker`, `NoteCardIcon`

### fe/src/components/notebook/NoteCompanion.tsx
- **Exports:** `NoteCompanion`

### fe/src/components/notebook/NoteEditProposals.tsx
- **Exports:** `NoteEditProposals`

### fe/src/components/notebook/NoteInsertMenu.tsx
- **Exports:** `NoteInsertMenu`

### fe/src/components/notebook/NotePageEditor.tsx
- **Exports:** `NotePageEditor`

### fe/src/components/notebook/NoteStudyTasks.tsx
- **Exports:** `NoteStudyTasks`

### fe/src/components/notebook/NotebookNotes.tsx
- **Exports:** `NotebookNotes`

### fe/src/components/notebook/NotebookRecordActions.tsx
- **Exports:** `NotebookRecordActions`

### fe/src/components/notebook/NotebookSidebar.tsx
- **Exports:** `NotebookDraftRequest`, `NotebookSidebar`

### fe/src/components/notebook/upstreamAdapter.tsx
- **Exports:** `NotebookTooltip`, `useNotebookTranslation`

### fe/src/components/search/ProgressiveSearchUI.tsx
- **Exports:** `ProgressiveSearchUI`

### fe/src/components/settings/AIExecutionDiagnostics.tsx
- **Exports:** `AIExecutionDiagnostics`

### fe/src/components/settings/AccountSettings.tsx
- **Exports:** `AccountSettings`

### fe/src/components/settings/AppearanceSettings.tsx
- **Exports:** `AppearanceSettings`

### fe/src/components/settings/NotificationBell.tsx
- **Exports:** `NotificationBell`

### fe/src/components/settings/NotificationSettings.tsx
- **Exports:** `NotificationSettings`

### fe/src/components/settings/PersonalDisplay.tsx
- **Exports:** `PersonalDisplay`

### fe/src/components/settings/WebResearchStatus.tsx
- **Exports:** `WebResearchStatus`

### fe/src/components/settings/WorkspaceSettings.tsx
- **Exports:** `WorkspaceSettings`

### fe/src/components/study/ArtifactViewer.tsx
- **Exports:** `ArtifactProgress`, `ArtifactRenderPayload`, `ArtifactSection`, `ArtifactSources`, `ArtifactViewer`

### fe/src/components/study/LearningArtifactPractice.tsx
- **Exports:** `LearningArtifactPractice`

### fe/src/components/study/LearningReviewPanel.tsx
- **Exports:** `LearningReviewPanel`

### fe/src/components/study/StudyResultTabs.tsx
- **Exports:** `StudyResultTabs`

### fe/src/components/study/StudyRunStatusCard.tsx
- **Exports:** `StudyRunStatusCard`

### fe/src/components/ui/accordion.tsx
- **Exports:** `Accordion`, `AccordionContent`, `AccordionItem`, `AccordionTrigger`

### fe/src/components/ui/alert-dialog.tsx
- **Exports:** `AlertDialog`, `AlertDialogAction`, `AlertDialogCancel`, `AlertDialogContent`, `AlertDialogDescription`, `AlertDialogFooter`, `AlertDialogHeader`, `AlertDialogOverlay`, `AlertDialogPortal`, `AlertDialogTitle`, `AlertDialogTrigger`

### fe/src/components/ui/alert.tsx
- **Exports:** `Alert`, `AlertDescription`, `AlertTitle`

### fe/src/components/ui/aspect-ratio.tsx
- **Exports:** `AspectRatio`

### fe/src/components/ui/avatar.tsx
- **Exports:** `Avatar`, `AvatarFallback`, `AvatarImage`

### fe/src/components/ui/badge.tsx
- **Exports:** `Badge`, `BadgeProps`, `badgeVariants`

### fe/src/components/ui/breadcrumb.tsx
- **Exports:** `Breadcrumb`, `BreadcrumbEllipsis`, `BreadcrumbItem`, `BreadcrumbLink`, `BreadcrumbList`, `BreadcrumbPage`, `BreadcrumbSeparator`

### fe/src/components/ui/button.tsx
- **Exports:** `Button`, `ButtonProps`, `buttonVariants`

### fe/src/components/ui/calendar.tsx
- **Exports:** `Calendar`, `CalendarProps`

### fe/src/components/ui/card.tsx
- **Exports:** `Card`, `CardContent`, `CardDescription`, `CardFooter`, `CardHeader`, `CardTitle`

### fe/src/components/ui/carousel.tsx
- **Exports:** `Carousel`, `CarouselContent`, `CarouselItem`, `CarouselNext`, `CarouselPrevious`

### fe/src/components/ui/chart.tsx
- **Exports:** `ChartConfig`, `ChartContainer`, `ChartLegend`, `ChartLegendContent`, `ChartStyle`, `ChartTooltip`, `ChartTooltipContent`

### fe/src/components/ui/checkbox.tsx
- **Exports:** `Checkbox`

### fe/src/components/ui/collapsible.tsx
- **Exports:** `Collapsible`, `CollapsibleContent`, `CollapsibleTrigger`

### fe/src/components/ui/command.tsx
- **Exports:** `Command`, `CommandDialog`, `CommandEmpty`, `CommandGroup`, `CommandInput`, `CommandItem`, `CommandList`, `CommandSeparator`, `CommandShortcut`

### fe/src/components/ui/context-menu.tsx
- **Exports:** `ContextMenu`, `ContextMenuCheckboxItem`, `ContextMenuContent`, `ContextMenuGroup`, `ContextMenuItem`, `ContextMenuLabel`, `ContextMenuPortal`, `ContextMenuRadioGroup`, `ContextMenuRadioItem`, `ContextMenuSeparator`, `ContextMenuShortcut`, `ContextMenuSub`, `ContextMenuSubContent`, `ContextMenuSubTrigger`, `ContextMenuTrigger`

### fe/src/components/ui/dialog.tsx
- **Exports:** `Dialog`, `DialogClose`, `DialogContent`, `DialogDescription`, `DialogFooter`, `DialogHeader`, `DialogOverlay`, `DialogPortal`, `DialogTitle`, `DialogTrigger`

### fe/src/components/ui/drawer.tsx
- **Exports:** `Drawer`, `DrawerClose`, `DrawerContent`, `DrawerDescription`, `DrawerFooter`, `DrawerHeader`, `DrawerOverlay`, `DrawerPortal`, `DrawerTitle`, `DrawerTrigger`

### fe/src/components/ui/dropdown-menu.tsx
- **Exports:** `DropdownMenu`, `DropdownMenuCheckboxItem`, `DropdownMenuContent`, `DropdownMenuGroup`, `DropdownMenuItem`, `DropdownMenuLabel`, `DropdownMenuPortal`, `DropdownMenuRadioGroup`, `DropdownMenuRadioItem`, `DropdownMenuSeparator`, `DropdownMenuShortcut`, `DropdownMenuSub`, `DropdownMenuSubContent`, `DropdownMenuSubTrigger`, `DropdownMenuTrigger`

### fe/src/components/ui/form.tsx
- **Exports:** `Form`, `FormControl`, `FormDescription`, `FormField`, `FormItem`, `FormLabel`, `FormMessage`, `useFormField`

### fe/src/components/ui/hover-card.tsx
- **Exports:** `HoverCard`, `HoverCardContent`, `HoverCardTrigger`

### fe/src/components/ui/input-otp.tsx
- **Exports:** `InputOTP`, `InputOTPGroup`, `InputOTPSeparator`, `InputOTPSlot`

### fe/src/components/ui/input.tsx
- **Exports:** `Input`

### fe/src/components/ui/label.tsx
- **Exports:** `Label`

### fe/src/components/ui/menubar.tsx
- **Exports:** `Menubar`, `MenubarCheckboxItem`, `MenubarContent`, `MenubarGroup`, `MenubarItem`, `MenubarLabel`, `MenubarMenu`, `MenubarPortal`, `MenubarRadioGroup`, `MenubarRadioItem`, `MenubarSeparator`, `MenubarShortcut`, `MenubarSub`, `MenubarSubContent`, `MenubarSubTrigger`, `MenubarTrigger`

### fe/src/components/ui/navigation-menu.tsx
- **Exports:** `NavigationMenu`, `NavigationMenuContent`, `NavigationMenuIndicator`, `NavigationMenuItem`, `NavigationMenuLink`, `NavigationMenuList`, `NavigationMenuTrigger`, `NavigationMenuViewport`, `navigationMenuTriggerStyle`

### fe/src/components/ui/pagination.tsx
- **Exports:** `Pagination`, `PaginationContent`, `PaginationEllipsis`, `PaginationItem`, `PaginationLink`, `PaginationNext`, `PaginationPrevious`

### fe/src/components/ui/popover.tsx
- **Exports:** `Popover`, `PopoverAnchor`, `PopoverContent`, `PopoverTrigger`

### fe/src/components/ui/progress.tsx
- **Exports:** `Progress`

### fe/src/components/ui/radio-group.tsx
- **Exports:** `RadioGroup`, `RadioGroupItem`

### fe/src/components/ui/resizable.tsx
- **Exports:** `ResizableHandle`, `ResizablePanel`, `ResizablePanelGroup`

### fe/src/components/ui/scroll-area.tsx
- **Exports:** `ScrollArea`, `ScrollBar`

### fe/src/components/ui/select.tsx
- **Exports:** `Select`, `SelectContent`, `SelectGroup`, `SelectItem`, `SelectLabel`, `SelectScrollDownButton`, `SelectScrollUpButton`, `SelectSeparator`, `SelectTrigger`, `SelectValue`

### fe/src/components/ui/separator.tsx
- **Exports:** `Separator`

### fe/src/components/ui/sheet.tsx
- **Exports:** `Sheet`, `SheetClose`, `SheetContent`, `SheetDescription`, `SheetFooter`, `SheetHeader`, `SheetOverlay`, `SheetPortal`, `SheetTitle`, `SheetTrigger`

### fe/src/components/ui/sidebar.tsx
- **Exports:** `Sidebar`, `SidebarContent`, `SidebarFooter`, `SidebarGroup`, `SidebarGroupAction`, `SidebarGroupContent`, `SidebarGroupLabel`, `SidebarHeader`, `SidebarInput`, `SidebarInset`, `SidebarMenu`, `SidebarMenuAction`, `SidebarMenuBadge`, `SidebarMenuButton`, `SidebarMenuItem`, `SidebarMenuSkeleton`, `SidebarMenuSub`, `SidebarMenuSubButton`, `SidebarMenuSubItem`, `SidebarProvider`, `SidebarRail`, `SidebarSeparator`, `SidebarTrigger`, `useSidebar`

### fe/src/components/ui/skeleton.tsx
- **Exports:** `Skeleton`

### fe/src/components/ui/slider.tsx
- **Exports:** `Slider`

### fe/src/components/ui/sonner.tsx
- **Exports:** `Toaster`, `toast`

### fe/src/components/ui/switch.tsx
- **Exports:** `Switch`

### fe/src/components/ui/table.tsx
- **Exports:** `Table`, `TableBody`, `TableCaption`, `TableCell`, `TableFooter`, `TableHead`, `TableHeader`, `TableRow`

### fe/src/components/ui/tabs.tsx
- **Exports:** `Tabs`, `TabsContent`, `TabsList`, `TabsTrigger`

### fe/src/components/ui/textarea.tsx
- **Exports:** `Textarea`, `TextareaProps`

### fe/src/components/ui/toast.tsx
- **Exports:** `Toast`, `ToastAction`, `ToastClose`, `ToastDescription`, `ToastProvider`, `ToastTitle`, `ToastViewport`

### fe/src/components/ui/toaster.tsx
- **Exports:** `Toaster`

### fe/src/components/ui/toggle-group.tsx
- **Exports:** `ToggleGroup`, `ToggleGroupItem`

### fe/src/components/ui/toggle.tsx
- **Exports:** `Toggle`, `toggleVariants`

### fe/src/components/ui/tooltip.tsx
- **Exports:** `Tooltip`, `TooltipContent`, `TooltipProvider`, `TooltipTrigger`

### fe/src/components/ui/use-toast.ts
- **Exports:** `toast`, `useToast`

### fe/src/components/workspace/EmptyWorkspace.tsx
- **Exports:** `EmptyWorkspace`

### fe/src/components/workspace/JumpToDialog.tsx
- **Exports:** `JumpToDialog`

### fe/src/components/workspace/ReaderPane.tsx
- **Exports:** `ReaderPane`

### fe/src/components/workspace/SourceExplorer.tsx
- **Exports:** `SourceExplorer`

### fe/src/components/workspace/SourceLibrary.tsx
- **Exports:** `SourceLibrary`

### fe/src/components/workspace/StudyDock.tsx
- **Exports:** `StudyDock`

### fe/src/components/workspace/WorkspaceContext.tsx
- **Exports:** `ReaderTarget`, `WorkspaceProvider`, `readerKey`, `useOptionalWorkspace`, `useWorkspace`

### fe/src/components/workspace/WorkspaceShell.tsx
- **Exports:** `WorkspaceShell`

### fe/src/hooks/use-mobile.tsx
- **Exports:** `useIsMobile`

### fe/src/hooks/use-toast.ts
- **Exports:** `reducer`, `toast`, `useToast`

### fe/src/hooks/useToastQueue.ts
- **Exports:** `useToastQueue`

### fe/src/hooks/useVoiceRecorder.ts
- **Exports:** `useVoiceRecorder`

### fe/src/lib/actorWait.test.ts
- No explicit named export detected.

### fe/src/lib/actorWait.ts
- **Exports:** `ActorWait`, `parseActorWait`

### fe/src/lib/agentActivity.test.ts
- No explicit named export detected.

### fe/src/lib/agentActivity.ts
- **Exports:** `ActiveAgent`, `activeGroupAgents`

### fe/src/lib/agentFiles.test.ts
- No explicit named export detected.

### fe/src/lib/agentFiles.ts
- **Exports:** `partitionAgentFiles`

### fe/src/lib/agentIdentity.test.ts
- No explicit named export detected.

### fe/src/lib/agentIdentity.ts
- **Exports:** `AgentAppearance`, `AgentIdentity`, `agentColor`, `agentInitials`

### fe/src/lib/agentTargetStorage.test.ts
- No explicit named export detected.

### fe/src/lib/agentTargetStorage.ts
- **Exports:** `agentTargetKey`, `readAgentTarget`, `writeAgentTarget`

### fe/src/lib/agentsApi.ts
- **Exports:** `AGENT_DIRECTORY_CHANGED`, `AgentCatalog`, `AgentConfig`, `AgentConversation`, `AgentDefinition`, `AgentFile`, `AgentGroup`, `AgentGroupConfig`, `AgentGroupEntry`, `AgentIcon`, `AgentMember`, `AgentMemoryAudit`, `AgentMemoryEntry`, `AgentMemoryScope`, `AgentMemoryStatus`, `AgentPage`, `AgentRevision`, `AgentSkill`, `AgentWrite`, `GroupWhiteboardEntry`, `agentsApi`

### fe/src/lib/answerActions.test.ts
- No explicit named export detected.

### fe/src/lib/answerActions.ts
- **Exports:** `agentReplyMetadata`, `answerActionsReady`, `peerAnswerActionsReady`

### fe/src/lib/api.ts
- **Exports:** `AIModel`, `AdminUser`, `AdminUserListResponse`, `AdminWorkspace`, `AgentEventEnvelope`, `AgentReplyMetrics`, `AgentRun`, `AgentRunControl`, `AgentStep`, `ApiRequestError`, `AppNotification`, `AuthTokens`, `Category`, `ChatQualityWarning`, `ChatRuntimeMetadata`, `ChatSavedDetails`, `ChatStreamOptions`, `Chunk`, `Citation`, `ContextUsage`, `Conversation`, `ConversationPage`, `CreateStudyArtifactPayload`, `CreateStudyPracticePayload`, `CreateStudyTransformationRunPayload`, `Document`, `DocumentFileLink`, `DocumentVersion`, `GenerateStudyArtifactPayload`, `HumanApproval`, `Job`, `LearningActionCandidate`, `LearningDecision`, `MemoriFact`, `MemoriRecallRequest`, `MemoriRecallResponse`, `MemoriStatsResponse`, `MemoriTriple`, `Message`, `NotebookAssistantStreamOptions`, `NotificationListResponse`, `PersonalLearnerProfile`, `ProviderHealth`, `RecentAccountActivityItem`, `SaveStudyOutputToNotebookPayload`, `SourcePolicy`, `StudyAIEditPayload`, `StudyAIEditResult`, `StudyArtifact`, `StudyArtifactExportStatus`, `StudyArtifactSummary`, `StudyArtifactVisual`, `StudyFlashcard`, `StudyFlashcardDeck`, `StudyQuizQuestion`, `StudyQuizSet`, `StudySourceChunk`, `StudyToolCall`, `StudyTransformationRun`, `StudyTransformationRunStatus`, `TeamTaskMetadata`, `UsageStats`, `User`, `Workspace`, `WorkspaceImage`, `WorkspaceMember`, `WorkspaceOverview`, `addFacts`, `addTriples`, `apiClient`, `cleanupFacts`, `getKnowledgeGraph`, `getMemoryStats`, `recallFacts`

### fe/src/lib/auth.tsx
- **Exports:** `AuthProvider`, `useAuth`, `useAuthStore`

### fe/src/lib/authSessionStorage.test.ts
- No explicit named export detected.

### fe/src/lib/authSessionStorage.ts
- **Exports:** `AUTH_STORAGE_KEY`, `TOKENS_REFRESHED_EVENT`, `isTerminalAuthError`, `readStoredSession`, `tokenSubject`, `writeStoredTokens`

### fe/src/lib/authStore.ts
- **Exports:** `LOGOUT_REVOCATION_WARNING_EVENT`, `LOGOUT_REVOCATION_WARNING_KEY`, `useAuthStore`

### fe/src/lib/chatTurnControl.test.ts
- No explicit named export detected.

### fe/src/lib/chatTurnControl.ts
- **Exports:** `ChatTurn`, `ControlledRun`, `StopResult`, `beginChatTurn`, `executeChatTurn`, `replayChatRunEvents`, `stopChatTurn`

### fe/src/lib/executionDiagnostics.test.ts
- No explicit named export detected.

### fe/src/lib/executionDiagnostics.ts
- **Exports:** `ExecutionAlert`, `ExecutionPage`, `ExecutionSpanRow`, `ExecutionStatus`, `ExecutionSummary`, `ExecutionSurface`, `executionCounts`, `executionDuration`

### fe/src/lib/focusStyles.test.ts
- No explicit named export detected.

### fe/src/lib/generatedFiles.test.ts
- No explicit named export detected.

### fe/src/lib/generatedFiles.ts
- **Exports:** `GeneratedFile`, `GeneratedFileFormat`, `fileAnswerAvailable`, `generatedFileFormats`

### fe/src/lib/groupTasks.test.ts
- No explicit named export detected.

### fe/src/lib/groupTasks.ts
- **Exports:** `TaskMessage`, `TaskState`, `TeamExchange`, `TeamTask`, `TeamTurn`, `groupTaskTurns`, `replyRecipient`

### fe/src/lib/hooks/useConversationActions.ts
- **Exports:** `CONVERSATIONS_REMOVED_EVENT`, `useConversationActions`

### fe/src/lib/hooks/useConversations.ts
- **Exports:** `Conversation`, `useConversations`

### fe/src/lib/hooks/useMessages.ts
- **Exports:** `Message`, `useChatRunControl`, `useMessages`

### fe/src/lib/i18n/index.tsx
- **Exports:** `I18nProvider`, `Language`, `Translations`, `useI18n`, `useTranslation`

### fe/src/lib/i18n/translations/en.ts
- **Exports:** `en`

### fe/src/lib/i18n/translations/vi.ts
- **Exports:** `vi`

### fe/src/lib/installSessionBoundary.ts
- **Exports:** `installSessionBoundary`

### fe/src/lib/learnerProfileAnalysis.ts
- **Exports:** `ConceptAssessment`, `conceptAssessment`, `learnerProfileAnalysis`

### fe/src/lib/learningLibrary.ts
- **Exports:** `LearningSurface`, `learningPage`, `learningSurface`, `learningSurfaces`

### fe/src/lib/learningPlanner.ts
- **Exports:** `CalendarData`, `EventInput`, `GoalInput`, `LearningWork`, `PersonalGoal`, `StudyEvent`, `WorkInput`, `dayDate`, `localDay`, `plannerApi`, `shiftDay`, `workInput`, `workLink`

### fe/src/lib/learningProgress.test.ts
- No explicit named export detected.

### fe/src/lib/learningProgress.ts
- **Exports:** `LearningArtifactType`, `LearningAttempt`, `artifactLearningState`, `cardNeedsReview`, `learningActivityDays`, `learningArtifactTypes`, `learningAttempts`, `localLearningDate`

### fe/src/lib/learningTabs.ts
- **Exports:** `LearningTab`, `closeLearningTab`, `learningTab`, `learningTabParams`, `requestedLearningTab`

### fe/src/lib/mathSecurity.test.ts
- No explicit named export detected.

### fe/src/lib/memoryGraph.test.ts
- No explicit named export detected.

### fe/src/lib/memoryGraph.ts
- **Exports:** `MemoryEdge`, `MemoryNode`, `buildMemoryGraph`, `memoryNeighbours`, `remainingMemorySelection`

### fe/src/lib/modelDisplay.test.ts
- No explicit named export detected.

### fe/src/lib/modelDisplay.ts
- **Exports:** `getCapacityNotice`, `getDisplayModels`, `getModelDisplayName`, `getSelectedModel`, `getSelectedModelName`

### fe/src/lib/multilingualSpeech.ts
- **Exports:** `SpeechLanguage`, `SpeechLanguageAnalysis`, `SpeechSegment`, `analyzeSpeechLanguages`, `buildSpeechSegments`, `detectSpeechLanguage`, `loadSpeechVoices`, `selectSpeechPersona`, `selectSpeechPersonas`, `selectSpeechVoice`, `stripSpeechMarkdown`

### fe/src/lib/noteAppearance.test.ts
- No explicit named export detected.

### fe/src/lib/noteAppearance.ts
- **Exports:** `NOTE_COVERS`, `NOTE_ICONS`, `NoteAppearance`, `normalizeNoteAppearance`, `noteAppearanceKey`, `noteDisplay`, `readNoteAppearances`

### fe/src/lib/notebookAssistant.test.ts
- No explicit named export detected.

### fe/src/lib/notebookAssistant.ts
- **Exports:** `NotebookAssistantHistory`, `NotebookAssistantMessage`, `NotebookAssistantRequest`, `NotebookAssistantSaved`, `isNotebookAssistantSaved`, `notebookAssistantNeedsConfirmation`, `notebookAssistantPageHash`, `notebookAssistantRequest`, `notebookAssistantScope`, `notebookAssistantTurnComplete`, `parseNotebookAssistantHistory`

### fe/src/lib/notebookChatDraft.test.ts
- No explicit named export detected.

### fe/src/lib/notebookChatDraft.ts
- **Exports:** `NOTEBOOK_DRAFT_MAX_BYTES`, `notebookChatDraftKey`, `readNotebookChatDraft`

### fe/src/lib/notebookEdits.test.ts
- No explicit named export detected.

### fe/src/lib/notebookEdits.ts
- **Exports:** `NoteEditOperation`, `NoteProposal`, `NoteThread`, `exactNoteAnchor`, `previewNoteProposal`

### fe/src/lib/notebookFileImport.ts
- **Exports:** `importNoteFile`

### fe/src/lib/notebookImport.test.ts
- No explicit named export detected.

### fe/src/lib/notebookImport.ts
- **Exports:** `NOTE_TEXT_LIMIT`, `NOTE_WORD_LIMIT`, `validateNoteDocx`, `wordTextToNote`

### fe/src/lib/notebookMarkdown.test.ts
- No explicit named export detected.

### fe/src/lib/notebookMarkdown.ts
- **Exports:** `NoteMarkdown`, `joinNoteMarkdown`, `splitNoteMarkdown`

### fe/src/lib/notebookStudy.ts
- **Exports:** `NotebookStudyType`, `notebookStudySource`, `notebookStudyTypes`, `studyRunLearningUrl`

### fe/src/lib/notebookWord.worker.ts
- No explicit named export detected.

### fe/src/lib/personalPreferences.ts
- **Exports:** `PersonalPreferences`, `preferenceKey`, `usePersonalPreferences`

### fe/src/lib/providerStatus.test.ts
- No explicit named export detected.

### fe/src/lib/providerStatus.ts
- **Exports:** `ProviderDisplayStatus`, `ProviderStatusInput`, `getProviderDisplayStatus`

### fe/src/lib/queryClient.ts
- **Exports:** `QUERY_KEYS`, `WORKSPACE_DATA_CHANGED_EVENT`, `invalidateToolSideEffects`, `queryClient`

### fe/src/lib/resourceAccess.test.ts
- No explicit named export detected.

### fe/src/lib/resourceAccess.ts
- **Exports:** `isResourceUnavailable`

### fe/src/lib/sessionScope.ts
- **Exports:** `advanceSession`, `assertCurrentSession`, `isCurrentSession`, `sessionGeneration`

### fe/src/lib/sourceLibrary.test.ts
- No explicit named export detected.

### fe/src/lib/sourceLibrary.ts
- **Exports:** `isSourceReady`, `normalizeSourceSearch`, `selectSourceGroup`, `sourceBusy`, `sourceGroups`, `sourceProgress`, `sourceStatus`

### fe/src/lib/sourcePolicy.test.ts
- No explicit named export detected.

### fe/src/lib/sourcePolicy.ts
- **Exports:** `publicSourceUrl`, `sourcePolicyLabel`

### fe/src/lib/studyTaskCatalog.ts
- **Exports:** `SummaryLevel`, `TransformationConfig`, `TransformationId`, `summaryLevels`, `summaryPrompt`, `transformations`

### fe/src/lib/surfaceCapabilities.test.ts
- No explicit named export detected.

### fe/src/lib/surfaceCapabilities.ts
- **Exports:** `AISurface`, `AdapterReadiness`, `SurfaceCapabilityCatalog`, `composerMediaAllowed`, `composerMediaConnected`, `editableImageAttachment`

### fe/src/lib/utils.ts
- **Exports:** `cn`

### fe/src/lib/workspaceModel.test.ts
- No explicit named export detected.

### fe/src/lib/workspaceModel.ts
- **Exports:** `SourceSelection`, `memorySettingsUrl`, `sameWorkspace`, `sourceIds`, `studyChatUrl`, `toggleSource`, `workspaceNavigation`

### fe/src/lib/workspaceStudy.ts
- **Exports:** `StudyActivity`, `StudyLaunch`, `StudyViewState`, `scopedStudyLaunch`

### fe/src/main.tsx
- No explicit named export detected.

### fe/src/pages/NotFound.tsx
- **Exports:** `NotFound`

### fe/src/routes/AIConfig.tsx
- **Exports:** `AIConfig`

### fe/src/routes/AgentDetail.tsx
- **Exports:** `AgentDetail`

### fe/src/routes/Agents.tsx
- **Exports:** `Agents`

### fe/src/routes/Analytics.tsx
- **Exports:** `Analytics`

### fe/src/routes/AuthCallback.tsx
- **Exports:** `AuthCallback`

### fe/src/routes/Chat.tsx
- **Exports:** `Chat`

### fe/src/routes/KnowledgeBase.tsx
- **Exports:** `KnowledgeBase`

### fe/src/routes/Learning.tsx
- **Exports:** `Learning`

### fe/src/routes/Login.tsx
- **Exports:** `Login`

### fe/src/routes/Notebook.tsx
- **Exports:** `Notebook`

### fe/src/routes/Settings.tsx
- **Exports:** `Settings`

### fe/src/routes/Transformations.tsx
- **Exports:** `Transformations`

### fe/src/routes/Users.tsx
- **Exports:** `Users`

### fe/src/stores/bubbleStore.ts
- **Exports:** `useBubbleStore`

### fe/src/stores/chatStore.ts
- **Exports:** `ChatProgress`, `globalAbortControllers`, `useChatStore`

### fe/src/stores/transformationsStore.ts
- **Exports:** `TransformationsUiSnapshot`, `useTransformationsStore`

### fe/src/types.ts
- **Exports:** `ALLOWED_EXTENSIONS`, `ALLOWED_TYPES`, `BatchJob`, `BoundingBox`, `ConvertOptions`, `DocumentIntelligence`, `HighlightMatch`, `LayoutSettings`, `MAX_FILE_SIZE`, `OcrBlock`, `OcrLanguage`, `OcrLayoutPage`, `OcrLine`, `OcrMode`, `OcrPage`, `OcrResult`, `OcrSettings`, `OcrWord`, `OutputFormat`, `OutputOptions`, `PostProcessing`, `PreprocessSettings`, `ProcessStatus`, `ProgressState`, `RegionBox`, `RegionSelection`, `SecuritySettings`, `StructuredResult`, `TabType`, `ThemeMode`, `ToastMessage`

### fe/src/types/memori.ts
- **Exports:** `MemoriFact`, `MemoriStats`, `MemoriTriple`, `MemorySourceType`, `MemoryType`, `PendingMemoryFact`, `RecallRequest`, `RecallResponse`

### fe/src/utils/citationParser.test.ts
- No explicit named export detected.

### fe/src/utils/citationParser.ts
- **Exports:** `Citation`, `ParseResult`, `ParsedCitation`, `formatCitationPages`, `formatRelevance`, `getCitationPages`, `getRelevanceColor`, `groupCitationsByDocument`, `normalizeCitation`, `normalizeCitations`, `parseCitations`, `stripGeneratedReferenceSection`, `truncateText`

### fe/src/utils/error.ts
- **Exports:** `translateErrorMessage`

### fe/src/utils/file.ts
- **Exports:** `FileValidationErrorCode`, `FileValidationResult`, `createObjectUrl`, `downloadBlob`, `findMatches`, `formatBytes`, `generateId`, `getFileExtension`, `isImageFile`, `isPdfFile`, `readFileAsText`, `revokeObjectUrl`, `validateFile`

### fe/src/utils/sourceUrls.test.ts
- No explicit named export detected.

### fe/src/utils/sourceUrls.ts
- **Exports:** `isYoutubeUrl`

### fe/src/vite-env.d.ts
- No explicit named export detected.

## Node evaluation probes - 55 files

### fe/scripts/actor-wait-browser.mjs
- **Top-level functions:** `Frame`

### fe/scripts/agents-browser.mjs
- Executable Node probe; no top-level function declaration detected.

### fe/scripts/audit-legacy-retirement.mjs
- **Top-level functions:** `verifyTracked`

### fe/scripts/auth-reload-live.mjs
- Executable Node probe; no top-level function declaration detected.

### fe/scripts/capture-learning-demo.mjs
- Executable Node probe; no top-level function declaration detected.

### fe/scripts/capture-legacy-baseline.mjs
- Executable Node probe; no top-level function declaration detected.

### fe/scripts/chat-file-live-browser.mjs
- **Top-level functions:** `api`, `chooseControls`, `submit`, `citations`

### fe/scripts/chat-stop-browser.mjs
- Executable Node probe; no top-level function declaration detected.

### fe/scripts/chat-turn-notice-browser.mjs
- **Top-level functions:** `Frame`

### fe/scripts/deployment-smoke.mjs
- **Top-level functions:** `check`

### fe/scripts/execution-diagnostics-browser.mjs
- **Top-level functions:** `Frame`

### fe/scripts/execution-serving-browser.mjs
- Executable Node probe; no top-level function declaration detected.

### fe/scripts/file-library-serving-browser.mjs
- Executable Node probe; no top-level function declaration detected.

### fe/scripts/group-research-live.mjs
- **Top-level functions:** `request`, `screenshot`

### fe/scripts/huhuhu-workspace-browser.mjs
- Executable Node probe; no top-level function declaration detected.

### fe/scripts/independent-agents-live.mjs
- **Top-level functions:** `request`, `shot`, `saveAgent`, `pickAgent`, `send`, `runs`, `revalidate`, `verifyReviewedMemory`, `verifyPinnedAnswer`, `verifyPersonalMemori`

### fe/scripts/legacy-baseline.mjs
- Executable Node probe; no top-level function declaration detected.

### fe/scripts/notebook-assistant-browser.mjs
- **Top-level functions:** `Harness`

### fe/scripts/reference-refresh-snapshot.mjs
- Executable Node probe; no top-level function declaration detected.

### fe/scripts/run-unit-tests.mjs
- **Top-level functions:** `discover`

### fe/scripts/source-constraint-browser.mjs
- Executable Node probe; no top-level function declaration detected.

### fe/scripts/source-library-browser.mjs
- **Top-level functions:** `fingerprint`

### fe/scripts/source-workspace-browser.mjs
- Executable Node probe; no top-level function declaration detected.

### fe/scripts/team-chat-browser.mjs
- **Top-level functions:** `Harness`, `Layout`

### fe/scripts/verify-feature-parity.mjs
- **Top-level functions:** `actions`, `withoutStaticClasses`, `withThinFocus`, `aiController`, `aiInteractions`, `withoutReviewInstanceId`, `rendererBehavior`

### fe/scripts/verify-retirement.mjs
- Executable Node probe; no top-level function declaration detected.

### fe/scripts/workspace-browser.mjs
- **Top-level functions:** `selectGroupView`, `fingerprint`

### server/evaluation/campaign_admin_browser.mjs
- **Top-level functions:** `fingerprint`, `request`, `select`, `openDisable`

### server/evaluation/campaign_chat_sources_browser.mjs
- **Top-level functions:** `fingerprint`

### server/evaluation/campaign_conversation_browser.mjs
- **Top-level functions:** `fingerprint`, `request`

### server/evaluation/campaign_disabled_video_browser.mjs
- **Top-level functions:** `python`, `fingerprint`, `snapshot`

### server/evaluation/campaign_frontend_resilience.mjs
- **Top-level functions:** `fingerprint`, `request`

### server/evaluation/campaign_generated_learning_browser.mjs
- **Top-level functions:** `fingerprint`, `get`, `click`, `open`, `answer`

### server/evaluation/campaign_generated_outline_progress.mjs
- Executable Node probe; no top-level function declaration detected.

### server/evaluation/campaign_generated_plan_progress.mjs
- Executable Node probe; no top-level function declaration detected.

### server/evaluation/campaign_generated_task_views.mjs
- Executable Node probe; no top-level function declaration detected.

### server/evaluation/campaign_learning_chat_browser.mjs
- **Top-level functions:** `fingerprint`

### server/evaluation/campaign_notebook_browser.mjs
- **Top-level functions:** `request`

### server/evaluation/campaign_notification_browser.mjs
- **Top-level functions:** `fingerprint`

### server/evaluation/campaign_quiz_review_browser.mjs
- **Top-level functions:** `fingerprint`

### server/evaluation/campaign_remaining_page_states.mjs
- **Top-level functions:** `fingerprint`

### server/evaluation/campaign_route_browser.mjs
- **Top-level functions:** `fingerprint`, `python`, `actor`

### server/evaluation/campaign_settings_browser.mjs
- **Top-level functions:** `fingerprint`, `request`, `account`

### server/evaluation/campaign_study_interactions.mjs
- **Top-level functions:** `fingerprint`, `get`, `clickText`, `open`, `close`, `fill`, `saveProgress`

### server/evaluation/campaign_to125_browser.mjs
- **Top-level functions:** `fingerprint`

### server/evaluation/campaign_to170_browser.mjs
- **Top-level functions:** `request`

### server/evaluation/campaign_to255_password_browser.mjs
- **Top-level functions:** `fingerprint`

### server/evaluation/export_study_prompts.mjs
- **Top-level functions:** `visit`, `fields`, `literal`

### server/evaluation/google_return_browser_probe.mjs
- **Top-level functions:** `fingerprint`

### server/evaluation/legacy_frontend_guard.mjs
- Executable Node probe; no top-level function declaration detected.

### server/evaluation/live_auth_browser_probe_20261019.mjs
- Executable Node probe; no top-level function declaration detected.

### server/evaluation/product_account_browser_probe.mjs
- **Top-level functions:** `save`, `request`, `createAccount`

### server/evaluation/product_identity_browser_probe.mjs
- **Top-level functions:** `call`, `fill`

### server/evaluation/product_study_views_probe.mjs
- Executable Node probe; no top-level function declaration detected.

### server/evaluation/scoped_authenticated_ui_probe_20261019.mjs
- **Top-level functions:** `location`, `get`, `allowedApi`, `snapshot`

## Inventory scope

- Includes Python files under `server/`, current TypeScript/JavaScript files under `fe/src/`, and Node `.mjs` probes directly under `server/evaluation/` and `fe/scripts/`. Retired `frontend/` code is available only through the pinned Git baseline.
- Excludes virtual environments, caches, generated bundles, object storage and dependencies.
- Runtime behavior must still be verified in source; this file is an index, not architecture documentation.
