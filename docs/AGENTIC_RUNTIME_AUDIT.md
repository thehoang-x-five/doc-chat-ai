# P0-P3 Agentic Runtime Implementation Audit

Current change, 2026-11-02: unified hybrid Chat replaces the two selectable source
modes. Removed flags are rejected by request schemas; new/recovery execution
contexts only accept `hybrid`. ComplexityRouter v3 removes mode overrides and
Chat cache uses `policy:v12-unified-chat`. Historical findings below describe
their dated versions, not currently available modes. See [Chat contract](chat_modes_matrix.md).

Historical contract correction, 2026-10-26: P0/P1 v6, P2 v6, P3 v14, Critic v9,
draft/critic prompts v8, ranker v11/diagnostic v9 and Chat cache policy v11.
The ranker requires overall and relevant-concept confidence >= 0.4 plus two
sourced observations before personalization. ToolRegistry enforces registered
schemas and scoped success-only cache, with local identical-call serialization;
this is not a replacement for durable run/step leases. New quiz observations
use server-graded answers, not client summaries; historical rows are unchanged.
See [documentation status](DOCUMENTATION_STATUS.md) and the
[acceptance campaign](reports/acceptance/FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md).

Dated runtime history below has superseding source corrections through 2026-10-23.
The [23/10 submission report](reports/submission/SUBMISSION_STATUS_2026_10_23.md) records
measured outcomes at that date, not today's acceptance; the [04/10 source audit](reports/history/CURRENT_PRODUCT_STATUS_2026_10_04.md)
is historical. This document records executable code and dated test evidence,
not proof of research superiority.

The dated sections below are an audit history. Later sections supersede earlier runtime and
test-count statements. The canonical current flows are `uml/06_chat_full_flow.puml` and
`uml/07_agent_full_flow.puml`; unresolved cross-system gaps are indexed in `README.md`.

## Runtime correction 18-19/10/2026

Final 23/10 follow-up: P0/P1 v6, P2 v5, P3 v13 and cache v9 reject an unfinished
Markdown row even if the Critic labels its text supported. Incomplete drafts
cannot be flattened into a publishable partial answer. Critic v9 is unchanged
after the held-out component evaluation; its metric is not assigned to later
workflow versions. See the submission report for separate regression/retries.

Superseding correction 23/10: P0/P1 v5, P2 v4, P3 v12, Critic v9 and cache
policy v8. Factual release requires all cited evidence IDs to be verified for
the same claim, not merely one matching ID. Repair removes unverified extra
markers. Partial tables redact unverifiable as well as insufficient factual
rows; contradicted rows are omitted. Vietnamese "cac doan trich" gaps remain
limitations, without exempting negative scientific facts. Evidence/vision
labels use one shared evidence number. Regression and live outcomes are
recorded separately in `reports/FINAL_HANDOFF_2026_10_21.md`.

Versions at the 18-19/10 checkpoint were P0/P1 `evidence-critic-p1:v4`, P2 `autonomous-learning-p2:v3`,
and P3 `supervisor-dag-p3:v11`. Draft prompt is `agentic-draft:v7`; Critic agent is v5.
Mixed table rows with cited facts remain factual even when another cell states
an evidence limitation. The factual gate still requires supported original
evidence; a table containing only limitations is not a factual answer.
The per-draft allowance is capped at 3200 tokens instead of 1800, still limited
by the remaining global output/cost/time budget. This addresses truncated
Vietnamese synthesis; it does not bypass re-verification or increase run limits.
Limitation-only output cannot satisfy the supported-factual gate. An incomplete draft
or premature refusal can use a bounded revision and mandatory re-verification.
A limitation-only rewrite may restore an earlier verified partial answer only when
the later result contains no contradiction or decision-policy failure. Tests cover
budget exhaustion and rejection of unsupported revisions. Live verification is
tracked separately in the dated fix report; historical scores below are unchanged.

## Audit matrix

### Source coverage correction 21/10/2026

Follow-up 23/10: Critic/registry v8 retain the v7 guard but classify "cannot
assert that the entire document lacks X" as a limitation. This prevents the
safe coverage disclaimer itself from being rejected as a global absence claim.
A methodological instruction not to infer a site name is a recommendation,
not an external source fact. Historical scores and v7 API runs remain separate.

Critic v7 and its registry treat document-wide absence assertions as factual,
not evidence-exempt limitations; retrieved-excerpt gaps remain limitations.
Draft/Critic prompts v8 require scoped coverage and explicit evidence for named
class/location attribution. Chat cache policy v7 invalidates old response-policy
keys. The source-only AI assessment in `reports/AI_ASSISTED_REVIEW_2026_10_21.md`
is not independent human validation, and its labels do not replace dataset gold.

### Short-answer correction 21/10/2026

Critic agent/registry v6 retain nonempty cited column names, labels and numeric
answers below three words in the deterministic claim catalog. Previously the
Iris column-name list produced an empty catalog and a refusal despite available
table evidence. Each retained item still requires supported verification and
valid evidence. A summary saying "verified" is insufficient, and missing,
contradicted or out-of-range references cannot pass. Historical pilot scores
above/below are not relabeled as v6 results; current checks are recorded in
`reports/FINAL_HANDOFF_2026_10_21.md`.

