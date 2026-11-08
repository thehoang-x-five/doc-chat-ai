# TARGET: Từ điển schema đề xuất

**CHƯA TRIỂN KHAI.** Đây không phải metadata ORM hiện hành.

Giữ cột hiện hành và cộng delta đề xuất. Khóa unique / FK ghép có danh sách riêng.

## agent_decisions

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `run_id` | `UUID` | False | False | agent_runs.id |
| `step_id` | `UUID` | False | True | agent_steps.id |
| `decision_type` | `VARCHAR(50)` | False | False | - |
| `options_json` | `JSONB` | False | False | - |
| `selected_option` | `VARCHAR(50)` | False | False | - |
| `rationale_summary` | `TEXT` | False | False | - |
| `confidence` | `FLOAT` | False | False | - |
| `evidence_ids` | `ARRAY` | False | False | - |
| `approval_required` | `BOOLEAN` | False | False | - |
| `status` | `VARCHAR(30)` | False | False | - |
| `idempotency_key` | `VARCHAR(64)` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[['idempotency_key']]`.

## agent_evidence

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `run_id` | `UUID` | False | False | agent_runs.id |
| `source_type` | `VARCHAR(30)` | False | False | - |
| `modality` | `VARCHAR(20)` | False | False | - |
| `document_id` | `UUID` | False | True | documents.id |
| `chunk_id` | `UUID` | False | True | chunks.id |
| `artifact_id` | `UUID` | False | True | - |
| `title` | `VARCHAR(500)` | False | False | - |
| `excerpt` | `TEXT` | False | False | - |
| `locator_json` | `JSONB` | False | False | - |
| `retrieval_score` | `FLOAT` | False | False | - |
| `rerank_score` | `FLOAT` | False | True | - |
| `provenance_json` | `JSONB` | False | False | - |
| `content_hash` | `VARCHAR(64)` | False | False | - |
| `access_scope` | `VARCHAR(160)` | False | False | - |
| `tool_name` | `VARCHAR(120)` | False | False | - |
| `tool_version` | `VARCHAR(50)` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[]`.

## agent_runs

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `user_id` | `UUID` | False | False | users.id |
| `conversation_id` | `UUID` | False | True | conversations.id |
| `request_message_id` | `UUID` | False | True | messages.id |
| `response_message_id` | `UUID` | False | True | messages.id |
| `goal` | `TEXT` | False | False | - |
| `route` | `VARCHAR(30)` | False | False | - |
| `variant` | `VARCHAR(20)` | False | False | - |
| `status` | `VARCHAR(30)` | False | False | - |
| `workflow_version` | `VARCHAR(100)` | False | False | - |
| `state_version` | `INTEGER` | False | False | - |
| `event_sequence` | `INTEGER` | False | False | - |
| `state_json` | `JSONB` | False | False | - |
| `plan_json` | `JSONB` | False | False | - |
| `budget_json` | `JSONB` | False | False | - |
| `provenance_json` | `JSONB` | False | False | - |
| `trace_id` | `VARCHAR(100)` | False | True | - |
| `error_code` | `VARCHAR(100)` | False | True | - |
| `recovery_lease_owner` | `VARCHAR(160)` | False | True | - |
| `recovery_lease_token` | `UUID` | False | True | - |
| `recovery_lease_expires_at` | `DATETIME` | False | True | - |
| `recovery_heartbeat_at` | `DATETIME` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | False | - |
| `completed_at` | `DATETIME` | False | True | - |

Unique keys: `[['response_message_id']]`.

## agent_steps

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `run_id` | `UUID` | False | False | agent_runs.id |
| `step_key` | `VARCHAR(160)` | False | False | - |
| `sequence` | `INTEGER` | False | False | - |
| `agent` | `VARCHAR(100)` | False | False | - |
| `objective` | `TEXT` | False | False | - |
| `status` | `VARCHAR(30)` | False | False | - |
| `attempt` | `INTEGER` | False | False | - |
| `input_summary` | `TEXT` | False | True | - |
| `output_summary` | `TEXT` | False | True | - |
| `confidence` | `FLOAT` | False | True | - |
| `provider_used` | `VARCHAR(50)` | False | True | - |
| `model_used` | `VARCHAR(160)` | False | True | - |
| `input_tokens` | `INTEGER` | False | False | - |
| `output_tokens` | `INTEGER` | False | False | - |
| `cost_usd` | `NUMERIC(12, 6)` | False | False | - |
| `retry_count` | `INTEGER` | False | False | - |
| `lease_owner` | `VARCHAR(160)` | False | True | - |
| `lease_token` | `UUID` | False | True | - |
| `lease_expires_at` | `DATETIME` | False | True | - |
| `heartbeat_at` | `DATETIME` | False | True | - |
| `error_code` | `VARCHAR(100)` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |
| `started_at` | `DATETIME` | False | True | - |
| `completed_at` | `DATETIME` | False | True | - |

Unique keys: `[['attempt', 'run_id', 'step_key']]`.

## agent_tool_calls

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `run_id` | `UUID` | False | False | agent_runs.id |
| `step_id` | `UUID` | False | False | agent_steps.id |
| `tool_name` | `VARCHAR(120)` | False | False | - |
| `tool_version` | `VARCHAR(50)` | False | False | - |
| `risk` | `VARCHAR(30)` | False | False | - |
| `normalized_input_hash` | `VARCHAR(64)` | False | False | - |
| `input_json` | `JSONB` | False | False | - |
| `output_summary` | `TEXT` | False | True | - |
| `status` | `VARCHAR(30)` | False | False | - |
| `latency_ms` | `INTEGER` | False | False | - |
| `input_tokens` | `INTEGER` | False | False | - |
| `output_tokens` | `INTEGER` | False | False | - |
| `cost_usd` | `NUMERIC(12, 6)` | False | False | - |
| `idempotency_key` | `VARCHAR(64)` | False | False | - |
| `error_code` | `VARCHAR(100)` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |
| `completed_at` | `DATETIME` | False | True | - |

