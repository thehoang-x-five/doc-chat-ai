from __future__ import annotations

import ast
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "docs" / "CODEBASE_INVENTORY.md"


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
        "### docs/MULTI_AGENT_THESIS_UPGRADE_PLAN.md",
        "- Target architecture and phased implementation plan for the multi-agent thesis upgrade.",
        "- This is a roadmap, not a list of already implemented runtime features.",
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
        "### docs/archive/",
        "- Historical implementation audits retained for traceability, not current source of truth.",
        "",
        "### docs/research/",
        "- Research notes supporting the thesis and architecture decisions.",
        "",
        "### scripts/generate_codebase_inventory.py",
        "- Regenerates this source inventory from the current backend and frontend trees.",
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
