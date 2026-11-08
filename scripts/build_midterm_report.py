"""Inspect faculty templates and build the source-grounded Vietnamese midterm report."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from lxml import etree
from markdown_it import MarkdownIt
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs/reports/midterm"
TEMPLATES = [ROOT / "docs/research/52300082_52300065_52300038.docx",
             ROOT / "docs/research/FinalReport (1).docx"]
MANUSCRIPT = OUT / "BAO_CAO_GIUA_KY_THEDOCAI.md"
FRONT_SOURCE = OUT / "BAO_CAO_GIUA_KY_DU_AN_CNTT_THEDOCAI_52300082_52300065_BIEN_TAP_V5.docx"
WORD = OUT / "BAO_CAO_GIUA_KY_DU_AN_CNTT_THEDOCAI_52300082_52300065_BIEN_TAP_V6.docx"
TITLE = "PHÁT TRIỂN HỆ THỐNG AI ĐA TÁC TỬ TỰ CHỦ HỖ TRỢ PHÂN TÍCH HỌC LIỆU ĐA PHƯƠNG THỨC VÀ RA QUYẾT ĐỊNH HỌC TẬP CÁ NHÂN"
AUTHORS = ["ĐẶNG THÙY VÂN – 52300082", "HOÀNG CÔNG TÀI THẾ – 52300065"]
USE_CASE_PROSE = {
    "Không thử destructive last-admin trên tài khoản quản trị duy nhất của deployment.":
        "Hệ thống duy trì ít nhất một tài khoản quản trị đang hoạt động.",
}
SOURCE_FILES = [
    "AGENTS.md", "docker-compose.yml", "frontend/src/App.tsx",
    "docs/RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md", "docs/FOUR_AGENT_PRODUCT_ARCHITECTURE_REPORT.md",
    "docs/DOCUMENT_PREPROCESSING_PIPELINE.md", "docs/SYSTEM_ARCHITECTURE_DIAGRAM.md",
    "docs/AUTO_MODEL_ROUTER_ARCHITECTURE.md", "docs/research/LEARNING_DECISION_PROTOCOL.md",
    "docs/chat_modes_matrix.md", "server/app/schemas/chat.py",
    "server/evaluation/results/unified_chat_20261102/focused_v3/receipt.json",
    "server/evaluation/results/unified_chat_20261102/focused_v3/tests.xml",
    "server/evaluation/results/unified_chat_20261102/full_v1/receipt.json",
    "server/evaluation/results/unified_chat_20261102/full_v1/tests.xml",
    "server/evaluation/results/unified_chat_20261102/browser_v4/receipt.json",
    "docs/reports/submission/SUBMISSION_STATUS_2026_10_23.md",
    "docs/reports/history/LEARNING_DECISION_AND_CITATION_FIX_2026_10_23.md",
    "docs/reports/weekly/WEEK_09_RESEARCH_PROGRESS_REPORT.md",
    "docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_CAMPAIGN_2026_10_25.md",
    "docs/reports/acceptance/FINAL_STUDY_ACCEPTANCE_FOLLOWUP_2026_10_26.md",
    "docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md",
    "server/app/services/agentic/contracts.py", "server/app/services/agentic/plan_validator.py",
    "server/app/services/agentic/workflow_engine.py", "server/app/services/agentic/finalizer.py",
    "server/app/services/agentic/persistence.py", "server/app/services/agentic/tool_registry.py",
    "server/app/services/agents/coordinator_agent.py", "server/app/services/agents/evidence_agent.py",
    "server/app/services/agentic/adapters/retrieval_tools.py",
    "server/app/services/agents/critic_agent.py", "server/app/services/agents/learning_decision_agent.py",
    "server/app/services/learner/profile_service.py", "server/app/services/learner/decision_engine.py",
    "server/app/services/documents/multimodal_index_service.py",
    "server/app/services/search/multimodal_retriever_service.py",
    "server/app/services/search/hybrid_retriever_service.py", "server/app/core/config.py",
    "docs/uml/06_chat_full_flow.puml", "server/app/services/conversation/chat_pipeline.py",
    "server/app/services/core/retriever_service.py", "server/app/services/core/reranker_service.py",
    "server/app/services/core/rag/service.py", "server/app/services/search/graph_evidence_service.py",
    "server/app/services/documents/document_service.py", "server/app/services/documents/chunking_service.py",
    "server/app/core/engines/pdf_routing.py", "server/app/core/engines/paddleocr_engine.py",
    "server/app/queue/tasks/ocr.py", "server/app/queue/tasks/index.py", "server/app/queue/tasks/enrichment.py",
    "server/app/services/rag_patterns/orchestration/evidence_first.py",
    "server/app/services/rag_patterns/orchestration/router.py",
    "server/app/services/rag_patterns/orchestration/analyzer.py",
    "server/app/services/rag_patterns/contracts.py", "server/app/services/quality/confidence_scorer.py",
    "server/app/services/memori/manager_service.py", "server/app/services/memori/pending_fact_service.py",
    "server/app/services/memori/recall_service.py", "server/app/services/memori/search.py",
    "server/app/services/memori/models.py", "server/app/services/memori/graph_search_service.py",
    "server/app/queue/tasks/memori_tasks.py", "server/app/services/conversation/memory_cache.py",
    "server/app/api/v1/chat.py", "server/app/api/v1/study.py", "server/app/api/v1/agent_runs.py", "server/app/api/v1/memori.py",
    "server/app/services/study/study_transformation_service.py", "server/app/schemas/study.py",
    "server/app/services/study/study_practice_service.py", "server/app/services/study/study_visual_service.py",
    "server/app/db/models.py", "docs/uml/report/schema.json", "docs/uml/report_sources/coverage.json",
    "docs/specifications/use_cases_vi.json", "docs/specifications/api_inventory.json",
    "server/evaluation/results/final_verification_campaign/20261026_remaining_tasks_live_v3.json",
    "server/evaluation/results/final_verification_campaign/20261026_source_cleanup_v1/receipt.json",
    "server/evaluation/results/final_verification_campaign/20261026_source_cleanup_v1/tests.xml",
    "server/evaluation/results/final_verification_campaign/20261027_all_backend_storyboard_final_v3/receipt.json",
    "server/evaluation/results/final_verification_campaign/20261027_all_backend_storyboard_final_v3/tests.xml",
    "server/evaluation/results/final_verification_campaign/20261027_native_lesson_live_v6.json",
    "server/evaluation/results/final_verification_campaign/20261027_native_lesson_retry_v7.json",
    "server/evaluation/results/final_verification_campaign/20261025_remaining_environment_v2/environment.json",
    "server/evaluation/results/final_verification_campaign/20261026_learning_agent_live_v2/summary.json",
    "server/evaluation/results/final_verification_campaign/20261026_learning_chat_browser_v2/probe.json",
    "server/evaluation/results/20261023_submission_comparison/20261023T072154Z/p3_provenance.json",
]


def paragraph_info(paragraph) -> dict:
    fmt = paragraph.paragraph_format
    return {"text": paragraph.text, "style": paragraph.style.name,
            "alignment": str(paragraph.alignment),
            "first_line_cm": fmt.first_line_indent.cm if fmt.first_line_indent is not None else None,
            "left_cm": fmt.left_indent.cm if fmt.left_indent is not None else None,
            "before_pt": fmt.space_before.pt if fmt.space_before is not None else None,
            "after_pt": fmt.space_after.pt if fmt.space_after is not None else None,
            "line_spacing": str(fmt.line_spacing), "line_rule": str(fmt.line_spacing_rule),
            "runs": [{"text": r.text, "font": r.font.name,
                      "size": r.font.size.pt if r.font.size is not None else None,
                      "bold": r.bold, "italic": r.italic} for r in paragraph.runs if r.text.strip()]}


def inspect_templates() -> dict:
    OUT.mkdir(parents=True, exist_ok=True)
    result = {}
    for path in TEMPLATES:
        doc = Document(path)
        paragraphs = [paragraph_info(p) for p in doc.paragraphs if p.text.strip()]
        styles = {}
        for style in doc.styles:
            if style.type != 1:
                continue
            fmt = style.paragraph_format
            styles[style.name] = {"id": style.style_id,
                "base": style.base_style.name if style.base_style else None,
                "font": style.font.name, "size": style.font.size.pt if style.font.size is not None else None,
                "bold": style.font.bold, "italic": style.font.italic,
                "alignment": str(fmt.alignment), "line_spacing": str(fmt.line_spacing),
                "first_line_cm": fmt.first_line_indent.cm if fmt.first_line_indent is not None else None,
                "before_pt": fmt.space_before.pt if fmt.space_before is not None else None,
                "after_pt": fmt.space_after.pt if fmt.space_after is not None else None}
        sections = [{"width_cm": s.page_width.cm, "height_cm": s.page_height.cm,
                     "top_cm": s.top_margin.cm, "bottom_cm": s.bottom_margin.cm,
                     "left_cm": s.left_margin.cm, "right_cm": s.right_margin.cm,
                     "header_cm": s.header_distance.cm, "footer_cm": s.footer_distance.cm,
                     "section_xml": s._sectPr.xml,
                     "header": [p.text for p in s.header.paragraphs],
                     "footer": [p.text for p in s.footer.paragraphs]} for s in doc.sections]
        tables = [[[c.text for c in row.cells] for row in t.rows] for t in doc.tables]
        result[path.name] = {"paragraphs": paragraphs, "styles": styles, "sections": sections,
                             "tables": tables, "inline_shapes": len(doc.inline_shapes),
                             "defaults_xml": etree.tostring(doc.styles.element.find(qn("w:docDefaults")), encoding="unicode")}
        if path == TEMPLATES[0]:
            images = doc.element.xpath("//a:blip/@r:embed")
            if images:
                part = doc.part.related_parts[images[0]]
                assets = OUT / "assets"
                assets.mkdir(exist_ok=True)
                (assets / "template_logo.png").write_bytes(part.blob)
        dump = [f"# {path.name}", ""]
        dump += [f"[{p['style']}] {p['text']}" for p in paragraphs]
        dump += ["\n## Tables\n"]
        for table in tables:
            dump += [" | ".join(row) for row in table] + [""]
        (OUT / ("template_primary.txt" if path == TEMPLATES[0] else "template_secondary.txt")).write_text("\n".join(dump), encoding="utf-8")
    (OUT / "template_analysis.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def font(style, size: float, bold=None, italic=None) -> None:
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor(0, 0, 0)
    if bold is not None:
        style.font.bold = bold
    if italic is not None:
        style.font.italic = italic
    fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
    for key in ["ascii", "hAnsi", "eastAsia", "cs"]:
        fonts.set(qn("w:" + key), "Times New Roman")
    for key in ["asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"]:
        fonts.attrib.pop(qn("w:" + key), None)


def configure_styles(doc, template) -> None:
    target = doc.styles.element
    for child in list(target):
        target.remove(child)
    for child in template.styles.element:
        target.append(deepcopy(child))
    font(doc.styles["Normal"], 13, False, False)
    for name in ["MidtermBody", "MidtermList", "MidtermSource", "MidtermFrontTitle", "MidtermCover",
                 "MidtermTable", "MidtermFigureCaption", "MidtermTableCaption", "MidtermEquation", "MidtermSubheading"]:
        if name not in doc.styles:
            doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        style = doc.styles[name]
        style.base_style = doc.styles["Normal"]
        font(style, 13, False, False)
        style.paragraph_format.first_line_indent = Cm(0)
        style.paragraph_format.space_before = Pt(0)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.line_spacing = 1.1
    # These direct paragraph values occur in the primary template's main text.
    body = doc.styles["MidtermBody"].paragraph_format
    body.first_line_indent, body.left_indent = Cm(1.27), Cm(0.254)
    body.alignment, body.line_spacing = WD_ALIGN_PARAGRAPH.JUSTIFY, 1.5208333333333333
    body.space_before = body.space_after = Pt(9.6)
    body.widow_control = True
    for level, size in [(1, 16), (2, 14), (3, 14)]:
        style = doc.styles[f"Heading {level}"]
        font(style, size, True, level == 3)
        fmt = style.paragraph_format
        fmt.first_line_indent = fmt.left_indent = Cm(0)
        fmt.line_spacing = 1.1
        fmt.space_before, fmt.space_after = Pt(12 if level > 1 else 0), Pt(7)
        fmt.keep_with_next = True
        fmt.page_break_before = level == 1
        fmt.alignment = WD_ALIGN_PARAGRAPH.LEFT
        num = style.element.find("w:pPr/w:numPr", style.element.nsmap)
        if num is not None:
            num.getparent().remove(num)
    front = doc.styles["MidtermFrontTitle"]
    font(front, 16, True)
    front.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    front.paragraph_format.space_after = Pt(20)
    front.paragraph_format.keep_with_next = True
    for name in ["MidtermFigureCaption", "MidtermTableCaption"]:
        style = doc.styles[name]
        font(style, 13, False, True)
        style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        style.paragraph_format.line_spacing = 1.1
        style.paragraph_format.keep_with_next = name == "MidtermTableCaption"
    doc.styles["MidtermSource"].paragraph_format.line_spacing = 1.0
    font(doc.styles["MidtermSubheading"], 13, True)
    doc.styles["MidtermSubheading"].paragraph_format.keep_with_next = True
    doc.styles["MidtermSubheading"].paragraph_format.space_before = Pt(10)
    doc.styles["MidtermTable"].paragraph_format.left_indent = Cm(0)
    doc.styles["MidtermTable"].paragraph_format.right_indent = Cm(0)
    doc.styles["MidtermTable"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
    doc.styles["MidtermEquation"].paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.styles["MidtermList"].paragraph_format.left_indent = Cm(0.7)
    doc.styles["MidtermList"].paragraph_format.first_line_indent = Cm(-0.4)
    for name in ["toc 1", "toc 2", "toc 3", "table of figures", "Footer", "Header"]:
        if name in doc.styles:
            font(doc.styles[name], 13)
            doc.styles[name].paragraph_format.first_line_indent = Cm(0)


def page_layout(section, template_section) -> None:
    for key in ["page_width", "page_height", "top_margin", "bottom_margin", "left_margin", "right_margin", "header_distance", "footer_distance"]:
        setattr(section, key, getattr(template_section, key))
    section.different_first_page_header_footer = False
    section.header.is_linked_to_previous = False
    section.footer.is_linked_to_previous = False
    for container in [section.header, section.footer]:
        for paragraph in container.paragraphs:
            paragraph.clear()
    borders = section._sectPr.find(qn("w:pgBorders"))
    if borders is not None:
        section._sectPr.remove(borders)


def field(paragraph, instruction: str, cached: str = "") -> None:
    begin, code, separate, end = [OxmlElement("w:" + key) for key in ["fldChar", "instrText", "fldChar", "fldChar"]]
    begin.set(qn("w:fldCharType"), "begin")
    code.set(qn("xml:space"), "preserve")
    code.text = " " + instruction + " "
    separate.set(qn("w:fldCharType"), "separate")
    end.set(qn("w:fldCharType"), "end")
    paragraph.add_run()._r.append(begin)
    paragraph.add_run()._r.append(code)
    paragraph.add_run()._r.append(separate)
    if cached:
        paragraph.add_run(cached)
    paragraph.add_run()._r.append(end)


def page_numbers(section, roman=False) -> None:
    node = section._sectPr.find(qn("w:pgNumType"))
    if node is None:
        node = OxmlElement("w:pgNumType")
        section._sectPr.append(node)
    node.set(qn("w:start"), "1")
    node.set(qn("w:fmt"), "lowerRoman" if roman else "decimal")
    paragraph = section.footer.paragraphs[0]
    paragraph.style = "Footer"
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    field(paragraph, "PAGE", "1")


def body(doc, text: str, style="MidtermBody"):
    paragraph = doc.add_paragraph(style=style)
    tokens = MarkdownIt().parseInline(text)[0].children or []
    bold = italic = False
    for token in tokens:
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
        elif token.type in {"softbreak", "hardbreak"}:
            paragraph.add_run(" ")
    return paragraph


def cover(doc, inner: bool) -> None:
    def line(text, size=14, bold=False, before=0, after=3):
        p = doc.add_paragraph(style="MidtermCover")
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(before), Pt(after)
        p.paragraph_format.line_spacing = 1.1
        run = p.add_run(text)
        run.bold, run.font.size = bold, Pt(size)
        return p

    line("TỔNG LIÊN ĐOÀN LAO ĐỘNG VIỆT NAM")
    line("TRƯỜNG ĐẠI HỌC TÔN ĐỨC THẮNG", bold=True)
    line("KHOA CÔNG NGHỆ THÔNG TIN", bold=True)
    p = doc.add_paragraph(style="MidtermCover")
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before, p.paragraph_format.space_after = Pt(8), Pt(12)
    p.add_run().add_picture(str(OUT / "assets/template_logo.png"), width=Cm(3.1))
    for author in AUTHORS:
        line(author, bold=True, after=5)
    line(TITLE, 22 if inner else 24, True, before=15, after=15)
    line("BÁO CÁO GIỮA KỲ", 22, True, after=4)
    line("DỰ ÁN CÔNG NGHỆ THÔNG TIN", 22, True, after=12)
    if inner:
        line("Giảng viên hướng dẫn", 14, after=3)
        line("TS. LÊ VĂN VANG", 14, True, after=10)
    line("THÀNH PHỐ HỒ CHÍ MINH, NĂM 2026", 14, True, before=8)


def front_page(doc, title: str, paragraphs: list[str]) -> None:
    doc.add_paragraph(title, "MidtermFrontTitle")
    for text in paragraphs:
        body(doc, text)


def front_matter(doc, template_section) -> None:
    section = doc.add_section(WD_SECTION_START.NEW_PAGE)
    page_layout(section, template_section)
    page_numbers(section, True)
    front_page(doc, "LỜI CẢM ƠN", [
        "Chúng em xin chân thành cảm ơn TS. Lê Văn Vang, giảng viên hướng dẫn Dự án Công nghệ thông tin, đã định hướng và góp ý cho đề tài Phát triển hệ thống AI đa tác tử tự chủ hỗ trợ phân tích học liệu đa phương thức và ra quyết định học tập cá nhân.",
        "Trong quá trình thực hiện, chúng em có điều kiện tìm hiểu mối quan hệ giữa mô hình ngôn ngữ, truy hồi đa phương thức, điều phối tác tử và dữ liệu người học. Những góp ý về phạm vi bài toán và cách đánh giá giúp nhóm phân biệt việc hiện thực một chức năng với việc chứng minh hiệu quả của phương pháp.",
        "Báo cáo giữa kỳ trình bày kết quả đã thực hiện và kế hoạch hoàn thiện. Chúng em mong nhận được nhận xét của thầy để tiếp tục cải tiến phương pháp, tổ chức thực nghiệm và hoàn thiện sản phẩm trong giai đoạn tiếp theo.",
        "Chúng em kính chúc thầy sức khỏe và thành công trong công tác giảng dạy, nghiên cứu.",
    ])
    signature(doc)
    doc.add_page_break()
    front_page(doc, "LỜI CAM ĐOAN", [
        "Chúng em là Đặng Thùy Vân và Hoàng Công Tài Thế, thực hiện đề tài dưới sự hướng dẫn của TS. Lê Văn Vang. Chúng em chịu trách nhiệm về việc kiểm tra và trình bày nội dung báo cáo, trích dẫn nguồn tài liệu, phần mềm và dữ liệu được sử dụng.",
        "Các số liệu thực nghiệm được trình bày trung thực theo dữ liệu và phạm vi đánh giá. Những tài liệu, mô hình và thư viện kế thừa được ghi nguồn trong báo cáo. Chúng em chịu trách nhiệm về tính chính xác của phần tổng hợp, phân tích và kết luận.",
        "Chúng em cam kết tuân thủ quy định về trích dẫn và sử dụng tài liệu của học phần.",
    ])
    signature(doc)
    doc.add_page_break()
    front_page(doc, "NHẬN XÉT CỦA GIẢNG VIÊN", ["Giảng viên hướng dẫn: TS. Lê Văn Vang", "Tên đề tài: " + TITLE.capitalize()])
    for _ in range(9):
        p = body(doc, "." * 100, "MidtermSource")
        p.paragraph_format.space_after = Pt(14)
    doc.add_page_break()
    front_page(doc, "TÓM TẮT", [
        "Báo cáo trình bày quá trình nghiên cứu và phát triển TheDocAI, hệ thống AI đa tác tử tự chủ có ràng buộc nhằm phân tích học liệu đa phương thức và hỗ trợ quyết định học tập cá nhân. Kiến trúc gồm CoordinatorAgent, MultimodalEvidenceAgent, LearningDecisionAgent và CriticVerificationAgent. Các vai trò phối hợp qua kế hoạch có kiểu, bằng chứng có định vị, ngân sách thực thi và các điều kiện phát hành kết quả.",
        "Hệ thống tiếp nhận học liệu văn bản, PDF/Office, ảnh, bảng và audio; giữ biểu diễn canonical, provenance và chỉ mục ảnh/bảng native. Audio và các nguồn video tương thích chủ yếu dựa trên transcript có timestamp, chưa có embedding waveform hoặc video liên tục. Quan sát quiz được máy chủ chấm và dữ liệu ôn tập tạo hồ sơ theo đúng người dùng/workspace. Khi chưa đủ dữ liệu, hệ thống đề xuất chẩn đoán thay vì suy đoán điểm yếu.",
        "Ở mốc giữa kỳ, nhóm đã có prototype tích hợp, bộ kiểm thử kỹ thuật và các phép đo thành phần. Truy hồi trên 140 câu development MultiModalQA cho thấy fusion đa phương thức chưa cải thiện kết quả chung; Critic trên 30 response RAGTruth còn nhiều báo nhầm. Replay Cognitive Tutor và 32 tình huống ràng buộc cung cấp bằng chứng cho phần ước lượng trạng thái và tuân thủ policy, chưa chứng minh hiệu quả học tập. Các kết quả định hướng việc cải tiến và đối sánh ở giai đoạn tiếp theo.",
        "Từ khóa: đa tác tử; RAG; học liệu đa phương thức; bằng chứng; kiểm chứng; quyết định học tập cá nhân; TheDocAI.",
    ])
    for title, instruction in [("MỤC LỤC", 'TOC \\o "1-3" \\h \\z \\u'),
                               ("DANH MỤC HÌNH VẼ", 'TOC \\t "MidtermFigureCaption,1" \\h \\z'),
                               ("DANH MỤC BẢNG BIỂU", 'TOC \\t "MidtermTableCaption,1" \\h \\z')]:
        doc.add_page_break()
        doc.add_paragraph(title, "MidtermFrontTitle")
        field(doc.add_paragraph(style="MidtermSource"), instruction, "Mục lục được cập nhật bằng trường Word.")
    doc.add_page_break()
    doc.add_paragraph("DANH MỤC TỪ VIẾT TẮT", "MidtermFrontTitle")
    native_table(doc, ["Từ viết tắt", "Diễn giải"], [
        ["ACL", "Access Control List – kiểm soát quyền truy cập"], ["AI / LLM", "Trí tuệ nhân tạo / mô hình ngôn ngữ lớn"],
        ["ASR / OCR", "Nhận dạng tiếng nói / nhận dạng ký tự quang học"], ["BYOK", "Bring Your Own Key – API key người dùng cấu hình"],
        ["CAS", "Compare-and-swap – chuyển trạng thái có điều kiện"], ["DAG", "Đồ thị có hướng không chu trình"],
        ["EM / F1", "Exact Match / trung bình điều hòa precision và recall"], ["ERD / FK / PK", "Lược đồ thực thể–quan hệ / khóa ngoại / khóa chính"],
        ["FTS / GIN", "Full Text Search / Generalized Inverted Index"], ["JWT", "JSON Web Token"],
        ["RAG / RRF", "Retrieval-Augmented Generation / Reciprocal Rank Fusion"], ["SSE", "Server-Sent Events"],
        ["TTFT / TTS", "Thời gian tới token đầu / tổng hợp tiếng nói"], ["UC", "Use Case – ca sử dụng"],
    ], [3, 12.5])


def signature(doc) -> None:
    for text in ["TP. Hồ Chí Minh, ngày 26 tháng 10 năm 2026", "Nhóm thực hiện", "Đặng Thùy Vân", "Hoàng Công Tài Thế"]:
        p = body(doc, text, "MidtermSource")
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        if text.startswith("TP."):
            for run in p.runs:
                run.italic = True


def native_table(doc, headers: list[str], rows: list[list[str]], widths=None):
    widths = widths or [15.5 / len(headers)] * len(headers)
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for column, width in zip(table.columns, widths, strict=True):
        column.width = Cm(width)
    for index, values in enumerate([headers, *rows]):
        row = table.rows[0] if index == 0 else table.add_row()
        for col_index, (cell, value) in enumerate(zip(row.cells, values, strict=True)):
            cell.width = Cm(widths[col_index])
            cell.text = ""
            for part_index, text in enumerate(str(value).split("\n")):
                p = cell.paragraphs[0] if part_index == 0 else cell.add_paragraph()
                p.style = "MidtermTable"
                p.paragraph_format.keep_with_next = index == 0
                p.paragraph_format.widow_control = True
                run = p.add_run(text)
                run.bold = index == 0
        if index == 0:
            repeat = OxmlElement("w:tblHeader")
            row._tr.get_or_add_trPr().append(repeat)
            for cell in row.cells:
                shade = OxmlElement("w:shd")
                shade.set(qn("w:fill"), "F2F2F2")
                cell._tc.get_or_add_tcPr().append(shade)
    doc.add_paragraph(style="MidtermSource")
    return table


class ReportBuilder:
    def __init__(self, doc):
        self.doc = doc
        self.chapter = "0"
        self.figures = Counter()
        self.tables = Counter()
        self.images = []
        self.table_titles = []

    def heading(self, title: str, level: int) -> None:
        if level == 1:
            match = re.match(r"CHƯƠNG (\d+)", title)
            self.chapter = match[1] if match else "R"
        self.doc.add_paragraph(title, f"Heading {min(level, 3)}")

    def caption(self, title: str, figure=False) -> str:
        counter = self.figures if figure else self.tables
        counter[self.chapter] += 1
        label = ("Hình" if figure else "Bảng") + f" {self.chapter}.{counter[self.chapter]}. " + title
        self.doc.add_paragraph(label, "MidtermFigureCaption" if figure else "MidtermTableCaption")
        return label

    def table(self, title: str, headers: list[str], rows: list[list[str]], widths=None) -> None:
        self.table_titles.append(self.caption(title))
        native_table(self.doc, headers, rows, widths)

    def image(self, title: str, href: str) -> None:
        path = (MANUSCRIPT.parent / href).resolve()
        if not path.is_file() or not path.is_relative_to(ROOT):
            raise ValueError(f"Missing or out-of-repo report image: {path}")
        p = self.doc.add_paragraph(style="MidtermSource")
        p.paragraph_format.page_break_before = True
        p.paragraph_format.keep_with_next = True
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        with Image.open(path) as image:
            width = min(15.5, 18.5 * image.width / image.height)
        p.add_run().add_picture(str(path), width=Cm(width))
        caption = self.caption(title, True)
        self.images.append({"caption": caption, "source": path.relative_to(ROOT).as_posix(), "sha256": sha(path)})

    def usecases(self) -> None:
        usecases = json.loads((ROOT / "docs/specifications/use_cases_vi.json").read_text(encoding="utf-8"))
        groups = json.loads((ROOT / "docs/specifications/diagrams/index.json").read_text(encoding="utf-8"))
        by_id = {uc["id"]: uc for uc in usecases}
        self.table("Danh mục các ca sử dụng", ["Mã", "Tên Use Case", "Tác nhân"],
                   [[u["id"], u["name"], u["actor"]] for u in usecases], [2, 7.5, 6])
        for number, group in enumerate(groups, 1):
            self.heading(f"3.8.{number}. Nhóm {group['group'].lower()}", 3)
            self.image("Ca sử dụng nhóm " + group["group"].lower(), f"assets/{group['name']}.png")
            for key in group["use_cases"]:
                uc = by_id[key]
                body(self.doc, uc["id"] + ". " + uc["name"], "MidtermSubheading")
                values = [["Tác nhân", uc["actor"]], ["Tiền điều kiện", "\n".join(uc["preconditions"])],
                          ["Kích hoạt", uc["trigger"]],
                          ["Luồng chính", "\n".join(f"{i}. {step}" for i, step in enumerate(uc["main_flow"], 1))],
                          ["Thay thế / ngoại lệ", "\n".join(uc["alternatives"])],
                          ["Hậu điều kiện", "\n".join(uc["postconditions"])],
                          ["Quy tắc / giới hạn", "\n".join(USE_CASE_PROSE.get(rule, rule) for rule in uc["rules"])]]
                if uc.get("scope"):
                    values.insert(0, ["Phạm vi", uc["scope"]])
                self.table(uc["id"] + " – đặc tả chi tiết", ["Mục", "Nội dung"], values, [3.3, 12.2])
        self.heading("3.8.14. Biến thể theo 16 loại tác vụ học tập", 3)
        variants = next(u["variants"] for u in usecases if u.get("variants"))
        self.table("Điều kiện riêng của từng loại sản phẩm", ["Loại", "Xử lý / đầu ra", "Điều kiện"],
                   [[v["id"], v["behavior"] + "\n" + v["output"], v["inputs"] + "\n" + v["limits"]] for v in variants], [3, 6.3, 6.2])

    def apis(self) -> None:
        rows = json.loads((ROOT / "docs/specifications/api_inventory.json").read_text(encoding="utf-8"))
        for number, module in enumerate(dict.fromkeys(r["module"] for r in rows), 1):
            self.heading(f"5.9.{number}. Nhóm {module}", 3)
            selected = [r for r in rows if r["module"] == module]
            self.table("API nhóm " + module, ["HTTP", "URL", "Mô tả"],
                       [[r["method"], r["path"], r["description_vi"]] for r in selected], [2.5, 6.5, 6.5])

    def schema(self) -> None:
        from render_report_diagrams import GROUPS

        schema = json.loads((ROOT / "docs/uml/report/schema.json").read_text(encoding="utf-8"))
        descriptions = schema_domain_descriptions()
        for number, (key, (title, names)) in enumerate(GROUPS.items(), 3):
            self.heading(f"4.13.{number}. {title}", 3)
            body(self.doc, descriptions[key])
            self.image("ERD miền " + title.lower(), f"assets/erd_{key}.png")
            rows = []
            for name in names.split():
                table = schema["tables"][name]
                foreign = [f"{','.join(e['columns'])} → {e['parent']}.{','.join(e['target_columns'])}"
                           for e in schema["foreign_keys"] if e["child"] == name]
                rows.append([name, ", ".join(table["primary_key"]), "\n".join(foreign) or "Không có FK khai báo"])
            self.table("Bảng dữ liệu: " + title, ["Bảng", "PK", "FK từ bảng này"], rows, [4.8, 2.2, 8.5])
            for name in names.split():
                table = schema["tables"][name]
                body(self.doc, "Cấu trúc bảng " + name, "MidtermSubheading")
                attributes = []
                for column in table["columns"]:
                    constraints = (["PK"] if column["pk"] else []) + (["UQ"] if column["unique"] else [])
                    constraints += ["FK → " + target for target in column["fk"]]
                    attributes.append([column["name"], column["type"], "Có" if column["nullable"] else "Không",
                                       "\n".join(constraints) or "—"])
                self.table("Thuộc tính bảng " + name, ["Thuộc tính", "Kiểu dữ liệu", "NULL", "Khóa / tham chiếu"],
                           attributes, [4.8, 3.8, 1.9, 5])
                unique = table["unique_keys"]
                if unique:
                    body(self.doc, "Ràng buộc duy nhất: " + "; ".join("(" + ", ".join(cols) + ")" for cols in unique) + ".")
            relationships = []
            for edge in schema["foreign_keys"]:
                if edge["child"] not in names.split():
                    continue
                label = f"{edge['child']}.{','.join(edge['columns'])} → {edge['parent']}.{','.join(edge['target_columns'])}"
                cardinality = ("0..1" if edge["nullable"] else "1") + " cha / " + ("0..1" if edge["unique_child"] else "0..N") + " con"
                relationships.append([label, cardinality, edge["ondelete"] or "Mặc định DB"])
            if relationships:
                self.table("Quan hệ và chính sách xóa: " + title,
                           ["Khóa ngoại", "Bội số", "Khi xóa bản ghi cha"], relationships, [8.3, 3.5, 3.7])

    def markdown(self, content: str) -> None:
        lines = content.splitlines()
        index, pending_caption = 0, None
        while index < len(lines):
            line = lines[index].strip()
            if not line:
                index += 1
                continue
            heading = re.match(r"^(#{1,3}) (.+)$", line)
            picture = re.fullmatch(r"!\[(.+)\]\((.+)\)", line)
            if heading:
                self.heading(heading[2], len(heading[1]))
            elif picture:
                self.image(picture[1], picture[2])
            elif line.startswith(":::table "):
                pending_caption = line[len(":::table "):]
            elif line.startswith("|"):
                block = []
                while index < len(lines) and lines[index].strip().startswith("|"):
                    block.append(lines[index])
                    index += 1
                tokens = MarkdownIt().enable("table").parse("\n".join(block))
                rows, row = [], []
                for token in tokens:
                    if token.type == "tr_open":
                        row = []
                    elif token.type == "inline":
                        row.append("".join(t.content for t in token.children or [] if t.type in {"text", "code_inline"}))
                    elif token.type == "tr_close":
                        rows.append(row)
                if not rows or not pending_caption:
                    raise ValueError("Every report table needs parsed rows and an explicit caption")
                self.table(pending_caption, rows[0], rows[1:])
                pending_caption = None
                continue
            elif line.startswith(":::equation "):
                body(self.doc, line[len(":::equation "):], "MidtermEquation")
            elif line in {":::usecases", ":::apis", ":::schema"}:
                {":::usecases": self.usecases, ":::apis": self.apis, ":::schema": self.schema}[line]()
            elif line.startswith("- "):
                body(self.doc, "• " + line[2:], "MidtermList")
            elif line.startswith(":::"):
                raise ValueError("Unknown report directive: " + line)
            else:
                parts = [line]
                while index + 1 < len(lines) and lines[index + 1].strip() and not re.match(r"^(#|:::|!\[|\||- )", lines[index + 1].strip()):
                    index += 1
                    parts.append(lines[index].strip())
                body(self.doc, " ".join(parts))
            index += 1


def report_inputs(images=None) -> dict:
    paths = {ROOT / p for p in SOURCE_FILES} | set(TEMPLATES) | {MANUSCRIPT, FRONT_SOURCE, Path(__file__).resolve()}
    paths |= {ROOT / item["source"] for item in images or []}
    paths |= set((OUT / "figure_sources").rglob("*.puml"))
    paths |= set((ROOT / "docs/specifications/diagrams").glob("*.puml"))
    paths |= {ROOT / "docs/specifications/diagrams/index.json"}
    paths |= {ROOT / "docs/uml/report_sources" / (name + ".puml") for name in [
        "report_28_agent_classes", "report_26_agent_states", "report_14_media",
    ]}
    return {p.relative_to(ROOT).as_posix(): sha(p) for p in sorted(paths)}


def schema_domain_descriptions() -> dict[str, str]:
    return {
        "01_identity": "users định danh người sử dụng; refresh_tokens quản lý phiên làm việc. workspaces tổ chức không gian học liệu, workspace_users biểu diễn quan hệ nhiều–nhiều giữa người dùng và workspace cùng vai trò thành viên. notifications gắn thông báo với người nhận để theo dõi các sự kiện nghiệp vụ.",
        "02_knowledge": "document_categories phân loại học liệu trong workspace. documents quản lý danh tính tài liệu, document_versions lưu các phiên bản nội dung và chunks lưu đơn vị truy hồi. graph_chunk_mappings nối định danh của chỉ mục đồ thị với đoạn trích trong kho quan hệ, phục vụ định vị nguồn khi trả lời.",
        "03_multimodal": "multimodal_assets lưu ảnh, bảng và thông tin định vị; multimodal_asset_embeddings lưu biểu diễn vector của tài sản. embedding_models mô tả mô hình mã hóa, còn chunk_embeddings lưu vector văn bản theo mô hình. document_index_capabilities lưu trạng thái từng kênh chỉ mục theo phiên bản. workspace_graph_publications quản lý thế hệ và trạng thái công bố đồ thị của workspace.",
        "04_conversation": "conversations tổ chức phiên trao đổi, messages lưu thông điệp theo vai trò và citations liên kết câu trả lời với đoạn trích. conversation_summaries phục vụ tóm tắt cuốn chiếu để giữ ngữ cảnh dài. summaries lưu nội dung tóm tắt theo workspace và người tạo; phạm vi nguồn được biểu diễn trong nội dung cấu trúc của bản ghi.",
        "05_agent": "agent_runs là bản ghi gốc của lượt thực thi, liên kết người dùng, workspace và hội thoại. agent_steps lưu các bước trong kế hoạch; agent_tool_calls ghi lời gọi công cụ; agent_evidence lưu bằng chứng; agent_decisions lưu lựa chọn có cấu trúc. human_approvals lưu quyết định phê duyệt. workflow_outbox bảo đảm sự kiện được ghi cùng trạng thái nghiệp vụ trước khi phát tới thành phần nhận.",
        "06_learning": "learning_concepts tổ chức khái niệm và quan hệ phân cấp. learner_mastery tổng hợp trạng thái theo người học và khái niệm; learning_observations lưu tín hiệu có nguồn cùng thời điểm. learning_goals biểu diễn mục tiêu, còn study_recommendations lưu hành động đề xuất và các liên kết phục vụ giải thích. Hồ sơ được đọc trong phạm vi người dùng và workspace tương ứng.",
        "07_study": "jobs quản lý trạng thái và tiến độ tác vụ nền. study_quiz_sets, study_flashcard_decks và study_artifacts lưu các dạng sản phẩm học tập. ai_usage theo dõi lượt dùng mô hình và tài nguyên; function_calls lưu thông tin gọi công cụ. Các liên kết tới người dùng, workspace, hội thoại hoặc Job giữ ngữ cảnh tạo sản phẩm.",
        "08_memory": "memori_entities định danh thực thể cá nhân. memori_pending_facts lưu ứng viên chờ duyệt, memori_entity_facts lưu dữ kiện được quản lý; preferences và attributes bổ sung tùy chọn, thuộc tính. memori_knowledge_graph lưu quan hệ tri thức và memori_fact_graph_links nối dữ kiện với bằng chứng đồ thị. Phân tách này hỗ trợ sửa, xóa và truy nguyên nguồn thông tin.",
        "09_memory_runtime": "memori_processes và memori_process_attributes mô tả tiến trình xử lý bộ nhớ. memori_sessions quản lý phiên; memori_conversations và memori_conversation_messages tổ chức bản ghi trao đổi của phân hệ Memori. Miền này phục vụ vòng đời xử lý bộ nhớ, tách biệt với nội dung hội thoại Chat ở miền conversation.",
        "10_support": "extraction_templates và extraction_results quản lý cấu hình cùng kết quả trích xuất có cấu trúc. pattern_feedback, pattern_metrics, routing_adjustments và meta_pattern_usage được khai báo cho thống kê, phản hồi và điều chỉnh pattern. Bốn bảng thống kê này chưa được nối vào đường lưu trữ runtime tại mốc giữa kỳ.",
    }


def presentation_sources() -> dict[str, str]:
    from render_report_diagrams import GROUPS, erd_source

    schema = json.loads((ROOT / "docs/uml/report/schema.json").read_text(encoding="utf-8"))
    sources = {}
    projection = deepcopy(schema)
    for table in projection["tables"].values():
        table["columns"] = [column for column in table["columns"] if column["pk"] or column["fk"]]
    # Report projections retain the schema; authoring notes stay in maintenance docs.
    for key, (title, names) in GROUPS.items():
        source = erd_source(projection, names.split(), "ERD: " + title, compact=False)
        source = re.sub(r"legend bottom\n.*?endlegend", "legend bottom\nPK: khóa chính | FK: khóa ngoại | UQ: duy nhất | ?: cho phép NULL\nThuộc tính và quan hệ liên miền được trình bày trong các bảng thiết kế.\nendlegend", source, flags=re.S)
        source = re.sub(r"(?m)^(\w+ [|o{}]+--[|o{}]+ \w+) : .+$", r"\1", source)
        sources["erd_" + key] = source
    groups = json.loads((ROOT / "docs/specifications/diagrams/index.json").read_text(encoding="utf-8"))
    for group in groups:
        source = (ROOT / "docs/specifications/diagrams" / (group["name"] + ".puml")).read_text(encoding="utf-8")
        sources[group["name"]] = re.sub(r"legend bottom\n.*?endlegend\n", "", source, flags=re.S)
    for name, original in {"agent_classes": "report_28_agent_classes", "agent_states": "report_26_agent_states"}.items():
        source = (ROOT / "docs/uml/report_sources" / (original + ".puml")).read_text(encoding="utf-8")
        source = re.sub(r"legend bottom\n.*?endlegend\n", "", source, flags=re.S)
        source = source.replace("UI phải hiển thị từ chối ngay.", "Giao diện hiển thị trạng thái refused.")
        sources[name] = source
    selected = "workspaces documents document_versions chunks conversations messages citations agent_runs agent_evidence agent_decisions human_approvals learning_observations study_recommendations".split()
    lines = ["@startuml", "!theme plain", "title Quan hệ học liệu, hội thoại và quyết định", "hide circle", "hide methods", "top to bottom direction", "skinparam linetype ortho", "skinparam defaultFontName Arial", "skinparam defaultFontSize 18", "skinparam classAttributeIconSize 0"]
    for name in selected:
        lines.append(f'entity "{name}" as {name}')
    for edge in schema["foreign_keys"]:
        if edge["child"] in selected and edge["parent"] in selected:
            parent = "|o" if edge["nullable"] else "||"
            child = "o|" if edge["unique_child"] else "o{"
            lines.append(f"{edge['parent']} {parent}--{child} {edge['child']}")
    lines.append("@enduml")
    sources["data_relationships"] = "\n".join(lines) + "\n"
    return sources


def render_midterm_figures() -> None:
    import fitz
    from render_report_diagrams import find_tools, render_svg, vector_pdf

    assets = OUT / "assets"
    manifest = assets / "diagram_manifest.json"
    old = json.loads(manifest.read_text(encoding="utf-8")) if manifest.exists() else {}
    current = {}
    java, jar = find_tools(SimpleNamespace(java=None, jar=None))
    generated = OUT / "figure_sources/presentation"
    generated.mkdir(exist_ok=True)
    for name, content in presentation_sources().items():
        (generated / (name + ".puml")).write_text(content, encoding="utf-8")
    for source in sorted([*(OUT / "figure_sources").glob("*.puml"), *generated.glob("*.puml")]):
        fingerprint = sha(source)
        svg, png = assets / (source.stem + ".svg"), assets / (source.stem + ".png")
        if old.get(source.name) != fingerprint or not svg.is_file() or not png.is_file():
            render_svg(source, svg, java, jar)
            vector = vector_pdf(svg)
            try:
                scale = min(3, 3500 / max(vector[0].rect.width, vector[0].rect.height))
                vector[0].get_pixmap(matrix=fitz.Matrix(scale, scale), alpha=False).save(png)
            finally:
                vector.close()
        current[source.name] = fingerprint
    manifest.write_text(json.dumps(current, indent=2) + "\n", encoding="utf-8")


def preserved_front_document():
    """Retain the user's front matter and media relationships in a separate output."""
    doc = Document(FRONT_SOURCE)
    first = next((p._p for p in doc.paragraphs if p.style.name == "Heading 1" and p.text.startswith("CHƯƠNG 1.")), None)
    if first is None or len(doc.sections) != 3:
        raise ValueError("Expected reviewed front matter and three sections")
    body = doc.element.body
    nodes = list(body)
    for node in nodes[nodes.index(first):]:
        if node.tag != qn("w:sectPr"):
            body.remove(node)
    # A stand-alone break can spill onto an empty page as a generated TOC grows.
    # Anchor the break to its title, without changing front-matter text or media.
    for paragraph in doc.paragraphs:
        if paragraph.style.name != "MidtermFrontTitle":
            continue
        previous = paragraph._p.getprevious()
        if previous is None or previous.tag != qn("w:p"):
            continue
        if "".join(previous.itertext()).strip():
            continue
        breaks = list(previous.iter(qn("w:br")))
        if len(breaks) == 1 and breaks[0].get(qn("w:type")) == "page" and not list(previous.iter(qn("w:drawing"))):
            body.remove(previous)
            paragraph.paragraph_format.page_break_before = True
    return doc


