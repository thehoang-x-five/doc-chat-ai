"""Build report figures, lossless vector flows and schema-derived ERDs offline.

No app configuration, database, provider or credentials are loaded. Development
tools: Java/PlantUML, PyMuPDF, Pillow, SQLAlchemy, pgvector, python-docx.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

import fitz

ROOT = Path(__file__).resolve().parents[1]
UML = ROOT / "docs/uml"
OUTPUT = UML / "report"
SVG_NS = "{http://www.w3.org/2000/svg}"
GROUPS = {
    "01_identity": ("Danh tính và quyền workspace", "users refresh_tokens notifications workspaces workspace_users user_preferences"),
    "02_knowledge": ("Học liệu, phiên bản và neo trích dẫn", "document_categories documents document_versions chunks graph_chunk_mappings"),
    "03_multimodal": ("Chỉ mục đa phương thức và xuất bản Graph", "multimodal_assets multimodal_asset_embeddings document_index_capabilities embedding_models chunk_embeddings workspace_graph_publications"),
    "04_conversation": ("Hội thoại, thông điệp và trích dẫn", "conversations messages citations conversation_summaries summaries"),
    "05_agent": ("Agent, trạng thái và dấu vết bền vững", "agent_runs agent_steps agent_tool_calls agent_evidence agent_decisions human_approvals workflow_outbox"),
    "06_learning": ("Hồ sơ người học và quyết định", "learning_concepts learner_mastery learning_observations learning_goals study_recommendations learning_tasks learning_calendar_events"),
    "07_study": ("Tác vụ học tập và sử dụng AI", "jobs study_quiz_sets study_flashcard_decks study_artifacts ai_usage function_calls"),
    "08_memory": ("Bộ nhớ cá nhân và bằng chứng đồ thị", "memori_entities memori_entity_facts memori_pending_facts memori_entity_preferences memori_entity_attributes memori_knowledge_graph memori_fact_graph_links"),
    "09_memory_runtime": ("Phiên và bản ghi xử lý bộ nhớ", "memori_processes memori_process_attributes memori_sessions memori_conversations memori_conversation_messages"),
    "10_support": ("Trích xuất và thống kê pattern", "extraction_templates extraction_results pattern_feedback pattern_metrics routing_adjustments meta_pattern_usage"),
    "11_agent_identity": ("Agent riêng, nhóm và kỹ năng", "agent_definitions agent_config_revisions conversation_agent_memberships conversation_agent_groups agent_skills"),
    "12_agent_memory": ("Bộ nhớ Agent và nhóm có duyệt", "agent_memory_entries agent_memory_audit"),
}


def report_coverage() -> dict:
    """Validate declared source references, not semantic completeness of runtime."""
    path = UML / "report_sources/coverage.json"
    coverage = json.loads(path.read_text(encoding="utf-8"))
    names = [row["name"] for row in coverage["figures"]]
    actual = {p.stem for p in (UML / "report_sources").glob("*.puml")}
    if len(names) != len(set(names)) or set(names) != actual:
        raise ValueError("Coverage entries must match report sources exactly")
    for row in coverage["figures"]:
        targets = [UML / f"{row['canonical']}.puml"] + [ROOT / ref for ref in row["refs"]]
        if not row["topics"] or any(not p.is_file() or not p.resolve().is_relative_to(ROOT) for p in targets):
            raise ValueError(f"Invalid source reference: {row['name']}")
    return coverage


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_schema(path: Path = ROOT / "server/app/db/models.py") -> dict:
    # Loading this file directly avoids app.db.__init__ and session/settings side effects.
    spec = importlib.util.spec_from_file_location("report_diagram_models", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if not module.PGVECTOR_AVAILABLE:
        raise RuntimeError("Install pgvector in the development export environment before describing vector column types")
    return schema_snapshot(module.Base.metadata)


def schema_snapshot(metadata) -> dict:
    from sqlalchemy import UniqueConstraint

    tables, foreign_keys = {}, []
    for table in sorted(metadata.tables.values(), key=lambda item: item.name):
        unique_sets = [sorted(c.name for c in constraint.columns)
                       for constraint in table.constraints if isinstance(constraint, UniqueConstraint)]
        unique_sets += [sorted(c.name for c in index.columns) for index in table.indexes
                        if index.unique and index.dialect_options["postgresql"].get("where") is None]
        tables[table.name] = {
            "columns": [{"name": c.name, "type": str(c.type), "pk": c.primary_key,
                         "nullable": c.nullable, "unique": c.unique is True,
                         "fk": sorted(f.target_fullname for f in c.foreign_keys)} for c in table.columns],
            "primary_key": [c.name for c in table.primary_key.columns],
            "unique_keys": sorted(unique_sets),
        }
        for constraint in sorted(table.foreign_key_constraints,
                                 key=lambda c: tuple(element.parent.name for element in c.elements)):
            local = [e.parent.name for e in constraint.elements]
            target = [e.column.name for e in constraint.elements]
            target_table = constraint.elements[0].column.table.name
            one_child = (set(local) == set(tables[table.name]["primary_key"])
                         or sorted(local) in unique_sets
                         or len(local) == 1 and table.c[local[0]].unique is True)
            foreign_keys.append({"child": table.name, "columns": local, "parent": target_table,
                                 "target_columns": target, "nullable": any(table.c[c].nullable for c in local),
                                 "unique_child": bool(one_child), "ondelete": constraint.ondelete})
    return {"tables": tables, "foreign_keys": foreign_keys}


def validate_groups(schema: dict) -> None:
    names = [name for _, group in GROUPS.values() for name in group.split()]
    if len(names) != len(set(names)) or set(names) != set(schema["tables"]):
        raise ValueError(f"ERD groups must cover every table exactly once; missing={set(schema['tables'])-set(names)}")


def column_label(column: dict, compact: bool) -> str:
    flags = ",".join(flag for flag, enabled in (("PK", column["pk"]), ("FK", bool(column["fk"])),
                                               ("UQ", column["unique"])) if enabled)
    type_name = column["type"]
    if compact:
        type_name = re.sub(r"VARCHAR\(\d+\)", "str", type_name).replace("TIMESTAMP", "time")
    return f"{column['name']} : {type_name}{' ['+flags+']' if flags else ''}{' ?' if column['nullable'] else ''}"


def erd_source(schema: dict, selected: list[str], title: str, compact: bool) -> str:
    lines = ["@startuml", "!theme plain", f"title {title}", "hide circle", "hide methods",
             "top to bottom direction", "skinparam linetype ortho", "skinparam shadowing false",
             "skinparam defaultFontName Arial", "skinparam defaultFontSize 17",
             "skinparam nodesep 35", "skinparam ranksep 45", "skinparam padding 8",
             "skinparam classAttributeIconSize 0", "skinparam backgroundColor white"]
    for name in selected:
        table = schema["tables"][name]
        columns = table["columns"]
        if compact:
            keys = [c for c in columns if c["pk"] or c["fk"]]
            business = [c for c in columns if not c["pk"] and not c["fk"]][:2]
            columns = keys + business
        lines.append(f'entity "{name}" as {name} #EAF3F8 {{')
        for column in columns:
            lines.append("  " + column_label(column, compact))
        if compact and len(columns) < len(table["columns"]):
            lines.append(f"  .. +{len(table['columns']) - len(columns)} cột trong schema_dictionary.md ..")
        lines.append("}")
    for edge in schema["foreign_keys"]:
        if edge["child"] in selected and edge["parent"] in selected:
            # A FK alone does not require a parent to have a child. Nullable changes
            # the parent endpoint; only a non-partial unique key changes child max.
            parent = "|o" if edge["nullable"] else "||"
            child = "o|" if edge["unique_child"] else "o{"
            lines.append(f"{edge['parent']} {parent}--{child} {edge['child']} : {', '.join(edge['columns'])}")
    lines += ["legend bottom", "PK: khóa chính | FK: khóa ngoại | ?: cho phép NULL",
              "Một bản ghi cha có thể chưa có bản ghi con.", "FK liên miền: xem schema_dictionary.md.",
              "ID trong JSON/ARRAY không tự thành khóa ngoại SQL.", "endlegend", "@enduml"]
    return "\n".join(lines) + "\n"


def write_schema(schema: dict) -> list[Path]:
    validate_groups(schema)
    folder = OUTPUT / "erd_sources"
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for key, (title, names) in GROUPS.items():
        path = folder / f"erd_{key}.puml"
        path.write_text(erd_source(schema, names.split(), title, True), encoding="utf-8")
        paths.append(path)
        if len(names.split()) > 3:
            for offset in range(0, len(names.split()), 3):
                panel = folder / f"plate_{key}_{offset // 3 + 1}.puml"
                panel.write_text(erd_source(schema, names.split()[offset:offset+3],
                                            f"{title} / {offset // 3 + 1}", True), encoding="utf-8")
                paths.append(panel)
    path = folder / "erd_all_tables.puml"
    path.write_text(erd_source(schema, list(schema["tables"]), "TheDocAI - toàn bộ lược đồ ORM", False), encoding="utf-8")
    paths.append(path)
    (OUTPUT / "schema.json").write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8")
    lines = ["# Từ điển lược đồ ORM", "", "Sinh từ `server/app/db/models.py`, không kiểm trực tiếp database đang chạy.",
             "Giữ mọi cột và FK đã khai báo. ID trong JSON/ARRAY không tự thành ràng buộc SQL.", "",
             f"Số bảng: {len(schema['tables'])}; ràng buộc khóa ngoại: {len(schema['foreign_keys'])}.", ""]
    for name, table in schema["tables"].items():
        lines += [f"## {name}", "", "| Cột | Kiểu | Khóa chính | Cho NULL | Khóa ngoại khai báo |", "|---|---|---|---|---|"]
        for c in table["columns"]:
            lines.append(f"| `{c['name']}` | `{c['type']}` | {c['pk']} | {c['nullable']} | {', '.join(c['fk']) or '-'} |")
        lines += ["", f"Khóa chính: `{', '.join(table['primary_key'])}`.",
                  f"Khóa unique không có điều kiện: `{table['unique_keys']}`.", ""]
    lines += ["## Danh sách khóa ngoại", "", "| Cột con | Cột cha | Cho NULL | Con unique | ON DELETE |",
              "|---|---|---|---|---|"]
    for e in schema["foreign_keys"]:
        lines.append(f"| {e['child']}.{','.join(e['columns'])} | {e['parent']}.{','.join(e['target_columns'])} | {e['nullable']} | {e['unique_child']} | {e['ondelete'] or 'DB default'} |")
    (OUTPUT / "schema_dictionary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return paths


def render_svg(source: Path, output: Path, java: str, jar: Path) -> None:
    content = source.read_text(encoding="utf-8")
    # Remove presentation scaling only; all activities, branches and notes remain.
    content = re.sub(r"(?m)^scale[^\r\n]*\r?\n", "", content)
    with tempfile.TemporaryDirectory(prefix="thedocai-diagram-") as temp:
        target = Path(temp) / source.name
        target.write_text(content, encoding="utf-8")
        result = subprocess.run([java, "-Xmx2g", "-Djava.awt.headless=true", "-jar", str(jar),
                                 "-charset", "UTF-8", "-tsvg", str(target)], capture_output=True, timeout=180)
        files = list(Path(temp).glob("*.svg"))
        if result.returncode or len(files) != 1:
            raise RuntimeError(f"PlantUML failed for {source.name}: {result.stderr.decode(errors='replace')[:800]}")
        tree = ET.parse(files[0]).getroot()
        if tree.tag != SVG_NS + "svg" or "Syntax Error" in files[0].read_text(encoding="utf-8"):
            raise ValueError(f"Invalid rendered diagram: {source}")
        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(files[0], output)


def vector_pdf(svg: Path) -> fitz.Document:
    document = fitz.open(svg)
    try:
        return fitz.open(stream=document.convert_to_pdf(), filetype="pdf")
    finally:
        document.close()


def normalized(text: str) -> str:
    return " ".join(unicodedata.normalize("NFC", text).split())


def svg_metrics(svg: Path, pdf: fitz.Document) -> dict:
    root = ET.parse(svg).getroot()
    labels = [normalized("".join(node.itertext())) for node in root.iter(SVG_NS + "text")]
    text = normalized(pdf[0].get_text())
    missing = [label for label in labels if label.isascii() and len(label) > 5 and label not in text]
    unicode_missing = [label for label in labels if not label.isascii() and len(label) > 5 and label not in text]
    return {"width": pdf[0].rect.width, "height": pdf[0].rect.height,
            "text_labels": len(labels), "ascii_labels_not_extracted": missing[:15],
            "unicode_labels_not_extracted": unicode_missing[:15],
            "font_size": min(float(n.attrib.get("font-size", "14")) for n in root.iter(SVG_NS + "text"))}


def page_tiles(bounds: fitz.Rect, width: float, height: float, overlap: float = 32) -> list[fitz.Rect]:
    if min(width, height) <= overlap:
        raise ValueError("Tile dimensions must exceed overlap")
    nx = max(1, math.ceil((bounds.width - overlap) / (width - overlap)))
    ny = max(1, math.ceil((bounds.height - overlap) / (height - overlap)))
    return [fitz.Rect(bounds.x0 + x * (width - overlap), bounds.y0 + y * (height - overlap),
                      min(bounds.x1, bounds.x0 + x * (width - overlap) + width),
                      min(bounds.y1, bounds.y0 + y * (height - overlap) + height))
            for y in range(ny) for x in range(nx)]


def export_detail(document: fitz.Document, destination: Path, title: str, dpi: int = 300) -> dict:
    """Tile the entire drawing, including connector-only/empty cells, without loss."""
    result = fitz.open()
    page = document[0]
    # Source fonts normally start at 11-14 pt. No global fit-to-page reduction.
    tiles = page_tiles(page.rect, 750, 480)
    destination.mkdir(parents=True, exist_ok=True)
    for index, tile in enumerate(tiles, 1):
        target = result.new_page(width=842, height=595)
        target.insert_text((38, 24), f"{title[:75]} | part {index}/{len(tiles)}", fontsize=10)
        box = fitz.Rect(38, 44, 38 + tile.width, 44 + tile.height)
        target.show_pdf_page(box, document, 0, clip=tile, keep_proportion=True)
        target.insert_text((38, 564), f"Source window x={tile.x0:.0f} y={tile.y0:.0f}; read row-major; overlap 32 pt.", fontsize=9)
        target.get_pixmap(dpi=dpi).save(destination / f"part_{index:04}.png")
    result.save(destination / "detail.pdf", garbage=4, deflate=True)
    result.close()
    return {"tiles": len(tiles), "source_windows": [list(rect) for rect in tiles], "scale": 1.0, "dpi": dpi}


def insert_vi_label(page, point, text: str, size: int = 9) -> None:
    candidates = [Path(os.environ.get("REPORT_FONT_FILE", "")), Path("C:/Windows/Fonts/arial.ttf"),
                  Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")]
    font = next((p for p in candidates if p.is_file()), None)
    if font is None:
        raise ValueError("Set REPORT_FONT_FILE to a font supporting Vietnamese")
    page.insert_text(point, text, fontsize=size, fontname="reportvi", fontfile=str(font))


def make_figure(document: fitz.Document, svg: Path, name: str, book: fitz.Document, dpi: int) -> dict:
    source = document[0]
    landscape = source.rect.width / source.rect.height >= 1.2
    width, height = (842, 595) if landscape else (595, 842)
    target = book.new_page(width=width, height=height)
    insert_vi_label(target, (32, 24), f"TheDocAI | {name}", 11)
    available = fitz.Rect(30, 42, width - 30, height - 43)
    scale = min(available.width / source.rect.width, available.height / source.rect.height)
    target.show_pdf_page(available, document, 0)
    insert_vi_label(target, (32, height - 17), "Bản trình bày theo miền. Chi tiết: flow gốc và từ điển schema.")
    path = OUTPUT / "figures" / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    target.get_pixmap(dpi=dpi).save(path)
    minimum = svg_metrics(svg, document)["font_size"] * scale
    return {"png": path.relative_to(ROOT).as_posix(), "print_font_pt": round(minimum, 2),
            "recommended": minimum >= 8, "page": len(book), "orientation": "landscape" if landscape else "portrait"}


def write_gallery(rows: list[dict], word_name: str) -> None:
    from html import escape
    from PIL import Image

    coverage = report_coverage()
    titles = {row["name"]: row["title"] for row in coverage["figures"]}
    poster = next(row["poster"] for row in rows if row.get("poster"))
    lines = ["<!doctype html><html lang='vi'><meta charset='utf-8'>",
             "<meta name='viewport' content='width=device-width,initial-scale=1'>",
             "<title>TheDocAI - Sơ đồ tiếng Việt cho báo cáo</title>",
             "<style>body{font:16px system-ui;margin:24px;color:#17202a;max-width:1200px;overflow-wrap:anywhere}img{max-width:100%;height:auto}section{border-top:1px solid #ccc;padding:20px 0}a{color:#1262a1}p{line-height:1.6}</style>",
             "<h1>TheDocAI - Sơ đồ kiến trúc tiếng Việt</h1>",
             f"<p>{len(coverage['figures'])} hình theo miền / góc nhìn; PNG 300 dpi để chèn báo cáo, SVG/PDF để phóng to. Không lược bỏ bản kỹ thuật gốc.</p>",
             f"<p><a href='report_figures.pdf'>PDF A4</a> | <a href='{escape(word_name)}'>Bản Word tiếng Việt</a> | <a href='coverage.md'>Đối chiếu phạm vi / source</a> | <a href='schema_dictionary.md'>Từ điển schema</a></p>",
             "<p><a href='DIAGRAM_TYPES.md'>Rà soát loại sơ đồ: đã có và giới hạn còn lại</a></p>",
             "<p><strong>Phân biệt:</strong> bốn bảng telemetry trong ERD hiện chưa có caller DB. <a href='../targets/README.md'>ERD mục tiêu để triển khai</a> | <a href='../targets/rag_telemetry_target_full.png'>Ảnh toàn bộ TARGET</a>. Đây là đề xuất, chưa có trong runtime.</p>",
             "<p>Tên bảng, cột và định danh code giữ nguyên. ERD plate giữ PK/FK và hai cột nghiệp vụ; mọi cột / quan hệ nằm trong ERD toàn bộ và từ điển. Bản trình bày không khẳng định bao phủ mọi nhánh runtime.</p>",
             "<section id='erd-toan-bo'><h2>ERD toàn bộ trong một ảnh</h2>",
             "<p>Mọi bảng, cột và FK của schema đã xuất. Ảnh lớn để nhìn / zoom tổng thể, không phải một trang A4 có chữ đọc rõ.</p>",
             "<p><a href='posters/erd_all_tables.png'>Mở ảnh PNG gốc</a> | <a href='svg/erd_all_tables.svg'>SVG phóng to</a> | <a href='pdf/erd_all_tables.pdf'>PDF vector</a></p>",
             f"<a href='posters/erd_all_tables.png'><img width='{poster['width']}' height='{poster['height']}' src='posters/erd_all_tables.png' alt='Toàn bộ ERD của schema đã xuất'></a></section>",
             "<nav aria-label='Mục lục sơ đồ'><h2>Mục lục</h2><ol>"]
    for row in coverage["figures"]:
        lines.append(f"<li><a href='#{escape(row['name'])}'>{escape(row['title'])}</a></li>")
    lines += ["</ol></nav>"]
    for row in sorted(rows, key=lambda r: (not bool(r.get("figure")), rows.index(r))):
        label = escape(row["name"])
        title = escape(titles.get(row["name"], row.get("title", row["name"])))
        href = escape(row["svg"].removeprefix("docs/uml/report/"))
        lines += [f"<section id='{label}'><h2>{title}</h2><p><a href='{href}'>SVG đầy đủ của hình</a>",
                  f" | <a href='{escape(row['pdf'].removeprefix('docs/uml/report/'))}'>PDF vector</a></p>"]
        if row["name"] in titles:
            meta = next(r for r in coverage["figures"] if r["name"] == row["name"])
            lines.append(f"<p>{escape('; '.join(meta['topics']))}. <a href='../{meta['canonical']}.puml'>Flow kỹ thuật gốc</a></p>")
        elif not row.get("figure") and not row["name"].startswith("erd_"):
            lines.append("<p>Bản kỹ thuật gốc, giữ nguyên ngôn ngữ / chi tiết nguồn; không phải hình A4 tiếng Việt ở trên.</p>")
        if row.get("figure"):
            png = escape(row["figure"]["png"].removeprefix("docs/uml/report/"))
            with Image.open(ROOT / row["figure"]["png"]) as picture:
                width, height = picture.size
            lines.append(f"<a href='{png}'><img width='{width}' height='{height}' loading='lazy' src='{png}' alt='{label}'></a>")
        if row.get("detail"):
            lines.append(f"<p><a href='details/{label}/detail.pdf'>Chi tiết chia ô: {row['detail']['tiles']} trang</a></p>")
        lines.append("</section>")
    lines.append("</html>")
    (OUTPUT / "index.html").write_text("\n".join(lines), encoding="utf-8")


def write_coverage(coverage: dict) -> None:
    lines = ["# Đối chiếu sơ đồ tiếng Việt với source", "", coverage["scope"], "",
             "Đây là phạm vi trình bày đã khai báo, không phải bằng chứng tự động rằng mọi nhánh code đã được vẽ / kiểm thử.",
             "Tên hàm, model, bảng/cột, trạng thái và endpoint giữ nguyên để tra code.", "",
             "| Hình | Nội dung thể hiện | Flow tham chiếu | Source đối chiếu |", "|---|---|---|---|"]
    for row in coverage["figures"]:
        refs = ", ".join(f"[{Path(ref).name}](../../../{ref})" for ref in row["refs"])
        lines.append(f"| [{row['title']}](svg/{row['name']}.svg) | {'; '.join(row['topics'])} | "
                     f"[{row['canonical']}](../{row['canonical']}.puml) | {refs} |")
    lines += ["", "## Không lược bỏ nội dung gốc", "",
              "Mười flow kỹ thuật gốc vẫn có bản SVG/PDF đầy đủ riêng, giữ cả note và nhánh chi tiết.",
              "Hình tiếng Việt chia các miền dài thành nhiều hình; không thay thế từng câu lệnh / mọi early return.",
              "ERD plate là phép chiếu cột; toàn bộ bảng và FK của schema đã xuất nằm trong ERD toàn bộ và từ điển.",
              "Không dịch tên bảng / cột thành định danh khác, không biến JSON ID thành SQL FK.", "",
              "## Giới hạn kiến trúc giữ nguyên", "",
              "- P3 initial chạy trong request; recovery worker có lease/checkpoint, không resume giữa token.",
              "- Scoring CloudCode không phải scoring chung xuyên provider; Fit là prior, không phải benchmark.",
              "- Native ảnh/bảng khác text OCR; temporal là ASR text. Không có native audio/video embedding.",
              "- Kịch bản DONE, ảnh hợp lệ và export media completed là các chốt riêng.",
              "- Trace UI hiện nạp trang đầu; feedback process-local; reminder cần browser mở.", ""]
    (OUTPUT / "coverage.md").write_text("\n".join(lines), encoding="utf-8")


def write_word(rows: list[dict]) -> str:
    from docx import Document
    from docx.enum.section import WD_ORIENT, WD_SECTION_START
    from docx.shared import Inches

    doc = Document()
    figures = [row for row in rows if row.get("figure")]
    for index, row in enumerate(figures):
        section = doc.add_section(WD_SECTION_START.NEW_PAGE) if index else doc.sections[0]
        landscape = row["figure"]["orientation"] == "landscape"
        section.orientation = WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
        section.page_width, section.page_height = ((Inches(11.7), Inches(8.3)) if landscape
                                                   else (Inches(8.3), Inches(11.7)))
        section.left_margin = section.right_margin = Inches(0.35)
        section.top_margin = section.bottom_margin = Inches(0.3)
        # Image already includes its title/footer; avoid a second heading reducing scale.
        doc.add_picture(str(ROOT / row["figure"]["png"]), width=Inches(10.4 if landscape else 7.3))
    path = OUTPUT / "report_figures_vi.docx"
    # Do not close Office or overwrite a document held open by the user.
    try:
        doc.save(path)
    except PermissionError:
        digest = hashlib.sha256("".join(sha(ROOT / r["figure"]["png"]) for r in figures).encode()).hexdigest()[:10]
        path = OUTPUT / f"report_figures_vi_{digest}.docx"
        doc.save(path)
    return path.name


def export_erd_poster(document: fitz.Document) -> dict:
    """One complete image, bounded RAM, not an A4 readability claim."""
    bounds = document[0].rect
    scale = min(2.0, 12000 / max(bounds.width, bounds.height),
                math.sqrt(60_000_000 / (bounds.width * bounds.height)))
    destination = OUTPUT / "posters/erd_all_tables.png"
    destination.parent.mkdir(parents=True, exist_ok=True)
    pixmap = document[0].get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False)
    pixmap.save(destination)
    return {"png": destination.relative_to(ROOT).as_posix(), "width": pixmap.width,
            "height": pixmap.height, "scale": scale, "sha256": sha(destination),
            "source_bounds": list(bounds), "scope": "All ORM tables, columns and declared FK edges; zoom/poster, not A4."}


def find_tools(args) -> tuple[str, Path]:
    java = args.java or shutil.which("java")
    if not java:
        candidates = list(Path("C:/Program Files/Eclipse Adoptium").glob("*/bin/java.exe"))
        java = str(candidates[-1]) if candidates else None
    jars = list((Path.home() / ".vscode/extensions").glob("jebbs.plantuml-*/plantuml.jar"))
    jar = Path(args.jar or os.environ.get("PLANTUML_JAR") or (jars[-1] if jars else ""))
    if not java or not jar.is_file():
        raise ValueError("Specify --java and --jar, or install Java and set PLANTUML_JAR")
    return java, jar.resolve()


def build(args) -> dict:
    java, jar = find_tools(args)
    coverage = report_coverage()
    schema = load_schema()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    generated = write_schema(schema)
    canonical = sorted(UML.glob("[0-9][0-9]_*.puml"))
    summaries = sorted((UML / "report_sources").glob("*.puml"))
    sources = canonical + summaries + generated
    unknown = set(args.detail) - {p.stem for p in sources} - {"all"}
    if unknown:
        raise ValueError(f"Unknown diagram detail selection: {sorted(unknown)}")
    previous_path = OUTPUT / "manifest.json"
    previous = json.loads(previous_path.read_text(encoding="utf-8")) if previous_path.exists() else {}
    cache_path = OUTPUT / "render_cache.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}
    prior = {r["name"]: r for r in previous.get("rows", [])}
    rows, book = [], fitz.open()
    for source in sources:
        name = source.stem
        print(f"Rendering {name}", flush=True)
        svg = OUTPUT / "svg" / f"{name}.svg"
        cache_key = {"source_sha256": sha(source), "jar_sha256": sha(jar)}
        cached = cache.get(name, {})
        valid_cache = (svg.exists() and all(cached.get(k) == v for k, v in cache_key.items())
                       and cached.get("svg_sha256") == sha(svg))
        valid_prior = (svg.exists() and prior.get(name, {}).get("source_sha256") == sha(source)
                       and previous.get("plantuml_jar_sha256") == sha(jar))
        if not (args.reuse and (valid_cache or valid_prior)):
            render_svg(source, svg, java, jar)
        cache[name] = {**cache_key, "svg_sha256": sha(svg)}
        cache_path.write_text(json.dumps(cache, indent=2) + "\n", encoding="utf-8")
        with vector_pdf(svg) as document:
            pdf = OUTPUT / "pdf" / f"{name}.pdf"
            pdf.parent.mkdir(parents=True, exist_ok=True)
            document.save(pdf, garbage=4, deflate=True)
            row = {"name": name, "source": source.relative_to(ROOT).as_posix(), "source_sha256": sha(source),
                   "svg": svg.relative_to(ROOT).as_posix(), "pdf": pdf.relative_to(ROOT).as_posix(),
                   "metrics": svg_metrics(svg, document)}
            row["title"] = next((normalized("".join(node.itertext()))
                                 for node in ET.parse(svg).getroot().iter(SVG_NS + "text")), name)
            if source in summaries or name.startswith("plate_"):
                row["figure"] = make_figure(document, svg, name, book, args.dpi)
            if name == "erd_all_tables":
                row["poster"] = export_erd_poster(document)
            if name in args.detail or "all" in args.detail:
                tile_count = len(page_tiles(document[0].rect, 750, 480))
                if tile_count > args.max_detail_pages:
                    raise ValueError(f"{name} needs {tile_count} detail pages; explicitly raise --max-detail-pages")
                row["detail"] = export_detail(document, OUTPUT / "details" / name, name, args.dpi)
            rows.append(row)
    too_small = [r["name"] for r in rows if r.get("figure") and not r["figure"]["recommended"]]
    if too_small:
        raise ValueError(f"Report figures below 8 pt at A4; split the source before publishing: {too_small}")
    book.save(OUTPUT / "report_figures.pdf", garbage=4, deflate=True)
    book.close()
    word_name = write_word(rows)
    write_gallery(rows, word_name)
    write_coverage(coverage)
    manifest = {"schema_source": "server/app/db/models.py", "schema_sha256": sha(ROOT / "server/app/db/models.py"),
                "tables": len(schema["tables"]), "foreign_keys": len(schema["foreign_keys"]),
                "plantuml_jar_sha256": sha(jar), "dpi": args.dpi, "rows": rows,
                "word": (OUTPUT / word_name).relative_to(ROOT).as_posix(),
                "coverage_sha256": sha(UML / "report_sources/coverage.json"),
                "reference_sha256": {ref: sha(ROOT / ref) for r in coverage["figures"] for ref in r["refs"]},
                "scope": "Diagram rendering and ORM metadata only; not live DB migration or product verification."}
    for row in rows:
        if sha(ROOT / row["source"]) != row["source_sha256"]:
            raise RuntimeError("Diagram source changed while rendering; rebuild from a stable snapshot")
    (OUTPUT / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


def verify_pack() -> dict:
    from PIL import Image, ImageStat

    manifest = json.loads((OUTPUT / "manifest.json").read_text(encoding="utf-8"))
    errors = []
    coverage = report_coverage()
    if sha(UML / "report_sources/coverage.json") != manifest.get("coverage_sha256"):
        errors.append("Coverage metadata changed since export")
    for ref, digest in manifest.get("reference_sha256", {}).items():
        if sha(ROOT / ref) != digest:
            errors.append(f"Referenced source changed: {ref}")
    if sha(ROOT / manifest["schema_source"]) != manifest["schema_sha256"]:
        errors.append("ORM changed since export")
    schema = load_schema()
    validate_groups(schema)
    snapshot = json.loads((OUTPUT / "schema.json").read_text(encoding="utf-8"))
    if snapshot != schema:
        errors.append("Saved schema differs from ORM")
    figures = []
    for row in manifest["rows"]:
        if sha(ROOT / row["source"]) != row["source_sha256"]:
            errors.append(f"Stale source: {row['name']}")
        with fitz.open(ROOT / row["pdf"]) as document:
            metrics = svg_metrics(ROOT / row["svg"], document)
            if metrics["ascii_labels_not_extracted"]:
                errors.append(f"Text extraction mismatch: {row['name']}")
            if (row["name"].startswith(("report_", "plate_", "erd_"))
                    and metrics["unicode_labels_not_extracted"]):
                errors.append(f"Vietnamese text extraction mismatch: {row['name']}")
        if row.get("figure"):
            figure = row["figure"]
            figures.append(figure)
            if figure["print_font_pt"] < 8:
                errors.append(f"Print text below 8 pt: {row['name']}")
            with Image.open(ROOT / figure["png"]) as image:
                image.load()
                minimum_pixels = int(595 * manifest["dpi"] / 72) - 4
                if min(image.size) < minimum_pixels or ImageStat.Stat(image.convert("L")).stddev[0] < 4:
                    errors.append(f"Blank/low resolution figure: {row['name']}")
        if row.get("poster"):
            poster = row["poster"]
            if sha(ROOT / poster["png"]) != poster["sha256"]:
                errors.append("ERD poster hash mismatch")
            with Image.open(ROOT / poster["png"]) as image:
                if image.size != (poster["width"], poster["height"]):
                    errors.append("ERD poster geometry mismatch")
                if ImageStat.Stat(image.convert("L")).stddev[0] < 4:
                    errors.append("ERD poster is blank")
    with fitz.open(OUTPUT / "report_figures.pdf") as book:
        if len(book) != len(figures):
            errors.append("Report PDF page count differs from figures")
        for index, page in enumerate(book):
            for word in page.get_text("words"):
                if not page.rect.contains(fitz.Rect(word[:4])):
                    errors.append(f"Text clipped on report PDF page {index + 1}")
    from docx import Document
    word = Document(ROOT / manifest["word"])
    if len(word.inline_shapes) != len(figures):
        errors.append("Word figure count differs from manifest")
    return {"diagrams": len(manifest["rows"]), "figures": len(figures), "vietnamese_flows": len(coverage["figures"]),
            "tables": len(schema["tables"]),
            "foreign_keys": len(schema["foreign_keys"]), "minimum_print_font_pt": min(f["print_font_pt"] for f in figures),
            "errors": errors}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--java")
    parser.add_argument("--jar")
    parser.add_argument("--dpi", type=int, choices=(150, 300), default=300)
    parser.add_argument("--detail", action="append", default=[], help="Canonical source stem or all; large appendices include every tile")
    parser.add_argument("--reuse", action="store_true", help="Reuse SVG only when source and renderer hashes match")
    parser.add_argument("--max-detail-pages", type=int, default=100, help="Refuse unbounded multi-GB tile exports by default")
    parser.add_argument("--check", action="store_true", help="Check existing export/schema/fonts/images without rerendering")
    args = parser.parse_args()
    if args.check:
        report = verify_pack()
        print(json.dumps(report, indent=2))
        if report["errors"]:
            raise SystemExit(1)
        return
    manifest = build(args)
    print(f"Rendered {len(manifest['rows'])} diagrams; schema {manifest['tables']} tables / {manifest['foreign_keys']} FKs")


if __name__ == "__main__":
    main()
