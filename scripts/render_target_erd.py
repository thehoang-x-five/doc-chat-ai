"""Render a proposed telemetry ERD separately; never change ORM or migrate a DB."""

from __future__ import annotations

import argparse
import copy
import json
import math
import xml.etree.ElementTree as ET

import fitz

from render_report_diagrams import ROOT, SVG_NS, erd_source, find_tools, load_schema, render_svg, sha, svg_metrics, vector_pdf

FOLDER = ROOT / "docs/uml/targets"
SPEC = FOLDER / "rag_telemetry_target.json"
GROUPS = {
    "01_execution_feedback": ("ĐỀ XUẤT: lượt thực thi và feedback bền vững",
                              ["rag_execution_traces", "pattern_feedback", "rag_pattern_catalog"]),
    "02_metrics_routing": ("ĐỀ XUẤT: thống kê và điều chỉnh RAG pattern",
                           ["pattern_metrics", "routing_adjustments", "rag_pattern_catalog"]),
    "03_meta_pattern": ("ĐỀ XUẤT: tổ hợp pattern và các bước thực thi",
                        ["meta_pattern_usage", "rag_pattern_execution_steps", "rag_pattern_catalog"]),
}


def column(spec: list, primary_key: list[str] = ()) -> dict:
    name, type_name, nullable = spec
    return {"name": name, "type": type_name, "nullable": nullable, "pk": name in primary_key,
            "unique": False, "fk": []}


def target_schema(base: dict, proposal: dict) -> dict:
    schema = copy.deepcopy(base)
    for name, table in proposal["new_tables"].items():
        if name in schema["tables"]:
            raise ValueError(f"Proposed table already exists in ORM: {name}")
        schema["tables"][name] = {"columns": [column(c, table["primary_key"]) for c in table["columns"]],
                                  "primary_key": table["primary_key"], "unique_keys": table["unique_keys"]}
    for name, columns in proposal["add_columns"].items():
        table = schema["tables"][name]
        existing = {c["name"] for c in table["columns"]}
        if any(c[0] in existing for c in columns):
            raise ValueError(f"Proposed column already exists: {name}")
        table["columns"] += [column(c) for c in columns]
    for name, keys in proposal["replace_unique_keys"].items():
        schema["tables"][name]["unique_keys"] = keys
    for name, keys in proposal["add_unique_keys"].items():
        schema["tables"][name]["unique_keys"] += keys
    for child, local, parent, remote, ondelete in proposal["foreign_keys"]:
        child_table, parent_table = schema["tables"][child], schema["tables"][parent]
        by_name = {c["name"]: c for c in child_table["columns"]}
        if not local or len(local) != len(remote) or not set(local) <= set(by_name):
            raise ValueError("Invalid proposed FK columns")
        if not set(remote) <= {c["name"] for c in parent_table["columns"]}:
            raise ValueError("Unknown proposed FK target")
        unique_targets = [parent_table["primary_key"]] + parent_table["unique_keys"]
        if sorted(remote) not in [sorted(key) for key in unique_targets]:
            raise ValueError("FK target must be PK or unconditional unique key")
        for src, dst in zip(local, remote, strict=True):
            target_column = next(c for c in parent_table["columns"] if c["name"] == dst)
            if by_name[src]["type"] != target_column["type"]:
                raise ValueError(f"FK type mismatch: {child}.{src} -> {parent}.{dst}")
            if ondelete == "SET NULL" and not by_name[src]["nullable"]:
                raise ValueError("SET NULL must not erase a required tenant/key column")
            by_name[src]["fk"].append(f"{parent}.{dst}")
        unique_child = sorted(local) in [sorted(child_table["primary_key"])] + [sorted(k) for k in child_table["unique_keys"]]
        schema["foreign_keys"].append({"child": child, "columns": local, "parent": parent,
                                      "target_columns": remote, "nullable": any(by_name[c]["nullable"] for c in local),
                                      "unique_child": unique_child, "ondelete": ondelete, "proposed": True})
    return schema


def diagram_source(schema: dict, proposal: dict, selected: list[str], title: str, compact: bool) -> str:
    source = erd_source(schema, selected, title, compact).replace("schema_dictionary.md", "target_schema_dictionary.md")
    if compact:
        source = source.replace("skinparam ranksep 45", "skinparam ranksep 85")
    changed = set(proposal["new_tables"]) | set(proposal["add_columns"])
    for name in changed:
        source = source.replace(f'entity "{name}" as {name} #EAF3F8', f'entity "{name}" as {name} #FFF1CF')
    for edge in schema["foreign_keys"]:
        if edge.get("proposed") and edge["child"] in selected and edge["parent"] in selected:
            parent, child = ("|o" if edge["nullable"] else "||"), ("o|" if edge["unique_child"] else "o{")
            old = f"{edge['parent']} {parent}--{child} {edge['child']} : {', '.join(edge['columns'])}"
            replacement = old.replace("--", "..", 1)
            if len(edge["columns"]) > 1:
                replacement = replacement.replace(" : " + ", ".join(edge["columns"]), " : " + r"\n".join(edge["columns"]))
            source = source.replace(old, replacement)
    return source.replace("endlegend", "TARGET / CHƯA TRIỂN KHAI - không phải schema hiện hành.\n"
                          "Nét liền: FK hiện có. Nét chấm: FK đề xuất.\n"
                          "Nền vàng: bảng mới hoặc cần thay đổi.\n"
                          "Thiết kế chỉ cho RAG pattern, không chấm model Auto.\nendlegend")