Unique keys: `[['idempotency_key']]`.

## ai_usage

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `job_id` | `UUID` | False | True | jobs.id |
| `message_id` | `UUID` | False | True | messages.id |
| `provider` | `VARCHAR(50)` | False | False | - |
| `model` | `VARCHAR(100)` | False | False | - |
| `tokens_in` | `INTEGER` | False | False | - |
| `tokens_out` | `INTEGER` | False | False | - |
| `cost_usd` | `NUMERIC(12, 6)` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[]`.

## chunk_embeddings

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `chunk_id` | `UUID` | False | False | chunks.id |
| `embedding_model_id` | `UUID` | False | False | embedding_models.id |
| `created_at` | `DATETIME` | False | False | - |
| `embedding` | `VECTOR(768)` | False | False | - |

Unique keys: `[['chunk_id', 'embedding_model_id']]`.

## chunks

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `document_version_id` | `UUID` | False | False | document_versions.id |
| `chunk_index` | `INTEGER` | False | False | - |
| `content` | `TEXT` | False | True | - |
| `token_count` | `INTEGER` | False | True | - |
| `page_start` | `INTEGER` | False | True | - |
| `page_end` | `INTEGER` | False | True | - |
| `bbox_json` | `JSONB` | False | True | - |
| `section_title` | `VARCHAR(500)` | False | True | - |
| `section_path` | `JSONB` | False | True | - |
| `timestamp_start` | `FLOAT` | False | True | - |
| `timestamp_end` | `FLOAT` | False | True | - |
| `parser` | `VARCHAR(100)` | False | True | - |
| `source_metadata` | `JSONB` | False | True | - |
| `hash` | `VARCHAR(64)` | False | True | - |
| `chunk_type` | `VARCHAR(50)` | False | True | - |
| `entities` | `ARRAY` | False | True | - |
| `topics` | `ARRAY` | False | True | - |
| `summary` | `VARCHAR(500)` | False | True | - |
| `importance_score` | `FLOAT` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |
| `embedding` | `VECTOR(768)` | False | True | - |

Unique keys: `[['chunk_index', 'document_version_id']]`.

## citations

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `message_id` | `UUID` | False | False | messages.id |
| `chunk_id` | `UUID` | False | False | chunks.id |
| `score` | `FLOAT` | False | False | - |
| `position` | `INTEGER` | False | False | - |
| `quote` | `TEXT` | False | True | - |
| `page` | `INTEGER` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[]`.

## conversation_summaries

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `conversation_id` | `UUID` | False | False | conversations.id |
| `summary_text` | `TEXT` | False | False | - |
| `messages_summarized` | `INTEGER` | False | False | - |
| `version` | `INTEGER` | False | False | - |
| `parent_version` | `INTEGER` | False | True | - |
| `is_latest` | `BOOLEAN` | False | False | - |
| `summary_type` | `VARCHAR(50)` | False | False | - |
| `token_count` | `INTEGER` | False | True | - |
| `meta_json` | `JSONB` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[['conversation_id', 'version']]`.

## conversations

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `title` | `VARCHAR(500)` | False | True | - |
| `created_by` | `UUID` | False | True | users.id |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |
| `deleted_at` | `DATETIME` | False | True | - |
| `is_pinned` | `BOOLEAN` | False | False | - |
| `is_archived` | `BOOLEAN` | False | False | - |
| `note` | `TEXT` | False | True | - |

Unique keys: `[]`.

## document_categories

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `name` | `VARCHAR(255)` | False | False | - |
| `slug` | `VARCHAR(255)` | False | False | - |
| `description` | `TEXT` | False | True | - |
| `content_summary` | `TEXT` | False | True | - |
| `keywords` | `ARRAY` | False | True | - |
| `icon` | `VARCHAR(50)` | False | True | - |
| `color` | `VARCHAR(20)` | False | True | - |
| `display_order` | `INTEGER` | False | False | - |
| `is_auto_generated` | `BOOLEAN` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[['slug', 'workspace_id']]`.

## document_index_capabilities

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `document_version_id` | `UUID` | False | False | document_versions.id |
| `capability` | `VARCHAR(30)` | False | False | - |
| `status` | `VARCHAR(30)` | False | False | - |
| `model_name` | `VARCHAR(255)` | False | True | - |
| `item_count` | `INTEGER` | False | False | - |
| `error_code` | `VARCHAR(100)` | False | True | - |
| `details_json` | `JSONB` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | False | - |

Unique keys: `[['capability', 'document_version_id']]`.

## document_versions

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `document_id` | `UUID` | False | False | documents.id |
| `version` | `INTEGER` | False | False | - |
| `original_file_key` | `VARCHAR(500)` | False | False | - |
| `mime_type` | `VARCHAR(100)` | False | True | - |
| `size_bytes` | `BIGINT` | False | True | - |
| `checksum_sha256` | `VARCHAR(64)` | False | True | - |
| `parser` | `VARCHAR(50)` | False | False | - |
| `parse_method` | `VARCHAR(20)` | False | False | - |
| `language_detected` | `VARCHAR(10)` | False | True | - |
| `page_count` | `INTEGER` | False | True | - |
| `extracted_text_key` | `VARCHAR(500)` | False | True | - |
| `extracted_md_key` | `VARCHAR(500)` | False | True | - |
| `structured_json_key` | `VARCHAR(500)` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[['document_id', 'version']]`.

## documents

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `category_id` | `UUID` | False | True | document_categories.id |
| `title` | `VARCHAR(500)` | False | False | - |
| `doc_type` | `VARCHAR(50)` | False | False | - |
| `source` | `VARCHAR(50)` | False | False | - |
| `status` | `VARCHAR(20)` | False | False | - |
| `content_checksum_sha256` | `VARCHAR(64)` | False | True | - |
| `processing_progress` | `INTEGER` | False | False | - |
| `processing_step` | `VARCHAR(500)` | False | True | - |
| `content_summary` | `TEXT` | False | True | - |
| `main_headings` | `ARRAY` | False | True | - |
| `created_by` | `UUID` | False | True | users.id |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[]`.

