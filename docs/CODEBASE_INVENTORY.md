# Current Source Inventory

Generated from existing source paths. Python symbols use the standard AST parser; frontend entries map files, not inferred TypeScript exports.

Source files: 663
## server/app/__init__.py


## server/app/api/__init__.py


## server/app/api/deps.py

- Function `get_redis`
- Function `get_current_user`
- Function `require_admin`
- Function `ensure_workspace_member`
- Function `get_current_user_optional`
- Function `get_storage_path`
- Function `get_max_file_size`
- Function `resolve_workspace_id`
- Function `get_workspace_id`

## server/app/api/v1/__init__.py


## server/app/api/v1/admin.py

- Function `get_ai_execution_metrics`
- Function `_count_admins`
- Function `_lock_admin_changes`
- Function `_build_user_response`
- Function `list_users`
- Function `create_user`
- Function `get_user_avatar`
- Function `upload_user_avatar`
- Function `delete_user_avatar`
- Function `update_user`
- Function `update_user_role`
- Function `reset_user_password`
- Function `revoke_user_sessions`
- Function `_raise_admin_workspace_error`
- Function `list_user_workspaces`
- Function `create_user_workspace`
- Function `update_workspace`
- Function `delete_workspace`
- Function `update_user_workspace_membership`
- Function `remove_user_workspace_membership`
- Function `transfer_workspace_owner`

## server/app/api/v1/agent_runs.py

- Function `list_conversation_runs`
- Function `stop_agent_run`
- Function `_stage_approved_study_job`
- Function `_authorized_run`
- Function `get_run_contract`
- Function `get_team_tasks`
- Function `get_actor_wait`
- Function `reply_to_actor`
- Function `decide_actor_action`
- Function `get_agent_run`
- Function `get_agent_run_steps`
- Function `get_agent_run_events`
- Function `get_agent_run_decisions`
- Function `get_agent_run_recommendations`
- Function `get_agent_run_approvals`
- Function `resolve_agent_approval`

## server/app/api/v1/agents.py

- Class `MemoryRecallPreview`:
- Function `recall_memory`
- Function `list_memory`
- Function `create_memory`
- Function `review_memory`
- Function `merge_memories`
- Function `restore_memory`
- Function `undo_memory_merge`
- Function `memory_history`
- Function `update_memory`
- Function `memory_repository`
- Function `list_groups`
- Function `create_group`
- Function `list_skills`
- Function `create_skill`
- Function `get_skill`
- Function `update_skill`
- Function `delete_skill`
- Function `get_group`
- Function `save_group`
- Function `agent_files`
- Function `pin_group_answer`
- Function `unpin_group_answer`
- Function `agent_catalog`
- Function `list_agents`
- Function `create_agent`
- Function `conversation_agents`
- Function `add_conversation_agent`
- Function `update_conversation_agent`
- Function `agent_revisions`
- Function `start_agent_chat`
- Function `agent_chat_history`
- Function `get_agent`
- Function `update_agent`
- Function `clone_agent`
- Function `delete_agent`

## server/app/api/v1/analytics.py

- Function `get_usage_summary`
- Function `get_usage_by_provider`
- Function `get_usage_by_model`
- Function `get_daily_usage`
- Function `get_dashboard_stats`
- Function `get_recent_activity`
- Function `get_cost_breakdown`

## server/app/api/v1/apikeys.py

- Class `ApiKeyInfo`:
- Class `SaveApiKeyRequest`:
- Class `TestApiKeyResponse`:
- Function `get_api_keys`
- Function `save_api_key`
- Function `delete_api_key`
- Function `test_api_key`

## server/app/api/v1/auth.py

- Function `_check_auth_rate_limit`
- Function `_google_auth_state_key`
- Function `_google_exchange_key`
- Function `_store_google_auth_state`
- Function `_consume_google_auth_state`
- Function `_store_google_exchange`
- Function `_consume_google_exchange`
- Function `get_client_ip`
- Function `_backend_redirect_uri`
- Function `_validated_frontend_origin`
- Function `_frontend_auth_redirect`
- Function `google_login`
- Function `google_callback`
- Function `exchange_google_login`
- Function `register`
- Function `login`
- Function `refresh_token`
- Function `logout`
- Function `request_otp`
- Function `verify_otp`
- Function `forgot_password`
- Function `change_password`
- Function `get_current_user_info`
- Function `get_recent_account_activity`

## server/app/api/v1/categories.py

- Function `_require_workspace_access`
- Class `CategoryCreate`:
- Class `CategoryUpdate`:
- Class `CategoryResponse`:
- Class `CategoryListResponse`:
- Function `list_categories`
- Function `create_category`
- Function `update_category`
- Function `delete_category`
- Function `refresh_category_summary`
- Function `categorize_document`
- Class `SetCategoryRequest`:
- Function `set_document_category`

## server/app/api/v1/chat.py

- Function `surface_capabilities`
- Function `_conversation_write_lock_key`
- Function `_acquire_conversation_write_lock`
- Function `_release_conversation_write_lock`
- Function `_get_cloudcode_account_scope`
- Function `_optional_uuid`
- Function `_metadata_agent_citations`
- Function `_check_rate_limit_local`
- Function `_release_stream_local`
- Function `_check_rate_limit`
- Function `_release_stream`
- Function `_reset_context_token`
- Function `check_workspace_access`
- Function `get_conversation_message_count`
- Function `create_conversation`
- Function `list_conversations`
- Function `get_conversation`
- Function `update_conversation`
- Function `_build_send_message_response`
- Function `bulk_delete_conversations`
- Function `delete_conversation`
- Function `toggle_pin_conversation`
- Function `toggle_archive_conversation`
- Function `update_conversation_note`
- Function `get_messages`
- Function `get_message_citations`
- Function `edit_message_and_reprocess`
- Function `send_message`
- Function `stream_query`
- Function `get_workspace_images`
- Function `get_conversation_stats`
- Class `MessageSearchResult`:
- Function `search_workspace_messages`

## server/app/api/v1/cloudcode.py

- Function `_oauth_key`
- Function `_oauth_redis`
- Function `_oauth_set`
- Function `_oauth_get`
- Function `_oauth_claim`
- Function `_oauth_delete`
- Function `_change_account_access`
- Function `_require_cloudcode_admin`
- Class `OAuthUrlResponse`:
- Class `OAuthStartResponse`:
- Class `OAuthStatusResponse`:
- Class `OAuthCallbackRequest`:
- Class `AddRefreshTokenRequest`:
- Class `AccountResponse`:
- Class `AccountListResponse`:
- Class `StatisticsResponse`:
- Class `GenerateRequest`:
- Class `GenerateResponse`:
- Function `start_oauth`
- Function `browser_oauth_callback`
- Function `_oauth_result_html`
- Function `_process_oauth_callback`
- Function `check_oauth_status`
- Function `cancel_oauth`
- Function `get_oauth_url`
- Function `oauth_callback`
- Function `add_account_from_refresh_token`
- Function `list_accounts`
- Function `add_account`
- Function `remove_account`
- Function `revoke_account_sharing`
- Function `set_default_account`
- Function `refresh_account`
- Function `get_account_details`
- Function `refresh_all_accounts`
- Function `get_statistics`
- Function `generate_content`
- Function `list_available_models`
- Function `reload_accounts`

## server/app/api/v1/dashboard.py

- Class `DashboardRequest`:
- Class `PatternDashboardRequest`:
- Class `ComparisonDashboardRequest`:
- Class `ChartDataResponse`:
- Class `AlertResponse`:
- Class `DashboardResponse`:
- Function `get_pattern_dashboard`
- Function `get_system_dashboard`
- Function `get_comparison_dashboard`
- Function `export_pattern_dashboard_json`
- Function `export_pattern_dashboard_html`
- Function `export_system_dashboard_json`
- Function `export_system_dashboard_html`
- Function `get_health_summary`
- Function `list_patterns`

## server/app/api/v1/documents.py

- Function `upload_document`
- Function `upload_from_url`
- Function `list_documents`
- Function `get_document`
- Function `rename_document`
- Function `confirm_presigned_upload_url`
- Function `delete_document`
- Function `archive_document`
- Function `restore_document`
- Function `reindex_document`
- Function `retry_document_enrichment`
- Function `get_document_versions`
- Function `get_document_chunks`
- Function `get_document_text`
- Function `normalize_media_mime_type`
- Function `build_content_disposition`
- Function `download_document`

## server/app/api/v1/execution_diagnostics.py

- Function `response`
- Function `summary`
- Function `spans`
- Function `trace`
- Function `acknowledge`

## server/app/api/v1/feedback.py

- Class `FeedbackTarget`: `validate_source`
- Class `LikeFeedbackRequest`:
- Class `DislikeFeedbackRequest`:
- Class `ReportFeedbackRequest`:
- Class `FeedbackResponse`:
- Class `FeedbackSummaryResponse`:
- Function `_get_feedback_collector`
- Function `_ensure_feedback_target`
- Function `like_response`
- Function `dislike_response`
- Function `report_response`
- Function `get_feedback_summary`

## server/app/api/v1/health.py

- Class `ComponentHealth`:
- Class `ProviderHealthInfo`:
- Class `HealthResponse`:
- Class `DetailedHealthResponse`:
- Class `ReadinessResponse`:
- Class `LivenessResponse`:
- Function `set_startup_time`
- Function `get_uptime`
- Function `check_database`
- Function `check_redis`
- Function `check_celery_broker`
- Function `check_minio`
- Function `check_celery`
- Function `check_rag_cache`
- Function `check_evaluation_service`
- Function `check_timeline_service`
- Function `get_provider_health_info`
- Function `health_check`
- Function `detailed_health_check`
- Function `readiness_probe`
- Function `liveness_probe`
- Function `provider_health`
- Function `provider_health_history`

## server/app/api/v1/images.py

- Class `ImageGenerateRequest`:
- Class `ImageGenerateResponse`:
- Class `ImageModelInfo`:
- Class `ImageModelsResponse`:
- Function `generate_image`
- Function `get_image_models`

## server/app/api/v1/internal_research.py

- Function `listing`
- Function `create`
- Function `read`
- Function `action`
- Function `export`

## server/app/api/v1/learning_journey.py

- Function `read`
- Function `outline`
- Function `action`
- Function `attempt`

## server/app/api/v1/learning_planner.py

- Function `access`
- Function `scoped`
- Function `row`
- Function `payload`
- Function `validate_link`
- Function `create_once`
- Function `get_goal`
- Function `create_goal`
- Function `update_goal`
- Function `tasks`
- Function `create_task`
- Function `update_task`
- Function `delete_task`
- Function `validate_task`
- Function `timing`
- Function `create_event`
- Function `occurrence`
- Function `update_event`
- Function `delete_event`
- Function `bounds`
- Function `calendar_items`
- Function `calendar`
- Function `export_calendar`
- Function `reminders`
- Function `deliver_calendar_reminders`

## server/app/api/v1/memori.py

- Function `_queue_memory_cache_invalidation`
- Function `require_memori_access`
- Class `FactCreate`:
- Class `FactContentUpdate`:
- Class `FactBulkDeleteRequest`:
- Class `FactResponse`:
- Class `PendingFactResponse`:
- Class `PendingFactApproval`:
- Class `TripleCreate`:
- Class `TripleResponse`:
- Class `RecallRequest`:
- Class `RecallResponse`:
- Class `ActivityBucketResponse`:
- Class `MemoryStatsResponse`:
- Function `list_pending_facts`
- Function `approve_pending_fact`
- Function `reject_pending_fact`
- Function `recall_facts`
- Function `list_facts`
- Function `bulk_delete_facts`
- Function `add_facts`
- Function `add_triples`
- Function `get_knowledge_graph`
- Function `get_memory_stats`
- Function `delete_fact`
- Function `update_fact_content`
- Function `cleanup_facts`
- Class `PreferenceCreate`:
- Class `PreferenceResponse`:
- Function `add_preferences`
- Function `get_preferences`
- Function `update_preference`
- Function `delete_preference`
- Class `AttributeCreate`:
- Class `AttributeResponse`:
- Function `add_attributes`
- Function `get_attributes`
- Function `update_attribute`
- Function `delete_attribute`
- Class `HealthScoreResponse`:
- Class `UsageAnalyticsResponse`:
- Function `get_health_score`
- Function `get_usage_analytics`
- Function `get_top_facts`
- Function `update_fact_importance`
- Function `pin_fact`

## server/app/api/v1/models.py

- Function `_recent_retired_model_failure`
- Class `ModelInfo`:
- Class `ModelsListResponse`:
- Function `_cloudcode_catalog_for_accounts`
- Function `_has_provider_key`
- Function `_provider_model_probe`
- Function `_provider_model_ids`
- Function `_model_info`
- Function `list_all_models`
- Function `list_available_models`
- Function `list_models_by_provider`
- Function `list_models_by_type`

## server/app/api/v1/notebook_assistant.py

- Function `promote`
- Function `anchors`
- Function `save_anchor`
- Function `_session_id`
- Function `_sse`
- Class `_NotebookStream`: `__init__`, `__call__`
- Function `_service`
- Function `_workspace`
- Function `threads`
- Function `create_thread`
- Function `proposals`
- Function `suggest`
- Function `resolve`
- Function `history`
- Function `reset`
- Function `send`

## server/app/api/v1/notifications.py

- Function `sync_inbox`
- Function `review_reminder`
- Function `get_inbox`
- Function `create_notification`
- Function `mark_read`
- Function `mark_all_read`

## server/app/api/v1/oauth.py

- Class `OAuthCallbackResponse`:
- Function `google_login`
- Function `google_callback`
- Function `list_accounts`

## server/app/api/v1/preferences.py

- Function `read_preferences`
- Function `get_preferences`
- Function `update_preferences`

## server/app/api/v1/providers.py

- Class `AccountDetailResponse`:
- Class `ProviderStatsResponse`:
- Class `CloudCodeAccountResponse`:
- Function `get_provider_statistics`
- Function `list_provider_accounts`
- Function `enable_account`
- Function `disable_account`
- Function `list_cloudcode_accounts`
- Function `get_cloudcode_statistics`
- Function `get_cloudcode_available_models`

## server/app/api/v1/rag.py

- Function `ingest_document`
- Function `query_rag`
- Function `get_rag_status`

## server/app/api/v1/search.py

- Class `ChunkIndex`:
- Class `SearchQueryParams`: `validate_query`, `validate_limit`
- Class `TimelineItemSchema`:
- Class `ChunkDetail`:
- Function `search_index`
- Function `get_timeline`
- Class `GetDetailsRequest`:
- Function `get_details`

## server/app/api/v1/study.py

- Function `_artifact_export_extension`
- Function `_artifact_export_status`
- Function `_raise_provider_http_error`
- Function `_ensure_workspace_access`
- Function `_quiz_response`
- Function `_response_flashcards`
- Function `_deck_response`
- Function `_artifact_response`
- Function `create_transformation_run`
- Function `list_transformation_runs`
- Function `get_transformation_run`
- Function `cancel_transformation_run`
- Function `retry_transformation_run`
- Function `delete_transformation_run`
- Function `list_quizzes`
- Function `create_quiz`
- Function `ai_edit_study_text`
- Function `get_learner_profile`
- Function `list_artifacts`
- Function `list_artifact_summaries`
- Function `generate_artifact`
- Function `create_artifact`
- Function `get_artifact`
- Function `bulk_delete_study_results`
- Function `delete_artifact`
- Function `_delete_artifact_with_visuals`
- Function `generated_files`
- Function `create_document_file`
- Function `download_artifact`
- Function `prepare_artifact_export`
- Function `get_artifact_export_status`
- Function `_generate_and_persist_artifact_visual`
- Function `generate_artifact_visual`
- Function `get_artifact_visual`
- Function `generate_artifact_shot`
- Function `get_artifact_shot`
- Function `update_artifact_progress`
- Function `save_output_to_notebook`
- Function `get_quiz`
- Function `record_quiz_attempt`
- Function `delete_quiz`
- Function `list_flashcards`
- Function `create_flashcards`
- Function `get_flashcards`
- Function `update_flashcard_status`
- Function `reset_flashcards`
- Function `delete_flashcards`

## server/app/api/v1/tools.py

- Class `DocumentCountResponse`:
- Class `DocumentListItem`:
- Class `DocumentListResponse`:
- Class `DocumentStatsResponse`:
- Class `StorageUsageResponse`:
- Class `ChatStatsResponse`:
- Class `MostCitedDocument`:
- Class `MostCitedResponse`:
- Function `require_tool_workspace`
- Function `count_documents`
- Function `list_documents`
- Function `get_document_stats`
- Function `search_documents_by_name`
- Function `get_recent_uploads`
- Function `get_largest_documents`
- Function `get_documents_by_type`
- Function `search_by_date_range`
- Function `get_chat_statistics`
- Function `get_most_cited_documents`
- Function `get_storage_usage`

## server/app/api/v1/voice.py

- Function `_get_model`
- Class `TranscriptionResponse`:
- Function `transcribe_audio`
- Function `voice_status`

## server/app/api/v1/web_research.py

- Class `ResearchConsent`: `bounded_queries`, `explicit_boolean_consent`, `bounded_domains`, `paired_agent`
- Function `capabilities`
- Function `research`
- Function `revoke`

## server/app/api/v1/workspaces.py

- Function `create_workspace`
- Function `list_workspaces`
- Function `get_workspace`
- Function `get_workspace_overview`
- Function `update_workspace`
- Function `delete_workspace`
- Function `leave_workspace`
- Function `add_member`
- Function `remove_member`
- Function `update_member_role`
- Function `list_members`
- Function `create_presigned_upload_url`
- Function `upload_document_to_workspace`
- Function `list_workspace_documents`

## server/app/core/__init__.py


## server/app/core/config.py

- Class `Settings`:

## server/app/core/email.py

- Class `EmailService`: `__init__`, `_create_connection`, `send_email`, `send_otp_email`

## server/app/core/engines/__init__.py


## server/app/core/engines/ocr.py

- Class `DocumentEngine`: `__init__`, `process_document`, `_process_with_docling`, `_extract_pages_from_docling`, `_extract_layout_from_docling`, `_extract_bbox`, `_build_lines_from_text`, `_decode_text_bytes`, `_extract_rtf_text`, `_extract_odt_text`, `_extract_text_like_file`, `_process_text_file`, `_extract_picture_info`, `_detect_document_type`

## server/app/core/engines/paddleocr_engine.py

- Function `should_use_paddleocr`
- Class `PaddleOCREngine`: `__init__`, `_ensure_initialized`, `process_document`, `_predict_scanned_pdf`, `_predict_structure`, `ocr_image`, `_predict_ocr`, `_predict_tesseract`, `_languages_for_hint`, `_looks_vietnamese`, `_detected_language`, `_tesseract_vertical_coverage`, `_merge_ocr_tail`, `_parse_tesseract_tsv`, `_predict_paddleocr`, `process_crops`

