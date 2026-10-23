import json
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx
import pytest

from evaluation.internet_course_e2e import _actionable_steps, _save_checkpoint, _new_conversation


def test_table_case_scope_matches_its_declared_metadata_sources():
    from evaluation.internet_course_e2e import _cases

    documents = {title: title for title in [
        "01_cs229_supervised_learning.pdf", "10_scaling_strategies.docx",
        "03_iris_dataset.csv", "04_iris_metadata.json", "09_iris_dataset.xlsx",
        "02_scikit_getting_started.html", "05_scikit_getting_started.txt",
    ]}
    case = next(item for item in _cases(documents) if item["id"] == "independent_06_csv_table")
    assert set(case["document_ids"]) == {
        "03_iris_dataset.csv", "04_iris_metadata.json", "09_iris_dataset.xlsx",
    }
    assert "phép tính được kiểm chứng" in case["prompt"]
    assert "Chỉ đọc file CSV/XLSX" not in case["prompt"]


def test_image_case_does_not_force_a_landmark_absent_from_the_fixture():
    from evaluation.internet_course_e2e import _cases

    titles = [
        "01_cs229_supervised_learning.pdf", "10_scaling_strategies.docx",
        "03_iris_dataset.csv", "04_iris_metadata.json", "09_iris_dataset.xlsx",
        "02_scikit_getting_started.html", "05_scikit_getting_started.txt",
        "07_scikit_logo.png", "08_china_example.jpg",
    ]
    case = next(item for item in _cases(dict(zip(titles, titles)))
                if item["id"] == "independent_09_native_images")
    assert "không suy đoán địa danh" in case["prompt"]
    assert "Vạn Lý Trường Thành" not in case["prompt"]
    assert "china" not in case["required_term_groups"][1]
    assert set(case["document_ids"]) == {"07_scikit_logo.png", "08_china_example.jpg"}


@pytest.mark.asyncio
async def test_conversation_creation_refreshes_auth_before_sending_the_request(monkeypatch):
    headers = {"Authorization": "expired"}
    user = uuid4()

    async def refresh(actual_headers, user_id):
        assert actual_headers is headers and user_id == user
        actual_headers["Authorization"] = "fresh"

    def handler(request):
        assert request.headers["Authorization"] == "fresh"
        return httpx.Response(201, json={"id": "new-conversation"})

    refresh_call = AsyncMock(side_effect=refresh)
    monkeypatch.setattr("evaluation.internet_course_e2e._refresh_auth", refresh_call)
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        result = await _new_conversation(client, base_url="http://test", headers=headers,
                                         user_id=user, workspace_id="workspace", title="Test")
    assert result == "new-conversation"
    refresh_call.assert_awaited_once()


def test_localized_markdown_steps_keep_their_content():
    answer = """**Bước 1 — Tải dữ liệu**
- Tải các mẫu từ nguồn [1].
**Bước 2 — Chia tập**
- Tách train/test [2].
### Bước 3: Huấn luyện
Fit mô hình trên train [2].
4. Đánh giá trên test [3].
"""
    steps = _actionable_steps(answer)
    assert len(steps) == 4
    assert "Fit" in steps[2]


def test_step_heading_does_not_hide_a_missing_body():
    answer = """1. Tải dữ liệu [1].
2. Chia tập [1].
**Bước 3 — Huấn luyện**
Không đủ thông tin về bước này.
4) Đánh giá trên test [2].
"""
    assert len(_actionable_steps(answer)) == 3


def test_nested_items_and_duplicate_step_numbers_do_not_inflate_count():
    answer = """1. Tải và chuẩn bị dữ liệu.
    1. Đọc tập train.
    2. Đọc tập test.
2. Huấn luyện mô hình.
**Bước 2 — Huấn luyện lại**
Fit lại trên train.
"""
    assert len(_actionable_steps(answer)) == 2


def test_bulleted_localized_steps_are_counted_without_counting_body_bullets():
    answer = "- Bước 1: Tải Iris.\n- Bước 2: Tách train/test.\n- Bước 3: Huấn luyện.\n- Bước 4: Tính accuracy."
    assert len(_actionable_steps(answer)) == 4
    assert len(_actionable_steps("Bước 1: Fit.\n- Fit lại.\n- Score.")) == 1


def test_interrupted_evaluation_preserves_incomplete_progress(tmp_path):
    _save_checkpoint(tmp_path, stage="waiting_fresh_ingestion", workspace={"id": "test"},
                     uploaded=[{"id": "document"}], documents=[], results=[])
    first = json.loads((tmp_path / "progress.json").read_text())
    assert not first["completed"] and first["uploaded"]
    _save_checkpoint(tmp_path, stage="chat", workspace={"id": "test"}, uploaded=[],
                     documents=[{"id": "document"}], results=[{"passed": False}])
    second = json.loads((tmp_path / "progress.json").read_text())
    assert not second["completed"] and second["chat_results"] == [{"passed": False}]
    assert not (tmp_path / "progress.json.tmp").exists()