## embedding_models

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `name` | `VARCHAR(255)` | False | False | - |
| `provider` | `VARCHAR(50)` | False | False | - |
| `dimension` | `INTEGER` | False | False | - |
| `is_active` | `BOOLEAN` | False | False | - |
| `is_default` | `BOOLEAN` | False | False | - |
| `config_json` | `JSONB` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[['name']]`.

## extraction_results

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `template_id` | `UUID` | False | False | extraction_templates.id |
| `document_id` | `UUID` | False | False | documents.id |
| `fields_json` | `JSONB` | False | False | - |
| `overall_confidence` | `FLOAT` | False | False | - |
| `fields_extracted` | `INTEGER` | False | False | - |
| `fields_failed` | `INTEGER` | False | False | - |
| `fields_need_review` | `INTEGER` | False | False | - |
| `created_by` | `UUID` | False | True | users.id |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[]`.

## extraction_templates

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `name` | `VARCHAR(200)` | False | False | - |
| `description` | `TEXT` | False | True | - |
| `fields_json` | `JSONB` | False | False | - |
| `created_by` | `UUID` | False | True | users.id |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[]`.

## function_calls

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `message_id` | `UUID` | False | True | messages.id |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `function_name` | `VARCHAR(255)` | False | False | - |
| `arguments` | `JSONB` | False | False | - |
| `result` | `JSONB` | False | True | - |
| `status` | `VARCHAR(50)` | False | False | - |
| `error_message` | `TEXT` | False | True | - |
| `execution_time_ms` | `INTEGER` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[]`.

## graph_chunk_mappings

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `document_id` | `UUID` | False | False | documents.id |
| `document_version_id` | `UUID` | False | False | document_versions.id |
| `chunk_id` | `UUID` | False | False | chunks.id |
| `lightrag_chunk_id` | `VARCHAR(255)` | False | False | - |
| `source_path` | `VARCHAR(500)` | False | True | - |
| `match_score` | `FLOAT` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[['lightrag_chunk_id', 'workspace_id']]`.

## human_approvals

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `run_id` | `UUID` | False | False | agent_runs.id |
| `decision_id` | `UUID` | False | False | agent_decisions.id |
| `requested_action` | `TEXT` | False | False | - |
| `status` | `VARCHAR(30)` | False | False | - |
| `resolved_by` | `UUID` | False | True | users.id |
| `execution_job_id` | `UUID` | False | True | jobs.id |
| `comment` | `TEXT` | False | True | - |
| `requested_at` | `DATETIME` | False | False | - |
| `resolved_at` | `DATETIME` | False | True | - |

Unique keys: `[]`.

## jobs

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `created_by` | `UUID` | False | True | users.id |
| `document_version_id` | `UUID` | False | True | document_versions.id |
| `type` | `VARCHAR(20)` | False | False | - |
| `status` | `VARCHAR(20)` | False | False | - |
| `progress` | `INTEGER` | False | False | - |
| `step` | `VARCHAR(100)` | False | False | - |
| `error_message` | `TEXT` | False | True | - |
| `config_json` | `JSONB` | False | True | - |
| `result_json` | `JSONB` | False | True | - |
| `runtime_metadata_json` | `JSONB` | False | True | - |
| `idempotency_key` | `VARCHAR(100)` | False | True | - |
| `celery_task_id` | `VARCHAR(100)` | False | True | - |
| `attempt` | `INTEGER` | False | False | - |
| `max_attempts` | `INTEGER` | False | False | - |
| `started_at` | `DATETIME` | False | True | - |
| `finished_at` | `DATETIME` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[['created_by', 'idempotency_key', 'workspace_id']]`.

## learner_mastery

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `user_id` | `UUID` | False | False | users.id |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `concept_id` | `UUID` | False | False | learning_concepts.id |
| `mastery` | `FLOAT` | False | False | - |
| `confidence` | `FLOAT` | False | False | - |
| `attempts_count` | `INTEGER` | False | False | - |
| `correct_count` | `INTEGER` | False | False | - |
| `last_observed_at` | `DATETIME` | False | True | - |
| `next_review_at` | `DATETIME` | False | True | - |
| `algorithm_version` | `VARCHAR(100)` | False | False | - |
| `source_summary_json` | `JSONB` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[['concept_id', 'user_id', 'workspace_id']]`.

## learning_concepts

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `concept_key` | `VARCHAR(160)` | False | False | - |
| `title` | `VARCHAR(500)` | False | False | - |
| `description` | `TEXT` | False | True | - |
| `metadata_json` | `JSONB` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[['concept_key', 'workspace_id']]`.

## learning_goals

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `user_id` | `UUID` | False | False | users.id |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `title` | `VARCHAR(500)` | False | False | - |
| `target_at` | `DATETIME` | False | True | - |
| `available_minutes_per_day` | `INTEGER` | False | True | - |
| `status` | `VARCHAR(30)` | False | False | - |
| `constraints_json` | `JSONB` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[]`.

## learning_observations

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `user_id` | `UUID` | False | False | users.id |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `concept_id` | `UUID` | False | True | learning_concepts.id |
| `source_type` | `VARCHAR(50)` | False | False | - |
| `source_id` | `UUID` | False | True | - |
| `idempotency_key` | `VARCHAR(180)` | False | True | - |
| `score` | `FLOAT` | False | False | - |
| `weight` | `FLOAT` | False | False | - |
| `evidence_json` | `JSONB` | False | False | - |
| `metadata_json` | `JSONB` | False | False | - |
| `observed_at` | `DATETIME` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[]`.

## memori_conversation_messages

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `INTEGER` | True | False | - |
| `conversation_id` | `INTEGER` | False | False | memori_conversations.id |
| `role` | `VARCHAR(50)` | False | False | - |
| `message_type` | `VARCHAR(50)` | False | True | - |
| `content` | `TEXT` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[]`.

## memori_conversations

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `INTEGER` | True | False | - |
| `session_id` | `INTEGER` | False | False | memori_sessions.id |
| `conversation_id` | `UUID` | False | True | conversations.id |
| `summary` | `TEXT` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[]`.

