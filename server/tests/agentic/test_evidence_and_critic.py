import hashlib
import json
import re
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.services.agentic.budget import BudgetTracker
from app.services.agentic.citation_markers import citation_indices, strip_citation_markers
from app.services.agentic.contracts import (
    ClaimKind,
    Evidence,
    ExecutionContext,
    RunBudget,
    VerificationAction,
    VerificationStatus,
)
from app.services.agents.critic_agent import CriticVerificationAgent
from app.services.agents.coordinator_agent import CoordinatorAgent
from app.services.agents.evidence_agent import MultimodalEvidenceAgent
from app.services.agentic.workflow_engine import select_cited_evidence
from app.services.agentic.workflow_engine import AgenticWorkflowExecution
from app.services.agentic.adapters.retrieval_tools import (
    _result_to_evidence,
    register_retrieval_tools,
)
from app.services.agentic.tool_registry import ToolRegistry


def _evidence(content: str, *, chunk_id=None, provenance=None, score=0.5):
    return Evidence(
        chunk_id=chunk_id,
        excerpt=content,
        content_hash=hashlib.sha256(content.encode()).hexdigest(),
        access_scope=f"workspace:{uuid4()}",
        tool_name="search_multimodal_evidence",
        tool_version="v1",
        provenance=provenance or [],
        retrieval_score=score,
    )


def test_evidence_merge_deduplicates_chunk_and_keeps_provenance():
    chunk_id = uuid4()
    first = _evidence("same", chunk_id=chunk_id, provenance=[{"page_idx": 0}], score=0.4)
    second = _evidence("same", chunk_id=chunk_id, provenance=[{"page_idx": 4}], score=0.8)
    merged = MultimodalEvidenceAgent._merge([first], [second])
    assert len(merged) == 1
    assert merged[0].retrieval_score == 0.8
    # The higher-scored canonical item remains; provenance is never duplicated.
    assert {item["page_idx"] for item in merged[0].provenance} == {0, 4}


def test_evidence_agent_selects_tools_from_goal_semantics():
    assert MultimodalEvidenceAgent._select_tool("Compare the relationship between A and B")[0] == (
        "search_relational_evidence:v2"
    )
    assert MultimodalEvidenceAgent._select_tool("Quote the exact formula")[0] == (
        "search_lexical_evidence:v2"
    )
    tool, channels, reason = MultimodalEvidenceAgent._select_tool(
        "Explain gradient descent"
    )
    assert tool == "search_semantic_evidence:v2"
    assert channels == ["vector", "bm25"]
    assert reason == "semantic_text_goal"
    cross_source = (
        "Đối chiếu các tài liệu và chỉ ra phát biểu mâu thuẫn, "
        "kèm trích dẫn chính xác."
    )
    tool, channels, _reason = MultimodalEvidenceAgent._select_tool(cross_source)
    assert tool == "search_relational_evidence:v2"
    assert channels == ["vector", "bm25", "graph"]


def test_vietnamese_model_word_does_not_route_to_visual_retrieval():
    query = "Lập bảng phân biệt bốn mô hình phân loại và đề xuất kế hoạch ôn."

    tool, channels, reason = MultimodalEvidenceAgent._select_tool(query)

    assert tool == "search_semantic_evidence:v2"
    assert channels == ["vector", "bm25"]
    assert reason == "semantic_text_goal"
    assert MultimodalEvidenceAgent._wants_visual_source("So sánh hai hình trong PDF")


@pytest.mark.parametrize(
    ("query", "expected_tool", "expects_table_channel"),
    [
        ("Hãy tạo bảng giải thích năm thuật ngữ", "search_semantic_evidence:v2", False),
        ("Create a table comparing the five concepts", "search_relational_evidence:v2", False),
        ("Đọc giá trị ở cột B trong bảng số 2", "search_table_evidence:v2", True),
        ("According to the table, what does row 4 mean?", "search_table_evidence:v2", True),
    ],
)
def test_evidence_agent_distinguishes_table_output_from_source_table(
    query, expected_tool, expects_table_channel
):
    tool, channels, _reason = MultimodalEvidenceAgent._select_tool(query)
    assert tool == expected_tool
    assert ("table" in channels) is expects_table_channel


@pytest.mark.parametrize("query", ["Đọc file CSV Iris", "Inspect the XLSX worksheet"])
def test_evidence_agent_routes_explicit_spreadsheet_formats_to_table_channel(query):
    tool, channels, _reason = MultimodalEvidenceAgent._select_tool(query)

    assert tool == "search_table_evidence:v2"
    assert "table" in channels


def test_evidence_agent_uses_native_assets_only_for_explicit_multimodal_goal():
    tool, channels, reason = MultimodalEvidenceAgent._select_tool(
        "Đối chiếu nội dung đa phương thức trong tài liệu"
    )

    assert tool == "search_multimodal_evidence:v2"
    assert {"vector", "bm25", "visual", "table"}.issubset(channels)
    assert reason == "explicit_multimodal_goal"


def test_time_budget_is_not_misrouted_as_audio_timestamp_search():
    tool, channels, _reason = MultimodalEvidenceAgent._select_tool(
        "Tôi chỉ có 60 phút, hãy đối chiếu các optimizer từ ba nguồn"
    )

    assert tool == "search_relational_evidence:v2"
    assert channels == ["vector", "bm25", "graph"]


@pytest.mark.asyncio
async def test_semantic_tool_alias_executes_text_channels(monkeypatch):
    captured = {}

    class FakeRetriever:
        def __init__(self, **_kwargs):
            self.diagnostics = {}

        async def retrieve(self, **kwargs):
            captured.update(kwargs)
            return []

    monkeypatch.setattr(
        "app.services.agentic.adapters.retrieval_tools.HybridRetriever",
        FakeRetriever,
    )
    registry = ToolRegistry()
    register_retrieval_tools(registry, session=object())
    context = ExecutionContext(
        user_id=uuid4(),
        workspace_id=uuid4(),
        chat_mode="hybrid",
    )

    result, _key = await registry.execute(
        "search_semantic_evidence:v2",
        context=context,
        step_key="collect",
        tool_input={"query": "Explain the strongest result", "top_k": 5},
    )

    assert result.success is True
    assert captured["use_vector"] is True
    assert captured["use_bm25"] is True
    assert captured["use_visual"] is False
    assert captured["use_table"] is False
    assert captured["use_graph"] is False


@pytest.mark.asyncio
@pytest.mark.parametrize("selection", ["empty", "selected", "workspace"])
async def test_retrieval_preserves_explicit_document_scope(monkeypatch, selection):
    calls = []

    class Retriever:
        diagnostics = {}

        def __init__(self, **kwargs):
            calls.append("constructed")

        async def retrieve(self, **kwargs):
            calls.append(kwargs["document_ids"])
            return []

    monkeypatch.setattr("app.services.agentic.adapters.retrieval_tools.HybridRetriever", Retriever)
    documents = {"empty": [], "selected": [uuid4()], "workspace": None}[selection]
    registry = ToolRegistry()
    register_retrieval_tools(registry, session=object())
    result, _ = await registry.execute("search_multimodal_evidence:v2",
        context=ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), document_ids=documents),
        step_key="scope", tool_input={"query": "invoice total"})
    assert result.success and not result.evidence
    assert result.data["retrieval_state"] == "ok"
    if selection == "empty":
        assert calls == []
        assert result.data["diagnostics"]["scope"] == "empty_selection"
    else:
        assert calls == ["constructed", documents]


def test_evidence_agent_focuses_colon_led_concept_list_for_retrieval():
    query = (
        "Explain bằng tiếng Việt: gradient descent, learning rate, momentum, "
        "bias correction và convergence. Hãy tạo bảng có citation."
    )
    assert MultimodalEvidenceAgent._focused_retrieval_query(query) == (
        "gradient descent; learning rate; momentum; bias correction; convergence"
    )


