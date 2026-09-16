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
    "server/app/services/conversation/chat_pipeline.py": [
        "- **Runtime contract:** evidence-first orchestration selects RAG behavior without an",
        "  intermediate LLM call; retrieval and reranking run once, then the final prompt is",
        "  streamed directly through `AIProviderManager`. Legacy `RAGService.query_stream()`",
        "  is not re-entered from the normal Chat path. RAG-only receives a document-only",
        "  prompt; Hybrid receives a source-aware prompt that may supplement weak evidence",
        "  with clearly labelled general AI knowledge.",
    ],
    "server/app/services/agentic/workflow_engine.py": [
        "- **Runtime contract:** executes the opt-in P0/P1 evidence-critic vertical slice with hard budgets, claim citation gates, bounded re-plan and structured trace only.",
    ],
    "server/evaluation/runner.py": [
        "- **Purpose:** runs B0-B3, P0 and P1 on the same locked JSONL split and writes predictions, metrics and reproducibility provenance.",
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
        "### docs/MANUAL_CHAT_TEST_PLAN.md",
        "- Current manual regression plan for chat modes, citations, tools, media and edit flows.",
        "",
        "### docs/DOCUMENT_PREPROCESSING_PIPELINE.md",
        "- Current Clean, Normalize, Structure and Chunk contract, quality gates, provenance fields and remaining product controls.",
        "",
        "### docs/MULTI_AGENT_THESIS_UPGRADE_PLAN.md",
        "- Target architecture and phased implementation plan for the multi-agent thesis upgrade.",
        "- This is a roadmap, not a list of already implemented runtime features.",
        "",
        "### docs/AGENTIC_P1_IMPLEMENTATION_AUDIT.md",
        "- Current implementation status, verification evidence, limitations and remaining research gates for the P0/P1 pilot.",
        "",
        "### docs/MULTI_AGENT_TWO_PERSON_WORK_BREAKDOWN.md",
        "- Two-person implementation ownership, code touchpoints, dependencies, tests and milestone acceptance criteria for the multi-agent upgrade.",
        "- This is an execution checklist, not a list of already implemented runtime features.",
        "",
        "### docs/RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md",
        "- Draft thesis problem statement, research gaps, hypotheses, datasets, baselines, metrics, controlled experiment protocol and planned code changes.",
        "- Proposed Agent capabilities and scientific results in this document are target-state work until implemented and measured.",
        "",
        "### docs/WEEK_04_RESEARCH_PROGRESS_REPORT.md",
        "- Week 4 advisor-feedback response, clarified research direction, current progress, limitations and next-week plan.",
        "- Separates existing software regression evidence from scientific baseline experiments that are still pending.",
        "",
        "### docs/uml/multi_agent_target.puml",
        "- Target-state multi-agent architecture diagram; it does not describe the current runtime.",
        "",
        "### docs/uml/transformations_workflow.puml",
        "- Current durable Transformations overview: DB runs, Study worker, retrieval, quality and output lifecycle.",
        "",
        "### docs/uml/transformations_workflow_v1_detailed.puml",
        "- Detailed current-state flow across FE, Study API, Job/Celery, hybrid retrieval, AI routing, quality/evidence, persistence and media.",
        "",
        "### docs/uml/transformations_artifact_viewer_workflow.puml",
        "- Current Hoc ngay renderer, interaction, progress and export flow.",
        "",
        "### docs/uml/upload_workflow_new.puml",
        "- Current parser routing, canonical normalization, quality, indexing and Graph RAG enrichment flow.",
        "",
        "### docs/archive/",
        "- Historical implementation audits retained for traceability, not current source of truth.",
        "",
        "### docs/research/",
        "- Research notes supporting the thesis and architecture decisions.",
        "",
        "### docs/research/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx",
        "- Generated thesis tracker containing broad-read papers, detailed-review selections, comparison methods, datasets, experiments and weekly reading progress.",
        "- Run `python scripts/generate_paper_review_workbook.py` after changing the source metadata.",
        "",
        "### scripts/generate_codebase_inventory.py",
        "- Regenerates this source inventory from the current backend and frontend trees.",
        "",
        "### scripts/generate_paper_review_workbook.py",
        "- Generates and validates `docs/research/THEDOCAI_PAPER_REVIEW_MATRIX.xlsx` from reviewable source metadata.",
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

    lines.extend(
        [
            "## Inventory scope",
            "",
            "- Includes Python files under `server/` and TypeScript/JavaScript files under `frontend/src/`.",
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
