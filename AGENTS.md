# TheDocAI Repository Instructions

Instructions for coding agents working on this repository. Read this file
before editing; `fe/AGENTS.md` adds frontend-specific rules. Explicit user
requests define the task scope. Source snapshots under documentation are
evidence, not active instructions for the application.

## Working Scope

- The product is in submission maintenance: inspect, document, verify, and
  fix requested defects. Do not expand features or revive retired UI without
  an explicit request.
- Read the affected source before editing. Use
  [CODEBASE_INVENTORY](docs/CODEBASE_INVENTORY.md) to locate modules, but verify
  paths and contracts against the actual checkout.
- Keep changes within the affected domain. Reuse existing helpers, typed
  contracts, renderers, and UI primitives.
- Preserve unrelated working-tree and staged changes. Do not commit, push,
  untrack files, or perform destructive Git operations unless requested.
- Do not append dated fixes, deployment diaries, or test totals here. Keep
  instructions actionable; detailed architecture and evidence belong in docs.

## Repository Structure

This is a navigation map, not an exhaustive list of generated files.

```text
doc-chat-ai/
|-- AGENTS.md
|-- README.md
|-- .gitignore
|-- .github/
|   `-- workflows/
|       `-- frontend.yml              # Frontend CI checks
|-- docker-compose.yml               # Local application stack
|-- docs/
|   |-- README.md                    # Documentation entry point
|   |-- INSTALLATION.md
|   |-- API_REFERENCE.md
|   |-- CODEBASE_INVENTORY.md
|   |-- PROJECT_OVERVIEW.md
|   |-- IMPLEMENTATION_PLAN.md        # Frozen scope and maintenance policy
|   |-- DOCUMENTATION_STATUS.md
|   |-- DOCUMENTATION_CATALOG.md
|   |-- documentation_manifest.json
|   |-- ERD_DIAGRAM.md
|   |-- SYSTEM_ARCHITECTURE_DIAGRAM.md
|   |-- RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md
|   |-- MANUAL_CHAT_TEST_PLAN.md
|   |-- final/                       # Study guide and handover
|   |-- demo/                        # Demo sources, skills and scenario
|   |-- cleanup/                     # Receipts, archive map and docs audit
|   |-- reports/
|   |   |-- final/                   # Final report and frozen source snapshots
|   |   `-- acceptance/              # Verification plan and dated evidence
|   |-- research/                    # Experiment matrix, protocols and review labels
|   |-- specifications/              # API, OpenAPI, schema and use-case contracts
|   `-- uml/
|       |-- index.html               # Local diagram browser
|       |-- surfaces/                # Four AI interaction architectures
|       |-- erd/                     # Full schema and fourteen data domains
|       |-- usecases/                # Overview and nineteen use-case groups
|       `-- design/                  # Deployment, sequence, state and class
|-- fe/
|   |-- AGENTS.md
|   |-- README.md
|   |-- package.json
|   |-- package-lock.json
|   |-- Dockerfile.production        # Node build stage and static Nginx
|   |-- nginx.conf
|   |-- vite.config.ts
|   |-- public/
|   `-- src/
|       |-- components/              # Domain UI and shared primitives
|       |-- hooks/
|       |-- lib/                     # API, turn controls and helpers
|       |-- pages/
|       |-- routes/
|       |-- stores/
|       |-- types/
|       |-- utils/
|       |-- App.tsx
|       |-- main.tsx
|       |-- index.css
|       `-- workspace.css
`-- server/
    |-- Dockerfile
    |-- Dockerfile.security-patch
    |-- requirements.txt             # Heavy dependency layer
    |-- requirements-extra.txt       # Additional dependency layer
    |-- .env.example                 # Configuration template, not credentials
    |-- alembic.ini
    |-- alembic/
    |   |-- env.py
    |   |-- script.py.mako            # Migration generation template
    |   `-- versions/
    |-- config/
    |   `-- tokenizers/              # Required offline tokenizer assets
    |-- storage/                     # Private runtime data
    |-- sqlite.db                    # Local semantic cache, when present
    |-- faiss.index                  # Local semantic cache, when present
    `-- app/
        |-- main.py
        |-- api/
        |   |-- deps.py
        |   `-- v1/                  # API controllers and dependencies
        |-- core/
        |   |-- config.py
        |   |-- security.py
        |   |-- email.py
        |   |-- engines/
        |   |   |-- ocr.py
        |   |   |-- pdf_routing.py
        |   |   |-- paddleocr_engine.py
        |   |   `-- surya_engine.py
        |   `-- processors/
        |-- db/
        |   |-- session.py
        |   |-- models.py
        |   |-- execution_models.py
        |   |-- team_task_models.py
        |   |-- notebook_assistant_models.py
        |   `-- repos/
        |-- middleware/
        |-- models/                  # Shared enums and compatibility types
        |-- schemas/                 # Pydantic request/response contracts
        |-- queue/
        |   |-- celery_app.py
        |   `-- tasks/
        |       |-- ocr.py
        |       |-- normalize.py
        |       |-- index.py
        |       |-- enrichment.py
        |       |-- agentic.py
        |       |-- study.py
        |       `-- memori_tasks.py
        |-- storage/                 # Object-storage integrations
        |-- utils/
        `-- services/
            |-- agentic/             # Actors, teams, tasks and lifecycle
            |   |-- actor_execution.py
            |   |-- team_scheduler.py
            |   |-- team_task_store.py
            |   |-- team_reuse.py          # Revalidate committed public sources
            |   |-- tool_registry.py
            |   |-- actor_wait.py
            |   |-- actor_approval.py
            |   |-- actor_recovery.py
            |   |-- action_journal.py
            |   |-- finalizer.py
            |   `-- adapters/
            |-- agents/              # Fixed research-workflow roles
            |-- analytics/
            |-- auth/
            |-- conversation/        # Chat admission and publication
            |   |-- chat_pipeline.py
            |   |-- turn_runtime.py
            |   |-- evidence_policy.py
            |   |-- evidence_review.py
            |   |-- execution_store.py
            |   `-- execution_exporter.py
            |-- core/
            |   |-- tokenizer_cache.py
            |   `-- rag/             # RAG service, factory and status
            |-- documents/           # Ingestion, normalization and chunking
            |-- generation/          # Response and media generation
            |-- infrastructure/
            |   `-- ai_providers/    # Provider adapters and model probes
            |-- learner/             # Learner state and decision policy
            |-- memori/              # Personal memory and provenance
            |-- notifications/
            |-- quality/
            |-- rag_patterns/
            |   |-- contracts.py
            |   |-- orchestration/
            |   |   `-- evidence_first.py
            |   |-- pipeline/
            |   `-- patterns/
            |-- search/
            |-- study/               # Study runs, notebook and file exports
            `-- tools/
