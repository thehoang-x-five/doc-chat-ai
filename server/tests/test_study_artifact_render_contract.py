"""Discoverable regression tests for persisted artifact renderer contracts."""

from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services.study.study_practice_service import StudyPracticeService


@pytest.mark.parametrize("ids", [None, [], ["one"], ["one", "one"]])
def test_comparison_requires_two_distinct_documents(ids):
    with pytest.raises(ValueError, match="two different"):
        StudyPracticeService.validate_comparison_sources("compare_sources", ids)
    StudyPracticeService.validate_comparison_sources("summary", ids)


def test_comparison_accepts_two_sources():
    StudyPracticeService.validate_comparison_sources("compare_sources", ["one", "two"])


@pytest.mark.parametrize('language', ['vi', 'en'])
def test_structured_comparison_preserves_source_columns_and_literal_pipes(language):
    data = {'rows': [{'criterion': f'Criterion {i}', 'values': ['A | B', 'Second source']} for i in range(3)],
            'agreement': ['Supported shared concept.'], 'differences': ['Different examples.'],
            'conclusion': ['Read the selected excerpts.']}
    text = StudyPracticeService._render_comparison_json(data, ['First | title', 'Second title'], language)
    table = StudyPracticeService._build_render_payload('compare_sources', 'Comparison', text)['comparison']
    assert len(table['rows']) == 3
    assert table['headers'][1:] == ['First | title', 'Second title']
    assert table['rows'][0]['values'] == ['A | B', 'Second source']


@pytest.mark.parametrize('defect', ['few_rows', 'missing_column', 'extra_column', 'duplicate_criterion', 'empty_synthesis', 'non_text'])
def test_structured_comparison_rejects_incomplete_contract(defect):
    data = {'rows': [{'criterion': str(i), 'values': ['A', 'B']} for i in range(3)],
            'agreement': ['A'], 'differences': ['B'], 'conclusion': ['C']}
    if defect == 'few_rows':
        data['rows'].pop()
    elif defect == 'missing_column':
        data['rows'][0]['values'].pop()
    elif defect == 'extra_column':
        data['rows'][0]['values'].append('Third')
    elif defect == 'duplicate_criterion':
        data['rows'][0]['criterion'] = data['rows'][1]['criterion']
    elif defect == 'empty_synthesis':
        data['conclusion'] = []
    else:
        data['rows'][0]['values'][0] = 12
    with pytest.raises(ValueError, match='Comparison'):
        StudyPracticeService._render_comparison_json(data, ['One', 'Two'], 'en')


@pytest.mark.asyncio
async def test_comparison_refuses_unreadable_second_source_before_generation(monkeypatch):
    from unittest.mock import AsyncMock

    service = StudyPracticeService(None)
    build = AsyncMock(return_value=("Only source one", [{"document_id": "one"}], "documents"))
    call = AsyncMock()
    monkeypatch.setattr(service, "_build_context", build)
    monkeypatch.setattr(service, "_call_llm", call)
    with pytest.raises(ValueError, match="readable content"):
        await service.generate_artifact(workspace_id=uuid4(), user_id=uuid4(),
            artifact_type="compare_sources", title="Compare", instruction="Compare sources",
            document_ids=["one", "two"])
    assert build.await_args.kwargs["query"] is None
    call.assert_not_awaited()


def test_podcast_preserves_equivalent_labels_and_multiline_turns():
    import unicodedata

    content = unicodedata.normalize("NFD", "## Phân đoạn 1\n**Giảng viên**: Xin chào.\n"
        "Đây là phần giải thích.\n**Người học**:\nTôi muốn hỏi.\n"
        "**Mục tiêu:** Không phải lời thoại.\n")
    normalized = StudyPracticeService._normalize_artifact_markdown("audio_script", content)
    turns = StudyPracticeService._build_render_payload("audio_script", "Podcast", normalized)["podcast"]["turns"]
    assert [turn["speaker"] for turn in turns] == [0, 1]
    assert turns[0]["text"] == "Xin chào. Đây là phần giải thích."
    assert turns[1]["text"] == "Tôi muốn hỏi."