## server/app/core/engines/pdf_routing.py

- Function `detect_pdf_content_type`

## server/app/core/engines/surya_engine.py

- Class `SuryaEngine`: `__init__`, `_ensure_initialized`, `process_document`, `_assemble_output`, `_find_lines_in_region`, `_build_layout_pages`, `_calc_avg_confidence`, `_bbox_overlap`, `process_crops`
- Function `should_use_surya`

## server/app/core/jobs.py

- Class `JobStatus`:
- Class `JobStep`:
- Class `Job`: `__init__`, `update`, `to_dict`
- Class `JobStore`: `__init__`, `create_job`, `get_job`, `update_job`, `delete_job`, `cleanup_old_jobs`, `cleanup_all`, `start_cleanup_task`, `stop_cleanup_task`, `_cleanup_loop`

## server/app/core/processors/__init__.py


## server/app/core/processors/vietnamese.py

- Class `VietnameseProcessor`: `__init__`, `has_vietnamese_chars`, `is_vietnamese_text`, `restore_tones_basic`, `normalize_vietnamese`, `tokenize`, `process_vietnamese_text`

## server/app/core/security.py

- Class `TokenPayload`:
- Class `TokenPair`:
- Function `_prepare_password`
- Function `hash_password`
- Function `verify_password`
- Function `create_access_token`
- Function `create_refresh_token`
- Function `verify_access_token`
- Function `verify_refresh_token_hash`
- Function `generate_otp`
- Function `hash_otp`
- Function `verify_otp_hash`
- Function `create_token_pair`

## server/app/db/__init__.py


## server/app/db/execution_models.py

- Class `AIExecutionSpan`:
- Class `AIExecutionInstance`:
- Class `AIExecutionAlert`:
- Class `AIExecutionMaintenance`:

## server/app/db/models.py

- Class `Base`:
- Class `User`:
- Class `UserPreference`:
- Class `RefreshToken`:
- Class `Notification`:
- Class `Workspace`:
- Class `WorkspaceUser`:
- Class `DocumentCategory`:
- Class `Document`:
- Class `DocumentVersion`:
- Class `Chunk`:
- Class `GraphChunkMapping`:
- Class `WorkspaceGraphPublication`:
- Class `MultimodalAsset`:
- Class `MultimodalAssetEmbedding`:
- Class `DocumentIndexCapability`:
- Class `Job`:
- Class `Conversation`:
- Class `Message`:
- Class `Citation`:
- Class `AgentDefinition`:
- Class `AgentConfigRevision`:
- Class `ConversationAgentMembership`:
- Class `AgentSkill`:
- Class `ConversationAgentGroup`:
- Class `AgentMemoryEntry`:
- Class `AgentMemoryAudit`:
- Class `AgentMemoryEmbedding`:
- Class `AgentRun`:
- Class `AgentStep`:
- Class `AgentToolCall`:
- Class `AgentEvidence`:
- Class `AgentDecision`:
- Class `HumanApproval`:
- Class `WorkflowOutbox`:
- Class `LearningConcept`:
- Class `LearnerMastery`:
- Class `LearningObservation`:
- Class `LearningGoal`:
- Class `LearningTask`:
- Class `LearningCalendarEvent`:
- Class `StudyRecommendation`:
- Class `StudyQuizSet`:
- Class `StudyFlashcardDeck`:
- Class `StudyArtifact`:
- Class `AIUsage`:
- Class `UserRole`:
- Class `WorkspaceRole`:
- Class `DocumentStatus`:
- Class `JobType`:
- Class `JobStatus`:
- Class `AnswerPolicy`:
- Class `MessageRole`:
- Class `EmbeddingModel`:
- Class `ChunkEmbedding`:
- Class `EmbeddingProvider`:
- Class `ExtractionTemplate`:
- Class `ExtractionResult`:
- Class `ConversationSummary`:
- Class `Summary`:
- Class `FunctionCallLog`:
- Class `FunctionCallStatus`:
- Class `MemoriEntity`:
- Class `MemoriEntityFact`:
- Class `MemoriPendingFact`:
- Class `MemoriEntityPreference`:
- Class `MemoriEntityAttribute`:
- Class `MemoriKnowledgeGraph`:
- Class `MemoriFactGraphLink`:
- Class `MemoriProcess`:
- Class `MemoriProcessAttribute`:
- Class `MemoriSession`:
- Class `MemoriConversation`:
- Class `MemoriConversationMessage`:
- Class `PatternFeedback`:
- Class `PatternMetricsAggregate`:
- Class `RoutingAdjustmentRecord`:
- Class `MetaPatternUsage`:

## server/app/db/notebook_assistant_models.py

- Class `NotebookAssistantThread`:
- Class `NotebookAssistantTurn`:
- Class `NotebookEditProposal`:
- Class `NotebookPageState`:

## server/app/db/repos/__init__.py


## server/app/db/repos/base.py

- Class `BaseRepository`: `__init__`, `create`, `get`, `get_by`, `get_all`, `update`, `delete`, `count`, `exists`

## server/app/db/session.py

- Function `get_db`

## server/app/db/team_task_models.py

- Class `AgentTeamTask`:
- Class `AgentTeamTaskAttempt`:

## server/app/main.py

- Function `lifespan`
- Function `health_check`

## server/app/middleware/__init__.py


## server/app/middleware/error_handler.py

- Class `APIError`: `__init__`
- Class `NotFoundError`: `__init__`
- Class `ValidationError`: `__init__`
- Class `AuthenticationError`: `__init__`
- Class `AuthorizationError`: `__init__`
- Class `RateLimitError`: `__init__`
- Class `ServiceUnavailableError`: `__init__`
- Function `create_error_response`
- Function `setup_error_handlers`

## server/app/middleware/logging.py

- Function `get_correlation_id`
- Function `safe_request_correlation_id`
- Class `JsonLogFormatter`: `format`
- Class `RequestLoggingMiddleware`: `dispatch`
- Class `CorrelationIDFilter`: `filter`
- Function `setup_logging`

## server/app/middleware/rate_limit.py

- Class `RateLimitConfig`: `get_limit`
- Class `RateLimiter`: `__init__`, `get_redis`, `close`, `_get_key`, `is_allowed`, `get_usage`, `reset`
- Class `RateLimitMiddleware`: `__init__`, `_default_get_identifier`, `dispatch`
- Function `get_rate_limiter`
- Function `check_rate_limit`

## server/app/models/__init__.py


## server/app/models/enums.py

- Class `ProviderName`:
- Class `ProviderConfig`:
- Class `ProviderStatus`:
- Class `EnhancementResult`:
- Class `TestResult`:

## server/app/models/schemas.py

- Class `PreprocessSettings`:
- Class `ExtractSettings`:
- Class `OcrSettings`:
- Class `OCRRequest`:
- Class `BoundingBox`:
- Class `LayoutWord`:
- Class `LayoutLine`:
- Class `LayoutBlock`:
- Class `LayoutPage`:
- Class `Layout`:
- Class `Page`:
- Class `Structured`:
- Class `Timings`:
- Class `Meta`:
- Class `OcrResult`:
- Class `JobResponse`:
- Class `AsyncJobResponse`:
- Class `PdfOptions`:
- Class `ConvertRequest`:
- Class `RagIngestRequest`:
- Class `RagQueryRequest`:
- Class `RagQueryResponse`:
- Class `HealthResponse`:

## server/app/queue/__init__.py


## server/app/queue/celery_app.py

- Function `start_execution_exporter`
- Function `stop_execution_exporter`

## server/app/queue/tasks/__init__.py

- Function `__getattr__`
- Function `__dir__`

## server/app/queue/tasks/agentic.py

- Function `_session_factory`
- Function `resume_agent_run`
- Function `_resume_agent_run`
- Function `resume_independent_wait`
- Function `_resume_independent_wait`
- Function `_fail_exhausted_run`

## server/app/queue/tasks/enrichment.py

- Function `_successful_enrichment_document_state`
- Function `_acquire_enrichment_lock`
- Function `_release_enrichment_lock`
- Function `_get_sync_session`
- Function `_acquire_graph_publish_lock`
- Function `_release_graph_publish_lock`
- Function `_get_worker_event_loop`
- Function `_materialize_image_assets`
- Function `_process_enrichment_impl`
- Function `process_enrichment`
- Function `delete_document_graph`

## server/app/queue/tasks/index.py

- Function `_index_lock_key`
- Function `_document_version_for_update_stmt`
- Function `_make_sync_session`
- Function `process_index`

## server/app/queue/tasks/memori_tasks.py

- Function `_async_database_url`
- Function `_run_with_isolated_session`
- Function `create_rolling_summary_task`
- Function `auto_title_conversation_task`
- Function `queue_memori_fact_enrichment`
- Function `_invalidate_user_memory_caches`
- Function `invalidate_memori_cache_task`
- Function `_invalidate_memori_cache_async`
- Function `enrich_memori_facts_task`
- Function `_enrich_memori_facts_async`
- Function `extract_memori_facts_task`
- Function `_extract_memori_async`
- Function `_determine_preference_category`
- Function `_determine_attribute_category`

## server/app/queue/tasks/normalize.py

- Function `_detect_language`
- Function `_page_idx`
- Function `_page_idx_from`
- Function `_block_type`
- Function `_block_content`
- Function `_normalize_bbox`
- Function `_base_block`
- Function `_split_markdown_sections`
- Function `_remove_represented_content`
- Function `_reconcile_page_blocks`
- Function `_blocks_from_pages`
- Function `_append_structured_assets`
- Function `_add_section_paths`
- Function `_stable_block_id`
- Function `_render_markdown`
- Function `normalize_parser_output`
- Function `ensure_standalone_image_asset`
- Function `quality_check`

## server/app/queue/tasks/ocr.py

- Class `NonRetryableOCRTaskError`:
- Function `_ocr_lock_key`
- Function `_resolve_parse_method`
- Function `_safe_enhanced_text`
- Function `_get_sync_session`
- Function `_load_pdf_page_images`
- Function `_load_pdf_page_image_map`
- Function `_pdf_embedded_image_regions`
- Function `_bbox_measurements`
- Function `_bbox_iou`
- Function `_merge_pdf_image_regions`
- Function `_picture_image`
- Function `_persist_scanned_pdf_page_assets`
- Function `_decode_text_bytes`
- Function `_extract_rtf_text`
- Function `_extract_html_text`
- Function `_extract_odt_text`
- Function `_extract_direct_text`
- Function `_parse_csv_document`
- Function `_extract_office_media_ocr`
- Function `_extract_image_text_tesseract`
- Function `_get_whisper_model`
- Function `_format_media_time`
- Function `_normalize_asr_text`
- Function `_is_probably_asr_hallucination`
- Function `_clean_asr_transcript`
- Function `_format_groq_transcript`
- Function `_prepare_media_for_transcription`
- Function `_extract_video_subtitles`
- Function `_extract_video_frame_text`
- Function `_transcribe_media_file_with_groq`
- Function `_transcribe_media_file`
- Function `_extract_mixed_pdf_page_ocr`
- Function `process_ocr`
- Function `_process_ocr_impl`

## server/app/queue/tasks/study.py

- Function `_task_session_factory`
- Function `process_study_transformation`
- Function `_process_study_transformation`
- Function `_export_lock_key`
- Function `render_study_artifact_export`
- Function `_render_study_artifact_export`

## server/app/schemas/__init__.py


## server/app/schemas/admin.py

- Class `AdminUserResponse`:
- Class `AdminUserListResponse`:
- Class `AdminCreateUserRequest`: `normalize_role`
- Class `AdminUpdateUserRequest`:
- Class `AdminUpdateRoleRequest`: `normalize_role`
- Class `AdminResetPasswordRequest`:
- Class `AdminWorkspaceResponse`:
- Class `AdminWorkspaceListResponse`:
- Class `AdminCreateWorkspaceRequest`: `normalize_name`
- Class `AdminUpdateWorkspaceRequest`: `normalize_name`
- Class `AdminUpdateWorkspaceMembershipRequest`: `normalize_role`
- Class `AdminTransferWorkspaceOwnerRequest`:

## server/app/schemas/agentic.py

- Class `AgentRunResponse`:
- Class `AgentRunControlResponse`:
- Class `AgentStepResponse`:
- Class `AgentEventResponse`:
- Class `AgentEventListResponse`:
- Class `AgentDecisionResponse`:
- Class `HumanApprovalResponse`:
- Class `ResolveApprovalRequest`:
- Class `StudyRecommendationResponse`:

## server/app/schemas/agents.py

- Class `StrictAgentModel`:
- Class `AgentConfig`: `registered_tools_only`
- Class `AgentAppearance`: `raster_avatar`
- Class `AgentWrite`:
- Class `AgentCreate`:
- Class `AgentUpdate`:
- Class `AgentClone`:
- Class `AgentChatStart`:
- Class `AgentResponse`:
- Class `AgentListResponse`:
- Class `AgentRevisionResponse`:
- Class `AgentRevisionListResponse`:
- Class `AgentMemberCreate`:
- Class `AgentMemberUpdate`:
- Class `AgentMemberResponse`:
- Class `AgentMemberListResponse`:
- Class `GroupWhiteboardEntry`: `validate_source`
- Class `AgentMemoryCreate`:
- Class `AgentMemoryResolve`:
- Class `AgentMemoryUpdate`:
- Class `AgentMemoryRestore`:
- Class `AgentMemoryUndoMerge`:
- Class `AgentMemoryMergeSource`:
- Class `AgentMemoryMerge`: `distinct_sources`
- Class `GroupWhiteboardPin`: `validate_source`
- Class `AgentGroupConfig`: `valid_group`
- Class `AgentGroupUpdate`:
- Class `AgentGroupCreate`: `distinct_members`
- Class `SkillCreate`: `markdown_package`
- Class `SkillUpdate`:

## server/app/schemas/analytics.py

- Class `UsagePeriod`:
- Class `UsageTotals`:
- Class `UsageSummaryResponse`:
- Class `ProviderUsage`:
- Class `ModelUsage`:
- Class `DailyUsage`:
- Class `UsageByProviderResponse`:
- Class `UsageByModelResponse`:
- Class `DailyUsageResponse`:
- Class `DocumentStats`:
- Class `JobStats`:
- Class `ConversationStats`:
- Class `MessageStats`:
- Class `Usage24h`:
- Class `DashboardStatsResponse`:
- Class `ActivityItem`:
- Class `RecentActivityResponse`:
- Class `CostBreakdownResponse`:

## server/app/schemas/auth.py

- Class `EmailRequest`: `canonical_email`
- Class `RegisterRequest`:
- Class `LoginRequest`:
- Class `RefreshRequest`:
- Class `OTPRequestRequest`:
- Class `OTPVerifyRequest`:
- Class `ForgotPasswordRequest`:
- Class `ChangePasswordRequest`:
- Class `UserResponse`:
- Class `RecentAccountActivityItem`:
- Class `RecentAccountActivityResponse`:
- Class `AuthTokenResponse`:
- Class `OAuthExchangeRequest`:
- Class `RegisterResponse`:
- Class `OTPResponse`:
- Class `OTPVerifyResponse`:

## server/app/schemas/chat.py

- Function `_validate_agent_dispatch`
- Function `_validate_chat_image`
- Class `ConversationCreate`:
- Class `ConversationUpdate`:
- Class `ConversationResponse`:
- Class `ConversationNoteUpdate`:
- Class `ConversationBulkDeleteRequest`:
- Class `BulkDeleteResponse`:
- Class `ConversationListResponse`:
- Class `CitationResponse`:
- Class `MessageCreate`: `validate_request`
- Class `MessageResponse`: `project_public_run`
- Class `MessageListResponse`:
- Class `SendMessageResponse`:
- Class `ChatStreamRequest`: `validate_request`
- Class `ConversationStatsResponse`:

## server/app/schemas/common.py

- Class `ErrorResponse`:
- Class `SuccessResponse`:

## server/app/schemas/document.py

- Class `UploadFromUrlRequest`:
- Class `DocumentTitleUpdate`: `validate_title`
- Class `PresignedUploadRequest`:
- Class `DocumentFilters`:
- Class `PresignedUploadResponse`:
- Class `IndexCapabilityResponse`:
- Class `DocumentVersionResponse`:
- Class `ChunkResponse`:
- Class `DocumentResponse`:
- Class `DocumentDetailResponse`:
- Class `DocumentListResponse`:

## server/app/schemas/document_files.py

- Class `DocumentExportRequest`: `scope_pair`

## server/app/schemas/internal_research.py

- Class `ResearchSection`:
- Class `ResearchCreate`:
- Class `ResearchAction`:
- Class `ResearchExport`:

## server/app/schemas/job.py

- Class `JobResponse`:
- Class `JobListResponse`:
- Class `JobCancelRequest`:

## server/app/schemas/learning_journey.py

- Class `Objective`:
- Class `Module`:
- Class `DeclaredProfile`:
- Class `JourneyOutline`: `dependencies`
- Class `JourneyAction`:
- Class `JourneyAttempt`:

## server/app/schemas/learning_planner.py

- Class `GoalWrite`: `aware_target`
- Class `GoalCreate`:
- Class `GoalUpdate`: `aware_revision`
- Class `TaskWrite`: `link_pair`
- Class `TaskCreate`:
- Class `TaskUpdate`:
- Class `EventWrite`: `valid_reminders`, `validate_timing`
- Class `EventCreate`:
- Class `EventUpdate`:

## server/app/schemas/notebook_assistant.py

- Function `validate_page_key`
- Class `NotebookAssistantSend`: `validate_image`, `distinct_documents`, `nonempty_question`, `clean_model`
- Class `NotebookAssistantMessage`:
- Class `NotebookAssistantHistory`:
- Class `NotebookThreadCreate`:
- Class `NotebookProposalCreate`: `anchor_order`
- Class `NotebookProposalResolve`:
- Class `NotebookPromote`:
- Class `NotebookAnchorWrite`:

## server/app/schemas/notifications.py

- Class `NotificationCreateRequest`:
- Class `NotificationResponse`:
- Class `NotificationListResponse`:

## server/app/schemas/preferences.py

- Class `DisplayPreferences`:
- Class `ReminderPreferences`: `valid_zone`
- Class `PersonalPreferences`:
- Class `PreferenceUpdate`:
- Class `PreferenceResponse`:

## server/app/schemas/run_contract.py

- Class `PublicRunContract`:
- Function `public_error_code`
- Function `make_run_contract`
- Function `message_run_contract`
- Function `stored_run_contract`

## server/app/schemas/study.py

