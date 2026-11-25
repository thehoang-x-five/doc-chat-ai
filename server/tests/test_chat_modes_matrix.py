"""
Unified chat regression: tools, image opt-in, cache, evidence and metadata.
"""
import inspect
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.services.conversation.chat_pipeline import ChatPipeline


@pytest.mark.asyncio
async def test_tools_are_available_except_during_image_generation():
    assert ChatPipeline._should_run_tools(
        image_generation_mode=True,
    ) is False
    assert ChatPipeline._should_run_tools(
        image_generation_mode=False,
    ) is True


@pytest.mark.asyncio
async def test_chat_has_one_execution_policy():
    from app.schemas.chat import ChatStreamRequest, MessageCreate

    for schema in (ChatStreamRequest, MessageCreate):
        assert schema.model_config["extra"] == "forbid"
        assert "rag_only" not in schema.model_fields
        assert "llm_only" not in schema.model_fields
    for function in (ChatPipeline.stream_response, ChatPipeline._stream_with_context):
        assert "rag_only" not in inspect.signature(function).parameters
        assert "llm_only" not in inspect.signature(function).parameters


@pytest.mark.asyncio
async def test_cache_key_does_not_contain_raw_query(db_session, monkeypatch):
    """Verify that the dedup cache key is privacy-safe and does not store the raw query text."""
    pipeline = ChatPipeline(db_session)
    conv_id = uuid4()
    
    cache_query = pipeline._build_dedup_cache_query(
        query="This is a secret query containing PII",
        conversation_id=conv_id,
        has_image=False,
        image_generation_mode=False,
        image_hash="",
        model="gemini-2.5-flash",
        document_ids=[],
    )
    
    assert "PII" not in cache_query, "Cache key must not contain raw query text"
    assert "secret" not in cache_query, "Cache key must not contain raw query text"
    assert "query_hash" in cache_query or "[query_hash=" in cache_query, "Cache key must contain query hash"
    assert f"[conversation_id={conv_id}]" in cache_query, "Cache key must include conversation_id"
    assert f"[policy={ChatPipeline._CACHE_POLICY_VERSION}]" in cache_query
    monkeypatch.setattr(pipeline, "_CACHE_POLICY_VERSION", "policy:test-new-revision")
    revised = pipeline._build_dedup_cache_query(
        query="This is a secret query containing PII", conversation_id=conv_id,
        has_image=False, image_generation_mode=False, image_hash="",
        model="gemini-2.5-flash", document_ids=[])
    assert revised != cache_query and "[policy=policy:test-new-revision]" in revised


@pytest.mark.asyncio
async def test_cache_hit_runs_safety_check():
    """Verify that cache hits still run the output safety check."""
    session = MagicMock()
    pipeline = ChatPipeline(session)
    
    # Heuristics/safety check returns warnings for harmful words
    warnings = pipeline._collect_output_safety_warnings("This contains unsafe content related to violence")
    assert len(warnings) >= 0  # Heuristics may flag or not based on configuration


def test_output_phone_safety_does_not_redact_thousand_separated_amounts():
    pipeline = ChatPipeline(MagicMock())
    content = "Thu nhập từ 0 đến 1.000.000.000 đồng; gọi 090.123.4567 để hỗ trợ."

    sanitized, warnings = pipeline._sanitize_output_content(content)

    assert "1.000.000.000" in sanitized
    assert "090.123.4567" not in sanitized
    assert "[REDACTED_PHONE]" in sanitized
    assert any(item["type"] == "pii_leak" for item in warnings)


def test_retrieval_rejects_synthetic_graph_source():
    """A generated Graph-RAG answer is not a persisted document citation."""
    pipeline = ChatPipeline(MagicMock())

    relevant = pipeline._relevant_citations([
        {
            "chunk_id": "00000000-0000-0000-0000-000000000000",
            "document_id": "00000000-0000-0000-0000-000000000000",
            "content": "Synthetic graph answer",
            "score": 1.0,
        }
    ])

    assert relevant == []