def test_podcast_never_invents_speaker_turns_from_prose():
    payload = StudyPracticeService._build_render_payload("audio_script", "Podcast", "## First\nProse\n## Second\nMore prose")
    assert payload["podcast"]["turns"] == []


def test_plan_recognizes_decomposed_bold_day_headings():
    import unicodedata

    text = "\n\n".join(f"### **Ngày {day} - Học**\n**Mục tiêu**: Hiểu bài.\n**Thời lượng**: 20 phút\n"
        "**Nội dung**: Đọc nguồn.\n**Thực hành**: Làm bài.\n**Tự kiểm tra**: Nhắc lại.\n**Sản phẩm**: Ghi chú." for day in range(1, 4))
    content = StudyPracticeService._normalize_artifact_markdown("study_plan", unicodedata.normalize("NFD", text))
    days = StudyPracticeService._build_render_payload("study_plan", "Plan", content)["study_schedule"]["days"]
    assert len(days) == 3
    assert all(day["duration_minutes"] == 20 and len(day["tasks"]) == 4 for day in days)


@pytest.mark.asyncio
async def test_build_context_combines_manual_text_with_selected_documents(monkeypatch):
    service = StudyPracticeService(None)
    chunk = SimpleNamespace(
        id=uuid4(),
        content="Nội dung lấy từ tài liệu đã chọn.",
        page_start=2,
        chunk_index=3,
        importance_score=0.8,
    )
    document = SimpleNamespace(id=uuid4(), title="Giáo trình RAG")

    async def collect_source_chunks(**kwargs):
        return [(chunk, document)]

    monkeypatch.setattr(service, "_collect_source_chunks", collect_source_chunks)
    context, source_chunks, source_mode = await service._build_context(
        workspace_id=uuid4(),
        source_text="Ghi chú thủ công cần đối chiếu.",
        topic=None,
        document_ids=[document.id],
        limit=8,
    )

    assert source_mode == "mixed"
    assert "[Nội dung thủ công]" in context
    assert "[Giáo trình RAG | chunk 3]" in context
    assert source_chunks[0]["document_title"] == "Giáo trình RAG"


def test_mind_map_payload_preserves_hierarchy():
    content = """# Machine Learning

## Supervised learning
- Classification
- Regression

## Unsupervised learning
- Clustering
"""
    payload = StudyPracticeService._build_render_payload("mind_map", "Machine Learning", content)

    assert payload["kind"] == "mind_map"
    assert payload["nodes"][0]["id"] == "root"
    assert any(node["parent_id"] == "root" for node in payload["nodes"])
    assert any(node["depth"] == 2 and node["label"] == "Classification" for node in payload["nodes"])


def test_audio_payload_has_chapters_and_duration():
    content = """# Bài giảng

## Mở bài
Giới thiệu nội dung bài học.

## Nội dung chính
Giải thích khái niệm và ví dụ.
"""
    payload = StudyPracticeService._build_render_payload("audio_script", "Bài giảng", content)

    assert payload["kind"] == "audio_script"
    assert payload["estimated_seconds"] >= 15
    assert [chapter["title"] for chapter in payload["chapters"]] == [
        "Bài giảng",
        "Mở bài",
        "Nội dung chính",
    ]