```

Host dependencies, caches, logs, and private storage contents are not source
modules. Test/evaluation suites and development scripts are archived outside
this submission checkout; do not recreate them merely because an old report
mentions a path.

## Commands And Environments

Run Compose commands from the repository root.

| Purpose | Command or entry point |
| --- | --- |
| Inspect services | `docker compose ps` |
| Validate Compose without printing configuration | `docker compose config --quiet` |
| Backend logs | `docker compose logs --tail 100 backend` |
| Agent worker logs | `docker compose logs --tail 100 celery-worker-agentic` |
| Start an already configured stack | `docker compose up -d` |
| First installation | Follow [README](README.md) and [INSTALLATION](docs/INSTALLATION.md) |
| Inspect migration heads without applying them | `docker compose exec backend alembic heads` |
| Frontend checks | Commands in [fe/AGENTS.md](fe/AGENTS.md) |

Frontend: `http://127.0.0.1:5173`; backend: `http://127.0.0.1:8000`.
Frontend development on the host uses port 5174.

Docker frontend serves a built bundle with Nginx, not Vite hot reload. Backend
source is bind-mounted; loading a Python change may require restarting the
affected API or worker. Before a restart or deployment, check active jobs,
agent runs and pending waits using existing lifecycle controls. Do not
interrupt user work or rebuild the entire stack for a documentation change.

Six dedicated workers handle OCR/conversion, indexing, enrichment, agents,
study, and memory. A worker container is infrastructure, not one Agent identity
or one teammate.

## Dependency And Code Conventions

- Python: use `snake_case`, typed contracts, and absolute `app.*` imports.
  Put API handlers in `app/api/v1`, validation DTOs in `app/schemas`, and
  business logic in the relevant service domain.
- Keep asynchronous database ownership explicit. Concurrent workers need
  separate `AsyncSession` instances; do not share one session across tasks.
- Preserve transaction boundaries, locks, idempotency keys and commit-before-
  dispatch/publication. Do not catch an error and report success.
- `server/requirements.txt` is the frozen heavy build layer. Routine additions
  belong in `requirements-extra.txt`; do not modify dependencies without need
  or install packages into serving containers.
- Preserve CPU-only model dependencies. Dependency work requires a separate
  candidate image, compatibility checks and a deliberate rollout.
- Frontend dependencies use the checked-in lockfile and `npm ci`.
  Do not install host dependencies for a docs-only change.
- Schema changes require reviewed Alembic migrations. Do not apply migrations,
  reset databases, backfill production rows or change model budgets as an
  incidental part of another task.