| Configuration or requirement | Status | Executable path |
|---|---|---|
| B0 Direct LLM | Implemented in evaluation runner | `server/evaluation/runner.py` |
| B1 BM25 + LLM | Implemented in evaluation runner | Locked evaluation baseline; production sparse channel uses PostgreSQL FTS/GIN |
| B2 Vector RAG | Implemented in evaluation runner | Hybrid retriever with dense channel only |
| B3 current product RAG | Implemented in evaluation runner | Existing `ChatPipeline` with `execution_mode=rag` |
| Complexity Router | Implemented | Deterministic `fast`, `rag`, `multi_agent` policy after safety checks |
| P0 | Implemented pilot slice | Coordinator -> MultimodalEvidence -> draft -> citation gate |
| P1 | Implemented pilot slice | P0 + atomic claim Critic + bounded retrieve/revise and mandatory re-verification |
| Persistent workflow | Implemented | Run, step, tool, evidence, decision and outbox tables |
| Versioned SSE trace | Implemented | Seven agent events plus legacy Chat SSE compatibility |
| Trace UI | Implemented minimal UI | Live deduplication and persisted event reload by run ID |
| P2 | Implemented runtime extension | P1 + conditional Learning Decision + approval gate |
| P3 | Current product default for multi-agent requests | Typed DAG + mandatory Critic/Gate + bounded durable recovery |
| LearningDecisionAgent | Implemented in P2/P3 | Learner profile tools + deterministic ranking; not on ordinary P0/P1 path |
| Scientific comparison | Not completed | Requires approved/annotated benchmark and locked pilot run |

## Runtime boundary

OCR, ASR, hybrid retrieval, reranking, graph search, quiz, flashcard and TTS remain tools or services. P1 uses `CoordinatorAgent`, `MultimodalEvidenceAgent` and `CriticVerificationAgent`; P2 conditionally adds `LearningDecisionAgent`. It does not persist chain-of-thought; trace payloads contain action summaries, evidence IDs, decisions, timing and errors.

`chat_mode` still controls source policy. `execution_mode=auto` preserves Fast Chat and Standard RAG for ordinary requests and selects Multi-Agent only when deterministic complexity signals cross the policy threshold. Explicit `fast`, `rag` and `multi_agent` values are available for controlled experiments.

## Persistence and recovery

Migration `agentic_workflow_v1` creates `agent_runs`, `agent_steps`, `agent_tool_calls`, `agent_evidence`, `agent_decisions`, `human_approvals` and `workflow_outbox`. State updates use row locks/state versions; distributed step execution has lease and heartbeat primitives. Read-only tool calls use backend-generated idempotency keys, reuse in-process results and deduplicate their persistent call records. A disconnected workflow is marked cancelled and emits a terminal structured event. Failure, timeout and cancellation also close any active step, clear its lease and persist a terminal error code instead of leaving a stale `running` step.

This paragraph describes the historical P2 baseline: execution started synchronously in Chat and stale runs were terminalized. P3 now adds the bounded recovery worker described below. The initial P3 request still executes synchronously; only an interrupted stale run is handed to Celery. The current approval path creates an idempotent durable Study Job for supported approved actions in the same transaction as the approval resolution; rejection creates no execution side effect. The global wall-clock deadline is enforced across retrieval, image analysis, drafting and verification rather than restarted for each call.

Token use prefers provider-reported prompt/completion usage and reconciles the budget after each call. Providers without canonical usage use a model-aware tokenizer fallback rather than `len(text) // 4`. Runtime applies configurable input/output rates and checks projected cost before each call. `max_cost_usd` therefore remains a runtime guardrail estimate, not an exact billing statement, until every provider exposes normalized usage and pricing is versioned.

## Historical P2 verification snapshot

The figures in this section belong to the initial P2 checkpoint and are retained for
audit history. They are superseded by **Final hardening verification (2026-09-28)**.

- Agentic unit/API/PostgreSQL integration and chat-mode regression: **43 tests passed** in Docker after the P2 extension.
- Existing RAG streaming, end-to-end pipeline and retrieval regression selected for this change: **21 tests passed** in Docker.
- Static Chat flow contract: **17 tests passed** locally.
- The P1 integration suite covers `accept`, `revise -> re-verify -> accept`, step-budget exhaustion and provider failure cleanup; read-only tool idempotency and global deadline accounting have unit coverage.
- Python compile for Agent, Chat, API and evaluation modules: passed.
- Frontend production build: passed (`3932` modules transformed).
- PostgreSQL migration chain is at `learning_obs_source_idx_v1 (head)`, which includes `agentic_workflow_v1`, `learner_decision_p2_v1` and `agent_run_response_v1`. Destructive downgrade was not executed against the active development database.
- `alembic check` no longer reports drift for the new Agent tables. It still reports pre-existing drift for chunk embeddings/index, conversation summary JSON type, conversation/user nullability and a routing-adjustment index; those are outside the P1 migration and must be resolved separately.
- B0-B3/P0/P1 scientific pilot: not run because the checked-in JSONL is an explicit schema template, not an approved annotated dataset.

No claim that P1 outperforms B3 or any baseline is supported until the same locked benchmark/configuration has produced saved outputs.

## Product regression audit (2026-09-18)

The Docker backend suite passed **374 tests** (one external FAISS/NumPy deprecation warning) after excluding eight static cross-repository tests which cannot see `frontend/` inside the backend mount. Those eight and 17 Chat flow contracts passed on the host (**25 passed**). Agent-specific, CloudCode configuration, Chat mode, tool and security subsets passed **46** and **86** tests respectively before the full suite. The P2 Vietnamese approval integration test covers `verification -> learning_decision -> approval_required` and persistent pending approval. Frontend production build and component lint passed for the trace display change; no new frontend code was changed in this audit.

