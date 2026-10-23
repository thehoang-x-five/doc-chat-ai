# Repository Guidelines for TheDocAI

## Project Overview
TheDocAI (formerly doc-chat-ai/RAG-Anything) is a full-stack AI knowledge assistant system leveraging RAG (Retrieval-Augmented Generation), advanced OCR (**PaddleOCR PP-OCRv5 mobile** for standalone images and sub-OCR, **PPStructureV3** for scanned PDFs and layout extraction, **Docling** for digital docs, Surya legacy retained, PDF routing via `server/app/core/engines/pdf_routing.py`), structure-aware chunking built on LlamaIndex SentenceSplitter, configurable local text embeddings, GIN-backed PostgreSQL full-text lexical retrieval, native CLIP image/table asset indexes merged through weighted RRF, and a specialized Memory Graph (Memori) with optional strict Neo4j enforcement. P3 neutral queries discover text, image and table evidence even without explicit modality words. Native audio/waveform and continuous-video embeddings are not implemented; media retrieval uses timestamped ASR text and sampled video keyframes.

The runtime is centered on the conversation-aware `ChatPipeline` and includes the bounded P0-P3 four-Agent path with typed plans, persistent evidence/trace, Critic verification, atomic finalization and non-edit recovery. Product state is documented in `docs/AGENTIC_RUNTIME_AUDIT.md` and `docs/uml/07_agent_full_flow.puml`; scientific claims still require the locked experiments defined in `docs/RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md`.

## Target Audience for this Document
**AI Coding Agents**: When performing tasks in this repository, you MUST follow these directory structures, dependency rules, and architectural guidelines to maintain consistency.

---

## 🏗️ Directory Structure & Module Organization

