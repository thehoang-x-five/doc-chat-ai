# TheDocAI Codebase Inventory

> Generated mechanically from the current source tree. Do not describe removed files here.
> Regenerate with `python scripts/generate_codebase_inventory.py`.

## Documentation and maintenance artifacts

### AGENTS.md
- Repository structure, dependency rules and mandatory coding-agent workflow.

### docs/MANUAL_CHAT_TEST_PLAN.md
- Current manual regression plan for chat modes, citations, tools, media and edit flows.

### docs/DOCUMENT_PREPROCESSING_PIPELINE.md
- Current Clean, Normalize, Structure and Chunk contract, quality gates, provenance fields and remaining product controls.

### docs/MULTI_AGENT_THESIS_UPGRADE_PLAN.md
- Target architecture and phased implementation plan for the multi-agent thesis upgrade.
- This is a roadmap, not a list of already implemented runtime features.

### docs/AGENTIC_P1_IMPLEMENTATION_AUDIT.md
- Current implementation status, verification evidence, limitations and remaining research gates for the P0/P1 pilot.

### docs/MULTI_AGENT_TWO_PERSON_WORK_BREAKDOWN.md
- Two-person implementation ownership, code touchpoints, dependencies, tests and milestone acceptance criteria for the multi-agent upgrade.
- This is an execution checklist, not a list of already implemented runtime features.

### docs/RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md
- Draft thesis problem statement, research gaps, hypotheses, datasets, baselines, metrics, controlled experiment protocol and planned code changes.
- Proposed Agent capabilities and scientific results in this document are target-state work until implemented and measured.

### docs/WEEK_04_RESEARCH_PROGRESS_REPORT.md
- Week 4 advisor-feedback response, clarified research direction, current progress, limitations and next-week plan.
- Separates existing software regression evidence from scientific baseline experiments that are still pending.

### docs/uml/multi_agent_target.puml
- Target-state multi-agent architecture diagram; it does not describe the current runtime.

### docs/uml/transformations_workflow.puml
- Current durable Transformations overview: DB runs, Study worker, retrieval, quality and output lifecycle.

### docs/uml/transformations_workflow_v1_detailed.puml
- Detailed current-state flow across FE, Study API, Job/Celery, hybrid retrieval, AI routing, quality/evidence, persistence and media.

### docs/uml/transformations_artifact_viewer_workflow.puml
- Current Hoc ngay renderer, interaction, progress and export flow.

### docs/uml/upload_workflow_new.puml
- Current parser routing, canonical normalization, quality, indexing and Graph RAG enrichment flow.

### docs/archive/
- Historical implementation audits retained for traceability, not current source of truth.

### docs/research/
- Research notes supporting the thesis and architecture decisions.

### docs/research/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx
- Generated thesis tracker containing broad-read papers, detailed-review selections, comparison methods, datasets, experiments and weekly reading progress.
- Run `python scripts/generate_paper_review_workbook.py` after changing the source metadata.

### scripts/generate_codebase_inventory.py
- Regenerates this source inventory from the current backend and frontend trees.

### scripts/generate_paper_review_workbook.py
- Generates and validates `docs/research/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx` from reviewable source metadata.

## Backend (Python) - 351 files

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

### server/alembic/versions/add_agentic_workflow_tables.py
- **Top-level functions:**
  - `upgrade`, `downgrade`
- **Purpose:**
  - Adds persistent P0/P1 runs, steps, idempotent tool calls, evidence, decisions, approvals and versioned workflow events.

### server/alembic/versions/add_chunk_provenance_metadata.py
- **Top-level functions:**
  - `upgrade`, `downgrade`
- **Purpose:**
  - Adds page-layout, section, media timestamp, parser and source provenance to canonical chunks.

### server/alembic/versions/add_citation_position.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_document_categories.py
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

### server/alembic/versions/add_notifications.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_processing_progress.py
- **Top-level functions:**
  - `upgrade`, `downgrade`

### server/alembic/versions/add_rolling_conversation_summaries.py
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

### server/alembic/versions/cdaba46904f0_add_chunk_metadata_fields.py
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
  - `get_redis`, `get_current_user`, `require_admin`, `get_current_user_optional`, `get_storage_path`, `get_max_file_size`, `resolve_workspace_id`, `get_workspace_id`

### server/app/api/v1/__init__.py
- No top-level classes or functions.

### server/app/api/v1/admin.py
- **Top-level functions:**
  - `_count_admins`, `_build_user_response`, `list_users`, `create_user`, `get_user_avatar`, `upload_user_avatar`, `delete_user_avatar`, `update_user`, `update_user_role`, `reset_user_password`, `revoke_user_sessions`, `_raise_admin_workspace_error`, `list_user_workspaces`, `create_user_workspace`, `update_workspace`, `delete_workspace`, `update_user_workspace_membership`, `remove_user_workspace_membership`, `transfer_workspace_owner`

### server/app/api/v1/agent_runs.py
- **Top-level functions:**
  - `_authorized_run`, `get_agent_run`, `get_agent_run_steps`, `get_agent_run_events`

### server/app/api/v1/analytics.py
- **Top-level functions:**
  - `get_usage_summary`, `get_usage_by_provider`, `get_usage_by_model`, `get_daily_usage`, `get_dashboard_stats`, `get_recent_activity`, `get_cost_breakdown`

### server/app/api/v1/apikeys.py
- **Classes:**
  - `ApiKeyInfo`
  - `SaveApiKeyRequest`
  - `TestApiKeyResponse`
- **Top-level functions:**
  - `get_api_keys`, `save_api_key`, `delete_api_key`, `test_api_key`, `_test_provider_key`

### server/app/api/v1/auth.py
- **Top-level functions:**
  - `get_client_ip`, `_backend_redirect_uri`, `_frontend_auth_redirect`, `google_login`, `google_callback`, `register`, `login`, `refresh_token`, `logout`, `request_otp`, `verify_otp`, `forgot_password`, `change_password`, `get_current_user_info`

### server/app/api/v1/categories.py
- **Classes:**
  - `CategoryCreate`
  - `CategoryUpdate`
  - `CategoryResponse`
  - `CategoryListResponse`
  - `SetCategoryRequest`
- **Top-level functions:**
  - `list_categories`, `create_category`, `update_category`, `delete_category`, `refresh_category_summary`, `categorize_document`, `set_document_category`

### server/app/api/v1/chat.py
- **Classes:**
  - `MessageSearchResult`
- **Top-level functions:**
  - `_get_cloudcode_account_scope`, `_optional_uuid`, `_metadata_agent_citations`, `_check_rate_limit_local`, `_release_stream_local`, `_check_rate_limit`, `_release_stream`, `_reset_context_token`, `check_workspace_access`, `get_conversation_message_count`, `create_conversation`, `list_conversations`, `get_conversation`, `update_conversation`, `bulk_delete_conversations`, `delete_conversation`, `toggle_pin_conversation`, `toggle_archive_conversation`, `update_conversation_note`, `get_messages`, `get_message_citations`, `edit_message_and_reprocess`, `send_message`, `stream_query`, `get_workspace_images`, `get_conversation_stats`, `search_workspace_messages`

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
  - `_oauth_key`, `_oauth_redis`, `_oauth_set`, `_oauth_get`, `_oauth_claim`, `_oauth_delete`, `_account_in_linked_group`, `_require_cloudcode_admin`, `start_oauth`, `browser_oauth_callback`, `_oauth_result_html`, `_process_oauth_callback`, `check_oauth_status`, `cancel_oauth`, `get_oauth_url`, `oauth_callback`, `add_account_from_refresh_token`, `list_accounts`, `add_account`, `remove_account`, `set_default_account`, `refresh_account`, `get_account_details`, `refresh_all_accounts`, `get_statistics`, `generate_content`, `list_available_models`, `reload_accounts`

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
  - `get_current_user_with_token`, `upload_document`, `upload_from_url`, `list_documents`, `get_document`, `confirm_presigned_upload_url`, `delete_document`, `archive_document`, `restore_document`, `reindex_document`, `retry_document_enrichment`, `get_document_versions`, `get_document_chunks`, `get_document_text`, `normalize_media_mime_type`, `build_content_disposition`, `download_document`

### server/app/api/v1/feedback.py
- **Classes:**
  - `LikeFeedbackRequest`
  - `DislikeFeedbackRequest`
  - `ReportFeedbackRequest`
  - `FeedbackResponse`
  - `FeedbackSummaryResponse`
- **Top-level functions:**
  - `_get_feedback_collector`, `like_response`, `dislike_response`, `report_response`, `get_feedback_summary`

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
  - `_has_provider_key`, `_provider_model_ids`, `_model_info`, `list_all_models`, `list_available_models`, `list_models_by_provider`, `list_models_by_type`

### server/app/api/v1/notifications.py
- **Top-level functions:**
  - `get_inbox`, `create_notification`, `mark_read`, `mark_all_read`

### server/app/api/v1/oauth.py
- **Classes:**
  - `OAuthCallbackResponse`
- **Top-level functions:**
  - `google_login`, `google_callback`, `list_accounts`

### server/app/api/v1/process.py
- **Classes:**
  - `DocumentCanceledError`