## memori_entities

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `INTEGER` | True | False | - |
| `external_id` | `VARCHAR(255)` | False | False | - |
| `workspace_id` | `UUID` | False | True | workspaces.id |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[['external_id', 'workspace_id']]`.

## memori_entity_attributes

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `INTEGER` | True | False | - |
| `entity_id` | `INTEGER` | False | False | memori_entities.id |
| `category` | `VARCHAR(100)` | False | False | - |
| `attribute_key` | `VARCHAR(100)` | False | False | - |
| `attribute_value` | `TEXT` | False | False | - |
| `importance_score` | `FLOAT` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[]`.

## memori_entity_facts

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `INTEGER` | True | False | - |
| `entity_id` | `INTEGER` | False | False | memori_entities.id |
| `content` | `TEXT` | False | False | - |
| `content_vi` | `TEXT` | False | True | - |
| `content_en` | `TEXT` | False | True | - |
| `source_language` | `VARCHAR(10)` | False | True | - |
| `content_embedding` | `BLOB` | False | True | - |
| `conversation_id` | `UUID` | False | True | conversations.id |
| `memory_type` | `VARCHAR(50)` | False | False | - |
| `source_type` | `VARCHAR(50)` | False | False | - |
| `importance_score` | `FLOAT` | False | False | - |
| `is_pinned` | `BOOLEAN` | False | False | - |
| `importance_before_pin` | `FLOAT` | False | True | - |
| `last_accessed_at` | `DATETIME` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[]`.

## memori_entity_preferences

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `INTEGER` | True | False | - |
| `entity_id` | `INTEGER` | False | False | memori_entities.id |
| `category` | `VARCHAR(100)` | False | False | - |
| `preference_key` | `VARCHAR(100)` | False | False | - |
| `preference_value` | `TEXT` | False | False | - |
| `importance_score` | `FLOAT` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[]`.

## memori_fact_graph_links

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `fact_id` | `INTEGER` | True | False | memori_entity_facts.id |
| `graph_id` | `INTEGER` | True | False | memori_knowledge_graph.id |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[]`.

## memori_knowledge_graph

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `INTEGER` | True | False | - |
| `entity_id` | `INTEGER` | False | False | memori_entities.id |
| `subject_name` | `VARCHAR(255)` | False | False | - |
| `subject_type` | `VARCHAR(100)` | False | True | - |
| `predicate` | `VARCHAR(255)` | False | False | - |
| `object_name` | `VARCHAR(255)` | False | False | - |
| `object_type` | `VARCHAR(100)` | False | True | - |
| `conversation_id` | `UUID` | False | True | conversations.id |
| `memory_type` | `VARCHAR(50)` | False | False | - |
| `source_type` | `VARCHAR(50)` | False | False | - |
| `confidence` | `FLOAT` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |
| `valid_at` | `DATETIME` | False | True | - |
| `invalid_at` | `DATETIME` | False | True | - |
| `expired_at` | `DATETIME` | False | True | - |

Unique keys: `[]`.

## memori_pending_facts

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `INTEGER` | True | False | - |
| `entity_id` | `INTEGER` | False | False | memori_entities.id |
| `conversation_id` | `UUID` | False | True | conversations.id |
| `content` | `TEXT` | False | False | - |
| `content_vi` | `TEXT` | False | True | - |
| `content_en` | `TEXT` | False | True | - |
| `source_language` | `VARCHAR(10)` | False | True | - |
| `content_hash` | `VARCHAR(64)` | False | False | - |
| `importance_score` | `FLOAT` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[['content_hash', 'entity_id']]`.

## memori_process_attributes

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `INTEGER` | True | False | - |
| `process_id` | `INTEGER` | False | False | memori_processes.id |
| `content` | `TEXT` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[]`.

## memori_processes

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `INTEGER` | True | False | - |
| `external_id` | `VARCHAR(255)` | False | False | - |
| `workspace_id` | `UUID` | False | True | workspaces.id |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[['external_id']]`.

## memori_sessions

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `INTEGER` | True | False | - |
| `uuid` | `VARCHAR(255)` | False | False | - |
| `entity_id` | `INTEGER` | False | True | memori_entities.id |
| `process_id` | `INTEGER` | False | True | memori_processes.id |
| `workspace_id` | `UUID` | False | True | workspaces.id |
| `created_at` | `DATETIME` | False | False | - |
| `last_activity_at` | `DATETIME` | False | False | - |

Unique keys: `[['uuid']]`.

## messages

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `conversation_id` | `UUID` | False | False | conversations.id |
| `role` | `VARCHAR(20)` | False | False | - |
| `content` | `TEXT` | False | False | - |
| `provider` | `VARCHAR(50)` | False | True | - |
| `model` | `VARCHAR(100)` | False | True | - |
| `prompt_tokens` | `INTEGER` | False | True | - |
| `completion_tokens` | `INTEGER` | False | True | - |
| `latency_ms` | `INTEGER` | False | True | - |
| `policy_mode` | `VARCHAR(20)` | False | True | - |
| `best_retrieval_score` | `FLOAT` | False | True | - |
| `fallback_used` | `BOOLEAN` | False | False | - |
| `attached_image` | `TEXT` | False | True | - |
| `metadata` | `JSONB` | False | True | - |
| `created_by` | `UUID` | False | True | users.id |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[]`.

## meta_pattern_usage

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `trace_id` | `VARCHAR(100)` | False | False | - |
| `meta_pattern_id` | `VARCHAR(100)` | False | False | rag_pattern_catalog.pattern_key |
| `query_text` | `TEXT` | False | False | - |
| `patterns_executed` | `ARRAY` | False | False | - |
| `success` | `BOOLEAN` | False | False | - |
| `total_latency_ms` | `FLOAT` | False | False | - |
| `total_cost` | `FLOAT` | False | False | - |
| `confidence` | `FLOAT` | False | False | - |
| `node_metrics_json` | `JSONB` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id, rag_execution_traces.workspace_id |
| `execution_id` | `UUID` | False | False | rag_execution_traces.id |

Unique keys: `[['id', 'execution_id', 'workspace_id']]`.

## multimodal_asset_embeddings

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `asset_id` | `UUID` | False | False | multimodal_assets.id |
| `model_name` | `VARCHAR(255)` | False | False | - |
| `native_dimension` | `INTEGER` | False | False | - |
| `storage_dimension` | `INTEGER` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |
| `embedding` | `VECTOR(768)` | False | False | - |

Unique keys: `[['asset_id', 'model_name']]`.

## multimodal_assets

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `document_version_id` | `UUID` | False | False | document_versions.id |
| `parent_chunk_id` | `UUID` | False | False | chunks.id |
| `asset_key` | `VARCHAR(160)` | False | False | - |
| `modality` | `VARCHAR(20)` | False | False | - |
| `object_key` | `VARCHAR(500)` | False | True | - |
| `mime_type` | `VARCHAR(100)` | False | True | - |
| `search_text` | `TEXT` | False | False | - |
| `locator_json` | `JSONB` | False | False | - |
| `source_metadata` | `JSONB` | False | False | - |
| `content_hash` | `VARCHAR(64)` | False | False | - |
| `status` | `VARCHAR(20)` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[['asset_key', 'document_version_id']]`.