```text
TheDocAI/
├── AGENTS.md                 # 🤖 AI Guidelines & Rules (This file)
├── docker-compose.yml        # 🐳 Main deployment config (Bind mounts enabled)
├── docs/                     # 📚 System Architecture & Documentation
│   ├── README.md             # Project & Setup documentation
│   ├── ERD_DIAGRAM.md        # Database schema diagrams
│   ├── MANUAL_CHAT_TEST_PLAN.md # Current manual chat regression plan
│   ├── AGENTIC_RUNTIME_AUDIT.md # Current P0-P3 implementation and remaining gates
│   ├── FOUR_AGENT_PRODUCT_ARCHITECTURE_REPORT.md # Agent product architecture
│   ├── RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md # Thesis problem, datasets, baselines, metrics and experiment protocol
│   ├── SYSTEM_ARCHITECTURE_DIAGRAM.md
│   ├── reports/              # Weekly reports, DOCX report and paper matrix
│   ├── research/             # General research notes and engineering references
│   └── uml/                  # Ten source-current detailed PlantUML flows
├── scripts/                  # Repository maintenance scripts
│   ├── generate_codebase_inventory.py
│   └── generate_paper_review_workbook.py # Regenerates the thesis paper-review workbook
├── frontend/                 # 💻 Web UI (React + Vite)
│   ├── Dockerfile            # Vite Dev Server Setup (Hot Reload)
│   ├── package.json          # Node dependencies & UI scripts
│   ├── tailwind.config.ts    # Styling configuration & design tokens
│   └── src/                  # Frontend Source Code
│       ├── App.tsx           # Main React component, routing wrapper
│       ├── main.tsx          # React DOM entry
│       ├── routes/           # 🗺️ Core Pages (Dashboard, Chat, KnowledgeBase, Study Tools, MemoryManagement, AIConfig, Settings/Profile)
│       ├── components/       # 🧩 UI Component folders (ai-config, auth, chat, common, layout, memori, search, study, ui)
│       ├── hooks/            # 🪝 React Hooks (e.g., useMemori.ts)
│       ├── lib/              # 🔌 Utilities & Connections
│       │   ├── hooks/        # Specialized logic hooks (useCitations, useMessages)
│       │   ├── i18n/         # Internationalization and translation files
│       │   ├── multilingualSpeech.ts # Shared Vietnamese/English browser TTS segmentation
│       │   ├── providerStatus.ts  # Shared five-state provider/model/credential UI mapping
│       │   └── api.ts        # Axios client
│       ├── utils/            # Shared TS utilities (file.ts)
│       └── types/            # TypeScript interfaces
└── server/                   # 🧠 Backend (FastAPI + Python)
    ├── Dockerfile            # Multi-layer build configuration
    ├── requirements.txt      # 📦 FROZEN – DO NOT EDIT (see §2 below)
    ├── requirements-extra.txt# 🪶 ALL new packages go HERE (see §2 below)
    ├── alembic/              # Database migration scripts
    ├── config/               # YAML configurations (Guardrails, Orchestration)
    ├── scripts/              # Admin scripts (DB reset, memory debug)
    ├── tests/                # Unit, integration and product contract tests
    ├── evaluation/           # Locked B0-B3/P0-P3 runner, model_comparison CLI and metrics; P2 scientific evaluation remains separate
    └── app/                  # Application Code
        ├── main.py           # Application entrypoint
        ├── api/              # 🔌 API Route Controllers
        │   ├── deps.py       # FastAPI Dependencies (auth, db get)
        │   └── v1/           # Endpoints (chat, memori, documents, auth)
        ├── core/             # Application configs and core processors
        │   ├── config.py             # Env Settings
        │   ├── security.py           # JWT & Auth
        │   ├── engines/              # OCR/document parsing engines
        │   │   ├── surya_engine.py   # (Legacy – retained, not active by default)
        │   │   ├── paddleocr_engine.py # ✅ Active – PaddleOCR PP-OCRv5 + PPStructureV3
        │   │   └── docling (inline)  # Used via DocumentConverter in ocr.py
        │   └── processors/           # Data normalizers (e.g., Vietnamese text)
        ├── db/               # PostgreSQL & SQLAlchemy Models
        │   ├── session.py            # DB Session/Connection
        │   ├── models.py             # ORM Definitions
        │   └── repos/                # Repository Pattern wrappers
        ├── middleware/       # FastAPI Middleware (Rate Limit, Error Handling, Logging)
        ├── models/           # Logic Enums & Legacy schemas
        ├── schemas/          # Pydantic Request/Response DTOs (auth, chat, etc.)
        ├── queue/            # ⚡ Celery Background Task Definitions
        │   ├── celery_app.py
        │   └── tasks/        # Queue-isolated workers (ocr, index, enrichment, study)
        ├── storage/          # 🗄️ MinIO/S3 integrations
        ├── utils/            # Helper functions
        └── services/         # 🏢 Core Business Logic Domains
            ├── agentic/              # P0-P3 contracts, typed DAG validation, budgets, persistence, finalization and recovery
            ├── agents/               # Coordinator, Multimodal Evidence, Learning Decision and Critic agents
            ├── analytics/            # System metrics and dashboard data
            ├── auth/                 # API Key, JWT, admin workspace and avatar management logic
            ├── conversation/         # Chat pipelines, Intent detectors, Semantic Routers
            ├── core/                 # Retrieval, Embeddings, Context Budget
            │   └── rag/              # RAG wrappers, factory, service and persisted Graph status validation
            ├── documents/            # File processing, shared media ASR policy and structure-aware chunking
            ├── generation/           # Prompt builders, response formatters, image generation and native Cloudflare FLUX JSON/multipart adapter
            ├── infrastructure/       # Telemetry, Cache
            │   └── ai_providers/     # CloudCode, Cloudflare, OpenRouter Free, Gemini/Groq wrappers; shared credential/model/balance probes
            ├── memori/               # Graph memory, entity extraction and approval-gated conversation facts
            ├── notifications/        # Idempotent in-app job, approval and review notifications
            ├── learner/              # Learner profile aggregation, decision policy and deterministic action ranking
            ├── quality/              # NeMo Guardrails, Verification
            ├── rag_patterns/         # Advanced Orchestration
             │   ├── contracts.py       # Typed execution plan, evidence bundle, pattern result
             │   ├── orchestration/     # Smart routing + evidence-first pattern execution
             │   │   └── evidence_first.py
            │   ├── pipeline/
            │   └── patterns/         # Specialized RAG (accuracy, optimization)
            ├── search/               # Hybrid search
            ├── study/                # Durable study runs, hybrid retrieval, quality/evidence, export, visuals and source-extractive explainer slides
            └── tools/                # Agentic function calling integrations
```

> **📌 For an EXHAUSTIVE, file-by-file list including all exported functions, classes, and methods, refer to [`docs/CODEBASE_INVENTORY.md`](./docs/CODEBASE_INVENTORY.md).**