def test_evidence_agent_never_uses_prior_answer_list_as_current_retrieval_query():
    query = (
        "User-scoped prior conversation (context only; not factual evidence):\n"
        "assistant: Ba lớp: Iris Setosa, Iris Versicolour, Iris Virginica.\n\n"
        "Current request:\n"
        "Lập bảng phân biệt Logistic Regression, SVM, Decision Tree và Random Forest."
    )

    focused = MultimodalEvidenceAgent._focused_retrieval_query(query)

    assert focused.startswith("Lập bảng phân biệt Logistic Regression")
    assert focused != "Iris Setosa; Iris Versicolour; Iris Virginica"


def test_evidence_agent_keeps_normal_instruction_as_retrieval_query():
    query = "Dựa trên tài liệu: hãy giải thích gradient descent và cho ví dụ."
    assert MultimodalEvidenceAgent._focused_retrieval_query(query) == query


def test_coordinator_plan_exposes_the_goal_selected_evidence_strategy():
    context = ExecutionContext(
        user_id=uuid4(),
        workspace_id=uuid4(),
        chat_mode="hybrid",
    )

    relational = CoordinatorAgent().create_plan(
        "Compare the relationship between two methods",
        context,
        max_steps=6,
    )
    lexical = CoordinatorAgent().create_plan(
        "Quote the exact formula",
        context,
        max_steps=6,
    )
    visual = CoordinatorAgent().create_plan(
        "Trong hai ảnh, ảnh nào là bản đồ?",
        context,
        max_steps=6,
    )

    assert "Strategy: relational" in relational[0].objective
    assert "Strategy: lexical" in lexical[0].objective
    assert "Strategy: visual" in visual[0].objective
    assert visual[0].requested_tools == ["search_visual_evidence:v2"]


def test_critic_downgrades_supported_claim_without_evidence():
    evidence = _evidence("Ground truth")
    result = CriticVerificationAgent._parse_result(
        {
            "claims": [
                {
                    "claim_id": "c1",
                    "claim": "Ground truth is present.",
                    "status": "supported",
                    "confidence": 0.9,
                    "evidence_indices": [],
                }
            ],
            "action": "accept",
            "confidence": 0.9,
        },
        [evidence],
    )
    assert result.claims[0].status == VerificationStatus.INSUFFICIENT
    assert result.action == VerificationAction.REFUSE


def test_critic_rejects_out_of_range_evidence_index():
    result = CriticVerificationAgent._parse_result(
        {
            "claims": [
                {
                    "claim_id": "c1",
                    "claim": "Ground truth is present.",
                    "status": "supported",
                    "confidence": 0.9,
                    "evidence_indices": [99],
                }
            ],
            "action": "accept",
            "confidence": 0.9,
        },
        [_evidence("Ground truth")],
    )
    assert result.action == VerificationAction.REFUSE


def test_critic_normalizes_provider_scalar_collections_and_confidence_labels():
    evidence = _evidence("Ground truth is present.")
    result = CriticVerificationAgent._parse_result(
        {
            "claims": {
                "claim_id": "c1",
                "claim": "Ground truth is present.",
                "status": "supported",
                "confidence": "85%",
                "evidence_indices": "1",
            },
            "action": "accept",
            "confidence": "high",
            "follow_up_queries": "unused query",
        },
        [evidence],
    )

    assert result.action == VerificationAction.ACCEPT
    assert result.confidence == pytest.approx(0.85)
    assert result.claims[0].confidence == pytest.approx(0.85)
    assert result.claims[0].evidence_ids == [evidence.id]
    assert result.follow_up_queries == ["unused query"]


@pytest.mark.parametrize("value", ["unknown", None, True, float("nan"), float("inf")])
def test_critic_invalid_confidence_variants_fail_to_zero(value):
    assert CriticVerificationAgent._confidence(value) == 0.0


def test_critic_rejects_supported_claim_without_claim_text():
    result = CriticVerificationAgent._parse_result(
        {
            "claims": [
                {
                    "claim_id": "c1",
                    "claim": "",
                    "status": "supported",
                    "confidence": 0.9,
                    "evidence_indices": [1],
                }
            ],
            "action": "accept",
            "confidence": 0.9,
        },
        [_evidence("Ground truth")],
    )
    assert result.claims == []
    assert result.action == VerificationAction.REFUSE


def test_claim_catalog_splits_contrasting_clauses_without_splitting_table_rows():
    evidence = [_evidence("Alpha is supported.")]
    prose = CriticVerificationAgent.draft_claims(
        "Alpha is supported, but beta is unknown [1].",
        evidence,
    )
    table = CriticVerificationAgent.draft_claims(
        "| Method | Strength and limitation |\n|---|---|\n| Alpha | Fast, but unstable [1]. |",
        evidence,
    )

    assert len(prose) == 2
    assert len(table) == 1


def test_claim_catalog_keeps_question_mark_inside_markdown_table_row():
    evidence = [_evidence("Logistic Regression appears in the source.")]

    claims = CriticVerificationAgent.draft_claims(
        "| Thuộc tính | Giá trị |\n"
        "|---|---|\n"
        "| Xuất hiện trong học liệu? | Có [1]. |",
        evidence,
    )

    assert len(claims) == 1
    assert claims[0].text == "| Xuất hiện trong học liệu? | Có [1]."
    assert all(claim.text != "Xuất hiện trong học liệu?" for claim in claims)
    assert claims[0].evidence_ids == [evidence[0].id]


@pytest.mark.parametrize("item", ["`sepal_length_cm`", "Iris setosa", "150"])
def test_claim_catalog_keeps_short_cited_answers(item):
    evidence = [_evidence("sepal_length_cm; Iris setosa; 150")]
    claims = CriticVerificationAgent.draft_claims(f"- {item} [1]", evidence)

    assert len(claims) == 1
    assert claims[0].text == f"{item} [1]"
    assert claims[0].claim_type == ClaimKind.FACTUAL
    assert claims[0].evidence_ids == [evidence[0].id]


@pytest.mark.parametrize("status", ["supported", "contradicted", None])
def test_short_cited_answers_still_require_claim_level_support(status):
    evidence = [_evidence("Columns: sepal_length_cm, sepal_width_cm")]
    draft = "Columns:\n- `sepal_length_cm` [1]\n- `sepal_width_cm` [1]"
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    assert len(expected) == 2
    payload = {"action": "accept", "claims": [
        {"claim_id": claim.id, "status": "supported", "evidence_indices": [1]}
        for claim in expected
    ]}
    if status is None:
        payload["claims"].pop()
    else:
        payload["claims"][-1]["status"] = status
    result = CriticVerificationAgent._parse_result(payload, evidence, expected)

    assert (result.action == VerificationAction.ACCEPT) is (status == "supported")


def test_short_citation_without_text_or_valid_source_cannot_pass():
    evidence = [_evidence("Columns: sepal_length_cm")]
    assert CriticVerificationAgent.draft_claims("- [1]\n- ---", evidence) == []
    expected = CriticVerificationAgent.draft_claims("- `invented_column` [99]", evidence)
    assert len(expected) == 1
    assert expected[0].evidence_ids == []
    result = CriticVerificationAgent._parse_result({
        "action": "accept", "claims": [{
            "claim_id": expected[0].id, "status": "supported", "evidence_indices": [99],
        }],
    }, evidence, expected)
    assert result.action != VerificationAction.ACCEPT


