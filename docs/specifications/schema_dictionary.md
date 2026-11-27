# Database Dictionary

Current SQLAlchemy metadata; JSON fields do not imply extra SQL foreign keys.

## agent_config_revisions

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `agent_id` | `UUID` | False | False | False | agent_definitions.id |
| `workspace_id` | `UUID` | False | False | False | agent_definitions.workspace_id |
| `revision` | `INTEGER` | False | False | False |  |
| `snapshot_json` | `JSONB` | False | False | False |  |
| `created_by` | `UUID` | False | True | False | users.id |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["agent_id", "revision"]]

## agent_decisions

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `run_id` | `UUID` | False | False | False | agent_runs.id |
| `step_id` | `UUID` | False | True | False | agent_steps.id |
| `decision_type` | `VARCHAR(50)` | False | False | False |  |
| `options_json` | `JSONB` | False | False | False |  |
| `selected_option` | `VARCHAR(50)` | False | False | False |  |
| `rationale_summary` | `TEXT` | False | False | False |  |
| `confidence` | `FLOAT` | False | False | False |  |
| `evidence_ids` | `ARRAY` | False | False | False |  |
| `approval_required` | `BOOLEAN` | False | False | False |  |
| `status` | `VARCHAR(30)` | False | False | False |  |
| `idempotency_key` | `VARCHAR(64)` | False | True | True |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["idempotency_key"]]

## agent_definitions

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `owner_id` | `UUID` | False | False | False | users.id |
| `name` | `VARCHAR(100)` | False | False | False |  |
| `description` | `VARCHAR(1000)` | False | False | False |  |
| `icon` | `VARCHAR(30)` | False | False | False |  |
| `appearance_json` | `JSONB` | False | False | False |  |
| `status` | `VARCHAR(20)` | False | False | False |  |
| `current_revision` | `INTEGER` | False | False | False |  |
| `config_json` | `JSONB` | False | False | False |  |
| `cloned_from_id` | `UUID` | False | True | False |  |
| `cloned_from_revision` | `INTEGER` | False | True | False |  |
| `deleted_at` | `DATETIME` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["id", "workspace_id"]]

## agent_evidence

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `run_id` | `UUID` | False | False | False | agent_runs.id |
| `source_type` | `VARCHAR(30)` | False | False | False |  |
| `modality` | `VARCHAR(20)` | False | False | False |  |
| `document_id` | `UUID` | False | True | False | documents.id |
| `chunk_id` | `UUID` | False | True | False | chunks.id |
| `artifact_id` | `UUID` | False | True | False |  |
| `title` | `VARCHAR(500)` | False | False | False |  |
| `excerpt` | `TEXT` | False | False | False |  |
| `locator_json` | `JSONB` | False | False | False |  |
| `retrieval_score` | `FLOAT` | False | False | False |  |
| `rerank_score` | `FLOAT` | False | True | False |  |
| `provenance_json` | `JSONB` | False | False | False |  |
| `content_hash` | `VARCHAR(64)` | False | False | False |  |
| `access_scope` | `VARCHAR(160)` | False | False | False |  |
| `tool_name` | `VARCHAR(120)` | False | False | False |  |
| `tool_version` | `VARCHAR(50)` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## agent_memory_audit

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `entry_id` | `UUID` | False | False | False | agent_memory_entries.id |
| `revision` | `INTEGER` | False | False | False |  |
| `action` | `VARCHAR(20)` | False | False | False |  |
| `content_hash` | `VARCHAR(64)` | False | False | False |  |
| `snapshot_json` | `JSONB` | False | False | False |  |
| `occurred_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["entry_id", "revision"]]

## agent_memory_embeddings

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `entry_id` | `UUID` | True | False | False | agent_memory_entries.id |
| `revision` | `INTEGER` | False | False | False |  |
| `content_hash` | `VARCHAR(64)` | False | False | False |  |
| `model_key` | `VARCHAR(250)` | False | False | False |  |
| `embedding` | `VECTOR(768)` | False | False | False |  |
| `entities_json` | `JSONB` | False | False | False |  |

Primary key: entry_id

Unique constraints: []

## agent_memory_entries

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | agent_definitions.workspace_id, conversations.workspace_id, workspaces.id |
| `owner_id` | `UUID` | False | False | False | users.id |
| `agent_id` | `UUID` | False | True | False | agent_definitions.id |
| `conversation_id` | `UUID` | False | True | False | conversations.id |
| `revision` | `INTEGER` | False | False | False |  |
| `status` | `VARCHAR(20)` | False | False | False |  |
| `content` | `TEXT` | False | False | False |  |
| `content_hash` | `VARCHAR(64)` | False | False | False |  |
| `provenance_json` | `JSONB` | False | False | False |  |
| `expires_at` | `DATETIME` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## agent_runs

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `user_id` | `UUID` | False | False | False | users.id |
| `conversation_id` | `UUID` | False | True | False | conversations.id |
| `request_message_id` | `UUID` | False | True | False | messages.id |
| `response_message_id` | `UUID` | False | True | False | messages.id |
| `goal` | `TEXT` | False | False | False |  |
| `route` | `VARCHAR(30)` | False | False | False |  |
| `variant` | `VARCHAR(20)` | False | False | False |  |
| `status` | `VARCHAR(30)` | False | False | False |  |
| `workflow_version` | `VARCHAR(100)` | False | False | False |  |
| `state_version` | `INTEGER` | False | False | False |  |
| `event_sequence` | `INTEGER` | False | False | False |  |
| `state_json` | `JSONB` | False | False | False |  |
| `plan_json` | `JSONB` | False | False | False |  |
| `budget_json` | `JSONB` | False | False | False |  |
| `provenance_json` | `JSONB` | False | False | False |  |
| `trace_id` | `VARCHAR(100)` | False | True | False |  |
| `error_code` | `VARCHAR(100)` | False | True | False |  |
| `recovery_lease_owner` | `VARCHAR(160)` | False | True | False |  |
| `recovery_lease_token` | `UUID` | False | True | False |  |
| `recovery_lease_expires_at` | `DATETIME` | False | True | False |  |
| `recovery_heartbeat_at` | `DATETIME` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | False | False |  |
| `completed_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: [["response_message_id"]]

## agent_skills

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `owner_id` | `UUID` | False | False | False | users.id |
| `revision` | `INTEGER` | False | False | False |  |
| `markdown` | `TEXT` | False | False | False |  |
| `deleted_at` | `DATETIME` | False | True | False |  |
| `updated_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## agent_steps

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `run_id` | `UUID` | False | False | False | agent_runs.id |
| `step_key` | `VARCHAR(160)` | False | False | False |  |
| `sequence` | `INTEGER` | False | False | False |  |
| `agent` | `VARCHAR(100)` | False | False | False |  |
| `objective` | `TEXT` | False | False | False |  |
| `status` | `VARCHAR(30)` | False | False | False |  |
| `attempt` | `INTEGER` | False | False | False |  |
| `input_summary` | `TEXT` | False | True | False |  |
| `output_summary` | `TEXT` | False | True | False |  |
| `confidence` | `FLOAT` | False | True | False |  |
| `provider_used` | `VARCHAR(50)` | False | True | False |  |
| `model_used` | `VARCHAR(160)` | False | True | False |  |
| `input_tokens` | `INTEGER` | False | False | False |  |
| `output_tokens` | `INTEGER` | False | False | False |  |
| `cost_usd` | `NUMERIC(12, 6)` | False | False | False |  |
| `retry_count` | `INTEGER` | False | False | False |  |
| `lease_owner` | `VARCHAR(160)` | False | True | False |  |
| `lease_token` | `UUID` | False | True | False |  |
| `lease_expires_at` | `DATETIME` | False | True | False |  |
| `heartbeat_at` | `DATETIME` | False | True | False |  |
| `error_code` | `VARCHAR(100)` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `started_at` | `DATETIME` | False | True | False |  |
| `completed_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: [["attempt", "run_id", "step_key"]]