---

## 🛠️ Development & Workflow Guidelines

### 0. Context Gathering (MANDATORY)
Before writing any code or modifying existing features, you MUST:
1. Review the Directory Structure in this file (`AGENTS.md`) to locate the relevant domain (e.g., `services/conversation/`).
2. Search through `docs/CODEBASE_INVENTORY.md` to identify all exported functions and classes related to the task.
3. Use your tools to read the actual contents of every relevant file identified in step 2 to fully understand the existing architecture, dependencies, and execution flow. 
**Never modify a file without comprehensively understanding its surrounding context.**

### 1. Zero-Rebuild Code Changes (Bind Mounts)
Both Frontend and Backend use Docker **bind mounts** for development. DO NOT rebuild the entire container just for code changes.
- **Frontend Changes**: Vite dev server is running. Just save the file, and changes reflect instantly via Hot Module Replacement (HMR).
- **Backend/Celery Changes**: Save the file, then restart the specific container:
  ```bash
  docker-compose restart backend
  docker-compose restart celery-worker-ocr
  # (or index/enrichment/study/memori workers depending on what was edited)
  ```

### 2. Dependency Management (⚠️ CRITICAL — READ CAREFULLY)
To avoid massive 15-minute rebuild times caused by heavy ML libraries, the Python backend uses a **two-layer dependency system**.

**🔒 `server/requirements.txt` — FROZEN. DO NOT EDIT.**
> This file is the Docker-cached heavy layer (Docling, Surya, SQLAlchemy, FastAPI, sentence-transformers, etc.). Modifying it triggers a full Docker rebuild (~15 min). It must NEVER be touched for routine work.

**✅ `server/requirements-extra.txt` — ALL new packages go here. NO EXCEPTIONS.**
> Whether the package is large or small, if it is **new**, it goes into `requirements-extra.txt`. This includes PaddleOCR, LlamaIndex, and any future additions. After adding, run:
> ```bash
> docker-compose up -d --build
> ```
> Docker will reuse the cached heavy layer and only install the new packages (~30 seconds).

**Summary rule**: _If the package is not already in `requirements.txt`, it goes into `requirements-extra.txt`. Period._

### 3. File Addition and Modification Rules
- **Additions**: When adding a new feature, mirror the existing structure. If adding an API, add the route in `app/api/`, logic in `app/services/`, and schemas in `app/models/`.
- **Modifications**: Keep changes localized. Do not alter the core execution flow unless explicitly asked.
- **Naming**: Use `snake_case` for Python files/variables/functions and `PascalCase` for Python classes. Use `PascalCase` for React components (`.tsx`) and `camelCase` for TypeScript utilities (`.ts`).
- **Imports**: Ensure absolute imports map correctly (Backend uses `app.module`, Frontend uses `@/module`).

### 4. Code & Documentation Sync (⛔ ABSOLUTE RULE — ZERO TOLERANCE)
Whenever you create a new file, add a new class, or create/delete a significant function, you **MUST IMMEDIATELY** update **BOTH** of the following documents before finishing the task:

1. **`docs/CODEBASE_INVENTORY.md`** — Add/remove the file path, class names, and exported functions so the inventory is always 100% accurate.
2. **`AGENTS.md`** (this file) — If a new module folder or engine is created, update the directory structure tree above.

_Failure to update **BOTH** files after modifying the codebase is considered a **severe violation** of instructions. No exceptions._

#### Documentation Reality Gate (MANDATORY AFTER CODE CHANGES AND COMMITS)

Documentation must describe the code and architecture that actually exist. A plan, target diagram, or research proposal must never be presented as implemented runtime behavior.

1. **Before editing code**, identify every affected current-state document, including `docs/CODEBASE_INVENTORY.md`, API references, ERD, UML/workflow diagrams, mode matrices, test plans, deployment docs, and research protocols.
2. **After finishing a code change and before committing**, audit and update every impacted document in the same change. If no document is affected, record that conclusion in the task/commit summary instead of silently skipping the audit.
3. **Current-state documents** must match executable code, migrations, API contracts, UI behavior, and verified tests. **Target-state documents** must be clearly labeled `Target`, `Proposed`, or `Not implemented` wherever the described behavior is not yet present.
4. Any commit that changes behavior, architecture, public API/SSE contracts, database schema, supported file types, mode policy, Agent/Tool boundaries, or user workflow must include the corresponding documentation updates in that commit.
5. **After every commit**, inspect the committed diff (`git show --stat` and the relevant `git show` content) and verify that documentation still matches the code. If it does not, create the corrective documentation change immediately before continuing feature work.
6. Research reports and experiment documents must distinguish planned, running, and completed work. Do not mark a model, baseline, dataset, metric, or result as verified without a reproducible run and saved evidence.
7. A code task is not complete until tests/builds appropriate to its scope have run and the documentation audit has passed.