def test_planning_payloads_are_structured_for_product_renderers():
    podcast = StudyPracticeService._build_render_payload(
        "audio_script",
        "Podcast RAG",
        """# Podcast học tập
## Phân đoạn 1 - RAG là gì
**Mục tiêu:** Hiểu cơ chế truy xuất.
**Giảng viên:** RAG bổ sung ngữ cảnh trước khi mô hình trả lời.
**Người học:** Vậy nguồn được chọn như thế nào?
**Giảng viên:** Hệ thống tìm và xếp hạng các đoạn liên quan.
""",
    )
    assert podcast["version"] == 8
    assert [turn["speaker"] for turn in podcast["podcast"]["turns"]] == [0, 1, 0]

    plan = StudyPracticeService._build_render_payload(
        "study_plan",
        "Kế hoạch RAG",
        """# Kế hoạch
## Ngày 1 - Kiến thức nền
**Mục tiêu:** Giải thích được embedding.
**Thời lượng:** 45 phút
**Nội dung:** Đọc phần vector hóa.
**Thực hành:** Tạo ba embedding mẫu.
**Tự kiểm tra:** Vì sao cosine similarity hữu ích?
**Sản phẩm:** Một trang ghi chú.
""",
    )
    assert plan["study_schedule"]["total_minutes"] == 45
    assert plan["study_schedule"]["days"][0]["tasks"][1]["label"] == "Thực hành"

    outline = StudyPracticeService._build_render_payload(
        "exam_outline",
        "Đề cương",
        """# Đề cương
## Chủ đề 1 - Retrieval
**Ưu tiên:** Cao
**Trọng số:** 40%
**Kiến thức cần làm chủ:** Hybrid search.
**Dạng câu hỏi:** Giải thích.
**Lỗi thường gặp:** Nhầm rerank với retrieve.
**Cách ôn:** Vẽ pipeline.
**Tự xác nhận:** Tự giải thích trong hai phút.
""",
    )
    assert outline["exam_outline"]["topics"][0]["weight_percent"] == 40

    lesson = StudyPracticeService._build_render_payload(
        "five_min_lesson",
        "Video RAG",
        """# Video bài giảng
## Slide 1 - Bài toán
**Thời lượng:** 40 giây
**Thông điệp:** LLM cần nguồn kiểm chứng.
**Nội dung hiển thị:**
- Câu trả lời có căn cứ
- Truy xuất trước sinh
**Lời giảng:** Hãy bắt đầu từ một câu hỏi không có đủ dữ kiện.
**Gợi ý hình ảnh:** Sơ đồ câu hỏi đi qua kho tài liệu.
""",
    )
    assert lesson["lesson_video"]["total_seconds"] == 40
    assert lesson["lesson_video"]["slides"][0]["bullets"] == [
        "Câu trả lời có căn cứ",
        "Truy xuất trước sinh",
    ]
    assert lesson["lesson_video"]["scenes"] == lesson["lesson_video"]["slides"]
    assert lesson["lesson_video"]["presenter"]["name"] == "Người hướng dẫn AI"


def test_study_plan_separates_source_answers_from_progress_tasks():
    plan = StudyPracticeService._build_render_payload(
        "study_plan",
        "Kế hoạch có đáp án đối chiếu",
        """# Kế hoạch
## Ngày 1 - Kiến thức nền
**Mục tiêu:** Hiểu quy trình phân tích dữ liệu.
**Thời lượng:** 45 phút
**Nội dung:**
- [ ] Học ba bước đầu tiên.
**Thực hành:**
- [ ] Vẽ lại quy trình.
**Tự kiểm tra:**
- [ ] Câu 1: Bước đầu tiên là gì?
- [ ] (Đáp án đối chiếu từ nguồn:
- C1: Business understanding.
- C2: Data understanding.
)
**Sản phẩm:**
- [ ] Một sơ đồ quy trình.
""",
    )

    tasks = plan["study_schedule"]["days"][0]["tasks"]
    progress_tasks = [task for task in tasks if task["kind"] != "reference"]
    references = [task for task in tasks if task["kind"] == "reference"]

    assert [task["text"] for task in progress_tasks if task["kind"] == "check"] == [
        "Câu 1: Bước đầu tiên là gì?"
    ]
    assert len(references) == 1
    assert references[0]["label"] == "Tự kiểm tra"
    assert references[0]["text"].splitlines() == [
        "C1: Business understanding.",
        "C2: Data understanding.",
    ]
    assert StudyPracticeService._split_checklist_items("- • [ ] • --") == []