## agent_team_task_attempts

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `task_id` | `UUID` | False | False | False | agent_team_tasks.id |
| `actor_run_id` | `UUID` | False | False | False | agent_runs.id |
| `attempt` | `INTEGER` | False | False | False |  |
| `lease_token` | `UUID` | False | False | True |  |
| `lease_expires_at` | `DATETIME` | False | False | False |  |
| `heartbeat_at` | `DATETIME` | False | False | False |  |
| `status` | `VARCHAR(20)` | False | False | False |  |
| `started_at` | `DATETIME` | False | False | False |  |
| `completed_at` | `DATETIME` | False | True | False |  |
| `error_code` | `VARCHAR(64)` | False | True | False |  |

Primary key: id

Unique constraints: [["actor_run_id"], ["attempt", "task_id"], ["lease_token"]]

## agent_team_tasks

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `root_run_id` | `UUID` | False | False | False | agent_runs.id |
| `task_key` | `VARCHAR(40)` | False | True | False |  |
| `requester_id` | `UUID` | False | False | False |  |
| `requested_assignee_id` | `UUID` | False | True | False |  |
| `assignee_id` | `UUID` | False | True | False |  |
| `title` | `VARCHAR(160)` | False | False | False |  |
| `goal` | `TEXT` | False | False | False |  |
| `expected_output` | `VARCHAR(1000)` | False | False | False |  |
| `depends_on` | `ARRAY` | False | False | False |  |
| `status` | `VARCHAR(20)` | False | False | False |  |
| `phase` | `VARCHAR(24)` | False | False | False |  |
| `reason` | `VARCHAR(64)` | False | True | False |  |
| `result_exchange_id` | `UUID` | False | True | False |  |
| `result_event_id` | `UUID` | False | True | False |  |
| `revision` | `INTEGER` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | False | False |  |
| `completed_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: [["root_run_id", "task_key"]]

## agent_tool_calls

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `run_id` | `UUID` | False | False | False | agent_runs.id |
| `step_id` | `UUID` | False | False | False | agent_steps.id |
| `tool_name` | `VARCHAR(120)` | False | False | False |  |
| `tool_version` | `VARCHAR(50)` | False | False | False |  |
| `risk` | `VARCHAR(30)` | False | False | False |  |
| `normalized_input_hash` | `VARCHAR(64)` | False | False | False |  |
| `input_json` | `JSONB` | False | False | False |  |
| `output_summary` | `TEXT` | False | True | False |  |
| `status` | `VARCHAR(30)` | False | False | False |  |
| `latency_ms` | `INTEGER` | False | False | False |  |
| `input_tokens` | `INTEGER` | False | False | False |  |
| `output_tokens` | `INTEGER` | False | False | False |  |
| `cost_usd` | `NUMERIC(12, 6)` | False | False | False |  |
| `idempotency_key` | `VARCHAR(64)` | False | False | True |  |
| `error_code` | `VARCHAR(100)` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `completed_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: [["idempotency_key"]]

## ai_execution_alerts

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `alert_key` | `VARCHAR(120)` | True | False | False |  |
| `window_start` | `DATETIME` | False | False | False |  |
| `surface` | `VARCHAR(16)` | False | False | False |  |
| `operation` | `VARCHAR(16)` | False | False | False |  |
| `kind` | `VARCHAR(24)` | False | False | False |  |
| `observed` | `FLOAT` | False | False | False |  |
| `threshold` | `FLOAT` | False | False | False |  |
| `sample_count` | `INTEGER` | False | False | False |  |
| `acknowledged_at` | `DATETIME` | False | True | False |  |

Primary key: alert_key

Unique constraints: []

## ai_execution_instances

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `instance_id` | `VARCHAR(32)` | True | False | False |  |
| `last_seen_at` | `DATETIME` | False | False | False |  |
| `queued` | `INTEGER` | False | False | False |  |
| `dropped` | `BIGINT` | False | False | False |  |
| `write_failures` | `BIGINT` | False | False | False |  |

Primary key: instance_id

Unique constraints: []

## ai_execution_maintenance

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `key` | `VARCHAR(16)` | True | False | False |  |
| `updated_at` | `DATETIME` | False | False | False |  |
| `spans_deleted` | `BIGINT` | False | False | False |  |
| `alerts_deleted` | `BIGINT` | False | False | False |  |
| `instances_deleted` | `BIGINT` | False | False | False |  |

Primary key: key

Unique constraints: []

## ai_execution_spans

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `span_id` | `VARCHAR(32)` | True | False | False |  |
| `trace_id` | `VARCHAR(36)` | False | False | False |  |
| `parent_span_id` | `VARCHAR(32)` | False | True | False |  |
| `instance_id` | `VARCHAR(32)` | False | False | False |  |
| `surface` | `VARCHAR(16)` | False | False | False |  |
| `operation` | `VARCHAR(16)` | False | False | False |  |
| `status` | `VARCHAR(16)` | False | False | False |  |
| `error_code` | `VARCHAR(24)` | False | False | False |  |
| `started_at` | `DATETIME` | False | False | False |  |
| `finished_at` | `DATETIME` | False | True | False |  |
| `duration_ms` | `FLOAT` | False | True | False |  |

Primary key: span_id

Unique constraints: []

## ai_usage

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `job_id` | `UUID` | False | True | False | jobs.id |
| `message_id` | `UUID` | False | True | False | messages.id |
| `provider` | `VARCHAR(50)` | False | False | False |  |
| `model` | `VARCHAR(100)` | False | False | False |  |
| `tokens_in` | `INTEGER` | False | False | False |  |
| `tokens_out` | `INTEGER` | False | False | False |  |
| `cost_usd` | `NUMERIC(12, 6)` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## chunk_embeddings

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `chunk_id` | `UUID` | False | False | False | chunks.id |
| `embedding_model_id` | `UUID` | False | False | False | embedding_models.id |
| `created_at` | `DATETIME` | False | False | False |  |
| `embedding` | `VECTOR(768)` | False | False | False |  |

Primary key: id

Unique constraints: [["chunk_id", "embedding_model_id"]]

## chunks

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `document_version_id` | `UUID` | False | False | False | document_versions.id |
| `chunk_index` | `INTEGER` | False | False | False |  |
| `content` | `TEXT` | False | True | False |  |
| `token_count` | `INTEGER` | False | True | False |  |
| `page_start` | `INTEGER` | False | True | False |  |
| `page_end` | `INTEGER` | False | True | False |  |
| `bbox_json` | `JSONB` | False | True | False |  |
| `section_title` | `VARCHAR(500)` | False | True | False |  |
| `section_path` | `JSONB` | False | True | False |  |
| `timestamp_start` | `FLOAT` | False | True | False |  |
| `timestamp_end` | `FLOAT` | False | True | False |  |
| `parser` | `VARCHAR(100)` | False | True | False |  |
| `source_metadata` | `JSONB` | False | True | False |  |
| `hash` | `VARCHAR(64)` | False | True | False |  |
| `chunk_type` | `VARCHAR(50)` | False | True | False |  |
| `entities` | `ARRAY` | False | True | False |  |
| `topics` | `ARRAY` | False | True | False |  |
| `summary` | `VARCHAR(500)` | False | True | False |  |
| `importance_score` | `FLOAT` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `embedding` | `VECTOR(768)` | False | True | False |  |