def validate_text_bounds(svg) -> None:
    root = ET.parse(svg).getroot()
    x0, y0, width, height = map(float, root.attrib["viewBox"].split())
    for label in root.iter(SVG_NS + "text"):
        x, y = float(label.attrib["x"]), float(label.attrib["y"])
        if x < x0 - 1 or x + float(label.attrib.get("textLength", "0")) > x0 + width + 1 or not y0 <= y <= y0 + height:
            raise ValueError(f"Text outside SVG canvas: {''.join(label.itertext())}")


def write_dictionary(schema: dict) -> None:
    (FOLDER / "target_schema.json").write_text(json.dumps(schema, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# TARGET: Từ điển schema đề xuất", "", "**CHƯA TRIỂN KHAI.** Đây không phải metadata ORM hiện hành.", "",
             "Giữ cột hiện hành và cộng delta đề xuất. Khóa unique / FK ghép có danh sách riêng.", ""]
    for name, table in schema["tables"].items():
        lines += [f"## {name}", "", "| Cột | Kiểu | PK | NULL | FK |", "|---|---|---|---|---|"]
        for c in table["columns"]:
            lines.append(f"| `{c['name']}` | `{c['type']}` | {c['pk']} | {c['nullable']} | {', '.join(c['fk']) or '-'} |")
        lines += ["", f"Unique keys: `{table['unique_keys']}`.", ""]
    lines += ["## FK hiện có và đề xuất", "", "| Bảng con / cột | Bảng cha / cột | Mới? | ON DELETE |",
              "|---|---|---|---|"]
    for edge in schema["foreign_keys"]:
        lines.append(f"| {edge['child']} ({', '.join(edge['columns'])}) | {edge['parent']} "
                     f"({', '.join(edge['target_columns'])}) | {bool(edge.get('proposed'))} | {edge['ondelete'] or 'DB default'} |")
    (FOLDER / "target_schema_dictionary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def build(args) -> dict:
    java, jar = find_tools(args)
    proposal = json.loads(SPEC.read_text(encoding="utf-8"))
    base = load_schema()
    schema = target_schema(base, proposal)
    FOLDER.mkdir(parents=True, exist_ok=True)
    write_dictionary(schema)
    views = {"rag_telemetry_target_full": ("TARGET: ERD toàn hệ thống khi triển khai telemetry đề xuất",
                                          list(schema["tables"])), **GROUPS}
    receipts = []
    for name, (title, selected) in views.items():
        source, svg, pdf, png = [FOLDER / f"{name}.{suffix}" for suffix in ("puml", "svg", "pdf", "png")]
        source.write_text(diagram_source(schema, proposal, selected, title, name != "rag_telemetry_target_full"), encoding="utf-8")
        render_svg(source, svg, java, jar)
        validate_text_bounds(svg)
        with vector_pdf(svg) as document:
            document.save(pdf, garbage=4, deflate=True)
            bounds = document[0].rect
            scale = min(2.0, 12000 / max(bounds.width, bounds.height), math.sqrt(60_000_000 / bounds.get_area()))
            pixels = document[0].get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
            pixels.save(png)
            metrics = svg_metrics(svg, document)
            if metrics["ascii_labels_not_extracted"] or metrics["unicode_labels_not_extracted"]:
                raise ValueError(f"Text / Vietnamese font lost in {name}")
            receipts.append({"name": name, "width": pixels.width, "height": pixels.height,
                             "source_sha256": sha(source), "png_sha256": sha(png), "metrics": metrics})
    receipt = {"status": proposal["status"], "base_schema_sha256": sha(ROOT / "server/app/db/models.py"),
               "proposal_sha256": sha(SPEC), "current_tables": len(base["tables"]),
               "target_tables": len(schema["tables"]), "current_fk": len(base["foreign_keys"]),
               "proposed_fk": len(proposal["foreign_keys"]), "target_fk": len(schema["foreign_keys"]),
               "rows": receipts, "scope": "Design only. No ORM, migration, database or runtime changes."}
    (FOLDER / "target_manifest.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--java")
    parser.add_argument("--jar")
    result = build(parser.parse_args())
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