- **Top-level functions:**
  - `_check_canceled`, `process_document_sync`, `process_all_pending`, `process_document`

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
  - `_artifact_export_extension`, `_artifact_export_status`, `_raise_provider_http_error`, `_ensure_workspace_access`, `_quiz_response`, `_deck_response`, `_artifact_response`, `create_transformation_run`, `list_transformation_runs`, `get_transformation_run`, `cancel_transformation_run`, `retry_transformation_run`, `delete_transformation_run`, `list_quizzes`, `create_quiz`, `ai_edit_study_text`, `list_artifacts`, `list_artifact_summaries`, `generate_artifact`, `create_artifact`, `get_artifact`, `bulk_delete_study_results`, `delete_artifact`, `_delete_artifact_with_visuals`, `download_artifact`, `prepare_artifact_export`, `get_artifact_export_status`, `_generate_and_persist_artifact_visual`, `generate_artifact_visual`, `get_artifact_visual`, `update_artifact_progress`, `save_output_to_notebook`, `get_quiz`, `record_quiz_attempt`, `delete_quiz`, `list_flashcards`, `create_flashcards`, `get_flashcards`, `update_flashcard_status`, `reset_flashcards`, `delete_flashcards`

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

### server/app/db/models.py
- **Classes:**
  - `Base`
  - `User`
  - `RefreshToken`
  - `Notification`
  - `Workspace`
  - `WorkspaceUser`
  - `DocumentCategory`
  - `Document`
  - `DocumentVersion`
  - `Chunk`
  - `GraphChunkMapping`
  - `Job`
  - `Conversation`
  - `Message`
  - `Citation`
  - `AgentRun`
  - `AgentStep`
  - `AgentToolCall`
  - `AgentEvidence`
  - `AgentDecision`
  - `HumanApproval`
  - `WorkflowOutbox`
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

### server/app/db/repos/__init__.py
- No top-level classes or functions.

### server/app/db/repos/base.py
- **Classes:**
  - `BaseRepository` (methods: __init__, create, get, get_by, get_all, update, delete, count, exists)

### server/app/db/session.py
- **Top-level functions:**
  - `get_db`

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
  - `RequestLoggingMiddleware` (methods: dispatch)
  - `CorrelationIDFilter` (methods: filter)
- **Top-level functions:**
  - `get_correlation_id`, `setup_logging`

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
- No top-level classes or functions.

### server/app/queue/tasks/__init__.py
- **Top-level functions:**
  - `__getattr__`, `__dir__`

### server/app/queue/tasks/enrichment.py
- **Top-level functions:**
  - `_acquire_enrichment_lock`, `_release_enrichment_lock`, `_get_sync_session`, `_get_worker_event_loop`, `_materialize_image_assets`, `_process_enrichment_impl`, `process_enrichment`, `delete_document_graph`

### server/app/queue/tasks/index.py
- **Top-level functions:**
  - `_make_sync_session`, `process_index`

### server/app/queue/tasks/memori_tasks.py
- **Top-level functions:**
  - `_async_database_url`, `_run_with_isolated_session`, `create_rolling_summary_task`, `auto_title_conversation_task`, `queue_memori_fact_enrichment`, `_invalidate_user_memory_caches`, `invalidate_memori_cache_task`, `_invalidate_memori_cache_async`, `enrich_memori_facts_task`, `_enrich_memori_facts_async`, `extract_memori_facts_task`, `_extract_memori_async`, `_determine_preference_category`, `_determine_attribute_category`

### server/app/queue/tasks/normalize.py
- **Top-level functions:**
  - `_detect_language`, `_page_idx`, `_page_idx_from`, `_block_type`, `_block_content`, `_normalize_bbox`, `_base_block`, `_split_markdown_sections`, `_remove_represented_content`, `_reconcile_page_blocks`, `_blocks_from_pages`, `_append_structured_assets`, `_add_section_paths`, `_stable_block_id`, `_render_markdown`, `normalize_parser_output`, `quality_check`

### server/app/queue/tasks/ocr.py
- **Classes:**
  - `NonRetryableOCRTaskError`
- **Top-level functions:**
  - `_resolve_parse_method`, `_safe_enhanced_text`, `_get_sync_session`, `_load_pdf_page_images`, `_load_pdf_page_image_map`, `_pdf_embedded_image_regions`, `_bbox_measurements`, `_bbox_iou`, `_merge_pdf_image_regions`, `_picture_image`, `_persist_scanned_pdf_page_assets`, `_decode_text_bytes`, `_extract_rtf_text`, `_extract_html_text`, `_extract_odt_text`, `_extract_direct_text`, `_parse_csv_document`, `_extract_office_media_ocr`, `_extract_image_text_tesseract`, `_get_whisper_model`, `_format_media_time`, `_normalize_asr_text`, `_is_probably_asr_hallucination`, `_clean_asr_transcript`, `_format_groq_transcript`, `_prepare_media_for_transcription`, `_extract_video_subtitles`, `_extract_video_frame_text`, `_transcribe_media_file_with_groq`, `_transcribe_media_file`, `_extract_mixed_pdf_page_ocr`, `process_ocr`

### server/app/queue/tasks/study.py
- **Top-level functions:**
  - `_task_session_factory`, `process_study_transformation`, `_process_study_transformation`, `render_study_artifact_export`, `_render_study_artifact_export`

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
  - `AgentStepResponse`
  - `AgentEventResponse`
  - `AgentEventListResponse`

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
  - `RegisterRequest`
  - `LoginRequest`
  - `RefreshRequest`
  - `OTPRequestRequest`
  - `OTPVerifyRequest`
  - `ForgotPasswordRequest`
  - `ChangePasswordRequest`
  - `UserResponse`
  - `AuthTokenResponse`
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
  - `MessageCreate` (methods: validate_chat_mode)
  - `MessageResponse`
  - `MessageListResponse`
  - `SendMessageResponse`
  - `ChatStreamRequest` (methods: validate_chat_mode)
  - `ConversationStatsResponse`

### server/app/schemas/common.py
- **Classes:**
  - `ErrorResponse`
  - `SuccessResponse`

### server/app/schemas/document.py
- **Classes:**
  - `UploadFromUrlRequest`
  - `PresignedUploadRequest`
  - `DocumentFilters`
  - `PresignedUploadResponse`
  - `DocumentVersionResponse`
  - `ChunkResponse`
  - `DocumentResponse`
  - `DocumentDetailResponse`
  - `DocumentListResponse`

### server/app/schemas/job.py
- **Classes:**
  - `JobResponse`
  - `JobListResponse`
  - `JobCancelRequest`

### server/app/schemas/notifications.py
- **Classes:**
  - `NotificationCreateRequest`
  - `NotificationResponse`
  - `NotificationListResponse`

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
  - `QuizAttemptRequest`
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
  - `AddMemberRequest`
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

### server/app/services/agentic/adapters/__init__.py
- No top-level classes or functions.

### server/app/services/agentic/adapters/retrieval_tools.py
- **Top-level functions:**
  - `_uuid`, `_milliseconds`, `_first_value`, `_section_label`, `_columns`, `_source_type`, `_result_to_evidence`, `register_retrieval_tools`

### server/app/services/agentic/budget.py
- **Classes:**
  - `BudgetExceeded` (methods: __init__)
  - `BudgetUsage`
  - `BudgetTracker` (methods: __init__, check_deadline, remaining_seconds, consume_step, consume_replan, consume_tool_call, consume_tokens, remaining_output_tokens, consume_cost)

### server/app/services/agentic/contracts.py
- **Classes:**
  - `ExecutionMode`
  - `WorkflowVariant`
  - `VerificationStatus`
  - `VerificationAction`
  - `EvidenceLocator`
  - `Evidence`
  - `EvidenceBundle`
  - `Claim`
  - `ClaimVerification`
  - `VerificationResult` (methods: validate_action_payload)
  - `AgentAction`
  - `ToolResult`
  - `AgentStepPlan`
  - `RunBudget`
  - `ExecutionContext`
  - `RunProvenance`
  - `AgentEventEnvelope`
  - `WorkflowResult`

### server/app/services/agentic/persistence.py
- **Classes:**
  - `StateConflict`
  - `LeaseConflict`
  - `AgentRunRepository` (methods: __init__, _locked_run, _new_event, create_run, start_step, complete_step, record_tool_call, persist_evidence, record_verification, record_replan, complete_run, _close_running_steps, fail_run, cancel_run, checkpoint, acquire_step_lease, heartbeat_step_lease)
- **Top-level functions:**
  - `_now`

### server/app/services/agentic/prompts.py
- No top-level classes or functions.

### server/app/services/agentic/request_router.py
- **Classes:**
  - `RouteDecision`
  - `ComplexityRouter` (methods: route)

### server/app/services/agentic/tool_registry.py
- **Classes:**
  - `ToolDefinition` (methods: versioned_name)
  - `ToolRegistry` (methods: __init__, register, definition, idempotency_key, execute)

### server/app/services/agentic/workflow_engine.py
- **Classes:**
  - `AgenticWorkflowExecution` (methods: __init__, _hash, _provenance, _evidence_context, _draft, _citation_indices, _citation_contract_ok, _claim_citation_contract_ok, _refusal, _start, stream)
- **Top-level functions:**
  - `select_cited_evidence`