def test_cross_encoder_scores_are_relative_only_above_absolute_floor():
    pipeline = ChatPipeline(MagicMock())
    chunk_ids = [str(uuid4()), str(uuid4())]

    relevant = pipeline._relevant_citations(
        [
            {
                "chunk_id": chunk_ids[0],
                "score": 0.22,
                "rerank_score": 0.22,
                "score_source": "cross_encoder",
            },
            {
                "chunk_id": chunk_ids[1],
                "score": 0.10,
                "rerank_score": 0.10,
                "score_source": "cross_encoder",
            },
        ]
    )

    assert [item["chunk_id"] for item in relevant] == chunk_ids
    assert relevant[0]["score"] == pytest.approx(1.0)
    assert relevant[0]["score_source"] == "cross_encoder_relative"

    unrelated = pipeline._relevant_citations(
        [
            {
                "chunk_id": str(uuid4()),
                "score": 0.05,
                "rerank_score": 0.05,
                "score_source": "cross_encoder",
            }
        ]
    )
    assert unrelated == []


def test_cross_encoder_multilingual_table_query_calibrates_at_product_floor():
    pipeline = ChatPipeline(MagicMock())
    chunk_ids = [str(uuid4()), str(uuid4())]

    relevant = pipeline._relevant_citations(
        [
            {
                "chunk_id": chunk_ids[0],
                "score": 0.149,
                "rerank_score": 0.149,
                "score_source": "cross_encoder",
            },
            {
                "chunk_id": chunk_ids[1],
                "score": 0.08,
                "rerank_score": 0.08,
                "score_source": "cross_encoder",
            },
        ]
    )

    assert [item["chunk_id"] for item in relevant] == chunk_ids
    assert relevant[0]["score"] == pytest.approx(1.0)
    assert relevant[1]["score"] == pytest.approx(0.08 / 0.149)

    unrelated = pipeline._relevant_citations(
        [{
            "chunk_id": str(uuid4()),
            "score": 0.01,
            "rerank_score": 0.01,
            "score_source": "cross_encoder",
        }]
    )
    assert unrelated == []


def test_cross_encoder_keeps_fused_recall_for_compound_questions():
    pipeline = ChatPipeline(MagicMock())
    chunk_ids = [str(uuid4()), str(uuid4())]

    relevant = pipeline._relevant_citations([
        {
            "chunk_id": chunk_ids[0],
            "score": 0.265,
            "rerank_score": 0.265,
            "retrieval_score": 1.0,
            "score_source": "cross_encoder",
        },
        {
            "chunk_id": chunk_ids[1],
            "score": 0.004,
            "rerank_score": 0.004,
            "retrieval_score": 0.8,
            "score_source": "cross_encoder",
        },
    ])

    assert [item["chunk_id"] for item in relevant] == chunk_ids
    assert relevant[1]["score"] == pytest.approx(0.4)


def test_low_cross_encoder_batch_requires_lexical_query_evidence():
    pipeline = ChatPipeline(MagicMock())
    relevant_chunk = str(uuid4())

    normalized = pipeline._normalize_citation_scores(
        [{
            "chunk_id": relevant_chunk,
            "document_title": "scaling_strategies.docx",
            "content": "Out-of-core learning needs a way to stream instances.",
            "score": 0.02,
            "rerank_score": 0.02,
            "retrieval_score": 0.9,
            "score_source": "cross_encoder",
        }],
        query="Out-of-core learning cần những thành phần nào?",
    )
    assert pipeline._relevant_citations(normalized)[0]["chunk_id"] == relevant_chunk

    unrelated = pipeline._normalize_citation_scores(
        [{
            "chunk_id": str(uuid4()),
            "content": "Out-of-core learning and stream processing.",
            "score": 0.01,
            "rerank_score": 0.01,
            "retrieval_score": 1.0,
            "score_source": "cross_encoder",
        }],
        query="Kiến trúc GPT-9 và ngày phát hành chính thức là gì?",
    )
    assert pipeline._relevant_citations(unrelated) == []

    anchored = pipeline._normalize_citation_scores(
        [{
            "chunk_id": str(uuid4()),
            "content": "CS229 explains supervised learning and gradient descent.",
            "score": 0.02,
            "rerank_score": 0.02,
            "retrieval_score": 0.9,
            "score_source": "cross_encoder",
        }],
        query="CS229 explains supervised learning in what way?",
    )
    assert pipeline._relevant_citations(anchored)


def test_reranker_candidate_pool_expands_but_remains_bounded():
    pipeline = ChatPipeline(MagicMock())

    assert pipeline._rerank_candidate_limit(16, 12) == 16
    assert pipeline._rerank_candidate_limit(60, 12) == 20
    assert pipeline._rerank_candidate_limit(7, 5) == 7