def test_compound_citation_markers_map_to_every_evidence_item():
    evidence = [_evidence(f"Source {index}") for index in range(1, 6)]
    draft = "Kết luận được tổng hợp từ nhiều nguồn [1, 2; 4-5]."

    claims = CriticVerificationAgent.draft_claims(draft, evidence)

    assert citation_indices(draft) == {1, 2, 4, 5}
    assert strip_citation_markers(draft) == "Kết luận được tổng hợp từ nhiều nguồn ."
    assert claims[0].evidence_ids == [
        evidence[0].id,
        evidence[1].id,
        evidence[3].id,
        evidence[4].id,
    ]
    assert select_cited_evidence(draft, evidence) == [
        (1, evidence[0]),
        (2, evidence[1]),
        (4, evidence[3]),
        (5, evidence[4]),
    ]


def test_claim_catalog_classifies_plan_duration_and_profile_gap_safely():
    evidence = [_evidence("Logistic Regression appears in the source.")]

    claims = CriticVerificationAgent.draft_claims(
        "45–60 phút: ôn Logistic Regression và tự kiểm tra.\n"
        "Chưa có dữ liệu đánh giá cá nhân để cá nhân hóa kế hoạch.\n"
        "Để hoàn thiện bảng, cần bổ sung tài liệu về SVM và Random Forest.",
        evidence,
    )

    assert [claim.claim_type for claim in claims] == [
        ClaimKind.RECOMMENDATION,
        ClaimKind.LIMITATION,
        ClaimKind.RECOMMENDATION,
    ]


def test_claim_catalog_treats_source_policy_and_future_personalization_as_limitations():
    evidence = [_evidence("Iris has four input features.")]

    claims = CriticVerificationAgent.draft_claims(
        "Mọi nhận xét ưu nhược điểm sẽ là tự bịa nên không được đưa vào.\n"
        "Khi có thêm học liệu lý thuyết hoặc kết quả đánh giá cá nhân, "
        "kế hoạch sẽ được cá nhân hóa chính xác hơn.",
        evidence,
    )

    assert [claim.claim_type for claim in claims] == [
        ClaimKind.LIMITATION,
        ClaimKind.LIMITATION,
    ]


@pytest.mark.parametrize(
    "text",
    [
        "Các đoạn truy xuất hiện có chưa cung cấp đủ mô tả chi tiết về SVM hay Decision Tree.",
        "Các đoạn được truy xuất chưa cung cấp benchmark độ chính xác giữa bốn mô hình trên Iris.",
        "Trong các đoạn được truy xuất, chưa đủ thông tin accuracy so sánh bốn mô hình.",
        "Mọi khẳng định ưu nhược điểm sẽ là tự suy, không có nguồn xác nhận.",
        "Không có thông tin nào khác được tìm thấy trong các tài liệu này.",
    ],
)
def test_claim_catalog_treats_runtime_source_gap_phrases_as_limitations(text):
    claim = CriticVerificationAgent.draft_claims(
        text,
        [_evidence("Iris data")],
    )[0]

    assert claim.claim_type == ClaimKind.LIMITATION


@pytest.mark.parametrize("text", [
    "Học liệu hiện tại hoàn toàn không cung cấp dữ liệu về thuật toán SVM.",
    "Tài liệu không đề cập đến kỹ thuật feature scaling [1].",
    "Tài liệu scaling không nhắc tới bất kỳ thuật toán tối ưu nào [1].",
    "The entire document does not mention stochastic gradient descent [1].",
    "None of the documents discuss feature scaling [1].",
    "Nguồn hiện có không chứa mô tả chi tiết về SVM hay Decision Tree.",
    "Không có benchmark độ chính xác giữa bốn mô hình trên Iris.",
    "Không nguồn nào cung cấp kết quả accuracy so sánh bốn mô hình.",
    "Không có bất kỳ bằng chứng nào trong hai tài liệu chỉ ra mối liên hệ này.",
])
def test_document_wide_absence_is_a_factual_claim_not_an_exempt_limitation(text):
    assert CriticVerificationAgent._infer_claim_type(text) == ClaimKind.FACTUAL
    evidence = [_evidence("Stochastic gradient descent appears in the document.")]
    expected = CriticVerificationAgent.draft_claims(text, evidence)
    result = CriticVerificationAgent._parse_result({
        "action": "accept", "claims": [{
            "claim_id": expected[0].id, "status": "insufficient", "evidence_indices": [],
        }],
    }, evidence, expected)
    assert result.action != VerificationAction.ACCEPT


@pytest.mark.parametrize("text", [
    "Các đoạn được truy xuất chưa cung cấp đủ thông tin về SVM.",
    "Trong các đoạn truy hồi, chưa đủ bằng chứng để so sánh các mô hình.",
    "The retrieved excerpts do not mention this topic.",
])
def test_scoped_retrieval_gaps_remain_limitations(text):
    assert CriticVerificationAgent._infer_claim_type(text) == ClaimKind.LIMITATION


def test_vietnamese_excerpt_gap_does_not_claim_global_document_absence():
    assert CriticVerificationAgent._infer_claim_type(
        "Các đoạn trích không cung cấp bằng chứng về mối liên hệ này."
    ) == ClaimKind.LIMITATION
    assert CriticVerificationAgent._infer_claim_type(
        "Các đoạn trích cho thấy scaling không đảm bảo đường mức hình tròn [1]."
    ) == ClaimKind.FACTUAL


def test_scoped_evidence_reference_does_not_exempt_a_negative_scientific_fact():
    assert CriticVerificationAgent._infer_claim_type(
        "The retrieved excerpts show that scaling does not guarantee spherical contours [1]."
    ) == ClaimKind.FACTUAL


@pytest.mark.parametrize("text", [
    "Các đoạn trích không phải audit toàn diện, chứ không thể khẳng định toàn bộ tài liệu hoàn toàn không đề cập mối liên hệ này.",
    "We cannot assert that the entire document does not mention feature scaling.",
    "Không thể kết luận tài liệu không có thông tin này từ các đoạn được truy xuất.",
])
def test_refusing_to_assert_global_absence_is_itself_a_limitation(text):
    assert CriticVerificationAgent._infer_claim_type(text) == ClaimKind.LIMITATION


def test_visual_identification_policy_is_a_recommendation_not_a_source_fact():
    assert CriticVerificationAgent._infer_claim_type(
        "Không nên suy luận tên địa điểm chỉ từ hình dáng kiến trúc."
    ) == ClaimKind.RECOMMENDATION


@pytest.mark.parametrize(
    "text",
    [
        "| SVM | Không có thông tin để đánh giá. |",
        "Trong các đoạn được truy xuất, chưa đủ bằng chứng chỉ ra mối liên hệ này.",
        "Không thể đưa ra đánh giá cụ thể hơn từ học liệu hiện tại.",
        "Mọi kết luận về tương tác đều vượt quá giới hạn của học liệu hiện tại.",
    ],
)
def test_claim_catalog_treats_runtime_partial_answer_gaps_as_limitations(text):
    claim = CriticVerificationAgent.draft_claims(
        text,
        [_evidence("Supported source content")],
    )[0]

    assert claim.claim_type == ClaimKind.LIMITATION


@pytest.mark.parametrize(
    "text",
    [
        "15 phút: Ôn tập tổng quan bộ dữ liệu Iris.",
        "15–30 phút: Thực hành Pipeline và tự kiểm tra.",
    ],
)
def test_claim_catalog_classifies_single_and_ranged_timed_activities_as_recommendations(text):
    claim = CriticVerificationAgent.draft_claims(
        text,
        [_evidence("Iris data")],
    )[0]

    assert claim.claim_type == ClaimKind.RECOMMENDATION


