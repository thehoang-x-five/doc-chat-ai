"""Reorganize dated documentation without discarding content; audit local links.

Requires the development-only markdown-it-py parser already used by report export.
Never imports application settings, reads credentials or changes runtime data.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit, urlunsplit

from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "docs/documentation_manifest.json"
CATALOG = "docs/DOCUMENTATION_CATALOG.md"
PARSER = MarkdownIt("commonmark").enable("table")
CONTRACTS = {
    "P0_P1_WORKFLOW_VERSION": ("server/app/services/agentic/contracts.py", "P0_P1_WORKFLOW_VERSION"),
    "WORKFLOW_VERSION": ("server/app/services/agentic/contracts.py", "WORKFLOW_VERSION"),
    "P3_WORKFLOW_VERSION": ("server/app/services/agentic/contracts.py", "P3_WORKFLOW_VERSION"),
    "DRAFT_PROMPT_VERSION": ("server/app/services/agentic/prompts.py", "DRAFT_PROMPT_VERSION"),
    "CRITIC_PROMPT_VERSION": ("server/app/services/agentic/prompts.py", "CRITIC_PROMPT_VERSION"),
    "Critic.version": ("server/app/services/agents/critic_agent.py", "CriticVerificationAgent.version"),
    "Ranker.version": ("server/app/services/learner/decision_engine.py", "LearningDecisionEngine.version"),
    "Diagnostic.version": ("server/app/services/learner/decision_engine.py", "LearningDecisionEngine.diagnostic_version"),
    "Chat.cache_policy": ("server/app/services/conversation/chat_pipeline.py", "ChatPipeline._CACHE_POLICY_VERSION"),
    "Study.prompt": ("server/app/services/study/study_practice_service.py", "PROMPT_CONTRACT_VERSION"),
    "Study.source_review": ("server/app/services/study/study_transformation_service.py", "StudyTransformationService.SOURCE_REVIEW_CONTRACT_VERSION"),
    "Storyboard.version": ("server/app/services/study/study_visual_service.py", "StudyVisualService.VISUAL_PLAN_VERSION"),
    "Storyboard.batch_size": ("server/app/services/study/study_visual_service.py", "StudyVisualService.VISUAL_PLAN_BATCH_SIZE"),
    "Lesson.image_policy": ("server/app/services/study/study_visual_service.py", "StudyVisualService.IMAGE_POLICY_VERSION"),
    "Lesson.reference_fidelity": ("server/app/services/study/study_visual_service.py", "StudyVisualService.REFERENCE_FIDELITY_VERSION"),
    "Lesson.mp4_policy": ("server/app/services/study/study_artifact_export_service.py", "LESSON_VIDEO_EXPORT_VERSION"),
}


def checked_path(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    path.relative_to(root.resolve())
    return path


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_literal(root: Path, relative: str, symbol: str):
    body = ast.parse(checked_path(root, relative).read_text(encoding="utf-8")).body
    parts = symbol.split(".")
    if len(parts) == 2:
        body = next(node.body for node in body if isinstance(node, ast.ClassDef) and node.name == parts[0])
    for node in body:
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == parts[-1] for t in node.targets):
            return ast.literal_eval(node.value)
    raise ValueError(f"Literal not found: {relative}:{symbol}")


def audit_contracts(root: Path) -> list[str]:
    document = (root / "docs/DOCUMENTATION_STATUS.md").read_text(encoding="utf-8")
    errors = []
    for key, (path, symbol) in CONTRACTS.items():
        value = read_literal(root, path, symbol)
        if f"| `{key}` | `{value}` |" not in document:
            errors.append(f"Current contract table differs from source: {key}={value}")
    return errors


def planned_moves(root: Path) -> dict[str, str]:
    moves = {}
    for path in sorted((root / "docs/reports").glob("*")):
        if not path.is_file() or path.name == "README.md" or path.name.startswith("~$"):
            continue
        name = path.name
        if name.startswith(("FINAL_PROJECT_VERIFICATION_", "FINAL_STUDY_ACCEPTANCE_", "EMAIL_DELIVERY_")):
            group = "acceptance"
        elif name.startswith("WEEK_"):
            group = "weekly"
        elif name.startswith(("SUBMISSION_", "THEDOCAI_", "FINAL_PROJECT_REPORT_", "FINAL_HANDOFF_", "AI_ASSISTED_REVIEW_")) or path.suffix != ".md":
            group = "submission"
        else:
            group = "history"
        moves[path.relative_to(root).as_posix()] = f"docs/reports/{group}/{name}"
    for folder in sorted((root / "docs/reports").glob("submission_figures*")):
        for path in sorted(folder.rglob("*")):
            if path.is_file():
                old = path.relative_to(root).as_posix()
                moves[old] = old.replace("docs/reports/", "docs/reports/submission/", 1)
    for path in sorted((root / "docs/research").glob("*")):
        if path.is_file() and (path.name.startswith("CV_") or path.name in {
            "AI_ENGINEERING_TOOLKIT.md", "MEMORY_SYSTEMS_THEORY.md", "RAG_ARCHITECTURE_NOTES.md",
        }):
            moves[path.relative_to(root).as_posix()] = f"docs/research/reference/{path.name}"
    if (root / "docs/reports/history/LEGACY_DIAGRAM_EXPORTS.md").exists():
        moves["docs/reports/history/LEGACY_DIAGRAM_EXPORTS.md"] = "docs/reports/history/LEGACY_DIAGRAM_EXPORTS.md"
    return moves


def destinations(markdown: str) -> set[str]:
    found = set()

    def visit(tokens):
        for token in tokens:
            for attribute in ("href", "src"):
                value = token.attrGet(attribute)
                if value:
                    found.add(value)
            if token.children:
                visit(token.children)

    visit(PARSER.parse(markdown))
    return found


def local_target(root: Path, owner: str, href: str) -> tuple[Path, object] | None:
    url = urlsplit(href)
    if url.scheme or url.netloc or not url.path:
        return None
    target = (root / owner).parent / unquote(url.path)
    return target.resolve(), url


def rewrite_references(root: Path, owner: str, markdown: str, moves: dict[str, str]) -> str:
    new_owner = moves.get(owner, owner)
    replacements = {}
    for href in destinations(markdown):
        local = local_target(root, owner, href)
        if local is None:
            continue
        target, url = local
        try:
            old_target = target.relative_to(root.resolve()).as_posix()
        except ValueError:
            continue
        mapped = moves.get(old_target, old_target)
        directory_targets = {new[:-(len(old) - len(old_target))]
                             for old, new in moves.items() if old.startswith(old_target.rstrip("/") + "/")}
        if len(directory_targets) == 1:
            mapped = directory_targets.pop()
        new_target = checked_path(root, mapped)
        if new_owner != owner or mapped != old_target:
            relative = Path(os.path.relpath(new_target, (root / new_owner).parent)).as_posix()
            replacement = urlunsplit(("", "", quote(relative, safe="/:@"), url.query, url.fragment))
            replacements[href] = replacement
            replacements[unquote(href)] = replacement
    for old, new in sorted(replacements.items(), key=lambda item: -len(item[0])):
        # Parsed destinations, including reference definitions and image sources.
        markdown = markdown.replace(old, new)
    # Repository-relative code spans, script constants and plain source pointers.
    for old, new in sorted(moves.items(), key=lambda item: -len(item[0])):
        markdown = markdown.replace(old, new)
        markdown = markdown.replace(old.replace("/", "\\"), new.replace("/", "\\"))
    return markdown


def reorganize(root: Path) -> dict:
    manifest_path = root / MANIFEST
    if manifest_path.exists():
        raise ValueError("Migration already recorded; use --check, not --reorganize")
    moves = planned_moves(root)
    originals = {p.relative_to(root).as_posix(): p.read_bytes()
                 for p in sorted((root / "docs").rglob("*")) if p.is_file()}
    for old, new in moves.items():
        checked_path(root, old)
        if checked_path(root, new).exists():
            raise ValueError(f"Destination already exists: {new}")
    references = {}
    for folder in (root / "scripts", root / "server/evaluation"):
        for path in sorted(folder.glob("*")):
            if path.is_file() and path.suffix in {".py", ".mjs", ".md"}:
                references[path] = path.read_text(encoding="utf-8")
    references[root / "AGENTS.md"] = (root / "AGENTS.md").read_text(encoding="utf-8")
    retained = []
    for old, new in list(moves.items()):
        target = checked_path(root, new)
        target.parent.mkdir(parents=True, exist_ok=True)
        try:
            checked_path(root, old).rename(target)
        except PermissionError:
            # Word may hold a document open. Keep it and all its references intact.
            retained.append(old)
            del moves[old]
    transformed = {}
    for old, data in originals.items():
        transformed[old] = (rewrite_references(root, old, data.decode("utf-8"), moves).encode("utf-8")
                            if old.endswith(".md") else data)
    entries = []
    for old, data in originals.items():
        new = moves.get(old, old)
        target = checked_path(root, new)
        if transformed[old] != data:
            target.write_bytes(transformed[old])
        if target.read_bytes() != transformed[old]:
            raise ValueError(f"Content verification failed: {new}")
        entries.append({"original": old, "current": new, "original_sha256": digest(data),
                        "relocated_sha256": digest(transformed[old]),
                        "transformation": "links_only" if data != transformed[old] else "byte_identical"})
    for path, before in references.items():
        owner = path.relative_to(root).as_posix()
        after = rewrite_references(root, owner, before, moves)
        if after != before:
            path.write_text(after, encoding="utf-8", newline="")
    # Remove only confirmed empty obsolete directories, never recursively.
    for folder in sorted((root / "docs").rglob("*"), key=lambda p: len(p.parts), reverse=True):
        if folder.is_dir() and not any(folder.iterdir()):
            checked_path(root, folder.relative_to(root).as_posix()).rmdir()
    manifest = {"date": "2026-10-26", "policy": "No deletions; dated content preserved except rebased paths",
                "original_file_count": len(entries), "moved_file_count": len(moves),
                "retained_open_files": retained, "files": entries}
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def audit_links(root: Path) -> dict:
    errors, optional_evidence = [], []
    count = 0
    for path in sorted((root / "docs").rglob("*.md")):
        owner = path.relative_to(root).as_posix()
        for href in sorted(destinations(path.read_text(encoding="utf-8"))):
            local = local_target(root, owner, href)
            if local is None:
                continue
            target, _ = local
            count += 1
            if target.exists():
                continue
            item = {"file": owner, "href": href}
            evidence_root = (root / "server/evaluation/results").resolve()
            try:
                target.relative_to(evidence_root)
                optional_evidence.append(item)
            except ValueError:
                errors.append(item)
    return {"local_links_checked": count, "missing_links": errors,
            "missing_local_evidence": optional_evidence}


def verify_preservation(root: Path, manifest: dict) -> list[str]:
    failures = []
    for entry in manifest["files"]:
        if Path(entry["current"]).name.startswith("~$"):
            continue
        path = checked_path(root, entry["current"])
        if not path.is_file():
            failures.append(f"Missing original document: {entry['current']}")
            continue
        # Live manuals may change after migration. Dated reports/binary receipts may not.
        frozen = any(entry["current"].startswith(f"docs/reports/{group}/")
                     for group in ("history", "weekly", "submission", "archive"))
        frozen |= entry["current"].startswith("docs/research/reference/")
        frozen |= path.suffix != ".md" and not entry["current"].startswith("docs/uml/")
        if frozen and digest(path.read_bytes()) != entry["relocated_sha256"]:
            failures.append(f"Historical content changed after relocation: {entry['current']}")
    for copy in manifest.get("preserved_copies", []):
        path = checked_path(root, copy["path"])
        if not path.is_file() or digest(path.read_bytes()) != copy["sha256"]:
            failures.append(f"Preserved index changed: {copy['path']}")
    return failures


def archive_index(root: Path, owner: str = "docs/README.md") -> None:
    name = "DOCUMENTATION" if owner == "docs/README.md" else "REPORTS"
    destination = f"docs/reports/history/{name}_INDEX_2026_10_26.md"
    target = checked_path(root, destination)
    if target.exists():
        raise ValueError("Original index already preserved")
    data = (root / owner).read_bytes()
    content = rewrite_references(root, owner, data.decode("utf-8"), {owner: destination}).encode("utf-8")
    target.write_bytes(content)
    manifest = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
    manifest.setdefault("preserved_copies", []).append({"original": owner, "path": destination,
                                                       "before_sha256": digest(data), "sha256": digest(content)})
    (root / MANIFEST).write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def repair_relocated_links(root: Path) -> None:
    manifest = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
    if verify_preservation(root, manifest):
        raise ValueError("Resolve unexpected historical changes before rebasing links")
    moves = {entry["original"]: entry["current"] for entry in manifest["files"]
             if entry["original"] != entry["current"]}
    changed = {}
    for path in sorted((root / "docs").rglob("*.md")):
        owner = path.relative_to(root).as_posix()
        before = path.read_bytes()
        # Owners are already at the new location; only old target directories remain.
        target_moves = {old: new for old, new in moves.items() if old != owner}
        after = rewrite_references(root, owner, before.decode("utf-8"), target_moves).encode("utf-8")
        if before != after:
            path.write_bytes(after)
            changed[owner] = digest(after)
    for entry in manifest["files"]:
        if entry["current"] in changed:
            entry["relocated_sha256"] = changed[entry["current"]]
            entry["transformation"] = "links_only"
    for entry in manifest.get("preserved_copies", []):
        if entry["path"] in changed:
            entry["sha256"] = changed[entry["path"]]
    (root / MANIFEST).write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_catalog(root: Path) -> None:
    groups = {}
    for path in sorted((root / "docs").rglob("*")):
        if not path.is_file() or path.relative_to(root).as_posix() == CATALOG or path.name.startswith("~$"):
            continue
        rel = path.relative_to(root / "docs")
        group = "/".join(rel.parts[:-1]) or "Current Manuals"
        groups.setdefault(group, []).append(rel)
    lines = ["# Documentation Catalog", "", "Generated by `python scripts/maintain_documentation.py --catalog`.",
             "All files are listed, including historical and binary artifacts. See [status](DOCUMENTATION_STATUS.md)",
             "for source review scope; inclusion here is not runtime verification.", ""]
    for group, paths in sorted(groups.items()):
        lines.extend([f"## {group}", ""])
        for path in paths:
            lines.append(f"- [{path.name}]({path.as_posix()})")
        lines.append("")
    (root / CATALOG).write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reorganize", action="store_true")
    parser.add_argument("--archive-index", action="store_true")
    parser.add_argument("--repair-links", action="store_true")
    parser.add_argument("--catalog", action="store_true")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not any(vars(args).values()):
        parser.error("Select --reorganize, --catalog or --check")
    if args.reorganize:
        manifest = reorganize(ROOT)
        print(json.dumps({k: v for k, v in manifest.items() if k != "files"}, ensure_ascii=False))
    if args.archive_index:
        archive_index(ROOT)
    if args.repair_links:
        repair_relocated_links(ROOT)
    if args.catalog:
        write_catalog(ROOT)
    if args.check:
        report = audit_links(ROOT)
        report["contract_errors"] = audit_contracts(ROOT)
        if (ROOT / MANIFEST).exists():
            manifest = json.loads((ROOT / MANIFEST).read_text(encoding="utf-8"))
            report["preservation_errors"] = verify_preservation(ROOT, manifest)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return int(bool(report["missing_links"] or report["contract_errors"] or report.get("preservation_errors")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