| Live prompt and scope | Observed outcome |
|---|---|
| P0, compare SGD/Momentum/Adam from Optimizer PDF | Completed; 5 chunk-backed citations, assistant saved, conversation still has both messages. |
| P1, compare DOCX and audio and cite three principles | One bounded re-plan, then controlled refusal; no unverified citations published. |
| P1, explain optimizer role from PDF | Critic accepted; 4 citations and `saved`/`done` events. |
| P2, infer weakest topic from quiz/progress | Accepted with a learning decision and 5 citations; no approval needed for the chosen action. |
| P2, create a learning plan from quiz/progress | Re-planned then refused, so no recommendation or approval was published. Live human approval for a verified plan remains unproven. |
| Fast Chat, `Xin chào` through `execution_mode=auto` | `saved`/`done`, no AgentRun, two messages still available through GET. |
| Standard RAG, ask what Adam is in selected Optimizer PDF | `saved`/`done`, 3 citations, no AgentRun, two messages still available through GET; 45.3 seconds end-to-end. |

The full suite initially exposed three stale tool tests: an import that predated the presentation-module split and an assertion that assumed the shared development workspace had no documents. Only those tests were corrected; tool runtime was not changed. The Learning Decision ranker and policy normalize Vietnamese `đ` before accent folding, so accented study-plan and score/progress requests follow the same decision path. Cancellation/error terminalization uses a fresh DB session after best-effort request-session rollback and expires the caller identity map; regression tests cover a broken request-session rollback and closing an active step. The periodic stale-run reconciler now covers process death that cannot execute request cleanup.

Remaining product risks: Standard RAG logs showed a retrieval deadline around 61 seconds followed by a Hybrid answer with low measured faithfulness (0.48), despite subsequent result validation failure. This is outside the new Agent path and was not changed here. The B0-B3/P0/P1 locked benchmark, P2 decision-quality evaluation, live provider acceptance of a plan that triggers approval, disconnect smoke test through HTTP, distributed checkpoint resume, a downstream Redis-stream consumer, and exact provider cost metering are still outstanding. These tests establish compatibility and selected successful flows, not universal correctness or product readiness.

## Product hardening remediation (2026-09-19)

Verification của lượt hardening đầu đạt **52/52** Agentic tests và **136/136** regression tests trọng yếu. Sau lượt hardening thứ hai, full host suite với PostgreSQL/Redis thật đạt **408/408**, trong đó hiện có **62** Agentic tests; frontend production build/lint, `compileall`, `git diff --check` và PlantUML `-checkonly` đều đạt. Các kết quả này chứng minh contract/runtime regression đã kiểm tra, không thay thế benchmark khoa học hoặc live-provider soak test.

| Audit issue | Implemented control |
|---|---|
| Agent trace leaks inside a shared workspace | Every AgentRun read/decision/recommendation/approval endpoint now requires `AgentRun.user_id == current_user.id`; workspace membership alone is insufficient. |
| Partial claim verification | P0 citation release checks every substantive sentence/list item; P1/P2 additionally require complete Critic claim coverage and supported evidence intersection. |
| Process death leaves `running` state | P0-P2 and edit/reprocess P3 are terminalized. Non-edit P3 closes the stale attempt and queues bounded recovery; exactly one delivery CAS-claims a run lease. `result_ready` restores directly; earlier phases replay with stable IDs/keys. Mid-token resume remains intentionally unsupported. |
| Narrow/stale learner state | Quiz attempts and flashcard reviews append `LearningObservation` and update transaction-locked `LearnerMastery`; profile aggregation combines canonical and remaining legacy signals without canonical data hiding newer activity. |
| P2 step truncation/Vietnamese plan intent | P2 rejects `max_agent_steps < 4`; Coordinator refuses to truncate required steps; policy/ranker normalize Vietnamese `đ`. |
| Approval and cost gaps | Decisions/approvals publish only after accepted verification; resolution requires a completed run; UI reloads persisted approval state and ID; projected/actual estimated cost is budgeted. |
| Cross-user memory cache | Every cache key includes authenticated user ID and conversation invalidation supports scoped and legacy cleanup. |
| Cross-user/PII memory extraction | Message/trigger/dedup queries require the authenticated author; each message is PII-redacted before provider use and extraction fails closed on redaction failure. |
| Retrieval fallback escapes selected documents | pgvector fallback, PostgreSQL FTS (the `bm25` compatibility channel), vector, native assets and final hybrid results retain the document whitelist. |
| RAG-only uses non-document facts | Standard RAG-only excludes Memory/Memori/graph as evidence. Explicit previous-answer follow-ups receive bounded untrusted dialogue JSON for reference/structure only; factual claims still require current canonical sources and current citation numbers. Agent RAG-only accepts only scored canonical document chunks and disables learner decisions/attachment evidence. |
| Reindex availability/citation loss | Retrieval selects the latest version that actually has chunks; reindex keeps the prior published version available; published versions are immutable and Celery redelivery reuses their stable chunk IDs. |
| Queue dispatch leaves `QUEUED` jobs | OCR/index/enrichment dispatch failures terminalize the child job; initial OCR dispatch marks its job `ERROR` and preserves an existing published document version. |
| Agent loses context/attachments | User-authored recent conversation turns are context-only inputs, not evidence. Complex Hybrid image requests run bounded visual analysis and create typed image Evidence without persisting raw image data; simple image and image-generation requests retain the established flow. |