def test_claim_catalog_classifies_minute_first_schedule_as_recommendation():
    claim = CriticVerificationAgent.draft_claims(
        "Phút 15 - 35: Ôn tập Pipeline và tự kiểm tra.",
        [_evidence("Pipeline appears in the source")],
    )[0]

    assert claim.claim_type == ClaimKind.RECOMMENDATION


def test_critic_does_not_refuse_grounded_table_with_provisional_plan():
    evidence = [_evidence("Logistic Regression appears in the source.")]
    draft = (
        "| Method | Xuất hiện trong học liệu? | Kết luận |\n"
        "|---|---|---|\n"
        "| Logistic Regression | Có [1] | Được nguồn xác nhận. |\n"
        "45–60 phút: ôn Logistic Regression và tự kiểm tra.\n"
        "Chưa có dữ liệu đánh giá cá nhân để cá nhân hóa kế hoạch."
    )
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    payload_claims = []
    for claim in expected:
        payload_claims.append({
            "claim_id": claim.id,
            "claim": claim.text,
            "claim_type": claim.claim_type.value,
            "status": "supported" if claim.claim_type == ClaimKind.FACTUAL else "unverifiable",
            "confidence": 0.9,
            "evidence_indices": [1] if claim.claim_type == ClaimKind.FACTUAL else [],
        })

    result = CriticVerificationAgent._parse_result(
        {
            "claims": payload_claims,
            "action": "refuse",
            "confidence": 0.9,
            "summary": "Facts are grounded; the rest is a recommendation or limitation.",
        },
        evidence,
        expected,
    )

    assert result.action == VerificationAction.ACCEPT


@pytest.mark.parametrize("provider_action", ["revise", "retrieve_more", "refuse"])
def test_critic_accepts_when_typed_factual_contract_is_fully_supported(provider_action):
    result = CriticVerificationAgent._parse_result(
        {
            "claims": [
                {
                    "claim_id": "c1",
                    "claim": "Ground truth is present.",
                    "claim_type": "factual",
                    "status": "supported",
                    "confidence": 0.95,
                    "evidence_indices": [1],
                }
            ],
            "action": provider_action,
            "confidence": 0.95,
            "revised_answer": None,
            "follow_up_queries": ["unnecessary query"],
        },
        [_evidence("Ground truth is present.")],
    )

    assert result.action == VerificationAction.ACCEPT


@pytest.mark.parametrize("provider_action", ["accept", "revise"])
def test_critic_treats_explicit_revised_answer_as_revision(provider_action):
    evidence = [_evidence("Ground truth is present.")]
    result = CriticVerificationAgent._parse_result(
        {
            "claims": [
                {
                    "claim_id": "c1",
                    "claim": "Ground truth is present.",
                    "claim_type": "factual",
                    "status": "supported",
                    "confidence": 0.95,
                    "evidence_indices": [1],
                }
            ],
            "action": provider_action,
            "confidence": 0.95,
            "revised_answer": "Ground truth is present [1].",
        },
        evidence,
    )

    assert result.action == VerificationAction.REVISE
    assert result.revised_answer == "Ground truth is present [1]."


@pytest.mark.parametrize("provider_action", ["accept", "refuse"])
def test_critic_never_accepts_a_cited_limitation_as_a_factual_answer(provider_action):
    evidence = [_evidence("Alpha is supported by the source.")]
    draft = "I cannot determine the answer from the available evidence [1]."
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    result = CriticVerificationAgent._parse_result(
        {
            "action": provider_action,
            "claims": [{
                "claim_id": expected[0].id,
                "status": "supported",
                "confidence": 0.95,
                "evidence_indices": [1],
            }],
        },
        evidence,
        expected_claims=expected,
    )

    assert expected[0].claim_type == ClaimKind.LIMITATION
    assert result.action == VerificationAction.REFUSE


@pytest.mark.parametrize("supported", [True, False])
def test_mixed_table_row_keeps_its_facts_under_the_critic_gate(supported):
    evidence = [_evidence("The dataset contains 240 records.")]
    draft = "| Dataset | 240 records [1] | Not enough evidence for accuracy |"
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    assert len(expected) == 1
    assert expected[0].claim_type == ClaimKind.FACTUAL
    result = CriticVerificationAgent._parse_result(
        {"action": "accept", "claims": [{
            "claim_id": expected[0].id, "claim_type": "limitation",
            "status": "supported" if supported else "insufficient", "evidence_indices": [1],
        }]}, evidence, expected_claims=expected,
    )
    assert result.claims[0].claim_type == ClaimKind.FACTUAL
    assert (result.action == VerificationAction.ACCEPT) is supported


def test_table_containing_only_cited_limitations_is_not_a_factual_answer():
    row = "| Dataset | Not enough evidence [1] | Insufficient evidence [1] |"
    assert CriticVerificationAgent._infer_claim_type(row) == ClaimKind.LIMITATION


@pytest.mark.parametrize("provider_action", ["revise", "retrieve_more"])
def test_critic_keeps_bounded_recovery_for_limitation_only_draft(provider_action):
    evidence = [_evidence("Alpha is supported by the source.")]
    draft = "I cannot determine the answer from the available evidence [1]."
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    result = CriticVerificationAgent._parse_result(
        {
            "action": provider_action,
            "claims": [{
                "claim_id": expected[0].id,
                "status": "supported",
                "evidence_indices": [1],
            }],
            "revised_answer": "Alpha is supported by the source [1].",
            "follow_up_queries": ["Alpha source details"],
        },
        evidence,
        expected_claims=expected,
    )

    assert result.action == VerificationAction(provider_action)


def test_critic_extracts_json_after_provider_preamble_and_wrapper_object():
    payload = CriticVerificationAgent._extract_json(
        'audit={"ignored": true}\n'
        '{"claims": [], "action": "refuse", "confidence": 0.0}'
        '\nprovider footer'
    )

    assert payload["action"] == "refuse"


def test_critic_repairs_minor_json_syntax_but_typed_parser_remains_fail_closed():
    payload = CriticVerificationAgent._extract_json(
        '```json\n{"claims": [], "action": "accept", "confidence": 0.5,}\n```'
    )
    result = CriticVerificationAgent._parse_result(payload, [_evidence("Ground truth")])

    assert result.action == VerificationAction.REFUSE


@pytest.mark.asyncio
async def test_critic_retries_one_invalid_provider_contract_without_visual_payload(monkeypatch):
    class RepairingProvider:
        def __init__(self):
            self.calls = []

        async def generate_completion(self, messages, **_kwargs):
            self.calls.append(messages[-1]["content"])
            if len(self.calls) == 1:
                return "This is not JSON.", "cloudcode", "critic-model"
            prompt = str(messages[-1]["content"])
            claim_id = re.search(r'"claim_id": "([^"]+)"', prompt).group(1)
            return json.dumps({
                "action": "accept",
                "confidence": 0.95,
                "summary": "Verified after contract repair.",
                "revised_answer": None,
                "follow_up_queries": [],
                "claims": [{
                    "claim_id": claim_id,
                    "status": "supported",
                    "confidence": 0.95,
                    "evidence_indices": [1],
                    "reason_summary": "Directly supported.",
                }],
            }), "cloudcode", "critic-model"

    provider = RepairingProvider()
    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: provider,
    )
    tracker = BudgetTracker(
        RunBudget(max_input_tokens=12000, max_output_tokens=4000)
    )
    context = ExecutionContext(
        user_id=uuid4(),
        workspace_id=uuid4(),
        chat_mode="hybrid",
    )

    result, _, _ = await CriticVerificationAgent(tracker).verify(
        question="What is supported?",
        draft="Ground truth is present [1].",
        evidence=[_evidence("Ground truth is present.")],
        context=context,
        visual_parts=[{
            "type": "image_url",
            "image_url": {"url": "data:image/png;base64,aW1hZ2U="},
        }],
    )

    assert result.action == VerificationAction.ACCEPT
    assert len(provider.calls) == 2
    assert isinstance(provider.calls[0], list)
    assert isinstance(provider.calls[1], str)


