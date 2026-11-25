"""Bounded document rendering. No model code, filesystem paths, macros or network IO."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import threading
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path
from xml.sax.saxutils import escape

from markdown_it import MarkdownIt

VERSION = "document-file:v1"
FORMATS = {
    "md": "text/markdown; charset=utf-8", "txt": "text/plain; charset=utf-8",
    "csv": "text/csv; charset=utf-8", "json": "application/json; charset=utf-8", "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
}
_FONT_LOCK = threading.Lock()


@dataclass(frozen=True)
class DocumentFile:
    data: bytes
    extension: str
    media_type: str


@dataclass(frozen=True)
class Block:
    kind: str
    text: str = ""
    level: int = 0
    rows: tuple[tuple[str, ...], ...] = ()


def filename_for(name: str, extension: str | None = None) -> str:
    name = unicodedata.normalize("NFC", name.strip())
    suffix = name.rsplit('.', 1)[-1].lower()
    if (suffix not in FORMATS or extension is not None and suffix != extension
            or not 4 <= len(name) <= 100 or name.startswith('.') or '..' in name
            or any(char in name for char in '/\\<>:"|?*') or any(unicodedata.category(char) in {'Cc', 'Cf'} for char in name)
            or re.fullmatch(r"(?i)(con|prn|aux|nul|com[1-9]|lpt[1-9])\..+", name)):
        raise ValueError("FILE_NAME_INVALID")
    return name


def requested_file(question: str) -> str | None:
    """Require an explicit creation verb and exactly one named file format."""
    value = unicodedata.normalize('NFD', question.casefold().replace('đ', 'd'))
    value = ''.join(char for char in value if not unicodedata.combining(char))
    if re.search(r"\b(khong|dung|chua|don't|do not|without)\b.{0,30}\b(tao|xuat|create|generate|export)\b", value):
        return None
    if not re.search(r"(?:^(?:(?:hay|vui long|giup toi|please|can you|could you)\s+)*|\b(?:va|and|then)\s+)(?:tao|xuat|create|generate|export)\b", value):
        return None
    found = set(re.findall(r"\b(md|txt|csv|json|docx|xlsx|pdf|pptx)\b", value))
    for word, extension in [('word', 'docx'), ('excel', 'xlsx'), ('powerpoint', 'pptx')]:
        if re.search(rf"\b{word}\b", value):
            found.add(extension)
    return next(iter(found)) if len(found) == 1 else None


def content_hash(content: str) -> str:
    return hashlib.sha256(content.encode('utf-8')).hexdigest()


def blocks_from_markdown(content: str) -> list[Block]:
    if not content.strip() or len(content.encode('utf-8')) > 65536:
        raise ValueError("FILE_CONTENT_LIMIT")
    if any(ord(char) < 32 and char not in '\n\r\t' for char in content):
        raise ValueError('FILE_CONTENT_INVALID')
    tokens = MarkdownIt('commonmark', {'html': False}).enable('table').parse(content)
    if len(tokens) > 6000:
        raise ValueError("FILE_STRUCTURE_LIMIT")

    def plain(token):
        return ''.join(child.content if child.type not in {'softbreak', 'hardbreak'} else '\n'
            for child in (token.children or []) if child.type in {'text', 'code_inline', 'softbreak', 'hardbreak', 'image'})

    result, rows, row, table = [], [], [], False
    for index, token in enumerate(tokens):
        if token.type == 'table_open':
            rows, table = [], True
        elif token.type == 'tr_open':
            row = []
        elif token.type == 'inline' and table:
            row.append(plain(token))
        elif token.type == 'tr_close':
            rows.append(tuple(row))
        elif token.type == 'table_close':
            if len(rows) > 1001 or max(map(len, rows), default=0) > 20:
                raise ValueError("FILE_TABLE_LIMIT")
            result.append(Block('table', rows=tuple(rows))); table = False
        elif token.type == 'inline' and not table:
            previous = tokens[index - 1]
            result.append(Block('heading' if previous.type == 'heading_open' else 'paragraph', plain(token),
                int(previous.tag[1:]) if previous.type == 'heading_open' else 0))
        elif token.type in {'fence', 'code_block'}:
            result.append(Block('code', token.content.rstrip()))
    if len(result) > 1000:
        raise ValueError("FILE_STRUCTURE_LIMIT")
    return result


def _table(blocks):
    tables = [block for block in blocks if block.kind == 'table']
    if tables:
        if len(tables) != 1:
            raise ValueError("FILE_SINGLE_TABLE_REQUIRED")
        return list(tables[0].rows)
    # Preserve prose rather than inventing columns or interpreting code as CSV.
    return [('Content',), *[(block.text,) for block in blocks if block.text]]


def _safe_cell(value):
    stripped = value.lstrip()
    return "'" + value if stripped.startswith(('=', '+', '-', '@', '\t', '\r')) else value


def _font():
    candidates = [Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'), Path('C:/Windows/Fonts/arial.ttf')]
    path = next((path for path in candidates if path.is_file()), None)
    if path is None:
        raise ValueError("FILE_UNICODE_FONT_UNAVAILABLE")
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    with _FONT_LOCK:
        if 'TheDocAI' not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont('TheDocAI', str(path)))
    return 'TheDocAI'


def render_document(content: str, extension: str, title: str = 'TheDocAI') -> DocumentFile:
    try:
        return _render_document(content, extension, title)
    except ValueError:
        raise
    except Exception as exc:
        raise ValueError('FILE_RENDER_FAILED') from exc


def _render_document(content: str, extension: str, title: str) -> DocumentFile:
    if extension not in FORMATS:
        raise ValueError("FILE_FORMAT_UNSUPPORTED")
    blocks = blocks_from_markdown(content)
    buffer = io.BytesIO()
    if extension in {'md', 'txt'}:
        text = content if extension == 'md' else '\n\n'.join(
            '\n'.join('\t'.join(row) for row in block.rows) if block.kind == 'table' else block.text for block in blocks)
        data = text.encode('utf-8')
    elif extension == 'json':
        # Export a versioned document, never infer a custom dataset schema from prose.
        data = json.dumps({'schema_version': 'document-json:v1', 'title': title[:200],
            'content_markdown': content, 'blocks': [asdict(block) for block in blocks]},
            ensure_ascii=False, allow_nan=False, indent=2).encode('utf-8')
    elif extension == 'csv':
        text = io.StringIO(newline='')
        csv.writer(text, lineterminator='\r\n').writerows([[_safe_cell(cell) for cell in row] for row in _table(blocks)])
        data = text.getvalue().encode('utf-8-sig')
    elif extension == 'xlsx':
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Font, PatternFill
        from openpyxl.utils import get_column_letter
        workbook = Workbook(); workbook.remove(workbook.active)
        tables = [list(block.rows) for block in blocks if block.kind == 'table'] or [_table(blocks)]
        if len(tables) > 20: raise ValueError('FILE_SHEET_LIMIT')
        for number, rows in enumerate(tables, 1):
            sheet = workbook.create_sheet('Data' if number == 1 else f'Data {number}')
            for index, row in enumerate(rows, start=1):
                for column, value in enumerate(row, start=1):
                    numeric = index > 1 and re.fullmatch(r'-?(?:0|[1-9]\d{0,13})(?:\.\d{1,8})?', value) and sum(char.isdigit() for char in value) <= 15
                    cell = sheet.cell(index, column, float(value) if numeric and '.' in value else int(value) if numeric else value)
                    if not numeric: cell.data_type = 's'
                    elif '.' in value: cell.number_format = '0.' + '0' * len(value.rsplit('.', 1)[1])
                    cell.alignment = Alignment(vertical='top', wrap_text=True)
                    if index == 1:
                        cell.font = Font(bold=True, color='FFFFFF'); cell.fill = PatternFill('solid', fgColor='237564')
            sheet.freeze_panes = 'A2'; sheet.auto_filter.ref = sheet.dimensions
            for column in range(1, sheet.max_column + 1):
                sheet.column_dimensions[get_column_letter(column)].width = min(50, max(14, max(len(str(sheet.cell(row, column).value or '')) for row in range(1, sheet.max_row + 1)) + 2))
        workbook.save(buffer); data = buffer.getvalue()
    elif extension == 'docx':
        from docx import Document
        from docx.shared import Pt
        document = Document(); document.core_properties.title = title[:200]
        document.styles['Normal'].font.name = 'Arial'; document.styles['Normal'].font.size = Pt(11)
        for block in blocks:
            if block.kind == 'heading':
                document.add_heading(block.text, level=min(6, block.level))
            elif block.kind == 'table':
                table = document.add_table(rows=0, cols=max(map(len, block.rows))); table.style = 'Table Grid'
                for row in block.rows:
                    cells = table.add_row().cells
                    for cell, value in zip(cells, row): cell.text = value
            else:
                paragraph = document.add_paragraph(block.text)
                if block.kind == 'code':
                    for run in paragraph.runs: run.font.name = 'Courier New'; run.font.size = Pt(9)
        document.save(buffer); data = buffer.getvalue()
    elif extension == 'pdf':
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
        font = _font(); page = landscape(A4) if any(len(row) > 6 for block in blocks for row in block.rows) else A4
        document = SimpleDocTemplate(buffer, pagesize=page, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36, title=title[:200])
        normal = ParagraphStyle('Body', fontName=font, fontSize=10, leading=15, wordWrap='CJK')
        story = []
        for block in blocks:
            if block.kind == 'table':
                columns = max(map(len, block.rows)); width = (page[0] - 72) / columns
                rows = [[Paragraph(escape(value).replace('\n', '<br/>'), normal) for value in row] for row in block.rows]
                table = Table(rows, colWidths=[width] * columns, repeatRows=1, hAlign='LEFT')
                table.setStyle(TableStyle([('GRID', (0, 0), (-1, -1), .4, colors.HexColor('#BBC3C5')), ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#E5F2EE')), ('VALIGN', (0, 0), (-1, -1), 'TOP'), ('LEFTPADDING', (0, 0), (-1, -1), 6), ('RIGHTPADDING', (0, 0), (-1, -1), 6)]))
                story.append(table)
            else:
                style = ParagraphStyle('Heading', parent=normal, fontSize=max(12, 20 - block.level * 2), leading=24, spaceAfter=8) if block.kind == 'heading' else normal
                story.append(Paragraph(escape(block.text).replace('\n', '<br/>'), style))
            story.append(Spacer(1, 8))
        document.build(story); data = buffer.getvalue()
    else:
        from pptx import Presentation
        from pptx.dml.color import RGBColor
        from pptx.util import Inches, Pt
        import textwrap
        presentation = Presentation(); presentation.slide_width = Inches(13.333); presentation.slide_height = Inches(7.5)
        heading, lines, heading_pending = title[:160], [], False

        def slide(text_lines, table_rows=None):
            nonlocal heading_pending
            heading_pending = False
            if len(presentation.slides) >= 50: raise ValueError('FILE_SLIDE_LIMIT')
            current = presentation.slides.add_slide(presentation.slide_layouts[6])
            box = current.shapes.add_textbox(Inches(.55), Inches(.35), Inches(12.2), Inches(1.1))
            box.text_frame.word_wrap = True; box.text_frame.text = heading
            for paragraph in box.text_frame.paragraphs:
                paragraph.font.size = Pt(28); paragraph.font.color.rgb = RGBColor.from_string('237564')
            if table_rows:
                columns = max(map(len, table_rows))
                if columns > 8: raise ValueError('FILE_SLIDE_TABLE_TOO_WIDE')
                table = current.shapes.add_table(len(table_rows), columns, Inches(.55), Inches(1.7), Inches(12.2), Inches(4.8)).table
                for i, row in enumerate(table_rows):
                    for j, value in enumerate(row):
                        if len(value) > 200: raise ValueError('FILE_SLIDE_CELL_LIMIT')
                        cell = table.cell(i, j); cell.text = value
                        for paragraph in cell.text_frame.paragraphs: paragraph.font.size = Pt(15)
            else:
                box = current.shapes.add_textbox(Inches(.65), Inches(1.7), Inches(12), Inches(5.1))
                box.text_frame.word_wrap = True
                for i, line in enumerate(text_lines):
                    paragraph = box.text_frame.paragraphs[0] if i == 0 else box.text_frame.add_paragraph()
                    paragraph.text = line; paragraph.font.size = Pt(20); paragraph.space_after = Pt(6)
        for block in blocks:
            if block.kind == 'heading':
                if lines: slide(lines); lines = []
                elif heading_pending: slide([])
                heading = block.text[:100]
                heading_pending = True
                remainder = textwrap.wrap(block.text[100:], width=88) if len(block.text) > 100 else []
                while len(remainder) >= 10:
                    slide(remainder[:10]); remainder = remainder[10:]
                lines = remainder
            elif block.kind == 'table':
                if lines: slide(lines); lines = []
                for offset in range(1, len(block.rows), 6): slide([], [block.rows[0], *block.rows[offset:offset + 6]])
                if len(block.rows) == 1: slide([], block.rows)
            else:
                for line in textwrap.wrap(block.text, width=88, replace_whitespace=False) or ['']:
                    lines.append(line)
                    if len(lines) == 10: slide(lines); lines = []
        if lines or heading_pending or not presentation.slides: slide(lines)
        presentation.save(buffer); data = buffer.getvalue()
    if len(data) > 10 * 1024 * 1024:
        raise ValueError('FILE_OUTPUT_LIMIT')
    return DocumentFile(data, extension, FORMATS[extension])