## Second hardening pass (2026-09-19)

| New audit issue | Implemented control |
|---|---|
| AgentRun completed before the assistant response existed | Chat runs defer terminalization. `Message`, relational citations, `AgentRun.response_message_id`, terminal run state and the `completed` outbox event are flushed and committed in one transaction. The completed SSE is emitted only after that commit. |
| Index lock disappeared at intermediate commits | The index worker holds a PostgreSQL session advisory lock on a dedicated connection across all progress commits. Chunk rows, document publication state and terminal index-job state share the final transaction; retry repairs document state when immutable chunks already exist. |
| Agent roles followed fixed wrappers | Coordinator planning classifies the goal as semantic, lexical or relational. Current Evidence Agent routes semantic/neutral and lexical aliases through text vector/FTS, relational through vector/FTS/graph, and explicit visual/table/multimodal goals through their native channels. Capability-aware neutral native discovery remains W03/A02 TARGET. Learning Decision Agent selects diagnostic-gap or action-ranking tools from learner state. Critic retains bounded `accept`, `retrieve_more`, `revise` and `refuse` choices. |
| Quiz/flashcard retry duplicated learner state | Practice mutation requests require an idempotency key backed by a partial unique database index. Duplicate requests return the existing state without appending another attempt, observation or review count. Flashcard scheduling also updates `LearnerMastery.next_review_at`. |
| Knowledge graph replacement deleted the live graph first | Enrichment builds into a job-scoped staging document ID, validates it, records the new ID, then retires prior graph IDs and mappings. A failed build leaves the previous graph namespace intact. |
| Citation gate rejected provider paraphrases | Draft claims receive deterministic IDs before Critic invocation. The typed Critic result must return every expected ID exactly once; release checks stable IDs and evidence intersections rather than token-subset similarity. |
| `approval_mode` was inert | Frontend sends `approval_mode`. `manual` forces a verified learning action through the approval gate; `auto` retains risk-based action policy. |
| WorkflowOutbox was only a table | The lifecycle-managed dispatcher publishes to a bounded Redis stream, records attempts/publish time, retries and dead-letters exhausted rows. Direct SSE remains the live request channel. |
| Chat images trusted client limits | Both buffered and streaming request schemas validate supported MIME, data-URL MIME consistency, strict base64, file signatures and decoded size against `CHAT_MAX_IMAGE_BYTES`. |

The P2 baseline suite passed **415 tests** with PostgreSQL and Redis configured to the running development services; **68** tests were collected under `tests/agentic` at that checkpoint. The later P3 section below supersedes the old statement that distributed recovery was not implemented.

## P2 retrieval-isolation correction (2026-09-19)

A P2 learner-state request previously failed before `LearningDecisionAgent` ran when document retrieval raised an unexpected exception. The terminal answer then reused the evidence-insufficiency refusal, which incorrectly presented an internal retrieval failure as missing learner evidence.

The runtime now treats document retrieval as optional enrichment only for P2 requests that require a learner decision. A retrieval exception is logged with its traceback and persisted as a failed, retryable tool call with `RETRIEVAL_COLLECTION_FAILED`; the workflow then continues with the user- and workspace-scoped learner profile. The normal evidence merge, Critic verification and citation release gates still apply. P0/P1 and P2 requests that do not require learner-state reasoning remain fail-closed on retrieval exceptions. Generic runtime failures now return a distinct retry message instead of an evidence-insufficiency claim. The learner-intent policy also recognizes `weakest` in addition to `weak` and `weakness`.

Pure learner-state P2 requests with no explicitly selected documents now skip workspace document retrieval and proceed directly to scoped assessment evidence. When documents are selected, retrieval remains an optional enrichment path. Mixed-source packing reserves learner evidence but orders document evidence first so the Draft answers source-analysis requirements before the recommendation. Recommendation intent is distinct from planning intent: phrases such as `learn next`/`học tiếp` select a bounded concept review, while explicit `study plan`, `schedule`, `roadmap`, `kế hoạch`, `lịch học` or `lộ trình` requests select the approval-gated study-plan action. `learning-decision-ranker:v8` excludes generic dated quiz labels and question-shaped flashcard labels, and only ranks concepts with at least two observations, confidence `>= 0.40`, assessment provenance, and a matching adjacent phrase or distinctive technical token unless the user asks generally about their progress. Lower-confidence or unrelated history uses the localized `learning-gap-diagnostic:v7` path without attaching an arbitrary weak concept. Draft prompt `agentic-draft:v6` excludes internal duration, difficulty, ranking and approval metadata, forbids inferring a knowledge topic from a generic assessment title, requires answering supported sub-requests, and injects deterministic response-shape requirements for multipart requests. The release contract now also requires an explicitly requested study plan and its stated duration, preventing a table-only answer from being marked complete when a later planning subtask was omitted. Critic prompt `claim-decision-critic:v7` classifies factual, recommendation, limitation and procedural items, requires semantic entailment rather than exact wording, distinguishes a missing citation marker from an unsupported claim, and requires a cited partial answer when one requested source is supported but another is unavailable. It treats `accept + revised_answer` as a malformed contract and performs at most one bounded text-only repair when the provider violates the typed JSON contract. The final release gate rejects truncated, structurally unbalanced, or request-shape-incomplete output in addition to enforcing the typed citation contract. Only verified factual/grounded items pass the citation gate. A final Critic `refuse` may release a verified factual partial, but always suppresses LearningDecision, StudyRecommendation and HumanApproval. The saved RAGTruth `80%` metric remains a v4 development result until v7 can be rerun with provider quota.