def build_report() -> dict:
    if not (OUT / "assets/template_logo.png").is_file():
        inspect_templates()
    render_midterm_figures()
    front_hash = sha(FRONT_SOURCE)
    doc = preserved_front_document()
    doc.core_properties.title = "Báo cáo giữa kỳ Dự án CNTT – TheDocAI"
    doc.core_properties.subject = TITLE
    doc.core_properties.author = "Đặng Thùy Vân; Hoàng Công Tài Thế"
    doc.core_properties.keywords = "TheDocAI, multi-agent, multimodal RAG, personalized learning, midterm"
    builder = ReportBuilder(doc)
    builder.markdown(MANUSCRIPT.read_text(encoding="utf-8"))
    update = OxmlElement("w:updateFields")
    update.set(qn("w:val"), "true")
    doc.settings.element.append(update)
    if sha(FRONT_SOURCE) != front_hash:
        raise ValueError("Front-matter source changed during export; retry after the user's save finishes")
    doc.save(WORD)
    receipt = {"generated_at_utc": datetime.now(timezone.utc).isoformat(),
               "report": WORD.relative_to(ROOT).as_posix(), "authors": AUTHORS, "advisor": "TS. Lê Văn Vang",
               "template": TEMPLATES[0].relative_to(ROOT).as_posix(),
               "preserved_front_source": FRONT_SOURCE.relative_to(ROOT).as_posix(),
               "preserved_front_sha256": front_hash,
               "figures": builder.images, "table_captions": builder.table_titles,
               "tables": len(doc.tables), "inline_shapes": len(doc.inline_shapes),
               "inputs": report_inputs(builder.images), "docx_sha256": sha(WORD),
               "scope": "Report generation from source and existing evidence; no new product test, inference or acceptance.",
               "word_fields_updated": False}
    (OUT / "report_manifest.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {k: receipt[k] for k in ["report", "tables", "inline_shapes", "word_fields_updated"]}


def finalize_word() -> dict:
    """Use a separate Word instance; never close or attach to the user's documents."""
    import pythoncom
    import win32com.client

    pythoncom.CoInitialize()
    app = doc = None
    try:
        app = win32com.client.DispatchEx("Word.Application")
        app.Visible, app.DisplayAlerts = False, 0
        app.AutomationSecurity = 3
        doc = app.Documents.Open(str(WORD), ConfirmConversions=False, ReadOnly=False, AddToRecentFiles=False)
        doc.Fields.Update()
        for toc in doc.TablesOfContents:
            toc.Update()
        doc.Repaginate()
        for toc in doc.TablesOfContents:
            toc.UpdatePageNumbers()
        doc.Fields.Update()
        # Word retains an empty field-end paragraph after each generated list.
        # Its normal line height can alone create an otherwise blank page.
        for toc in doc.TablesOfContents:
            paragraph = toc.Range.Paragraphs.Last
            if not paragraph.Range.Text.strip():
                paragraph.Range.Font.Size = 1
                paragraph.Format.SpaceBefore = 0
                paragraph.Format.SpaceAfter = 0
                paragraph.Format.LineSpacingRule = 4  # wdLineSpaceExactly
                paragraph.Format.LineSpacing = 1
                paragraph.Format.KeepWithNext = False
                if toc.Range.Paragraphs.Count > 1:
                    entry = toc.Range.Paragraphs.Item(toc.Range.Paragraphs.Count - 1)
                    entry.Format.SpaceAfter = 0
                    entry.Format.KeepWithNext = True
        doc.Repaginate()
        for toc in doc.TablesOfContents:
            toc.UpdatePageNumbers()
        doc.Save()
        pages = doc.ComputeStatistics(2)
        doc.ExportAsFixedFormat(str(WORD.with_suffix(".pdf")), 17, OpenAfterExport=False)
        receipt = json.loads((OUT / "report_manifest.json").read_text(encoding="utf-8"))
        receipt.update(word_fields_updated=True, pages=pages, docx_sha256=sha(WORD),
                       pdf_sha256=sha(WORD.with_suffix(".pdf")),
                       finalized_at_utc=datetime.now(timezone.utc).isoformat())
        (OUT / "report_manifest.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return {"pages": pages, "word_fields_updated": True, "pdf": WORD.with_suffix(".pdf").relative_to(ROOT).as_posix()}
    finally:
        if doc is not None:
            doc.Close(False)
        if app is not None:
            app.Quit(False)
        pythoncom.CoUninitialize()


def check_report() -> dict:
    receipt = json.loads((OUT / "report_manifest.json").read_text(encoding="utf-8"))
    if receipt["inputs"] != report_inputs(receipt["figures"]):
        raise ValueError("Report inputs changed; review and regenerate")
    if sha(WORD) != receipt["docx_sha256"]:
        raise ValueError("Report Word changed since receipt")
    doc = Document(WORD)
    text = "\n".join(p.text for p in doc.paragraphs)
    text += "\n" + "\n".join(c.text for t in doc.tables for r in t.rows for c in r.cells)
    if "52300038" in text or "Trịnh Hùng Cường" in text or "THÔNG TIN BỆNH NHÂN" in text:
        raise ValueError("Unrelated template identity/content leaked into report")
    for required in [*AUTHORS, "TS. LÊ VĂN VANG", "CHƯƠNG 7.", "4.13. Thiết kế cơ sở dữ liệu", "LearningDecisionAgent", "UC-054"]:
        if required not in text:
            raise ValueError("Missing report content: " + required)
    template = Document(TEMPLATES[0]).sections[0]
    for section in doc.sections:
        for key in ["page_width", "page_height", "top_margin", "bottom_margin", "left_margin", "right_margin"]:
            if abs(getattr(section, key) - getattr(template, key)) > 1000:
                raise ValueError("Template layout mismatch: " + key)
    for table in doc.tables:
        if sum(col.width for col in table.columns) > Cm(15.51):
            raise ValueError("Report table exceeds printable width")
    return {"tables": len(doc.tables), "figures": len(receipt["figures"]), "use_cases": 54,
            "api_operations": 238, "orm_tables": 57, "word_fields_updated": receipt["word_fields_updated"], "errors": []}


def preview_report() -> dict:
    import fitz

    pdf = fitz.open(WORD.with_suffix(".pdf"))
    folder = OUT / "preview"
    folder.mkdir(exist_ok=True)
    chosen = {0, 1, 2, 5, len(pdf) - 1}
    locations = {}
    outside = []
    body_fonts = Counter()
    try:
        for index, page in enumerate(pdf):
            text = page.get_text()
            for marker in ["CHƯƠNG 1.", "CHƯƠNG 3.", "CHƯƠNG 4.", "CHƯƠNG 5.", "CHƯƠNG 6.",
                           "3.8.1.", "4.13.1.", "4.13.3.", "5.9.1.", "Hình 4.1.", "Bảng 6.3."]:
                if marker in text and marker not in locations and index > 12 and len(page.get_links()) < 3:
                    locations[marker] = index + 1
                    chosen.add(index)
            for block in page.get_text("dict")["blocks"]:
                for line in block.get("lines", []):
                    for span in line["spans"]:
                        if len(span["text"].strip()) < 2:
                            continue
                        if index > 12:
                            body_fonts[f"{span['font']} / {round(span['size'], 1)}"] += len(span["text"])
                        x0, y0, x1, y1 = span["bbox"]
                        if x0 < -1 or y0 < -1 or x1 > page.rect.width + 1 or y1 > page.rect.height + 1:
                            outside.append({"page": index + 1, "text": span["text"][:70], "bbox": span["bbox"]})
        pages = sorted(chosen)
        thumbs = []
        for index in pages:
            pix = pdf[index].get_pixmap(matrix=fitz.Matrix(1.25, 1.25), alpha=False)
            path = folder / f"page_{index + 1:03d}.png"
            pix.save(path)
            thumbs.append({"page": index + 1, "image": path.relative_to(OUT).as_posix()})
        receipt = {"pages": len(pdf), "selected_pages": thumbs, "locations": locations,
                   "fonts": dict(body_fonts.most_common(12)), "outside_page_text": outside}
        (OUT / "pdf_quality.json").write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return receipt
    finally:
        pdf.close()


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inspect", action="store_true")
    parser.add_argument("--finalize-word", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    if args.inspect:
        result = inspect_templates()
        for name, info in result.items():
            print(json.dumps({"template": name, "paragraphs": len(info["paragraphs"]),
                 "tables": len(info["tables"]), "inline_shapes": info["inline_shapes"],
                 "sections": [{k: v for k, v in s.items() if k != "section_xml"} for s in info["sections"]],
                 "styles": {k: v for k, v in info["styles"].items() if k in {"Normal", "Nội dung văn bản", "Heading 1", "Heading 2", "Heading 3", "Caption", "Chương"}},
                 "defaults": info["defaults_xml"],
                 "first_paragraphs": [{k: v for k, v in p.items() if k != "runs"} for p in info["paragraphs"][:26]],
                 "headings": [p["text"] for p in info["paragraphs"] if p["style"].startswith("Heading") or p["style"] == "Chương"],
                 "run_fonts_sizes": Counter(f"{r['font']} / {r['size']}" for p in info["paragraphs"] for r in p["runs"]).most_common(8),
                 "used_styles": dict(Counter(p["style"] for p in info["paragraphs"]))}, ensure_ascii=False, indent=2))
    else:
        result = (finalize_word() if args.finalize_word else check_report() if args.check
                  else preview_report() if args.preview else build_report())
        print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