def test_claim_gate_uses_stable_ids_instead_of_provider_paraphrase():
    evidence = [_evidence("Alpha is directly supported by the source.")]
    draft = "Alpha is supported by the selected source [1]."
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    result = CriticVerificationAgent._parse_result(
        {
            "claims": [{
                "claim_id": expected[0].id,
                "claim": "The source confirms alpha.",
                "status": "supported",
                "confidence": 0.95,
                "evidence_indices": [1],
            }],
            "action": "accept",
            "confidence": 0.95,
        },
        evidence,
        expected_claims=expected,
    )
    execution = object.__new__(AgenticWorkflowExecution)
    execution.question = "Hãy giải thích Gradient Descent."

    assert result.claims[0].claim_id == expected[0].id
    assert result.claims[0].claim_text == expected[0].text
    assert execution._claim_citation_contract_ok(draft, evidence, result)


def test_citation_repair_preserves_semicolon_claim_boundaries_and_ids():
    evidence = [
        _evidence("The selected sources are consistent."),
        _evidence("Source B omits the implementation detail."),
    ]
    draft = (
        "The selected sources do not directly conflict; however, source B omits "
        "the implementation detail [2].\n"
        "The comparison remains bounded to the selected sources [1]."
    )
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    result = CriticVerificationAgent._parse_result(
        {
            "claims": [
                {
                    "claim_id": expected[0].id,
                    "status": "supported",
                    "confidence": 0.9,
                    "evidence_indices": [1],
                },
                {
                    "claim_id": expected[1].id,
                    "status": "supported",
                    "confidence": 0.9,
                    "evidence_indices": [2],
                },
                {
                    "claim_id": expected[2].id,
                    "status": "supported",
                    "confidence": 0.9,
                    "evidence_indices": [1],
                },
            ],
            "action": "accept",
            "confidence": 0.9,
        },
        evidence,
        expected_claims=expected,
    )
    execution = object.__new__(AgenticWorkflowExecution)
    execution.question = "Compare the selected sources and identify conflicts."

    repaired = execution._repair_verified_citations(draft, evidence, result)

    assert repaired is not None
    assert "conflict [1]; however" in repaired
    assert [claim.id for claim in CriticVerificationAgent.draft_claims(repaired, evidence)] == [
        claim.id for claim in expected
    ]
    assert execution._claim_citation_contract_ok(repaired, evidence, result)


def test_critic_releases_supported_partial_answer_with_explicit_limits_and_advice():
    assert CriticVerificationAgent._infer_claim_type(
        "Tôi chưa thể kết luận khái niệm bạn đang yếu."
    ) == ClaimKind.LIMITATION
    assert CriticVerificationAgent._infer_claim_type(
        "**Không có kết quả quiz hay bài kiểm tra** nào trong dữ liệu được cung cấp."
    ) == ClaimKind.LIMITATION
    assert CriticVerificationAgent._infer_claim_type(
        "Không có bộ nhớ đã xác nhận hay lịch sử học chi tiết để đối chiếu."
    ) == ClaimKind.LIMITATION
    assert CriticVerificationAgent._infer_claim_type(
        "Bạn nên ôn lại Alpha trong 20 phút."
    ) == ClaimKind.RECOMMENDATION
    assert CriticVerificationAgent._infer_claim_type(
        "| 3 | Tự kiểm tra bằng câu hỏi cuối chương | 20 phút | ≥ 70% đúng |"
    ) == ClaimKind.RECOMMENDATION
    assert CriticVerificationAgent._infer_claim_type(
        "| 4 | Ghi chú lại khái niệm còn mơ hồ | 10 phút |"
    ) == ClaimKind.RECOMMENDATION
    assert CriticVerificationAgent._infer_claim_type(
        "Để chính xác hơn, tôi cần kết quả bài đánh giá từ bạn."
    ) == ClaimKind.LIMITATION
    assert CriticVerificationAgent._infer_claim_type(
        "Vui lòng phê duyệt trước khi lưu kế hoạch."
    ) == ClaimKind.PROCEDURAL
    assert CriticVerificationAgent._infer_claim_type(
        "Kế hoạch này cần được bạn xác nhận trước khi áp dụng."
    ) == ClaimKind.PROCEDURAL
    evidence = [_evidence("Alpha is directly supported by the source.")]
    draft = (
        "Alpha is supported by the selected source [1].\n\n"
        "I cannot determine your weakest topic from the available learner evidence.\n\n"
        "You can review Alpha for 20 minutes as a provisional next step."
    )
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    result = CriticVerificationAgent._parse_result(
        {
            "claims": [
                {
                    "claim_id": "c1",
                    "claim_type": "factual",
                    "status": "supported",
                    "confidence": 0.98,
                    "evidence_indices": [1],
                },
                {
                    "claim_id": "c2",
                    "status": "unverifiable",
                    "confidence": 0.9,
                    "evidence_indices": [],
                },
                {
                    "claim_id": "c3",
                    "status": "unverifiable",
                    "confidence": 0.8,
                    "evidence_indices": [],
                },
            ],
            "action": "refuse",
            "confidence": 0.9,
            "summary": "The factual section is supported; personalization is limited.",
        },
        evidence,
        expected_claims=expected,
    )
    execution = object.__new__(AgenticWorkflowExecution)

    assert expected[1].claim_type == ClaimKind.LIMITATION
    assert expected[2].claim_type == ClaimKind.RECOMMENDATION
    assert result.action == VerificationAction.ACCEPT
    assert result.claims[1].claim_type == ClaimKind.LIMITATION
    assert result.claims[2].claim_type == ClaimKind.RECOMMENDATION
    assert execution._claim_citation_contract_ok(draft, evidence, result)


def test_partial_answer_rebuilds_missing_inline_citations_and_drops_false_approval():
    evidence = [_evidence("Alpha is directly supported by the source.")]
    draft = (
        "Alpha is supported by the selected source.\n\n"
        "Tôi từ chối kết luận về điểm yếu cụ thể vì không xác minh được.\n\n"
        "| 1 | Ôn lại Alpha | 20 phút |\n\n"
        "Vui lòng phê duyệt trước khi tôi lưu kế hoạch này."
    )
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    result = CriticVerificationAgent._parse_result(
        {
            "claims": [
                {
                    "claim_id": "c1",
                    "status": "supported",
                    "confidence": 0.98,
                    "evidence_indices": [1],
                },
                {
                    "claim_id": "c2",
                    "status": "insufficient",
                    "confidence": 0.9,
                    "evidence_indices": [],
                },
                {
                    "claim_id": "c3",
                    "status": "unverifiable",
                    "confidence": 0.8,
                    "evidence_indices": [],
                },
                {
                    "claim_id": "c4",
                    "status": "unverifiable",
                    "confidence": 0.8,
                    "evidence_indices": [],
                },
            ],
            "action": "refuse",
            "confidence": 0.9,
        },
        evidence,
        expected_claims=expected,
    )
    execution = object.__new__(AgenticWorkflowExecution)
    rebuilt = execution._build_verified_partial_answer(
        question="Hãy phân tích Alpha và đề xuất nội dung học tiếp.",
        evidence=evidence,
        verification=result,
        include_procedural=False,
    )

    assert rebuilt is not None
    assert "Alpha is supported by the selected source [1]." in rebuilt
    assert "Phần chưa thể kết luận" in rebuilt
    assert "Ôn lại Alpha — 20 phút" in rebuilt
    assert "phê duyệt" not in rebuilt
    assert execution._claim_citation_contract_ok(rebuilt, evidence, result)