Runtime replay exposed a separate release-gate defect: the Critic accepted all claims and mapped them to valid Evidence IDs, but the draft omitted inline markers on two factual claims. Reconstructing a Markdown table changed deterministic claim hashes, so a second generic claim check rejected the already verified answer. The gate now first patches missing markers in place from Critic-approved Evidence IDs and revalidates the original claim contract. Verified partial reconstruction uses a dedicated evidence-bound contract and remains the fallback. Frontend terminal rendering also reads `payload.status`, preventing a `completed(status=refused)` outbox envelope from briefly appearing as a successful workflow.

A later live replay found a punctuation-boundary variant of the same class: inserting a marker after a semicolon merged two deterministic claims and shifted every following ordinal claim ID. `supervisor-dag-p3:v8` inserts repaired markers before `.`, `!`, `?`, `,`, `;` and `:`, preserving the exact claim catalog that the Critic verified. A regression reproduces the `claim; however, claim` case and requires the repaired draft to pass the full release contract.

The same replay also exposed provenance drift: retrieval executed the `v2` tool contracts while `AgentRun.provenance_json.tool_versions` still contained copied `v1` strings. `supervisor-dag-p3:v9` reads the version constant from the retrieval adapter, and the integration suite requires all four retrieval variants to match the registered runtime version.

Verification: the complete Agentic suite passed **62/62 tests** in Docker, including a PostgreSQL integration regression that forces document retrieval to raise `ValueError` and verifies that P2 completes from assessment evidence while preserving the failed tool trace.

## Third hardening pass (2026-09-20)

| New audit issue | Implemented control |
|---|---|
| P2 collapsed `None` and skipped the full document corpus | `ExecutionContext` preserves `document_ids=None` and carries an explicit `evidence_scope`: `all_documents`, `selected_documents` or `learner_only`. Only an actual learner-only intent skips document retrieval. |
| Failed runs could emit `failed` followed by `completed` | Deferred Chat execution returns one terminal result without terminalizing early. Finalization creates exactly one `failed` or `completed` event matching the terminal state. |
| Graph staging was visible in the active workspace | Enrichment builds in a separate job-scoped workspace/working directory, validates there, then publishes under a job-scoped active document ID while holding an exclusive workspace advisory lock; graph readers hold the matching shared lock. A failed active insert deletes its partial job-scoped ID before unlocking. Namespace status accepts versions 1 and 2. |
| Empty or truncated indexing could publish READY state | Indexing fails closed when chunking produces no chunks or embedding cardinality differs from chunk cardinality. Publication is not reached in either case. |
| Recommendation/approval could survive a failed response commit | Learning decision, recommendation, approval, assistant message, citations, terminal run and terminal outbox event now share the deferred final transaction. |
| Outbox replicas could overtake events in one run | The dispatcher only selects the lowest unpublished sequence per run. A retrying or dead-letter predecessor blocks later events for that run. |
| Learner legacy fallback could re-import old canonical sources | Canonical observation source IDs are queried across the complete user/workspace history, independently of the 200-observation aggregation window. |
| Flashcard reset left learner review scheduling active | Reset also clears matching `LearnerMastery.next_review_at`; an unknown `card_id` fails and the HTTP API returns 404. |
| Deferred trace lost budget/model audit fields | `WorkflowResult` carries complete usage, model/provider audit fields, deferred events and terminal error code into Chat finalization. |
| Diagnose and rank tools were aliases | `diagnose_learning_gaps:v1` now uses a distinct diagnostic algorithm; `rank_learning_actions:v1` retains action ranking. |

Verification for this pass: the final focused real PostgreSQL/Redis suite passed **170/170 tests**, including all **68** tests collected under `tests/agentic`, document preprocessing, graph status and CloudCode generation configuration. The outbox suite was also repeated five times while the live backend dispatcher was running and passed **15/15** after its clock was isolated from that external process. The complete backend suite passed **415/415** in 257.07 seconds. The new P2 rollback test proves that learning recommendation, approval, assistant message and terminal transition all disappear together on rollback. Frontend production build transformed 3,932 modules and targeted lint passed; Ruff, `compileall`, `git diff --check`, migration current/head and PlantUML `-checkonly` for all 12 diagrams passed. A first host attempt produced 27 database setup errors and one Redis fixture failure because stale `server/.env` values pointed to nonexistent `ragdb` and port `6379`; those were environment failures, not counted as passing tests. The final full suite emitted three external SWIG/FAISS deprecation warnings and a post-exit console flush warning, with exit code 0.

## P3 supervisor, typed DAG and durable recovery (2026-09-20)

P3 is now the product default for requests that the existing `ComplexityRouter` sends to `multi_agent`. It does not replace Fast Chat, Standard RAG, Vision/Image Generation or Study tools. P0-P2 remain versioned compatibility variants for regression and scientific comparison.