- **Runtime contract:** executes the opt-in P0/P1 evidence-critic vertical slice with hard budgets, claim citation gates, bounded re-plan and structured trace only.

### server/app/services/agents/__init__.py
- No top-level classes or functions.

### server/app/services/agents/coordinator_agent.py
- **Classes:**
  - `CoordinatorAgent` (methods: create_plan, replan_for_retrieval, replan_for_revision)

### server/app/services/agents/critic_agent.py
- **Classes:**
  - `CriticVerificationAgent` (methods: __init__, _extract_json, _evidence_text, _parse_result, verify)

### server/app/services/agents/evidence_agent.py
- **Classes:**
  - `MultimodalEvidenceAgent` (methods: __init__, _channels, _merge, collect)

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
  - `WorkspaceService` (methods: __init__, create, get, list_for_user, get_overview, update, delete, add_member, remove_member, leave, update_member_role, get_members, _get_membership, _check_permission, check_permission)

### server/app/services/auth/__init__.py
- No top-level classes or functions.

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
  - `AuthService` (methods: __init__, register, login, login_with_google, refresh, logout, _normalize_email, _otp_key, _otp_attempts_key, _otp_cooldown_key, _otp_email_cooldown_key, _otp_verified_key, request_otp, verify_otp_details, verify_otp, _consume_verified_otp_or_verify, forgot_password, change_password, _revoke_all_tokens, _revoke_all_tokens_by_email, get_user_by_id, get_user_by_email)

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
  - `_interprocess_store_lock`, `_encrypt_value`, `_decrypt_value`, `_load`, `_save`, `_refresh`, `split_configured_keys`, `_merge_new_keys_first`, `_migrate_plaintext_keys`, `list_user_api_key_metadata`, `save_user_api_key`, `delete_user_api_key`, `set_user_api_key_validity`, `get_user_api_key`

### server/app/services/conversation/__init__.py
- **Top-level functions:**
  - `__getattr__`, `__dir__`

### server/app/services/conversation/chat_pipeline.py
- **Classes:**
  - `StreamEventType`
  - `StreamEvent` (methods: to_sse)
  - `ProgressData`
  - `TokenData`
  - `MetadataData`
  - `ChatPipeline` (methods: __init__, cancel, _has_memory_signal, _should_run_tools, _bounded_provider_stream, _emit_saved_and_schedule_summary, _build_dedup_cache_query, _collect_output_safety_warnings, _sanitize_output_content, _with_output_safety, _normalize_citation_scores, _relevant_citations, _build_contextual_retrieval_query, _filter_persistable_citations, _normalize_metadata_value, _chat_mode, _current_user_uuid, _new_message, _is_blocked_history_message, _short_hash, _hash_list, _build_request_metadata, _metadata_event, stream_response, _stream_agentic_response, _stream_with_context, _retrieve_hybrid_chunks, _run_mandatory_rag_orchestration)
- **Top-level functions:**
  - `resolve_runtime_model`, `has_memory_signal`
- **Runtime contract:** evidence-first orchestration selects RAG behavior without an
  intermediate LLM call; retrieval and reranking run once, then the final prompt is
  streamed directly through `AIProviderManager`. Legacy `RAGService.query_stream()`
  is not re-entered from the normal Chat path. RAG-only receives a document-only
  prompt; Hybrid receives a source-aware prompt that may supplement weak evidence
  with clearly labelled general AI knowledge.

### server/app/services/conversation/conversation_service.py
- **Classes:**
  - `ConversationService` (methods: __init__, _ensure_valid_session, create_conversation, list_conversations, count_conversations, get_conversation, update_conversation, delete_conversation, delete_conversations, get_messages, add_user_message, add_assistant_message, track_usage, auto_title_conversation, get_conversation_stats)

### server/app/services/conversation/dedup_cache.py
- **Classes:**
  - `DedupCache` (methods: __init__, _hash_query, _make_key, get, set, check_and_set_processing, clear_processing)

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

### server/app/services/conversation/rolling_summary_service.py
- **Classes:**
  - `SummaryVersion`
  - `RollingSummaryContext` (methods: to_context_string)
  - `RollingSummaryService` (methods: __init__, _estimate_tokens, _get_llm_provider, should_create_new_version, create_new_version, get_summary_context, _get_latest_summary, _rank_old_summaries, _semantic_scores, _cosine_similarity, _build_prompt, _lexical_similarity, _terms)

### server/app/services/conversation/semantic_router.py
- **Classes:**
  - `RouteMatch`
  - `SemanticRouter` (methods: __init__, _initialize, _cosine_similarity, classify, get_greeting_response, get_chitchat_response)
- **Top-level functions:**
  - `get_semantic_router`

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
  - `graph_workspace_namespace`, `initialize_raganything`, `initialize_patterns`, `initialize_orchestration`

### server/app/services/core/rag/response_validation.py
- **Top-level functions:**
  - `is_provider_control_error`, `validate_internal_llm_answer`, `purge_invalid_lightrag_cache`

### server/app/services/core/rag/service.py
- **Classes:**
  - `RAGService` (methods: __new__, __init__, get_instance, _ensure_valid_session, _initialize, _ensure_legacy_initialized, query, query_stream, graph_query, graph_query_data, warm_workspace_graph, _finalize_pipeline, _get_workspace_graph_pipeline, shutdown, _generate_answer_with_fallback, query_with_corrective_rag, query_with_self_rag, query_with_adaptive_rag, query_with_corag, query_with_coral)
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
  - `ChunkingService` (methods: __init__, _estimate_tokens, _tokenize, _detokenize, _compute_hash, _extract_section_title, _normalize_chunk, _split_table, _split_code, _merge_provenance_lists, _block_provenance, _page_range_from_provenance, _coalesce_content_blocks, _deduplicate_chunks, chunk_content_list, chunk_text, chunk_by_paragraphs, _clean_text, _find_page_range, chunk_semantic, _split_sentences, _find_semantic_boundaries, _cosine_similarity, _create_chunks_from_boundaries, chunk_by_sentences, chunk_adaptive)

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
  - `DocumentService` (methods: __init__, upload, create_presigned_upload, confirm_presigned_upload, upload_from_url, _dispatch_ocr, get, list, delete, archive, restore, reindex, retry_enrichment, get_versions, get_chunks)

### server/app/services/documents/media_transcription.py
- **Top-level functions:**
  - `_env_int`, `_env_float`, `faster_whisper_options`, `transcription_metrics`

### server/app/services/documents/source_extraction_service.py
- **Classes:**
  - `SourceExtractionError`
  - `SourceExtractionResult`
  - `SourceExtractionService` (methods: extract_url, build_markdown, _try_content_core, _extract_web_basic, _extract_html_text, _try_youtube_transcript, _try_transcribe_remote_media, _download_audio_with_ytdlp, _get_whisper_model, _try_groq_transcribe_file, _format_groq_transcript, _transcribe_file, _normalize_asr_text, _is_probably_asr_hallucination, _clean_asr_transcript, _format_time, _validate_public_http_url, _is_youtube_url, _is_direct_media_url, _youtube_video_id, _fallback_title, _clean_text)

### server/app/services/generation/__init__.py
- No top-level classes or functions.

### server/app/services/generation/image_generation_service.py
- **Classes:**
  - `ImageGenerationResult`
  - `ImageGenerationService` (methods: __init__, _get_dimensions, generate, _generate_with_together, _generate_with_pollinations, _generate_with_huggingface, _generate_with_cloudcode, _generate_with_stability, _generate_with_gemini, get_supported_models)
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
  - `CloudCodeModel`
  - `ModelQuota` (methods: is_available, from_dict)
  - `GoogleToken` (methods: is_expired, to_dict, from_dict)
  - `CloudCodeAccount` (methods: is_available, get_model_quota, has_quota_for_model, get_best_available_model, update_quota_after_use, daily_requests, weekly_requests, avg_latency_ms, record_request)
  - `CloudCodeResponse`
  - `GoogleOAuth` (methods: get_auth_url, exchange_code, refresh_token, get_user_info)
  - `CloudCodeClient` (methods: __init__, _get_client, close, fetch_project_id, fetch_quota, generate_content, _convert_messages_to_gemini, _extract_content, _handle_stream_response)
  - `CloudCodeProviderManager` (methods: __init__, add_account_from_oauth, add_account_from_google_token, add_account_from_refresh_token, remove_account, list_accounts, _refresh_local_accounts_from_disk, _delete_account_files, _merge_duplicate_account, load_accounts, load_antigravity_accounts_from_dir, _load_accounts_from_dir, _load_antigravity_accounts, _parse_antigravity_account, _parse_local_account, _parse_optional_datetime, _save_account, _serialize_account, _merge_and_write_account_json, _sync_account_usage, _record_account_json, _record_account_request, _is_subscription_error, _mark_account_unavailable, _ensure_fresh_token, _accounts_for_request, _get_best_account_for_model, _get_best_account_any_model, _get_best_account, _detect_request_type, resolve_model, generate, stream_generate, close, refresh_account_quota, refresh_all_quotas, get_statistics, get_available_models, generate_image)
- **Top-level functions:**
  - `_account_file_lock`, `_encrypt_credential`, `_decrypt_credential`, `_build_generation_config`, `get_cloudcode_manager`, `init_cloudcode_manager`