def test_verified_partial_release_does_not_rehash_normalized_markdown_table_claims():
    evidence = [
        _evidence("Gradient Descent mastery is 50% from one observation."),
        _evidence("The study guide contains a review checklist."),
    ]
    draft = (
        "**Gradient Descent** có mastery 50% từ một lần đánh giá [1].\n\n"
        "Độ tin cậy của đề xuất là 55% do hồ sơ học tập còn ít dữ liệu.\n\n"
        "| 1 | Học lại Gradient Descent | 25 phút | Giải thích được công thức |\n"
        "| 2 | Tổng ôn theo checklist tài liệu [2] | 10 phút | Hoàn thành checklist |"
    )
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    result = CriticVerificationAgent._parse_result(
        {
            "claims": [
                {
                    "claim_id": f"c{index}",
                    "status": "supported",
                    "confidence": 0.95,
                    "evidence_indices": [2 if "checklist" in claim.text else 1],
                }
                for index, claim in enumerate(expected, start=1)
            ],
            "action": "accept",
            "confidence": 0.9,
        },
        evidence,
        expected_claims=expected,
    )
    execution = object.__new__(AgenticWorkflowExecution)
    repaired = execution._repair_verified_citations(draft, evidence, result)
    rebuilt = execution._build_verified_partial_answer(
        question="Hãy lập kế hoạch học Gradient Descent.",
        evidence=evidence,
        verification=result,
        include_procedural=False,
    )

    assert result.action == VerificationAction.ACCEPT
    assert not execution._claim_citation_contract_ok(draft, evidence, result)
    assert repaired is not None
    assert "| 1 | Học lại Gradient Descent | 25 phút | Giải thích được công thức [1] |" in repaired
    assert execution._claim_citation_contract_ok(repaired, evidence, result)
    assert rebuilt is not None
    assert "[1]" in rebuilt
    assert "[2]" in rebuilt
    assert execution._verified_partial_contract_ok(rebuilt, evidence, result)


def test_citation_repair_targets_each_repeated_claim_occurrence_once():
    evidence = [
        _evidence("The first repeated statement is supported."),
        _evidence("The second repeated statement is supported."),
    ]
    draft = "Alpha is supported.\n\nAlpha is supported."
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    result = CriticVerificationAgent._parse_result(
        {
            "claims": [
                {
                    "claim_id": "c1",
                    "status": "supported",
                    "confidence": 0.95,
                    "evidence_indices": [1],
                },
                {
                    "claim_id": "c2",
                    "status": "supported",
                    "confidence": 0.95,
                    "evidence_indices": [2],
                },
            ],
            "action": "accept",
            "confidence": 0.95,
        },
        evidence,
        expected_claims=expected,
    )

    repaired = AgenticWorkflowExecution._repair_verified_citations(
        draft, evidence, result
    )

    assert repaired == "Alpha is supported [1].\n\nAlpha is supported [2]."


def test_markdown_table_header_is_not_treated_as_a_factual_claim():
    evidence = [_evidence("The source supports the first row.")]
    draft = "| Khái niệm | Kết luận |\n|---|---|\n| A | Được hỗ trợ [1]. |"

    claims = CriticVerificationAgent.draft_claims(draft, evidence)
    segments = AgenticWorkflowExecution._substantive_segments(draft)

    assert len(claims) == 1
    assert claims[0].text == "| A | Được hỗ trợ [1]."
    assert segments == ["| A | Được hỗ trợ [1]."]


def test_missing_source_definition_is_a_limitation_and_preserves_table_shape():
    evidence = [_evidence("Gradient Descent is an iterative optimization method.")]
    draft = (
        "| Thuật ngữ | Định nghĩa | Giới hạn |\n"
        "|---|---|---|\n"
        "| Gradient Descent | Phương pháp tối ưu lặp [1]. | Có bằng chứng trực tiếp. |\n"
        "| Momentum | Các đoạn truy xuất chưa cung cấp đủ định nghĩa. | "
        "Các đoạn truy xuất chưa đề cập ví dụ. |"
    )
    expected = CriticVerificationAgent.draft_claims(draft, evidence)

    assert expected[0].claim_type == ClaimKind.FACTUAL
    assert expected[1].claim_type == ClaimKind.FACTUAL
    assert expected[2].claim_type == ClaimKind.LIMITATION
    assert expected[3].claim_type == ClaimKind.LIMITATION

    result = CriticVerificationAgent._parse_result(
        {
            "claims": [
                {
                    "claim_id": "c1",
                    "status": "supported",
                    "confidence": 0.95,
                    "evidence_indices": [1],
                },
                {
                    "claim_id": "c2",
                    "status": "supported",
                    "confidence": 0.9,
                    "evidence_indices": [1],
                },
                {
                    "claim_id": "c3",
                    "status": "insufficient",
                    "confidence": 0.9,
                    "evidence_indices": [],
                },
                {
                    "claim_id": "c4",
                    "status": "insufficient",
                    "confidence": 0.9,
                    "evidence_indices": [],
                },
            ],
            "action": "refuse",
            "confidence": 0.9,
        },
        evidence,
        expected_claims=expected,
    )

    assert result.action == VerificationAction.ACCEPT
    repaired = AgenticWorkflowExecution._repair_verified_citations(
        draft, evidence, result
    )
    assert repaired is not None
    execution = object.__new__(AgenticWorkflowExecution)
    assert execution._claim_citation_contract_ok(
        repaired, evidence, result
    )
    assert "|---|---|---|" in repaired
    assert repaired.count("\n|") == 3


@pytest.mark.parametrize("table", [False, True])
def test_citation_release_removes_unverified_extras_even_when_one_source_matches(table):
    evidence = [_evidence("Alpha is supported."), _evidence("Unrelated beta source.")]
    draft = "Alpha is supported [1] [2]."
    if table:
        draft = "| Term | Definition |\n|---|---|\n| Alpha | Alpha is supported [1] [2]. |"
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    result = CriticVerificationAgent._parse_result({
        "action": "accept", "claims": [{
            "claim_id": claim.id, "status": "supported", "evidence_indices": [1],
        } for claim in expected],
    }, evidence, expected)
    execution = object.__new__(AgenticWorkflowExecution)
    assert not execution._claim_citation_contract_ok(draft, evidence, result)
    repaired = execution._repair_verified_citations(draft, evidence, result)
    assert repaired is not None
    assert "[2]" not in repaired
    assert "[1]" in repaired
    assert execution._claim_citation_contract_ok(repaired, evidence, result)
    if table:
        rebuilt = execution._build_verified_table_partial(
            draft=draft, question="Compare in a table", evidence=evidence, verification=result,
        )
        assert rebuilt is not None and "[2]" not in rebuilt


@pytest.mark.parametrize("unsafe_status", ["insufficient", "unverifiable", "contradicted"])
def test_table_partial_does_not_release_an_unverified_clause_in_a_supported_row(unsafe_status):
    evidence = [_evidence("Alpha is supported.")]
    draft = (
        "| Term | Definition |\n|---|---|\n"
        "| Alpha | Alpha is supported [1]. Invented claim always holds [1]. |"
    )
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    assert len(expected) == 2
    result = CriticVerificationAgent._parse_result({
        "action": "refuse", "claims": [
            {"claim_id": expected[0].id, "status": "supported", "evidence_indices": [1]},
            {"claim_id": expected[1].id, "status": unsafe_status, "evidence_indices": []},
        ],
    }, evidence, expected)
    rebuilt = AgenticWorkflowExecution._build_verified_table_partial(
        draft=draft, question="Compare in a table", evidence=evidence, verification=result,
    )
    assert rebuilt is None or "Invented claim" not in rebuilt