| Control | Implemented behavior |
|---|---|
| Supervisor contract | `CoordinatorAgent` emits a typed plan; `AgentCapabilityRegistry` resolves allowed agent/tool versions; `PlanValidator` rejects cycles, missing dependencies and unregistered capabilities before execution. `DagScheduler` then claims only dependency-ready tasks from the validated levels; specialized `task_type` handlers remain explicit. |
| Selective parallelism | The scheduler runs only independent Evidence and conditional Learner branches concurrently. Draft waits for both; Critic is mandatory after Draft; citation/policy gate is terminal. |
| Lease ownership | Every P3 step attempt acquires a lease, records an owner, heartbeats before completion and clears the lease on terminal transition. A replay creates the next attempt instead of overwriting audit history. |
| Durable checkpoint | Run state stores sanitized `planned`, `acquisition_ready`, `draft_ready`, `verification_ready` and `result_ready` checkpoints with plan, phase, budget and `top_k`. The last checkpoint stores the complete typed `WorkflowResult` before deferred finalization. Provider credentials and raw image bytes are not checkpointed. |
| Recovery worker | Stale non-edit P3 runs move to `resume_queued`. One Celery delivery atomically claims the run through CAS `resume_queued -> running` and a tokenized run lease; a duplicate delivery exits without touching the active attempt. It restores `result_ready` without provider calls or replays an earlier phase with stable Evidence IDs and persistent operation idempotency. Recovery is bounded by `AGENTIC_MAX_RESUME_ATTEMPTS`. |
| Atomic finalizer | `AgenticResultFinalizer` is shared by Chat and recovery worker. Assistant message, valid relational citations, public agent citations, recommendation/approval rows, terminal run and terminal outbox event commit once. For edit/reprocess, finalizer flushes without committing; the API commits the replacement USER content, old-branch deletion, new assistant/citations and terminal AgentRun/outbox together. A stale edit run fails closed and is never recovery-published. |
| Outbox poison event | Exhausting an event marks it and every later pending event of the same run `dead_letter`, preserving ordering without leaving permanent pending rows. |
| Graph crash fence | `WorkspaceGraphPublication` marks `publishing/stable/failed`. Graph readers serve only `stable`, so a hard kill during active publication hides the potentially partial graph until a successful retry. |
| Memori shared conversation | Cache invalidation discovers conversations in which the user authored a message, not only conversations created by that user. |
| Upload/index security | The legacy `/process` router and source file were removed. Upload/indexing has one Celery path with workspace ACL, jobs, lock/idempotency and fail-closed embedding cardinality checks. |
| Migration quality gate at this checkpoint | Head was `chunk_fts_index_v1`; model metadata includes run recovery leases, decision idempotency, native multimodal indexes, text vector index and expression GIN full-text index; `alembic check` reported no drift. Current source head is `ingestion_product_guards_v1`. |

Recovery guarantee is deliberately bounded. A hard process loss can resume a non-edit P3 run at `result_ready` or replay a prior phase idempotently in the same run. Stable UUID5 Evidence IDs and operation keys prevent duplicate Evidence, Decision and outbox rows during replay. It does not resume from the middle of a provider token stream. A deliberate client disconnect still cancels the request workflow. Therefore this is durable run recovery, not a general exactly-once distributed workflow engine.

Historical verification at the initial recovery/atomic-edit checkpoint: the exact one-command backend gate `docker compose exec -T backend pytest -q` passed **427/427** inside the container, including the eight cross-repository contracts through read-only `/server` and `/frontend` mounts. New concurrency and replay tests proved a single recovery claimant, stable Evidence/Decision/event cardinality, scheduler dependency gating, edit finalizer rollback isolation, stale-edit reconciliation and worker-level fail-closed behavior. The newer 2026-09-26 hardening result is recorded below and supersedes this checkpoint count. Repo-wide server Ruff, `compileall`, `alembic current/check`, frontend lint/build, Archify render/check and PlantUML `-checkonly` were quality gates at that checkpoint; Archify sources were removed on 2026-10-05. The migration head is `agent_recovery_lease_v1`.

The focused tests cover P3 DAG order, cycle/tool rejection, mandatory Critic, checkpoint restore without provider calls, exactly-once finalization, stale-run queueing, outbox cascade, graph fail-closed reads, shared-conversation Memori invalidation and removal of `/process`. These gates demonstrate implementation and regression behavior; live-provider soak tests and comparative P3 scientific quality remain separate acceptance work.

## Edit and exhausted-recovery race hardening (2026-09-26)

| Audit issue | Implemented control |
|---|---|
| A failed P3 Edit could still replace the old branch | `WorkflowResult(status=failed/cancelled)` stops before `AgenticResultFinalizer`; the run is terminalized through the independent cleanup session, Chat emits `ERROR`, and no assistant `SAVED` event is created. The Edit endpoint also treats both `FAILED` and `ERROR` as terminal failure signals. |
| Cache, guardrail and sanitizer paths committed during Edit | `ChatPipeline` has one transaction gate. Every former direct `session.commit()` now delegates to it; edit/reprocess requests flush only until the API publishes the branch. Every assistant created for Edit is tagged with `edit_staged` and the target message ID for deterministic cleanup. |
| Concurrent edits could publish two replacement answers | The Edit endpoint owns a conversation-scoped PostgreSQL session advisory lock for the complete SSE lifetime. A second Edit receives HTTP 409. Before publication, the API also compares the current ordered branch IDs with the original snapshot and fails closed if they differ. |
| Failed/disconnected Edit cleanup depended on seeing `SAVED` | Cleanup queries all staged assistant rows by target metadata, restores the original target content/model/metadata and deletes staging even when disconnect occurs before `SAVED`. ORM identifiers needed after commits are snapshotted as UUID values before streaming. |
| An exhausted recovery delivery could fail a newly claimed run | Exhaustion now locks and fails only an unclaimed `resume_queued` run whose response and recovery lease are empty. If another worker has moved it to `running` or holds the row lock, the stale delivery performs no terminal transition. |