def test_english_study_plan_preserves_days_duration_and_reference_answers():
    plan = StudyPracticeService._build_render_payload("study_plan", "Study plan", """## Day 1 - Retrieval
**Objective:** Explain retrieval.
**Duration:** 30 minutes
**Content:**
- [ ] Read the source.
**Practice:**
- [ ] Draw the workflow.
**Self-check:**
- [ ] What is retrieved?
**Reference answers from source:**
- Relevant source passages.
**Deliverable:**
- [ ] One note.

## Day 2 - Verification
**Objective:** Check grounding.
**Duration:** 45 minutes
**Content:**
- [ ] Review the evidence.
**Practice:**
- [ ] Match claims to sources.
**Self-check:**
- [ ] Is the answer supported?
**Deliverable:**
- [ ] A checked answer.
""")
    schedule = plan["study_schedule"]
    assert schedule["total_minutes"] == 75
    assert len(schedule["days"]) == 2
    first = schedule["days"][0]
    assert first["objective"] == "Explain retrieval."
    assert first["duration_minutes"] == 30
    assert [task["kind"] for task in first["tasks"]] == ["learn", "practice", "check", "reference", "deliverable"]
    assert first["tasks"][2]["text"] == "What is retrieved?"
    assert first["tasks"][3]["text"] == "Relevant source passages."
    assert first["tasks"][4]["label"] == "Deliverable"


def test_plan_normalization_preserves_facts_and_accepts_equivalent_markdown():
    content = """### Day 1 - Ridge regression
**Objective**: Read the 47-house example.
**Duration**: 30 minutes
**Content**:
- [ ] Read page 1 with feature_names.
**Practice**:
- [ ] Explain the example.
**Self-check**:
- [ ] What are the features?
**Deliverable**:
- [ ] One note.
"""
    normalized = StudyPracticeService._normalize_artifact_markdown("study_plan", content)
    assert "47-house" in normalized
    assert "page 1 with feature_names" in normalized
    assert normalized.startswith("## Day 1 - Ridge regression")
    payload = StudyPracticeService._build_render_payload("study_plan", "Plan", normalized)
    assert payload["study_schedule"]["total_minutes"] == 30
    assert len(payload["study_schedule"]["days"][0]["tasks"]) == 4
    assert "**Duration:** 30 minutes" in normalized


def test_english_plan_prompt_provides_exact_parser_shape():
    from app.services.study.study_practice_service import ARTIFACT_FORMAT_GUIDANCE_EN

    prompt = StudyPracticeService._build_system_prompt(
        artifact_type="study_plan", output_language="en",
        format_guidance=ARTIFACT_FORMAT_GUIDANCE_EN["study_plan"],
    )
    assert "PARSER-COMPATIBLE MARKDOWN SHAPE" in prompt
    assert "## Day 1 - " in prompt
    assert "**Duration:** 30 minutes" in prompt
    assert "honor the requested numeric" in prompt


def test_canvas_payload_creates_columns():
    content = """## Cần biết
- Khái niệm A
- Khái niệm B

## Thực hành
- Bài tập 1
"""
    payload = StudyPracticeService._build_render_payload("canvas_board", "Bảng học", content)

    assert len(payload["columns"]) == 2
    assert payload["columns"][0]["cards"] == ["Khái niệm A", "Khái niệm B"]


def test_mock_exam_payload_has_timing_questions_and_answer_key():
    content = """# Đề thi

Thời lượng: 60 phút. Tổng điểm: 10.

## Phần A
### Câu 1 (2 điểm)
Giải thích khái niệm RAG.

## Đáp án và hướng dẫn chấm
- Câu 1: Nêu đúng retrieval và generation.
"""
    payload = StudyPracticeService._build_render_payload("mock_exam", "Đề RAG", content)

    assert payload["exam"]["duration_minutes"] == 60
    assert payload["exam"]["total_points"] == 10
    assert payload["exam"]["questions"][0]["title"] == "Câu 1 (2 điểm)"
    assert payload["exam"]["answer_sections"]