- Class `QuizQuestion`:
- Class `FlashcardItem`:
- Class `StudySourceChunk`:
- Class `CreateQuizRequest`:
- Class `CreateFlashcardDeckRequest`:
- Class `StudyAIEditRequest`:
- Class `StudyAIEditResponse`:
- Class `CreateStudyArtifactRequest`:
- Class `GenerateStudyArtifactRequest`:
- Class `CreateStudyTransformationRunRequest`:
- Class `StudyTransformationRunResponse`:
- Class `StudyTransformationRunListResponse`:
- Class `SaveStudyOutputToNotebookRequest`:
- Class `SaveStudyOutputToNotebookResponse`:
- Class `QuizAttemptRequest`: `validate_score`
- Class `StudyArtifactProgressRequest`:
- Class `GenerateStudyArtifactVisualRequest`:
- Class `StudyArtifactVisualResponse`:
- Class `FlashcardStatusRequest`:
- Class `StudyQuizSetResponse`:
- Class `StudyQuizListResponse`:
- Class `StudyFlashcardDeckResponse`:
- Class `StudyFlashcardListResponse`:
- Class `StudyArtifactResponse`:
- Class `StudyArtifactExportStatusResponse`:
- Class `StudyArtifactListResponse`:
- Class `StudyArtifactSummary`:
- Class `StudyArtifactSummaryListResponse`:
- Class `StudyResultBulkDeleteItem`:
- Class `StudyResultBulkDeleteRequest`:
- Class `StudyResultBulkDeleteResponse`:

## server/app/schemas/workspace.py

- Class `CreateWorkspaceRequest`: `normalize_name`
- Class `UpdateWorkspaceRequest`: `normalize_name`
- Class `AddMemberRequest`: `normalize_email`
- Class `UpdateMemberRoleRequest`:
- Class `MemberResponse`:
- Class `WorkspaceResponse`:
- Class `WorkspaceDetailResponse`:
- Class `WorkspaceListResponse`:
- Class `WorkspaceOverviewResponse`:

## server/app/services/__init__.py

- Function `__getattr__`
- Function `__dir__`

## server/app/services/agentic/__init__.py


## server/app/services/agentic/action_journal.py

- Function `fingerprint`
- Function `begin`
- Function `finish`
- Function `uncertain_actions`

## server/app/services/agentic/actor_approval.py

- Function `action_hash`
- Function `prepare`
- Function `validate_sources`
- Function `public_action`
- Function `resume_action`

## server/app/services/agentic/actor_execution.py

- Class `ActorDeliveryError`:
- Class `ActorCapacityError`:
- Class `StrictAction`:
- Class `ToolAction`:
- Class `RequestApprovalAction`:
- Class `PeerAction`:
- Class `TeamAssignment`:
- Class `TeamAction`:
- Class `TeamMessageAction`:
- Class `QueuedAssignment`:
- Class `CreateTasksAction`:
- Class `WaitTasksAction`:
- Class `ReadSkillAction`:
- Class `FinishAction`:
- Function `journal_operation`
- Function `parse_action`
- Function `action_repair_instruction`
- Function `compact_action_schema`
- Class `AgentActor`: `__init__`, `checkpoint`, `public_metrics`, `load_history`, `evidence_view`, `messages`, `bound_skills`, `read_skill`, `generate`, `use_tool`, `repair_sources`, `run`
- Class `IndependentAgentExecution`: `__init__`, `sequence`, `sequence`, `peer_calls`, `peer_calls`, `repair_calls`, `repair_calls`, `mailbox`, `send_team_message`, `assign_tasks`, `publication_reserve`, `can_delegate`, `activity`, `documents`, `provenance`, `message`, `task_update`, `add_evidence`, `deliver`, `initial_actor`, `drive`, `prepare_budget_handoff`, `context_usage`, `stream`

## server/app/services/agentic/actor_recovery.py

- Function `checkpoint`
- Function `suspend`
- Function `resume_tasks`

## server/app/services/agentic/actor_wait.py

- Function `now`
- Function `digest`
- Class `ActorReplyRequest`: `text`
- Class `ActorApprovalRequest`:
- Function `capture`
- Function `current`
- Function `public_wait`
- Function `arm`
- Function `owned_root`
- Function `inspect_wait`
- Function `safe_reply`
- Function `submit_reply`
- Function `submit_decision`
- Function `_submit_response`
- Function `dispatch_reply`
- Function `claim`
- Function `restore`
- Function `mark_answered`
- Function `close_wait`
- Function `_sync_question`
- Function `retire_superseded_wait`
- Function `reconcile_waits`

## server/app/services/agentic/adapters/__init__.py


## server/app/services/agentic/adapters/actor_files.py

- Function `register_actor_file_tools`
- Function `list_actor_files`

## server/app/services/agentic/adapters/actor_image_generation.py

- Function `image_receipt`
- Function `image_query`
- Function `raster_url`
- Function `register_actor_image_tool`

## server/app/services/agentic/adapters/actor_memory.py

- Function `register_actor_memory_tools`

## server/app/services/agentic/adapters/actor_study.py

- Function `prepared_acknowledgement`
- Function `register_actor_study_tool`
- Function `stage_study_jobs`

## server/app/services/agentic/adapters/actor_vision.py

- Function `attachment_hash`
- Function `is_attachment_evidence`
- Function `validate_attachment_evidence`
- Function `register_actor_vision_tool`

## server/app/services/agentic/adapters/actor_workspace.py

- Function `digest_state`
- Function `remember_reads`
- Function `source_query`
- Function `source_receipt`
- Function `chunk_receipt`
- Function `file_receipt`
- Function `file_query`
- Function `file_metadata`
- Function `validate_workspace_reads`
- Function `register_actor_workspace_tools`

## server/app/services/agentic/adapters/learner_tools.py

- Function `register_learner_tools`

## server/app/services/agentic/adapters/personal_memori.py

- Function `fact_digest`
- Function `scoped_facts`
- Function `validate_personal_memori_reads`
- Function `register_personal_memori_tool`

## server/app/services/agentic/adapters/retrieval_tools.py

- Function `structured_source_prefix`
- Function `_uuid`
- Function `_milliseconds`
- Function `_first_value`
- Function `_section_label`
- Function `_columns`
- Function `_source_type`
- Function `_calibrated_retrieval_score`
- Function `_result_to_evidence`
- Function `register_retrieval_tools`

## server/app/services/agentic/adapters/web_research.py

- Function `register_web_research_tool`

## server/app/services/agentic/agent_registry.py

- Class `AgentCapability`:
- Class `AgentCapabilityRegistry`: `__init__`, `register`, `get`, `list`
- Function `build_product_agent_registry`

## server/app/services/agentic/approval_policy.py

- Function `_evidence`
- Function `_payload_hash`
- Function `bind_study_approval`
- Function `verify_study_approval`
- Function `public_approval`

## server/app/services/agentic/avatar.py

- Function `normalize_avatar`

## server/app/services/agentic/budget.py

- Function `estimate_generation_cost`
- Class `BudgetExceeded`: `__init__`
- Class `BudgetUsage`:
- Class `BudgetTracker`: `__init__`, `check_deadline`, `remaining_seconds`, `consume_step`, `consume_replan`, `consume_tool_call`, `consume_tokens`, `reconcile_generation_tokens`, `remaining_output_tokens`, `consume_cost`, `ensure_cost_capacity`

## server/app/services/agentic/chat_context.py

- Function `blocked_history`
- Function `before_message`
- Function `history_anchor`
- Function `public_chat_context`
- Function `public_work_context`
- Function `team_reply_context`

## server/app/services/agentic/citation_markers.py

- Function `_protect_inline`
- Function `_prose_markers`
- Function `_rewrite`
- Function `_expanded_marker_indices`
- Function `citation_indices`
- Function `leading_citation_end`
- Function `remap_citation_markers`
- Function `strip_citation_markers`

## server/app/services/agentic/contracts.py

- Class `ExecutionMode`:
- Class `WorkflowVariant`:
- Class `VerificationStatus`:
- Class `VerificationAction`:
- Class `ClaimKind`:
- Class `LearningActionType`:
- Class `EvidenceLocator`:
- Class `Evidence`:
- Class `EvidenceBundle`:
- Class `LearningSignal`:
- Class `LearnerConceptState`:
- Class `LearnerGoalState`:
- Class `LearnerChatRequest`:
- Class `LearnerRecentActivity`:
- Class `LearnerContext`:
- Class `LearnerQuizTrend`:
- Class `LearnerSuggestedStep`:
- Class `LearnerProfile`:
- Class `LearningActionCandidate`:
- Class `LearningDecision`:
- Class `Claim`:
- Class `ClaimVerification`:
- Class `VerificationResult`: `validate_action_payload`
- Class `AgentAction`:
- Class `ToolResult`:
- Class `AgentStepPlan`:
- Class `TypedExecutionPlan`:
- Class `RunBudget`:
- Class `AgentExecutionSnapshot`: `public_identity`
- Class `GroupExecutionSnapshot`:
- Class `WorkspaceReadReceipt`:
- Class `ExecutionContext`: `validate_source_constraint`
- Class `RunProvenance`:
- Class `AgentEventEnvelope`:
- Class `BudgetContinuation`:
- Class `WorkflowResult`:

## server/app/services/agentic/definitions.py

- Function `model_catalog`
- Function `catalog`
- Function `snapshot`
- Function `agent_payload`
- Function `member_payload`
- Class `AgentDefinitionRepository`: `__init__`, `access`, `agent`, `dispatch_snapshot`, `conversation`, `check_revision`, `append_revision`, `validate_configuration`, `list`, `start_chat`, `chat_history`, `create`, `save`, `clone`, `remove`, `revisions`, `members`, `add_member`, `save_member`

## server/app/services/agentic/dispatch.py

- Function `ensure_dispatch_valid`
- Function `validate_memory_reads`

## server/app/services/agentic/finalizer.py

- Class `FinalizedAgentResponse`:
- Class `AgenticResultFinalizer`: `__init__`, `_source_only_claim_contract_ok`, `_canonical_publication`, `_event_summaries`, `finalize`

## server/app/services/agentic/group_context.py

- Function `assemble_group_context`

## server/app/services/agentic/group_execution.py

- Class `Delegation`:
- Class `CoordinatorChoice`:
- Class `PeerReply`:
- Class `FinalReview`:
- Function `parse_json`
- Class `GroupExecution`: `__init__`, `_payload`, `_call`, `_message`, `_structured_call`, `_target`, `_documents`, `_retrieve`, `_reader`, `_read_step`, `_research`, `stream`

## server/app/services/agentic/group_whiteboard.py

- Function `public_answer`
- Function `source_answer`
- Function `make_entry`
- Function `validate_entries`

## server/app/services/agentic/groups.py

- Function `validate_documents`
- Class `AgentGroupRepository`: `validate_member_instructions`, `directory`, `create_group`, `group`, `read`, `save_group`, `pin_answer`, `unpin_answer`, `_members`, `execution_snapshot`

## server/app/services/agentic/lifecycle.py

- Function `check_run_active`
- Function `stop_independent_run`

## server/app/services/agentic/memory_context.py

- Function `select_memory_context`
- Function `preview_memory_context`
- Function `recall_actor_memory`

## server/app/services/agentic/memory_index.py

- Function `entities`
- Function `valid_vector`
- Function `recall_candidates`

## server/app/services/agentic/memory_lineage.py

- Function `memory_source_valid`

## server/app/services/agentic/memory_proposals.py

- Function `durable_memory_request`
- Function `stage_memory_proposal`

## server/app/services/agentic/memory_repository.py

- Function `payload`
- Class `AgentMemoryRepository`: `__init__`, `access`, `query`, `list`, `_lock`, `_audit`, `_remember_current`, `_invalidate`, `_erase_superseded`, `create`, `resolve`, `update`, `history`, `restore`, `merge`, `undo_merge`

## server/app/services/agentic/outbox_dispatcher.py

- Class `WorkflowOutboxDispatcher`: `dispatch_once`

## server/app/services/agentic/persistence.py

- Class `StateConflict`:
- Class `LeaseConflict`:
- Function `_now`
- Function `_terminal_team_tasks`
- Class `AgentRunRepository`: `__init__`, `_locked_run`, `_event_by_idempotency_key`, `_new_event`, `create_run`, `start_step`, `merge_checkpoint`, `claim_recovery_run`, `resume_run`, `heartbeat_recovery_lease`, `release_recovery_lease`, `fail_queued_recovery`, `latest_step`, `complete_step`, `record_tool_call`, `persist_evidence`, `record_verification`, `record_learning_decision`, `record_replan`, `record_approval_resolution`, `complete_run`, `_close_team_execution`, `_close_running_steps`, `fail_run`, `reconcile_stale_runs`, `terminal_event`, `cancel_run`, `checkpoint`, `acquire_step_lease`, `heartbeat_step_lease`

## server/app/services/agentic/plan_validator.py

- Class `PlanValidationError`:
- Class `ValidatedPlan`:
- Class `DagScheduler`: `__init__`, `claim_ready`, `complete`, `completed`
- Class `PlanValidator`: `__init__`, `validate`, `_topological_levels`

## server/app/services/agentic/prompts.py


## server/app/services/agentic/request_router.py

- Class `RouteDecision`:
- Class `ComplexityRouter`: `route`

## server/app/services/agentic/response_preferences.py

- Function `response_preferences_prompt`

## server/app/services/agentic/skill_repository.py

- Function `summary`
- Class `SkillRepository`: `list_skills`, `get_skill`, `write_skill`, `remove_skill`

## server/app/services/agentic/skills.py

- Class `UniqueKeysLoader`: `construct_mapping`
- Function `parse_skill`
- Function `validate_skill_ids`
- Function `resolve_skills`
- Function `skill_instructions`
- Function `skill_manifest`
- Function `check_skill_snapshot`

## server/app/services/agentic/team_budget.py

- Class `TeamCapacityError`:
- Function `reserve_team_budget`
- Function `settle_team_budget`

## server/app/services/agentic/team_collaboration.py

- Function `repeated_public_reply`

## server/app/services/agentic/team_reuse.py

- Class `TeamReuseError`: `__init__`
- Class `ReusableWork`:
- Function `_uuid`
- Function `_scope`
- Function `_message_hashes`
- Function `_assert_root`
- Function `_assert_exchange`
- Function `_cited_refs`
- Function `_public_root`
- Function `_exchange`
- Function `_hydrate`
- Function `load_reusable_public_work`
- Function `seed_prior_team_work`
- Function `validate_actor_reused_evidence`
- Function `validate_reused_evidence`

## server/app/services/agentic/team_scheduler.py

- Class `TeamTask`:
- Class `TeamScheduler`: `__init__`, `descriptor`, `snapshot`, `pending`, `enqueue`, `wake`, `notify_task`, `start_ready`, `restore_context`, `extend_input`, `publication_reserve`, `extend_lease_input`, `execute`, `drive`, `next_results`, `close`, `pause_remaining`

## server/app/services/agentic/team_task_store.py

- Class `TeamTaskConflict`: `__init__`
- Function `now`
- Function `reason_code`
- Function `enabled`
- Function `result_status`
- Class `TeamTaskRepository`: `__init__`, `scope`, `task`, `attempt`, `declare`, `claim`, `fence`, `activity`, `record_result`, `control`, `_finish`, `record_failure`, `close_root`
- Function `validate_task_lease`
- Function `task_snapshot`

## server/app/services/agentic/token_usage.py

- Function `_encoding`
- Function `estimate_tokens`
- Function `generation_usage`
- Function `prepare_generation_usage`

## server/app/services/agentic/tool_registry.py

- Class `ToolDefinition`: `versioned_name`
- Class `ToolRegistry`: `__init__`, `register`, `definition`, `has_tool`, `idempotency_key`, `execute`, `_execute`

## server/app/services/agentic/workflow_engine.py

- Function `select_cited_evidence`
- Class `AgenticWorkflowExecution`: `__init__`, `_turn_executor`, `_canonicalize_evidence`, `_remap_learning_decision`, `_analyze_attached_image`, `_contextual_question`, `_hash`, `_terminalize_run`, `_draft_system_prompt`, `_provenance`, `_evidence_fingerprint`, `_evidence_context`, `_retrieved_visual_parts`, `_draft`, `_citation_indices`, `_deduplicate_adjacent_citation_markers`, `_substantive_segments`, `_normalized_tokens`, `_retain_primary_learning_evidence`, `_citation_contract_ok`, `_claim_citation_contract_ok`, `_clean_partial_item`, `_repair_verified_citations`, `_build_verified_partial_answer`, `_build_verified_table_partial`, `_verified_partial_contract_ok`, `_verified_answer_candidate`, `_verification_unavailable`, `_revision_preserves_structure`, `_answer_structure_complete`, `_normalize_request_text`, `_request_shape_requirements`, `_answer_matches_question_shape`, `_answer_satisfies_request_shape`, `_mixed_verification_needs_revision`, `_refusal`, `_start`, `_complete_step`, `stream`

## server/app/services/agents/__init__.py


## server/app/services/agents/coordinator_agent.py

- Class `CoordinatorAgent`: `_goal_strategy`, `create_plan`, `create_typed_plan`, `replan_for_retrieval`, `replan_for_revision`

## server/app/services/agents/critic_agent.py

- Class `CriticVerificationAgent`: `__init__`, `_bounded_refusal`, `_confidence`, `_as_list`, `_extract_json`, `_evidence_text`, `_infer_claim_type`, `draft_claims`, `_parse_result`, `_verification_content`, `verify`, `_decision_issues`

## server/app/services/agents/evidence_agent.py

- Class `MultimodalEvidenceAgent`: `__init__`, `_wants_source_table`, `_wants_visual_source`, `_focused_retrieval_query`, `_channels`, `_select_tool`, `_merge`, `collect`

## server/app/services/agents/learning_decision_agent.py

- Class `LearningDecisionAgent`: `__init__`, `decide`, `_profile_evidence`

## server/app/services/analytics/__init__.py


## server/app/services/analytics/analytics_service.py

- Class `AnalyticsService`: `__init__`, `get_usage_summary`, `get_usage_by_provider`, `get_usage_by_model`, `get_daily_usage`, `get_dashboard_stats`, `get_recent_activity`, `calculate_estimated_cost`

## server/app/services/analytics/job_service.py

- Class `JobServiceError`:
- Class `JobNotFoundError`:
- Class `JobService`: `__init__`, `create`, `get`, `list`, `update_status`, `cancel`, `update_status_sync`, `get_sync`, `enqueue`, `get_queued_jobs`

## server/app/services/analytics/learning_pipeline_service.py

- Class `AdjustmentStatus`:
- Class `RoutingAdjustment`: `to_dict`
- Class `PatternAnalysis`: `to_dict`
- Class `LearningPipeline`: `__init__`, `run_learning_cycle`, `_get_patterns_with_feedback`, `_analyze_pattern`, `_generate_adjustment`, `start_ab_test`, `is_in_test_group`, `evaluate_ab_test`, `promote_adjustment`, `reject_adjustment`, `get_pattern_priority`, `get_active_tests`, `get_adjustment`

## server/app/services/analytics/metrics_collector_service.py

- Class `MetricType`:
- Class `ExecutionMetric`:
- Class `PatternMetrics`: `to_dict`
- Class `AnomalyResult`:
- Class `MetricsCollector`: `__init__`, `record_execution`, `get_metrics`, `detect_anomaly`, `get_all_patterns`, `get_trend`, `_percentile`