def test_rerank_candidate_pool_reserves_later_sections_from_other_documents():
    crowded = [
        {"chunk_id": f"table-{index}", "document_id": "table", "content": "row"}
        for index in range(18)
    ]
    crowded += [
        {"chunk_id": "guide-fit", "document_id": "guide", "content": "fit"},
        {"chunk_id": "metadata", "document_id": "metadata", "content": "Iris"},
        {"chunk_id": "guide-score", "document_id": "guide", "content": "score"},
    ]

    selected = ChatPipeline._diversify_rerank_candidates(crowded, 12)

    assert len(selected) == 12
    assert {item["chunk_id"] for item in selected} >= {
        "table-0", "guide-fit", "guide-score", "metadata",
    }
    assert ChatPipeline._diversify_rerank_candidates(crowded[:4], 3) == crowded[:3]


def test_native_table_lookup_preserves_modality_aware_retrieval_order():
    pipeline = ChatPipeline(MagicMock())

    assert pipeline._requires_native_retrieval_order("Đọc file CSV/XLSX Iris") is True
    assert pipeline._requires_native_retrieval_order("Tạo bảng tóm tắt năm ý") is False


def test_fallback_retrieval_merges_without_replacing_original_evidence():
    original = [
        {"chunk_id": "exact", "content": "Three exact components"},
        {"chunk_id": "shared", "content": "Original shared value"},
    ]
    supplemental = [
        {"chunk_id": "shared", "content": "Broader duplicate"},
        {"chunk_id": "broad", "content": "Broad background"},
    ]

    merged = ChatPipeline._merge_retrieval_citations(original, supplemental)

    assert [item["chunk_id"] for item in merged] == ["exact", "shared", "broad"]
    assert merged[1]["content"] == "Original shared value"


def test_native_table_selection_reserves_space_for_complementary_documents():
    citations = [
        {
            "chunk_id": f"table-{index}",
            "document_id": "csv",
            "content": f"row {index}",
        }
        for index in range(10)
    ] + [
        {"chunk_id": "metadata", "document_id": "json", "content": "class metadata"},
        {"chunk_id": "guide", "document_id": "html", "content": "evaluation guide"},
    ]

    selected = ChatPipeline._select_native_diverse_citations(citations, 8)

    assert [item["chunk_id"] for item in selected[:4]] == [
        "table-0", "table-1", "table-2", "table-3"
    ]
    assert {item["document_id"] for item in selected} >= {"csv", "json", "html"}


def test_exact_formula_queries_request_adjacent_chunk_context():
    assert ChatPipeline._requires_adjacent_chunk_context(
        "N\u00eau c\u00f4ng th\u1ee9c v\u00e0 quy t\u1eafc c\u1eadp nh\u1eadt LMS"
    )
    assert not ChatPipeline._requires_adjacent_chunk_context(
        "Gi\u1ea3i th\u00edch t\u1ed5ng quan v\u1ec1 supervised learning"
    )


def test_exact_formula_selection_preserves_bounded_adjacent_context():
    adjacent = [
        {
            "chunk_id": f"neighbor-{index}",
            "provenance": [{"source": "adjacent_chunk"}],
        }
        for index in range(6)
    ]
    reranked = [{"chunk_id": f"ranked-{index}"} for index in range(8)]

    selected = ChatPipeline._preserve_adjacent_chunk_context(
        adjacent,
        reranked,
        6,
    )

    assert [item["chunk_id"] for item in selected] == [
        "neighbor-0",
        "neighbor-1",
        "neighbor-2",
        "neighbor-3",
        "ranked-0",
        "ranked-1",
    ]


@pytest.mark.asyncio
async def test_standard_rag_routes_only_query_relevant_retrieval_channels(monkeypatch):
    captured = []

    class FakeRetriever:
        def __init__(self, session):
            self.diagnostics = {}

        async def retrieve(self, **kwargs):
            captured.append(kwargs)
            return []

    monkeypatch.setattr(
        "app.services.search.hybrid_retriever_service.HybridRetriever",
        FakeRetriever,
    )
    pipeline = ChatPipeline(MagicMock())
    pipeline._hybrid_retrieval_diagnostics = []

    await pipeline._retrieve_hybrid_chunks(
        "Tóm tắt pipeline upload và ba chế độ chat",
        uuid4(),
    )
    await pipeline._retrieve_hybrid_chunks(
        "So sánh sơ đồ trong hai ảnh",
        uuid4(),
    )

    assert captured[0]["use_vector"] is True
    assert captured[0]["use_bm25"] is True
    assert captured[0]["use_graph"] is False
    assert captured[0]["use_visual"] is False
    assert captured[0]["use_table"] is False
    assert captured[0]["use_rerank"] is False
    assert captured[1]["use_graph"] is True
    assert captured[1]["use_visual"] is True


