import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def read(rel_path: str) -> str:
    return (ROOT / rel_path).read_text(encoding="utf-8")


def between(text: str, start: str, end: str) -> str:
    start_idx = text.index(start)
    end_idx = text.index(end, start_idx)
    return text[start_idx:end_idx]


def source_policy_values(expression: ast.expr) -> tuple[bool, bool]:
    compiled = compile(ast.Expression(body=expression), "<chat-source-policy>", "eval")
    return tuple(eval(compiled, {"__builtins__": {}}, {"source_constraint": constraint})
                 for constraint in (None, "source_only"))


def test_frontend_uses_stream_endpoint_and_no_direct_chat_endpoint():
    api_ts = read("fe/src/lib/api.ts")
    chat_tsx = read("fe/src/routes/Chat.tsx")

    assert "/api/v1/chat/stream" in api_ts
    assert "sendMessageStream" in api_ts
    assert "editMessageStream" in api_ts
    assert "rag_only" not in api_ts
    assert "llm_only" not in api_ts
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
    api_ts = read("fe/src/lib/api.ts")

    assert "@router.post(" in chat_api
    assert '"/stream"' in chat_api
    assert '"/conversations/{conversation_id}/messages/{message_id}/edit"' in chat_api
    assert "user_message_id=message_id" in chat_api

    edit_block = between(api_ts, "async editMessageStream", "private async consumeChatStream")
    assert "ragOnly" not in edit_block
    assert "llmOnly" not in edit_block
    assert "image_generation_mode: options.imageGenerationMode" in edit_block
    assert "/messages/${messageId}/edit" in edit_block


def test_cache_key_is_privacy_safe_and_mode_scoped():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    cache_func = between(pipeline, "def _build_dedup_cache_query", "def _collect_output_safety_warnings")

    required_parts = [
        "guardrails",
        "policy",
        "conversation_id",
        "has_image",
        "image_generation_mode",
        "image_hash",
        "model",
        "documents",
        "query_hash",
    ]
    for part in required_parts:
        assert part in cache_func

    assert "sha256((query or \"\")" in cache_func
    assert "[query=" not in cache_func
    assert "{query}" not in cache_func


def test_cache_hit_runs_output_safety_before_metadata():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    cache_block = between(pipeline, "cached_metadata = dict(cached_metadata or {})", "# ② PRE-STREAM INPUT GUARDRAILS")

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
        "image_generation_mode",
        "model_requested",
        "document_ids",
        "has_image",
        "image_hash",
        "image_mime_type",
        "request_source",
    ]:
        assert field in request_meta

    runtime_meta = between(
        pipeline,
        "async def _emit_saved_and_schedule_summary",
        "def _build_dedup_cache_query",
    )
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


def test_empty_document_filter_uses_existing_hybrid_normalization():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    block = between(pipeline, "empty_document_filter = document_ids is not None", "# Hash image_data")

    assert "requires_rag" not in block
    assert "if empty_document_filter:\n            document_ids = None" in block


def test_safe_chitchat_does_not_fall_through_to_retrieval():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    intent_block = between(pipeline, "# ③ INTENT DETECTION", "# ④ FUNCTION CALLING")

    assert "direct_non_llm_chitchat" in intent_block
    assert "intent_result.intent == QueryIntent.CHITCHAT" in intent_block
    assert "bool(intent_result.direct_response)" in intent_block
    assert "if direct_greeting or direct_non_llm_chitchat" in intent_block
    assert 'return' in intent_block


def test_unified_chat_keeps_tools_and_conversation_context():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    function_block = between(pipeline, "# ④ FUNCTION CALLING", "# Initialize quality_scores")

    assert "self._should_run_tools(" in function_block
    assert "image_generation_mode=image_generation_mode" in function_block
    assert "FunctionCallingService" in function_block

    assert "conv_service.get_messages(" in pipeline
    assert "before_id=user_message_id" in pipeline
    assert "RollingSummaryService" in pipeline
    assert "LLM-ONLY MODE" not in pipeline


def test_function_registry_is_not_used_inside_chat_pipeline():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")

    forbidden_symbols = [
        "get_function_registry",
        "register_builtin_functions",
        "FunctionRegistry(",
    ]
    for symbol in forbidden_symbols:
        assert symbol not in pipeline


def test_image_generation_requires_explicit_opt_in():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    image_block = between(pipeline, "# ④ IMAGE GENERATION", '_perf("⑤ FULL RAG PATH')

    assert "if not image_generation_mode" in image_block
    assert "return" in image_block
    assert "get_image_generation_service" in image_block


def test_image_generation_mode_must_bypass_tool_layer_before_generation():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    function_block = between(pipeline, "# ④ FUNCTION CALLING", "# Initialize quality_scores")

    assert "FunctionCallingService" in function_block
    assert "if self._should_run_tools(" in function_block
    assert "image_generation_mode=image_generation_mode" in function_block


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
        "EvidenceFirstRAGOrchestrator",
        "EvidenceBundle",
        "processing_evidence",
        "self._turn_executor(manager=ai_manager).completion_stream",
    ]
    for symbol in required_symbols:
        assert symbol in pipeline
    runtime = read("server/app/services/conversation/turn_runtime.py")
    assert "self.manager().stream_chat_completion" in runtime
    assert "user_id=str(self.scope.user_id)" in runtime
    prompt_call = next(node for node in ast.walk(ast.parse(pipeline))
                       if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                       and node.func.attr == "build_rag_prompt")
    policy = next(keyword.value for keyword in prompt_call.keywords if keyword.arg == "allow_general_knowledge")
    assert source_policy_values(policy) == (True, False)


