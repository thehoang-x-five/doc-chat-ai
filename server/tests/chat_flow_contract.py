from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def read(rel_path: str) -> str:
    return (ROOT / rel_path).read_text(encoding="utf-8")


def between(text: str, start: str, end: str) -> str:
    start_idx = text.index(start)
    end_idx = text.index(end, start_idx)
    return text[start_idx:end_idx]


def test_frontend_uses_stream_endpoint_and_no_direct_chat_endpoint():
    api_ts = read("frontend/src/lib/api.ts")
    chat_tsx = read("frontend/src/routes/Chat.tsx")

    assert "/api/v1/chat/stream" in api_ts
    assert "sendMessageStream" in api_ts
    assert "editMessageStream" in api_ts
    assert "rag_only" in api_ts
    assert "llm_only" in api_ts
    assert "image_generation_mode" in api_ts

    frontend_sources = api_ts + "\n" + chat_tsx
    assert "/api/v1/chat/direct" not in frontend_sources
    assert "/chat/direct" not in frontend_sources
    assert "chatDirect" not in frontend_sources


def test_backend_direct_endpoint_removed_from_chat_api_and_schema():
    chat_api = read("server/app/api/v1/chat.py")
    chat_schema = read("server/app/schemas/chat.py")

    assert '"/direct"' not in chat_api
    assert "direct_chat" not in chat_api
    assert "DirectChatRequest" not in chat_schema
    assert "DirectChatResponse" not in chat_schema


def test_stream_and_edit_endpoints_pass_mode_image_and_edit_user_id():
    chat_api = read("server/app/api/v1/chat.py")
    api_ts = read("frontend/src/lib/api.ts")

    assert "@router.post(" in chat_api
    assert '"/stream"' in chat_api
    assert '"/conversations/{conversation_id}/messages/{message_id}/edit"' in chat_api
    assert "user_message_id=message_id" in chat_api

    edit_block = between(api_ts, "async editMessageStream", "private async consumeChatStream")
    assert "rag_only: options.ragOnly" in edit_block
    assert "llm_only: options.llmOnly" in edit_block
    assert "image_generation_mode: options.imageGenerationMode" in edit_block
    assert "/messages/${messageId}/edit" in edit_block


def test_cache_key_is_privacy_safe_and_mode_scoped():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    cache_func = between(pipeline, "def _build_dedup_cache_query", "def _collect_output_safety_warnings")

    required_parts = [
        "guardrails",
        "policy",
        "conversation_id",
        "rag_only",
        "llm_only",
        "has_image",
        "image_generation_mode",
        "image_hash",
        "model",
        "documents",
        "tags",
        "query_hash",
    ]
    for part in required_parts:
        assert part in cache_func

    assert "sha256((query or \"\")" in cache_func
    assert "[query=" not in cache_func
    assert "{query}" not in cache_func


def test_cache_hit_runs_output_safety_before_metadata():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    cache_block = between(pipeline, "cached_metadata = dict(cached_metadata or {})", "await dedup_cache.check_and_set_processing")

    assert "_with_output_safety(cached_metadata, cached_answer)" in cache_block
    assert "StreamEventType.QUALITY_WARNING" in cache_block
    assert "yield self._metadata_event(cached_metadata)" in cache_block


def test_synthetic_graph_citation_ids_are_not_persisted_to_db():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    conversation_service = read("server/app/services/conversation/conversation_service.py")

    assert "def _filter_persistable_citations" in pipeline
    assert "UUID(int=0)" in pipeline
    assert "select(Chunk.id)" in pipeline
    assert "await self._filter_persistable_citations" in pipeline

    assert "UUID(int=0)" in conversation_service
    assert "select(Chunk.id)" in conversation_service