## notifications

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `recipient_user_id` | `UUID` | False | False | users.id |
| `sender_user_id` | `UUID` | False | True | users.id |
| `title` | `VARCHAR(255)` | False | False | - |
| `message` | `TEXT` | False | False | - |
| `type` | `VARCHAR(50)` | False | False | - |
| `severity` | `VARCHAR(20)` | False | False | - |
| `action_url` | `VARCHAR(500)` | False | True | - |
| `is_read` | `BOOLEAN` | False | False | - |
| `read_at` | `DATETIME` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[]`.

## pattern_feedback

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `trace_id` | `VARCHAR(100)` | False | False | - |
| `query_text` | `TEXT` | False | False | - |
| `pattern_used` | `VARCHAR(100)` | False | False | rag_pattern_catalog.pattern_key |
| `query_type` | `VARCHAR(50)` | False | False | - |
| `feedback_type` | `VARCHAR(20)` | False | False | - |
| `rating` | `INTEGER` | False | True | - |
| `comment` | `TEXT` | False | True | - |
| `issue_type` | `VARCHAR(50)` | False | True | - |
| `response_text` | `TEXT` | False | True | - |
| `edited_response` | `TEXT` | False | True | - |
| `metadata_json` | `JSONB` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id, rag_execution_traces.workspace_id |
| `execution_id` | `UUID` | False | False | rag_execution_traces.id |
| `created_by` | `UUID` | False | False | users.id |
| `idempotency_key` | `VARCHAR(100)` | False | False | - |

Unique keys: `[['workspace_id', 'created_by', 'idempotency_key']]`.

## pattern_metrics

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `pattern_name` | `VARCHAR(100)` | False | False | rag_pattern_catalog.pattern_key |
| `query_type` | `VARCHAR(50)` | False | False | - |
| `avg_latency_ms` | `FLOAT` | False | False | - |
| `p50_latency_ms` | `FLOAT` | False | False | - |
| `p95_latency_ms` | `FLOAT` | False | False | - |
| `p99_latency_ms` | `FLOAT` | False | False | - |
| `avg_confidence` | `FLOAT` | False | False | - |
| `success_rate` | `FLOAT` | False | False | - |
| `avg_cost` | `FLOAT` | False | False | - |
| `total_cost` | `FLOAT` | False | False | - |
| `sample_size` | `INTEGER` | False | False | - |
| `time_window_start` | `DATETIME` | False | False | - |
| `time_window_end` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id |

Unique keys: `[['workspace_id', 'pattern_name', 'query_type', 'time_window_start'], ['id', 'workspace_id', 'pattern_name']]`.

## refresh_tokens

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `user_id` | `UUID` | False | False | users.id |
| `token_hash` | `VARCHAR(255)` | False | False | - |
| `expires_at` | `DATETIME` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |
| `revoked_at` | `DATETIME` | False | True | - |
| `ip_address` | `VARCHAR(45)` | False | True | - |

Unique keys: `[]`.

## routing_adjustments

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `adjustment_id` | `VARCHAR(100)` | False | False | - |
| `pattern_name` | `VARCHAR(100)` | False | False | rag_pattern_catalog.pattern_key, pattern_metrics.pattern_name |
| `query_type` | `VARCHAR(50)` | False | False | - |
| `old_priority` | `FLOAT` | False | False | - |
| `new_priority` | `FLOAT` | False | False | - |
| `reason` | `TEXT` | False | False | - |
| `confidence` | `FLOAT` | False | False | - |
| `status` | `VARCHAR(20)` | False | False | - |
| `test_percentage` | `FLOAT` | False | False | - |
| `test_start_date` | `DATETIME` | False | True | - |
| `test_end_date` | `DATETIME` | False | True | - |
| `test_results_json` | `JSONB` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id, pattern_metrics.workspace_id |
| `source_metric_id` | `UUID` | False | True | pattern_metrics.id |
| `approved_by` | `UUID` | False | True | users.id |

Unique keys: `[['adjustment_id']]`.

## study_artifacts

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `created_by` | `UUID` | False | True | users.id |
| `artifact_type` | `VARCHAR(80)` | False | False | - |
| `title` | `VARCHAR(500)` | False | False | - |
| `content_markdown` | `TEXT` | False | False | - |
| `source_mode` | `VARCHAR(50)` | False | False | - |
| `document_ids` | `ARRAY` | False | True | - |
| `source_chunks_json` | `JSONB` | False | True | - |
| `meta_json` | `JSONB` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[]`.

