"""Offline source probes, not an end-to-end inference or retrieval benchmark."""

import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
from types import SimpleNamespace
from typing import Dict, Generator, List, Optional, Tuple

ROOT = Path(r"C:\Users\THINKPAD\Documents\GitHub\Multimodal-Video-RAG")
RESULTS = []


class QuietLog:
    def __getattr__(self, name):
        return lambda *args, **kwargs: None


def source_class(relative, name, **extra):
    """Execute the exact class body without imports/model constructors or I/O setup."""
    path = ROOT / relative
    tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
    body = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == name)
    namespace = {
        "Dict": Dict, "List": List, "Optional": Optional, "Generator": Generator,
        "Tuple": Tuple, "Path": Path, "re": re, "json": json,
        "log": QuietLog(),
        "settings": SimpleNamespace(
            chunk_size=512, chunk_overlap=1, verbose_logging=False,
            top_k_retrieval=5, similarity_threshold=0.7,
        ),
        **extra,
    }
    exec(compile(ast.Module(body=[body], type_ignores=[]), str(path), "exec"), namespace)
    return namespace[name]


def record(name, observed, detail):
    assert observed, (name, detail)
    RESULTS.append({"probe": name, "confirmed": True, "detail": detail})


files = sorted([*ROOT.glob("src/**/*.py"), *ROOT.glob("app/**/*.py"), *ROOT.glob("scripts/**/*.py")])
for path in files:
    compile(path.read_text(encoding="utf-8-sig"), str(path), "exec")
record("python_compile", True, {"files": len(files), "meaning": "syntax only"})

try:
    json.loads((ROOT / "tests/test_queries.json").read_text(encoding="utf-8"))
except json.JSONDecodeError as exc:
    record("query_fixture_is_invalid_json", True, {"line": exc.lineno, "error": exc.msg})
else:
    raise AssertionError("Expected documented JSON fixture failure")

spec = importlib.util.spec_from_file_location("review_source_schemas", ROOT / "src/vector_store/schemas.py")
schemas = importlib.util.module_from_spec(spec)
spec.loader.exec_module(schemas)
Frame = schemas.FrameDocument
Slide = schemas.SlideDocument
Text = schemas.TextChunk
Retriever = source_class("src/agent/tools.py", "MultimodalRetriever", CLIPEmbedder=object, TextEmbedder=object, MultimodalVectorStore=object, ModalityType=schemas.ModalityType)

for cls, kwargs, field in [
    (Frame, {"frame_path": "frame.jpg", "frame_id": 1}, "frame_path"),
    (Slide, {"slide_path": "slide.jpg", "slide_id": 1, "ocr_text": "equation"}, "slide_path"),
]:
    doc = cls(id="item", lecture_id="lecture", content="text", timestamp=0, timestamp_end=5, **kwargs)
    converted = Retriever._result_to_dict(schemas.RetrievalResult(document=doc, score=0.8, rank=0))
    record(f"adapter_drops_{field}", field not in converted["payload"], converted)

record("schema_milvus_insert_mismatch", "chunk_index" not in Text.model_fields and "embedding" not in Text.model_fields, {"missing": ["chunk_index", "embedding"]})

milvus_tree = ast.parse((ROOT / "src/vector_store/milvus_client.py").read_text(encoding="utf-8"))
milvus_class = next(n for n in milvus_tree.body if isinstance(n, ast.ClassDef))
record("milvus_missing_temporal_method", not any(getattr(n, "name", "") == "get_temporal_context" for n in milvus_class.body), "TemporalRetriever and CrossModalLinker call an absent adapter method")

Linker = source_class("src/agent/tools.py", "CrossModalLinker", MultimodalVectorStore=object, ModalityType=schemas.ModalityType)
calls = []
store = SimpleNamespace(get_temporal_context=lambda **kw: calls.append(kw) or [{"id": "match"}])
linked = Linker(store).link_text_to_visual({"payload": {"timestamp": 0.0, "lecture_id": "lecture"}})
record("zero_timestamp_rejected", linked is None and not calls, "0.0 seconds never reaches temporal lookup")

Transcriber = source_class("src/preprocessing/transcription.py", "AudioTranscriber")
transcriber = Transcriber.__new__(Transcriber)
chunks = transcriber.create_text_chunks({"segments": [
    {"start": 0, "end": 5, "text": "alpha beta"},
    {"start": 10, "end": 15, "text": "gamma delta"},
]}, chunk_size=4, overlap=1)
record("chunk_start_loses_first_segment", chunks[0]["text"] == "alpha beta gamma delta" and chunks[0]["start"] == 10, chunks)

Agent = source_class("src/agent/graph.py", "MultimodalRAGAgent", ModalityType=schemas.ModalityType,
    QUERY_ANALYSIS_PROMPT="Analyze {query}", SYNTHESIS_PROMPT="{query}|{text_results}|{visual_results}|{slide_results}|{visual_analysis}")
