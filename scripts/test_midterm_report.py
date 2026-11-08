"""Validate the midterm report artifact, identities, template layout and evidence boundaries."""

import json
import re
import unittest
import xml.etree.ElementTree as ET
from collections import Counter

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Cm

import build_midterm_report as report


class MidtermReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = Document(report.WORD)
        cls.paragraph_text = "\n".join(p.text for p in cls.doc.paragraphs)
        cls.cell_text = "\n".join(c.text for t in cls.doc.tables for r in t.rows for c in r.cells)
        cls.text = cls.paragraph_text + "\n" + cls.cell_text
        cls.manifest = json.loads((report.OUT / "report_manifest.json").read_text(encoding="utf-8"))

    def test_two_members_and_correct_advisor_only(self):
        for author in report.AUTHORS:
            self.assertIn(author, self.text)
        self.assertIn("TS. LÊ VĂN VANG", self.text)
        for removed in ["52300038", "Trịnh Hùng Cường", "Nguyễn Thị Hường", "BỆNH NHÂN", "PHÁT HIỆN BIỂN BÁO"]:
            self.assertNotIn(removed, self.text)
        self.assertEqual(self.doc.core_properties.author, "Đặng Thùy Vân; Hoàng Công Tài Thế")

    def test_current_chat_contract_has_no_removed_serving_modes(self):
        manuscript = report.MANUSCRIPT.read_text(encoding="utf-8")
        for obsolete in ["rag_only", "llm_only", "RAG-only", "Chính sách ba chế độ Chat",
                         "| LLM-only |", "theo Chat mode", "Storyboard v10"]:
            self.assertNotIn(obsolete, manuscript)
            self.assertNotIn(obsolete, self.text)
        self.assertIn("Chính sách nguồn và thực thi của Chat thống nhất", self.text)
        self.assertIn("policy:v12-unified-chat", self.text)
        self.assertIn("complexity-router:v3", self.text)
        for name in ["retrieval_overview", "retrieval_ranking_detail", "memori_recall_detail", "p3_plan"]:
            diagram = (report.OUT / "figure_sources" / (name + ".puml")).read_text(encoding="utf-8")
            self.assertNotIn("RAG-only", diagram)
            self.assertNotIn("LLM-only", diagram)

    def test_all_chapters_integrate_specifications_without_appendices(self):
        headings = [p.text for p in self.doc.paragraphs if p.style.name == "Heading 1"]
        self.assertEqual(len([h for h in headings if h.startswith("CHƯƠNG ")]), 7)
        self.assertFalse(any(h.startswith("PHỤ LỤC ") for h in headings))
        for title in ["3.8. Đặc tả chi tiết các ca sử dụng", "4.13. Thiết kế cơ sở dữ liệu", "5.9. Giao diện lập trình theo nhóm chức năng"]:
            self.assertIn(title, self.paragraph_text)
        for front in ["LỜI CẢM ƠN", "NHẬN XÉT CỦA GIẢNG VIÊN", "TÓM TẮT", "MỤC LỤC", "DANH MỤC HÌNH VẼ", "DANH MỤC BẢNG BIỂU", "DANH MỤC TỪ VIẾT TẮT"]:
            self.assertIn(front, self.paragraph_text)

    def test_cover_font_sizes_follow_both_primary_template_covers(self):
        titles = [p for p in self.doc.paragraphs if p.text == report.TITLE]
        self.assertEqual(len(titles), 2)
        self.assertEqual([p.runs[0].font.size.pt for p in titles], [24, 22])
        labels = [p for p in self.doc.paragraphs if p.text in {"BÁO CÁO GIỮA KỲ", "DỰ ÁN CÔNG NGHỆ THÔNG TIN"}]
        self.assertEqual(len(labels), 4)
        self.assertTrue(all(p.runs[0].font.size.pt == 22 for p in labels))

    def test_layout_matches_primary_template_in_every_section(self):
        expected = Document(report.TEMPLATES[0]).sections[0]
        for section in self.doc.sections:
            for key in ["page_width", "page_height", "left_margin", "right_margin", "top_margin", "bottom_margin", "header_distance", "footer_distance"]:
                self.assertAlmostEqual(getattr(section, key), getattr(expected, key), delta=1000)
        self.assertEqual(len(self.doc.sections), 3)

    def test_fonts_sizes_alignment_and_body_spacing(self):
        defaults = self.doc.styles.element.find("w:docDefaults/w:rPrDefault/w:rPr", self.doc.styles.element.nsmap)
        for name, size in [("Normal", 13), ("MidtermBody", 13), ("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 14)]:
            style = self.doc.styles[name]
            # Word normalizes explicit properties equal to inherited/default values.
            chain, current = [], style
            while current is not None:
                chain.append(current)
                current = current.base_style
            family = next((s.font.name for s in chain if s.font.name), None)
            if family is None:
                family = defaults.find(qn("w:rFonts")).get(qn("w:ascii"))
            points = next((s.font.size.pt for s in chain if s.font.size), None)
            if points is None:
                points = float(defaults.find(qn("w:sz")).get(qn("w:val"))) / 2
            self.assertEqual(family, "Times New Roman")
            self.assertEqual(points, size)
        fmt = self.doc.styles["MidtermBody"].paragraph_format
        self.assertEqual(int(fmt.alignment), 3)
        self.assertAlmostEqual(fmt.first_line_indent.cm, 1.27, places=2)
        self.assertAlmostEqual(fmt.line_spacing, 1.5208333333333333, places=2)

    def test_each_use_case_has_main_flow_and_exception_specification(self):
        usecases = json.loads((report.ROOT / "docs/specifications/use_cases_vi.json").read_text(encoding="utf-8"))
        headings = {p.text for p in self.doc.paragraphs if p.style.name == "MidtermSubheading"}
        for uc in usecases:
            self.assertIn(uc["id"] + ". " + uc["name"], headings)
            for key in ["main_flow", "alternatives", "postconditions", "rules"]:
                for value in uc[key]:
                    self.assertIn(report.USE_CASE_PROSE.get(value, value), self.cell_text)

    def test_all_api_method_urls_are_in_native_tables(self):
        rows = json.loads((report.ROOT / "docs/specifications/api_inventory.json").read_text(encoding="utf-8"))
        api_tables = [t for t in self.doc.tables if [c.text for c in t.rows[0].cells] == ["HTTP", "URL", "Mô tả"]]
        actual = {(r.cells[0].text, r.cells[1].text) for t in api_tables for r in t.rows[1:]}
        self.assertEqual(actual, {(r["method"], r["path"]) for r in rows})
        self.assertEqual(len(actual), 238)

    def test_database_design_keeps_every_table_and_declared_foreign_key(self):
        schema = json.loads((report.ROOT / "docs/uml/report/schema.json").read_text(encoding="utf-8"))
        tables = [t for t in self.doc.tables if [c.text for c in t.rows[0].cells] == ["Bảng", "PK", "FK từ bảng này"]]
        actual = {r.cells[0].text for t in tables for r in t.rows[1:]}
        self.assertEqual(actual, set(schema["tables"]))
        for edge in schema["foreign_keys"]:
            self.assertIn(f"{','.join(edge['columns'])} → {edge['parent']}.{','.join(edge['target_columns'])}", self.cell_text)

    def test_data_dictionary_keeps_all_columns_types_nullability_and_unique_keys(self):
        schema = json.loads((report.ROOT / "docs/uml/report/schema.json").read_text(encoding="utf-8"))
        dictionaries = [t for t in self.doc.tables if [c.text for c in t.rows[0].cells] == ["Thuộc tính", "Kiểu dữ liệu", "NULL", "Khóa / tham chiếu"]]
        self.assertEqual(len(dictionaries), 57)
        actual = {}
        for table in dictionaries:
            self.assertGreaterEqual(table.columns[1].width, Cm(3.79))
            caption = "".join(table._tbl.getprevious().xpath(".//w:t/text()"))
            name = caption.split("Thuộc tính bảng ", 1)[1]
            actual[name] = [tuple(r.cells[i].text for i in range(4)) for r in table.rows[1:]]
        self.assertEqual(set(actual), set(schema["tables"]))
        self.assertEqual(sum(len(rows) for rows in actual.values()), 655)
        for name, table in schema["tables"].items():
            expected_rows = []
            for column in table["columns"]:
                keys = (["PK"] if column["pk"] else []) + (["UQ"] if column["unique"] else [])
                keys += ["FK → " + target for target in column["fk"]]
                expected = (column["name"], column["type"], "Có" if column["nullable"] else "Không", "\n".join(keys) or "—")
                expected_rows.append(expected)
            self.assertEqual(actual[name], expected_rows)
            for key in table["unique_keys"]:
                self.assertIn("(" + ", ".join(key) + ")", self.paragraph_text)

    def test_database_design_is_current_and_preserves_relation_policies(self):
        from render_report_diagrams import load_schema

        schema = json.loads((report.ROOT / "docs/uml/report/schema.json").read_text(encoding="utf-8"))
        self.assertEqual(schema, load_schema())
        tables = [t for t in self.doc.tables if [c.text for c in t.rows[0].cells] == ["Khóa ngoại", "Bội số", "Khi xóa bản ghi cha"]]
        actual = [tuple(c.text for c in r.cells) for t in tables for r in t.rows[1:]]
        expected = []
        for edge in schema["foreign_keys"]:
            label = f"{edge['child']}.{','.join(edge['columns'])} → {edge['parent']}.{','.join(edge['target_columns'])}"
            cardinality = ("0..1" if edge["nullable"] else "1") + " cha / " + ("0..1" if edge["unique_child"] else "0..N") + " con"
            expected.append((label, cardinality, edge["ondelete"] or "Mặc định DB"))
        self.assertCountEqual(actual, expected)

    def test_diagrams_cover_all_erd_and_use_case_domains(self):
        from render_report_diagrams import GROUPS

        sources = {item["source"] for item in self.manifest["figures"]}
        for key in GROUPS:
            self.assertIn(f"docs/reports/midterm/assets/erd_{key}.png", sources)
        groups = json.loads((report.ROOT / "docs/specifications/diagrams/index.json").read_text(encoding="utf-8"))
        for group in groups:
            self.assertIn(f"docs/reports/midterm/assets/{group['name']}.png", sources)
        for name in ["agent_classes", "agent_states", "data_relationships"]:
            self.assertIn(f"docs/reports/midterm/assets/{name}.png", sources)

    def test_specs_are_in_their_respective_chapters(self):
        from docx.oxml.ns import qn

        chapter = None
        counts = {"uc": 0, "schema": 0, "api": 0}
        for element in self.doc.element.body:
            text = "".join(element.itertext())
            if element.tag == qn("w:p"):
                # itertext can repeat run text; a literal heading prefix is enough.
                match = re.match(r"CHƯƠNG (\d+)\.", text)
                if match:
                    chapter = int(match[1])
            elif element.tag == qn("w:tbl"):
                if "Luồng chính" in text and "Hậu điều kiện" in text:
                    self.assertEqual(chapter, 3)
                    counts["uc"] += 1
                elif "Khóa / tham chiếu" in text:
                    self.assertEqual(chapter, 4)
                    counts["schema"] += 1
                elif "HTTP" in text and "Mô tả" in text and "URL" in text:
                    self.assertEqual(chapter, 5)
                    counts["api"] += 1
        self.assertEqual(counts["uc"], 54)
        self.assertEqual(counts["schema"], 57)
        self.assertGreater(counts["api"], 0)

    def test_no_editorial_instructions_or_reader_directed_audit_prose(self):
        for marker in ["Snapshot ORM", "không phải xác nhận database bất kỳ", "phụ lục D", "hướng dẫn tái lập",
                       "khi soạn báo cáo", "Tái sinh riêng báo cáo", "python -B scripts/", "không ghép /api/v1 hai lần",
                       "Chi tiết phục vụ sửa chữa", "không tự đặt hạn nghiệm thu", "không được mô tả chúng"]:
            self.assertNotIn(marker.lower(), self.text.lower())
        self.assertNotIn("destructive last-admin", self.text)

    def test_acceptance_review_additions_are_in_main_chapters(self):
        for title in ["2.7.1. Năm phương pháp đối chiếu", "6.2.1. Môi trường và cấu hình đo",
                      "6.2.2. Định nghĩa chỉ số và đơn vị thống kê", "6.2.3. Đối sánh chính và kế hoạch thực nghiệm mở rộng",
                      "5.8.1. Trường hợp minh họa quyết định khi hồ sơ chưa đủ tin cậy",
                      "7.3.1. Thiết kế khảo sát loại bỏ thành phần", "7.3.2. Đánh giá độc lập và bàn giao"]:
            self.assertIn(title, self.paragraph_text)
        for value in ["DrQA, 2017", "50 MiB", "28 phần mở rộng", "655", "P95", "67,362 giây",
                      "Brier =", "Recall@k(q)", "ngoại lệ quản trị"]:
            self.assertIn(value, self.text)

    def test_original_front_is_preserved_without_modifying_source(self):
        source = report.preserved_front_document()
        start = next(i for i, p in enumerate(self.doc.paragraphs)
                     if p.style.name == "Heading 1" and p.text.startswith("CHƯƠNG 1."))
        # TOC fields legitimately change when Word updates the new body pagination.
        original_text = [(p.style.name, p.text) for p in source.paragraphs
                         if p.text.strip() and not p.style.name.lower().startswith("toc")]
        current_text = [(p.style.name, p.text) for p in self.doc.paragraphs[:start]
                        if p.text.strip() and not p.style.name.lower().startswith("toc")]
        self.assertEqual(current_text, original_text)
        self.assertEqual(report.sha(report.FRONT_SOURCE), self.manifest["preserved_front_sha256"])
        # Trimming a DOCX body leaves unused image relationships in the package.
        # Compare referenced front images, including duplicates, not old body media.
        original_ids = source.element.xpath("//a:blip/@r:embed")
        chapter = self.doc.paragraphs[start]._p
        nodes = list(self.doc.element.body)
        front_ids = [node.get(qn("r:embed")) for element in nodes[:nodes.index(chapter)]
                     for node in element.iter(qn("a:blip"))]
        self.assertEqual(len(original_ids), 6)
        self.assertEqual(len(front_ids), len(original_ids))
        original_images = Counter(report.hashlib.sha256(source.part.related_parts[rid].blob).hexdigest()
                                  for rid in original_ids)
        images = Counter(report.hashlib.sha256(self.doc.part.related_parts[rid].blob).hexdigest()
                         for rid in front_ids)
        self.assertEqual(images, original_images)

    def test_nine_patterns_explain_actual_evidence_first_behavior(self):
        headers = ["Pattern", "Vai trò", "Hành vi trong source hiện hành"]
        tables = [t for t in self.doc.tables if [c.text for c in t.rows[0].cells] == headers]
        self.assertEqual(len(tables), 1)
        names = {row.cells[0].text for row in tables[0].rows[1:]}
        self.assertEqual(names, {"adaptive_rag", "corrective_rag", "self_rag", "corag",
                                 "semantic_highlight", "speculative_rag", "code_rag", "coral", "reveal"})
        for marker in ["không tạo nhiều draft song song", "heuristic lexical", "không mặc nhiên chạy toàn bộ",
                       "processor nào của đường evidence-first", "không suy rằng mọi cờ"]:
            self.assertIn(marker, self.text)

    def test_ingestion_graph_ranking_and_memory_have_dedicated_sections(self):
        for heading in ["4.2.4. Các đường nạp học liệu và kiểm soát đầu vào",
                        "4.2.5. Phân tuyến Docling, OCR và ASR", "4.2.6. Vai trò Neo4j và công bố đồ thị học liệu",
                        "4.3.3. Hợp nhất thứ hạng bằng RRF", "4.3.4. Candidate pool, top-k và rerank",
                        "4.3.6. Điều phối chín RAG pattern theo bằng chứng",
                        "4.3.7. Phân biệt điểm nguồn, kiểm chứng và độ tin cậy",
                        "4.9.2. Từ tín hiệu hội thoại đến fact được xác nhận",
                        "4.9.3. Truy hồi và xếp hạng fact cá nhân", "4.9.5. Bộ đệm và chính sách bộ nhớ trong Chat thống nhất"]:
            self.assertIn(heading, self.paragraph_text)
        for marker in ["RRF(d) =", "candidate_k =", "rerank_score =", "S_memory =",
                       "0,009783", "FAISS IndexFlatIP", "PostgreSQL Full Text Search", "presigned",
                       "không phải một giao dịch SQL duy nhất", "PP-OCRv5", "SSRF"]:
            self.assertIn(marker, self.text)
        for marker in ["nhánh mặc định của Evidence Agent", "vector văn bản và lexical",
                       "chưa áp dụng cơ chế tự khám phá đồng thời ảnh và bảng",
                       "Đối với sinh nội dung văn bản trong Study", "một lần gọi lại qua Auto"]:
            self.assertIn(marker, self.text)

    def test_detailed_workflow_figures_and_source_inputs_are_tracked(self):
        figures = {item["source"] for item in self.manifest["figures"]}
        for name in ["retrieval_overview", "retrieval_ranking_detail", "rag_patterns_detail", "memori_lifecycle_detail", "memori_recall_detail"]:
            self.assertIn(f"docs/reports/midterm/assets/{name}.png", figures)
            self.assertIn(f"docs/reports/midterm/figure_sources/{name}.puml", self.manifest["inputs"])
        for path in ["docs/uml/06_chat_full_flow.puml", "server/app/services/memori/search.py",
                     "server/app/services/rag_patterns/orchestration/evidence_first.py",
                     "server/app/services/core/reranker_service.py",
                     "server/app/services/agentic/adapters/retrieval_tools.py",
                     "server/app/services/study/study_visual_service.py",
                     "server/app/services/study/study_practice_service.py"]:
            self.assertIn(path, self.manifest["inputs"])
        visual_source = (report.ROOT / "server/app/services/study/study_visual_service.py").read_text(encoding="utf-8")
        version = re.search(r'VISUAL_PLAN_VERSION\s*=\s*"([^"]+)"', visual_source).group(1)
        self.assertIn(version, self.cell_text)
        for marker in ["label_ids", "5.000 token", "không đồng nghĩa đã tạo đủ ảnh"]:
            self.assertIn(marker, self.paragraph_text)

    def test_ui_figures_have_explicit_real_or_synthetic_scope(self):
        ui = [item for item in self.manifest["figures"] if "evaluation/results/" in item["source"]]
        self.assertGreaterEqual(len(ui), 9)
        sources = {item["source"] for item in ui}
        for marker in ["desktop_quiz.png", "desktop_flashcards.png", "desktop_vi_light_knowledge.png",
                       "desktop_vi_light_ai-config.png", "analytics-server-grade.png"]:
            self.assertTrue(any(path.endswith(marker) for path in sources))
        self.assertIn("trạng thái chưa có tài liệu", self.paragraph_text)
        self.assertIn("chưa liên kết nguồn mô hình", self.paragraph_text)

    def test_tables_and_figures_fit_the_print_area(self):
        for table in self.doc.tables:
            self.assertLessEqual(sum(c.width for c in table.columns), Cm(15.51))
            self.assertIsNotNone(table.rows[0]._tr.find("w:trPr/w:tblHeader", table.rows[0]._tr.nsmap))
        for image in self.doc.inline_shapes:
            self.assertLessEqual(image.width, Cm(15.51))
            self.assertLessEqual(image.height, Cm(18.51))

    def test_source_images_are_present_with_stable_hashes(self):
        self.assertGreaterEqual(len(self.manifest["figures"]), 45)
        for item in self.manifest["figures"]:
            path = report.ROOT / item["source"]
            self.assertTrue(path.is_file())
            self.assertEqual(report.sha(path), item["sha256"])
            self.assertIn(item["caption"], self.paragraph_text)

    def test_no_unprocessed_markdown_or_template_placeholder(self):
        for marker in [":::usecases", ":::apis", ":::schema", ":::table", ":::equation", "![", "TODO", "<access_token>"]:
            self.assertNotIn(marker, self.text)
        self.assertNotIn("tất cả các test đều đạt", self.text.lower())
        self.assertNotIn("query trung tính vẫn có thể khám phá ảnh/bảng", self.text)
        self.assertNotIn("lesson-visual-plan:v9", self.text)

    def test_document_contains_live_word_fields_for_contents_and_pagination(self):
        xml = self.doc.element.xml
        self.assertIn('TOC \\o "1-3"', xml)
        self.assertIn("MidtermFigureCaption,1", xml)
        self.assertIn("MidtermTableCaption,1", xml)
        formats = [s._sectPr.find(qn("w:pgNumType")) for s in self.doc.sections]
        self.assertEqual(formats[1].get(qn("w:fmt")), "lowerRoman")
        self.assertIn(formats[2].get(qn("w:fmt")), {None, "decimal"})

    def test_report_does_not_turn_failure_into_pass(self):
        for value in ["11 DONE", "năm ERROR", "0/15", "35,71%", "83,33%", "65,17%", "68,89%", "0,2328", "0,2152"]:
            self.assertIn(value, self.text)
        receipt = json.loads((report.ROOT / "server/evaluation/results/final_verification_campaign/20261026_remaining_tasks_live_v3.json").read_text(encoding="utf-8"))
        self.assertEqual(receipt["results"]["compare_sources"]["status"], "DONE")
        self.assertEqual(receipt["results"]["study_plan"]["status"], "DONE")
        self.assertEqual(receipt["results"]["five_min_lesson"]["status"], "ERROR")
        root = ET.parse(report.ROOT / "server/evaluation/results/final_verification_campaign/20261026_source_cleanup_v1/tests.xml").getroot()
        suites = [root] if root.tag == "testsuite" else list(root)
        passed = sum(int(s.get("tests", 0)) - int(s.get("failures", 0)) - int(s.get("errors", 0)) - int(s.get("skipped", 0)) for s in suites)
        self.assertEqual(passed, 1735)
        current = report.ROOT / "server/evaluation/results/final_verification_campaign/20261027_all_backend_storyboard_final_v3"
        receipt = json.loads((current / "receipt.json").read_text(encoding="utf-8"))
        self.assertEqual(receipt["exit_code"], 0)
        self.assertEqual(receipt["source_before"], receipt["source_after"])
        root = ET.parse(current / "tests.xml").getroot()
        suites = [root] if root.tag == "testsuite" else list(root)
        passed = sum(int(s.get("tests", 0)) - int(s.get("failures", 0)) - int(s.get("errors", 0)) - int(s.get("skipped", 0)) for s in suites)
        skipped = sum(int(s.get("skipped", 0)) for s in suites)
        self.assertEqual((passed, skipped), (1761, 2))
        self.assertIn("1.761", self.paragraph_text)
        self.assertIn("retry có 0/15 ảnh đạt", self.cell_text)

    def test_manifest_verification(self):
        self.assertEqual(report.check_report()["errors"], [])

    def test_saved_pdf_has_no_unresolved_field_errors_or_blank_body_pages(self):
        import fitz

        path = report.WORD.with_suffix(".pdf")
        self.assertTrue(path.is_file(), "Finalize Word before running the PDF quality gate")
        with fitz.open(path) as pdf:
            text = "\n".join(p.get_text() for p in pdf)
            for marker in ["Error!", "Bookmark not defined", "Reference source not found", "Mục lục được cập nhật bằng trường Word"]:
                self.assertNotIn(marker, text)
            self.assertEqual(len(pdf), self.manifest["pages"])
            for i, page in enumerate(pdf):
                stripped = re.sub(r"\s", "", page.get_text())
                self.assertGreater(len(stripped), 3, f"Almost blank page {i + 1}")

    def test_api_method_column_does_not_wrap_short_method_names(self):
        tables = [t for t in self.doc.tables if [c.text for c in t.rows[0].cells] == ["HTTP", "URL", "Mô tả"]]
        for table in tables:
            self.assertGreaterEqual(table.columns[0].width, Cm(2.49))
        import fitz

        with fitz.open(report.WORD.with_suffix(".pdf")) as pdf:
            words = [word[4] for page in pdf for word in page.get_text("words")]
        self.assertIn("DELETE", words)
        self.assertNotIn("DELET", words)

    def test_sql_type_labels_are_not_split_in_the_pdf(self):
        import fitz

        schema = json.loads((report.ROOT / "docs/uml/report/schema.json").read_text(encoding="utf-8"))
        types = {c["type"] for table in schema["tables"].values() for c in table["columns"] if " " not in c["type"]}
        with fitz.open(report.WORD.with_suffix(".pdf")) as pdf:
            words = {word[4] for page in pdf for word in page.get_text("words")}
        self.assertFalse(types - words, f"Wrapped or missing SQL type labels: {sorted(types - words)}")


if __name__ == "__main__":
    unittest.main()