### server/app/services/infrastructure/ai_providers/config_loader.py
- **Classes:**
  - `AIProviderConfigLoader` (methods: load_provider_configs, _parse_priorities, validate_config)

### server/app/services/infrastructure/ai_providers/deepseek.py
- **Classes:**
  - `DeepSeekProvider` (methods: __init__, _create_client, _rotate_key, _detect_code_document, chat_completion, vision_completion, check_health, supports_vision, get_name, close)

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
  - `get_ai_provider_manager`

### server/app/services/infrastructure/ai_providers/user_scope.py
- **Top-level functions:**
  - `visible_cloudcode_accounts`, `user_ai_provider_scope`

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

### server/app/services/quality/__init__.py
- **Top-level functions:**
  - `__getattr__`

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

### server/app/services/quality/hallucination_checker.py
- **Classes:**
  - `EntailmentResult`
  - `HallucinationCheckResult` (methods: to_dict)
  - `HallucinationChecker` (methods: __init__, check_faithfulness, _check_sentence, _check_with_llm, _check_with_heuristic, _split_sentences)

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
  - `_collect_item_text`, `separate_content`, `insert_text_content`, `insert_text_content_with_multimodal_content`, `get_processor_for_type`, `get_processor_supports`, `encode_image_to_base64`, `validate_image_file`, `get_image_mime_type`, `compute_mdhash_id`, `compute_file_hash`, `get_file_extension`, `get_file_basename`, `ensure_directory`, `is_supported_document`, `truncate_text`, `clean_text`, `count_tokens_approximate`, `format_table_body`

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
  - `BM25Index` (methods: __init__, _get_tokenizer, tokenize, search, _get_chunks)
  - `HybridResult`
  - `HybridRetriever` (methods: __init__, _init_query_expander, retrieve, _consume_background_graph_result, _track_background_graph_task, drain_background_graph_tasks, retrieve_intersection, _rerank_results, _graph_search, _vector_search, _bm25_search, _reciprocal_rank_fusion, to_retrieval_results)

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

### server/app/services/study/study_ai_scope.py
- **Top-level functions:**
  - `study_user_ai_scope`

### server/app/services/study/study_artifact_export_service.py
- **Classes:**
  - `StudyArtifactExport`
  - `StudyArtifactExportService` (methods: __init__, render, cache_key, _render_podcast, _render_lesson_video, _synthesize, _concat_audio, _render_video_segment, _concat_video, _run_ffmpeg, _plain_speech_text, _image_extension)

### server/app/services/study/study_practice_service.py
- **Classes:**
  - `StudyPracticeService` (methods: __init__, create_quiz, create_flashcards, generate_artifact, list_quizzes, list_flashcards, get_quiz, get_flashcards, record_quiz_attempt, update_flashcard_status, reset_flashcards, delete_quiz, delete_flashcards, ai_edit_text, _build_context, _collect_source_chunks, _generate_quiz_questions, _generate_flashcards, _normalize_output_language, _build_system_prompt, _build_user_message, _call_llm, _clean_generated_markdown, _content_sections, _labeled_fields, _split_checklist_items, _split_plan_check_items, _build_render_payload, _parse_json_object, _normalize_questions, _normalize_cards, _sentences, _fallback_questions, _fallback_cards, _concept)

### server/app/services/study/study_quality_service.py
- **Classes:**
  - `StudyQualityReport` (methods: to_dict)
  - `StudyArtifactQualityService` (methods: validate, _validate_quiz, _validate_flashcards, _validate_markdown, _validate_render_contract, _report, _evidence_map, _evidence_score, _markdown_sections, _tokens, _normalize)

### server/app/services/study/study_transformation_service.py
- **Classes:**
  - `StudyRunCapacityError`
  - `StudyTransformationService` (methods: __init__, create_run, enqueue, get_run, list_runs, cancel, retry, delete_run, execute, mark_failed, _generate, _attach_runtime_metadata, _record_event, _check_not_canceled, _delete_generated, _store_checkpoint, _clear_checkpoint, _load_checkpoint, _generated_text, _run_semantic_quality, _semantic_failures, _citation_map, _validate_documents, _find_idempotent, _enforce_capacity, _get_any_run, _result_reference, _safe_error)
- **Top-level functions:**
  - `transformation_run_payload`

### server/app/services/study/study_visual_service.py
- **Classes:**
  - `StudyVisualService` (methods: __init__, generate_lesson_scene)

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

### server/app/utils/files.py
- **Top-level functions:**
  - `validate_file_extension`, `validate_file_size`, `get_job_storage_path`, `get_job_input_path`, `get_job_output_path`, `save_uploaded_file`, `cleanup_job_files`, `get_file_info`

### server/app/utils/rag_logger.py
- **Classes:**
  - `RAGLogger` (methods: log_query, log_feedback)

### server/app/utils/text.py
- **Classes:**
  - `QueryExpansion`
  - `ProcessingQuality`
  - `EnhancedTextProcessor` (methods: __init__, spell_check, preserve_technical_terms, expand_query, process_query)
- **Top-level functions:**
  - `clean_text`, `preserve_layout_text`, `text_to_markdown`, `extract_metadata_from_text`, `format_confidence_score`, `split_text_by_pages`, `sanitize_filename`, `create_text_summary`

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
  - `get_file_extension`, `validate_file_type`, `validate_file_size`, `detect_mime_type`, `get_document_type`, `validate_file`, `detect_sql_injection`, `detect_prompt_injection`, `detect_and_mask_pii`, `validate_text_input`

### server/evaluation/__init__.py
- No top-level classes or functions.

### server/evaluation/metrics.py
- **Top-level functions:**
  - `_tokens`, `exact_match`, `token_f1`, `_source_matches`, `_locator_matches`, `_maximum_locator_matches`, `citation_scores`, `_percentile`, `aggregate_metrics`

### server/evaluation/runner.py
- **Top-level functions:**
  - `_is_refusal`, `_cited_source_numbers`, `_select_numbered_citations`, `_sha256`, `_git_commit`, `_load_cases`, `_validated_cases`, `_citation`, `_set_provider_scope`, `_generate_baseline`, `_run_agentic`, `run`, `parse_args`
- **Purpose:** runs B0-B3, P0 and P1 on the same locked JSONL split and writes predictions, metrics and reproducibility provenance.

### server/evaluation/schema.py
- **Classes:**
  - `GoldEvidenceLocator`
  - `BenchmarkCase` (methods: validate_answerability)
  - `PredictionCitation`
  - `BenchmarkPrediction`
  - `EvaluationRunProvenance`
  - `EvaluationMetrics`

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

### server/scripts/backfill_workspace_graph.py
- **Top-level functions:**
  - `_sync_database_url`, `enqueue_backfill`, `main`
- **Purpose:** dry-run or enqueue idempotent workspace-scoped Graph RAG enrichment for existing latest document versions.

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

### server/tests/agentic/test_agent_runs_api.py
- **Top-level functions:**
  - `_provenance`, `test_agent_run_trace_api_enforces_acl_and_event_cursor`

### server/tests/agentic/test_chat_citation_metadata.py
- **Top-level functions:**
  - `test_agent_citations_without_chunks_survive_message_reload`, `test_relational_citation_position_wins_over_metadata_fallback`

### server/tests/agentic/test_contracts_router_budget.py
- **Top-level functions:**
  - `test_router_preserves_chat_mode_policy_and_routes_complex_goals`, `test_budget_hard_limits_are_enforced`, `test_budget_tracker_exposes_remaining_global_deadline`, `test_budget_tracker_caps_each_generation_by_remaining_output_tokens`, `test_tool_registry_reuses_result_for_same_idempotency_key`, `test_verification_contract_rejects_incomplete_action_payloads`

### server/tests/agentic/test_evaluation_metrics.py
- **Top-level functions:**
  - `test_answer_and_citation_metrics_are_deterministic`, `test_citation_metric_distinguishes_bbox_and_modality`, `test_citation_metric_allows_prediction_to_have_more_locator_detail_than_gold`, `test_refusal_detection_is_consistent_for_vietnamese_and_english`, `test_baseline_citations_only_publish_sources_referenced_by_answer`, `test_unanswerable_cases_do_not_inflate_answer_or_citation_metrics`, `test_benchmark_validation_rejects_duplicate_case_ids`, `test_benchmark_validation_rejects_mixed_dataset_versions`

### server/tests/agentic/test_evidence_and_critic.py
- **Top-level functions:**
  - `_evidence`, `test_evidence_merge_deduplicates_chunk_and_keeps_provenance`, `test_critic_downgrades_supported_claim_without_evidence`, `test_critic_rejects_out_of_range_evidence_index`, `test_critic_rejects_supported_claim_without_claim_text`, `test_agent_context_cannot_be_supplied_by_tool_input`, `test_only_evidence_explicitly_cited_by_the_answer_is_published`, `test_retrieval_adapter_preserves_typed_multimodal_locators`

### server/tests/agentic/test_persistence.py
- **Top-level functions:**
  - `_provenance`, `test_run_outbox_checkpoint_and_lease_are_persistent`