Primary key: id

Unique constraints: [["chunk_index", "document_version_id"]]

## citations

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `message_id` | `UUID` | False | False | False | messages.id |
| `chunk_id` | `UUID` | False | False | False | chunks.id |
| `score` | `FLOAT` | False | False | False |  |
| `position` | `INTEGER` | False | False | False |  |
| `quote` | `TEXT` | False | True | False |  |
| `page` | `INTEGER` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## conversation_agent_groups

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `conversation_id` | `UUID` | True | False | False | conversations.id |
| `workspace_id` | `UUID` | False | False | False | conversations.workspace_id |
| `owner_id` | `UUID` | False | False | False | users.id |
| `revision` | `INTEGER` | False | False | False |  |
| `config_json` | `JSONB` | False | False | False |  |
| `updated_at` | `DATETIME` | False | False | False |  |

Primary key: conversation_id

Unique constraints: []

## conversation_agent_memberships

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `conversation_id` | `UUID` | False | False | False | conversations.id |
| `agent_id` | `UUID` | False | False | False | agent_definitions.id |
| `workspace_id` | `UUID` | False | False | False | agent_definitions.workspace_id, conversations.workspace_id |
| `status` | `VARCHAR(20)` | False | False | False |  |
| `version` | `INTEGER` | False | False | False |  |
| `added_by` | `UUID` | False | True | False | users.id |
| `added_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["agent_id", "conversation_id"]]

## conversation_summaries

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `conversation_id` | `UUID` | False | False | False | conversations.id |
| `summary_text` | `TEXT` | False | False | False |  |
| `messages_summarized` | `INTEGER` | False | False | False |  |
| `version` | `INTEGER` | False | False | False |  |
| `parent_version` | `INTEGER` | False | True | False |  |
| `is_latest` | `BOOLEAN` | False | False | False |  |
| `summary_type` | `VARCHAR(50)` | False | False | False |  |
| `token_count` | `INTEGER` | False | True | False |  |
| `meta_json` | `JSONB` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["conversation_id", "version"]]

## conversations

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `title` | `VARCHAR(500)` | False | True | False |  |
| `created_by` | `UUID` | False | True | False | users.id |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |
| `deleted_at` | `DATETIME` | False | True | False |  |
| `is_pinned` | `BOOLEAN` | False | False | False |  |
| `is_archived` | `BOOLEAN` | False | False | False |  |
| `note` | `TEXT` | False | True | False |  |

Primary key: id

Unique constraints: [["id", "workspace_id"]]

## document_categories

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `name` | `VARCHAR(255)` | False | False | False |  |
| `slug` | `VARCHAR(255)` | False | False | False |  |
| `description` | `TEXT` | False | True | False |  |
| `content_summary` | `TEXT` | False | True | False |  |
| `keywords` | `ARRAY` | False | True | False |  |
| `icon` | `VARCHAR(50)` | False | True | False |  |
| `color` | `VARCHAR(20)` | False | True | False |  |
| `display_order` | `INTEGER` | False | False | False |  |
| `is_auto_generated` | `BOOLEAN` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: [["slug", "workspace_id"]]

## document_index_capabilities

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `document_version_id` | `UUID` | False | False | False | document_versions.id |
| `capability` | `VARCHAR(30)` | False | False | False |  |
| `status` | `VARCHAR(30)` | False | False | False |  |
| `model_name` | `VARCHAR(255)` | False | True | False |  |
| `item_count` | `INTEGER` | False | False | False |  |
| `error_code` | `VARCHAR(100)` | False | True | False |  |
| `details_json` | `JSONB` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["capability", "document_version_id"]]

## document_versions

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `document_id` | `UUID` | False | False | False | documents.id |
| `version` | `INTEGER` | False | False | False |  |
| `original_file_key` | `VARCHAR(500)` | False | False | False |  |
| `mime_type` | `VARCHAR(100)` | False | True | False |  |
| `size_bytes` | `BIGINT` | False | True | False |  |
| `checksum_sha256` | `VARCHAR(64)` | False | True | False |  |
| `parser` | `VARCHAR(50)` | False | False | False |  |
| `parse_method` | `VARCHAR(20)` | False | False | False |  |
| `language_detected` | `VARCHAR(10)` | False | True | False |  |
| `page_count` | `INTEGER` | False | True | False |  |
| `extracted_text_key` | `VARCHAR(500)` | False | True | False |  |
| `extracted_md_key` | `VARCHAR(500)` | False | True | False |  |
| `structured_json_key` | `VARCHAR(500)` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["document_id", "version"]]

## documents

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `category_id` | `UUID` | False | True | False | document_categories.id |
| `title` | `VARCHAR(500)` | False | False | False |  |
| `doc_type` | `VARCHAR(50)` | False | False | False |  |
| `source` | `VARCHAR(50)` | False | False | False |  |
| `status` | `VARCHAR(20)` | False | False | False |  |
| `content_checksum_sha256` | `VARCHAR(64)` | False | True | False |  |
| `processing_progress` | `INTEGER` | False | False | False |  |
| `processing_step` | `VARCHAR(500)` | False | True | False |  |
| `content_summary` | `TEXT` | False | True | False |  |
| `main_headings` | `ARRAY` | False | True | False |  |
| `created_by` | `UUID` | False | True | False | users.id |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: []

## embedding_models

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `name` | `VARCHAR(255)` | False | False | True |  |
| `provider` | `VARCHAR(50)` | False | False | False |  |
| `dimension` | `INTEGER` | False | False | False |  |
| `is_active` | `BOOLEAN` | False | False | False |  |
| `is_default` | `BOOLEAN` | False | False | False |  |
| `config_json` | `JSONB` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["name"]]

## extraction_results

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `template_id` | `UUID` | False | False | False | extraction_templates.id |
| `document_id` | `UUID` | False | False | False | documents.id |
| `fields_json` | `JSONB` | False | False | False |  |
| `overall_confidence` | `FLOAT` | False | False | False |  |
| `fields_extracted` | `INTEGER` | False | False | False |  |
| `fields_failed` | `INTEGER` | False | False | False |  |
| `fields_need_review` | `INTEGER` | False | False | False |  |
| `created_by` | `UUID` | False | True | False | users.id |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## extraction_templates

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `name` | `VARCHAR(200)` | False | False | False |  |
| `description` | `TEXT` | False | True | False |  |
| `fields_json` | `JSONB` | False | False | False |  |
| `created_by` | `UUID` | False | True | False | users.id |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: []

## function_calls

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `message_id` | `UUID` | False | True | False | messages.id |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `function_name` | `VARCHAR(255)` | False | False | False |  |
| `arguments` | `JSONB` | False | False | False |  |
| `result` | `JSONB` | False | True | False |  |
| `status` | `VARCHAR(50)` | False | False | False |  |
| `error_message` | `TEXT` | False | True | False |  |
| `execution_time_ms` | `INTEGER` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## graph_chunk_mappings

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `document_id` | `UUID` | False | False | False | documents.id |
| `document_version_id` | `UUID` | False | False | False | document_versions.id |
| `chunk_id` | `UUID` | False | False | False | chunks.id |
| `lightrag_chunk_id` | `VARCHAR(255)` | False | False | False |  |
| `source_path` | `VARCHAR(500)` | False | True | False |  |
| `match_score` | `FLOAT` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: [["lightrag_chunk_id", "workspace_id"]]

## human_approvals

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `run_id` | `UUID` | False | False | False | agent_runs.id |
| `decision_id` | `UUID` | False | False | False | agent_decisions.id |
| `requested_action` | `TEXT` | False | False | False |  |
| `status` | `VARCHAR(30)` | False | False | False |  |
| `resolved_by` | `UUID` | False | True | False | users.id |
| `execution_job_id` | `UUID` | False | True | False | jobs.id |
| `comment` | `TEXT` | False | True | False |  |
| `requested_at` | `DATETIME` | False | False | False |  |
| `resolved_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: []

