from __future__ import annotations

import ast
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "CODEBASE_INVENTORY.md"

SECTION_NOTES: dict[str, list[str]] = {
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
        "  streamed directly through `AIProviderManager`. Legacy `RAGService.query_stream()`",
        "  is not re-entered from the normal Chat path. RAG-only receives a document-only",
        "  prompt; Hybrid receives a source-aware prompt that may supplement weak evidence",
        "  with clearly labelled general AI knowledge.",
    ],
    "server/app/services/agentic/workflow_engine.py": [
        "- **Runtime contract:** executes P0/P1/P2/P3 with hard step/tool/token/time/estimated-cost budgets, sentence-level claim citation gates, bounded re-plan, user-scoped conversation context and structured trace only.",
        "- P3 validates a typed capability DAG, leases each step attempt, checkpoints the typed result and supports bounded worker recovery without storing provider credentials.",
        "- Hybrid multi-Agent requests may convert an attached image into request-scoped typed Evidence through a bounded vision tool; raw image data is not persisted in workflow trace/provenance.",
    ],
    "server/app/services/agentic/persistence.py": [
        "- **Runtime contract:** persists owner-scoped runs, versioned step attempts, evidence, decisions and outbox events; stale P3 runs are queued for bounded recovery while legacy variants fail closed.",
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
    "server/app/services/conversation/parallel_memory_executor.py": [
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
        for path in (ROOT / "frontend" / "src").rglob("*")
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
        "### AGENTS.md",
        "- Repository structure, dependency rules and mandatory coding-agent workflow.",
        "",
        "### docs/README.md",
        "- Canonical documentation index and maintenance rules.",
        "",
        "### docs/MANUAL_CHAT_TEST_PLAN.md",
        "- Current manual regression plan for chat modes, citations, tools, media and edit flows.",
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
        "### docs/reports/",
        "- Dated weekly/runtime reports, generated paper matrix and explicitly archived report template.",
        "",
        "### docs/diagram/",
        "- Optional PNG exports for the Agent and Memory PlantUML flows; check filesystem before linking them as rendered artifacts.",
        "",
        "### docs/research/",
        "- General research notes; not a runtime source of truth.",
        "",
        "### scripts/generate_codebase_inventory.py",
        "- Regenerates this source inventory from the current backend and frontend trees.",
        "",
        "### scripts/generate_paper_review_workbook.py",
        "- Generates and validates `docs/reports/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx` from reviewable source metadata.",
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

    node_probes = sorted((ROOT / "server" / "evaluation").glob("*.mjs"), key=relative)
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
            "- Includes Python files under `server/`, TypeScript/JavaScript files under `frontend/src/` and Node `.mjs` probes directly under `server/evaluation/`.",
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