## study_flashcard_decks

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `created_by` | `UUID` | False | True | users.id |
| `title` | `VARCHAR(500)` | False | False | - |
| `source_mode` | `VARCHAR(50)` | False | False | - |
| `document_ids` | `ARRAY` | False | True | - |
| `cards_json` | `JSONB` | False | False | - |
| `source_chunks_json` | `JSONB` | False | True | - |
| `meta_json` | `JSONB` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[]`.

## study_quiz_sets

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `created_by` | `UUID` | False | True | users.id |
| `title` | `VARCHAR(500)` | False | False | - |
| `source_mode` | `VARCHAR(50)` | False | False | - |
| `document_ids` | `ARRAY` | False | True | - |
| `questions_json` | `JSONB` | False | False | - |
| `source_chunks_json` | `JSONB` | False | True | - |
| `best_score` | `INTEGER` | False | True | - |
| `last_score` | `INTEGER` | False | True | - |
| `last_total` | `INTEGER` | False | True | - |
| `meta_json` | `JSONB` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[]`.

## study_recommendations

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `run_id` | `UUID` | False | True | agent_runs.id |
| `decision_id` | `UUID` | False | True | agent_decisions.id |
| `user_id` | `UUID` | False | False | users.id |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `action_type` | `VARCHAR(60)` | False | False | - |
| `title` | `VARCHAR(500)` | False | False | - |
| `rationale_summary` | `TEXT` | False | False | - |
| `confidence` | `FLOAT` | False | False | - |
| `priority_score` | `FLOAT` | False | False | - |
| `expected_benefit` | `FLOAT` | False | False | - |
| `estimated_minutes` | `INTEGER` | False | False | - |
| `difficulty` | `VARCHAR(30)` | False | False | - |
| `evidence_ids` | `ARRAY` | False | False | - |
| `alternatives_json` | `JSONB` | False | False | - |
| `approval_required` | `BOOLEAN` | False | False | - |
| `status` | `VARCHAR(30)` | False | False | - |
| `algorithm_version` | `VARCHAR(100)` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |

Unique keys: `[]`.

## summaries

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `document_ids` | `ARRAY` | False | False | - |
| `audience` | `VARCHAR(20)` | False | False | - |
| `format` | `VARCHAR(20)` | False | False | - |
| `language` | `VARCHAR(10)` | False | False | - |
| `content` | `TEXT` | False | False | - |
| `citations_json` | `JSONB` | False | True | - |
| `word_count` | `INTEGER` | False | False | - |
| `focus_topics` | `ARRAY` | False | True | - |
| `created_by` | `UUID` | False | True | users.id |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[]`.

## users

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `email` | `VARCHAR(255)` | False | False | - |
| `password_hash` | `VARCHAR(255)` | False | False | - |
| `full_name` | `VARCHAR(255)` | False | True | - |
| `google_id` | `VARCHAR(255)` | False | True | - |
| `avatar_url` | `VARCHAR(500)` | False | True | - |
| `role_global` | `VARCHAR(50)` | False | False | - |
| `is_active` | `BOOLEAN` | False | False | - |
| `email_verified_at` | `DATETIME` | False | True | - |
| `created_by` | `UUID` | False | True | users.id |
| `created_at` | `DATETIME` | False | False | - |
| `updated_at` | `DATETIME` | False | True | - |
| `last_login_at` | `DATETIME` | False | True | - |

Unique keys: `[['email'], ['google_id']]`.

## workflow_outbox

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `event_id` | `UUID` | True | False | - |
| `aggregate_type` | `VARCHAR(50)` | False | False | - |
| `aggregate_id` | `UUID` | False | False | - |
| `run_id` | `UUID` | False | False | agent_runs.id |
| `step_id` | `UUID` | False | True | agent_steps.id |
| `event_type` | `VARCHAR(60)` | False | False | - |
| `schema_version` | `VARCHAR(50)` | False | False | - |
| `sequence` | `INTEGER` | False | False | - |
| `payload_json` | `JSONB` | False | False | - |
| `status` | `VARCHAR(30)` | False | False | - |
| `attempts` | `INTEGER` | False | False | - |
| `available_at` | `DATETIME` | False | False | - |
| `published_at` | `DATETIME` | False | True | - |
| `last_error` | `TEXT` | False | True | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[['run_id', 'sequence']]`.

## workspace_graph_publications

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `workspace_id` | `UUID` | True | False | workspaces.id |
| `status` | `VARCHAR(20)` | False | False | - |
| `publishing_job_id` | `UUID` | False | True | jobs.id |
| `last_error` | `TEXT` | False | True | - |
| `started_at` | `DATETIME` | False | True | - |
| `updated_at` | `DATETIME` | False | False | - |

Unique keys: `[]`.

## workspace_users

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `workspace_id` | `UUID` | True | False | workspaces.id |
| `user_id` | `UUID` | True | False | users.id |
| `role` | `VARCHAR(20)` | False | False | - |
| `joined_at` | `DATETIME` | False | False | - |

Unique keys: `[]`.

## workspaces

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `name` | `VARCHAR(255)` | False | False | - |
| `owner_id` | `UUID` | False | False | users.id |
| `plan` | `VARCHAR(50)` | False | False | - |
| `answer_policy` | `VARCHAR(20)` | False | False | - |
| `evidence_threshold` | `FLOAT` | False | False | - |
| `allow_function_calling` | `BOOLEAN` | False | False | - |
| `created_at` | `DATETIME` | False | False | - |

Unique keys: `[]`.

## rag_pattern_catalog

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `pattern_key` | `VARCHAR(100)` | True | False | - |
| `kind` | `VARCHAR(20)` | False | False | - |
| `description` | `TEXT` | False | True | - |
| `active` | `BOOLEAN` | False | False | - |

Unique keys: `[]`.