## server/app/services/analytics/workspace_service.py

- Class `WorkspaceServiceError`:
- Class `WorkspaceNotFoundError`:
- Class `PermissionDeniedError`:
- Class `MemberExistsError`:
- Class `MemberNotFoundError`:
- Class `WorkspaceService`: `__init__`, `create`, `get`, `list_for_user`, `get_overview`, `update`, `delete`, `add_member`, `remove_member`, `leave`, `update_member_role`, `get_members`, `_lock_for_mutation`, `_get_membership`, `_check_permission`, `check_permission`

## server/app/services/auth/__init__.py


## server/app/services/auth/account_activity_service.py

- Class `AccountActivityService`: `__init__`, `list_recent`

## server/app/services/auth/admin_avatar_service.py

- Class `AvatarValidationError`:
- Class `AdminAvatarService`: `__init__`, `object_key`, `detect_media_type`, `validate`, `upload`, `download`, `delete`

## server/app/services/auth/admin_workspace_service.py

- Class `AdminWorkspaceError`:
- Class `AdminWorkspaceNotFoundError`:
- Class `AdminWorkspaceConflictError`:
- Class `AdminWorkspaceService`: `__init__`, `list_for_user`, `create_for_user`, `rename`, `delete`, `update_membership`, `remove_membership`, `transfer_owner`, `_get_user`, `_get_workspace`, `_get_membership`

## server/app/services/auth/api_key_service.py

- Class `AccountStatus`:
- Class `ModelQuota`: `update_usage`, `is_low`
- Class `KeyStatus`: `is_available`, `overall_quota_percentage`, `mark_error`, `mark_success`
- Class `APIKeyManager`: `__init__`, `_load_keys`, `_parse_keys`, `_get_user_keys_for_request`, `get_key`, `get_best_key`, `mark_success`, `mark_error`, `get_stats`, `get_account_details`
- Function `get_key_manager`

## server/app/services/auth/auth_service.py

- Class `AuthServiceError`:
- Class `UserExistsError`:
- Class `InvalidCredentialsError`:
- Class `InvalidTokenError`:
- Class `OTPRequiredError`:
- Class `OTPCooldownError`:
- Class `OTPMaxAttemptsError`:
- Class `AuthService`: `__init__`, `register`, `login`, `login_with_google`, `refresh`, `logout`, `_normalize_email`, `_otp_key`, `_otp_attempts_key`, `_otp_cooldown_key`, `_otp_email_cooldown_key`, `_otp_verified_key`, `request_otp`, `_request_otp_locked`, `verify_otp_details`, `_evaluate_otp`, `verify_otp`, `_consume_verified_otp_or_verify`, `forgot_password`, `change_password`, `_revoke_all_tokens`, `get_user_by_id`, `get_user_by_email`

## server/app/services/auth/credential_crypto.py

- Class `CredentialDecryptionError`:
- Function `_installation_key_material`
- Function `_key`
- Function `_key_id`
- Function `_keyring`
- Function `_active_key_material`
- Function `_decode_payload`
- Function `_decrypt_with_material`
- Function `encrypt_secret`
- Function `decrypt_secret`
- Function `needs_rotation`

## server/app/services/auth/oauth_callback_server.py

- Class `OAuthCallbackServer`: `__init__`, `start`, `_serve`, `_handle_connection`, `_success_html`, `_error_html`, `wait_for_code`, `stop`
- Function `start_oauth_flow`
- Function `wait_for_oauth_code`
- Function `cancel_oauth_flow`
- Function `get_oauth_redirect_uri`

## server/app/services/auth/user_api_key_store.py

- Function `_interprocess_store_lock`
- Function `_encrypt_value`
- Function `_decrypt_value`
- Function `_load`
- Function `_save`
- Function `_refresh`
- Function `split_configured_keys`
- Function `_merge_new_keys_first`
- Function `_migrate_plaintext_keys`
- Function `list_user_api_key_metadata`
- Function `save_user_api_key`
- Function `delete_user_api_key`
- Function `set_user_api_key_validity`
- Function `get_user_provider_credentials`
- Function `get_user_api_key`

## server/app/services/conversation/__init__.py

- Function `__getattr__`
- Function `__dir__`

## server/app/services/conversation/action_policy.py

- Function `tool_policy_error`

## server/app/services/conversation/answer_assistance.py

- Class `Assistance`:
- Class `Review`:
- Function `parse`
- Function `checked_assistance`
- Function `add_assistance`

## server/app/services/conversation/chat_pipeline.py

- Function `resolve_runtime_model`
- Function `has_memory_signal`
- Class `StreamEventType`:
- Class `StreamEvent`: `to_sse`
- Class `ProgressData`:
- Class `TokenData`:
- Class `MetadataData`:
- Class `ChatPipeline`: `__init__`, `cancel`, `_commit_or_flush`, `_load_shared_context`, `_has_memory_signal`, `_should_run_tools`, `_bounded_provider_stream`, `_turn_executor`, `_emit_saved_and_schedule_summary`, `_build_dedup_cache_query`, `_collect_output_safety_warnings`, `_sanitize_output_content`, `_with_output_safety`, `_normalize_citation_scores`, `_citation_query_overlap`, `_rerank_candidate_limit`, `_diversify_rerank_candidates`, `_requires_native_retrieval_order`, `_select_native_diverse_citations`, `_requires_adjacent_chunk_context`, `_structured_overview_citations`, `_preserve_adjacent_chunk_context`, `_expand_adjacent_chunk_citations`, `_merge_retrieval_citations`, `_relevant_citations`, `_format_stream_citations`, `_cited_sources`, `_scope_absence_claims`, `_rag_followup_prompt`, `_build_contextual_retrieval_query`, `_filter_persistable_citations`, `_normalize_metadata_value`, `_current_user_uuid`, `_new_message`, `_is_blocked_history_message`, `_short_hash`, `_hash_list`, `_build_request_metadata`, `_metadata_event`, `stream_response`, `_stream_agentic_response`, `_stream_with_context`, `_retrieve_hybrid_chunks`, `_run_mandatory_rag_orchestration`

- Native source selection preserves artifact modality/identity and reserves requested image/table evidence within top-k before generation; source ACL and relevance filters remain unchanged.

## server/app/services/conversation/context_ranking.py

- Function `terms`
- Function `lexical_relevance`
- Class `ContextItem`:
- Function `ranked`
- Function `local_semantic_scores`
- Function `pack`

## server/app/services/conversation/context_service.py

- Class `ContextScope`: `__post_init__`
- Class `ContextBundle`: `text`, `history`, `receipt`
- Function `message_digest`
- Function `is_continuation_request`
- Function `select_context_items`
- Class `ContextService`: `__init__`, `access`, `build`, `verified_summaries`, `validate`
- Function `validate_context_receipt`

## server/app/services/conversation/conversation_service.py

- Class `ConversationService`: `__init__`, `_ensure_valid_session`, `create_conversation`, `list_conversations`, `count_conversations`, `get_conversation`, `update_conversation`, `delete_conversation`, `delete_conversations`, `get_messages`, `add_user_message`, `add_assistant_message`, `track_usage`, `auto_title_conversation`, `get_conversation_stats`

## server/app/services/conversation/dedup_cache.py

- Class `DedupCache`: `__init__`, `_hash_query`, `_make_key`, `get`, `set`, `check_and_set_processing`, `clear_processing`

## server/app/services/conversation/document_answer_repair.py

- Function `repair_document_answer`

## server/app/services/conversation/evidence_access.py

- Function `validate_document_evidence`

## server/app/services/conversation/evidence_policy.py

- Function `unaudited_absence`
- Function `normalized_query`
- Function `supported_markdown`
- Function `requested_source_identifiers`
- Function `matches_source_identifier`
- Class `SourceIntent`:
- Function `source_intent`
- Class `EvidenceDecision`:
- Class `PublishedAnswer`:
- Function `limitation`
- Function `publish_answer`
- Function `compose_literal_references`
- Function `source_references`
- Function `citations_to_evidence`
- Function `repair_queries`
- Function `failed_retrieval`

## server/app/services/conversation/evidence_review.py

- Function `citation_repair_hints`
- Function `_aligned_citation_draft`
- Function `_verified_citation_draft`
- Function `_source_quote_draft`
- Function `review_answer`

## server/app/services/conversation/execution_exporter.py

- Function `safe_event`
- Class `PostgresWriter`: `__init__`, `__call__`, `close`
- Class `ExecutionExporter`: `__init__`, `start`, `offer`, `health`, `_run`, `close`
- Function `_after_fork`
- Function `get_exporter`
- Function `export_event`
- Function `close_exporter`

## server/app/services/conversation/execution_store.py

- Function `persist_batch`
- Function `maintain_store`
- Function `evaluate_alerts`
- Function `span_statement`
- Function `dashboard`

## server/app/services/conversation/intent_cache.py

- Class `IntentCache`: `__init__`, `_get_key`, `get`, `set`, `clear`, `close`
- Function `get_intent_cache`

## server/app/services/conversation/intent_detector.py

- Class `QueryIntent`:
- Class `IntentResult`:
- Class `IntentResultWithMetrics`:
- Class `IntentMetrics`:
- Class `IntentDetector`: `__init__`, `set_category_context`, `set_category_context_string`, `set_document_context`, `_ensure_router`, `detect`, `detect_with_caching`, `_cache_result`, `_classify_deterministic`, `_is_obvious_chitchat`, `get_metrics`, `add_vietnamese_patterns`, `_classify_by_semantic`, `_classify_with_free_llm`, `_classify_with_groq`, `_build_classification_prompt`, `_parse_llm_response`
- Function `get_intent_detector`

## server/app/services/conversation/literal_references.py

- Function `_fold`
- Class `LiteralReferenceReceipt`:
- Class `LiteralReference`:
- Class `LiteralPartition`:
- Function `requests_literal`
- Function `_references`
- Function `resolve_references`
- Function `partition_literals`

## server/app/services/conversation/memory_cache.py

- Class `MemoryCacheManager`: `__init__`, `_hash_query`, `get_memory`, `set_memory`, `get_memori`, `set_memori`, `get_context_bundle`, `set_context_bundle`, `invalidate_conversation`, `get_stats`

## server/app/services/conversation/memory_service.py

- Class `Entity`:
- Class `FactWithEntities`:
- Class `PruningResult`:
- Class `MemoryEntry`:
- Class `ConversationMemory`: `to_context_string`
- Class `MemoryManager`: `__init__`, `_estimate_tokens`, `_get_nlp_model`, `_get_embedder`, `extract_facts_with_ner`, `deduplicate_facts`, `prune_memory`, `score_fact_importance`, `_score_with_llm`, `_score_with_heuristics`, `_get_llm_provider`, `get_memory`, `should_summarize`, `summarize_conversation`, `truncate_to_budget`, `get_context_for_query`, `clear_memory`

## server/app/services/conversation/parallel_executor.py

- Function `_import_module`
- Class `ParallelMemoryExecutor`: `__init__`, `execute_memory_recall`, `_cancel_and_drain`, `_get_memory_context`, `_get_memori_context`, `_get_graph_context`

## server/app/services/conversation/quality_contract.py

- Function `has_literal_field_echo`

## server/app/services/conversation/rolling_summary_service.py

- Function `summary_lineage`
- Class `SummaryVersion`:
- Class `RollingSummaryContext`: `to_context_string`
- Class `RollingSummaryService`: `__init__`, `_estimate_tokens`, `_get_llm_provider`, `should_create_new_version`, `create_new_version`, `get_verified_actor_summary`, `get_summary_context`, `_get_latest_summary`, `_rank_old_summaries`, `_semantic_scores`, `_cosine_similarity`, `_build_prompt`, `_lexical_similarity`, `_terms`

## server/app/services/conversation/semantic_router.py

- Class `RouteMatch`:
- Class `SemanticRouter`: `__init__`, `_initialize`, `_cosine_similarity`, `classify`, `get_greeting_response`, `get_chitchat_response`
- Function `get_semantic_router`

## server/app/services/conversation/surface_capabilities.py

- Class `SurfaceCapabilities`: `payload`
- Function `supports_input_media`
- Function `capability_catalog`

## server/app/services/conversation/turn_observability.py

- Class `ExecutionError`:
- Function `correlation_id`
- Function `classify_error`
- Function `classify_tool_error`
- Class `ExecutionSpan`: `reject`
- Class `ExecutionMetrics`: `__init__`, `start`, `finish`, `prometheus`
- Function `_log`
- Function `execution_span`

## server/app/services/conversation/turn_runtime.py

- Function `matches_requested_model`
- Function `bounded_turn_stream`
- Class `TurnScope`: `__post_init__`
- Function `select_turn_capability`
- Class `TurnRuntime`: `__init__`, `check`, `execute`, `_deadline`, `manager`, `invoke`, `_invoke`, `completion`, `completion_stream`, `bounded_stream`, `safe_output`

## server/app/services/conversation/web_fetch.py

- Function `public_ip`
- Function `public_url`
- Class `PinnedResolver`: `__init__`, `resolve`, `close`
- Class `PageText`: `__init__`, `handle_starttag`, `handle_endtag`, `handle_data`
- Function `fetch_page`
- Function `search_public`

## server/app/services/conversation/web_research.py

- Function `configured`
- Function `scope_stamp`
- Function `require_web_grants`
- Function `room_access`
- Function `snapshots`
- Function `redis_required`
- Function `create_pack`
- Function `grant_lock`
- Function `load_pack`
- Function `revoke_pack`

## server/app/services/core/__init__.py

- Function `__getattr__`
- Function `__dir__`

## server/app/services/core/base_service.py

- Class `BaseService`: `__init__`, `health_check`, `__repr__`
- Class `BaseLLMService`: `__init__`, `health_check`
- Class `BaseCacheService`: `__init__`, `health_check`
- Class `BaseAsyncService`: `__init__`, `get_job_status`, `cancel_job`

## server/app/services/core/context_budget.py

- Class `AllocatedContext`: `__init__`
- Class `ContextBudgetManager`: `__init__`, `allocate_context`, `_select_within_budget`, `_estimate_tokens`
- Function `get_context_budget_manager`

## server/app/services/core/embedding_service.py

- Class `EmbeddingModelInfo`: `__init__`
- Class `EmbeddingService`: `__init__`, `_resolve_model_name`, `_check_sentence_transformers_available`, `_infer_native_dimension`, `_build_default_model_info`, `ensure_model_loaded`, `get_tokenizer_functions`, `get_max_input_tokens`, `_compute_cache_key`, `get_model_info`, `register_model`, `embed_text`, `embed_text_simple`, `embed_batch`, `embed_batch_simple`, `_normalize_embedding_dim`, `_get_st_model`, `_embed_with_st`, `_embed_batch_with_st`, `_embed_with_openai`, `_embed_batch_with_openai`, `delete_document_vectors`, `clear_cache`, `cache_size`, `default_model_info`
- Function `get_embedding_service`
- Function `init_embedding_service`

## server/app/services/core/latency_budget_service.py

- Class `QueryComplexity`:
- Class `UserTier`:
- Class `BudgetAllocation`:
- Class `BudgetConfig`:
- Class `LatencyBudgetManager`: `__init__`, `allocate_budget`, `adjust_for_user_tier`, `check_budget`, `get_remaining_budget`, `_distribute_budget`, `update_node_budget`, `get_budget_summary`

## server/app/services/core/rag/__init__.py


## server/app/services/core/rag/factory.py

- Function `graph_workspace_namespace`
- Function `graph_workspace_lock_key`
- Function `initialize_raganything`
- Function `initialize_patterns`
- Function `initialize_orchestration`

## server/app/services/core/rag/response_validation.py

- Function `is_provider_control_error`
- Function `validate_internal_llm_answer`
- Function `purge_invalid_lightrag_cache`

## server/app/services/core/rag/service.py

- Class `GraphPublicationUnavailable`:
- Function `_workspace_graph_read_lock`
- Class `RAGService`: `__new__`, `__init__`, `get_instance`, `_ensure_valid_session`, `_initialize`, `_ensure_legacy_initialized`, `query`, `query_stream`, `graph_query`, `graph_query_data`, `warm_workspace_graph`, `_finalize_pipeline`, `_get_workspace_graph_pipeline`, `shutdown`, `_generate_answer_with_fallback`, `query_with_corrective_rag`, `query_with_self_rag`, `query_with_adaptive_rag`, `query_with_corag`, `query_with_coral`

## server/app/services/core/rag/status.py

- Function `graph_processing_error`
- Function `has_completed_workspace_graph`

## server/app/services/core/rag/types.py

- Class `PolicyEvaluationResult`:
- Class `Citation`:
- Class `RAGResponse`:

## server/app/services/core/rag/utils.py

- Function `convert_to_response`

## server/app/services/core/rag/wrappers.py

- Function `create_llm_wrapper`
- Function `create_vision_wrapper`
- Function `create_embedding_wrapper`
- Function `create_retriever_wrapper`

## server/app/services/core/reranker_service.py

- Class `RerankerService`: `__init__`, `_load_model`, `_normalize`, `rerank`, `warmup`, `rerank_with_metadata`, `is_available`
- Function `get_reranker_service`

## server/app/services/core/retriever_service.py

- Function `resolve_chunk_provenance`
- Class `RetrievalResult`:
- Class `RetrieverService`: `__init__`, `search`, `_search_with_pgvector`, `_search_basic`, `get_chunk_by_id`

## server/app/services/core/service_registry.py

- Class `ServiceRegistry`: `register`, `get_class`, `get_instance`, `list_services`, `clear`, `unregister`, `health_check_all`
- Function `register_core_services`
- Function `register_conversation_services`
- Function `register_document_services`
- Function `register_all_services`

## server/app/services/core/tokenizer_cache.py

- Function `load_encoding`

## server/app/services/documents/__init__.py


## server/app/services/documents/category_service.py

- Class `CategorySuggestion`:
- Class `DocumentSummary`:
- Class `CategoryService`: `__init__`, `get_or_create_category`, `auto_categorize_document`, `update_category_summary`, `list_categories`, `get_category_names`, `get_category_context_for_intent`, `_get_document_content_sample`, `_call_llm_categorize`, `_call_llm_summary`, `_slugify`

## server/app/services/documents/chunking_service.py

- Class `ChunkingStrategy`:
- Class `ChunkMetadata`:
- Class `TextChunk`:
- Class `ChunkingService`: `__init__`, `_estimate_tokens`, `_tokenize`, `_detokenize`, `_compute_hash`, `_extract_section_title`, `_normalize_chunk`, `_split_table`, `_split_code`, `_merge_provenance_lists`, `_block_provenance`, `_page_range_from_provenance`, `_coalesce_content_blocks`, `_deduplicate_chunks`, `_enforce_chunk_budget`, `chunk_content_list`, `chunk_text`, `chunk_by_paragraphs`, `_clean_text`, `_find_page_range`, `chunk_semantic`, `_split_sentences`, `_find_semantic_boundaries`, `_cosine_similarity`, `_create_chunks_from_boundaries`, `chunk_by_sentences`, `chunk_adaptive`