The dedicated regressions exercise both `ERROR` and `FAILED`, failed P3 results before finalization, early-path flush-only behavior, two concurrent Edit sessions, successful branch publication and a stale exhausted delivery racing a new recovery claimant. At this checkpoint, `docker compose exec -T backend pytest -q` passed **439/439** on 2026-09-26 with PostgreSQL and Redis services active; the Agentic collection contained **80 tests**. The run emitted one external FAISS/NumPy deprecation warning and no test failure. Targeted Ruff and Python compilation passed, and all eight Archify HTML pages were regenerated and passed `archify check`.

## Shared writer lock, Study outbox and P3 evidence quality (2026-09-26)

| Audit issue | Implemented control |
|---|---|
| Edit branch CAS raced a normal Send | Streaming Send, buffered Send and Edit now acquire the same conversation-scoped PostgreSQL session advisory lock before pipeline writes and hold it to terminal cleanup. Buffered response materialization also completes before release. A concurrent writer receives HTTP 409; branch CAS remains a second fail-closed check. |
| Study artifact survived a failed Edit | Study `Job` creation accepts a flush-only mode. Edit stages the Job in its branch transaction and dispatches only after successful `SAVED + DONE` publication. Rollback removes both the staged response and Job. |
| Process/broker failure after Study commit | `Job.runtime_metadata_json.dispatch` is the durable pending/published record. The application reconciler retries pending rows with backoff. Dispatch uses row locks, and the Study worker uses a session advisory lock plus terminal-state check to make duplicate delivery harmless. |
| Dense learner profile displaced document evidence | Mixed-source P2/P3 packing keeps primary learner evidence, at most one additional learner signal, reserves remaining `top_k` slots for document evidence, and places document evidence first for drafting. The same rule applies after retrieve-more. |
| Cross-source Vietnamese prompt routed to lexical only | `đối chiếu`, `mâu thuẫn`, `khác biệt`, multiple-source and equivalent English terms select relational retrieval before lexical intent, preserving vector + FTS + graph + native visual/table coverage. |
| Markdown table header failed the claim gate | Deterministic claim extraction recognizes a header followed by a table separator and excludes only that structural row; data rows still require valid citations and Critic coverage. |

Final verification for this pass: the one-command backend suite passed **439/439** in 166.29 seconds, including **80** Agentic tests and the new Send/Edit lock, Study rollback/dispatch/broker-outage, relational routing, evidence-balance and Markdown claim regressions. Frontend production build transformed 3,932 modules and ESLint passed. Targeted Ruff, `compileall`, `git diff --check`, `alembic current`, `alembic check`, all eight Archify showcase pages and PlantUML `-checkonly` for all 14 diagrams passed. The only backend warning was the external FAISS/NumPy deprecation warning.

## Xác minh source hiện tại - 28/09/2026

- Toàn bộ backend: `541 passed` trong `468.60s`; còn hai cảnh báo deprecation từ FAISS/NumPy và CLIP tokenization bên ngoài mã dự án.
- Nhóm test Agentic: `104` test được collect và đều pass trong full suite.
- Hai integration test RAG giữ database, Redis, retrieval và persistence thật nhưng dùng provider fixture deterministic. Quality gate không còn phụ thuộc quota/account/mạng bên ngoài; runtime production vẫn fail rõ khi không còn provider.
- Live CloudCode trả `429 RESOURCE_EXHAUSTED` trong lần thử ngày 28/09, nên benchmark Critic v5 chưa có kết quả hợp lệ. Metric RAGTruth `80%` vẫn thuộc prompt v4.
- Đây là kiểm thử hồi quy phần mềm, không phải kết quả benchmark và chưa chứng minh các claim nghiên cứu.

## Final hardening verification (2026-09-28)

This checkpoint supersedes every earlier test-count statement in this audit.

| Final control | Verified behavior |
|---|---|
| Citation repair | Missing inline markers are patched into the original draft from Critic-verified Evidence IDs. Repeated identical claims are patched occurrence-by-occurrence in draft order; Markdown table normalization does not invalidate deterministic claim identity. Partial reconstruction remains a fail-closed fallback. |
| Terminal publication | `AgenticResultFinalizer` independently rejects `failed` and `cancelled` results. Chat never creates an assistant message or `SAVED` event for those states. Edit rereads its target after acquiring the conversation advisory lock. |
| Terminal UI | Both `completed` and `failed` envelopes use `payload.status`; `refused` and `cancelled` are rendered as their real terminal state in the header and timeline. |
| Memory graph recall | The three outer memory branches still run in parallel with isolated sessions. Vector and triplet reads inside one graph branch run serially because they share one `AsyncSession`, preventing concurrent-operation failures. |
| Recovery isolation | The `agentic` queue has a dedicated Celery worker (`concurrency=2`, `prefetch=1`). Long indexing work can no longer occupy every process able to claim a P3 recovery lease. Active queue inspection confirms the index worker consumes only `index/default` and the recovery worker consumes only `agentic`. |
| Sparse retrieval scale | The production `bm25` compatibility channel executes workspace/document-scoped PostgreSQL FTS against `idx_chunks_fts_simple`; it no longer loads and tokenizes every workspace chunk in Python. Pure-Python BM25 remains a deterministic fallback only. |
| Multimodal route scope (source review 31/10) | Current neutral/semantic and temporal aliases force vector/FTS; temporal evidence is timestamped transcript text. Relational adds graph. Native visual/table channels require the corresponding intent/alias. Neutral capability discovery is W03/A02 TARGET, not a verified default. Historical suite receipts do not override these current channel definitions. |
| Test isolation | Pipeline tests no longer consume live provider quota. A deterministic provider replaces only the external model boundary while real retrieval, database, Redis and finalization remain active. |