## jobs

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `created_by` | `UUID` | False | True | False | users.id |
| `document_version_id` | `UUID` | False | True | False | document_versions.id |
| `type` | `VARCHAR(20)` | False | False | False |  |
| `status` | `VARCHAR(20)` | False | False | False |  |
| `progress` | `INTEGER` | False | False | False |  |
| `step` | `VARCHAR(100)` | False | False | False |  |
| `error_message` | `TEXT` | False | True | False |  |
| `config_json` | `JSONB` | False | True | False |  |
| `result_json` | `JSONB` | False | True | False |  |
| `runtime_metadata_json` | `JSONB` | False | True | False |  |
| `idempotency_key` | `VARCHAR(100)` | False | True | False |  |
| `celery_task_id` | `VARCHAR(100)` | False | True | False |  |
| `attempt` | `INTEGER` | False | False | False |  |
| `max_attempts` | `INTEGER` | False | False | False |  |
| `started_at` | `DATETIME` | False | True | False |  |
| `finished_at` | `DATETIME` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: [["created_by", "idempotency_key", "workspace_id"]]

## learner_mastery

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `user_id` | `UUID` | False | False | False | users.id |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `concept_id` | `UUID` | False | False | False | learning_concepts.id |
| `mastery` | `FLOAT` | False | False | False |  |
| `confidence` | `FLOAT` | False | False | False |  |
| `attempts_count` | `INTEGER` | False | False | False |  |
| `correct_count` | `INTEGER` | False | False | False |  |
| `last_observed_at` | `DATETIME` | False | True | False |  |
| `next_review_at` | `DATETIME` | False | True | False |  |
| `algorithm_version` | `VARCHAR(100)` | False | False | False |  |
| `source_summary_json` | `JSONB` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: [["concept_id", "user_id", "workspace_id"]]

## learning_calendar_events

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `user_id` | `UUID` | False | False | False | users.id |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `title` | `VARCHAR(300)` | False | False | False |  |
| `notes` | `TEXT` | False | False | False |  |
| `start` | `VARCHAR(40)` | False | False | False |  |
| `end` | `VARCHAR(40)` | False | False | False |  |
| `tzid` | `VARCHAR(80)` | False | False | False |  |
| `all_day` | `BOOLEAN` | False | False | False |  |
| `rrule` | `VARCHAR(500)` | False | True | False |  |
| `excluded_keys` | `JSONB` | False | False | False |  |
| `reminders` | `JSONB` | False | False | False |  |
| `task_id` | `UUID` | False | True | False | learning_tasks.id |
| `parent_id` | `UUID` | False | True | False | learning_calendar_events.id |
| `occurrence_key` | `VARCHAR(40)` | False | True | False |  |
| `version` | `INTEGER` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["occurrence_key", "parent_id"]]

## learning_concepts

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `concept_key` | `VARCHAR(160)` | False | False | False |  |
| `title` | `VARCHAR(500)` | False | False | False |  |
| `description` | `TEXT` | False | True | False |  |
| `metadata_json` | `JSONB` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: [["concept_key", "workspace_id"]]

## learning_goals

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `user_id` | `UUID` | False | False | False | users.id |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `title` | `VARCHAR(500)` | False | False | False |  |
| `target_at` | `DATETIME` | False | True | False |  |
| `available_minutes_per_day` | `INTEGER` | False | True | False |  |
| `status` | `VARCHAR(30)` | False | False | False |  |
| `constraints_json` | `JSONB` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: []

## learning_observations

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `user_id` | `UUID` | False | False | False | users.id |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `concept_id` | `UUID` | False | True | False | learning_concepts.id |
| `source_type` | `VARCHAR(50)` | False | False | False |  |
| `source_id` | `UUID` | False | True | False |  |
| `idempotency_key` | `VARCHAR(180)` | False | True | False |  |
| `score` | `FLOAT` | False | False | False |  |
| `weight` | `FLOAT` | False | False | False |  |
| `evidence_json` | `JSONB` | False | False | False |  |
| `metadata_json` | `JSONB` | False | False | False |  |
| `observed_at` | `DATETIME` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## learning_tasks

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `user_id` | `UUID` | False | False | False | users.id |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `title` | `VARCHAR(300)` | False | False | False |  |
| `notes` | `TEXT` | False | False | False |  |
| `status` | `VARCHAR(20)` | False | False | False |  |
| `due_date` | `DATE` | False | True | False |  |
| `archived` | `BOOLEAN` | False | False | False |  |
| `link_kind` | `VARCHAR(30)` | False | True | False |  |
| `link_id` | `UUID` | False | True | False |  |
| `version` | `INTEGER` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## memori_conversation_messages

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | True | False | False |  |
| `conversation_id` | `INTEGER` | False | False | False | memori_conversations.id |
| `role` | `VARCHAR(50)` | False | False | False |  |
| `message_type` | `VARCHAR(50)` | False | True | False |  |
| `content` | `TEXT` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## memori_conversations

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | True | False | False |  |
| `session_id` | `INTEGER` | False | False | False | memori_sessions.id |
| `conversation_id` | `UUID` | False | True | False | conversations.id |
| `summary` | `TEXT` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: []

## memori_entities

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | True | False | False |  |
| `external_id` | `VARCHAR(255)` | False | False | False |  |
| `workspace_id` | `UUID` | False | True | False | workspaces.id |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: [["external_id", "workspace_id"]]

## memori_entity_attributes

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | True | False | False |  |
| `entity_id` | `INTEGER` | False | False | False | memori_entities.id |
| `category` | `VARCHAR(100)` | False | False | False |  |
| `attribute_key` | `VARCHAR(100)` | False | False | False |  |
| `attribute_value` | `TEXT` | False | False | False |  |
| `importance_score` | `FLOAT` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: []

## memori_entity_facts

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | True | False | False |  |
| `entity_id` | `INTEGER` | False | False | False | memori_entities.id |
| `content` | `TEXT` | False | False | False |  |
| `content_vi` | `TEXT` | False | True | False |  |
| `content_en` | `TEXT` | False | True | False |  |
| `source_language` | `VARCHAR(10)` | False | True | False |  |
| `content_embedding` | `BLOB` | False | True | False |  |
| `conversation_id` | `UUID` | False | True | False | conversations.id |
| `memory_type` | `VARCHAR(50)` | False | False | False |  |
| `source_type` | `VARCHAR(50)` | False | False | False |  |
| `importance_score` | `FLOAT` | False | False | False |  |
| `is_pinned` | `BOOLEAN` | False | False | False |  |
| `importance_before_pin` | `FLOAT` | False | True | False |  |
| `last_accessed_at` | `DATETIME` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## memori_entity_preferences

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | True | False | False |  |
| `entity_id` | `INTEGER` | False | False | False | memori_entities.id |
| `category` | `VARCHAR(100)` | False | False | False |  |
| `preference_key` | `VARCHAR(100)` | False | False | False |  |
| `preference_value` | `TEXT` | False | False | False |  |
| `importance_score` | `FLOAT` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: []

## memori_fact_graph_links

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `fact_id` | `INTEGER` | True | False | False | memori_entity_facts.id |
| `graph_id` | `INTEGER` | True | False | False | memori_knowledge_graph.id |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: fact_id, graph_id

