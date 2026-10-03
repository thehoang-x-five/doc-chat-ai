from evaluation.complex_prompt_smoke import _audit


def test_audit_accepts_explicit_vietnamese_limitation_without_refusal_status():
    case = {
        "expect_agent": True,
        "expect_citations": False,
        "expect_limitation": True,
    }
    events = [
        {"type": "run_started", "data": {"run_id": "run-1"}},
        {
            "type": "completed",
            "data": {"payload": {"status": "completed"}},
        },
        {
            "type": "token",
            "data": {
                "content": (
                    "**Hạn chế cụ thể:** Không có tài liệu nào "
                    "chứa dữ liệu tài chính theo yêu cầu."
                )
            },
        },
        {"type": "saved", "data": {}},
        {"type": "done", "data": {}},
    ]

    result = _audit(case, events)

    assert result["passed"]
    assert result["checks"]["explicit_limitation"]


def test_audit_rejects_truncated_answer_even_when_transport_succeeds():
    case = {"expect_agent": True, "expect_citations": False}
    events = [
        {"type": "run_started", "data": {"run_id": "run-1"}},
        {"type": "completed", "data": {"payload": {"status": "completed"}}},
        {"type": "token", "data": {"content": "Diagnostic action started ( [1]"}},
        {"type": "saved", "data": {}},
        {"type": "done", "data": {}},
    ]

    result = _audit(case, events)

    assert not result["passed"]
    assert not result["checks"]["answer_not_truncated"]
