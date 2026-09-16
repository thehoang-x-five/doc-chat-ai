# P0/P1 Implementation Audit

Status date: 2026-09-16. This document describes executable code, not experiment results.

## Audit matrix

| Configuration or requirement | Status | Executable path |
|---|---|---|
| B0 Direct LLM | Implemented in evaluation runner | `server/evaluation/runner.py` |
| B1 BM25 + LLM | Implemented in evaluation runner | Hybrid retriever with sparse channel only |
| B2 Vector RAG | Implemented in evaluation runner | Hybrid retriever with dense channel only |
| B3 current product RAG | Implemented in evaluation runner | Existing `ChatPipeline` with `execution_mode=rag` |
| Complexity Router | Implemented | Deterministic `fast`, `rag`, `multi_agent` policy after safety checks |
| P0 | Implemented pilot slice | Coordinator -> MultimodalEvidence -> draft -> citation gate |
| P1 | Implemented pilot slice | P0 + atomic claim Critic + bounded retrieve/revise and mandatory re-verification |
| Persistent workflow | Implemented | Run, step, tool, evidence, decision and outbox tables |
| Versioned SSE trace | Implemented | Seven agent events plus legacy Chat SSE compatibility |
| Trace UI | Implemented minimal UI | Live deduplication and persisted event reload by run ID |
| LearningDecisionAgent | Deferred | Not part of P1 runtime |
| Scientific comparison | Not completed | Requires approved/annotated benchmark and locked pilot run |

## Runtime boundary

OCR, ASR, hybrid retrieval, reranking, graph search, quiz, flashcard and TTS remain tools or services. The P1 runtime introduces only `CoordinatorAgent`, `MultimodalEvidenceAgent` and `CriticVerificationAgent`. It does not persist chain-of-thought; trace payloads contain action summaries, evidence IDs, decisions, timing and errors.

`chat_mode` still controls source policy. `execution_mode=auto` preserves Fast Chat and Standard RAG for ordinary requests and selects Multi-Agent only when deterministic complexity signals cross the policy threshold. Explicit `fast`, `rag` and `multi_agent` values are available for controlled experiments.

## Persistence and recovery

Migration `agentic_workflow_v1` creates `agent_runs`, `agent_steps`, `agent_tool_calls`, `agent_evidence`, `agent_decisions`, `human_approvals` and `workflow_outbox`. State updates use row locks/state versions; distributed step execution has lease and heartbeat primitives. Read-only tool calls use backend-generated idempotency keys, reuse in-process results and deduplicate their persistent call records. A disconnected workflow is marked cancelled and emits a terminal structured event. Failure, timeout and cancellation also close any active step, clear its lease and persist a terminal error code instead of leaving a stale `running` step.

The current pilot executes synchronously inside the Chat request. Lease primitives are tested but no distributed Agent worker or outbox dispatcher consumes them yet. Human approval storage exists for future write/destructive tools; P1 currently exposes read-only retrieval tools and does not pause for approval. The global wall-clock deadline is enforced across retrieval, drafting and verification rather than restarted for each call.

Token use is currently estimated from text length because the shared provider contract does not return canonical usage for every provider. Provider cost is not yet metered, so `cost_usd` remains `0`; the cost budget field is a contract placeholder and must not be described as an enforced monetary limit until provider-normalized usage and a versioned pricing table exist.

## Verification status

- Agentic unit/API/PostgreSQL integration and chat-mode regression: **37 tests passed** in Docker after the latest contract tightening.
- Existing RAG streaming, end-to-end pipeline and postprocess regression: **27 tests passed** in Docker.
- Static Chat flow contract: **17 tests passed** locally.
- The P1 integration suite covers `accept`, `revise -> re-verify -> accept`, step-budget exhaustion and provider failure cleanup; read-only tool idempotency and global deadline accounting have unit coverage.
- Python compile for Agent, Chat, API and evaluation modules: passed.
- Frontend production build: passed (`3931` modules transformed).
- PostgreSQL migration chain is at `remove_document_tags_v1 (head)`, which includes `agentic_workflow_v1`. Destructive downgrade was not executed against the active development database.
- `alembic check` no longer reports drift for the new Agent tables. It still reports pre-existing drift for chunk embeddings/index, conversation summary JSON type, conversation/user nullability and a routing-adjustment index; those are outside the P1 migration and must be resolved separately.
- B0-B3/P0/P1 scientific pilot: not run because the checked-in JSONL is an explicit schema template, not an approved annotated dataset.

No claim that P1 outperforms B3 or any baseline is supported until the same locked benchmark/configuration has produced saved outputs.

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