def test_request_and_runtime_message_metadata_fields_are_persisted():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    models = read("server/app/db/models.py")
    schemas = read("server/app/schemas/chat.py")

    assert 'message_metadata: Mapped[Optional[dict]] = mapped_column("metadata"' in models
    assert "message_metadata: Optional[Dict[str, Any]]" in schemas

    request_meta = between(pipeline, "def _build_request_metadata", "def _metadata_event")
    for field in [
        "mode",
        "rag_only",
        "llm_only",
        "image_generation_mode",
        "model_requested",
        "document_ids",
        "tags",
        "has_image",
        "image_hash",
        "image_mime_type",
        "request_source",
    ]:
        assert field in request_meta

    runtime_meta = between(pipeline, "async def _emit_saved_and_schedule_summary", "async def _create_rolling_summary_background")
    for field in [
        "mode",
        "provider",
        "model_used",
        "citations_count",
        "tool_calls",
        "quality",
        "quality_scores",
        "cache",
        "cache_hit",
        "cache_key_parts",
        "latency_ms",
        "trace_id",
        "is_image_response",
    ]:
        assert field in runtime_meta


def test_empty_document_filter_only_blocks_rag_only():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    block = between(pipeline, "empty_document_filter = document_ids is not None", "# Hash image_data")

    assert "requires_rag = rag_only and not llm_only" in block
    assert "if empty_document_filter and requires_rag" in block
    assert "if empty_document_filter:\n            document_ids = None" in block


def test_llm_only_skips_function_calling_and_uses_only_history_summary_context():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    function_block = between(pipeline, "# ④ FUNCTION CALLING", "# Initialize quality_scores")
    llm_block = between(pipeline, "# ④c LLM-ONLY MODE", "_perf(\"⑤ FULL RAG PATH")

    assert "not llm_only" in function_block
    assert "not image_generation_mode" in function_block
    assert "FunctionCallingService" in function_block

    assert "conv_service.get_messages(conversation_id, limit=10)" in llm_block
    assert "RollingSummaryService" in llm_block
    assert "top_k_old=0" in llm_block
    assert "RAGService" not in llm_block
    assert "MemoriManager" not in llm_block
    assert "GraphSearchService" not in llm_block
    assert "FunctionCallingService" not in llm_block


def test_function_registry_is_not_used_inside_chat_pipeline():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")

    forbidden_symbols = [
        "get_function_registry",
        "register_builtin_functions",
        "FunctionRegistry(",
    ]
    for symbol in forbidden_symbols:
        assert symbol not in pipeline


def test_image_generation_policy_blocks_normal_mode_and_rag_only():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    image_block = between(pipeline, "# ④ IMAGE GENERATION", "# ④c LLM-ONLY MODE")

    assert "if not image_generation_mode" in image_block
    assert "return" in image_block
    assert "if rag_only" in image_block
    assert "không hỗ trợ tạo ảnh" in image_block
    assert "get_image_generation_service" in image_block


def test_image_generation_mode_must_bypass_tool_layer_before_generation():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    function_block = between(pipeline, "# ④ FUNCTION CALLING", "# Initialize quality_scores")

    assert "FunctionCallingService" in function_block
    assert "if not llm_only" in function_block
    assert "image_generation_mode" in function_block, (
        "FunctionCallingService is only gated by llm_only. "
        "When image_generation_mode=true, a document-keyword image prompt can run tools "
        "before the image-generation branch, which violates the matrix."
    )


def test_rag_pipeline_contains_required_backbone_steps():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")

    required_symbols = [
        "_run_mandatory_rag_orchestration",
        "QueryRewriterService",
        "_retrieve_hybrid_chunks",
        "HybridRetriever",
        "get_reranker_service",
        "PromptBuilder",
        "check_faithfulness",
        "GroundingVerifier",
        "fact_checker",
        "verify_numerical_claims",
        "confidence_scorer",
        "PolicyService",
        "result_validator",
    ]
    for symbol in required_symbols:
        assert symbol in pipeline


def test_rag_only_no_good_citations_refuses_and_corrective_loop_not_for_rag_only():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")

    assert "if rag_only:" in pipeline
    assert "no_relevant_internal_sources" in pipeline
    assert "Không tìm thấy thông tin liên quan trong tài liệu nội bộ" in pipeline
    assert "faithfulness < 0.5 and not rag_only" in pipeline
    assert "not policy_result.approved and not rag_only" in pipeline