## server/app/services/documents/document_cleaner.py

- Function `parse_timestamp_seconds`
- Class `DocumentCleaner`: `clean_blocks`, `clean_text`, `measure_quality`, `is_noise`, `is_parser_artifact`, `media_segments`, `_text_key_for_type`, `_canonical_text`, `_canonical_margin`, `_provenance_entry`, `_combined_provenance`, `_merge_provenance`, `_find_repeated_margins`, `_repair_mojibake`, `_should_dehyphenate`, `_should_join_wrapped_line`, `_page_quality`

## server/app/services/documents/document_service.py

- Class `DocumentServiceError`:
- Class `DocumentNotFoundError`:
- Class `InvalidFileError`:
- Class `DuplicateDocumentError`: `__init__`
- Class `DocumentService`: `__init__`, `upload`, `create_presigned_upload`, `confirm_presigned_upload`, `upload_from_url`, `_dispatch_ocr`, `get`, `list`, `count`, `rename`, `delete`, `archive`, `restore`, `reindex`, `retry_enrichment`, `get_versions`, `get_chunks`

## server/app/services/documents/ingestion_dispatcher.py

- Class `IngestionJobDispatcher`: `__init__`, `_task_for`, `dispatch_pending`

## server/app/services/documents/malware_scanner.py

- Class `MalwareScanError`:
- Class `MalwareDetectedError`:
- Function `ensure_scanner_available`
- Function `scan_upload`

## server/app/services/documents/media_transcription.py

- Function `_env_int`
- Function `_env_float`
- Function `faster_whisper_options`
- Function `transcription_metrics`

## server/app/services/documents/multimodal_index_service.py

- Class `AssetSpec`:
- Function `_text`
- Function `build_asset_specs`
- Function `normalize_storage_vector`
- Class `NativeVisualEmbeddingService`: `__init__`, `_model`, `encode_image`, `encode_query`
- Function `_upsert_capability`
- Function `set_index_capability`
- Function `ensure_index_capability`
- Function `_asset_bytes`
- Function `_prune_stale_assets`
- Function `index_multimodal_assets`

## server/app/services/documents/source_extraction_service.py

- Class `SourceExtractionError`:
- Class `SourceExtractionResult`:
- Class `SourceExtractionService`: `extract_url`, `build_markdown`, `_try_content_core`, `_extract_web_basic`, `_extract_html_text`, `_try_youtube_transcript`, `_try_transcribe_remote_media`, `_fetch_public_bytes`, `_download_audio_with_ytdlp`, `_get_whisper_model`, `_try_groq_transcribe_file`, `_format_groq_transcript`, `_transcribe_file`, `_normalize_asr_text`, `_is_probably_asr_hallucination`, `_clean_asr_transcript`, `_format_time`, `_validate_public_http_url`, `_is_youtube_url`, `_host_matches`, `_is_direct_media_url`, `_youtube_video_id`, `_fallback_title`, `_clean_text`

## server/app/services/generation/__init__.py


## server/app/services/generation/cloudflare_image_provider.py

- Function `_reference_png`
- Function `_image_data_uri`
- Function `generate_cloudflare_image`

## server/app/services/generation/image_generation_service.py

- Class `ImageGenerationResult`:
- Class `ImageGenerationService`: `__init__`, `_get_dimensions`, `generate`, `_generate_with_cloudflare`, `_generate_with_pollinations`, `_generate_with_cloudcode`, `_generate_with_stability`
- Function `get_image_generation_service`

## server/app/services/generation/prompt_builder.py

- Class `PromptType`:
- Class `Citation`: `to_string`
- Class `PromptContext`:
- Class `PromptBuilder`: `__init__`, `get_system_prompt`, `build_rag_prompt`, `build_ocr_prompt`, `build_compare_prompt`, `build_extract_prompt`, `build_summarize_prompt`, `format_citations`, `estimate_tokens`

## server/app/services/generation/response_formatter.py

- Class `ResponseType`:
- Class `FormattedCitation`:
- Class `FormattedResponse`:
- Class `FormattedChunk`:
- Class `Source`:
- Class `ResponseFormatter`: `__init__`, `format_ocr_result`, `format_compare_result`, `format_extract_result`, `format_summary_result`, `format_rag_response`, `format_table`, `format_image_metadata`, `format_streaming`, `format_citations`, `format_table_export`, `_export_to_csv`, `_export_to_excel`, `format_image_with_lazy_loading`, `_generate_responsive_sizes`, `_clean_text`, `_text_to_html`, `_markdown_to_html`, `_highlight_quotes`

## server/app/services/infrastructure/__init__.py


## server/app/services/infrastructure/ai_providers/__init__.py


## server/app/services/infrastructure/ai_providers/base_provider.py

- Class `ProviderException`:
- Class `QuotaExceededException`:
- Class `RateLimitException`:
- Class `BaseAIProvider`: `__init__`, `chat_completion`, `stream_chat_completion`, `vision_completion`, `check_health`, `supports_vision`, `get_name`

## server/app/services/infrastructure/ai_providers/cloudcode.py

- Class `CloudCodeProvider`: `__init__`, `_ensure_initialized`, `chat_completion`, `stream_chat_completion`, `vision_completion`, `check_health`, `supports_vision`, `get_name`, `close`

## server/app/services/infrastructure/ai_providers/cloudcode_provider_service.py

- Function `_is_auto_model`
- Function `_prefer_cloudcode_error`
- Function `_account_file_lock`
- Function `_encrypt_credential`
- Function `_decrypt_credential`
- Function `_should_try_next_endpoint`
- Function `_stream_payload_error`
- Function `_quota_reading`
- Function `_group_quota_reading`
- Class `AutoTaskProfile`:
- Function `_normalize_auto_text`
- Function `_auto_task_input`
- Function `_auto_task_profile`
- Function `_auto_task_profile_with_semantics`
- Function `_auto_route_tier`
- Function `_auto_model_candidates`
- Function `_auto_candidate_score`
- Function `cloudcode_upstream_id`
- Class `ModelQuota`: `is_available`, `effective_percentage`, `from_dict`
- Class `GoogleToken`: `is_expired`, `to_dict`, `from_dict`
- Class `CloudCodeLinkAuthorization`:
- Class `CloudCodeAccount`: `is_available`, `get_model_quota`, `has_quota_for_model`, `_model_quota_reset`, `is_model_access_blocked`, `has_recent_model_success`, `observed_model_latency_ms`, `get_best_available_model`, `update_quota_after_use`, `daily_requests`, `weekly_requests`, `avg_latency_ms`, `record_request`
- Class `CloudCodeResponse`:
- Class `GoogleOAuth`: `is_configured`, `get_auth_url`, `exchange_code`, `refresh_token`, `get_user_info`
- Function `_build_generation_config`
- Function `_structured_response_schema`
- Class `CloudCodeClient`: `__init__`, `_get_client`, `close`, `_generation_headers`, `_request_type`, `_post_auxiliary`, `fetch_project_id`, `fetch_quota`, `_actor_json_output_requested`, `_actor_json_output_schema`, `generate_content`, `_prepare_request_messages`, `_convert_messages_to_gemini`, `_extract_content`, `_extract_usage`, `_handle_stream_response`
- Class `CloudCodeProviderManager`: `__init__`, `add_account_from_oauth`, `add_account_from_google_token`, `add_account_from_refresh_token`, `change_account_access`, `_change_account_access_json`, `remove_account`, `list_accounts`, `_refresh_local_accounts_from_disk`, `_delete_account_files`, `_merge_duplicate_account`, `load_accounts`, `load_antigravity_accounts_from_dir`, `_load_accounts_from_dir`, `_load_antigravity_accounts`, `_parse_antigravity_account`, `_parse_local_account`, `_parse_optional_datetime`, `_save_account`, `_serialize_account`, `_merge_and_write_account_json`, `_sync_account_usage`, `_record_account_json`, `_record_account_request`, `_is_subscription_error`, `_is_model_access_error`, `_mark_account_unavailable`, `_quota_error_details`, `_is_model_quota_error`, `_quota_reset_from_error`, `_is_account_quota_error`, `_is_transient_429`, `_is_quota_or_route_error`, `_model_unavailable_response`, `_inspect_stream_prefix`, `_mark_generation_failure`, `_generation_attempt_limit`, `_ensure_fresh_token`, `_accounts_for_request`, `_get_best_account_for_model`, `_best_available_model_for_account`, `_get_best_account_any_model`, `_get_best_account`, `_detect_request_type`, `resolve_model`, `generate`, `stream_generate`, `close`, `refresh_account_quota`, `refresh_all_quotas`, `get_statistics`, `get_available_models`, `generate_image`, `_generate_image_once`
- Function `get_cloudcode_manager`
- Function `init_cloudcode_manager`

## server/app/services/infrastructure/ai_providers/cloudflare.py

- Function `cloudflare_base_url`
- Class `CloudflareProvider`: `__init__`, `_http_error`, `_payload`, `_record_usage`, `chat_completion`, `stream_chat_completion`, `vision_completion`, `check_health`, `supports_vision`, `get_name`, `close`

## server/app/services/infrastructure/ai_providers/config_loader.py

- Class `AIProviderConfigLoader`: `load_provider_configs`, `_parse_priorities`, `validate_config`

## server/app/services/infrastructure/ai_providers/gemini.py

- Class `GeminiProvider`: `__init__`, `_rotate_key`, `_convert_messages_to_gemini_format`, `chat_completion`, `vision_completion`, `check_health`, `supports_vision`, `get_name`, `close`

## server/app/services/infrastructure/ai_providers/groq.py

- Class `GroqProvider`: `__init__`, `_create_client`, `_rotate_key`, `chat_completion`, `vision_completion`, `check_health`, `supports_vision`, `get_name`, `close`

## server/app/services/infrastructure/ai_providers/manager.py

- Function `reset_generation_usage`
- Function `record_generation_usage`
- Function `_record_observed_model_result`
- Function `normalize_requested_model`
- Function `_select_cloudflare_model`
- Class `AIProviderManager`: `__init__`, `_load_providers`, `_create_provider`, `_get_default_base_url`, `_get_default_model`, `_get_default_vision_model`, `_get_provider_for_request`, `enhance_text`, `get_specific_provider`, `generate_completion`, `stream_chat_completion`, `_create_enhancement_prompt`, `_create_vision_prompt`, `_detect_improvements`, `_get_available_providers`, `_mark_provider_quota_exceeded`, `_mark_provider_rate_limited`, `_mark_provider_error`, `_periodic_health_check`, `get_provider_status`, `get_active_provider`, `close`
- Function `get_ai_provider_manager`

## server/app/services/infrastructure/ai_providers/openrouter.py

- Class `OpenRouterProvider`: `__init__`, `_error`, `_usage`, `_payload`, `chat_completion`, `stream_chat_completion`, `vision_completion`, `check_health`, `supports_vision`, `get_name`, `close`

## server/app/services/infrastructure/ai_providers/provider_availability.py

- Class `ProviderProbe`:
- Class `ProviderCapacity`:
- Function `classify_model_runtime_error`
- Function `_model_runtime_key`
- Function `record_model_runtime_status`
- Function `get_model_runtime_status`
- Function `_bounded_percentage`
- Function `_cloudflare_free_capacity`
- Function `get_provider_capacity`
- Function `_probe_keys`
- Function `probe_provider_keys`
- Function `get_provider_probe`

## server/app/services/infrastructure/ai_providers/user_scope.py

- Function `owns_cloudcode_identity`
- Function `can_use_cloudcode_account`
- Function `cloudcode_account_permissions`
- Function `visible_cloudcode_accounts`
- Function `user_ai_provider_scope`

## server/app/services/infrastructure/config_loader.py

- Class `ConfigChange`:
- Class `ConfigValidationError`:
- Class `PipelineConfigLoader`: `__init__`, `load_config`, `reload_if_changed`, `get`, `set`, `save_config`, `is_enabled`, `add_change_listener`, `remove_change_listener`, `get_change_history`, `_validate_config`, `_detect_changes`, `_record_change`, `_notify_listeners`, `_start_auto_reload`, `_get_nested`, `_get_default_config`
- Function `get_config_loader`
- Function `set_config_loader`

## server/app/services/infrastructure/health_monitor.py

- Class `HealthCheckResult`:
- Class `HealthMonitor`: `__init__`, `start`, `stop`, `_monitor_loop`, `_run_all_checks`, `_record_result`, `_check_cloudcode`, `get_status`, `get_history`
- Function `get_health_monitor`
- Function `start_health_monitor`
- Function `stop_health_monitor`

## server/app/services/infrastructure/logging_service.py

- Class `LogEntry`:
- Class `PerformanceMetrics`:
- Class `LoggingService`: `__init__`, `generate_correlation_id`, `should_log`, `log_stage`, `log_error`, `trace_stage`, `track_performance`, `emit_performance_alert`, `get_metrics_summary`, `_sanitize_data`, `export_metrics_prometheus`
- Function `get_logging_service`
- Function `set_logging_service`

## server/app/services/infrastructure/phoenix_tracer.py

- Class `Span`: `duration_ms`, `to_dict`
- Class `Anomaly`:
- Class `PhoenixTracer`: `__init__`, `start_trace`, `trace_span`, `trace_llm_call`, `trace_retrieval`, `_check_span_anomalies`, `_record_anomaly`, `detect_anomalies`, `get_trace`, `get_stats`, `export_traces`, `clear_traces`, `end_trace`

## server/app/services/infrastructure/redis_manager.py

- Class `RedisManager`: `__new__`, `get_client`, `close`, `is_connected`
- Function `get_redis`

## server/app/services/infrastructure/retry_handler.py

- Class `RetryExhaustedError`: `__init__`
- Class `RetryHandler`: `__init__`, `get_delay`, `is_retryable`, `execute`, `last_attempt_count`, `last_total_time`
- Function `with_retry`

## server/app/services/infrastructure/trace_collector.py

- Class `SpanKind`:
- Class `SpanStatus`:
- Class `SpanEvent`:
- Class `Span`:
- Class `Trace`: `add_span`, `get_total_latency_ms`, `get_spans_by_kind`, `to_dict`
- Class `TraceCollector`: `__init__`, `_generate_id`, `start_trace`, `start_span`, `add_event`, `set_attribute`, `set_status`, `_add_completed_trace`, `get_trace`, `get_recent_traces`, `get_traces_summary`, `clear_traces`
- Class `OpenTelemetryExporter`: `__init__`, `_init_tracer`, `export`, `_map_span_kind`
- Class `LangSmithExporter`: `__init__`, `_init_client`, `export`

## server/app/services/learner/__init__.py


## server/app/services/learner/calendar_recurrence.py

- Function `zone`
- Function `parse_date`
- Function `parse_instant`
- Function `format_instant`
- Function `to_wall`
- Function `from_wall`
- Function `parse_rule`
- Function `format_rule`
- Function `_parse_until`
- Function `_until_text`
- Function `shift_weekdays`
- Class `Instance`:
- Class `Timing`: `from_api`, `api_start`, `api_end`, `first`, `duration`, `rule`, `key`, `at_key`, `instance`, `starts`, `is_instance`, `first_key`, `count_before`, `span`
- Function `_as_utc`
- Function `_rule_bound`
- Function `normalize_rule`
- Function `expand`
- Function `truncate_before`
- Function `continuation`

## server/app/services/learner/context_service.py

- Function `explicit_requests`
- Class `LearnerContextService`: `__init__`, `load`

## server/app/services/learner/decision_engine.py

- Class `LearningDecisionEngine`: `_minutes`, `_difficulty`, `_normalize`, `_is_vietnamese`, `is_reliable_concept`, `has_reliable_profile`, `_concepts_relevant_to_goal`, `has_reliable_profile_for_goal`, `rank`, `diagnose`

## server/app/services/learner/journey_service.py

- Function `initial`
- Function `objectives`
- Function `owned`
- Function `data`
- Function `duplicate`
- Function `save`
- Function `outline`
- Function `validate_path`
- Function `resource`
- Function `act`
- Function `attempt`
- Function `read`

## server/app/services/learner/policy.py

- Class `LearningDecisionPolicy`: `requires_decision`, `_normalize`, `evidence_scope`

## server/app/services/learner/profile_service.py

- Function `concept_key`
- Function `_aware`
- Function `_attempt_time`
- Function `quiz_trend`
- Class `LearnerProfileService`: `__init__`, `estimate_mastery`, `load`

## server/app/services/memori/__init__.py

- Function `__getattr__`

## server/app/services/memori/analytics_service.py

- Class `MemoriAnalytics`: `__init__`, `get_memory_health_score`, `_calculate_coverage_score`, `_calculate_quality_score`, `_calculate_freshness_score`, `_calculate_diversity_score`, `_has_records`, `_generate_recommendations`, `get_usage_analytics`, `_classify_activity`, `get_top_facts`

## server/app/services/memori/augmentation_processors_service.py

- Class `FactAugmentationProcessor`: `__init__`, `process`
- Class `PreferenceAugmentationProcessor`: `process`
- Class `AttributeAugmentationProcessor`: `process`
- Class `AugmentationPipeline`: `__init__`, `process_all`

## server/app/services/memori/augmentation_service.py

- Class `WriteTask`: `__post_init__`
- Class `AugmentationContext`: `__init__`, `add_write`
- Class `DbWriterRuntime`: `__init__`, `configure`, `ensure_started`, `stop`, `enqueue_write`, `_run_loop`, `_collect_batch`, `_process_batch`, `_execute_batch_async`, `_execute_write_task`
- Function `get_db_writer`
- Class `AugmentationRuntime`: `__init__`, `ensure_started`, `_run_loop`
- Function `get_runtime`
- Class `AugmentationManager`: `__init__`, `start`, `enqueue`, `_handle_result`, `_process_augmentations`, `wait`

## server/app/services/memori/auto_cognify_service.py

- Class `AutoCognifyService`: `__init__`, `_get_ai_provider`, `cognify_message`, `_extract_facts`, `_extract_facts_with_llm`, `_extract_facts_rule_based`, `_score_facts_importance`, `cognify_conversation`

## server/app/services/memori/entity_resolver_service.py

- Class `EntityResolver`: `__init__`, `resolve_pronouns_with_llm`, `resolve_entity_aliases`, `merge_entity_triples`, `auto_detect_canonical_name`, `resolve_and_merge`

## server/app/services/memori/extraction.py

- Class `LLMService`: `generate`
- Function `format_embedding_for_db`
- Function `parse_embedding_from_db`
- Function `embed_texts_sync`
- Function `embed_texts_async`
- Class `FactExtractor`: `__init__`, `extract_from_conversation`, `calculate_importance`

## server/app/services/memori/graph_search_service.py

