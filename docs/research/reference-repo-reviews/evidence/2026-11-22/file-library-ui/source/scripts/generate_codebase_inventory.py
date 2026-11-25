from __future__ import annotations

import ast
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "CODEBASE_INVENTORY.md"

SECTION_NOTES: dict[str, list[str]] = {
    "fe/src/components/chat/GeneratedFilesPanel.tsx": [
        "- **Runtime contract:** shared owner-scoped file/image dock with native-format combobox, server pagination and source navigation; Notebook passes page_key and never requests workspace images. Query/principal scoping and existing download fences stay mandatory.",
    ],
    "server/app/services/conversation/document_answer_repair.py": [
        "- **Runtime contract:** one metered same-model/evidence retry for an incomplete document reply; independent supported-only publication, no retrieval/grant/budget expansion or retry on review outage.",
    ],
    "server/app/services/study/document_files.py": [
        "- **Runtime contract:** bounded native MD/TXT/CSV/DOCX/XLSX/PDF/PPTX rendering from parsed Markdown, Unicode PDF, formula-safe spreadsheets; no model-code execution, remote resource fetching or arbitrary paths.",
    ],
    "server/app/services/study/document_file_repository.py": [
        "- **Runtime contract:** idempotent source/hash-bound file receipts staged in publication transactions, authenticated saved-reply export and download revalidation of owner/workspace/branch/page/session/source; Notebook reset purges copies.",
    ],
    "fe/src/components/chat/DocumentExportMenu.tsx": [
        "- **Runtime contract:** shared seven-format export of saved response IDs with principal/scope fencing; file links stay with the spoken answer, never a second Agent bubble.",
    ],
    "server/app/services/agentic/memory_index.py": [
        "- **Runtime contract:** scope/revision/hash/model-bound private pgvector recall using only already-warm local embeddings; bounded entity co-occurrence links are context hints, never factual evidence or cross-scope personal graph access.",
    ],
    "server/app/services/agentic/memory_repository.py": [
        "- **Runtime contract:** owner-only reviewed memory lifecycle with CAS revision snapshots/restore, explicit merge/undo, source/expiry checks and erasure of hidden merged originals, snapshots and vectors; audit metadata remains immutable.",
    ],
    "server/app/services/study/notebook_context.py": [
        "- **Runtime contract:** bounded extractive page summaries with original-turn receipts, reset/source validation and no personal Memori or raw-pixel replay.",
    ],
    "server/app/services/study/notebook_vision.py": [
        "- **Runtime contract:** explicit raster observation under page TurnRuntime/model/32k budget, producing hash-bound image Evidence for shared review; no automatic image generation or external actions.",
    ],
    "server/alembic/versions/add_agentic_workflow_tables.py": [
        "- **Purpose:**",
        "  - Adds persistent P0/P1 runs, steps, idempotent tool calls, evidence, decisions, approvals and versioned workflow events.",
    ],
    "server/alembic/versions/add_chunk_provenance_metadata.py": [
        "- **Purpose:**",
        "  - Adds page-layout, section, media timestamp, parser and source provenance to canonical chunks.",
    ],
    "server/alembic/versions/add_graph_chunk_mappings.py": [
        "- **Purpose:**",
        "  - Persists workspace-scoped LightRAG chunk references to canonical PostgreSQL chunks for citation-safe Graph RAG retrieval.",
    ],
    "server/alembic/versions/add_native_multimodal_index.py": [
        "- **Purpose:**",
        "  - Adds stable image/table assets, separate pgvector embeddings and per-version text/visual/table/temporal/graph capability state.",
    ],
    "server/alembic/versions/add_chunk_fts_index.py": [
        "- **Purpose:**",
        "  - Adds the GIN expression index used by workspace/document-scoped PostgreSQL full-text lexical retrieval.",
    ],
    "server/app/services/conversation/chat_pipeline.py": [
        "- **Runtime contract:** evidence-first orchestration selects RAG behavior without an",
        "  intermediate LLM call; retrieval and reranking run once, then the final prompt is",
        "  streamed through the shared `TurnRuntime` and existing `AIProviderManager`. Legacy `RAGService.query_stream()`",
        "  is not re-entered from the normal Chat path. Unified Chat receives a",
        "  source-aware prompt with natural model-written explanations and reviewed",
        "  uncited assistance for weak evidence; no fixed AI label or mode selector.",
    ],
    "server/app/services/conversation/turn_runtime.py": [
        "- **Runtime contract:** shared per-delivery scope, capability hosting, strict model normalization, provider deadlines/cancellation and iterator cleanup for Chat, independent actors, research and Notebook. No global history or implicit tool grants; domain publication stays separate.",
    ],
    "server/app/services/study/notebook_assistant_service.py": [
        "- **Runtime contract:** page-scoped private assistant history, session/membership/study-note ACL rechecks, transaction advisory lock, revision CAS and durable completed-turn idempotency; uses TurnRuntime, never hidden Chat conversations or auto Memori extraction.",
    ],
    "server/app/db/notebook_assistant_models.py": [
        "- **Purpose:** additive Notebook assistant threads/turns separate from Conversation/Message, with owner/workspace/page uniqueness, bounded completed text and retained reset idempotency tombstones.",
    ],
    "server/alembic/versions/add_notebook_assistant.py": [
        "- **Purpose:** additive notebook_assistant_v1 following reviewed_agent_memory_v1; upgrade/downgrade verification requires isolated storage, never downgrade serving history.",
    ],
    "server/app/services/agentic/workflow_engine.py": [
        "- **Runtime contract:** executes P0/P1/P2/P3 with hard step/tool/token/time/estimated-cost budgets, sentence-level claim citation gates, bounded re-plan, user-scoped conversation context and structured trace only.",
        "- P3 validates a typed capability DAG, leases each step attempt, checkpoints the typed result and supports bounded worker recovery without storing provider credentials.",
        "- Hybrid multi-Agent requests may convert an attached image into request-scoped typed Evidence through a bounded vision tool; raw image data is not persisted in workflow trace/provenance.",
    ],
    "server/app/services/agentic/persistence.py": [
        "- **Runtime contract:** persists owner-scoped runs, versioned step attempts, evidence, decisions and outbox events; stale fixed P3 supports bounded recovery, while independent/actor runs fail visibly without DAG replay. Terminal checkpoints and fail/cancel preserve terminal state/events.",
    ],
    "server/app/services/agentic/lifecycle.py": [
        "- **Runtime contract:** refreshed root cancellation fence; atomic root/child/outbox Stop rechecks authenticated owner, membership and non-deleted owned room under locks retained through ACK. No durable wait/resume claim.",
    ],
    "server/scripts/bootstrap_agent_test_database.py": [
        "- **Test helper only:** refuses non-`agent_review_*` databases; creates synthetic legacy-fixture scope, never serving data or provider calls.",
    ],
    "server/evaluation/agent_lifecycle_live_smoke.py": [
        "- **Probe scope:** serving HTTP/login/PostgreSQL with exact-ID synthetic root/child cleanup; no model generation.",
    ],
    "fe/scripts/workspace-browser.mjs": [
        "- **Lifecycle probe:** `--agent-lifecycle-only` covers F5/cursor/ACK/retry/ACL/early and fixed-P3 Stop using explicit API/SSE doubles. Requires Vite, not static Nginx source imports; no live model acceptance.",
    ],
    "server/app/services/agentic/agent_registry.py": [
        "- **Purpose:** versioned capability registry used by the P3 Supervisor before execution.",
    ],
    "server/app/services/agentic/plan_validator.py": [
        "- **Purpose:** validates P3 typed DAG dependencies, cycles, capabilities and budget fit before any step runs.",
    ],
    "server/app/services/agentic/finalizer.py": [
        "- **Runtime contract:** atomically and idempotently commits the assistant message, citations, deferred learning rows, terminal AgentRun and terminal outbox event.",
    ],
    "server/app/queue/tasks/agentic.py": [
        "- **Runtime contract:** restores stale P3 runs under authenticated user provider scope from result checkpoints or idempotent phase replay.",
    ],
    "server/app/services/study/study_practice_service.py": [
        "- **Runtime contract:** quiz attempts and flashcard reviews append scoped LearningObservation rows and update a transaction-locked LearnerMastery snapshot.",
    ],
    "server/evaluation/runner.py": [
        "- **Purpose:** runs B0-B3/P0-P3 on the same locked JSONL split and writes predictions, metrics and reproducibility provenance; support is not evidence of scientific superiority.",
    ],
    "server/app/services/conversation/parallel_executor.py": [
        "- **Runtime note:** optional heavy imports are offloaded so recall timeouts cannot block the async event loop.",
    ],
    "server/app/services/core/rag/service.py": [
        "- **Runtime contract:** core embedding/Graph dependencies initialize eagerly; the",
        "  legacy RAGAnything/pattern facade initializes only when an explicit legacy API",
        "  calls it. Chat evidence-first generation does not pay this initialization cost.",
    ],
    "server/app/services/core/reranker_service.py": [
        "- **Runtime contract:** model loading is lazy/local-only, inference runs off the",
        "  async loop, candidates are capped before cross-encoder scoring, and deterministic",
        "  RRF order is retained when the model is unavailable or exceeds its timeout.",
    ],
    "server/app/services/documents/document_cleaner.py": [
        "- **Runtime contract:** shared non-generative cleanup preserves document structure while removing encoding, repeated margin and OCR noise before chunking.",
    ],
    "server/app/services/documents/multimodal_index_service.py": [
        "- **Runtime contract:** creates deterministic image/table assets with canonical parent chunks; text publication remains fail-closed while native modality failures degrade independently.",
        "- CLIP image vectors and table vectors use a separate storage table; audio/video remain timestamped ASR text.",
    ],
    "server/app/services/evaluation/ragas_evaluator.py": [
        "- **Runtime note:** evaluation uses the application provider router and cached embedding service; legacy `ragas.evaluate`/`ragas.metrics` imports are not used.",
    ],
    "server/app/services/rag_patterns/orchestrator.py": [
        "- **Runtime contract:**",
        "  - Builds an immutable RAG execution plan before retrieval.",
        "  - Runs the selected Multi-RAG patterns over one shared `EvidenceBundle`.",
        "  - Does not retrieve, call an LLM, or build a user-facing answer inside a pattern.",
        "  - Preserves the legacy orchestration path behind `RAG_ORCHESTRATION_MODE=legacy`.",
    ],
    "server/app/services/search/graph_evidence_service.py": [
        "- **Purpose:** enforces workspace/document scope and converts structured LightRAG graph evidence into real, persistable chunk citations.",
    ],
    "server/app/services/search/multimodal_retriever_service.py": [
        "- **Runtime contract:** applies workspace/document scope before native visual/table cosine search and returns artifact identity, locator and a real parent chunk citation anchor.",
    ],
    "server/app/services/search/hybrid_retriever_service.py": [
        "- **Runtime contract:** PostgreSQL GIN full-text search is the production lexical path; pure-Python BM25 remains a fail-soft isolated-test/degraded fallback. Weighted RRF still preserves the existing `bm25` channel contract.",
    ],
    "server/scripts/backfill_workspace_graph.py": [
        "- **Purpose:** dry-run or enqueue idempotent workspace-scoped Graph RAG enrichment for existing latest document versions.",
    ],
}


