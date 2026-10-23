"""Export a local Markdown report to DOCX using a Markdown parser and native tables."""

from __future__ import annotations

import argparse
from pathlib import Path

from docx import Document
from docx.shared import Cm, Pt, RGBColor
from markdown_it import MarkdownIt


def inline(paragraph, children, source_dir: Path) -> None:
    bold = italic = False
    for token in children or []:
        if token.type == "strong_open":
            bold = True
        elif token.type == "strong_close":
            bold = False
        elif token.type == "em_open":
            italic = True
        elif token.type == "em_close":
            italic = False
        elif token.type in {"text", "code_inline"}:
            run = paragraph.add_run(token.content)
            run.bold, run.italic = bold, italic
            if token.type == "code_inline":
                run.font.name = "Consolas"
                run.font.size = Pt(10)
        elif token.type in {"softbreak", "hardbreak"}:
            paragraph.add_run().add_break()
        elif token.type == "image":
            image_path = (source_dir / token.attrGet("src")).resolve()
            if not image_path.is_file():
                raise ValueError(f"Report image is not a local file: {image_path}")
            paragraph.add_run().add_picture(str(image_path), width=Cm(16.5))


def export(source: Path, target: Path) -> None:
    tokens = MarkdownIt("commonmark").enable("table").parse(source.read_text(encoding="utf-8"))
    document = Document()
    section = document.sections[0]
    section.top_margin = section.bottom_margin = Cm(1.8)
    section.left_margin = section.right_margin = Cm(2)
    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.1
    for name in ("Title", "Heading 1", "Heading 2", "Heading 3"):
        document.styles[name].font.name = "Times New Roman"
        document.styles[name].font.color.rgb = RGBColor.from_string("172B4D")
    lists = []
    paragraph = None
    table = None
    row = None
    cell_index = 0
    for token in tokens:
        kind = token.type
        if kind == "heading_open":
            level = int(token.tag[1:])
            paragraph = document.add_paragraph(style="Title" if level == 1 else f"Heading {min(level - 1, 3)}")
        elif kind in {"bullet_list_open", "ordered_list_open"}:
            lists.append("List Bullet" if kind == "bullet_list_open" else "List Number")
        elif kind in {"bullet_list_close", "ordered_list_close"}:
            lists.pop()
        elif kind == "table_open":
            table = document.add_table(rows=0, cols=0)
            table.style = "Table Grid"
        elif kind == "tr_open":
            row = []
            cell_index = 0
        elif kind in {"th_open", "td_open"}:
            row.append([])
            cell_index = len(row) - 1
        elif kind == "inline":
            if row is not None:
                row[cell_index] = token.children
            elif paragraph is not None:
                inline(paragraph, token.children, source.parent)
        elif kind == "tr_close":
            if not table.columns:
                for _ in row:
                    table.add_column(Cm(17 / len(row)))
            cells = table.add_row().cells
            for cell, children in zip(cells, row, strict=True):
                inline(cell.paragraphs[0], children, source.parent)
                for run in cell.paragraphs[0].runs:
                    run.font.size = Pt(10)
                    if len(table.rows) == 1:
                        run.bold = True
            row = None
        elif kind == "table_close":
            table = None
            document.add_paragraph()
        elif kind == "paragraph_open":
            if row is None:
                paragraph = document.add_paragraph(style=lists[-1] if lists else "Normal")
        elif kind in {"paragraph_close", "heading_close"}:
            paragraph = None
        elif kind == "fence":
            paragraph = document.add_paragraph()
            run = paragraph.add_run(token.content)
            run.font.name = "Consolas"
            run.font.size = Pt(9)
    target.parent.mkdir(parents=True, exist_ok=True)
    document.core_properties.title = source.stem
    document.core_properties.subject = "TheDocAI submission report; verify scope against runtime evidence"
    document.save(target)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    export(args.source, args.output)
    print(args.output)