- Class `SearchType`:
- Class `SearchResult`: `to_dict`
- Class `GraphSearchService`: `__init__`, `_get_memori_recall`, `search`, `_detect_best_strategy`, `_vector_search`, `_triplet_search`, `_graph_traversal`, `_combined_search`, `format_results_for_prompt`

## server/app/services/memori/manager_service.py

- Class `MemoriManager`: `__init__`, `get_or_create_entity`, `add_facts`, `update_fact_importance`, `remove_graph_evidence_for_fact`, `add_semantic_triples`, `get_knowledge_graph`, `_has_explicit_negative_preference`, `_sanitize_extracted_triples`, `_extract_triples_from_facts`, `get_or_create_session`, `_get_or_create_process`, `extract_facts_from_messages`, `add_preference`, `get_preferences`, `update_preference`, `delete_preference`, `add_attribute`, `get_attributes`, `update_attribute`, `delete_attribute`, `recall_for_query`, `format_recalled_facts`, `cleanup_old_facts`

## server/app/services/memori/memify_service.py

- Class `EnrichmentResult`: `to_dict`
- Class `MemifyService`: `__init__`, `_get_memori_manager`, `_get_ai_provider`, `memify`, `_infer_relationships`, `_create_fact_summaries`, `_generate_summary`, `_merge_duplicate_entities`, `schedule_periodic_enrichment`

## server/app/services/memori/models.py

- Function `detect_text_language`
- Function `normalize_predicate`
- Function `validate_predicate`
- Function `get_allowed_predicates`
- Function `suggest_predicate`
- Class `SemanticTriple`:
- Class `Conversation`: `__init__`, `configure_from_advanced_augmentation`
- Class `Entity`: `__init__`, `configure_from_advanced_augmentation`, `_parse_semantic_triple`
- Class `Process`: `__init__`, `configure_from_advanced_augmentation`
- Class `Memories`: `__init__`, `configure_from_advanced_augmentation`
- Class `RecalledFact`:
- Class `AugmentationInput`:
- Class `MemoriCache`:
- Class `MemoriEmbeddings`:
- Class `MemoriConfig`: `reset_cache`, `is_test_mode`, `from_conversation`

## server/app/services/memori/pending_fact_service.py

- Class `PendingFactNotFoundError`:
- Class `ApprovedPendingFact`:
- Class `PendingFactService`: `__init__`, `normalize_content`, `content_hash`, `estimate_importance`, `create_candidates`, `list_candidates`, `approve`, `reject`, `_get_candidate`

## server/app/services/memori/recall_service.py

- Class `MemoriRecall`: `__init__`, `search_facts`, `_get_entity_id`, `_touch_fact_access`, `_get_entity_facts`, `_get_entity_facts_with_metadata`, `_apply_decay_and_boosting`, `search_facts_for_conversation`, `_get_entity_for_conversation`, `search_facts_in_workspace`, `format_facts_for_prompt`

## server/app/services/memori/search.py

- Function `find_similar_embeddings`
- Function `_find_similar_numpy`
- Function `_tokenize`
- Function `_lexical_scores_for_ids`
- Function `_rerank_by_lexical_overlap`
- Function `search_entity_facts`

## server/app/services/memori/temporal_operations.py

- Class `EdgeDates`:
- Class `ContradictedFacts`:
- Function `extract_edge_dates`
- Function `get_edge_contradictions`
- Function `invalidate_contradicted_edges`

## server/app/services/memori/triple_validator_service.py

- Class `TripleAction`:
- Class `TripleDecision`:
- Class `TripleValidator`: `__init__`, `is_literal_attribute`, `validate_with_llm_critic`, `apply_decisions`, `filter_invalid_triples`, `deduplicate_triples`, `process_triples`

## server/app/services/notifications/__init__.py


## server/app/services/notifications/notification_service.py

- Function `_insert_notification`
- Function `_job_notification`
- Function `notify_terminal_job_sync`
- Function `notify_terminal_job`
- Function `notify_pending_approvals`
- Function `create_review_reminder`
- Function `_card_due`
- Function `_label`
- Function `_progress_started`
- Function `sync_personal_reminders`
- Function `create_learning_reminders`

## server/app/services/quality/__init__.py

- Function `__getattr__`

## server/app/services/quality/citation_alignment.py

- Class `CitationAlignment`:
- Function `needs_crosslingual_alignment`
- Function `_without_verified_table_ordinals`
- Function `_statements`
- Function `_windows`
- Function `_semantic_text`
- Function `_numbers_supported`
- Function `align_answer_to_citations`

## server/app/services/quality/confidence_scorer.py

- Class `ConfidenceComponents`: `to_dict`
- Class `ConfidenceResult`: `to_dict`
- Class `ConfidenceScorer`: `__init__`, `compute_confidence`, `compute_from_validation`, `should_retry`, `get_confidence_level`

## server/app/services/quality/deepeval_tester.py

- Class `DeepEvalMetric`:
- Class `DeepEvalTestCase`:
- Class `DeepEvalResult`: `to_dict`
- Class `DeepEvalTester`: `__init__`, `_check_deepeval_available`, `test_single`, `test_batch`, `_deepeval_test`, `_fallback_test`, `create_test_cases_from_samples`, `get_summary_report`

## server/app/services/quality/evaluation_service.py

- Class `TestCase`:
- Class `EvaluationReport`:
- Class `EvaluationMetrics`:
- Class `Alert`:
- Class `TimeSeriesMetrics`:
- Class `EvaluationService`: `get_status`, `__init__`, `evaluate_rag_quality`, `create_test_case`, `evaluate_realtime`, `_store_metrics`, `check_and_alert`, `get_metrics_timeseries`, `_trigger_retraining`, `set_alert_callback`, `get_alerts`

## server/app/services/quality/fact_checker.py

- Class `NumericalClaim`:
- Class `FactCheckResult`: `to_dict`
- Class `SafeExpressionEvaluator`: `__init__`, `evaluate`, `_eval_node`
- Class `FactChecker`: `__init__`, `verify_numerical_claims`, `_extract_claims`, `_verify_match`, `_approximately_equal`, `verify_expression`

## server/app/services/quality/feedback_collector.py

- Class `FeedbackType`:
- Class `IssueType`:
- Class `FeedbackEntry`: `to_dict`
- Class `FeedbackSummary`:
- Class `FeedbackStorage`: `store`, `get_by_trace`, `get_by_pattern`, `get_summary`
- Class `InMemoryFeedbackStorage`: `__init__`, `store`, `get_by_trace`, `get_by_pattern`, `get_summary`
- Class `FeedbackCollector`: `__init__`, `_generate_id`, `like`, `dislike`, `rate`, `edit`, `report`, `_record_feedback`, `get_by_trace`, `get_by_pattern`, `get_summary`, `analyze_for_improvement`

## server/app/services/quality/grounding_verifier_service.py

- Class `GroundingResult`:
- Class `EnhancedGroundingResult`:
- Class `EntailmentResult`:
- Class `GroundingVerifier`: `__init__`, `_get_embedder`, `_get_nli_model`, `verify`, `verify_with_semantics`, `compute_semantic_similarity`, `check_entailment`, `_extract_tokens`
- Function `get_grounding_verifier`

## server/app/services/quality/guardrails_service.py

- Function `_keyword_matches`
- Class `GuardrailViolation`:
- Class `GuardrailResult`:
- Class `GuardrailsService`: `__init__`, `reload_config`, `_get_default_config`, `check_input`, `check_output`, `_check_jailbreak`, `_check_pii`, `_check_topic`, `_check_toxic`, `_check_prompt_injection`, `_check_sql_injection`, `_check_toxicity`, `_check_bias`, `_check_factuality`, `_check_pii_leakage`, `_check_hallucination`, `_get_error_message`, `get_violations_log`, `get_stats`

## server/app/services/quality/hallucination_checker.py

- Class `EntailmentResult`:
- Class `HallucinationCheckResult`: `to_dict`
- Class `HallucinationChecker`: `__init__`, `check_faithfulness`, `_check_sentence`, `_check_with_llm`, `_check_with_heuristic`, `_split_sentences`

## server/app/services/quality/output_safety.py

- Function `collect_output_safety_warnings`
- Function `sanitize_output_content`

## server/app/services/quality/policy_service.py

- Class `AnswerPolicy`:
- Class `PolicyEvaluation`:
- Class `PolicyDecision`:
- Class `ThresholdAdjustment`:
- Class `PolicyConfig`:
- Class `ABTestResult`:
- Class `PolicyService`: `__init__`, `evaluate`, `_evaluate_strict`, `_evaluate_balanced`, `_evaluate_open`, `from_workspace_settings`, `evaluate_with_dynamic_thresholds`, `adjust_thresholds`, `track_accuracy`, `get_workspace_threshold`, `get_threshold_history`, `get_policy_decisions`, `log_policy_decision`, `run_ab_test`, `record_ab_test_result`, `_calculate_statistical_significance`, `get_ab_test_status`, `notify_threshold_change`, `set_notification_callback`, `_send_notification`

## server/app/services/quality/ragas_evaluator.py

- Class `RagasMetric`:
- Class `RagasSample`:
- Class `RagasResult`: `to_dict`
- Class `RagasEvaluator`: `__init__`, `_check_ragas_available`, `evaluate_single`, `evaluate_batch`, `_ragas_evaluation`, `_fallback_evaluation`, `get_summary_report`

## server/app/services/quality/result_validator.py

- Class `ValidationStatus`:
- Class `HallucinationType`:
- Class `ValidationIssue`:
- Class `ValidationResult`: `is_valid`, `to_dict`
- Class `ResultValidator`: `__init__`, `validate`, `_calculate_retrieval_confidence`, `_detect_hallucination`, `_calculate_relevance`, `_calculate_groundedness`, `_calculate_answer_confidence`, `_calculate_overall_confidence`, `validate_with_llm`, `_parse_llm_scores`

## server/app/services/quality/safety_checker.py

- Class `PIIType`:
- Class `ToxicityLevel`:
- Class `ToneType`:
- Class `PIIMatch`:
- Class `PIIResult`: `to_dict`
- Class `ToxicityResult`: `to_dict`
- Class `ToneResult`: `to_dict`
- Class `SafetyCheckResult`: `to_dict`
- Class `SafetyChecker`: `__init__`, `check_all`, `check_pii`, `_redact_text`, `check_toxicity`, `_keyword_toxicity_check`, `check_tone`

## server/app/services/rag_patterns/__init__.py


## server/app/services/rag_patterns/contracts.py

- Class `RAGExecutionPlan`: `to_metadata`
- Class `EvidenceChunk`: `from_citation`, `to_citation`
- Class `EvidenceBundle`: `from_citations`, `top_score`, `with_chunks`, `to_citations`
- Class `PatternResult`: `to_metadata`

## server/app/services/rag_patterns/monitoring.py

- Class `MetricType`:
- Class `AlertSeverity`:
- Class `MetricSnapshot`:
- Class `Alert`:
- Class `ChartData`:
- Class `Dashboard`:
- Class `PatternMonitor`: `__new__`, `__init__`, `record_query`, `get_snapshot`, `get_health_summary`, `clear`
- Class `DashboardGenerator`: `__init__`, `generate_pattern_dashboard`, `generate_system_overview`, `generate_comparison_dashboard`, `export_to_json`, `export_to_html`
- Function `get_monitor`
- Function `get_dashboard_generator`

## server/app/services/rag_patterns/orchestration/__init__.py


## server/app/services/rag_patterns/orchestration/analyzer.py

- Class `RoutingMode`:
- Class `QueryComplexity`:
- Class `ExecutionStrategy`:
- Class `QueryDomain`:
- Class `QueryIntent`:
- Class `QueryCharacteristics`:
- Class `QueryAnalysisResult`:
- Class `QueryAnalyzer`: `__init__`, `analyze`, `_detect_code`, `_detect_technical_terms`, `_detect_numbers`, `_classify_domain`, `_classify_complexity`, `_classify_intent`, `_requires_accuracy`, `_requires_speed`, `_requires_cost_optimization`, `_requires_multimodal`, `_requires_conversation_context`, `_calculate_confidence`, `_generate_reasoning`, `recommend_patterns`, `analyze_with_routing`, `_rewrite_query_if_needed`, `_determine_routing_mode`, `_check_composition_need`, `_assign_sla_budget`, `_recommend_strategy`

## server/app/services/rag_patterns/orchestration/combinations.py

- Class `CombinationType`:
- Class `CombinationMetadata`:
- Function `recommend_combination`
- Function `get_combination`
- Function `list_combinations`
- Function `validate_combination`
- Function `get_execution_order`
- Function `estimate_latency`
- Function `estimate_cost`

## server/app/services/rag_patterns/orchestration/evidence_first.py

- Function `_tokens`
- Class `EvidencePatternProcessor`: `__init__`, `process_query`
- Class `EvidenceFirstRAGOrchestrator`: `__init__`, `build_plan`, `execute`

- Semantic highlighting leaves native images/tables, Markdown tables and fenced code intact; sentence compression remains available for plain prose.

## server/app/services/rag_patterns/orchestration/orchestrator.py

- Class `ExecutionStrategy`:
- Class `PatternExecution`:
- Class `OrchestrationResult`:
- Class `PatternOrchestrator`: `__init__`, `orchestrate`, `_normalize_strategy`, `_execute_sequential`, `_execute_parallel`, `_execute_conditional`, `_execute_layered`, `_execute_pattern`, `_should_execute_pattern`, `_is_critical_failure`, `_aggregate_results`, `_select_best_result`, `select_optimal_strategy`, `execute_workflow`, `_execute_dag`, `_execute_dag_node`, `_aggregate_dag_results`, `get_trace_collector`, `set_trace_collector`

## server/app/services/rag_patterns/orchestration/planner.py

- Class `WorkflowNode`:
- Class `WorkflowPlan`:
- Class `PlannerConfig`:
- Class `WorkflowPlanner`: `__init__`, `plan`, `_plan_from_meta_pattern`, `_matches_meta_pattern`, `_create_plan_from_combination`, `_select_patterns_by_rules`, `_build_dag`, `_create_nodes`, `_allocate_budgets`, `_add_fallback_nodes`, `_validate_dag`, `_has_cycle`, `_calculate_max_depth`, `_find_entry_nodes`, `_find_exit_nodes`, `_estimate_metrics`, `_create_fallback_plan`

## server/app/services/rag_patterns/orchestration/registry.py

- Class `PatternCapability`:
- Class `PatternDomain`:
- Class `PatternComplexity`:
- Class `PatternMetadata`:
- Class `PatternRegistry`: `__init__`, `_register_builtin_patterns`, `register_pattern`, `get_pattern`, `list_patterns`, `find_by_capability`, `find_by_domain`, `are_compatible`, `check_requirements`, `get_conflicts`, `validate_combination`, `estimate_combination_metrics`
- Function `get_registry`

## server/app/services/rag_patterns/orchestration/router.py

- Class `RoutingDecision`:
- Class `RouterConfig`:
- Class `SmartRouter`: `__init__`, `route`, `_match_meta_pattern`, `_matches_meta_pattern`, `_select_patterns_by_rules`, `_rank_by_heuristics`, `_determine_strategy`, `_estimate_metrics`, `_calculate_confidence`, `_generate_reasoning`

## server/app/services/rag_patterns/patterns/__init__.py


## server/app/services/rag_patterns/patterns/accuracy/__init__.py


## server/app/services/rag_patterns/patterns/accuracy/corrective.py

- Class `RelevanceScorer`: `score_relevance`
- Class `ConflictResolver`: `__init__`, `resolve_conflicts`
- Class `WebSearchFallback`: `web_search_fallback`
- Class `CorrectiveRAGService`: `__init__`, `retrieve_and_correct`, `get_audit_trail`

## server/app/services/rag_patterns/patterns/accuracy/models.py

- Class `Document`:
- Class `CorrectionStep`:
- Class `CorrectedRetrievalResult`:
- Class `HallucinationCheck`:
- Class `RefinementStep`:
- Class `QualityDelta`:
- Class `SelfRAGResult`:
- Function `compute_similarity`
- Function `docs_to_context`
- Function `get_doc_content`

## server/app/services/rag_patterns/patterns/accuracy/self_rag.py

- Class `QualityChecker`: `__init__`, `check_relevance`, `detect_hallucinations`
- Class `ResponseRefiner`: `track_iteration`, `calculate_quality_delta`
- Class `QueryRewriter`: `rewrite_query`
- Class `SelfRAGService`: `__init__`, `generate_with_refinement`, `get_refinement_summary`

## server/app/services/rag_patterns/patterns/hybrid.py

- Class `HybridRAGService`: `__init__`, `query`, `_build_system_prompt`, `_build_messages`, `query_stream`

## server/app/services/rag_patterns/patterns/optimization/__init__.py


## server/app/services/rag_patterns/patterns/optimization/adaptive.py

- Class `ConfidenceAssessor`: `__init__`, `assess_confidence`
- Class `StrategySelector`: `__init__`, `select_retrieval_strategy`
- Class `QueryRouter`: `__init__`, `route_query`, `_process_without_retrieval`, `_process_with_lightweight_retrieval`, `_process_with_full_retrieval`
- Class `AdaptiveRAGService`: `__init__`, `process_query`

## server/app/services/rag_patterns/patterns/optimization/corag.py

- Class `Chunk`:
- Class `OptimizationStep`:
- Class `OptimizationMetrics`:
- Class `CORAGResult`:
- Class `MCTSNode`: `__init__`, `is_terminal`, `get_total_tokens`, `ucb1`
- Function `normalize_token_count`
- Class `UtilityOptimizer`: `__init__`, `compute_utility`, `compute_utilities`
- Class `ChunkSelector`: `__init__`, `greedy_selection`
- Class `MCTSSearch`: `__init__`, `mcts_search`, `_select`, `_expand`, `_simulate`, `_backpropagate`
- Class `CORAGService`: `__init__`, `select_optimal_chunks`, `_track_optimization`

## server/app/services/rag_patterns/patterns/optimization/models.py

- Class `ConfidenceAssessment`:
- Class `RetrievalStrategy`:
- Class `AdaptiveRAGResult`:
- Class `Draft`:
- Class `VerificationResult`:
- Class `SpeculativeRAGResult`:
- Class `Chunk`:
- Class `OptimizationStep`:
- Class `OptimizationMetrics`:
- Class `CORAGResult`:
- Class `Sentence`:
- Class `SemanticHighlightResult`:
- Class `SemanticFragment`:
- Class `HighlightResult`:
- Function `estimate_confidence_heuristic`
- Function `calculate_latency_savings`
- Function `calculate_token_savings`

## server/app/services/rag_patterns/patterns/optimization/semantic.py