agent = Agent.__new__(Agent)


def provider_failure(*args, **kwargs):
    raise RuntimeError("simulated provider connection failure")


agent.llm = SimpleNamespace(generate=provider_failure)
try:
    agent._analyze_query("question")
except UnboundLocalError as exc:
    record("analysis_fallback_unbound_response", True, str(exc))
else:
    raise AssertionError("Provider exception did not reproduce unbound response")

agent.llm = SimpleNamespace(generate=lambda *a, **kw: '{"modalities":["text"],"temporal":"false"}')
parsed = agent._analyze_query("question")
record("analysis_does_not_validate_boolean", parsed["temporal"] == "false" and bool(parsed["temporal"]), parsed)

agent = Agent.__new__(Agent)
agent.chat_history = []
agent.query_enhancer = SimpleNamespace(enhance_query=lambda q: (q, []))
agent.reranker = SimpleNamespace(rerank_multimodal=lambda q, data, **kw: data)
agent._analyze_query = lambda q: {"modalities": [], "temporal": True, "cross_modal": True}
agent._retrieve_multimodal = lambda *args: {"text": [], "visual": [], "slides": []}
agent._synthesize_answer = lambda *args: "stub answer"
agent._format_sources = lambda data: []
visited = []
agent._apply_temporal_reasoning = lambda data: visited.append("temporal") or data
agent._link_cross_modal = lambda data: visited.append("cross_modal") or data
agent.query("question", stream=False)
sync_visited = list(visited)
visited.clear()
list(agent.query("question", stream=True))
record("streaming_skips_temporal_and_links", sync_visited == ["temporal", "cross_modal"] and visited == [], {"sync": sync_visited, "stream": visited})
record("streaming_does_not_update_history", len(agent.chat_history) == 1, {"after_two_requests": len(agent.chat_history)})

agent = Agent.__new__(Agent)
prompts = []
agent.llm = SimpleNamespace(generate=lambda prompt, **kwargs: prompts.append(prompt) or "answer")
agent._synthesize_answer("question", {
    "text": [{"payload": {"content": "actual excerpt", "timestamp": 1}}],
    "temporal_order": [{"sentinel": "TEMPORAL_ONLY_SENTINEL"}],
    "cross_modal_links": [{"sentinel": "LINK_ONLY_SENTINEL"}],
})
record("synthesis_ignores_temporal_and_link_outputs", "TEMPORAL_ONLY_SENTINEL" not in prompts[0] and "LINK_ONLY_SENTINEL" not in prompts[0], "Dedicated temporal/link outputs do not enter the synthesis prompt")

Reranker = source_class("src/utils/reranker.py", "SimpleReranker")
reranker = Reranker.__new__(Reranker)
reranker.model = SimpleNamespace(predict=lambda pairs: [-10.0])
singleton = reranker._rerank_with_cross_encoder("question", [{"payload": {"content": "some text"}}])
record("single_cross_encoder_result_gets_zero", singleton[0]["rerank_score"] == 0, singleton)
relative = reranker._rerank_simple("different", [{"score": 0.01, "payload": {"content": "unrelated material with no matching query words"}}])
record("weak_single_result_normalized_to_one", relative[0]["rerank_score"] == 1, relative)

retriever = Retriever.__new__(Retriever)
captured = []
retriever.text_embedder = SimpleNamespace(embed_query=lambda q: [1, 2, 3])
retriever.clip_embedder = SimpleNamespace(embed_text=lambda q: [1, 2])
retriever.vector_store = SimpleNamespace(search_slides=lambda **kwargs: captured.append(kwargs) or [])
retriever.retrieve_slides("question", search_mode="text")
record("text_slide_query_sent_to_visual_index", captured[0]["embedding_type"] == "visual" and len(captured[0]["query_embedding"]) == 3, captured)

source = (ROOT / "src/agent/graph.py").read_text(encoding="utf-8")
index_source = (ROOT / "scripts/build_index.py").read_text(encoding="utf-8")
record("index_query_backend_drift", "from ..vector_store.milvus_client" in source and "from src.vector_store.qdrant_client" in index_source, "Default index script writes Qdrant; active query pipeline reads Milvus")
record("no_langgraph_runtime_in_agent", "langgraph" not in source.lower() and "StateGraph" not in source, "Sequential Python orchestration, not the README's LangGraph state graph")

output = {
    "kind": "offline source-method probes with doubles, not E2E",
    "repository": str(ROOT),
    "confirmed_probes": len(RESULTS),
    "source_hashes": {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files},
    "results": RESULTS,
}
destination = Path(__file__).with_name("multimodal_video_rag_probes_20261101.json")
destination.write_text(json.dumps(output, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(output, ensure_ascii=True, indent=2))