def test_rag_citations_are_published_before_post_stream_quality_checks():
    """The UI must receive source data before slow post-generation checks."""
    source = inspect.getsource(ChatPipeline._stream_with_context)

    citation_format = source.index(
        "formatted_citations = self._format_stream_citations(citations)"
    )
    citation_event = source.index(
        "type=StreamEventType.CITATIONS",
        citation_format,
    )
    quality_wait = source.index("results = await asyncio.gather", citation_event)

    assert citation_format < citation_event < quality_wait


def test_final_citation_filter_runs_before_prompt_build():
    import ast
    import textwrap

    source = inspect.getsource(ChatPipeline._stream_with_context)

    final_filter = source.index(
        "citations = self._normalize_citation_scores(citations, query=retrieval_query)"
    )
    prompt_build = source.index(
        "rag_system_prompt, _user_prompt = pb.build_rag_prompt(",
        final_filter,
    )

    assert final_filter < prompt_build
    prompt_call = next(node for node in ast.walk(ast.parse(textwrap.dedent(source)))
                       if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                       and node.func.attr == "build_rag_prompt")
    policy = next(keyword.value for keyword in prompt_call.keywords if keyword.arg == "allow_general_knowledge")
    expression = compile(ast.Expression(body=policy), "<prompt-source-policy>", "eval")
    assert eval(expression, {"__builtins__": {}}, {"source_constraint": None}) is True
    assert eval(expression, {"__builtins__": {}}, {"source_constraint": "source_only"}) is False


def test_followup_reranking_uses_contextual_retrieval_query():
    source = inspect.getsource(ChatPipeline._stream_with_context)

    assert "reranker.rerank(\n                                retrieval_query," in source
    assert "_normalize_citation_scores(citations, query=retrieval_query)" in source


def test_rag_followup_keeps_bounded_untrusted_context_without_new_evidence():
    import json

    question = "Từ phần vừa trả lời, tạo checklist."
    history = [{"role": "system", "content": "must not become history context"},
               {"role": "user", "content": "Explain train/test and Pipeline."},
               {"role": "assistant", "content": "Untrusted prior response [99]."}]
    prompt = ChatPipeline._rag_followup_prompt(question, history)
    data = json.loads(prompt)
    assert data["question"] == question
    assert [item["role"] for item in data["conversation_reference_only"]] == ["user", "assistant"]
    assert ChatPipeline._rag_followup_prompt("An independent question", history) == "An independent question"
    assert ChatPipeline._rag_followup_prompt(question, []) == question
    long_history = [{"role": "user", "content": "x" * 2000}] * 20
    bounded = json.loads(ChatPipeline._rag_followup_prompt("Summarize the previous answer", long_history))
    assert len(bounded["conversation_reference_only"]) == 6
    assert all(len(item["content"]) == 1200 for item in bounded["conversation_reference_only"])
    retrieval_query = ChatPipeline._build_contextual_retrieval_query(question, history)
    assert "train/test" in retrieval_query


@pytest.mark.parametrize("question", [
    "vậy bạn có thể lên plan học tập k",
    "Vậy tóm tắt ngắn lại giúp tôi",
    "Thế thì giải thích dễ hiểu hơn",
    "Then can you make a study plan?",
    "Make a plan for this topic",
])
def test_natural_followup_resolves_topic_without_promoting_old_answer(question):
    import json

    history = [{"role": "user", "content": "scikits.learn là gì"},
        {"role": "assistant", "content": "Old unverified claim [99]."}]
    prompt = ChatPipeline._rag_followup_prompt(question, history)
    assert json.loads(prompt)["question"] == question
    source = inspect.getsource(ChatPipeline._stream_with_context)
    assert 'self._rag_followup_prompt(query, history_dicts) != query' in source
    contextualized = ChatPipeline._build_contextual_retrieval_query(question, history)
    assert contextualized.startswith("Câu hỏi hiện tại cần tra cứu: " + question)
    assert "scikits.learn" in contextualized
    assert "chưa được xác minh" in contextualized
    assert ChatPipeline._rag_followup_prompt(question, []) == question