- Class `Sentence`:
- Class `CompressionMetrics`:
- Class `SemanticHighlightResult`:
- Class `SentenceSplitter`: `__init__`, `split`, `_split_multilingual`, `_split_with_regex`, `_preprocess_text`, `_postprocess_text`
- Class `SemanticScorer`: `__init__`, `score_batch`, `_get_query_embedding`, `_get_sentence_embeddings`, `_calculate_similarities`, `_normalize_scores`
- Class `EvidenceSelector`: `__init__`, `select`
- Class `ContextCompressor`: `__init__`, `_count_tokens`, `compress`
- Class `SemanticHighlightRAGService`: `__init__`, `compress_context`, `_create_fallback_result`

## server/app/services/rag_patterns/patterns/optimization/speculative.py

- Class `Timer`: `__init__`, `__aenter__`, `__aexit__`
- Function `run_parallel`
- Function `count_tokens_simple`
- Function `estimate_cost`
- Function `calculate_speedup`
- Function `calculate_cost_savings`
- Class `Drafter`: `__init__`, `generate_drafts`, `_generate_single`, `estimate_baseline_time`
- Class `Verifier`: `__init__`, `verify_drafts`, `_verify_single`, `_parse_verification`, `select_best_draft`
- Class `Merger`: `__init__`, `merge_drafts`, `_apply_corrections`
- Class `SpeculativeRAGService`: `__init__`, `generate_with_speculation`, `_prepare_context`, `get_config`

## server/app/services/rag_patterns/patterns/specialized/__init__.py


## server/app/services/rag_patterns/patterns/specialized/code_rag.py

- Class `CodeParser`: `parse_file`, `_detect_language`, `_extract_signature`, `_extract_imports`
- Class `SymbolResolver`: `__init__`, `add_symbols`, `resolve_symbol`, `find_related_symbols`, `clear`
- Class `DocExtractor`: `extract_from_symbol`, `extract_code_examples`, `summarize_documentation`
- Class `CodeRAGService`: `__init__`, `analyze_file`, `analyze_codebase`, `query`, `_build_code_context`, `_find_relevant_symbols`, `_format_context_for_generation`, `_generate_default_answer`, `_calculate_confidence`, `clear_cache`

## server/app/services/rag_patterns/patterns/specialized/coral.py

- Class `ContextManager`: `__init__`, `get_or_create_context`, `get_context`, `add_turn`, `delete_context`, `get_active_conversations`, `get_context_stats`
- Class `HistoryManager`: `__init__`, `get_context_for_generation`, `summarize_context`
- Class `ConversationRetriever`: `__init__`, `retrieve_with_context`
- Class `CORALService`: `__init__`, `process_turn`, `_format_context_for_generation`, `_estimate_coherence`, `get_conversation_context`, `delete_conversation`, `get_active_conversations`

## server/app/services/rag_patterns/patterns/specialized/models.py

- Class `TurnType`:
- Class `ContextPruningStrategy`:
- Class `Turn`: `__post_init__`
- Class `ConversationContext`: `add_turn`, `get_recent_turns`
- Class `CORALResult`:
- Class `ModalityType`:
- Class `VisualContext`:
- Class `TextContext`:
- Class `MultimodalResult`: `total_results`
- Class `REVEALResult`: `is_multimodal`
- Class `FusionConfig`:
- Class `SymbolType`:
- Class `Symbol`:
- Class `CodeContext`:
- Class `CodeAnalysis`:
- Class `CodeRAGResult`:

## server/app/services/rag_patterns/patterns/specialized/reveal.py

- Class `FusionStrategy`:
- Class `VisionEncoder`: `__init__`, `extract_visual_features`, `encode_images`
- Class `MultimodalRetrieval`: `__init__`, `retrieve_multimodal`
- Class `VisualTextFusion`: `__init__`, `fuse_results`, `fuse_hybrid`, `_late_fusion`, `_early_fusion`, `_hybrid_fusion`
- Class `REVEALService`: `__init__`, `query`, `_generate_response`, `_determine_modality_type`, `_calculate_confidence`

## server/app/services/rag_patterns/pipeline/__init__.py


## server/app/services/rag_patterns/pipeline/batch.py

- Class `BatchProcessingResult`: `success_count`, `failure_count`, `success_rate`, `summary`
- Class `BatchParser`: `__init__`, `_get_parser`, `get_supported_extensions`, `is_supported_file`, `filter_supported_files`, `_parse_single_file`, `process_batch`, `process_batch_async`
- Class `BatchProcessor`: `__post_init__`, `_get_batch_parser`, `get_supported_extensions`, `filter_supported_files`, `process_folder`, `process_documents_batch`, `process_documents_batch_async`, `process_documents_with_rag`

## server/app/services/rag_patterns/pipeline/callbacks.py

- Class `ProcessingEvent`: `to_dict`
- Class `ProcessingCallback`: `on_parse_start`, `on_parse_complete`, `on_parse_error`, `on_text_insert_start`, `on_text_insert_complete`, `on_multimodal_start`, `on_multimodal_item_complete`, `on_multimodal_complete`, `on_query_start`, `on_query_complete`, `on_query_error`, `on_document_complete`, `on_document_error`, `on_batch_start`, `on_batch_complete`
- Class `MetricsCallback`: `__init__`, `on_parse_complete`, `on_text_insert_complete`, `on_multimodal_complete`, `on_document_complete`, `on_document_error`, `on_query_complete`, `on_query_error`, `summary`, `reset`
- Class `CallbackManager`: `__init__`, `register`, `unregister`, `enable_event_log`, `event_log`, `clear_event_log`, `dispatch`

## server/app/services/rag_patterns/pipeline/config.py

- Class `RAGConfig`: `storage_dir`, `default_device`, `default_lang`, `__post_init__`, `from_server_settings`, `to_dict`

## server/app/services/rag_patterns/pipeline/parsers.py

- Class `MineruExecutionError`: `__init__`
- Class `BaseParser`: `__init__`, `parse`, `supports_format`, `check_installation`, `get_file_extension`, `convert_office_to_pdf`, `convert_text_to_pdf`, `convert_image_format`
- Class `MineruParser`: `parse`, `_parse_pdf`, `_parse_image`, `_parse_office_doc`, `_parse_text_file`, `_run_mineru_command`, `_read_output_files`, `supports_format`, `check_installation`
- Class `DoclingParser`: `parse`, `_parse_pdf`, `_parse_office_doc`, `_parse_html`, `_run_docling_command`, `_read_output_files`, `_read_from_block_recursive`, `_read_from_block`, `supports_format`, `check_installation`
- Class `ParserFactory`: `create_parser`, `get_best_parser_for_file`

## server/app/services/rag_patterns/pipeline/pipeline.py

- Function `compute_mdhash_id`
- Class `RAGPipeline`: `__post_init__`, `_get_parser`, `check_parser_installation`, `_get_file_reference`, `_generate_cache_key`, `_generate_content_based_doc_id`, `_get_cached_result`, `_store_cached_result`, `parse_document`, `_create_context_config`, `_create_context_extractor`, `_initialize_processors`, `set_content_source_for_context`, `_ensure_lightrag_initialized`, `aquery`, `aquery_data`, `aquery_with_multimodal`, `aquery_vlm_enhanced`, `_process_image_paths_for_vlm`, `_build_vlm_messages_with_images`, `_call_vlm_with_multimodal_content`, `_process_multimodal_content`, `_process_multimodal_content_individual`, `_process_multimodal_content_batch`, `_process_multimodal_with_lightrag`, `_update_doc_status_with_chunks`, `_mark_multimodal_processing_complete`, `process_document`, `insert_content_list`, `is_document_fully_processed`, `get_document_processing_status`, `get_processor_info`, `finalize_storages`

## server/app/services/rag_patterns/pipeline/processors.py

- Function `compute_hash_id`
- Class `ContextConfig`: `__post_init__`
- Class `ContextExtractor`: `__init__`, `extract_context`, `_extract_from_content_list`, `_extract_page_context`, `_extract_chunk_context`, `_extract_text_from_item`, `_extract_from_dict_source`, `_extract_from_text_source`, `_extract_from_text_chunks`, `_truncate_context`
- Class `BaseModalProcessor`: `__init__`, `set_content_source`, `_get_context_for_item`, `process`, `supports_type`, `_encode_image_to_base64`, `_robust_json_parse`, `_extract_all_json_candidates`, `_try_parse_json`, `_basic_json_cleanup`, `_progressive_quote_fix`, `_extract_fields_with_regex`, `_parse_response`
- Class `ImageModalProcessor`: `process`, `supports_type`, `format_chunk`
- Class `TableModalProcessor`: `process`, `supports_type`, `format_chunk`
- Class `EquationModalProcessor`: `process`, `supports_type`, `format_chunk`
- Class `GenericModalProcessor`: `process`, `supports_type`, `format_chunk`
- Class `ProcessorFactory`: `create_processor`, `create_all_processors`, `get_processor_for_content`

## server/app/services/rag_patterns/pipeline/prompt_manager.py

- Class `PromptManager`: `__init__`, `register_language`, `switch_language`, `get_current_language`
- Function `initialize_prompts`

## server/app/services/rag_patterns/pipeline/prompts.py

- Class `PromptRegistry`: `__init__`, `swap`, `snapshot`, `__getitem__`, `__setitem__`, `__delitem__`, `__contains__`, `__iter__`, `__len__`, `get`, `keys`, `items`, `values`, `__repr__`

## server/app/services/rag_patterns/pipeline/resilience.py

- Function `retry`
- Function `async_retry`
- Class `CircuitBreaker`: `__init__`, `state`, `record_success`, `record_failure`, `_acquire_permission`, `__call__`, `async_call`

## server/app/services/rag_patterns/pipeline/types.py

- Class `DocStatus`:
- Class `ContentType`:
- Class `ParserType`:
- Class `ParseMethod`:
- Class `ProcessingResult`:
- Class `ModalContent`:
- Class `BatchProcessingResult`:

## server/app/services/rag_patterns/pipeline/utils.py

- Function `_collect_item_text`
- Function `separate_content`
- Function `insert_text_content`
- Function `_persist_explicit_source_path`
- Function `insert_text_content_with_multimodal_content`
- Function `get_processor_for_type`
- Function `get_processor_supports`
- Function `encode_image_to_base64`
- Function `validate_image_file`
- Function `get_image_mime_type`
- Function `compute_mdhash_id`
- Function `compute_file_hash`
- Function `get_file_extension`
- Function `get_file_basename`
- Function `ensure_directory`
- Function `is_supported_document`
- Function `truncate_text`
- Function `clean_text`
- Function `count_tokens_approximate`
- Function `format_table_body`

## server/app/services/search/__init__.py


## server/app/services/search/graph_evidence_service.py

- Class `GraphEvidenceResolver`: `resolve`, `_extract_document_id`, `_best_chunk_match`, `_content_similarity`

## server/app/services/search/hybrid_retriever_service.py

- Static method `HybridRetriever._preserve_native_result`: keep an eligible requested native modality within the existing top-k after fusion/reranking.
- Static method `HybridRetriever._preserve_text_anchor`: without cross-encoder reranking or a required native modality, retain one canonical text result ranked in the top three by both sparse and vector channels when native assets occupy all slots. Keep the same top-k and preserve the sole image/table result.

- Class `ExpandedQuery`:
- Class `QueryExpander`: `__init__`, `_detect_language`, `expand_with_hyde`
- Class `BM25Result`:
- Class `BM25Index`: `__init__`, `_get_tokenizer`, `tokenize`, `search`, `_fts_websearch_query`, `_search_postgres_fts`, `_search_python`, `_get_chunks`
- Class `HybridResult`:
- Class `HybridRetriever`: `__init__`, `_init_query_expander`, `retrieve`, `_consume_background_graph_result`, `_track_background_graph_task`, `drain_background_graph_tasks`, `retrieve_intersection`, `_rerank_results`, `_preserve_lexical_results`, `_graph_search`, `_vector_search`, `_bm25_search`, `_reciprocal_rank_fusion`, `to_retrieval_results`, `_candidate_pool_size`

## server/app/services/search/multimodal_retriever_service.py

- Class `NativeMultimodalResult`:
- Function `_split_markdown_row`
- Function `_is_markdown_separator`
- Function `build_table_profile`
- Class `MultimodalRetriever`: `__init__`, `_query_vector`, `search`, `search_visual`, `search_tables`

## server/app/services/search/query_rewriter_service.py

- Class `RewriteStrategy`:
- Class `RewriteResult`:
- Class `QueryRewriterService`: `__init__`, `_detect_language`, `rewrite`, `_rewrite_multi_query`, `_rewrite_step_back`, `_rewrite_hyde`, `_rewrite_decompose`, `_rewrite_all`, `_parse_lines`

## server/app/services/search/rag_cache_service.py

- Class `RAGCache`: `initialize`, `get`, `set`, `clear`, `get_status`

## server/app/services/search/search_cache_service.py

- Class `SearchCache`: `__init__`, `_make_key`, `get`, `set`, `invalidate`, `clear_all`
- Function `get_search_cache`

## server/app/services/search/timeline_service.py

- Class `TimelineItem`: `__init__`
- Class `TimelineService`: `__init__`, `get_timeline`, `_get_chunk`

## server/app/services/study/__init__.py

- Function `__getattr__`
- Function `__dir__`

## server/app/services/study/document_file_repository.py

- Function `answer_file_unavailable`
- Function `stage_answer_document`
- Function `stage_document`
- Function `_documents`
- Function `export_source`
- Function `validate_file_source`
- Function `validate_actor_file_source`
- Function `list_generated_files`

## server/app/services/study/document_files.py

- Class `DocumentFile`:
- Class `Block`:
- Function `filename_for`
- Function `requested_file`
- Function `content_hash`
- Function `blocks_from_markdown`
- Function `_table`
- Function `_safe_cell`
- Function `_font`
- Function `render_document`
- Function `_render_document`

## server/app/services/study/internal_research.py

- Function `dto`
- Function `owned`
- Function `validate_evidence`
- Function `create`
- Function `collect`
- Function `report`
- Function `act`
- Function `export`

## server/app/services/study/notebook_artifacts.py

- Function `reference`
- Function `markdown`

## server/app/services/study/notebook_assistant_service.py

- Class `NotebookAssistantError`: `__init__`
- Function `digest`
- Function `request_hash`
- Class `SavedNotebookTurn`: `saved_event`, `metadata`
- Class `NotebookAssistantService`: `__init__`, `check_cancelled`, `authorize`, `_write_lock`, `_read_lock`, `_page_lock`, `_thread`, `_receipt`, `_check_revision`, `admit`, `_messages`, `_source_context`, `_turn_context`, `_validate_sources`, `_validate_context_images`, `_turns`, `_context`, `_validate_context_sources`, `history`, `reset`, `_guardrails`, `_require_safe`, `_prompt`, `send`

## server/app/services/study/notebook_context.py

- Function `summary_entries`
- Function `turn_digest`
- Function `summary_item`
- Function `advance_summary`

## server/app/services/study/notebook_edit_contract.py

- Function `apply_notebook_edit`

## server/app/services/study/notebook_evidence.py

- Function `validate_selection`
- Function `retrieve_sources`
- Function `source_prompt`
- Function `evidence_receipt`
- Function `validate_receipt`
- Function `context_evidence`

## server/app/services/study/notebook_page_state.py

- Function `locate_anchor`
- Class `NotebookPageService`: `state`, `promote`, `anchors`, `anchor`

## server/app/services/study/notebook_vision.py

- Function `image_url`
- Function `observe`

## server/app/services/study/notebook_workspace.py

- Function `thread_dto`
- Function `proposal_dto`
- Class `NotebookWorkspaceService`: `_saved_page`, `threads`, `create_thread`, `_live_turn`, `proposals`, `suggest`, `resolve`

## server/app/services/study/scoped_sources.py

- Function `digest`
- Function `access`
- Function `snapshot`

## server/app/services/study/study_ai_scope.py

- Function `study_user_ai_scope`

## server/app/services/study/study_artifact_export_service.py

- Class `StudyArtifactExport`:
- Class `StudyArtifactExportService`: `__init__`, `render`, `cache_key`, `_render_podcast`, `_render_lesson_video`, `_lesson_timing_target`, `_validate_lesson_video`, `_podcast_duration_range`, `_audio_seconds`, `_pace_audio`, `_synthesize`, `_concat_audio`, `_render_video_segment`, `_concat_video`, `_run_ffmpeg`, `_plain_speech_text`, `_narration_parts`, `_image_extension`

## server/app/services/study/study_asset_policy.py

- Function `owns_artifact_asset`

## server/app/services/study/study_lesson_frames.py

- Function `_font`
- Function `_lines`
- Function `_write`
- Function `_encode`
- Function `render_scene_card`
- Function `render_narration_frame`

## server/app/services/study/study_lesson_shots.py

- Function `lesson_shot_counts`
- Function `narration_parts`

## server/app/services/study/study_lesson_slide.py

- Function `_normalized`
- Function `slide_text_candidates`
- Function `resolve_slide_spec`
- Function `validate_slide_spec`
- Function `_font`
- Function `_wrap`
- Function `_text`
- Function `render_lesson_slide`

## server/app/services/study/study_practice_service.py

- Class `StudyPracticeService`: `__init__`, `_record_learning_observation`, `create_quiz`, `create_flashcards`, `validate_comparison_sources`, `generate_artifact`, `_generate_comparison_content`, `_render_comparison_json`, `_generate_lesson_content`, `list_quizzes`, `list_flashcards`, `get_quiz`, `get_flashcards`, `record_quiz_attempt`, `update_flashcard_status`, `reset_flashcards`, `delete_quiz`, `delete_flashcards`, `ai_edit_text`, `_build_context`, `_collect_source_chunks`, `_generate_quiz_questions`, `_generate_flashcards`, `_normalize_output_language`, `_build_system_prompt`, `_build_user_message`, `_call_llm`, `_clean_generated_markdown`, `_normalize_artifact_markdown`, `_content_sections`, `_labeled_fields`, `_split_checklist_items`, `_split_plan_check_items`, `_build_render_payload`, `_parse_json_object`, `_normalize_questions`, `_normalize_cards`, `_sentences`, `_fallback_questions`, `_fallback_cards`, `_concept`

## server/app/services/study/study_quality_service.py

- Class `StudyQualityReport`: `to_dict`
- Class `StudyArtifactQualityService`: `narration_matches_language`, `scene_text_matches_language`, `validate`, `_validate_quiz`, `_validate_flashcards`, `_validate_markdown`, `_validate_render_contract`, `_report`, `_evidence_map`, `_evidence_score`, `_markdown_sections`, `_tokens`, `_normalize`

## server/app/services/study/study_transformation_service.py