def relative(path: Path) -> str:
    return path.relative_to(ROOT).as_posix()


def python_entries(path: Path) -> tuple[list[str], list[tuple[str, list[str]]], str | None]:
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
    except (OSError, UnicodeError, SyntaxError) as exc:
        return [], [], f"Unable to parse: {type(exc).__name__}"

    functions: list[str] = []
    classes: list[tuple[str, list[str]]] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            functions.append(node.name)
        elif isinstance(node, ast.ClassDef):
            methods = [
                child.name
                for child in node.body
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            classes.append((node.name, methods))
    return functions, classes, None


EXPORT_PATTERNS = (
    re.compile(r"\bexport\s+(?:default\s+)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)"),
    re.compile(r"\bexport\s+(?:default\s+)?class\s+([A-Za-z_$][\w$]*)"),
    re.compile(r"\bexport\s+(?:const|let|var|interface|type|enum)\s+([A-Za-z_$][\w$]*)"),
    re.compile(r"\bexport\s+default\s+([A-Za-z_$][\w$]*)\s*;"),
)


def frontend_exports(path: Path) -> tuple[list[str], str | None]:
    try:
        source = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        return [], f"Unable to read: {type(exc).__name__}"

    exports: set[str] = set()
    for pattern in EXPORT_PATTERNS:
        exports.update(pattern.findall(source))

    for block in re.findall(r"\bexport\s*\{([^}]+)\}", source, flags=re.DOTALL):
        for item in block.split(","):
            name = item.strip().split(" as ")[-1].strip()
            if re.fullmatch(r"[A-Za-z_$][\w$]*", name):
                exports.add(name)
    return sorted(exports), None


def source_files() -> tuple[list[Path], list[Path]]:
    python_files = [
        path
        for path in (ROOT / "server").rglob("*.py")
        if not any(part in {".venv", "venv", "__pycache__", ".pytest_cache"} for part in path.parts)
    ]
    frontend_files = [
        path
        for source_root in (ROOT / "fe" / "src",)
        for path in source_root.rglob("*")
        if path.is_file() and path.suffix in {".ts", ".tsx", ".js", ".jsx"}
    ]
    return sorted(python_files, key=relative), sorted(frontend_files, key=relative)


def build_inventory() -> str:
    python_files, frontend_files = source_files()
    lines = [
        "# TheDocAI Codebase Inventory",
        "",
        "> Generated mechanically from the current source tree. Do not describe removed files here.",
        "> Regenerate with `python scripts/generate_codebase_inventory.py`.",
        "",
        "## Documentation and maintenance artifacts",
        "",
        "### docs/uml/reference_repos/",
        "- Three reference-only Chat/Agent/group full-flow activity diagrams: DeepTutor,",
        "  xiajiao and OpenAgents Workspace; source-map README,42-file SHA-256 manifest",
        "  and verified SVG/PNG previews. These are upstream source reviews, not TheDocAI",
        "  runtime modules or evidence that the remaining UAG plan is implemented.",
        "",
        "### AGENTS.md",
        "- Repository structure, dependency rules and mandatory coding-agent workflow.",
        "",
        "### docs/README.md",
        "- Canonical documentation index and maintenance rules.",
        "",
        "### docs/MANUAL_CHAT_TEST_PLAN.md",
        "- Current manual regression plan for chat modes, citations, tools, media and edit flows.",
        "",
        "### docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md",
        "- Full-project plan v1.1 with fixed scope, ACL expectations, fixture/gold data, static route inventory, execution budgets and research design. Round-one partial checkboxes are evidence-gated; not overall product acceptance.",
        "",
        "### docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_ROUND1_2026_10_24.md",
        "- Round-one API/browser/contracts/offline evidence and per-case ledger; records category ACL, real OTP delivery failure and dependency audit findings without claiming all acceptance gates passed.",
        "",
        "### docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_ROUND2_2026_10_24.md",
        "- Focused category/OTP/SMTP/frontend safety repairs, current-image targeted tests, impact-reviewed preserved results and the unresolved installed Python advisory scan; not full-project acceptance.",
        "",
        "### docs/DOCUMENT_PREPROCESSING_PIPELINE.md",
        "- Current Extract, Clean, Normalize, Structure, Chunk and publication contract.",
        "",
        "### docs/AGENTIC_RUNTIME_AUDIT.md",
        "- Current P0-P3 implementation status, recovery guarantees, test evidence and open research gates.",
        "",
        "### docs/FOUR_AGENT_PRODUCT_ARCHITECTURE_REPORT.md",
        "- Current four-Agent architecture, learner model, approval flow, migration, verification and limitations.",
        "",
        "### docs/RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md",
        "- Thesis problem, hypotheses, datasets, baselines, metrics and controlled experiment protocol.",
        "",
        "### docs/uml/",
        "- Ten source-current PlantUML flows, one detailed flow per runtime domain.",
        "",
        "### docs/uml/report_sources/ and docs/uml/report/",
        "- Twenty-eight Vietnamese domain/type diagrams with source coverage, full technical SVG/PDF, 300-dpi plates, one-image full ERD, Word and source hashes.",
        "- ERD is derived offline from ORM metadata; JSON IDs are not invented SQL FKs and no live database is inspected.",
        "",
        "### docs/uml/targets/",
        "- Proposed telemetry ERD, delta JSON, full/three detail renders and target dictionary. Not implemented; separate from 57-table current ORM.",
        "",
        "### docs/specifications/",
        "- Source/OpenAPI-checked API tables (238 operations/203 URLs), 202 reusable schemas, 54 detailed use cases, 16 Study variants and 13 Vietnamese use-case diagrams; Word plus reviewable Markdown/JSON. Not runtime acceptance.",
        "",
        "### scripts/generate_api_usecase_docs.py",
        "- Functions: digest, read_json, write_json, dependencies, router_mounts, source_routes, capture, schema_label, resolve, md_cell, overview_description, operations, usecase_operations, document, table, diagram_source, write_diagrams, write_api, write_usecases, source_hashes, output_hashes, build, verify, main.",
        "- Follows mounted routers, enforces exhaustive API/UC coverage, extracts dependency auth/errors, writes native Word tables and offline diagrams, checks source/output hashes. No business API, model or DB calls.",
        "",
        "### scripts/test_api_usecase_docs.py",
        "- SpecificationTests: route parity, retired/public/admin exceptions, mandatory descriptions, complete/valid UC selectors, all Study types, schema formatting, native Word table/image bounds, source links, render coverage/pixels and manifest integrity.",
        "",
        "### scripts/render_target_erd.py and scripts/test_target_erd.py",
        "- Design-only functions: column, target_schema, diagram_source, validate_text_bounds, write_dictionary, build, main. Validate proposed FK/types/unique/tenant keys, text bounds and no base mutation; never write a live DB.",
        "",
        "### docs/reports/",
        "- Dated weekly/runtime reports, generated paper matrix and explicitly archived report template.",
        "",
        "### docs/reports/midterm/",
        "- Two-member Vietnamese CNTT midterm manuscript/DOCX/PDF: primary-template typography/layout, seven chapters, UC integrated in chapter 3, full schema/ERD in chapter 4 and API in chapter 5; V4 preserves reviewed front matter from V3 and adds ingestion/Docling/OCR/Neo4j, scoring/top-k/rerank, nine evidence-first patterns and scoped Memori lifecycle explanations with four detailed diagrams. Research methods, scoped UI figures and evaluation plans remain distinct from measured results. Authoring/reproduction notes stay outside the report. Not a new product acceptance run.",
        "",
        "### scripts/build_midterm_report.py and scripts/test_midterm_report.py",
        "- Template inspection, style/layout copying, native tables, captions/TOC, domain ERD and 655-column dictionary, source manifests, isolated Word COM finalization and PDF verification. Tests cover chapter allocation, editorial prose, two identities/advisor, full UC/API/ORM coverage, image bounds, evidence interpretation and Word/PDF fields.",
        "- Functions: paragraph_info, inspect_templates, sha, font, configure_styles, page_layout, field, page_numbers, body, cover, front_page, front_matter, signature, native_table, report_inputs, schema_domain_descriptions, presentation_sources, render_midterm_figures, preserved_front_document, build_report, finalize_word, check_report, preview_report, main. ReportBuilder: heading, caption, table, image, usecases, apis, schema, markdown.",
        "",
        "### docs/DOCUMENTATION_STATUS.md",
        "- Source-reviewed contract table, per-document scope and explicit unresolved acceptance gates.",
        "",
        "### docs/DOCUMENTATION_CATALOG.md and docs/documentation_manifest.json",
        "- Complete generated file index plus original/relocated paths and SHA-256; preserves dated content and binaries.",
        "",
        "### docs/research/",
        "- General research notes; not a runtime source of truth.",
        "",
        "### scripts/generate_codebase_inventory.py",
        "- Regenerates this source inventory from the current backend and frontend trees.",
        "",
        "### scripts/capture_agent_reference_provenance.mjs",
        "- Read-only selected Agent reference inspection: commit/source hashes, original root licenses, dirty-diff fingerprints and implemented/proposed destination mapping. Exclusive receipt creation, no archive, repo mutation or deletion.",
        "",
        "### scripts/archive_agent_reference_repos.mjs",
        "- Recoverable private archives of xiajiao/openagents outside GitHub, including .git/local/ignored data. Verifies restored byte hashes and Git state; excludes only untracked reinstallable dependencies/caches, rejects links and existing output. Never deletes references or touches DeepTutor.",
        "- Functions: hash, within, plainDirectory, fileHash, snapshot, git.",
        "",
        "### scripts/package_local_fe_bundle.mjs",
        "- Offline fallback: rebuild Vite locally, reject links/source drift, package content-addressed assets over the serving Nginx image, verify config/index hash and retain rollback tag. Writes an exclusive receipt; never restarts services or changes ports/dependencies.",
        "- Functions: run, files, fingerprint, sourceFingerprint.",
        "",
        "### scripts/maintain_documentation.py",
        "- AST literal version checks, Markdown parser link audit, classified relocation and historical-content preservation.",
        "- Functions: checked_path, digest, read_literal, audit_contracts, planned_moves, destinations, local_target, rewrite_references, reorganize, verify_preservation, archive_index, repair_relocated_links, write_catalog, main.",
        "",
        "### scripts/test_documentation_maintenance.py",
        "- DocumentationMaintenanceTests: isolated path/link/parser/classification/preservation/AST regressions; no product/provider calls.",
        "",
        "### scripts/test_midterm_acceptance_plan.py",
        "- MidtermPlanTests: all 49 numbered findings/architecture areas, W00-W10 coverage, unchanged 644 acceptance IDs, valid cross-references and two narrow source-derived diagram contracts. Offline documentation checks, not runtime or research acceptance.",
        "",
        "### scripts/finalize_verification_campaign.py and scripts/test_ui_acceptance_followup.py",
        "- Evidence-linked 644-case closeout; frontend/route/upload receipts require complete passing checks, stable source hashes, cleanup and no orphans. UiAcceptanceFollowupTests reject stale/incomplete/failed receipts and prevent a URL network double from passing live transcript acceptance.",
        "",
        "### scripts/test_fixture_boundary_followup.py",
        "- FixtureBoundaryFollowupTests: exactly ten scoped setup/upload/parser/inventory gates; actor separation, cleanup, runtime hashes, fixture hashes/licensing, upload orphans, browser session cleanup and frontend/browser regression. No runtime mutation or human-research claims.",
        "",
        "### scripts/review_to145_contracts.py and scripts/test_to145_contracts.py",
        "- Twenty explicit routing/learner/approval/verification/metadata/preflight criterion-to-assertion mappings. Require current fingerprints, isolated database, complete passing JUnit selectors, metadata receipts and ledger consistency; preserve manifest-verified document relocations. Contract tests and synthetic learners are not independent semantic or scientific validation.",
        "",
        "### scripts/prepare_to170_batch.py, scripts/review_to170_batch.py and scripts/test_to170_batch.py",
        "- Twenty-five scoped readiness/API/browser/Memory/Agent mappings, ten explicitly preparation. Operation/route inventory, budgets, hashes, exact regressions, session cleanup and corrected harness controls gate publication. No automatic all-product or research acceptance.",
        "",
        "### scripts/verify_acceptance_backup.py",
        "- Fixed disposable acceptance DB pg_dump/isolated restore, private dump hash and selected row/schema comparison. Reject an existing restore target; never reset serving DBs/volumes. Not full-stack disaster recovery; never distribute the private dump.",
        "",
        "### scripts/prepare_to200_batch.py and scripts/capture_to200_source.py",
        "- Snapshot original candidate conditions, bounded resources and per-file pre-fix hashes. Candidate selection or a late expansion is not benchmark preregistration or acceptance.",
        "",
        "### scripts/review_to200_batch.py and scripts/test_to200_batch.py",
        "- Twenty-nine accepted conditions; OAUTH-08 remains blocked despite labelled browser controls. Exact selector/receipt hashes and negative publication controls; no independent research or deployment guarantee.",
        "",
        "### scripts/verification_source_impact.py",
        "- Retain known historical source snapshots only when the exact two helper edits and one added regression file match, runner unchanged and full isolated regressions pass. Reject other drift; never relabel old live receipts as new execution.",
        "",
        "### scripts/prepare_to255_batch.py, scripts/review_to255_batch.py and scripts/test_to255_batch.py",
        "- Freeze 74 functional candidates, check per-criterion evidence and retain partial conditions unticked. The numeric target of 255 is not a waiver. Includes fresh password-browser, Study key and approval controls; no email/consent or benchmark inference claim.",
        "",
        "### scripts/verification_study_request_impact.py",
        "- Pins the pre-fix file snapshot, allows only the Study request identity correction and its new test file, and requires fresh full regressions plus preserved before/after negative controls. Retains historical review hashes without pretending they are fresh live requests.",
        "",
        "### scripts/map_legacy55_acceptance.py",
        "- Maps all 55 historical criterion rows to current 644-row plan IDs without inheriting their old AUTO/LIVE/partial results as PASS.",
        "",
        "### scripts/render_report_diagrams.py",
        "- Offline schema/diagram renderer. Functions: sha, report_coverage, load_schema, schema_snapshot, validate_groups, column_label, erd_source, write_schema, render_svg, vector_pdf, normalized, svg_metrics, page_tiles, export_detail, insert_vi_label, make_figure, write_gallery, write_coverage, write_word, export_erd_poster, find_tools, build, verify_pack, main.",
        "",
        "### scripts/test_report_diagrams.py",
        "- ReportDiagramTests: ten-domain Vietnamese coverage/source references, Unicode PDF/font preservation, ORM/FK cardinality, all fields, complete tiles and isolated settings.",
        "",
        "### scripts/generate_paper_review_workbook.py",
        "- Generates and validates `docs/reports/submission/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx` from reviewable source metadata.",
        "",
        "### scripts/export_submission_report.py",
        "- Exports parsed Markdown to DOCX with native headings and tables; functions: `inline`, `export`.",
        "",
        "### scripts/plot_submission_evidence.py",
        "- Plots saved component and local-smoke measurements with explicit sample scope; functions: `save`, `plot`.",
        "",
        f"## Backend (Python) - {len(python_files)} files",
        "",
    ]

    for path in python_files:
        functions, classes, error = python_entries(path)
        lines.append(f"### {relative(path)}")
        if error:
            lines.append(f"- {error}")
        if classes:
            lines.append("- **Classes:**")
            for name, methods in classes:
                suffix = f" (methods: {', '.join(methods)})" if methods else ""
                lines.append(f"  - `{name}`{suffix}")
        if functions:
            lines.append("- **Top-level functions:**")
            lines.append("  - " + ", ".join(f"`{name}`" for name in functions))
        if not error and not classes and not functions:
            lines.append("- No top-level classes or functions.")
        lines.extend(SECTION_NOTES.get(relative(path), []))
        lines.append("")

    lines.extend([f"## Frontend (TypeScript/JavaScript) - {len(frontend_files)} files", ""])
    for path in frontend_files:
        exports, error = frontend_exports(path)
        lines.append(f"### {relative(path)}")
        if error:
            lines.append(f"- {error}")
        elif exports:
            lines.append("- **Exports:** " + ", ".join(f"`{name}`" for name in exports))
        else:
            lines.append("- No explicit named export detected.")
        lines.append("")

    node_probes = sorted([*(ROOT / "server" / "evaluation").glob("*.mjs"), *(ROOT / "fe" / "scripts").glob("*.mjs")], key=relative)
    lines.extend([f"## Node evaluation probes - {len(node_probes)} files", ""])
    for path in node_probes:
        functions = re.findall(r"^(?:async )?function\s+(\w+)\s*\(", path.read_text(encoding="utf-8"), re.MULTILINE)
        lines.append(f"### {relative(path)}")
        if functions:
            lines.append("- **Top-level functions:** " + ", ".join(f"`{name}`" for name in functions))
        else:
            lines.append("- Executable Node probe; no top-level function declaration detected.")
        lines.append("")

    lines.extend(
        [
            "## Inventory scope",
            "",
            "- Includes Python files under `server/`, current TypeScript/JavaScript files under `fe/src/`, and Node `.mjs` probes directly under `server/evaluation/` and `fe/scripts/`. Retired `frontend/` code is available only through the pinned Git baseline.",
            "- Excludes virtual environments, caches, generated bundles, object storage and dependencies.",
            "- Runtime behavior must still be verified in source; this file is an index, not architecture documentation.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> None:
    OUTPUT.write_text(build_inventory(), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