Unique constraints: []

## memori_knowledge_graph

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | True | False | False |  |
| `entity_id` | `INTEGER` | False | False | False | memori_entities.id |
| `subject_name` | `VARCHAR(255)` | False | False | False |  |
| `subject_type` | `VARCHAR(100)` | False | True | False |  |
| `predicate` | `VARCHAR(255)` | False | False | False |  |
| `object_name` | `VARCHAR(255)` | False | False | False |  |
| `object_type` | `VARCHAR(100)` | False | True | False |  |
| `conversation_id` | `UUID` | False | True | False | conversations.id |
| `memory_type` | `VARCHAR(50)` | False | False | False |  |
| `source_type` | `VARCHAR(50)` | False | False | False |  |
| `confidence` | `FLOAT` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `valid_at` | `DATETIME` | False | True | False |  |
| `invalid_at` | `DATETIME` | False | True | False |  |
| `expired_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: []

## memori_pending_facts

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | True | False | False |  |
| `entity_id` | `INTEGER` | False | False | False | memori_entities.id |
| `conversation_id` | `UUID` | False | True | False | conversations.id |
| `content` | `TEXT` | False | False | False |  |
| `content_vi` | `TEXT` | False | True | False |  |
| `content_en` | `TEXT` | False | True | False |  |
| `source_language` | `VARCHAR(10)` | False | True | False |  |
| `content_hash` | `VARCHAR(64)` | False | False | False |  |
| `importance_score` | `FLOAT` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["content_hash", "entity_id"]]

## memori_process_attributes

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | True | False | False |  |
| `process_id` | `INTEGER` | False | False | False | memori_processes.id |
| `content` | `TEXT` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## memori_processes

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | True | False | False |  |
| `external_id` | `VARCHAR(255)` | False | False | True |  |
| `workspace_id` | `UUID` | False | True | False | workspaces.id |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["external_id"]]

## memori_sessions

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `INTEGER` | True | False | False |  |
| `uuid` | `VARCHAR(255)` | False | False | True |  |
| `entity_id` | `INTEGER` | False | True | False | memori_entities.id |
| `process_id` | `INTEGER` | False | True | False | memori_processes.id |
| `workspace_id` | `UUID` | False | True | False | workspaces.id |
| `created_at` | `DATETIME` | False | False | False |  |
| `last_activity_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["uuid"]]

## messages

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `conversation_id` | `UUID` | False | False | False | conversations.id |
| `role` | `VARCHAR(20)` | False | False | False |  |
| `content` | `TEXT` | False | False | False |  |
| `provider` | `VARCHAR(50)` | False | True | False |  |
| `model` | `VARCHAR(100)` | False | True | False |  |
| `prompt_tokens` | `INTEGER` | False | True | False |  |
| `completion_tokens` | `INTEGER` | False | True | False |  |
| `latency_ms` | `INTEGER` | False | True | False |  |
| `policy_mode` | `VARCHAR(20)` | False | True | False |  |
| `best_retrieval_score` | `FLOAT` | False | True | False |  |
| `fallback_used` | `BOOLEAN` | False | False | False |  |
| `attached_image` | `TEXT` | False | True | False |  |
| `metadata` | `JSONB` | False | True | False |  |
| `created_by` | `UUID` | False | True | False | users.id |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: []

## meta_pattern_usage

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `trace_id` | `VARCHAR(100)` | False | False | False |  |
| `meta_pattern_id` | `VARCHAR(100)` | False | False | False |  |
| `query_text` | `TEXT` | False | False | False |  |
| `patterns_executed` | `ARRAY` | False | False | False |  |
| `success` | `BOOLEAN` | False | False | False |  |
| `total_latency_ms` | `FLOAT` | False | False | False |  |
| `total_cost` | `FLOAT` | False | False | False |  |
| `confidence` | `FLOAT` | False | False | False |  |
| `node_metrics_json` | `JSONB` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## multimodal_asset_embeddings

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `asset_id` | `UUID` | False | False | False | multimodal_assets.id |
| `model_name` | `VARCHAR(255)` | False | False | False |  |
| `native_dimension` | `INTEGER` | False | False | False |  |
| `storage_dimension` | `INTEGER` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `embedding` | `VECTOR(768)` | False | False | False |  |

Primary key: id

Unique constraints: [["asset_id", "model_name"]]

## multimodal_assets

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `document_version_id` | `UUID` | False | False | False | document_versions.id |
| `parent_chunk_id` | `UUID` | False | False | False | chunks.id |
| `asset_key` | `VARCHAR(160)` | False | False | False |  |
| `modality` | `VARCHAR(20)` | False | False | False |  |
| `object_key` | `VARCHAR(500)` | False | True | False |  |
| `mime_type` | `VARCHAR(100)` | False | True | False |  |
| `search_text` | `TEXT` | False | False | False |  |
| `locator_json` | `JSONB` | False | False | False |  |
| `source_metadata` | `JSONB` | False | False | False |  |
| `content_hash` | `VARCHAR(64)` | False | False | False |  |
| `status` | `VARCHAR(20)` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["asset_key", "document_version_id"]]

## notebook_assistant_threads

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `owner_id` | `UUID` | False | False | False | users.id |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `page_key` | `VARCHAR(42)` | False | False | False |  |
| `is_default` | `BOOLEAN` | False | False | False |  |
| `title` | `VARCHAR(120)` | False | False | False |  |
| `revision` | `BIGINT` | False | False | False |  |
| `reset_revision` | `BIGINT` | False | False | False |  |
| `page_hash` | `VARCHAR(64)` | False | True | False |  |
| `summary_json` | `JSONB` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## notebook_assistant_turns

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `user_message_id` | `UUID` | False | False | False |  |
| `thread_id` | `UUID` | False | False | False | notebook_assistant_threads.id |
| `revision` | `BIGINT` | False | False | False |  |
| `idempotency_hash` | `VARCHAR(64)` | False | False | False |  |
| `request_hash` | `VARCHAR(64)` | False | False | False |  |
| `question` | `TEXT` | False | True | False |  |
| `answer` | `TEXT` | False | True | False |  |
| `page_hash` | `VARCHAR(64)` | False | False | False |  |
| `model` | `VARCHAR(200)` | False | False | False |  |
| `provider` | `VARCHAR(200)` | False | False | False |  |
| `evidence_json` | `JSONB` | False | False | False |  |
| `attached_image` | `TEXT` | False | True | False |  |
| `attachment_hash` | `VARCHAR(64)` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["idempotency_hash", "thread_id"], ["revision", "thread_id"]]