- Class `StudyRunCapacityError`:
- Class `StudyTransformationService`: `__init__`, `create_run`, `enqueue`, `dispatch_pending`, `get_run`, `list_runs`, `cancel`, `retry`, `delete_run`, `execute`, `mark_failed`, `_generate`, `_attach_runtime_metadata`, `_repair_five_min_lesson`, `_repair_source_translation`, `_record_event`, `_check_not_canceled`, `_delete_generated`, `_store_checkpoint`, `_clear_checkpoint`, `_load_checkpoint`, `_generated_text`, `_run_semantic_quality`, `_review_source_support`, `_semantic_failures`, `_citation_map`, `_validate_documents`, `_request_fingerprint`, `_check_replayed_request`, `_find_idempotent`, `_enforce_capacity`, `_get_any_run`, `_result_reference`, `_safe_error`
- Function `transformation_run_payload`

## server/app/services/study/study_visual_service.py

- Class `StudyImageQuotaError`:
- Class `StudyVisualService`: `__init__`, `prepare_lesson_visuals`, `_validated_plan_prefix`, `_parse_visual_plan`, `generate_lesson_shot`, `_shot_revision`, `_shot_response`, `generate_lesson_scene`, `image_quality_is_current`, `_reference_edit_fidelity`, `_check_image_text`, `scene_image_prompt`, `scene_hash`, `_response`

## server/app/services/tools/__init__.py

- Function `__getattr__`
- Function `__dir__`

## server/app/services/tools/function_calling_service.py

- Function `_workspace_allows_tools`
- Class `FunctionCallingService`: `__init__`, `_validated_call`, `_select_tool_calls`, `_select_tool_call`, `should_use_function_calling`, `process_question`

## server/app/services/tools/function_registry.py

- Class `FunctionStatus`:
- Class `FunctionParameter`:
- Class `FunctionDefinition`: `to_openai_schema`, `to_claude_schema`
- Class `FunctionCall`:
- Class `FunctionCallResult`:
- Class `FunctionRegistry`: `__init__`, `register`, `register_decorator`, `unregister`, `get_function`, `list_functions`, `get_schemas_for_provider`, `execute`, `execute_sequential`, `_add_to_history`, `get_call_history`, `clear_history`
- Function `get_function_registry`
- Function `register_builtin_functions`
- Function `_builtin_calculate`
- Function `_builtin_get_current_time`
- Function `_builtin_format_text`

## server/app/services/tools/study_tool_routes.py

- Function `normalize_tool_text`
- Function `tool_request_language`
- Function `_is_negated_or_explanatory`
- Function `match_study_artifact_requests`
- Function `match_study_artifact_request`
- Function `is_study_artifact_request`

## server/app/services/tools/tool_presentation.py

- Function `study_title`
- Function `_safe_text`
- Function `_number`
- Function `_file_type_label`
- Function `_size_label`
- Function `format_tool_batch_answer`
- Function `format_tool_answer`

## server/app/services/tools/tools_service_v2.py

- Function `normalize_document_search_text`
- Function `_normalized_sql_text`
- Function `_search_terms`
- Class `CountDocumentsInput`:
- Class `CountDocumentsOutput`:
- Class `ListDocumentsInput`:
- Class `DocumentInfo`:
- Class `ListDocumentsOutput`:
- Class `SearchDocumentsInput`:
- Class `GetDocumentInfoInput`:
- Class `GetDocumentChunksInput`:
- Class `SearchDocumentContentInput`:
- Class `RecentDocumentsInput`:
- Class `DocumentStatsInput`:
- Class `CreateQuizInput`:
- Class `CreateFlashcardsInput`:
- Class `CreateStudyArtifactInput`:
- Class `ToolsServiceV2`: `__init__`, `_get_models`, `_count_chunks_for_document`, `_document_to_info`, `_find_document`, `count_documents`, `_document_query`, `list_document_records`, `list_documents`, `search_documents`, `get_document_info`, `get_recent_documents`, `get_document_stats`, `get_storage_usage`, `get_chat_statistics`, `get_most_cited_documents`, `_chunk_citation`, `get_document_chunks`, `search_document_content`, `create_quiz`, `create_flashcards`, `create_study_artifact`
- Function `get_tools_definitions`
- Function `execute_tool`

## server/app/storage/__init__.py


## server/app/storage/object_store.py

- Class `ObjectStoreError`:
- Class `LocalFileStore`: `__init__`, `_get_path`, `upload`, `download`, `download_to_file`, `delete`, `exists`
- Class `ObjectStore`: `__init__`, `_init_storage`, `client`, `ensure_bucket`, `upload`, `download`, `download_to_file`, `delete`, `exists`, `get_presigned_url`, `get_presigned_upload_url`, `generate_key`, `compute_checksum`

## server/app/utils/__init__.py


## server/app/utils/time.py

- Function `utc_now`

## server/app/utils/validation.py

- Class `FileValidationError`:
- Function `get_file_extension`
- Function `validate_file_type`
- Function `validate_file_size`
- Function `_sniff_mime_type`
- Function `detect_mime_type`
- Function `get_document_type`
- Function `validate_file`
- Function `validate_file_content`
- Class `SecurityViolation`:
- Class `PIIMatch`:
- Class `ValidationResult`:
- Function `detect_sql_injection`
- Function `detect_prompt_injection`
- Function `detect_and_mask_pii`
- Function `validate_text_input`

## server/alembic/__init__.py


## server/alembic/env.py

- Function `run_migrations_offline`
- Function `run_migrations_online`

## server/alembic/versions/20261125_notebook_artifact_proposals.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/20261125_notebook_page_state.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/29309ad81fea_increase_document_processing_step_.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/5da3eb5bca07_initial_schema.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/798aaed39fa5_add_pgvector_extension_and_embedding_.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/__init__.py


## server/alembic/versions/add_agent_appearance.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_agent_markdown_skills.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_agent_recovery_lease_and_idempotency.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_agent_run_response_message.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_agent_team_task_store.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_agentic_workflow_tables.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_central_execution_telemetry.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_chunk_fts_index.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_chunk_provenance_metadata.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_citation_position.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_conversation_agent_groups.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_document_categories.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_dynamic_agent_definitions.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_google_auth_user_fields.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_graph_chunk_mappings.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_graph_publication_fence.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_ingestion_product_guards.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_learner_decision_models.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_learning_observation_source_index.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_learning_planner.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_memori_fact_localization_and_graph_links.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_memori_pending_facts.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_memori_pin_state.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_memori_prefs_attrs.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_memori_tables.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_memori_type_fields.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_message_metadata.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_message_updated_at.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_native_multimodal_index.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_notebook_assistant.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_notebook_evidence.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_notebook_threads_proposals.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_notifications.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_personal_preferences.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_processing_progress.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_reviewed_agent_memory.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_rolling_conversation_summaries.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_scoped_memory_notebook_context.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_study_artifacts.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_study_practice_tables.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_temporal_fields.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_transformation_job_runtime.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_user_admin_and_message_audit.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/add_workspace_tool_policy.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/align_model_schema_quality_gate.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/cdaba46904f0_add_chunk_metadata_fields.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/merge_agents_personal_preferences.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/remove_document_tags.py

- Function `upgrade`
- Function `downgrade`

## server/alembic/versions/scope_memori_entities_by_workspace.py

- Function `upgrade`
- Function `downgrade`

## fe/src/App.tsx


## fe/src/components/agents/ActorWaitReply.tsx


## fe/src/components/agents/AgentActionsMenu.tsx


## fe/src/components/agents/AgentAppearanceEditor.tsx


## fe/src/components/agents/AgentAvatar.tsx


## fe/src/components/agents/AgentFileDownload.tsx


## fe/src/components/agents/AgentFilesPopover.tsx


## fe/src/components/agents/AgentGroupPanel.tsx


## fe/src/components/agents/AgentManager.tsx


## fe/src/components/agents/AgentMemoryPanel.tsx


## fe/src/components/agents/AgentMemoryRecall.tsx


## fe/src/components/agents/AgentMention.tsx


## fe/src/components/agents/AgentMultiSelect.tsx


## fe/src/components/agents/AgentProfilePanel.tsx


## fe/src/components/agents/AgentReplies.tsx


## fe/src/components/agents/AgentReplyMetadata.tsx


## fe/src/components/agents/AgentResources.tsx


## fe/src/components/agents/AgentRuntimeMenu.tsx


## fe/src/components/agents/AgentSidebar.tsx


## fe/src/components/agents/ChatAgentPicker.tsx


## fe/src/components/agents/ContextUsageSummary.tsx


## fe/src/components/agents/GroupAnswerPin.tsx


## fe/src/components/agents/GroupTasksPanel.tsx


## fe/src/components/agents/GroupThinking.tsx


## fe/src/components/auth/ForgotPasswordForm.tsx


## fe/src/components/auth/OtpVerificationModal.tsx


## fe/src/components/auth/ProtectedRoute.tsx


## fe/src/components/auth/RegisterForm.tsx


## fe/src/components/chat/AgentTracePanel.tsx


## fe/src/components/chat/AnswerActions.tsx


## fe/src/components/chat/ChatSidePanel.tsx


## fe/src/components/chat/ChatTurnNotice.tsx


## fe/src/components/chat/CitationModal.tsx


## fe/src/components/chat/CollapsibleCitations.tsx


## fe/src/components/chat/CompletedAnswerActions.tsx


## fe/src/components/chat/DocumentExportMenu.tsx


## fe/src/components/chat/FeedbackButtons.tsx


## fe/src/components/chat/FloatingChatBubble.tsx


## fe/src/components/chat/GeneratedFilesPanel.tsx


## fe/src/components/chat/InlineCitation.tsx


## fe/src/components/chat/LearningDecisionCard.tsx


## fe/src/components/chat/MessageContent.tsx


## fe/src/components/chat/SpeakerButton.tsx


## fe/src/components/chat/ToolEvidencePopover.tsx


## fe/src/components/chat/VoiceMicButton.tsx


## fe/src/components/common/DocumentViewer.tsx


## fe/src/components/common/ImageLightbox.tsx


## fe/src/components/common/Toast.tsx


## fe/src/components/deeptutor/AppFrame.tsx


## fe/src/components/deeptutor/ChatComposer.tsx


## fe/src/components/deeptutor/ConversationTimeline.tsx


## fe/src/components/deeptutor/LearningCard.tsx


## fe/src/components/deeptutor/NoteDocument.tsx


## fe/src/components/deeptutor/workspace.module.css


## fe/src/components/layout/Header.tsx


## fe/src/components/layout/Sidebar.tsx


## fe/src/components/layout/WorkspaceDialogs.tsx


## fe/src/components/learning/LearnerAnalysis.tsx


## fe/src/components/learning/LearningGoalSettings.tsx


## fe/src/components/learning/LearningItemActions.tsx


## fe/src/components/learning/LearningJourney.tsx


## fe/src/components/learning/learningPlanner.css


## fe/src/components/learning/LearningPlanner.tsx


## fe/src/components/learning/LearningProfile.tsx


## fe/src/components/memori/MemoryGraph.tsx


## fe/src/components/memori/memoryPanel.css


## fe/src/components/memori/MemorySidebar.tsx


## fe/src/components/notebook/NoteAppearancePicker.tsx


## fe/src/components/notebook/notebook.css


## fe/src/components/notebook/NotebookNotes.tsx


## fe/src/components/notebook/NotebookRecordActions.tsx


## fe/src/components/notebook/notebookSidebar.css


## fe/src/components/notebook/NotebookSidebar.tsx


## fe/src/components/notebook/NoteCompanion.tsx


## fe/src/components/notebook/NoteInsertMenu.tsx


## fe/src/components/notebook/NotePageEditor.tsx


## fe/src/components/notebook/NoteStudyTasks.tsx


## fe/src/components/notebook/NoteThreadAnchor.tsx


## fe/src/components/notebook/upstreamAdapter.tsx


## fe/src/components/search/ProgressiveSearchUI.tsx


## fe/src/components/settings/AccountSettings.tsx


## fe/src/components/settings/AIExecutionDiagnostics.tsx


## fe/src/components/settings/AppearanceSettings.tsx


## fe/src/components/settings/execution-diagnostics.css


## fe/src/components/settings/NotificationBell.tsx


## fe/src/components/settings/NotificationSettings.tsx


## fe/src/components/settings/PersonalDisplay.tsx


## fe/src/components/settings/settings.css


## fe/src/components/settings/WebResearchStatus.tsx


## fe/src/components/settings/WorkspaceSettings.tsx


## fe/src/components/study/artifactViewer.css


## fe/src/components/study/ArtifactViewer.tsx


## fe/src/components/study/LearningArtifactPractice.tsx


## fe/src/components/study/LearningReviewPanel.tsx


## fe/src/components/study/StudyResultTabs.tsx


## fe/src/components/study/StudyRunStatusCard.tsx


## fe/src/components/ui/accordion.tsx


## fe/src/components/ui/alert-dialog.tsx


## fe/src/components/ui/alert.tsx


## fe/src/components/ui/aspect-ratio.tsx


## fe/src/components/ui/avatar.tsx


## fe/src/components/ui/badge.tsx


## fe/src/components/ui/breadcrumb.tsx


## fe/src/components/ui/button.tsx


## fe/src/components/ui/calendar.tsx


## fe/src/components/ui/card.tsx


## fe/src/components/ui/carousel.tsx


## fe/src/components/ui/chart.tsx


## fe/src/components/ui/checkbox.tsx


## fe/src/components/ui/collapsible.tsx


## fe/src/components/ui/command.tsx


## fe/src/components/ui/context-menu.tsx


## fe/src/components/ui/dialog.tsx


## fe/src/components/ui/drawer.tsx


## fe/src/components/ui/dropdown-menu.tsx


## fe/src/components/ui/form.tsx


## fe/src/components/ui/hover-card.tsx


## fe/src/components/ui/input-otp.tsx


## fe/src/components/ui/input.tsx


## fe/src/components/ui/label.tsx


## fe/src/components/ui/menubar.tsx


## fe/src/components/ui/navigation-menu.tsx


## fe/src/components/ui/pagination.tsx


## fe/src/components/ui/popover.tsx


## fe/src/components/ui/progress.tsx


## fe/src/components/ui/radio-group.tsx


## fe/src/components/ui/resizable.tsx


## fe/src/components/ui/scroll-area.tsx


## fe/src/components/ui/select.tsx


## fe/src/components/ui/separator.tsx


## fe/src/components/ui/sheet.tsx


## fe/src/components/ui/sidebar.tsx


## fe/src/components/ui/skeleton.tsx


## fe/src/components/ui/slider.tsx


## fe/src/components/ui/sonner.tsx


## fe/src/components/ui/switch.tsx


## fe/src/components/ui/table.tsx


## fe/src/components/ui/tabs.tsx


## fe/src/components/ui/textarea.tsx


## fe/src/components/ui/toast.tsx


## fe/src/components/ui/toaster.tsx


## fe/src/components/ui/toggle-group.tsx


## fe/src/components/ui/toggle.tsx


## fe/src/components/ui/tooltip.tsx


## fe/src/components/ui/use-toast.ts


## fe/src/components/workspace/EmptyWorkspace.tsx


## fe/src/components/workspace/JumpToDialog.tsx


## fe/src/components/workspace/ReaderPane.tsx


## fe/src/components/workspace/SourceExplorer.tsx


## fe/src/components/workspace/SourceLibrary.tsx


## fe/src/components/workspace/StudyDock.tsx


## fe/src/components/workspace/WorkspaceContext.tsx


## fe/src/components/workspace/WorkspaceShell.tsx


## fe/src/hooks/use-mobile.tsx


## fe/src/hooks/use-toast.ts


## fe/src/hooks/useToastQueue.ts


## fe/src/hooks/useVoiceRecorder.ts


## fe/src/index.css


## fe/src/lib/actorWait.ts


## fe/src/lib/agentActivity.ts


## fe/src/lib/agentFiles.ts


## fe/src/lib/agentIdentity.ts


## fe/src/lib/agentsApi.ts


## fe/src/lib/agentTargetStorage.ts


## fe/src/lib/answerActions.ts


## fe/src/lib/api.ts


## fe/src/lib/auth.tsx


## fe/src/lib/authSessionStorage.ts


## fe/src/lib/authStore.ts


## fe/src/lib/chatTurnControl.ts


## fe/src/lib/executionDiagnostics.ts


## fe/src/lib/generatedFiles.ts


## fe/src/lib/groupTasks.ts


## fe/src/lib/hooks/useConversationActions.ts


## fe/src/lib/hooks/useConversations.ts


## fe/src/lib/hooks/useMessages.ts


## fe/src/lib/i18n/index.tsx


## fe/src/lib/i18n/translations/en.ts


## fe/src/lib/i18n/translations/vi.ts


## fe/src/lib/installSessionBoundary.ts


## fe/src/lib/learnerProfileAnalysis.ts


## fe/src/lib/learningLibrary.ts


## fe/src/lib/learningPlanner.ts


## fe/src/lib/learningProgress.ts


## fe/src/lib/learningTabs.ts


## fe/src/lib/memoryGraph.ts


## fe/src/lib/modelDisplay.ts


## fe/src/lib/multilingualSpeech.ts


## fe/src/lib/noteAppearance.ts


## fe/src/lib/notebookAssistant.ts


## fe/src/lib/notebookChatDraft.ts


## fe/src/lib/notebookEdits.ts


## fe/src/lib/notebookFileImport.ts


## fe/src/lib/notebookImport.ts


## fe/src/lib/notebookMarkdown.ts


## fe/src/lib/notebookStudy.ts


## fe/src/lib/notebookWord.worker.ts


## fe/src/lib/personalPreferences.ts


## fe/src/lib/providerStatus.ts


## fe/src/lib/queryClient.ts


## fe/src/lib/resourceAccess.ts


## fe/src/lib/sessionScope.ts


## fe/src/lib/sourceLibrary.ts


## fe/src/lib/sourcePolicy.ts


## fe/src/lib/studyTaskCatalog.ts


## fe/src/lib/surfaceCapabilities.ts


## fe/src/lib/utils.ts


## fe/src/lib/workspaceModel.ts


## fe/src/lib/workspaceStudy.ts


## fe/src/main.tsx


## fe/src/pages/NotFound.tsx


## fe/src/routes/AgentDetail.tsx


## fe/src/routes/agents.css


## fe/src/routes/Agents.tsx


## fe/src/routes/AIConfig.tsx


## fe/src/routes/Analytics.tsx


## fe/src/routes/AuthCallback.tsx


## fe/src/routes/Chat.tsx


## fe/src/routes/KnowledgeBase.tsx


## fe/src/routes/learning.css


## fe/src/routes/Learning.tsx


## fe/src/routes/Login.tsx


## fe/src/routes/Notebook.tsx


## fe/src/routes/Settings.tsx


## fe/src/routes/Transformations.tsx


## fe/src/routes/Users.tsx


## fe/src/stores/bubbleStore.ts


## fe/src/stores/chatStore.ts


## fe/src/stores/transformationsStore.ts


## fe/src/types/memori.ts


## fe/src/types.ts


## fe/src/utils/citationParser.ts


## fe/src/utils/error.ts


## fe/src/utils/file.ts


## fe/src/utils/sourceUrls.ts


## fe/src/vite-env.d.ts


## fe/src/workspace.css