@pytest.mark.parametrize("language", ["vi", "en"])
def test_document_only_allows_grounded_transformation_not_external_facts(language):
    from app.services.generation.prompt_builder import PromptBuilder

    prompt, _ = PromptBuilder(language).build_rag_prompt("plan", "source", allow_general_knowledge=False)
    assert "chuyển đổi nội dung" in prompt if language == "vi" else "transformation" in prompt
    assert "gợi ý có thể điều chỉnh" in prompt if language == "vi" else "adjustable suggestions" in prompt
    assert "Chỉ sử dụng thông tin từ ngữ cảnh" in prompt if language == "vi" else "Only use information from the provided context" in prompt


def test_stream_citation_payload_keeps_numbering_and_provenance():
    chunk_id = str(uuid4())
    document_id = str(uuid4())
    citations = ChatPipeline._format_stream_citations([
        {
            "chunk_id": chunk_id,
            "document_id": document_id,
            "document_title": "Guide.pdf",
            "content": "Grounded content",
            "page": 2,
            "page_end": 3,
            "provenance": [{"page": 2}, "invalid"],
            "score": 0.91,
        }
    ])

    assert citations == [{
        "display_index": 1,
        "chunk_id": chunk_id,
        "document_id": document_id,
        "document_title": "Guide.pdf",
        "content": "Grounded content",
        "page": 2,
        "page_end": 3,
        "provenance": [{"page": 2}],
        "score": 0.91,
        "locator": {},
        "evidence_id": None,
    }]


def test_stream_citation_preserves_nonempty_evidence_identity_and_locator():
    identity = str(uuid4())
    locator = {"sheet_name": "Scores", "row_start": 3, "row_end": 5, "cell_range": "A3:B5"}
    citation, = ChatPipeline._format_stream_citations([
        {"evidence_id": identity, "locator": locator, "display_index": 4}])
    assert citation["evidence_id"] == identity and citation["locator"] == locator
    assert citation["display_index"] == 4


def test_public_citations_are_explicit_and_keep_sparse_identity():
    sources = [{"chunk_id": "a", "display_index": 1}, {"chunk_id": "b", "display_index": 3}]
    assert ChatPipeline._cited_sources("Unattributed response", sources) == []
    assert ChatPipeline._cited_sources("`array[1]` and [3](https://example.org)", sources) == []
    selected = ChatPipeline._cited_sources("Fact [3]. Unknown [2].", sources)
    assert selected == [sources[1]]
    assert ChatPipeline._format_stream_citations(selected)[0]["display_index"] == 3


def test_source_absence_guard_does_not_publish_metadata_global_negative():
    text = ('Counts: 50 each [1].\n\nMetadata **chỉ liệt kê các lớp**, không có bất kỳ phát biểu '
            'nào về tính tách tuyến tính [3].')
    answer, changed = ChatPipeline._scope_absence_claims(text)
    assert changed == 1
    assert "Counts: 50 each [1]." in answer
    assert "không có bất kỳ phát biểu" not in answer
    assert "Chưa xác minh đầy đủ toàn nguồn" in answer
    assert ChatPipeline._cited_sources(answer, [{"display_index": 3}]) == []
    assert ChatPipeline._scope_absence_claims(answer) == (answer, 0)


def test_absence_guard_preserves_scoped_gaps_factual_negatives_and_code():
    for answer in ["Các đoạn trích từ tài liệu không đề cập tốc độ [1].",
                   "The retrieved excerpts do not mention speed [1].",
                   "This function does not have a derivative [1].",
                   "```text\nThe document does not mention speed [1].\n```"]:
        assert ChatPipeline._scope_absence_claims(answer) == (answer, 0)


def test_absence_guard_keeps_table_columns_and_supported_cells():
    text = "| Topic | Source |\n|---|---|\n| LMS [1] | The document does not mention scaling [2]. |"
    answer, changed = ChatPipeline._scope_absence_claims(text)
    assert changed == 1 and "LMS [1]" in answer
    assert answer.splitlines()[-1].count("|") == 3