### server/tests/agentic/test_workflow_integration.py
- **Classes:**
  - `_FakeProvider` (methods: __init__, generate_completion)
  - `_RevisionProvider` (methods: __init__, generate_completion)
  - `_FailingProvider` (methods: generate_completion)
- **Top-level functions:**
  - `_register_fake_retrieval`, `test_p0_p1_workflow_persists_ordered_trace`, `test_p1_revision_is_reverified_before_release`, `test_step_budget_is_checked_before_persisting_the_next_step`, `test_runtime_failure_closes_the_active_step`

### server/tests/chat_flow_contract.py
- **Top-level functions:**
  - `read`, `between`, `test_frontend_uses_stream_endpoint_and_no_direct_chat_endpoint`, `test_backend_direct_endpoint_removed_from_chat_api_and_schema`, `test_stream_and_edit_endpoints_pass_mode_image_and_edit_user_id`, `test_cache_key_is_privacy_safe_and_mode_scoped`, `test_cache_hit_runs_output_safety_before_metadata`, `test_synthetic_graph_citation_ids_are_not_persisted_to_db`, `test_request_and_runtime_message_metadata_fields_are_persisted`, `test_empty_document_filter_only_blocks_rag_only`, `test_rag_only_safe_chitchat_does_not_fall_through_to_retrieval`, `test_llm_only_skips_function_calling_and_uses_only_history_summary_context`, `test_function_registry_is_not_used_inside_chat_pipeline`, `test_image_generation_policy_blocks_normal_mode_and_rag_only`, `test_image_generation_mode_must_bypass_tool_layer_before_generation`, `test_rag_pipeline_contains_required_backbone_steps`, `test_evidence_first_rag_avoids_normal_path_intermediate_llm_calls`, `test_rag_citations_use_one_persisted_display_order_end_to_end`, `test_rag_only_no_good_citations_refuses_and_corrective_loop_not_for_rag_only`

### server/tests/conftest.py
- **Top-level functions:**
  - `cleanup_async_singletons`, `db_session`, `redis_client`, `workspace_id`, `user_id`, `conversation_id`, `conversation_with_messages`

### server/tests/study_artifact_render_contract.py
- **Top-level functions:**
  - `test_build_context_combines_manual_text_with_selected_documents`, `test_mind_map_payload_preserves_hierarchy`, `test_audio_payload_has_chapters_and_duration`, `test_planning_payloads_are_structured_for_product_renderers`, `test_study_plan_separates_source_answers_from_progress_tasks`, `test_canvas_payload_creates_columns`, `test_mock_exam_payload_has_timing_questions_and_answer_key`, `test_mock_exam_payload_separates_multiple_choice_and_essay_questions`, `test_faq_payload_separates_hint_before_answer`, `test_case_study_payload_separates_learning_workspace`, `test_comparison_payload_builds_source_matrix_and_synthesis`, `test_annotated_reading_payload_preserves_excerpt_and_margin_notes`, `test_selected_model_error_does_not_silently_fallback`, `test_auto_model_can_use_deterministic_quiz_fallback`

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
  - `test_memory_cache_set_get`, `test_memory_cache_memori`, `test_memory_cache_keeps_complete_context_bundle`, `test_parallel_memory_executor`, `test_parallel_memory_timeout_drains_cancelled_tasks`, `test_context_budget_allocation`, `test_latency_budget_allocation`, `test_retry_handler`

### server/tests/test_05d_orchestration.py
- **Top-level functions:**
  - `test_query_analyzer_simple`, `test_query_analyzer_complex`, `test_smart_router_routing`, `test_pattern_registry`, `test_independent_query_does_not_use_conversation_pattern`, `test_follow_up_query_uses_conversation_pattern`, `test_follow_up_retrieval_query_contains_prior_grounded_context`, `test_evidence_first_patterns_reuse_one_retrieval_without_llm_generation`, `test_all_nine_patterns_follow_evidence_only_contract`

### server/tests/test_06_rag_stream.py
- **Top-level functions:**
  - `test_rag_service_init`, `test_rag_query_stream`, `test_prompt_builder_vietnamese`, `test_prompt_builder_no_memory`, `test_prompt_builder_hybrid_can_supplement_missing_document_evidence`, `test_reranker_service`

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

### server/tests/test_admin_avatar_service.py
- **Classes:**
  - `FakeObjectStore` (methods: __init__, upload, download, delete)
- **Top-level functions:**
  - `test_avatar_validation_accepts_supported_image_signatures`, `test_avatar_validation_rejects_spoofed_content_type`, `test_avatar_validation_rejects_oversized_file`, `test_avatar_service_uses_one_deterministic_object_per_user`

### server/tests/test_admin_workspace_service.py
- **Top-level functions:**
  - `_create_user`, `test_admin_workspace_service_creates_and_lists_workspace`, `test_admin_workspace_service_transfers_owner_and_updates_membership`, `test_admin_workspace_service_does_not_remove_owner`, `test_admin_workspace_service_rejects_inactive_owner`, `test_workspace_member_can_leave_after_owner_transfer`, `test_workspace_owner_must_transfer_before_leaving`, `test_workspace_name_rejects_whitespace_only`

### server/tests/test_audit_2026_09_14_contracts.py
- **Top-level functions:**
  - `_read`, `test_model_catalog_excludes_retired_models_and_checks_provider_catalog`, `test_chat_and_study_recall_use_separate_memory_types`, `test_graph_search_uses_real_models_and_scoped_fields`, `test_empty_category_filter_is_rejected_before_chat_is_created`, `test_complex_text_formats_use_extracted_document_content`, `test_study_media_export_uses_a_background_job_with_status`, `test_transform_categories_and_user_role_confirmation_are_wired`, `test_document_tags_are_retired_without_losing_source_scope`

### server/tests/test_bulk_delete_contracts.py
- **Top-level functions:**
  - `_post_paths`, `test_bulk_delete_routes_are_registered_before_dynamic_fact_route`, `test_bulk_delete_contract_requires_one_to_one_hundred_items`, `test_conversation_bulk_delete_uses_one_transaction_and_one_timestamp`, `test_memory_bulk_delete_removes_graph_evidence_and_commits_once`, `test_study_bulk_delete_handles_mixed_results_in_one_commit`

### server/tests/test_chat_modes_matrix.py
- **Top-level functions:**
  - `test_llm_only_skips_tool_layer`, `test_rag_only_blocks_image_generation`, `test_cache_key_does_not_contain_raw_query`, `test_cache_hit_runs_safety_check`, `test_rag_only_rejects_synthetic_graph_source`

### server/tests/test_cloudcode_usage_tracking.py
- **Top-level functions:**
  - `_token`, `test_cloudcode_account_tracks_daily_weekly_and_failure_counts`, `test_cloudcode_usage_survives_account_reload`, `test_duplicate_google_accounts_are_exposed_as_one_identity`, `test_cloudcode_usage_updates_do_not_get_lost_between_managers`, `test_cloudcode_token_update_preserves_usage_from_another_manager`, `test_cloudcode_model_quota_patch_preserves_other_process_updates`, `test_inflight_cloudcode_usage_does_not_recreate_deleted_account`

### server/tests/test_document_preprocessing.py
- **Top-level functions:**
  - `test_every_allowed_upload_extension_has_an_extraction_route`, `test_direct_text_formats_preserve_visible_unicode`, `test_odt_direct_extraction_preserves_vietnamese`, `test_csv_is_normalized_as_a_table_without_breaking_quoted_cells`, `test_office_embedded_images_use_vietnamese_ocr`, `test_office_embedded_images_are_persisted_for_enrichment`, `test_docling_bottom_left_bbox_is_normalized_to_top_left`, `test_pdf_picture_crop_uses_normalized_render_coordinates`, `test_pdf_native_image_regions_fill_docling_detection_gaps`, `test_pdf_native_composite_is_not_duplicated_when_docling_splits_figures`, `test_enrichment_materializes_object_backed_images`, `test_normalize_keeps_object_backed_pdf_image_without_caption`, `test_every_image_extension_uses_the_lightweight_ocr_path`, `test_canonical_text_blocks_do_not_enter_multimodal_enrichment`, `test_multimodal_blocks_also_expose_searchable_text_to_graph_rag`, `test_parse_method_records_the_actual_extraction_engine`, `test_persisted_parse_method_fits_database_contract`, `test_combined_docling_ocr_provenance_is_preserved`, `test_missing_user_groq_key_falls_back_without_crashing`, `test_local_whisper_reports_segment_progress`, `test_local_whisper_keeps_quiet_decoded_speech`, `test_ocr_dispatch_persists_celery_task_id`, `test_standalone_image_uses_vietnamese_aware_ocr_without_structure_mode`, `test_paddleocr_v3_mapping_result_is_converted_to_text`, `test_paddleocr_inference_error_reaches_the_tesseract_fallback`, `test_tesseract_auto_mode_reruns_vietnamese_text_with_vie_model`, `test_tesseract_vietnamese_hint_uses_one_vie_pass`, `test_tesseract_normalizes_low_contrast_scan_before_ocr`, `test_tesseract_keeps_a4_resolution_and_records_word_confidence`, `test_tesseract_recovers_missing_tail_from_overlapping_strip`, `test_scanned_pdf_pages_are_persisted_for_vision`, `test_scanner_watermark_is_removed_without_dropping_page_text`, `test_multimodal_only_content_creates_lightrag_document_status`, `test_docling_dict_pages_and_body_model_are_not_serialized_as_text`, `test_quality_gate_rejects_serialized_docling_model_output`, `test_cleaner_removes_repeated_margins_and_preserves_lists`, `test_cleaner_normalizes_unicode_controls_and_pdf_line_wraps`, `test_empty_image_placeholder_does_not_bypass_quality_gate`, `test_multimodal_caption_does_not_bypass_multi_page_coverage_gate`, `test_numeric_equation_is_not_removed_as_a_page_number`, `test_fenced_and_typed_code_preserve_indentation`, `test_normalize_prefers_layout_and_keeps_page_bbox_and_section_path`, `test_incomplete_layout_is_reconciled_with_full_page_text`, `test_reconciliation_does_not_repeat_heading_and_preserves_reading_order`, `test_normalize_media_creates_timestamped_segments`, `test_source_contracts_preserve_format_for_docx_image_and_web`, `test_quality_gate_rejects_incomplete_multi_page_extraction`, `test_chunking_preserves_provenance_and_splits_long_tables`, `test_chunking_deduplicates_identical_blocks`, `test_image_caption_is_indexed_with_asset_metadata`, `test_duplicate_content_merges_all_provenance_locations`, `test_cleaner_dedup_provenance_sets_chunk_page_range`, `test_retrieval_and_rrf_preserve_chunk_provenance`, `test_query_embedding_does_not_block_async_retrieval_loop`, `test_cleaner_dedup_keeps_page_coverage_for_quality_gate`, `test_small_adjacent_ocr_blocks_are_coalesced_within_section`