## rag_execution_traces

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `id` | `UUID` | True | False | - |
| `trace_key` | `VARCHAR(100)` | False | False | - |
| `workspace_id` | `UUID` | False | False | workspaces.id |
| `user_id` | `UUID` | False | False | users.id |
| `conversation_id` | `UUID` | False | True | conversations.id |
| `request_message_id` | `UUID` | False | True | messages.id |
| `response_message_id` | `UUID` | False | True | messages.id |
| `agent_run_id` | `UUID` | False | True | agent_runs.id |
| `request_kind` | `VARCHAR(30)` | False | False | - |
| `status` | `VARCHAR(30)` | False | False | - |
| `started_at` | `DATETIME` | False | False | - |
| `completed_at` | `DATETIME` | False | True | - |
| `latency_ms` | `FLOAT` | False | True | - |
| `input_tokens` | `INTEGER` | False | True | - |
| `output_tokens` | `INTEGER` | False | True | - |
| `cost_value` | `NUMERIC` | False | True | - |
| `cost_basis` | `VARCHAR(20)` | False | False | - |
| `metadata_json` | `JSONB` | False | True | - |

Unique keys: `[['trace_key'], ['id', 'workspace_id']]`.

## rag_pattern_execution_steps

| Cột | Kiểu | PK | NULL | FK |
|---|---|---|---|---|
| `execution_id` | `UUID` | True | False | rag_execution_traces.id, meta_pattern_usage.execution_id |
| `workspace_id` | `UUID` | False | False | rag_execution_traces.workspace_id, meta_pattern_usage.workspace_id |
| `sequence` | `INTEGER` | True | False | - |
| `pattern_key` | `VARCHAR(100)` | False | False | rag_pattern_catalog.pattern_key |
| `meta_usage_id` | `UUID` | False | True | meta_pattern_usage.id |
| `status` | `VARCHAR(30)` | False | False | - |
| `latency_ms` | `FLOAT` | False | True | - |
| `metrics_json` | `JSONB` | False | True | - |

Unique keys: `[]`.

## FK hiện có và đề xuất