## notebook_edit_proposals

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `thread_id` | `UUID` | False | False | False | notebook_assistant_threads.id |
| `turn_id` | `UUID` | False | False | False | notebook_assistant_turns.id |
| `request_key` | `VARCHAR(64)` | False | False | False |  |
| `request_hash` | `VARCHAR(64)` | False | False | False |  |
| `operation` | `VARCHAR(12)` | False | False | False |  |
| `base_hash` | `VARCHAR(64)` | False | False | False |  |
| `start` | `INTEGER` | False | False | False |  |
| `end` | `INTEGER` | False | False | False |  |
| `original` | `TEXT` | False | False | False |  |
| `replacement` | `TEXT` | False | False | False |  |
| `artifact_json` | `JSONB` | False | False | False |  |
| `status` | `VARCHAR(12)` | False | False | False |  |
| `result_hash` | `VARCHAR(64)` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `resolved_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: [["request_key", "thread_id"]]

## notebook_page_states

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `owner_id` | `UUID` | False | False | False | users.id |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `page_key` | `VARCHAR(42)` | False | False | False |  |
| `revision` | `INTEGER` | False | False | False |  |
| `page_hash` | `VARCHAR(64)` | False | False | False |  |
| `anchors_json` | `JSONB` | False | False | False |  |
| `promotion_json` | `JSONB` | False | False | False |  |

Primary key: id

Unique constraints: [["owner_id", "page_key", "workspace_id"]]

## notifications

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `recipient_user_id` | `UUID` | False | False | False | users.id |
| `sender_user_id` | `UUID` | False | True | False | users.id |
| `title` | `VARCHAR(255)` | False | False | False |  |
| `message` | `TEXT` | False | False | False |  |
| `type` | `VARCHAR(50)` | False | False | False |  |
| `severity` | `VARCHAR(20)` | False | False | False |  |
| `action_url` | `VARCHAR(500)` | False | True | False |  |
| `is_read` | `BOOLEAN` | False | False | False |  |
| `read_at` | `DATETIME` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## pattern_feedback

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `trace_id` | `VARCHAR(100)` | False | False | False |  |
| `query_text` | `TEXT` | False | False | False |  |
| `pattern_used` | `VARCHAR(100)` | False | False | False |  |
| `query_type` | `VARCHAR(50)` | False | False | False |  |
| `feedback_type` | `VARCHAR(20)` | False | False | False |  |
| `rating` | `INTEGER` | False | True | False |  |
| `comment` | `TEXT` | False | True | False |  |
| `issue_type` | `VARCHAR(50)` | False | True | False |  |
| `response_text` | `TEXT` | False | True | False |  |
| `edited_response` | `TEXT` | False | True | False |  |
| `metadata_json` | `JSONB` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## pattern_metrics

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `pattern_name` | `VARCHAR(100)` | False | False | False |  |
| `query_type` | `VARCHAR(50)` | False | False | False |  |
| `avg_latency_ms` | `FLOAT` | False | False | False |  |
| `p50_latency_ms` | `FLOAT` | False | False | False |  |
| `p95_latency_ms` | `FLOAT` | False | False | False |  |
| `p99_latency_ms` | `FLOAT` | False | False | False |  |
| `avg_confidence` | `FLOAT` | False | False | False |  |
| `success_rate` | `FLOAT` | False | False | False |  |
| `avg_cost` | `FLOAT` | False | False | False |  |
| `total_cost` | `FLOAT` | False | False | False |  |
| `sample_size` | `INTEGER` | False | False | False |  |
| `time_window_start` | `DATETIME` | False | False | False |  |
| `time_window_end` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["pattern_name", "query_type", "time_window_start"]]

## refresh_tokens

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `user_id` | `UUID` | False | False | False | users.id |
| `token_hash` | `VARCHAR(255)` | False | False | False |  |
| `expires_at` | `DATETIME` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `revoked_at` | `DATETIME` | False | True | False |  |
| `ip_address` | `VARCHAR(45)` | False | True | False |  |

Primary key: id

Unique constraints: []

## routing_adjustments

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `adjustment_id` | `VARCHAR(100)` | False | False | True |  |
| `pattern_name` | `VARCHAR(100)` | False | False | False |  |
| `query_type` | `VARCHAR(50)` | False | False | False |  |
| `old_priority` | `FLOAT` | False | False | False |  |
| `new_priority` | `FLOAT` | False | False | False |  |
| `reason` | `TEXT` | False | False | False |  |
| `confidence` | `FLOAT` | False | False | False |  |
| `status` | `VARCHAR(20)` | False | False | False |  |
| `test_percentage` | `FLOAT` | False | False | False |  |
| `test_start_date` | `DATETIME` | False | True | False |  |
| `test_end_date` | `DATETIME` | False | True | False |  |
| `test_results_json` | `JSONB` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: [["adjustment_id"]]

## study_artifacts

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `created_by` | `UUID` | False | True | False | users.id |
| `artifact_type` | `VARCHAR(80)` | False | False | False |  |
| `title` | `VARCHAR(500)` | False | False | False |  |
| `content_markdown` | `TEXT` | False | False | False |  |
| `source_mode` | `VARCHAR(50)` | False | False | False |  |
| `document_ids` | `ARRAY` | False | True | False |  |
| `source_chunks_json` | `JSONB` | False | True | False |  |
| `meta_json` | `JSONB` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: []

## study_flashcard_decks

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `created_by` | `UUID` | False | True | False | users.id |
| `title` | `VARCHAR(500)` | False | False | False |  |
| `source_mode` | `VARCHAR(50)` | False | False | False |  |
| `document_ids` | `ARRAY` | False | True | False |  |
| `cards_json` | `JSONB` | False | False | False |  |
| `source_chunks_json` | `JSONB` | False | True | False |  |
| `meta_json` | `JSONB` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: []

## study_quiz_sets

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `created_by` | `UUID` | False | True | False | users.id |
| `title` | `VARCHAR(500)` | False | False | False |  |
| `source_mode` | `VARCHAR(50)` | False | False | False |  |
| `document_ids` | `ARRAY` | False | True | False |  |
| `questions_json` | `JSONB` | False | False | False |  |
| `source_chunks_json` | `JSONB` | False | True | False |  |
| `best_score` | `INTEGER` | False | True | False |  |
| `last_score` | `INTEGER` | False | True | False |  |
| `last_total` | `INTEGER` | False | True | False |  |
| `meta_json` | `JSONB` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: []

## study_recommendations

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `run_id` | `UUID` | False | True | False | agent_runs.id |
| `decision_id` | `UUID` | False | True | False | agent_decisions.id |
| `user_id` | `UUID` | False | False | False | users.id |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `action_type` | `VARCHAR(60)` | False | False | False |  |
| `title` | `VARCHAR(500)` | False | False | False |  |
| `rationale_summary` | `TEXT` | False | False | False |  |
| `confidence` | `FLOAT` | False | False | False |  |
| `priority_score` | `FLOAT` | False | False | False |  |
| `expected_benefit` | `FLOAT` | False | False | False |  |
| `estimated_minutes` | `INTEGER` | False | False | False |  |
| `difficulty` | `VARCHAR(30)` | False | False | False |  |
| `evidence_ids` | `ARRAY` | False | False | False |  |
| `alternatives_json` | `JSONB` | False | False | False |  |
| `approval_required` | `BOOLEAN` | False | False | False |  |
| `status` | `VARCHAR(30)` | False | False | False |  |
| `algorithm_version` | `VARCHAR(100)` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: []

## summaries

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `workspace_id` | `UUID` | False | False | False | workspaces.id |
| `document_ids` | `ARRAY` | False | False | False |  |
| `audience` | `VARCHAR(20)` | False | False | False |  |
| `format` | `VARCHAR(20)` | False | False | False |  |
| `language` | `VARCHAR(10)` | False | False | False |  |
| `content` | `TEXT` | False | False | False |  |
| `citations_json` | `JSONB` | False | True | False |  |
| `word_count` | `INTEGER` | False | False | False |  |
| `focus_topics` | `ARRAY` | False | True | False |  |
| `created_by` | `UUID` | False | True | False | users.id |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## user_preferences

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `user_id` | `UUID` | True | False | False | users.id |
| `settings_json` | `JSONB` | False | False | False |  |
| `revision` | `INTEGER` | False | False | False |  |
| `updated_at` | `DATETIME` | False | False | False |  |

Primary key: user_id

Unique constraints: []

## users

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `email` | `VARCHAR(255)` | False | False | True |  |
| `password_hash` | `VARCHAR(255)` | False | False | False |  |
| `full_name` | `VARCHAR(255)` | False | True | False |  |
| `google_id` | `VARCHAR(255)` | False | True | True |  |
| `avatar_url` | `VARCHAR(500)` | False | True | False |  |
| `role_global` | `VARCHAR(50)` | False | False | False |  |
| `is_active` | `BOOLEAN` | False | False | False |  |
| `email_verified_at` | `DATETIME` | False | True | False |  |
| `created_by` | `UUID` | False | True | False | users.id |
| `created_at` | `DATETIME` | False | False | False |  |
| `updated_at` | `DATETIME` | False | True | False |  |
| `last_login_at` | `DATETIME` | False | True | False |  |

Primary key: id

Unique constraints: [["email"], ["google_id"]]

## workflow_outbox

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `event_id` | `UUID` | True | False | False |  |
| `aggregate_type` | `VARCHAR(50)` | False | False | False |  |
| `aggregate_id` | `UUID` | False | False | False |  |
| `run_id` | `UUID` | False | False | False | agent_runs.id |
| `step_id` | `UUID` | False | True | False | agent_steps.id |
| `event_type` | `VARCHAR(60)` | False | False | False |  |
| `schema_version` | `VARCHAR(50)` | False | False | False |  |
| `sequence` | `INTEGER` | False | False | False |  |
| `payload_json` | `JSONB` | False | False | False |  |
| `status` | `VARCHAR(30)` | False | False | False |  |
| `attempts` | `INTEGER` | False | False | False |  |
| `available_at` | `DATETIME` | False | False | False |  |
| `published_at` | `DATETIME` | False | True | False |  |
| `last_error` | `TEXT` | False | True | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: event_id

Unique constraints: [["run_id", "sequence"]]

## workspace_graph_publications

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `workspace_id` | `UUID` | True | False | False | workspaces.id |
| `status` | `VARCHAR(20)` | False | False | False |  |
| `publishing_job_id` | `UUID` | False | True | False | jobs.id |
| `last_error` | `TEXT` | False | True | False |  |
| `started_at` | `DATETIME` | False | True | False |  |
| `updated_at` | `DATETIME` | False | False | False |  |

Primary key: workspace_id

Unique constraints: []

## workspace_users

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `workspace_id` | `UUID` | True | False | False | workspaces.id |
| `user_id` | `UUID` | True | False | False | users.id |
| `role` | `VARCHAR(20)` | False | False | False |  |
| `joined_at` | `DATETIME` | False | False | False |  |

Primary key: workspace_id, user_id

Unique constraints: []

## workspaces

| Column | Type | PK | Nullable | Unique | References |
| --- | --- | --- | --- | --- | --- |
| `id` | `UUID` | True | False | False |  |
| `name` | `VARCHAR(255)` | False | False | False |  |
| `owner_id` | `UUID` | False | False | False | users.id |
| `plan` | `VARCHAR(50)` | False | False | False |  |
| `answer_policy` | `VARCHAR(20)` | False | False | False |  |
| `evidence_threshold` | `FLOAT` | False | False | False |  |
| `allow_function_calling` | `BOOLEAN` | False | False | False |  |
| `created_at` | `DATETIME` | False | False | False |  |

Primary key: id

Unique constraints: []

## Foreign Key Constraints

| Child | Columns | Parent | Target | Nullable | Unique child | On delete |
| --- | --- | --- | --- | --- | --- | --- |
| agent_config_revisions | ['agent_id', 'workspace_id'] | agent_definitions | ['id', 'workspace_id'] | False | False | CASCADE |
| agent_config_revisions | ['created_by'] | users | ['id'] | True | False | SET NULL |
| agent_decisions | ['run_id'] | agent_runs | ['id'] | False | False | CASCADE |
| agent_decisions | ['step_id'] | agent_steps | ['id'] | True | False | SET NULL |
| agent_definitions | ['owner_id'] | users | ['id'] | False | False | CASCADE |
| agent_definitions | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| agent_evidence | ['chunk_id'] | chunks | ['id'] | True | False | SET NULL |
| agent_evidence | ['document_id'] | documents | ['id'] | True | False | SET NULL |
| agent_evidence | ['run_id'] | agent_runs | ['id'] | False | False | CASCADE |
| agent_memory_audit | ['entry_id'] | agent_memory_entries | ['id'] | False | False | CASCADE |
| agent_memory_embeddings | ['entry_id'] | agent_memory_entries | ['id'] | False | True | CASCADE |
| agent_memory_entries | ['agent_id', 'workspace_id'] | agent_definitions | ['id', 'workspace_id'] | True | False | CASCADE |
| agent_memory_entries | ['conversation_id', 'workspace_id'] | conversations | ['id', 'workspace_id'] | True | False | CASCADE |
| agent_memory_entries | ['owner_id'] | users | ['id'] | False | False | CASCADE |
| agent_memory_entries | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| agent_runs | ['conversation_id'] | conversations | ['id'] | True | False | SET NULL |
| agent_runs | ['request_message_id'] | messages | ['id'] | True | False | SET NULL |
| agent_runs | ['response_message_id'] | messages | ['id'] | True | True | SET NULL |
| agent_runs | ['user_id'] | users | ['id'] | False | False | CASCADE |
| agent_runs | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| agent_skills | ['owner_id'] | users | ['id'] | False | False | CASCADE |
| agent_skills | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| agent_steps | ['run_id'] | agent_runs | ['id'] | False | False | CASCADE |
| agent_team_task_attempts | ['actor_run_id'] | agent_runs | ['id'] | False | True | CASCADE |
| agent_team_task_attempts | ['task_id'] | agent_team_tasks | ['id'] | False | False | CASCADE |
| agent_team_tasks | ['root_run_id'] | agent_runs | ['id'] | False | False | CASCADE |
| agent_tool_calls | ['run_id'] | agent_runs | ['id'] | False | False | CASCADE |
| agent_tool_calls | ['step_id'] | agent_steps | ['id'] | False | False | CASCADE |
| ai_usage | ['job_id'] | jobs | ['id'] | True | False | SET NULL |
| ai_usage | ['message_id'] | messages | ['id'] | True | False | SET NULL |
| ai_usage | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| chunk_embeddings | ['chunk_id'] | chunks | ['id'] | False | False | CASCADE |
| chunk_embeddings | ['embedding_model_id'] | embedding_models | ['id'] | False | False | None |
| chunks | ['document_version_id'] | document_versions | ['id'] | False | False | CASCADE |
| citations | ['chunk_id'] | chunks | ['id'] | False | False | CASCADE |
| citations | ['message_id'] | messages | ['id'] | False | False | CASCADE |
| conversation_agent_groups | ['conversation_id', 'workspace_id'] | conversations | ['id', 'workspace_id'] | False | False | CASCADE |
| conversation_agent_groups | ['owner_id'] | users | ['id'] | False | False | CASCADE |
| conversation_agent_memberships | ['added_by'] | users | ['id'] | True | False | SET NULL |
| conversation_agent_memberships | ['agent_id', 'workspace_id'] | agent_definitions | ['id', 'workspace_id'] | False | False | CASCADE |
| conversation_agent_memberships | ['conversation_id', 'workspace_id'] | conversations | ['id', 'workspace_id'] | False | False | CASCADE |
| conversation_summaries | ['conversation_id'] | conversations | ['id'] | False | False | CASCADE |
| conversations | ['created_by'] | users | ['id'] | True | False | None |
| conversations | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| document_categories | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| document_index_capabilities | ['document_version_id'] | document_versions | ['id'] | False | False | CASCADE |
| document_versions | ['document_id'] | documents | ['id'] | False | False | CASCADE |
| documents | ['category_id'] | document_categories | ['id'] | True | False | SET NULL |
| documents | ['created_by'] | users | ['id'] | True | False | None |
| documents | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| extraction_results | ['created_by'] | users | ['id'] | True | False | None |
| extraction_results | ['document_id'] | documents | ['id'] | False | False | CASCADE |
| extraction_results | ['template_id'] | extraction_templates | ['id'] | False | False | CASCADE |
| extraction_results | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| extraction_templates | ['created_by'] | users | ['id'] | True | False | None |
| extraction_templates | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| function_calls | ['message_id'] | messages | ['id'] | True | False | SET NULL |
| function_calls | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| graph_chunk_mappings | ['chunk_id'] | chunks | ['id'] | False | False | CASCADE |
| graph_chunk_mappings | ['document_id'] | documents | ['id'] | False | False | CASCADE |
| graph_chunk_mappings | ['document_version_id'] | document_versions | ['id'] | False | False | CASCADE |
| graph_chunk_mappings | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| human_approvals | ['decision_id'] | agent_decisions | ['id'] | False | False | CASCADE |
| human_approvals | ['execution_job_id'] | jobs | ['id'] | True | False | SET NULL |
| human_approvals | ['resolved_by'] | users | ['id'] | True | False | SET NULL |
| human_approvals | ['run_id'] | agent_runs | ['id'] | False | False | CASCADE |
| jobs | ['created_by'] | users | ['id'] | True | False | SET NULL |
| jobs | ['document_version_id'] | document_versions | ['id'] | True | False | SET NULL |
| jobs | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| learner_mastery | ['concept_id'] | learning_concepts | ['id'] | False | False | CASCADE |
| learner_mastery | ['user_id'] | users | ['id'] | False | False | CASCADE |
| learner_mastery | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| learning_calendar_events | ['parent_id'] | learning_calendar_events | ['id'] | True | False | CASCADE |
| learning_calendar_events | ['task_id'] | learning_tasks | ['id'] | True | False | SET NULL |
| learning_calendar_events | ['user_id'] | users | ['id'] | False | False | CASCADE |
| learning_calendar_events | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| learning_concepts | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| learning_goals | ['user_id'] | users | ['id'] | False | False | CASCADE |
| learning_goals | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| learning_observations | ['concept_id'] | learning_concepts | ['id'] | True | False | SET NULL |
| learning_observations | ['user_id'] | users | ['id'] | False | False | CASCADE |
| learning_observations | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| learning_tasks | ['user_id'] | users | ['id'] | False | False | CASCADE |
| learning_tasks | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| memori_conversation_messages | ['conversation_id'] | memori_conversations | ['id'] | False | False | CASCADE |
| memori_conversations | ['conversation_id'] | conversations | ['id'] | True | False | SET NULL |
| memori_conversations | ['session_id'] | memori_sessions | ['id'] | False | False | CASCADE |
| memori_entities | ['workspace_id'] | workspaces | ['id'] | True | False | CASCADE |
| memori_entity_attributes | ['entity_id'] | memori_entities | ['id'] | False | False | CASCADE |
| memori_entity_facts | ['conversation_id'] | conversations | ['id'] | True | False | SET NULL |
| memori_entity_facts | ['entity_id'] | memori_entities | ['id'] | False | False | CASCADE |
| memori_entity_preferences | ['entity_id'] | memori_entities | ['id'] | False | False | CASCADE |
| memori_fact_graph_links | ['fact_id'] | memori_entity_facts | ['id'] | False | False | CASCADE |
| memori_fact_graph_links | ['graph_id'] | memori_knowledge_graph | ['id'] | False | False | CASCADE |
| memori_knowledge_graph | ['conversation_id'] | conversations | ['id'] | True | False | SET NULL |
| memori_knowledge_graph | ['entity_id'] | memori_entities | ['id'] | False | False | CASCADE |
| memori_pending_facts | ['conversation_id'] | conversations | ['id'] | True | False | CASCADE |
| memori_pending_facts | ['entity_id'] | memori_entities | ['id'] | False | False | CASCADE |
| memori_process_attributes | ['process_id'] | memori_processes | ['id'] | False | False | CASCADE |
| memori_processes | ['workspace_id'] | workspaces | ['id'] | True | False | CASCADE |
| memori_sessions | ['entity_id'] | memori_entities | ['id'] | True | False | SET NULL |
| memori_sessions | ['process_id'] | memori_processes | ['id'] | True | False | SET NULL |
| memori_sessions | ['workspace_id'] | workspaces | ['id'] | True | False | CASCADE |
| messages | ['conversation_id'] | conversations | ['id'] | False | False | CASCADE |
| messages | ['created_by'] | users | ['id'] | True | False | SET NULL |
| multimodal_asset_embeddings | ['asset_id'] | multimodal_assets | ['id'] | False | False | CASCADE |
| multimodal_assets | ['document_version_id'] | document_versions | ['id'] | False | False | CASCADE |
| multimodal_assets | ['parent_chunk_id'] | chunks | ['id'] | False | False | CASCADE |
| notebook_assistant_threads | ['owner_id'] | users | ['id'] | False | False | CASCADE |
| notebook_assistant_threads | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| notebook_assistant_turns | ['thread_id'] | notebook_assistant_threads | ['id'] | False | False | CASCADE |
| notebook_edit_proposals | ['thread_id'] | notebook_assistant_threads | ['id'] | False | False | CASCADE |
| notebook_edit_proposals | ['turn_id'] | notebook_assistant_turns | ['id'] | False | False | CASCADE |
| notebook_page_states | ['owner_id'] | users | ['id'] | False | False | CASCADE |
| notebook_page_states | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| notifications | ['recipient_user_id'] | users | ['id'] | False | False | CASCADE |
| notifications | ['sender_user_id'] | users | ['id'] | True | False | SET NULL |
| refresh_tokens | ['user_id'] | users | ['id'] | False | False | CASCADE |
| study_artifacts | ['created_by'] | users | ['id'] | True | False | SET NULL |
| study_artifacts | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| study_flashcard_decks | ['created_by'] | users | ['id'] | True | False | SET NULL |
| study_flashcard_decks | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| study_quiz_sets | ['created_by'] | users | ['id'] | True | False | SET NULL |
| study_quiz_sets | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| study_recommendations | ['decision_id'] | agent_decisions | ['id'] | True | False | SET NULL |
| study_recommendations | ['run_id'] | agent_runs | ['id'] | True | False | SET NULL |
| study_recommendations | ['user_id'] | users | ['id'] | False | False | CASCADE |
| study_recommendations | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| summaries | ['created_by'] | users | ['id'] | True | False | None |
| summaries | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| user_preferences | ['user_id'] | users | ['id'] | False | True | CASCADE |
| users | ['created_by'] | users | ['id'] | True | False | SET NULL |
| workflow_outbox | ['run_id'] | agent_runs | ['id'] | False | False | CASCADE |
| workflow_outbox | ['step_id'] | agent_steps | ['id'] | True | False | SET NULL |
| workspace_graph_publications | ['publishing_job_id'] | jobs | ['id'] | True | False | SET NULL |
| workspace_graph_publications | ['workspace_id'] | workspaces | ['id'] | False | True | CASCADE |
| workspace_users | ['user_id'] | users | ['id'] | False | False | CASCADE |
| workspace_users | ['workspace_id'] | workspaces | ['id'] | False | False | CASCADE |
| workspaces | ['owner_id'] | users | ['id'] | False | False | None |