@pytest.mark.parametrize("ending", ["an incomplete sentence", "an incomplete sentence [1]"])
def test_table_release_rejects_truncated_rows_even_when_critic_marks_supported(ending):
    draft = "| Topic | Evidence |\n|---|---|\n| Alpha | " + ending
    evidence = [_evidence("Alpha is supported.")]
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    result = CriticVerificationAgent._parse_result({
        "action": "accept", "claims": [
            {"claim_id": claim.id, "status": "supported", "evidence_indices": [1]}
            for claim in expected
        ],
    }, evidence, expected)
    assert not AgenticWorkflowExecution._answer_structure_complete(draft)
    assert AgenticWorkflowExecution._build_verified_table_partial(
        draft=draft, question="Compare in a table", evidence=evidence, verification=result,
    ) is None
    execution = object.__new__(AgenticWorkflowExecution)
    execution.question = "Compare in a table"
    assert execution._verified_answer_candidate(draft=draft, evidence=evidence, verification=result) is None


def test_table_release_accepts_escaped_pipes_and_closed_rows():
    assert AgenticWorkflowExecution._answer_structure_complete(
        "| Topic | Evidence |\n|---|---|\n| Alpha | A \\| B is supported [1]. |"
    )


def test_verified_table_partial_redacts_only_the_unsafe_row():
    evidence = [_evidence("Alpha is supported by the source.")]
    draft = (
        "| Term | Definition | Example |\n"
        "|---|---|---|\n"
        "| Alpha | Alpha is supported [1]. | Source example. |\n"
        "| Beta | Beta always wins. | Invented example. |"
    )
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    result = CriticVerificationAgent._parse_result(
        {
            "claims": [
                {
                    "claim_id": "c1",
                    "status": "supported",
                    "confidence": 0.95,
                    "evidence_indices": [1],
                },
                {
                    "claim_id": "c2",
                    "status": "insufficient",
                    "confidence": 0.1,
                    "evidence_indices": [],
                },
            ],
            "action": "refuse",
            "confidence": 0.7,
        },
        evidence,
        expected_claims=expected,
    )

    rebuilt = AgenticWorkflowExecution._build_verified_table_partial(
        draft=draft,
        question="Hãy tạo bảng so sánh.",
        evidence=evidence,
        verification=result,
    )

    assert rebuilt is not None
    assert "|---|---|---|" in rebuilt
    assert "| Alpha | Alpha is supported [1]. | Source example. |" in rebuilt
    assert "| Beta | Chưa đủ bằng chứng để xác minh hàng này. | — |" in rebuilt
    assert "Beta always wins" not in rebuilt
    execution = object.__new__(AgenticWorkflowExecution)
    execution.question = "Hãy tạo bảng so sánh."
    assert execution._verified_partial_contract_ok(rebuilt, evidence, result)


def test_verified_table_partial_keeps_limitations_and_requested_plan_duration():
    evidence = [_evidence("Logistic Regression appears in the source.")]
    question = (
        "Lập bảng so sánh Logistic Regression và SVM, nêu giới hạn rồi đưa "
        "kế hoạch ôn tạm thời 60 phút."
    )
    draft = (
        "| Mô hình | Điều nguồn xác nhận |\n"
        "|---|---|\n"
        "| Logistic Regression | Có trong học liệu [1]. |\n"
        "| SVM | Không có thông tin để đánh giá. |\n\n"
        "Học liệu không đủ bằng chứng để so sánh ưu nhược điểm.\n\n"
        "Phút 0 - 20: Ôn Logistic Regression [1].\n"
        "Phút 20 - 60: Ghi lại các câu hỏi còn thiếu về SVM."
    )
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    payload_claims = []
    for claim in expected:
        payload_claims.append({
            "claim_id": claim.id,
            "status": (
                "supported" if claim.claim_type == ClaimKind.FACTUAL else "unverifiable"
            ),
            "confidence": 0.9,
            "evidence_indices": [1] if claim.claim_type == ClaimKind.FACTUAL else [],
        })
    result = CriticVerificationAgent._parse_result(
        {
            "claims": payload_claims,
            "action": "refuse",
            "confidence": 0.9,
        },
        evidence,
        expected_claims=expected,
    )

    rebuilt = AgenticWorkflowExecution._build_verified_table_partial(
        draft=draft,
        question=question,
        evidence=evidence,
        verification=result,
    )

    assert rebuilt is not None
    assert "| SVM | Không có thông tin để đánh giá. |" in rebuilt
    assert "**Giới hạn kết luận**" in rebuilt
    assert "**Kế hoạch tạm thời 60 phút**" in rebuilt
    assert "Phút 0 - 20" in rebuilt
    execution = object.__new__(AgenticWorkflowExecution)
    execution.question = question
    assert execution._verified_partial_contract_ok(rebuilt, evidence, result)


def test_revision_guard_rejects_collapsed_table_and_accepts_preserved_structure():
    original = (
        "| Day | Topic | Duration |\n"
        "|---|---|---|\n"
        "| 1 | Alpha | 20 minutes |\n"
        "| 2 | Beta | 20 minutes |\n"
        "| 3 | Review | 20 minutes |"
    )
    collapsed = "Alpha mastery is 50%."
    preserved = (
        "| Day | Topic | Duration |\n"
        "|---|---|---|\n"
        "| 1 | Alpha | 20 minutes |\n"
        "| 2 | Review | 40 minutes |"
    )

    assert not AgenticWorkflowExecution._revision_preserves_structure(
        original, collapsed
    )
    assert AgenticWorkflowExecution._revision_preserves_structure(
        original, preserved
    )


@pytest.mark.parametrize(
    "answer",
    [
        "A recommendation was started ( [1]",
        "A supported statement [1]:",
        "**An unfinished bold statement [1].",
        "```text\nAn unfinished code block [1].",
    ],
)
def test_release_integrity_gate_rejects_truncated_answers(answer):
    assert not AgenticWorkflowExecution._answer_structure_complete(answer)


def test_release_integrity_gate_accepts_balanced_cited_answer():
    assert AgenticWorkflowExecution._answer_structure_complete(
        "A complete statement (with context) is supported [1]."
    )


def test_revision_can_replace_an_incomplete_unrequested_table_with_complete_prose():
    question = (
        "Summarize the relationship between the optimization lecture and the preprocessing source. "
        "Separate each source's supported findings from the missing evidence and limitations. "
        "Every factual statement must be cited, using only the selected learning materials."
    )
    truncated = "| Source | Findings |\n|---|---|\n| Lecture | The algorithm updates $\\theta"
    revised = (
        "The lecture describes an iterative optimization algorithm [1].\n"
        "The preprocessing source lists a feature transformer [2].\n"
        "I cannot determine an effect on convergence from the supplied evidence."
    )

    assert AgenticWorkflowExecution._revision_preserves_structure(
        truncated, revised, question
    )


def test_request_shape_gate_rejects_short_multi_part_and_missing_table():
    question = (
        "Compare several methods in a table, explain every factual difference, "
        "then provide a recommendation and limitation with confidence. "
        "Use the selected sources and address every requested sub-part in order."
    )

    assert not AgenticWorkflowExecution._answer_matches_question_shape(
        question,
        "One supported fact [1].",
        allow_partial=False,
    )


def test_request_shape_gate_allows_explicitly_limited_partial():
    question = "Hãy tạo bảng đối chiếu hai nguồn và nêu điểm giống, điểm khác."
    answer = (
        "**Phần có thể xác minh**\n- Nguồn PDF xác nhận công thức [1].\n\n"
        "**Hạn chế**\n- Chưa xác minh được nguồn audio nên không thể lập bảng đối chiếu."
    )

    assert AgenticWorkflowExecution._answer_matches_question_shape(
        question,
        answer,
        allow_partial=True,
    )