| Bảng con / cột | Bảng cha / cột | Mới? | ON DELETE |
|---|---|---|---|
| agent_decisions (run_id) | agent_runs (id) | False | CASCADE |
| agent_decisions (step_id) | agent_steps (id) | False | SET NULL |
| agent_evidence (chunk_id) | chunks (id) | False | SET NULL |
| agent_evidence (document_id) | documents (id) | False | SET NULL |
| agent_evidence (run_id) | agent_runs (id) | False | CASCADE |
| agent_runs (conversation_id) | conversations (id) | False | SET NULL |
| agent_runs (request_message_id) | messages (id) | False | SET NULL |
| agent_runs (response_message_id) | messages (id) | False | SET NULL |
| agent_runs (user_id) | users (id) | False | CASCADE |
| agent_runs (workspace_id) | workspaces (id) | False | CASCADE |
| agent_steps (run_id) | agent_runs (id) | False | CASCADE |
| agent_tool_calls (run_id) | agent_runs (id) | False | CASCADE |
| agent_tool_calls (step_id) | agent_steps (id) | False | CASCADE |
| ai_usage (job_id) | jobs (id) | False | SET NULL |
| ai_usage (message_id) | messages (id) | False | SET NULL |
| ai_usage (workspace_id) | workspaces (id) | False | CASCADE |
| chunk_embeddings (chunk_id) | chunks (id) | False | CASCADE |
| chunk_embeddings (embedding_model_id) | embedding_models (id) | False | DB default |
| chunks (document_version_id) | document_versions (id) | False | CASCADE |
| citations (chunk_id) | chunks (id) | False | CASCADE |
| citations (message_id) | messages (id) | False | CASCADE |
| conversation_summaries (conversation_id) | conversations (id) | False | CASCADE |
| conversations (created_by) | users (id) | False | DB default |
| conversations (workspace_id) | workspaces (id) | False | CASCADE |
| document_categories (workspace_id) | workspaces (id) | False | CASCADE |
| document_index_capabilities (document_version_id) | document_versions (id) | False | CASCADE |
| document_versions (document_id) | documents (id) | False | CASCADE |
| documents (category_id) | document_categories (id) | False | SET NULL |
| documents (created_by) | users (id) | False | DB default |
| documents (workspace_id) | workspaces (id) | False | CASCADE |
| extraction_results (created_by) | users (id) | False | DB default |
| extraction_results (document_id) | documents (id) | False | CASCADE |
| extraction_results (template_id) | extraction_templates (id) | False | CASCADE |
| extraction_results (workspace_id) | workspaces (id) | False | CASCADE |
| extraction_templates (created_by) | users (id) | False | DB default |
| extraction_templates (workspace_id) | workspaces (id) | False | CASCADE |
| function_calls (message_id) | messages (id) | False | SET NULL |
| function_calls (workspace_id) | workspaces (id) | False | CASCADE |
| graph_chunk_mappings (chunk_id) | chunks (id) | False | CASCADE |
| graph_chunk_mappings (document_id) | documents (id) | False | CASCADE |
| graph_chunk_mappings (document_version_id) | document_versions (id) | False | CASCADE |
| graph_chunk_mappings (workspace_id) | workspaces (id) | False | CASCADE |
| human_approvals (decision_id) | agent_decisions (id) | False | CASCADE |
| human_approvals (execution_job_id) | jobs (id) | False | SET NULL |
| human_approvals (resolved_by) | users (id) | False | SET NULL |
| human_approvals (run_id) | agent_runs (id) | False | CASCADE |
| jobs (created_by) | users (id) | False | SET NULL |
| jobs (document_version_id) | document_versions (id) | False | SET NULL |
| jobs (workspace_id) | workspaces (id) | False | CASCADE |
| learner_mastery (concept_id) | learning_concepts (id) | False | CASCADE |
| learner_mastery (user_id) | users (id) | False | CASCADE |
| learner_mastery (workspace_id) | workspaces (id) | False | CASCADE |
| learning_concepts (workspace_id) | workspaces (id) | False | CASCADE |
| learning_goals (user_id) | users (id) | False | CASCADE |
| learning_goals (workspace_id) | workspaces (id) | False | CASCADE |
| learning_observations (concept_id) | learning_concepts (id) | False | SET NULL |
| learning_observations (user_id) | users (id) | False | CASCADE |
| learning_observations (workspace_id) | workspaces (id) | False | CASCADE |
| memori_conversation_messages (conversation_id) | memori_conversations (id) | False | CASCADE |
| memori_conversations (conversation_id) | conversations (id) | False | SET NULL |
| memori_conversations (session_id) | memori_sessions (id) | False | CASCADE |
| memori_entities (workspace_id) | workspaces (id) | False | CASCADE |
| memori_entity_attributes (entity_id) | memori_entities (id) | False | CASCADE |
| memori_entity_facts (conversation_id) | conversations (id) | False | SET NULL |
| memori_entity_facts (entity_id) | memori_entities (id) | False | CASCADE |
| memori_entity_preferences (entity_id) | memori_entities (id) | False | CASCADE |
| memori_fact_graph_links (fact_id) | memori_entity_facts (id) | False | CASCADE |
| memori_fact_graph_links (graph_id) | memori_knowledge_graph (id) | False | CASCADE |
| memori_knowledge_graph (conversation_id) | conversations (id) | False | SET NULL |
| memori_knowledge_graph (entity_id) | memori_entities (id) | False | CASCADE |
| memori_pending_facts (conversation_id) | conversations (id) | False | CASCADE |
| memori_pending_facts (entity_id) | memori_entities (id) | False | CASCADE |
| memori_process_attributes (process_id) | memori_processes (id) | False | CASCADE |
| memori_processes (workspace_id) | workspaces (id) | False | CASCADE |
| memori_sessions (entity_id) | memori_entities (id) | False | SET NULL |
| memori_sessions (process_id) | memori_processes (id) | False | SET NULL |
| memori_sessions (workspace_id) | workspaces (id) | False | CASCADE |
| messages (conversation_id) | conversations (id) | False | CASCADE |
| messages (created_by) | users (id) | False | SET NULL |
| multimodal_asset_embeddings (asset_id) | multimodal_assets (id) | False | CASCADE |
| multimodal_assets (document_version_id) | document_versions (id) | False | CASCADE |
| multimodal_assets (parent_chunk_id) | chunks (id) | False | CASCADE |
| notifications (recipient_user_id) | users (id) | False | CASCADE |
| notifications (sender_user_id) | users (id) | False | SET NULL |
| refresh_tokens (user_id) | users (id) | False | CASCADE |
| study_artifacts (created_by) | users (id) | False | SET NULL |
| study_artifacts (workspace_id) | workspaces (id) | False | CASCADE |
| study_flashcard_decks (created_by) | users (id) | False | SET NULL |
| study_flashcard_decks (workspace_id) | workspaces (id) | False | CASCADE |
| study_quiz_sets (created_by) | users (id) | False | SET NULL |
| study_quiz_sets (workspace_id) | workspaces (id) | False | CASCADE |
| study_recommendations (decision_id) | agent_decisions (id) | False | SET NULL |
| study_recommendations (run_id) | agent_runs (id) | False | SET NULL |
| study_recommendations (user_id) | users (id) | False | CASCADE |
| study_recommendations (workspace_id) | workspaces (id) | False | CASCADE |
| summaries (created_by) | users (id) | False | DB default |
| summaries (workspace_id) | workspaces (id) | False | CASCADE |
| users (created_by) | users (id) | False | SET NULL |
| workflow_outbox (run_id) | agent_runs (id) | False | CASCADE |
| workflow_outbox (step_id) | agent_steps (id) | False | SET NULL |
| workspace_graph_publications (publishing_job_id) | jobs (id) | False | SET NULL |
| workspace_graph_publications (workspace_id) | workspaces (id) | False | CASCADE |
| workspace_users (user_id) | users (id) | False | CASCADE |
| workspace_users (workspace_id) | workspaces (id) | False | CASCADE |
| workspaces (owner_id) | users (id) | False | DB default |
| rag_execution_traces (workspace_id) | workspaces (id) | True | CASCADE |
| rag_execution_traces (user_id) | users (id) | True | RESTRICT |
| rag_execution_traces (conversation_id) | conversations (id) | True | SET NULL |
| rag_execution_traces (request_message_id) | messages (id) | True | SET NULL |
| rag_execution_traces (response_message_id) | messages (id) | True | SET NULL |
| rag_execution_traces (agent_run_id) | agent_runs (id) | True | SET NULL |
| pattern_feedback (workspace_id) | workspaces (id) | True | CASCADE |
| pattern_feedback (execution_id, workspace_id) | rag_execution_traces (id, workspace_id) | True | CASCADE |
| pattern_feedback (created_by) | users (id) | True | RESTRICT |
| pattern_feedback (pattern_used) | rag_pattern_catalog (pattern_key) | True | RESTRICT |
| pattern_metrics (workspace_id) | workspaces (id) | True | CASCADE |
| pattern_metrics (pattern_name) | rag_pattern_catalog (pattern_key) | True | RESTRICT |
| routing_adjustments (workspace_id) | workspaces (id) | True | CASCADE |
| routing_adjustments (pattern_name) | rag_pattern_catalog (pattern_key) | True | RESTRICT |
| routing_adjustments (source_metric_id, workspace_id, pattern_name) | pattern_metrics (id, workspace_id, pattern_name) | True | NO ACTION |
| routing_adjustments (approved_by) | users (id) | True | RESTRICT |
| meta_pattern_usage (workspace_id) | workspaces (id) | True | CASCADE |
| meta_pattern_usage (execution_id, workspace_id) | rag_execution_traces (id, workspace_id) | True | CASCADE |
| meta_pattern_usage (meta_pattern_id) | rag_pattern_catalog (pattern_key) | True | RESTRICT |
| rag_pattern_execution_steps (execution_id, workspace_id) | rag_execution_traces (id, workspace_id) | True | CASCADE |
| rag_pattern_execution_steps (pattern_key) | rag_pattern_catalog (pattern_key) | True | RESTRICT |
| rag_pattern_execution_steps (meta_usage_id, execution_id, workspace_id) | meta_pattern_usage (id, execution_id, workspace_id) | True | NO ACTION |