Verification gates:

- Backend in an isolated Docker product container: **541/541 passed** in **468.60s** with `docker compose run --rm --no-deps backend pytest -q`; the two warnings are external FAISS/NumPy and CLIP tokenization deprecations. `pytest.ini` pins `testpaths=tests`, preventing repository-wide collection from traversing benchmark data.
- Agentic collection: **104 tests**, all included in the passing full suite. Focused retrieval/Agentic/native-multimodal regression: **56/56 passed**.
- Server Ruff: passed. Frontend ESLint and production build: passed; **3,981 modules** transformed.
- Production dependency audit: `npm audit --omit=dev` reports **0 vulnerabilities**.
- Database at this 28/09 checkpoint: `chunk_fts_index_v1 (head)` and `alembic check` reported no schema drift; this is not the current source head.
- Runtime: API health and readiness pass; all Docker services are healthy, including the dedicated Agentic worker.
- Database migration at this checkpoint: downgrade to `native_multimodal_index_v1` and upgrade back to `chunk_fts_index_v1` both completed; the GIN index existed and `alembic check` reported no drift. Later migration `ingestion_product_guards_v1` requires its own deployment check.
- Documentation: all **10/10** Archify HTML diagrams render/check and all PlantUML sources pass syntax validation with PlantUML 1.2025.4 available in this environment.

This establishes a release-candidate quality gate for the implemented contracts. It does not
constitute a mathematical proof of universal correctness or the still-separate scientific
claim that P3 outperforms the registered baselines; those require production SLO observation,
load/fault testing and the locked research benchmark.

### Focused recheck after the latest working-tree changes

The current product image intentionally excludes `pytest`; test dependencies were installed in
an ephemeral container from `requirements-test.txt`. The focused Agentic, native multimodal,
public-dataset adapter and video-upload policy suite passed **135/135**. This recheck also fixed a
release-gate regression in which a partial factual answer could retain a separately generated
learning recommendation without a supported recommendation claim. Partial answers now suppress
that decision unless the Critic explicitly supports the recommendation with matching evidence.
The frontend production build passed with **3,981 modules** transformed.

## Evaluation runner

Run from `server/` after replacing the template IDs/answers/evidence with an approved dev split:

```powershell
python -m evaluation.runner `
  --dataset evaluation/benchmark.dev.jsonl `
  --split dev `
  --validate-only

python -m evaluation.runner `
  --dataset evaluation/benchmark.dev.jsonl `
  --split dev `
  --configuration all `
  --model auto `
  --top-k 5 `
  --seed 20260914
```

The runner writes immutable per-configuration provenance, JSONL predictions, metric JSON, `run_manifest.json` and one summary CSV in a timestamped directory. `--validate-only` checks the selected split without loading DB/provider services and rejects template rows, missing runtime user/workspace scope, duplicate case IDs or mixed dataset versions. It refuses the `test` split unless `--allow-test` is explicitly supplied for a pre-registered final run. Locator scoring includes modality, page/paragraph, bbox, slide, sheet/cell/row/column, URL/span and audio/video timestamps. Matching is one-to-one and constrains only locator fields declared by the gold item, so extra predicted provenance is not penalized; citation markers are removed before answer EM/F1. B0-B3 share one deterministic bilingual refusal detector; P0/P1 use the workflow's terminal decision. Correctness is averaged only over answerable cases, citation metrics only over cases with gold evidence, and refusal accuracy over all cases; exported metrics include each denominator. B1-B3 and P0/P1 all publish only evidence explicitly cited by the final answer, so citation metrics use one definition across configurations; the persistent P0/P1 run trace retains the complete retrieved evidence bundle. B3 runs in a temporary conversation with response cache and conversation background tasks disabled, then deletes that conversation so one configuration cannot contaminate another through history, summaries or memory extraction. A run containing failed predictions exits unsuccessfully after preserving diagnostics; `--allow-run-errors` exists only for debugging and must not be used for reported experiments.

## E2E retrieval failure classification (2026-10-06)

The live local E2E run found `search_semantic_evidence` timing out at 60.8 seconds while the Agent reported a successful evidence-insufficiency refusal. For document-answer requests without a learner decision, the workflow now records a terminal failed run with the tool error code when retrieval fails and leaves no evidence. A successful empty retrieval still produces a grounded refusal. Learner-decision requests retain their separate scoped-profile degradation policy. This corrects run status and evaluation accounting; it does not improve retrieval latency or guarantee source coverage. See [E2E comparison](reports/history/E2E_COMPARISON_2026_10_06.md) for the fresh-upload result, diagnostic runs and remaining gaps.