## 📊 Infrastructure
- **Main DB**: PostgreSQL + pgvector (port 5432).
- **Cache**: bounded, non-durable Redis cache (`redis`, container port 6379).
- **Queue Broker/Results**: durable Redis (`redis-broker`) on separate logical databases.
- **Blob Storage**: MinIO (port 9000).
- **Background Workers**: dedicated Celery workers for `ocr,convert`, `index,default`, `enrichment`, `study`, and `memori` queues.
- **Conversation memory extraction**: `has_memory_signal()` gates costly extraction; `memori` tasks use a trigger-message marker and a PostgreSQL advisory lock to avoid duplicate LLM work.
- **Lesson media**: `StudyVisualService.prepare_lesson_visuals()` caches storyboard v8 by script/art revision, with strict/syntax-repaired parsing and at most one correction. Headline/takeaway select strict source-span indexes; short label quotes are selected directly from narration and matched back to source tokens, restoring original spelling/case and preserving operators. Do not force labels into presegmented chunks. Unsupported paraphrases stay rejected. Each shot uses a process/comparison/focus layout. `study_lesson_slide.py` composes Unicode typography with a flat AI illustration into one 1280x720 PNG shared by preview and export. OCR v2 checks only the raw AI illustration before composition; legitimate composed text is not forbidden. Source matches do not prove semantic correctness. Persist raw illustration and composed image hashes separately so new labels cannot hide duplicate AI images. Mutable visual endpoints and frontend image fetches use no-store. Existing MP4 timing/sync checks, concurrency locks and old-artifact compatibility remain. The isolated image/planning probe does not certify a full video or educational aesthetics.
- **Research audits**: `evaluation.public_dataset_pilot` snapshots development selection before inference and supports an explicit scoped Critic model. `evaluation.research_audit` computes exploratory paired intervals and exports unlabelled human-review forms separately from gold/prediction keys. `evaluation.multimodalqa_scoring` calls the local upstream list scorer; it requires explicit answer lists and exact case coverage. None of these commands certifies held-out end-to-end superiority, paper reproduction or independent human labels. Evaluation-only scorer dependencies belong in `requirements-evaluation.txt`, not the product image layers.
- **Study acceptance prompts**: `evaluation/export_study_prompts.mjs` parses the static Vietnamese task defaults with the TypeScript AST. `study_all_types_e2e --instructions-file` uses that snapshot per task, records its checksum and rejects changed resume configurations. Generic instructions and UI-default retries remain separate evidence.
- **Citation alignment**: A checklist heading may exclude only its actual consecutive list length from numerical source checking. Citation-bearing headings follow the same rule; other quantities, incorrect counts and duplicate ordinals remain checked. The alignment score is a proxy, not an entailment certificate.
- **Study prompt contract**: `study-artifact-v12` selects FAQ questions whose answer, explanation and example have source support, forbids inferring global document omissions from excerpts, and reserves output space for final Study guide/outline sections. Generation guidance is not a substitute for unchanged factual and structural quality gates.
- **Lesson timing**: `_lesson_timing_target` prefers authored totals but can choose a measured-speech target in 241-359 seconds when forcing the estimate would exceed 20% pacing. Missing/extreme narration is still rejected; no silence padding, and final A/V/container validation remains mandatory. Export success must be checked separately from script/image completion.
- **Study source review**: `original-source-review:v6` retains the v5 integer-reference adapter and reviews an exam outline by complete topic, preserving all headings, bullets and numbers within the existing character/unit budgets. Strings/bools/null are not coerced into references and verdicts are never changed. Server-owned quotes, complete coverage and legacy supplied-quote validation remain mandatory; malformed/unavailable verification stays fail-closed.
- **Evaluation budgets**: `_agentic_budget()` uses the same settings-backed limits as Chat, not bare `RunBudget()` defaults. Record the complete agentic budget in hashed run config/provenance; a changed budget requires a new output directory/run. This parity check does not make cross-method compute budgets equal or certify scientific fairness.
- **Short cited answers**: Critic v6 preserves nonempty cited labels, column names and numeric answers even below three words. Each still requires individual supported verification and valid evidence; a summary-only verdict cannot authorize publication.
- **Review attribution and coverage**: `research_audit --reviewer-kind ai --review-labels` writes separate AI-labelled forms/manifests without reading gold keys during label application; it never completes the human-review gate. Critic v8 retains v7 document-wide factual absence checks but recognises a refusal to assert that absence as a limitation, not the asserted negative itself. Scoped gaps remain limitations. Draft/Critic prompts v8 and Chat cache policy v7 record the coverage policy; historical pilot scores must keep their original versions.
- **Submission citation release (23/10)**: Critic v9 recognises Vietnamese excerpt-scoped gaps without exempting negative scientific claims. Workflows P0/P1 v5, P2 v4 and P3 v12 require every factual inline citation to belong to that claim's verified evidence; repair removes extra citations rather than accepting any overlap. Partial tables redact insufficient/unverifiable factual rows and omit contradicted rows. Draft context labels use Evidence numbers, not a second Source numbering scheme; Chat cache policy v8 invalidates old answers. These structural checks do not prove a provider's entailment verdict is correct.
- **Locked Critic test subset**: `evaluation.ragtruth_locked_check` selects one response per official test QA source without consulting hallucination labels, validates dataset checksums and writes the selection before inference. It reports provider/model failures, full-source limits and separate constant controls; this is response-level module evaluation, not five paper reproductions or a complete multimodal benchmark. Do not tune on its test outputs.
- **Final structural release (23/10)**: P0/P1 v6, P2 v5, P3 v13 and cache policy v9 reject incomplete Markdown table rows, including when a provider incorrectly marks the fragment supported. Do not flatten a truncated draft into a publishable partial answer. This changes release structure, not Critic v9 or its held-out labels. The MultiModalQA evaluation resolves known candidate filenames directly in the two supported extraction layouts instead of recursively statting the entire Windows-mounted image tree; missing images remain explicit failures. `scripts/export_submission_report.py` exports Markdown using a parser and Word table primitives; it does not invent report results.
- **Submission figures**: `scripts/plot_submission_evidence.py` plots saved Critic, three-question configuration smoke and optional MultiModalQA retrieval summaries. Figures must retain sample size and component/development scope; token overlap is not factual accuracy, and runtime completion is not answer correctness.
- **Image fixture question provenance**: the local `08_china_example.jpg` is a multi-storey building by a lake, not a verified Great Wall view. The corrected E2E question describes visible details without forcing a landmark; keep older failures unchanged. New Chat probe rows store the actual question. Review export uses the saved question and preserves the legacy image question for older rows, rather than silently substituting the current prompt. This harness-only follow-up has separate regression evidence from the preceding full backend run.
- **Learning decision follow-up (23/10)**: ranker v10/diagnostic v9 honor the tightest request/profile minute limit, including short sessions, and distinguish explicit topics from general progress requests. Canonical and legacy learner-profile reads use Beta(1,1) smoothing; stored raw observation means are not migrated. Recommendation/evidence scores are heuristic, not calibrated probabilities or measured learning gain. P2 v6/P3 v14 and Chat cache policy v10 supersede earlier versions. `evaluation.learning_decision_benchmark` pins the public Cognitive Tutor example, splits disjoint students, predicts each answer before updating history, and evaluates actual Agent/tool decisions separately on 32 AI-authored development constraints; optional fixed-model LLM comparisons retain errors. Neither part supplies expert labels for optimal actions or causal educational effectiveness. The real CSV remains evaluation-only, not a production learner profile.
- **Source attribution follow-up (23/10)**: Standard RAG publishes/persists only explicit citations while preserving original source numbers. The frontend never inserts attribution by word overlap or falls back to all retrieved sources; sparse indices and exact legacy filenames must resolve to the same source. Code and numbered Markdown links are not attribution. A bounded coverage release guard scopes unverified document-wide absence statements to a limitation, preserving useful blocks/table columns. These are structural safeguards, not proof of every cited claim's entailment.
