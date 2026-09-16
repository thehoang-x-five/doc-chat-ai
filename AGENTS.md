# Repository Guidelines for TheDocAI

## Project Overview
TheDocAI (formerly doc-chat-ai/RAG-Anything) is a full-stack AI knowledge assistant system leveraging RAG (Retrieval-Augmented Generation), advanced OCR (**PaddleOCR PP-OCRv5 mobile** for standalone images and sub-OCR, **PPStructureV3** for scanned PDFs and layout extraction, **Docling** for digital docs, Surya legacy retained, PDF routing via `server/app/core/engines/pdf_routing.py`), structure-aware chunking built on LlamaIndex SentenceSplitter, configurable local embeddings, and a specialized Memory Graph (Memori) with optional strict Neo4j enforcement.

The current runtime is still centered on the conversation-aware `ChatPipeline`. The thesis target is a stateful multi-agent learning workflow with explicit Agent/Tool contracts, evidence, verification and traceability. Treat `docs/MULTI_AGENT_THESIS_UPGRADE_PLAN.md` and `docs/uml/multi_agent_target.puml` as target-state documentation; never describe those Agent capabilities as implemented until the corresponding runtime code and tests exist.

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
│   ├── MULTI_AGENT_THESIS_UPGRADE_PLAN.md # Multi-agent thesis implementation roadmap
│   ├── MULTI_AGENT_TWO_PERSON_WORK_BREAKDOWN.md # Two-person implementation ownership and task breakdown
│   ├── RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md # Thesis problem, datasets, baselines, metrics and experiment protocol
│   ├── WEEK_04_RESEARCH_PROGRESS_REPORT.md # Week 4 response to advisor feedback and research progress
│   ├── WEEK_05_RESEARCH_PROGRESS_REPORT.md # Week 5 transition from research claims to reproducible experiments
│   ├── SYSTEM_ARCHITECTURE_DIAGRAM.md
│   ├── archive/              # Historical audits retained for traceability
│   ├── research/             # Research notes and engineering references
│   │   └── THEDOCAI_PAPER_REVIEW_MATRIX.xlsx # Generated 60/15/5 paper, dataset and experiment tracker
│   └── uml/                  # Current and target PlantUML diagrams
│       ├── transformations_workflow.puml # Current Transformations overview
│       ├── transformations_workflow_v1_detailed.puml # Current end-to-end study flow
│       ├── transformations_artifact_viewer_workflow.puml # Current Hoc ngay renderer flow
│       └── multi_agent_target.puml # Target architecture, not current runtime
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
│       ├── routes/           # 🗺️ Core Pages (Dashboard, Chat, KnowledgeBase, Study Tools, MemoryManagement, AIConfig, Account)
│       ├── components/       # 🧩 UI Component folders (ai-config, auth, chat, common, layout, memori, search, study, ui)
│       ├── hooks/            # 🪝 React Hooks (e.g., useMemori.ts)
│       ├── lib/              # 🔌 Utilities & Connections
│       │   ├── hooks/        # Specialized logic hooks (useCitations, useMessages)
│       │   ├── i18n/         # Internationalization and translation files
│       │   ├── multilingualSpeech.ts # Shared Vietnamese/English browser TTS segmentation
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
    ├── evaluation/           # Locked B0-B3/P0/P1 benchmark schema, runner and metrics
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
            ├── agentic/              # P0/P1 contracts, router, budgets, tools, persistence and workflow runtime
            ├── agents/               # Coordinator, Multimodal Evidence and Critic Verification agents
            ├── analytics/            # System metrics and dashboard data
            ├── auth/                 # API Key, JWT, admin workspace and avatar management logic
            ├── conversation/         # Chat pipelines, Intent detectors, Semantic Routers
            ├── core/                 # Retrieval, Embeddings, Context Budget
            │   └── rag/              # RAG wrappers, factory, service and persisted Graph status validation
            ├── documents/            # File processing, shared media ASR policy and structure-aware chunking
            ├── generation/           # Prompt Builders, Response Formatters, image generation
            ├── infrastructure/       # Telemetry, Cache
            │   └── ai_providers/     # DeepSeek, Gemini, OpenAI wrappers
            ├── memori/               # Graph memory, entity extraction and approval-gated conversation facts
            ├── quality/              # NeMo Guardrails, Verification
            ├── rag_patterns/         # Advanced Orchestration
             │   ├── contracts.py       # Typed execution plan, evidence bundle, pattern result
             │   ├── orchestration/     # Smart routing + evidence-first pattern execution
             │   │   └── evidence_first.py
            │   ├── pipeline/
            │   └── patterns/         # Specialized RAG (accuracy, optimization)
            ├── search/               # Hybrid search
            ├── study/                # Durable study runs, hybrid retrieval, generation, quality/evidence, export and visuals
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