### server/tests/test_e2e_pipeline.py
- **Top-level functions:**
  - `_collect_until_terminal`, `test_e2e_greeting_flow`, `test_rag_only_greeting_short_circuits_without_retrieval`, `test_e2e_document_query_flow`, `test_e2e_guardrails_block`, `test_guardrails_failure_is_fail_closed`, `test_e2e_requires_conversation`, `test_e2e_cancel_stream`, `test_e2e_conversation_auto_title`, `test_conversation_auto_title_fallback_is_not_retried`

### server/tests/test_graph_processing_status.py
- **Top-level functions:**
  - `test_completed_workspace_graph_requires_processed_status`, `test_failed_marker_is_not_treated_as_completed`, `test_processed_text_graph_does_not_require_multimodal_completion`, `test_wrong_workspace_or_backend_is_not_completed`, `test_internal_graph_llm_uses_controlled_fallback_models`, `test_internal_graph_llm_rejects_provider_control_message`, `test_invalid_lightrag_cache_entries_are_purged`, `test_explicit_request_model_never_uses_internal_fallback`, `test_vision_wrapper_forwards_image_data_to_provider`, `test_cloudcode_detects_openai_style_image_payload`, `test_multimodal_chunks_are_committed_before_document_status`

### server/tests/test_hybrid_retriever_graph.py
- **Top-level functions:**
  - `test_graph_search_requests_text_context_without_intermediate_answer`, `test_graph_workspace_namespace_is_stable_and_isolated`, `test_graph_evidence_similarity_prefers_source_overlap`, `test_graph_timeout_keeps_warmup_running`

### server/tests/test_product_security_contracts.py
- **Top-level functions:**
  - `test_memory_extraction_signal_only_accepts_durable_user_facts`, `test_runtime_model_prefers_provider_selected_model`, `test_manual_enrichment_retry_reuses_active_job`, `test_readiness_checks_cache_and_durable_celery_broker`, `test_stream_context_cleanup_tolerates_generator_finalization_in_copied_context`, `test_chat_provider_stream_has_a_first_item_deadline`, `test_conversation_list_reports_total_beyond_the_first_page`, `test_failed_staged_edit_preserves_the_existing_branch`, `test_successful_staged_edit_replaces_branch_only_at_done`, `test_cloudcode_account_list_serializes_visible_accounts`, `test_background_ai_scope_sets_and_resets_user_providers`, `test_chat_requests_reject_conflicting_modes`, `test_cloudcode_sensitive_routes_require_authentication`, `test_memori_mutations_are_scoped_to_entity_and_workspace`, `test_conversation_history_returns_latest_window_in_chronological_order`, `test_provider_stream_does_not_fallback_after_partial_output`, `test_redis_rate_counter_does_not_grow_after_limit`, `test_provider_health_uses_caller_cloudcode_scope`, `test_user_api_key_store_preserves_other_users_and_encrypts_secrets`, `test_credential_key_rotation_reads_retired_key_and_reencrypts`, `test_unreadable_user_api_key_is_quarantined_instead_of_breaking_catalog`

### server/tests/test_study_quality_service.py
- **Top-level functions:**
  - `source_chunks`, `test_quiz_contract_accepts_complete_grounded_questions`, `test_quiz_contract_rejects_invalid_options_and_duplicate_questions`, `test_evidence_map_does_not_claim_an_unrelated_chunk`, `test_five_minute_lesson_requires_renderable_scene_contract`, `test_podcast_requires_two_speakers`, `test_system_contract_cannot_be_replaced_by_custom_user_instruction`, `test_mock_exam_counts_and_repair_failures_are_system_owned`, `test_english_faq_labels_are_parsed_and_pass_the_bilingual_contract`, `test_faq_contract_rejects_an_item_with_missing_learning_fields`, `test_study_citation_map_deduplicates_sources_and_maps_units`, `test_semantic_quality_only_repairs_critical_failures`

### server/tests/test_tool_product_contracts.py
- **Top-level functions:**
  - `test_non_commands_do_not_call_tools`, `test_polite_creation_requests_call_tools`, `test_multiple_tasks_preserve_mention_order`, `test_valid_negative_constraint_does_not_cancel_creation`, `test_natural_content_search_routes_to_context_tool`, `test_numbered_document_list_commands_route_to_list_tool`, `test_every_document_tool_has_a_natural_chat_route`, `test_every_study_artifact_has_a_natural_chat_route`, `test_tool_language`, `test_partial_failure_reports_each_task_and_keeps_context`, `test_two_successful_study_tasks_return_one_combined_answer`, `test_metadata_failure_never_becomes_rag_noop`, `test_list_presentation_is_localized_and_reports_truncation`, `test_multiple_study_tools_render_as_one_natural_response`, `test_partial_study_batch_summarizes_success_and_failure_once`, `test_sse_metadata_serializes_database_decimals`, `test_tool_evidence_is_persisted_in_assistant_runtime_metadata`, `test_study_bound_prevents_partial_execution`, `test_tools_api_all_routes_authorize_and_execute`, `test_document_tools_search_vietnamese_without_accents_and_keep_real_citations`

### server/tests/test_workspace_overview.py
- **Top-level functions:**
  - `test_workspace_list_returns_loaded_member_count`, `test_workspace_overview_returns_normalized_counts`, `test_workspace_overview_rejects_non_member`, `test_workspace_overview_executes_against_postgres`

## Frontend (TypeScript/JavaScript) - 122 files

### frontend/src/App.tsx
- **Exports:** `App`, `AppOutletContext`

### frontend/src/components/auth/ForgotPasswordForm.tsx
- **Exports:** `ForgotPasswordForm`

### frontend/src/components/auth/OtpVerificationModal.tsx
- **Exports:** `OtpVerificationModal`

### frontend/src/components/auth/ProtectedRoute.tsx
- **Exports:** `ProtectedRoute`

### frontend/src/components/auth/RegisterForm.tsx
- **Exports:** `RegisterForm`

### frontend/src/components/chat/AgentTracePanel.tsx
- **Exports:** `AgentTracePanel`

### frontend/src/components/chat/CitationModal.tsx
- **Exports:** `CitationModal`

### frontend/src/components/chat/CitationNote.tsx
- **Exports:** `CitationNote`, `FeedbackButtons`, `MessageActions`

### frontend/src/components/chat/CollapsibleCitations.tsx
- **Exports:** `CollapsibleCitations`

### frontend/src/components/chat/FeedbackButtons.tsx
- **Exports:** `FeedbackButtons`

### frontend/src/components/chat/FloatingChatBubble.tsx
- **Exports:** `FloatingChatBubble`

### frontend/src/components/chat/InlineCitation.tsx
- **Exports:** `InlineCitation`

### frontend/src/components/chat/MessageContent.tsx
- **Exports:** `MessageContent`

### frontend/src/components/chat/SpeakerButton.tsx
- **Exports:** `SpeakerButton`

### frontend/src/components/chat/TokenUsageDisplay.tsx
- **Exports:** `TokenUsageDisplay`

### frontend/src/components/chat/ToolEvidencePopover.tsx
- **Exports:** `ToolEvidencePopover`

### frontend/src/components/chat/VoiceMicButton.tsx
- **Exports:** `VoiceMicButton`

### frontend/src/components/common/Card.tsx
- **Exports:** `Card`

### frontend/src/components/common/DocumentViewer.tsx
- **Exports:** `DocumentViewer`, `FILE_INPUT_ACCEPT`, `SUPPORTED_EXTENSIONS`

### frontend/src/components/common/ImageLightbox.tsx
- **Exports:** `ImageLightbox`

