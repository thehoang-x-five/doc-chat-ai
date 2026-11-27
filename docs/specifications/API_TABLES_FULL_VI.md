# API Operations

328 operations / 271 paths. Full request/response definitions are in openapi_snapshot.json.

Authentication metadata does not replace resource-level ACL checks.

| Method | Path | Summary | Tags |
| --- | --- | --- | --- |
| GET | `/api/v1/auth/google/login` | Google Login | Authentication |
| GET | `/api/v1/auth/google/callback` | Google Callback | Authentication |
| POST | `/api/v1/auth/google/exchange` | Exchange Google Login | Authentication |
| POST | `/api/v1/auth/register` | Register | Authentication |
| POST | `/api/v1/auth/login` | Login | Authentication |
| POST | `/api/v1/auth/refresh` | Refresh Token | Authentication |
| POST | `/api/v1/auth/logout` | Logout | Authentication |
| POST | `/api/v1/auth/otp/request` | Request Otp | Authentication |
| POST | `/api/v1/auth/otp/verify` | Verify Otp | Authentication |
| POST | `/api/v1/auth/forgot-password` | Forgot Password | Authentication |
| POST | `/api/v1/auth/change-password` | Change Password | Authentication |
| GET | `/api/v1/auth/me` | Get Current User Info | Authentication |
| GET | `/api/v1/auth/recent-activity` | Get Recent Account Activity | Authentication |
| GET | `/api/v1/admin/ai-execution/summary` | Summary | Admin, Admin |
| GET | `/api/v1/admin/ai-execution/spans` | Spans | Admin, Admin |
| GET | `/api/v1/admin/ai-execution/traces/{trace_id}` | Trace | Admin, Admin |
| POST | `/api/v1/admin/ai-execution/alerts/{alert_key}/ack` | Acknowledge | Admin, Admin |
| GET | `/api/v1/admin/ai-execution/metrics` | Get Ai Execution Metrics | Admin |
| GET | `/api/v1/admin/users` | List Users | Admin |
| POST | `/api/v1/admin/users` | Create User | Admin |
| GET | `/api/v1/admin/users/{user_id}/avatar` | Get User Avatar | Admin |
| POST | `/api/v1/admin/users/{user_id}/avatar` | Upload User Avatar | Admin |
| DELETE | `/api/v1/admin/users/{user_id}/avatar` | Delete User Avatar | Admin |
| PATCH | `/api/v1/admin/users/{user_id}` | Update User | Admin |
| PATCH | `/api/v1/admin/users/{user_id}/role` | Update User Role | Admin |
| POST | `/api/v1/admin/users/{user_id}/reset-password` | Reset User Password | Admin |
| POST | `/api/v1/admin/users/{user_id}/revoke-sessions` | Revoke User Sessions | Admin |
| GET | `/api/v1/admin/users/{user_id}/workspaces` | List User Workspaces | Admin |
| POST | `/api/v1/admin/users/{user_id}/workspaces` | Create User Workspace | Admin |
| PATCH | `/api/v1/admin/workspaces/{workspace_id}` | Update Workspace | Admin |
| DELETE | `/api/v1/admin/workspaces/{workspace_id}` | Delete Workspace | Admin |
| PATCH | `/api/v1/admin/users/{user_id}/workspaces/{workspace_id}/membership` | Update User Workspace Membership | Admin |
| DELETE | `/api/v1/admin/users/{user_id}/workspaces/{workspace_id}/membership` | Remove User Workspace Membership | Admin |
| POST | `/api/v1/admin/workspaces/{workspace_id}/transfer-owner` | Transfer Workspace Owner | Admin |
| GET | `/api/v1/workspaces` | List Workspaces | Workspaces |
| POST | `/api/v1/workspaces` | Create Workspace | Workspaces |
| GET | `/api/v1/workspaces/{workspace_id}` | Get Workspace | Workspaces |
| PUT | `/api/v1/workspaces/{workspace_id}` | Update Workspace | Workspaces |
| DELETE | `/api/v1/workspaces/{workspace_id}` | Delete Workspace | Workspaces |
| GET | `/api/v1/workspaces/{workspace_id}/overview` | Get Workspace Overview | Workspaces |
| POST | `/api/v1/workspaces/{workspace_id}/leave` | Leave Workspace | Workspaces |
| POST | `/api/v1/workspaces/{workspace_id}/members` | Add Member | Workspaces |
| GET | `/api/v1/workspaces/{workspace_id}/members` | List Members | Workspaces |
| DELETE | `/api/v1/workspaces/{workspace_id}/members/{user_id}` | Remove Member | Workspaces |
| PUT | `/api/v1/workspaces/{workspace_id}/members/{user_id}` | Update Member Role | Workspaces |
| POST | `/api/v1/workspaces/{workspace_id}/documents/presigned-upload` | Create Presigned Upload Url | Workspaces |
| POST | `/api/v1/workspaces/{workspace_id}/documents/upload` | Upload Document To Workspace | Workspaces |
| GET | `/api/v1/workspaces/{workspace_id}/documents` | List Workspace Documents | Workspaces |
| POST | `/api/v1/documents/upload` | Upload Document | Documents |
| POST | `/api/v1/documents/upload-url` | Upload From Url | Documents |
| GET | `/api/v1/documents` | List Documents | Documents |
| GET | `/api/v1/documents/{document_id}` | Get Document | Documents |
| DELETE | `/api/v1/documents/{document_id}` | Delete Document | Documents |
| PATCH | `/api/v1/documents/{document_id}/title` | Rename Document | Documents |
| POST | `/api/v1/documents/{document_id}/presigned-confirm` | Confirm Presigned Upload Url | Documents |
| POST | `/api/v1/documents/{document_id}/archive` | Archive Document | Documents |
| POST | `/api/v1/documents/{document_id}/restore` | Restore Document | Documents |
| POST | `/api/v1/documents/{document_id}/reindex` | Reindex Document | Documents |
| POST | `/api/v1/documents/{document_id}/retry-enrichment` | Retry Document Enrichment | Documents |
| GET | `/api/v1/documents/{document_id}/versions` | Get Document Versions | Documents |
| GET | `/api/v1/documents/{document_id}/chunks` | Get Document Chunks | Documents |
| GET | `/api/v1/documents/{document_id}/text` | Get Document Text | Documents |
| GET | `/api/v1/documents/{document_id}/download` | Download Document | Documents |
| GET | `/api/v1/chat/capabilities` | Surface Capabilities | chat |
| POST | `/api/v1/chat/workspaces/{workspace_id}/conversations` | Create Conversation | chat |
| GET | `/api/v1/chat/workspaces/{workspace_id}/conversations` | List Conversations | chat |
| GET | `/api/v1/chat/conversations/{conversation_id}` | Get Conversation | chat |
| PUT | `/api/v1/chat/conversations/{conversation_id}` | Update Conversation | chat |
| DELETE | `/api/v1/chat/conversations/{conversation_id}` | Delete Conversation | chat |
| POST | `/api/v1/chat/conversations/bulk-delete` | Bulk Delete Conversations | chat |
| PUT | `/api/v1/chat/conversations/{conversation_id}/pin` | Toggle Pin Conversation | chat |
| PUT | `/api/v1/chat/conversations/{conversation_id}/archive` | Toggle Archive Conversation | chat |
| PUT | `/api/v1/chat/conversations/{conversation_id}/note` | Update Conversation Note | chat |
| GET | `/api/v1/chat/conversations/{conversation_id}/messages` | Get Messages | chat |
| POST | `/api/v1/chat/conversations/{conversation_id}/messages` | Send Message | chat |
| GET | `/api/v1/chat/messages/{message_id}/citations` | Get Message Citations | chat |
| PUT | `/api/v1/chat/conversations/{conversation_id}/messages/{message_id}/edit` | Edit Message And Reprocess | chat |
| POST | `/api/v1/chat/stream` | Streaming RAG query with SSE | chat |
| GET | `/api/v1/chat/workspace/{workspace_id}/images` | Get all images in a workspace | chat |
| GET | `/api/v1/chat/conversations/{conversation_id}/stats` | Get Conversation Stats | chat |
| GET | `/api/v1/chat/workspaces/{workspace_id}/search-messages` | Search Workspace Messages | chat |
| GET | `/api/v1/health` | Health Check | Health |
| GET | `/api/v1/health/detailed` | Detailed Health Check | Health |
| GET | `/api/v1/health/ready` | Readiness Probe | Health |
| GET | `/api/v1/health/live` | Liveness Probe | Health |
| GET | `/api/v1/health/providers` | Provider Health | Health |
| GET | `/api/v1/health/monitor/{provider}` | Provider Health History | Health |
| GET | `/api/v1/providers/stats` | Get Provider Statistics | providers |
| GET | `/api/v1/providers/accounts` | List Provider Accounts | providers |
| POST | `/api/v1/providers/accounts/{provider}/{index}/enable` | Enable Account | providers |
| POST | `/api/v1/providers/accounts/{provider}/{index}/disable` | Disable Account | providers |
| GET | `/api/v1/providers/cloudcode/accounts` | List Cloudcode Accounts | providers |
| GET | `/api/v1/providers/cloudcode/stats` | Get Cloudcode Statistics | providers |
| GET | `/api/v1/providers/cloudcode/models` | Get Cloudcode Available Models | providers |
| POST | `/api/v1/cloudcode/oauth/start` | Start Oauth | Cloud Code |
| GET | `/api/v1/cloudcode/oauth/browser-callback` | Browser Oauth Callback | Cloud Code |
| GET | `/api/v1/cloudcode/oauth/status/{session_id}` | Check Oauth Status | Cloud Code |
| POST | `/api/v1/cloudcode/oauth/cancel` | Cancel Oauth | Cloud Code |
| GET | `/api/v1/cloudcode/oauth/url` | Get Oauth Url | Cloud Code |
| POST | `/api/v1/cloudcode/oauth/callback` | Oauth Callback | Cloud Code |
| POST | `/api/v1/cloudcode/accounts/refresh-token` | Add Account From Refresh Token | Cloud Code |
| GET | `/api/v1/cloudcode/accounts` | List Accounts | Cloud Code |
| POST | `/api/v1/cloudcode/accounts` | Add Account | Cloud Code |
| DELETE | `/api/v1/cloudcode/accounts/{account_id}` | Remove Account | Cloud Code |
| POST | `/api/v1/cloudcode/accounts/{account_id}/revoke-sharing` | Revoke Account Sharing | Cloud Code |
| POST | `/api/v1/cloudcode/accounts/{account_id}/default` | Set Default Account | Cloud Code |
| POST | `/api/v1/cloudcode/accounts/{account_id}/refresh` | Refresh Account | Cloud Code |
| GET | `/api/v1/cloudcode/accounts/{account_id}/details` | Get Account Details | Cloud Code |
| POST | `/api/v1/cloudcode/accounts/refresh-all` | Refresh All Accounts | Cloud Code |
| GET | `/api/v1/cloudcode/statistics` | Get Statistics | Cloud Code |
| POST | `/api/v1/cloudcode/generate` | Generate Content | Cloud Code |
| GET | `/api/v1/cloudcode/models` | List Available Models | Cloud Code |
| POST | `/api/v1/cloudcode/reload` | Reload Accounts | Cloud Code |
| GET | `/api/v1/analytics/usage` | Get Usage Summary | Analytics |
| GET | `/api/v1/analytics/usage/by-provider` | Get Usage By Provider | Analytics |
| GET | `/api/v1/analytics/usage/by-model` | Get Usage By Model | Analytics |
| GET | `/api/v1/analytics/usage/daily` | Get Daily Usage | Analytics |
| GET | `/api/v1/analytics/dashboard` | Get Dashboard Stats | Analytics |
| GET | `/api/v1/analytics/activity` | Get Recent Activity | Analytics |
| GET | `/api/v1/analytics/costs` | Get Cost Breakdown | Analytics |
| GET | `/api/v1/models` | List All Models | Models |
| GET | `/api/v1/models/available` | List Available Models | Models |
| GET | `/api/v1/models/by-provider/{provider}` | List Models By Provider | Models |
| GET | `/api/v1/models/by-type/{model_type}` | List Models By Type | Models |
| GET | `/api/v1/apikeys` | Get Api Keys | API Keys |
| POST | `/api/v1/apikeys` | Save Api Key | API Keys |
| DELETE | `/api/v1/apikeys/{provider}` | Delete Api Key | API Keys |
| POST | `/api/v1/apikeys/{provider}/test` | Test Api Key | API Keys |
| GET | `/api/v1/categories/{workspace_id}` | List Categories | categories |
| POST | `/api/v1/categories/{workspace_id}` | Create Category | categories |
| PUT | `/api/v1/categories/{category_id}` | Update Category | categories |
| DELETE | `/api/v1/categories/{category_id}` | Delete Category | categories |
| POST | `/api/v1/categories/{category_id}/refresh-summary` | Refresh Category Summary | categories |
| POST | `/api/v1/categories/documents/{document_id}/categorize` | Categorize Document | categories |
| PUT | `/api/v1/categories/documents/{document_id}/category` | Set Document Category | categories |
| POST | `/api/v1/images/generate` | Generate Image | images |
| GET | `/api/v1/images/models` | Get Image Models | images |
| GET | `/api/v1/memori/pending-facts/{entity_id}` | List conversation memory candidates | Memory |
| POST | `/api/v1/memori/pending-facts/{entity_id}/{candidate_id}/approve` | Approve a conversation memory candidate | Memory |
| DELETE | `/api/v1/memori/pending-facts/{entity_id}/{candidate_id}` | Reject a conversation memory candidate | Memory |
| POST | `/api/v1/memori/recall` | Recall relevant facts | Memory |
| GET | `/api/v1/memori/facts/{entity_id}` | List all facts for an entity | Memory |
| POST | `/api/v1/memori/facts/{entity_id}` | Add facts to an entity | Memory |
| POST | `/api/v1/memori/facts/bulk-delete` | Delete multiple facts | Memory |
| POST | `/api/v1/memori/triples/{entity_id}` | Add semantic triples | Memory |
| GET | `/api/v1/memori/knowledge-graph/{entity_id}` | Get knowledge graph | Memory |
| GET | `/api/v1/memori/stats/{entity_id}` | Get memory statistics | Memory |
| DELETE | `/api/v1/memori/facts/{fact_id}` | Delete fact | Memory |
| PATCH | `/api/v1/memori/facts/{fact_id}/content` | Update a study notebook entry | Memory |
| DELETE | `/api/v1/memori/cleanup/{entity_id}` | Cleanup old facts | Memory |
| POST | `/api/v1/memori/preferences/{entity_id}` | Add preferences | Memory |
| GET | `/api/v1/memori/preferences/{entity_id}` | Get preferences | Memory |
| PUT | `/api/v1/memori/preferences/{entity_id}/{pref_id}` | Update preference | Memory |
| DELETE | `/api/v1/memori/preferences/{entity_id}/{pref_id}` | Delete preference | Memory |
| POST | `/api/v1/memori/attributes/{entity_id}` | Add attributes | Memory |
| GET | `/api/v1/memori/attributes/{entity_id}` | Get attributes | Memory |
| PUT | `/api/v1/memori/attributes/{entity_id}/{attr_id}` | Update attribute | Memory |
| DELETE | `/api/v1/memori/attributes/{entity_id}/{attr_id}` | Delete attribute | Memory |
| GET | `/api/v1/memori/analytics/health/{entity_id}` | Get memory health score | Memory |
| GET | `/api/v1/memori/analytics/usage/{entity_id}` | Get usage analytics | Memory |
| GET | `/api/v1/memori/analytics/top-facts/{entity_id}` | Get top facts | Memory |
| PATCH | `/api/v1/memori/facts/{fact_id}/importance` | Update fact importance score | Memory |
| POST | `/api/v1/memori/facts/{fact_id}/pin` | Pin or unpin a fact | Memory |
| GET | `/api/v1/search/index` | Search Index |  |
| GET | `/api/v1/search/timeline` | Get Timeline |  |
| POST | `/api/v1/search/details` | Get Details |  |
| GET | `/api/v1/tools/documents/count` | Count Documents | tools |
| GET | `/api/v1/tools/documents/list` | List Documents | tools |
| GET | `/api/v1/tools/documents/stats` | Get Document Stats | tools |
| GET | `/api/v1/tools/documents/search` | Search Documents By Name | tools |
| GET | `/api/v1/tools/documents/recent` | Get Recent Uploads | tools |
| GET | `/api/v1/tools/documents/largest` | Get Largest Documents | tools |
| GET | `/api/v1/tools/documents/by-type` | Get Documents By Type | tools |
| GET | `/api/v1/tools/documents/by-date` | Search By Date Range | tools |
| GET | `/api/v1/tools/analytics/chat-stats` | Get Chat Statistics | tools |
| GET | `/api/v1/tools/analytics/most-cited` | Get Most Cited Documents | tools |
| GET | `/api/v1/tools/workspace/storage` | Get Storage Usage | tools |
| GET | `/api/v1/dashboard/patterns/{pattern_name}` | Get Pattern Dashboard | dashboard |
| GET | `/api/v1/dashboard/system` | Get System Dashboard | dashboard |
| POST | `/api/v1/dashboard/compare` | Get Comparison Dashboard | dashboard |
| GET | `/api/v1/dashboard/patterns/{pattern_name}/export/json` | Export Pattern Dashboard Json | dashboard |
| GET | `/api/v1/dashboard/patterns/{pattern_name}/export/html` | Export Pattern Dashboard Html | dashboard |
| GET | `/api/v1/dashboard/system/export/json` | Export System Dashboard Json | dashboard |
| GET | `/api/v1/dashboard/system/export/html` | Export System Dashboard Html | dashboard |
| GET | `/api/v1/dashboard/health` | Get Health Summary | dashboard |
| GET | `/api/v1/dashboard/patterns` | List Patterns | dashboard |
| POST | `/api/v1/feedback/like` | Like Response | feedback |
| POST | `/api/v1/feedback/dislike` | Dislike Response | feedback |
| POST | `/api/v1/feedback/report` | Report Response | feedback |
| GET | `/api/v1/feedback/summary` | Get Feedback Summary | feedback |
| POST | `/api/v1/voice/transcribe` | Transcribe Audio | voice |
| GET | `/api/v1/voice/status` | Voice Status | voice |
| POST | `/api/v1/notifications/sync` | Sync Inbox | Notifications |
| POST | `/api/v1/notifications/review-reminder` | Review Reminder | Notifications |
| GET | `/api/v1/notifications/inbox` | Get Inbox | Notifications |
| POST | `/api/v1/notifications` | Create Notification | Notifications |
| PUT | `/api/v1/notifications/{notification_id}/read` | Mark Read | Notifications |
| PUT | `/api/v1/notifications/read-all` | Mark All Read | Notifications |
| POST | `/api/v1/study/runs` | Create Transformation Run | Study Practice |
| GET | `/api/v1/study/runs` | List Transformation Runs | Study Practice |
| GET | `/api/v1/study/runs/{run_id}` | Get Transformation Run | Study Practice |
| DELETE | `/api/v1/study/runs/{run_id}` | Delete Transformation Run | Study Practice |
| POST | `/api/v1/study/runs/{run_id}/cancel` | Cancel Transformation Run | Study Practice |
| POST | `/api/v1/study/runs/{run_id}/retry` | Retry Transformation Run | Study Practice |
| GET | `/api/v1/study/quizzes` | List Quizzes | Study Practice |
| POST | `/api/v1/study/quizzes` | Create Quiz | Study Practice |
| POST | `/api/v1/study/ai-edit` | Ai Edit Study Text | Study Practice |
| GET | `/api/v1/study/learner-profile` | Get Learner Profile | Study Practice |
| GET | `/api/v1/study/artifacts` | List Artifacts | Study Practice |
| POST | `/api/v1/study/artifacts` | Create Artifact | Study Practice |
| GET | `/api/v1/study/artifact-summaries` | List Artifact Summaries | Study Practice |
| POST | `/api/v1/study/artifacts/generate` | Generate Artifact | Study Practice |
| GET | `/api/v1/study/artifacts/{artifact_id}` | Get Artifact | Study Practice |
| DELETE | `/api/v1/study/artifacts/{artifact_id}` | Delete Artifact | Study Practice |
| POST | `/api/v1/study/results/bulk-delete` | Bulk Delete Study Results | Study Practice |
| GET | `/api/v1/study/files` | Generated Files | Study Practice |
| POST | `/api/v1/study/files` | Create Document File | Study Practice |
| GET | `/api/v1/study/artifacts/{artifact_id}/download` | Download Artifact | Study Practice |
| POST | `/api/v1/study/artifacts/{artifact_id}/export` | Prepare Artifact Export | Study Practice |
| GET | `/api/v1/study/artifacts/{artifact_id}/export/status` | Get Artifact Export Status | Study Practice |
| POST | `/api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}` | Generate Artifact Visual | Study Practice |
| GET | `/api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}` | Get Artifact Visual | Study Practice |
| POST | `/api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}/shots/{shot_index}` | Generate Artifact Shot | Study Practice |
| GET | `/api/v1/study/artifacts/{artifact_id}/visuals/{scene_index}/shots/{shot_index}` | Get Artifact Shot | Study Practice |
| PATCH | `/api/v1/study/artifacts/{artifact_id}/progress` | Update Artifact Progress | Study Practice |
| POST | `/api/v1/study/outputs/notebook` | Save Output To Notebook | Study Practice |
| GET | `/api/v1/study/quizzes/{quiz_id}` | Get Quiz | Study Practice |
| DELETE | `/api/v1/study/quizzes/{quiz_id}` | Delete Quiz | Study Practice |
| PATCH | `/api/v1/study/quizzes/{quiz_id}/attempt` | Record Quiz Attempt | Study Practice |
| GET | `/api/v1/study/flashcards` | List Flashcards | Study Practice |
| POST | `/api/v1/study/flashcards` | Create Flashcards | Study Practice |
| GET | `/api/v1/study/flashcards/{deck_id}` | Get Flashcards | Study Practice |
| DELETE | `/api/v1/study/flashcards/{deck_id}` | Delete Flashcards | Study Practice |
| PATCH | `/api/v1/study/flashcards/{deck_id}/cards/{card_id}` | Update Flashcard Status | Study Practice |
| PATCH | `/api/v1/study/flashcards/{deck_id}/reset` | Reset Flashcards | Study Practice |
| GET | `/api/v1/agent-runs` | List Conversation Runs | agent-runs |
| POST | `/api/v1/agent-runs/{run_id}/stop` | Stop Agent Run | agent-runs |
| GET | `/api/v1/agent-runs/{run_id}/contract` | Get Run Contract | agent-runs |
| GET | `/api/v1/agent-runs/{run_id}/tasks` | Get Team Tasks | agent-runs |
| GET | `/api/v1/agent-runs/{run_id}/wait/{wait_id}` | Get Actor Wait | agent-runs |
| POST | `/api/v1/agent-runs/{run_id}/wait/{wait_id}/reply` | Reply To Actor | agent-runs |
| POST | `/api/v1/agent-runs/{run_id}/wait/{wait_id}/decision` | Decide Actor Action | agent-runs |
| GET | `/api/v1/agent-runs/{run_id}` | Get Agent Run | agent-runs |
| GET | `/api/v1/agent-runs/{run_id}/steps` | Get Agent Run Steps | agent-runs |
| GET | `/api/v1/agent-runs/{run_id}/events` | Get Agent Run Events | agent-runs |
| GET | `/api/v1/agent-runs/{run_id}/decisions` | Get Agent Run Decisions | agent-runs |
| GET | `/api/v1/agent-runs/{run_id}/recommendations` | Get Agent Run Recommendations | agent-runs |
| GET | `/api/v1/agent-runs/{run_id}/approvals` | Get Agent Run Approvals | agent-runs |
| POST | `/api/v1/agent-runs/{run_id}/approvals/{approval_id}` | Resolve Agent Approval | agent-runs |
| GET | `/api/v1/learning/planner/goals/{item_id}` | Get Goal | Personal Learning Planner |
| PUT | `/api/v1/learning/planner/goals/{item_id}` | Update Goal | Personal Learning Planner |
| POST | `/api/v1/learning/planner/goals` | Create Goal | Personal Learning Planner |
| GET | `/api/v1/learning/planner/tasks` | Tasks | Personal Learning Planner |
| POST | `/api/v1/learning/planner/tasks` | Create Task | Personal Learning Planner |
| PUT | `/api/v1/learning/planner/tasks/{item_id}` | Update Task | Personal Learning Planner |
| DELETE | `/api/v1/learning/planner/tasks/{item_id}` | Delete Task | Personal Learning Planner |
| POST | `/api/v1/learning/planner/events` | Create Event | Personal Learning Planner |
| PUT | `/api/v1/learning/planner/events/{item_id}` | Update Event | Personal Learning Planner |
| DELETE | `/api/v1/learning/planner/events/{item_id}` | Delete Event | Personal Learning Planner |
| GET | `/api/v1/learning/planner/calendar` | Calendar | Personal Learning Planner |
| GET | `/api/v1/learning/planner/export` | Export Calendar | Personal Learning Planner |
| POST | `/api/v1/learning/planner/reminders` | Reminders | Personal Learning Planner |
| POST | `/api/v1/agents/memory/{scope_kind}/{scope_id}/recall` | Recall Memory | Agents |
| GET | `/api/v1/agents/memory/{scope_kind}/{scope_id}` | List Memory | Agents |
| POST | `/api/v1/agents/memory/{scope_kind}/{scope_id}` | Create Memory | Agents |
| POST | `/api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/review` | Review Memory | Agents |
| POST | `/api/v1/agents/memory/{scope_kind}/{scope_id}/merge` | Merge Memories | Agents |
| POST | `/api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/restore` | Restore Memory | Agents |
| POST | `/api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/undo-merge` | Undo Memory Merge | Agents |
| GET | `/api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}/history` | Memory History | Agents |
| PUT | `/api/v1/agents/memory/{scope_kind}/{scope_id}/{entry_id}` | Update Memory | Agents |
| GET | `/api/v1/agents/groups` | List Groups | Agents |
| POST | `/api/v1/agents/groups` | Create Group | Agents |
| GET | `/api/v1/agents/skills` | List Skills | Agents |
| POST | `/api/v1/agents/skills` | Create Skill | Agents |
| GET | `/api/v1/agents/skills/{skill_id}` | Get Skill | Agents |
| PUT | `/api/v1/agents/skills/{skill_id}` | Update Skill | Agents |
| DELETE | `/api/v1/agents/skills/{skill_id}` | Delete Skill | Agents |
| GET | `/api/v1/agents/conversations/{conversation_id}/group` | Get Group | Agents |
| PUT | `/api/v1/agents/conversations/{conversation_id}/group` | Save Group | Agents |
| GET | `/api/v1/agents/conversations/{conversation_id}/files` | Agent Files | Agents |
| POST | `/api/v1/agents/conversations/{conversation_id}/whiteboard` | Pin Group Answer | Agents |
| DELETE | `/api/v1/agents/conversations/{conversation_id}/whiteboard/{entry_id}` | Unpin Group Answer | Agents |
| GET | `/api/v1/agents/catalog` | Agent Catalog | Agents |
| GET | `/api/v1/agents` | List Agents | Agents |
| POST | `/api/v1/agents` | Create Agent | Agents |
| GET | `/api/v1/agents/conversations/{conversation_id}/members` | Conversation Agents | Agents |
| POST | `/api/v1/agents/conversations/{conversation_id}/members` | Add Conversation Agent | Agents |
| PUT | `/api/v1/agents/conversations/{conversation_id}/members/{agent_id}` | Update Conversation Agent | Agents |
| GET | `/api/v1/agents/{agent_id}/revisions` | Agent Revisions | Agents |
| POST | `/api/v1/agents/{agent_id}/conversations` | Start Agent Chat | Agents |
| GET | `/api/v1/agents/{agent_id}/conversations` | Agent Chat History | Agents |
| GET | `/api/v1/agents/{agent_id}` | Get Agent | Agents |
| PUT | `/api/v1/agents/{agent_id}` | Update Agent | Agents |
| DELETE | `/api/v1/agents/{agent_id}` | Delete Agent | Agents |
| POST | `/api/v1/agents/{agent_id}/clone` | Clone Agent | Agents |
| GET | `/api/v1/preferences` | Get Preferences | Personal preferences |
| PUT | `/api/v1/preferences` | Update Preferences | Personal preferences |
| POST | `/api/v1/study/notebook-assistant/{page_key}/promote` | Promote | Notebook Assistant |
| GET | `/api/v1/study/notebook-assistant/{page_key}/anchors` | Anchors | Notebook Assistant |
| PUT | `/api/v1/study/notebook-assistant/{page_key}/anchors` | Save Anchor | Notebook Assistant |
| GET | `/api/v1/study/notebook-assistant/{page_key}/threads` | Threads | Notebook Assistant |
| POST | `/api/v1/study/notebook-assistant/{page_key}/threads` | Create Thread | Notebook Assistant |
| GET | `/api/v1/study/notebook-assistant/{page_key}/proposals` | Proposals | Notebook Assistant |
| POST | `/api/v1/study/notebook-assistant/{page_key}/proposals` | Suggest | Notebook Assistant |
| POST | `/api/v1/study/notebook-assistant/{page_key}/proposals/{proposal_id}/resolve` | Resolve | Notebook Assistant |
| GET | `/api/v1/study/notebook-assistant/{page_key}` | History | Notebook Assistant |
| DELETE | `/api/v1/study/notebook-assistant/{page_key}` | Reset | Notebook Assistant |
| POST | `/api/v1/study/notebook-assistant/{page_key}/stream` | Send | Notebook Assistant |
| GET | `/api/v1/chat/research/capabilities` | Capabilities | chat |
| POST | `/api/v1/chat/research` | Research | chat |
| DELETE | `/api/v1/chat/research/{research_id}` | Revoke | chat |
| GET | `/api/v1/study/internal-research` | Listing | Internal Research |
| POST | `/api/v1/study/internal-research` | Create | Internal Research |
| GET | `/api/v1/study/internal-research/{key}` | Read | Internal Research |
| POST | `/api/v1/study/internal-research/{key}/actions` | Action | Internal Research |
| POST | `/api/v1/study/internal-research/{key}/export` | Export | Internal Research |
| GET | `/api/v1/learning/journeys/{key}` | Read | Learning Journeys |
| POST | `/api/v1/learning/journeys/{key}/outline` | Outline | Learning Journeys |
| POST | `/api/v1/learning/journeys/{key}/actions` | Action | Learning Journeys |
| POST | `/api/v1/learning/journeys/{key}/attempts` | Attempt | Learning Journeys |
| GET | `/api/v1/oauth/google/login` | Google Login | OAuth, OAuth |
| GET | `/api/v1/oauth/google/callback` | Google Callback | OAuth, OAuth |
| GET | `/api/v1/oauth/accounts` | List Accounts | OAuth, OAuth |
| POST | `/api/rag/ingest` | Ingest Document | RAG |
| POST | `/api/rag/query` | Query Rag | RAG |
| GET | `/api/rag/status` | Get Rag Status | RAG |
| GET | `/api/health` | Health Check |  |