## Runtime Invariants

- Keep Chat, independent Agent, Agent Team and Notebook scopes distinct.
  Shared `TurnRuntime` does not imply shared private history or identical tools.
- The fixed P0-P3 research workflow is not a user-created Agent Team.
  An independent Agent is not automatically a subagent.
- Team concurrency follows available members, task dependencies and the shared
  root budget; do not introduce a fixed two-teammate batch limit.
- Keep budget leases disjoint. Do not give each teammate a new full root budget,
  renew deadlines on retries, or silently increase tool/token limits.
- Team tasks/attempts use exclusive claims, root-first locking and atomic
  result/outbox commits. Publish public work only after commit.
- Preserve independent task results and addressed messages. A completed tool,
  task or run is not proof that the overall user request has been answered.
- Stop requires server acknowledgement and must fence late callbacks and
  child work. Reconnect is a read-only reconciliation, not a new model request.
- Clarification, approval and recovery bind the original owner, room, actor,
  branch, revision, arguments, sources, nonce and expiry where required.
  Continue only eligible checkpoints with the remaining budget.
- Never replay a side effect with an unknown outcome. Do not turn recovery
  into automatic execution of an interrupted model/tool.
- Keep approved memory separate by user, Agent, group and room. Peer text,
  summaries and recalled memory are not verified document evidence.
- Notebook requests stay page/thread scoped. Preserve Markdown, draft promotion,
  exact passage anchors, source versions and stale-page checks.
- Notebook insert/copy/export remain explicit user actions. Do not restore the
  edit-proposal UI or internal-research panel, add journey setup controls, or
  re-enable web-search UI as unfinished work.
- Preserve supported Study actions, server-side quiz grading, artifact lineage
  and authenticated downloads. Do not convert client-supplied scores or
  assisted practice into independent mastery observations.

## Security And Data

- Enforce current workspace membership and resource permissions at the backend,
  including publication, download and queued execution. A model prompt or Agent
  configuration cannot grant access.
- Selected source IDs are an authorization-constrained scope. Missing evidence
  must not silently enable web access, another provider, or extra documents.
- Keep evidence identity/version, citation validation, bounded repair and
  explicit partial/refusal outcomes. Never weaken gates just to get a pass.
- Do not expose chain-of-thought, raw private prompts, tool arguments, OTPs,
  credentials, or token-bearing URLs in logs, docs, traces or fixtures.
- Do not read or modify real `.env`, AI-account credentials, encryption keys,
  or environment tracking rules without task-specific need and authorization.
  Browser `VITE_*` values are public, not secret storage.
- Preserve `server/storage/.credential_encryption_key`, AI accounts, documents,
  extracted assets and live retrieval storage. Do not classify them as rubbish.
- Do not delete Docker volumes, prune images, or run `docker compose down -v`
  without explicit approval for that operation.
- Bundled tokenizer files in `server/config/tokenizers` are required assets.
  Preserve hash verification and offline loading; do not add request-time downloads.
- Keep rate limiting, OTP consumption, OAuth nonce/origin checks, source safety,
  and user/workspace concurrency guards intact.

## Verification

1. Select checks that match the changed behavior. Inspect package scripts and
   CI rather than guessing commands from old notes.
2. For frontend behavior, run typecheck, lint and build; use browser checks
   for layout, interaction and stream lifecycle changes.
3. For backend behavior, use focused regressions on an isolated database or
   archived suite when available. Do not claim absent suites ran.
4. Live model/API tests need authorized accounts, bounded cost and explicit
   scope. Do not call providers, switch models or retry generation implicitly.
5. Record failures, skips, unavailable tools and residual risk. Do not convert
   them into passes or alter stored evidence to match the desired result.
6. Distinguish syntax/build checks, HTTP health, fixture tests and real-model
   answer quality. None alone certifies all architecture paths.

For docs-only changes, validate links, named paths, commands and formatting.
No container restart, migration, image build or AI call is required.

## Documentation And Handoff

- Update [CODEBASE_INVENTORY](docs/CODEBASE_INVENTORY.md) when adding/removing
  meaningful source modules, classes or exported functions. Update this tree
  when module organization changes.
- Behavior changes must update affected API, schema, UML and workflow docs.
  Read [docs/README.md](docs/README.md) for current documentation entry points.
- Label target designs and dated snapshots accurately. Do not rewrite frozen
  reports or evidence as if they describe a newly verified run.
- Keep these instructions focused on reusable rules, not per-turn progress.
- Finish with changed files, checks actually performed, and any remaining
  limitations. Do not claim production readiness or AI accuracy from test totals.