### frontend/src/components/common/Toast.tsx
- **Exports:** `Toast`

### frontend/src/components/layout/Header.tsx
- **Exports:** `Header`

### frontend/src/components/layout/Sidebar.tsx
- **Exports:** `Sidebar`

### frontend/src/components/layout/WorkspaceDialogs.tsx
- **Exports:** `CreateWorkspaceDialog`, `ManageWorkspaceDialog`

### frontend/src/components/memori/FactManagementPanel.tsx
- **Exports:** `FactManagementPanel`

### frontend/src/components/memori/KnowledgeGraphView.tsx
- **Exports:** `KnowledgeGraphView`

### frontend/src/components/memori/MemorySidebar.tsx
- **Exports:** `MemorySidebar`

### frontend/src/components/memori/index.ts
- **Exports:** `FactManagementPanel`, `KnowledgeGraphView`, `MemorySidebar`

### frontend/src/components/search/ProgressiveSearchUI.tsx
- **Exports:** `ProgressiveSearchUI`

### frontend/src/components/study/ArtifactViewer.tsx
- **Exports:** `ArtifactProgress`, `ArtifactRenderPayload`, `ArtifactSection`, `ArtifactSources`, `ArtifactViewer`

### frontend/src/components/study/LearningReviewPanel.tsx
- **Exports:** `LearningReviewPanel`

### frontend/src/components/study/StudyRunStatusCard.tsx
- **Exports:** `StudyRunStatusCard`

### frontend/src/components/ui/accordion.tsx
- **Exports:** `Accordion`, `AccordionContent`, `AccordionItem`, `AccordionTrigger`

### frontend/src/components/ui/alert-dialog.tsx
- **Exports:** `AlertDialog`, `AlertDialogAction`, `AlertDialogCancel`, `AlertDialogContent`, `AlertDialogDescription`, `AlertDialogFooter`, `AlertDialogHeader`, `AlertDialogOverlay`, `AlertDialogPortal`, `AlertDialogTitle`, `AlertDialogTrigger`

### frontend/src/components/ui/alert.tsx
- **Exports:** `Alert`, `AlertDescription`, `AlertTitle`

### frontend/src/components/ui/aspect-ratio.tsx
- **Exports:** `AspectRatio`

### frontend/src/components/ui/avatar.tsx
- **Exports:** `Avatar`, `AvatarFallback`, `AvatarImage`

### frontend/src/components/ui/badge.tsx
- **Exports:** `Badge`, `BadgeProps`, `badgeVariants`

### frontend/src/components/ui/breadcrumb.tsx
- **Exports:** `Breadcrumb`, `BreadcrumbEllipsis`, `BreadcrumbItem`, `BreadcrumbLink`, `BreadcrumbList`, `BreadcrumbPage`, `BreadcrumbSeparator`

### frontend/src/components/ui/button.tsx
- **Exports:** `Button`, `ButtonProps`, `buttonVariants`

### frontend/src/components/ui/calendar.tsx
- **Exports:** `Calendar`, `CalendarProps`

### frontend/src/components/ui/card.tsx
- **Exports:** `Card`, `CardContent`, `CardDescription`, `CardFooter`, `CardHeader`, `CardTitle`

### frontend/src/components/ui/carousel.tsx
- **Exports:** `Carousel`, `CarouselContent`, `CarouselItem`, `CarouselNext`, `CarouselPrevious`

### frontend/src/components/ui/chart.tsx
- **Exports:** `ChartConfig`, `ChartContainer`, `ChartLegend`, `ChartLegendContent`, `ChartStyle`, `ChartTooltip`, `ChartTooltipContent`

### frontend/src/components/ui/checkbox.tsx
- **Exports:** `Checkbox`

### frontend/src/components/ui/collapsible.tsx
- **Exports:** `Collapsible`, `CollapsibleContent`, `CollapsibleTrigger`

### frontend/src/components/ui/command.tsx
- **Exports:** `Command`, `CommandDialog`, `CommandEmpty`, `CommandGroup`, `CommandInput`, `CommandItem`, `CommandList`, `CommandSeparator`, `CommandShortcut`

### frontend/src/components/ui/context-menu.tsx
- **Exports:** `ContextMenu`, `ContextMenuCheckboxItem`, `ContextMenuContent`, `ContextMenuGroup`, `ContextMenuItem`, `ContextMenuLabel`, `ContextMenuPortal`, `ContextMenuRadioGroup`, `ContextMenuRadioItem`, `ContextMenuSeparator`, `ContextMenuShortcut`, `ContextMenuSub`, `ContextMenuSubContent`, `ContextMenuSubTrigger`, `ContextMenuTrigger`

### frontend/src/components/ui/dialog.tsx
- **Exports:** `Dialog`, `DialogClose`, `DialogContent`, `DialogDescription`, `DialogFooter`, `DialogHeader`, `DialogOverlay`, `DialogPortal`, `DialogTitle`, `DialogTrigger`

### frontend/src/components/ui/drawer.tsx
- **Exports:** `Drawer`, `DrawerClose`, `DrawerContent`, `DrawerDescription`, `DrawerFooter`, `DrawerHeader`, `DrawerOverlay`, `DrawerPortal`, `DrawerTitle`, `DrawerTrigger`

### frontend/src/components/ui/dropdown-menu.tsx
- **Exports:** `DropdownMenu`, `DropdownMenuCheckboxItem`, `DropdownMenuContent`, `DropdownMenuGroup`, `DropdownMenuItem`, `DropdownMenuLabel`, `DropdownMenuPortal`, `DropdownMenuRadioGroup`, `DropdownMenuRadioItem`, `DropdownMenuSeparator`, `DropdownMenuShortcut`, `DropdownMenuSub`, `DropdownMenuSubContent`, `DropdownMenuSubTrigger`, `DropdownMenuTrigger`

### frontend/src/components/ui/form.tsx
- **Exports:** `Form`, `FormControl`, `FormDescription`, `FormField`, `FormItem`, `FormLabel`, `FormMessage`, `useFormField`

### frontend/src/components/ui/hover-card.tsx
- **Exports:** `HoverCard`, `HoverCardContent`, `HoverCardTrigger`

### frontend/src/components/ui/input-otp.tsx
- **Exports:** `InputOTP`, `InputOTPGroup`, `InputOTPSeparator`, `InputOTPSlot`

### frontend/src/components/ui/input.tsx
- **Exports:** `Input`

### frontend/src/components/ui/label.tsx
- **Exports:** `Label`

### frontend/src/components/ui/menubar.tsx
- **Exports:** `Menubar`, `MenubarCheckboxItem`, `MenubarContent`, `MenubarGroup`, `MenubarItem`, `MenubarLabel`, `MenubarMenu`, `MenubarPortal`, `MenubarRadioGroup`, `MenubarRadioItem`, `MenubarSeparator`, `MenubarShortcut`, `MenubarSub`, `MenubarSubContent`, `MenubarSubTrigger`, `MenubarTrigger`

### frontend/src/components/ui/navigation-menu.tsx
- **Exports:** `NavigationMenu`, `NavigationMenuContent`, `NavigationMenuIndicator`, `NavigationMenuItem`, `NavigationMenuLink`, `NavigationMenuList`, `NavigationMenuTrigger`, `NavigationMenuViewport`, `navigationMenuTriggerStyle`

### frontend/src/components/ui/pagination.tsx
- **Exports:** `Pagination`, `PaginationContent`, `PaginationEllipsis`, `PaginationItem`, `PaginationLink`, `PaginationNext`, `PaginationPrevious`

### frontend/src/components/ui/popover.tsx
- **Exports:** `Popover`, `PopoverContent`, `PopoverTrigger`

### frontend/src/components/ui/progress.tsx
- **Exports:** `Progress`

### frontend/src/components/ui/radio-group.tsx
- **Exports:** `RadioGroup`, `RadioGroupItem`

### frontend/src/components/ui/resizable.tsx
- **Exports:** `ResizableHandle`, `ResizablePanel`, `ResizablePanelGroup`

### frontend/src/components/ui/scroll-area.tsx
- **Exports:** `ScrollArea`, `ScrollBar`

### frontend/src/components/ui/select.tsx
- **Exports:** `Select`, `SelectContent`, `SelectGroup`, `SelectItem`, `SelectLabel`, `SelectScrollDownButton`, `SelectScrollUpButton`, `SelectSeparator`, `SelectTrigger`, `SelectValue`

### frontend/src/components/ui/separator.tsx
- **Exports:** `Separator`

### frontend/src/components/ui/sheet.tsx
- **Exports:** `Sheet`, `SheetClose`, `SheetContent`, `SheetDescription`, `SheetFooter`, `SheetHeader`, `SheetOverlay`, `SheetPortal`, `SheetTitle`, `SheetTrigger`

### frontend/src/components/ui/sidebar.tsx
- **Exports:** `Sidebar`, `SidebarContent`, `SidebarFooter`, `SidebarGroup`, `SidebarGroupAction`, `SidebarGroupContent`, `SidebarGroupLabel`, `SidebarHeader`, `SidebarInput`, `SidebarInset`, `SidebarMenu`, `SidebarMenuAction`, `SidebarMenuBadge`, `SidebarMenuButton`, `SidebarMenuItem`, `SidebarMenuSkeleton`, `SidebarMenuSub`, `SidebarMenuSubButton`, `SidebarMenuSubItem`, `SidebarProvider`, `SidebarRail`, `SidebarSeparator`, `SidebarTrigger`, `useSidebar`