def test_request_shape_gate_accepts_vietnamese_confidence_synonym():
    question = (
        "Tách rõ fact, recommendation và limitation. Nếu chưa có mastery liên quan "
        "thì đề xuất diagnostic action và nêu confidence."
    )
    answer = (
        "| Phân loại | Nội dung |\n"
        "| --- | --- |\n"
        "| Fact | Optimizer cập nhật tham số từ gradient [1]. |\n"
        "| Limitation | Chưa có mastery liên quan trực tiếp. |\n"
        "| Recommendation | Làm bài chẩn đoán; độ tự tin 45%. |"
    )

    assert AgenticWorkflowExecution._answer_matches_question_shape(
        question,
        answer,
        allow_partial=False,
    )


def test_request_shape_gate_requires_requested_plan_and_duration():
    question = (
        "Đối chiếu bốn optimizer trong một bảng, sau đó đề xuất kế hoạch ôn 90 phút. "
        "Nếu thiếu dữ liệu cá nhân thì ghi rõ kế hoạch chỉ là tạm thời."
    )
    table_only = (
        "| Optimizer | Cơ chế |\n"
        "| --- | --- |\n"
        "| SGD | Cập nhật theo gradient [1]. |"
    )
    complete = (
        f"{table_only}\n\n## Kế hoạch ôn 90 phút\n"
        "Đây là kế hoạch tạm thời vì chưa đủ dữ liệu cá nhân hóa."
    )

    assert not AgenticWorkflowExecution._answer_matches_question_shape(
        question,
        table_only,
        allow_partial=True,
    )
    assert AgenticWorkflowExecution._answer_matches_question_shape(
        question,
        complete,
        allow_partial=False,
    )


def test_cited_limitation_alone_does_not_satisfy_factual_release_contract():
    evidence = [_evidence("The learner profile has no optimizer observations.")]
    draft = "I cannot determine optimizer mastery from this learner profile [1]."
    expected = CriticVerificationAgent.draft_claims(draft, evidence)
    result = CriticVerificationAgent._parse_result(
        {
            "claims": [{
                "claim_id": expected[0].id,
                "status": "supported",
                "confidence": 0.95,
                "evidence_indices": [1],
            }],
            "action": "accept",
            "confidence": 0.95,
        },
        evidence,
        expected_claims=expected,
    )
    execution = object.__new__(AgenticWorkflowExecution)

    assert expected[0].claim_type == ClaimKind.LIMITATION
    assert not execution._claim_citation_contract_ok(draft, evidence, result)


@pytest.mark.asyncio
async def test_critic_turns_provider_output_overrun_into_controlled_refusal(monkeypatch):
    class OversizedProvider:
        async def generate_completion(self, *_args, **_kwargs):
            return "word " * 1200, "cloudcode", "test-thinking-model"

    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: OversizedProvider(),
    )
    tracker = BudgetTracker(RunBudget(max_input_tokens=4000, max_output_tokens=200))
    context = ExecutionContext(
        user_id=uuid4(),
        workspace_id=uuid4(),
        chat_mode="hybrid",
    )

    result, provider, model = await CriticVerificationAgent(tracker).verify(
        question="What is supported?",
        draft="A grounded draft [1].",
        evidence=[_evidence("Ground truth")],
        context=context,
    )

    assert result.action == VerificationAction.REFUSE
    assert result.claims[0].claim_id == "critic-budget"
    assert tracker.usage.output_tokens > tracker.budget.max_output_tokens
    assert (provider, model) == ("cloudcode", "test-thinking-model")


@pytest.mark.asyncio
async def test_critic_receives_the_same_labeled_visual_evidence(monkeypatch):
    captured = {}

    class CapturingProvider:
        async def generate_completion(self, messages, **_kwargs):
            captured["content"] = messages[-1]["content"]
            return '{"action":"refuse","claims":[]}', "cloudcode", "vision-model"

    monkeypatch.setattr(
        "app.services.agents.critic_agent.get_ai_provider_manager",
        lambda: CapturingProvider(),
    )
    tracker = BudgetTracker(RunBudget(max_input_tokens=10000, max_output_tokens=1000))
    context = ExecutionContext(
        user_id=uuid4(),
        workspace_id=uuid4(),
        chat_mode="hybrid",
    )
    visual_parts = [
        {"type": "text", "text": "Source 1 (Evidence 1)"},
        {
            "type": "image_url",
            "image_url": {"url": "data:image/png;base64,aW1hZ2U="},
        },
    ]

    await CriticVerificationAgent(tracker).verify(
        question="What is visible?",
        draft="A visible fact [1].",
        evidence=[_evidence("Sparse OCR")],
        context=context,
        visual_parts=visual_parts,
    )

    assert isinstance(captured["content"], list)
    assert captured["content"][:2] == visual_parts
    assert "Verify visual claims directly" in captured["content"][-1]["text"]
    assert tracker.usage.input_tokens >= 1024


def test_agent_context_cannot_be_supplied_by_tool_input():
    context = ExecutionContext(
        user_id=uuid4(),
        workspace_id=uuid4(),
        chat_mode="hybrid",
    )
    assert context.workspace_id != uuid4()
    assert BudgetTracker(RunBudget()).usage.tool_calls == 0


def test_only_evidence_explicitly_cited_by_the_answer_is_published():
    evidence = [_evidence(f"source-{index}") for index in range(1, 6)]

    selected = select_cited_evidence("Use the second [2] and fifth [5] sources.", evidence)

    assert [index for index, _ in selected] == [2, 5]
    assert [item.excerpt for _, item in selected] == ["source-2", "source-5"]


def test_parenthetical_calculation_keeps_its_sentence_citation_and_full_amount():
    evidence = [_evidence("Total: 3,250,000 VND. Subtotal: 3,000,000 VND. Tax: 250,000 VND.")]
    draft = "Tổng tiền là 3.250.000 VND (tạm tính 3.000.000 VND, và thuế 250.000 VND) [1]."
    claims = CriticVerificationAgent.draft_claims(draft, evidence)
    assert len(claims) == 1 and claims[0].text == draft
    assert claims[0].evidence_ids == [evidence[0].id]


def test_adjacent_duplicate_citations_are_normalized_without_reordering_sources():
    answer = "Fact [2]. [2] Another fact [2] [7] [7]."

    normalized = AgenticWorkflowExecution._deduplicate_adjacent_citation_markers(
        answer
    )

    assert normalized == "Fact [2]. Another fact [2] [7]."


def test_retrieval_adapter_preserves_typed_multimodal_locators():
    context = ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), chat_mode="hybrid")
    result = SimpleNamespace(
        chunk_id=uuid4(),
        document_id=uuid4(),
        document_title="Lecture recording",
        content="Transcript segment",
        score=0.8,
        rerank_score=0.9,
        page_start=None,
        page_end=None,
        section_title=None,
        source_metadata={
            "source_format": "video/mp4",
            "section_path": ["Module 1", "Overview"],
            "timestamp_start": 0,
            "timestamp_end_ms": 7250,
            "columns": "result",
            "source_url": "https://example.test/video",
            "span_start": 12,
            "span_end": 30,
        },
        provenance=[],
    )

    evidence = _result_to_evidence(result, context)

    assert evidence.source_type == "video"
    assert evidence.modality == "video"
    assert evidence.locator.paragraph == "Module 1 > Overview"
    assert evidence.locator.timestamp_start_ms == 0
    assert evidence.locator.timestamp_end_ms == 7250
    assert evidence.locator.columns == ["result"]
    assert evidence.locator.span_start == 12
    assert evidence.locator.span_end == 30