def test_evidence_first_rag_avoids_normal_path_intermediate_llm_calls():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    contracts = read("server/app/services/rag_patterns/contracts.py")
    evidence_orchestrator = read(
        "server/app/services/rag_patterns/orchestration/evidence_first.py"
    )

    rewrite_block = between(
        pipeline,
        "# ⑥0 QUERY REWRITE",
        '_perf("⑥ RAG PIPELINE',
    )
    assert 'orchestration_mode != "evidence_first"' in rewrite_block
    assert '"on_demand_after_weak_evidence"' in rewrite_block

    assert "class RAGExecutionPlan" in contracts
    assert "class EvidenceBundle" in contracts
    assert "class PatternResult" in contracts
    assert '"internal_llm_calls": 0' in evidence_orchestrator
    assert "generate_completion" not in evidence_orchestrator


def test_rag_citations_use_one_persisted_display_order_end_to_end():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")
    models = read("server/app/db/models.py")
    chat_api = read("server/app/api/v1/chat.py")
    parser = read("fe/src/utils/citationParser.ts")
    modal = read("fe/src/components/chat/CitationModal.tsx")

    assert 'citation["display_index"] = display_index' in pipeline
    assert 'f"[Source {display_index}]' in pipeline
    assert '"display_index": citation.get("display_index") or display_index' in pipeline
    source_filter_block = between(
        pipeline,
        "# Numbered sources must be real DB chunks",
        "if exact_tool_context and raw_citations:",
    )
    assert "await self._filter_persistable_citations" in source_filter_block
    assert "self._relevant_citations(raw_citations" in source_filter_block
    assert "self._turn_executor(manager=ai_manager).completion_stream" in pipeline
    assert "self.manager().stream_chat_completion" in read("server/app/services/conversation/turn_runtime.py")
    assert "rag_service.query_stream" not in pipeline
    assert "orchestration_prebuilt_answer or" not in pipeline

    assert "position: Mapped[int]" in models
    assert "order_by=lambda: (Citation.position" in models
    assert "display_index=c.position or position" in chat_api

    assert "citations[(num - 1) %" not in parser
    assert "validNumbers" in parser
    assert "canonicalizeCitationOrder" in parser
    assert "oldToNew.size + 1" in parser
    assert "const selectedChunk = citation.citationData" in modal


def test_unified_chat_preserves_corrective_and_general_knowledge_attribution():
    pipeline = read("server/app/services/conversation/chat_pipeline.py")

    assert "rag_only" not in pipeline
    assert "llm_only" not in pipeline
    assert "faithfulness < 0.5" in pipeline
    assert "and not hybrid_external_section_used" in pipeline
    metadata_values = [value for node in ast.walk(ast.parse(pipeline)) if isinstance(node, ast.Dict)
                       for key, value in zip(node.keys, node.values)
                       if isinstance(key, ast.Constant) and key.value == "allow_general_knowledge"]
    assert metadata_values
    assert all(source_policy_values(value) == (True, False) for value in metadata_values)
    assert 'not policy_result.approved' in pipeline
    assert '"allow_general_knowledge", False' in pipeline


def test_main_sse_stream_owns_database_session_for_generator_lifetime():
    chat_api = read("server/app/api/v1/chat.py")
    stream_block = between(
        chat_api,
        "async def stream_query(",
        '@router.get(\n    "/workspace/{workspace_id}/images"',
    )

    assert "async with AsyncSessionLocal() as stream_db:" in stream_block
    assert "pipeline = ChatPipeline(stream_db)" in stream_block
    assert "pipeline = ChatPipeline(db)" not in stream_block


def test_edit_sse_stream_owns_database_session_for_generator_lifetime():
    chat_api = read("server/app/api/v1/chat.py")
    edit_block = between(
        chat_api,
        "async def edit_message_and_reprocess(",
        '@router.post(\n    "/conversations/{conversation_id}/messages"',
    )

    assert "edit_db = AsyncSessionLocal()" in edit_block
    assert "pipeline = ChatPipeline(edit_db)" in edit_block
    assert "await edit_db.close()" in edit_block
    assert "with anyio.CancelScope(shield=True):" in edit_block
    assert "persistence_started = bool(" in edit_block
    assert "pipeline = ChatPipeline(db)" not in edit_block


def test_database_dependency_shields_connection_close_on_stream_disconnect():
    session_source = read("server/app/db/session.py")

    assert "with anyio.CancelScope(shield=True):" in session_source
    assert "await session.close()" in session_source


def test_agent_workflow_terminalizes_async_generator_close():
    workflow_source = read("server/app/services/agentic/workflow_engine.py")

    assert "except (asyncio.CancelledError, GeneratorExit):" in workflow_source
    assert 'error_code="CLIENT_CANCELLED"' in workflow_source