### frontend/src/components/ui/skeleton.tsx
- **Exports:** `Skeleton`

### frontend/src/components/ui/slider.tsx
- **Exports:** `Slider`

### frontend/src/components/ui/sonner.tsx
- **Exports:** `Toaster`, `toast`

### frontend/src/components/ui/switch.tsx
- **Exports:** `Switch`

### frontend/src/components/ui/table.tsx
- **Exports:** `Table`, `TableBody`, `TableCaption`, `TableCell`, `TableFooter`, `TableHead`, `TableHeader`, `TableRow`

### frontend/src/components/ui/tabs.tsx
- **Exports:** `Tabs`, `TabsContent`, `TabsList`, `TabsTrigger`

### frontend/src/components/ui/textarea.tsx
- **Exports:** `Textarea`, `TextareaProps`

### frontend/src/components/ui/toast.tsx
- **Exports:** `Toast`, `ToastAction`, `ToastClose`, `ToastDescription`, `ToastProvider`, `ToastTitle`, `ToastViewport`

### frontend/src/components/ui/toaster.tsx
- **Exports:** `Toaster`

### frontend/src/components/ui/toggle-group.tsx
- **Exports:** `ToggleGroup`, `ToggleGroupItem`

### frontend/src/components/ui/toggle.tsx
- **Exports:** `Toggle`, `toggleVariants`

### frontend/src/components/ui/tooltip.tsx
- **Exports:** `Tooltip`, `TooltipContent`, `TooltipProvider`, `TooltipTrigger`

### frontend/src/components/ui/use-toast.ts
- **Exports:** `toast`, `useToast`

### frontend/src/hooks/use-mobile.tsx
- **Exports:** `useIsMobile`

### frontend/src/hooks/use-toast.ts
- **Exports:** `reducer`, `toast`, `useToast`

### frontend/src/hooks/useMemori.ts
- **Exports:** `useMemori`

### frontend/src/hooks/useToastQueue.ts
- **Exports:** `useToastQueue`

### frontend/src/hooks/useVoiceRecorder.ts
- **Exports:** `useVoiceRecorder`

### frontend/src/lib/api.ts
- **Exports:** `AIModel`, `AdminUser`, `AdminUserListResponse`, `AdminWorkspace`, `AgentEventEnvelope`, `AgentRun`, `AgentStep`, `AppNotification`, `AuthTokens`, `Category`, `ChatQualityWarning`, `ChatRuntimeMetadata`, `ChatStreamOptions`, `Chunk`, `Citation`, `Conversation`, `ConversationPage`, `CreateStudyArtifactPayload`, `CreateStudyPracticePayload`, `CreateStudyTransformationRunPayload`, `Document`, `DocumentVersion`, `GenerateStudyArtifactPayload`, `Job`, `MemoriFact`, `MemoriRecallRequest`, `MemoriRecallResponse`, `MemoriStatsResponse`, `MemoriTriple`, `Message`, `NotificationListResponse`, `ProviderHealth`, `SaveStudyOutputToNotebookPayload`, `StudyAIEditPayload`, `StudyAIEditResult`, `StudyArtifact`, `StudyArtifactExportStatus`, `StudyArtifactSummary`, `StudyArtifactVisual`, `StudyFlashcard`, `StudyFlashcardDeck`, `StudyQuizQuestion`, `StudyQuizSet`, `StudySourceChunk`, `StudyToolCall`, `StudyTransformationRun`, `StudyTransformationRunStatus`, `UsageStats`, `User`, `Workspace`, `WorkspaceImage`, `WorkspaceMember`, `WorkspaceOverview`, `addFacts`, `addTriples`, `apiClient`, `cleanupFacts`, `getKnowledgeGraph`, `getMemoryStats`, `recallFacts`

### frontend/src/lib/auth.tsx
- **Exports:** `AuthProvider`, `useAuth`, `useAuthStore`

### frontend/src/lib/authStore.ts
- **Exports:** `useAuthStore`

### frontend/src/lib/hooks/useCitations.ts
- **Exports:** `useCitations`

### frontend/src/lib/hooks/useConversations.ts
- **Exports:** `Conversation`, `useConversations`

### frontend/src/lib/hooks/useMessages.ts
- **Exports:** `Message`, `useMessages`

### frontend/src/lib/i18n/index.tsx
- **Exports:** `I18nProvider`, `Language`, `Translations`, `useI18n`, `useTranslation`

### frontend/src/lib/i18n/translations/en.ts
- **Exports:** `en`

### frontend/src/lib/i18n/translations/vi.ts
- **Exports:** `vi`

### frontend/src/lib/multilingualSpeech.ts
- **Exports:** `SpeechLanguage`, `SpeechLanguageAnalysis`, `SpeechSegment`, `analyzeSpeechLanguages`, `buildSpeechSegments`, `detectSpeechLanguage`, `loadSpeechVoices`, `selectSpeechPersona`, `selectSpeechPersonas`, `selectSpeechVoice`, `stripSpeechMarkdown`

### frontend/src/lib/queryClient.ts
- **Exports:** `QUERY_KEYS`, `WORKSPACE_DATA_CHANGED_EVENT`, `invalidateToolSideEffects`, `queryClient`

### frontend/src/lib/utils.ts
- **Exports:** `cn`

### frontend/src/main.tsx
- No explicit named export detected.

### frontend/src/pages/NotFound.tsx
- **Exports:** `NotFound`

### frontend/src/routes/AIConfig.tsx
- **Exports:** `AIConfig`

### frontend/src/routes/Account.tsx
- **Exports:** `Account`

### frontend/src/routes/Analytics.tsx
- **Exports:** `Analytics`

### frontend/src/routes/AuthCallback.tsx
- **Exports:** `AuthCallback`

### frontend/src/routes/Chat.tsx
- **Exports:** `Chat`

### frontend/src/routes/Dashboard.tsx
- **Exports:** `Dashboard`

### frontend/src/routes/Help.tsx
- **Exports:** `Help`

### frontend/src/routes/KnowledgeBase.tsx
- **Exports:** `KnowledgeBase`

### frontend/src/routes/Login.tsx
- **Exports:** `Login`

### frontend/src/routes/MemoryManagement.tsx
- **Exports:** `MemoryManagement`

### frontend/src/routes/Settings.tsx
- **Exports:** `Settings`

### frontend/src/routes/Transformations.tsx
- **Exports:** `Transformations`

### frontend/src/routes/Users.tsx
- **Exports:** `Users`

### frontend/src/stores/bubbleStore.ts
- **Exports:** `BubbleMode`, `useBubbleStore`

### frontend/src/stores/chatStore.ts
- **Exports:** `ChatProgress`, `globalAbortControllers`, `useChatStore`

### frontend/src/stores/transformationsStore.ts
- **Exports:** `TransformationsUiSnapshot`, `useTransformationsStore`

### frontend/src/types.ts
- **Exports:** `ALLOWED_EXTENSIONS`, `ALLOWED_TYPES`, `BatchJob`, `BoundingBox`, `ConvertOptions`, `DocumentIntelligence`, `HighlightMatch`, `LayoutSettings`, `MAX_FILE_SIZE`, `OcrBlock`, `OcrLanguage`, `OcrLayoutPage`, `OcrLine`, `OcrMode`, `OcrPage`, `OcrResult`, `OcrSettings`, `OcrWord`, `OutputFormat`, `OutputOptions`, `PostProcessing`, `PreprocessSettings`, `ProcessStatus`, `ProgressState`, `RegionBox`, `RegionSelection`, `SecuritySettings`, `StructuredResult`, `TabType`, `ThemeMode`, `ToastMessage`

### frontend/src/types/memori.ts
- **Exports:** `MemoriFact`, `MemoriStats`, `MemoriTriple`, `MemorySourceType`, `MemoryType`, `PendingMemoryFact`, `RecallRequest`, `RecallResponse`

### frontend/src/utils/citationParser.ts
- **Exports:** `Citation`, `ParseResult`, `ParsedCitation`, `formatCitationPages`, `formatRelevance`, `getCitationPages`, `getRelevanceColor`, `groupCitationsByDocument`, `normalizeCitation`, `normalizeCitations`, `parseCitations`, `stripGeneratedReferenceSection`, `truncateText`

### frontend/src/utils/error.ts
- **Exports:** `translateErrorMessage`

### frontend/src/utils/file.ts
- **Exports:** `createObjectUrl`, `downloadBlob`, `findMatches`, `formatBytes`, `generateId`, `getFileExtension`, `isImageFile`, `isPdfFile`, `readFileAsText`, `revokeObjectUrl`, `validateFile`

### frontend/src/vite-env.d.ts
- No explicit named export detected.

## Inventory scope

- Includes Python files under `server/` and TypeScript/JavaScript files under `frontend/src/`.
- Excludes virtual environments, caches, generated bundles, object storage and dependencies.
- Runtime behavior must still be verified in source; this file is an index, not architecture documentation.