def test_mock_exam_payload_separates_multiple_choice_and_essay_questions():
    content = """# Đề thi

Thời lượng: 45 phút. Tổng điểm: 10.

## Phần I - Trắc nghiệm

### Câu 1 [Trắc nghiệm] (1 điểm)
RAG kết hợp **hai thành phần** nào?
A. OCR và TTS B. Retrieval và Generation C. Cache và Queue D. Graph và UI

---

## Phần II - Tự luận

### Câu 2 [Tự luận] (3 điểm)
a) Giải thích vì sao retrieval giúp giảm ảo giác. b) Nêu vai trò của grounding. c) Cho một ví dụ.

## Đáp án và hướng dẫn chấm
**Câu 1:** B
*(Nguồn: Retrieval cung cấp ngữ cảnh cho bước sinh.)*

**Câu 2 – Hướng dẫn chấm (3 điểm):**

**(a) – 1,5 điểm:**

| Nội dung cần đạt | Điểm |
|---|---|
| Nêu vai trò của nguồn | 0,75 điểm |

**(b) – 1,5 điểm:**

| Nội dung cần đạt | Điểm |
|---|---|
| Nêu vai trò của grounding | 0,75 điểm |
"""
    payload = StudyPracticeService._build_render_payload("mock_exam", "Đề RAG", content)

    assert payload["version"] == 8
    multiple_choice, essay = payload["exam"]["questions"]
    assert multiple_choice["type"] == "multiple_choice"
    assert [option["key"] for option in multiple_choice["options"]] == ["A", "B", "C", "D"]
    assert multiple_choice["correct_option"] == "B"
    assert multiple_choice["explanation"] == "*(Nguồn: Retrieval cung cấp ngữ cảnh cho bước sinh.)*"
    assert "**" not in multiple_choice["prompt"]
    assert multiple_choice["section"] == "Phần I - Trắc nghiệm"
    assert essay["type"] == "essay"
    assert essay["section"] == "Phần II - Tự luận"
    assert essay["options"] == []
    assert "\na)" not in essay["prompt"]
    assert "\nb)" in essay["prompt"]
    assert "\nc)" in essay["prompt"]
    assert len(payload["exam"]["answer_sections"]) == 2
    essay_explanation = essay["explanation"]
    assert not essay_explanation.startswith("Hướng dẫn chấm")
    assert "\n\n**(b) – 1,5 điểm:**\n\n| Nội dung cần đạt | Điểm |" in essay_explanation


def test_faq_payload_separates_hint_before_answer():
    content = """### Câu 1: Vì sao RAG giảm ảo giác?
**Gợi ý:** Nghĩ về nguồn ngữ cảnh trước bước sinh.
**Đáp án:** RAG cung cấp dữ kiện truy xuất cho mô hình.
**Giải thích sâu:** Câu trả lời được neo vào nội dung nguồn.
**Ví dụ:** Truy xuất đúng đoạn giáo trình trước khi trả lời.
"""
    payload = StudyPracticeService._build_render_payload("faq", "Hỏi đáp RAG", content)

    exercise = payload["explanations"][0]
    assert exercise["question"] == "Vì sao RAG giảm ảo giác?"
    assert exercise["hint"].startswith("Nghĩ về nguồn")
    assert exercise["answer"].startswith("RAG cung cấp")
    assert exercise["example"].startswith("Truy xuất đúng")


def test_case_study_payload_separates_learning_workspace():
    content = """## Bối cảnh
Một nhóm cần chọn mô hình triển khai.

## Dữ kiện
- Ngân sách giới hạn

## Nhiệm vụ
- Đề xuất phương án

## Gợi ý theo tầng
- So sánh chi phí

## Tiêu chí đánh giá
- Lập luận dựa trên dữ kiện
"""
    payload = StudyPracticeService._build_render_payload("case_study", "Case", content)

    assert payload["case"]["context"][0]["title"] == "Bối cảnh"
    assert payload["case"]["tasks"][0]["title"] == "Nhiệm vụ"
    assert payload["case"]["rubric"][0]["items"] == ["Lập luận dựa trên dữ kiện"]


def test_comparison_payload_builds_source_matrix_and_synthesis():
    content = """# So sánh hai nguồn

## Ma trận so sánh
| Tiêu chí | Giáo trình A | Bài giảng B |
|---|---|---|
| Phạm vi | Nền tảng | Ứng dụng |
| Ví dụ | Ít | Nhiều |

## Đồng thuận
- Cùng định nghĩa RAG là retrieval kết hợp generation.

## Khác biệt hoặc mâu thuẫn
- Nguồn A thiên về lý thuyết, nguồn B thiên về thực hành.

## Kết luận học tập
- Học nguồn A trước rồi luyện bằng nguồn B.
"""
    payload = StudyPracticeService._build_render_payload("compare_sources", "So sánh", content)

    assert payload["version"] == 8
    comparison = payload["comparison"]
    assert comparison["headers"] == ["Tiêu chí", "Giáo trình A", "Bài giảng B"]
    assert comparison["rows"][0] == {"criterion": "Phạm vi", "values": ["Nền tảng", "Ứng dụng"]}
    assert [section["title"] for section in comparison["synthesis"]] == [
        "Đồng thuận",
        "Khác biệt hoặc mâu thuẫn",
        "Kết luận học tập",
    ]


def test_annotated_reading_payload_preserves_excerpt_and_margin_notes():
    content = """# Đọc có chú thích

## Đoạn 1 — Retrieval
> Retrieval tìm các đoạn nguồn liên quan trước bước sinh câu trả lời.

**Nhãn:** Khái niệm cốt lõi
**Chú thích:** Đây là bước neo câu trả lời vào dữ kiện.
**Vì sao quan trọng:** Giúp giảm nội dung không có căn cứ.
**Câu hỏi bên lề:** Chất lượng retrieval ảnh hưởng generation thế nào?
**Liên hệ:** So sánh với tìm kiếm truyền thống.
"""
    payload = StudyPracticeService._build_render_payload("annotated_reading", "Đọc RAG", content)

    assert payload["version"] == 8
    annotation = payload["annotations"][0]
    assert annotation["title"] == "Đoạn 1 — Retrieval"
    assert annotation["excerpt"].startswith("Retrieval tìm")
    assert annotation["label"] == "Khái niệm cốt lõi"
    assert annotation["question"].endswith("thế nào?")


@pytest.mark.asyncio
async def test_selected_model_error_does_not_silently_fallback(monkeypatch):
    service = StudyPracticeService(None)

    async def fail_call(*args, **kwargs):
        raise RuntimeError("quota exhausted")

    monkeypatch.setattr(service, "_call_llm", fail_call)

    with pytest.raises(RuntimeError, match="quota exhausted"):
        await service._generate_quiz_questions(
            context="Nội dung đủ dài để tạo câu hỏi kiểm tra.",
            title="Kiểm tra",
            count=3,
            instruction=None,
            model="selected-model",
            user_id="user-1",
        )


@pytest.mark.asyncio
async def test_auto_model_can_use_deterministic_quiz_fallback(monkeypatch):
    service = StudyPracticeService(None)

    async def fail_call(*args, **kwargs):
        raise RuntimeError("provider unavailable")

    monkeypatch.setattr(service, "_call_llm", fail_call)
    questions, metadata = await service._generate_quiz_questions(
        context=(
            "Machine learning dùng dữ liệu để học quy luật. "
            "Supervised learning sử dụng dữ liệu có nhãn để dự đoán kết quả. "
            "Unsupervised learning tìm cấu trúc trong dữ liệu không nhãn. "
            "Mô hình cần được đánh giá trên dữ liệu chưa từng thấy."
        ),
        title="Machine learning",
        count=3,
        instruction=None,
        model=None,
        user_id="user-1",
    )

    assert len(questions) == 3
    assert metadata["generation"] == "fallback"
