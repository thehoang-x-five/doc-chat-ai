"""Read-only functional counterexamples for cleaner, active tokenizer and context."""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
import math
from pathlib import Path

from app.services.documents.document_cleaner import DocumentCleaner
from app.services.documents.chunking_service import ChunkingService
from app.services.core.embedding_service import EmbeddingService
from app.services.core.context_budget import ContextBudgetManager


def source_hash():
    result = hashlib.sha256()
    for path in sorted(Path("app").rglob("*.py")):
        result.update(path.as_posix().encode())
        result.update(path.read_bytes())
    return result.hexdigest()


def run(output):
    output.mkdir(exist_ok=False)
    before = source_hash()
    checks = []

    def check(name, callback, **detail):
        try:
            callback()
            checks.append({"name": name, "status": "PASS", **detail})
        except AssertionError:
            checks.append({"name": name, "status": "FAIL", **detail})

    def require(value):
        assert value

    cleaner = DocumentCleaner()
    gold = ["not equal", "0.75", "-12.5", "25%", "x <= 0", "kg"]
    blocks = [{"type": "text", "page_idx": i, "text":
               f"Repeated handbook header\nSection {i}: value is not equal to 0.75; mass -12.5 kg; ratio 25%; x <= 0.\nPage {i+1}"}
              for i in range(3)]
    cleaned, report = cleaner.clean_blocks(blocks)
    joined = "\n".join(b["text"] for b in cleaned)
    check("cleaner_preserves_negative_decimal_operator_unit", lambda: require(all(s in joined for s in gold)), report=report)
    check("cleaner_removes_only_repeated_margins", lambda: require(
        "Repeated handbook header" not in joined and all(f"Section {i}:" in joined for i in range(3))))
    table = "| Item | Value |\n| --- | --- |\n| A | -12.5 kg |\n| B | 0.75% |"
    actual_table, _ = cleaner.clean_text(table, preserve_table=True)
    check("cleaner_keeps_table_numbers_and_boundaries", lambda: require(actual_table == table))

    embedding = EmbeddingService()
    assert embedding.provider == "sentence-transformers", "No remote tokenizer/model request is allowed"
    tokenize, detokenize, name = embedding.get_tokenizer_functions()
    maximum = embedding.get_max_input_tokens()
    model_info = embedding.get_model_info()
    model = embedding._get_st_model(model_info)
    config = model._first_module().auto_model.config
    vector, vector_info = embedding.embed_text("Synthetic acceptance tokenizer and dimension check.")
    check("runtime_embedding_identity_revision_and_dimension", lambda: require(
        bool(getattr(config, "_commit_hash", None))
        and len(vector) == model.get_sentence_embedding_dimension() == vector_info.dimension
        and all(math.isfinite(value) for value in vector)),
        provider=model_info.provider, model=model_info.name, revision=getattr(config, "_commit_hash", None),
        tokenizer_class=type(model._first_module().tokenizer).__name__, tokenizer=name,
        vector_dimension=len(vector), native_dimension=model.get_sentence_embedding_dimension(),
        max_input_tokens=maximum, local_embedding_queries=1)
    size = min(128, maximum)
    chunker = ChunkingService(chunk_size=size, chunk_overlap=16, min_chunk_size=8,
                              tokenizer=tokenize, detokenizer=detokenize, tokenizer_name=name)
    sentences = [f"Section number {i} states that the measured mass is {i}.75 kg and never zero." for i in range(45)]
    source = " ".join(sentences)
    chunks = chunker.chunk_content_list([{"type": "text", "text": source, "page_idx": 0, "parser": "fixture"}])
    counts = [c.token_count for c in chunks]
    packed = " ".join(c.content for c in chunks)
    markers = [f"{i}.75" for i in range(45)]
    stats = {"chunk_count": len(chunks), "minimum": min(counts), "maximum": max(counts),
             "median": statistics.median(counts), "mean": statistics.mean(counts),
             "budget": size, "model_max_tokens": maximum, "tokenizer": name,
             "source_tokens": len(tokenize(source)), "chunk_tokens_sum": sum(counts),
             "gold_markers": len(markers), "found_markers": sum(m in packed for m in markers),
             "source_sha256": hashlib.sha256(source.encode()).hexdigest()}
    check("active_tokenizer_budget_and_coverage", lambda: require(
        all(c.token_count == len(tokenize(c.content)) <= size for c in chunks)
        and all(m in packed for m in markers)), stats=stats)
    check("chunk_tokenizer_provenance", lambda: require(
        all(c.metadata.source_metadata["tokenizer"] == name for c in chunks)))
    body = "| Marker | Amount |\n| --- | --- |\n" + "\n".join(
        f"| row{i} | -{i}.75 kg |" for i in range(30))
    tables = chunker.chunk_content_list([{"type": "table", "table_caption": "Measured values",
        "table_body": body, "page_idx": 2, "source_metadata": {"sheet": "Measurements", "cell_range": "A1:B31"},
        "block_id": "gold-table", "parser": "fixture"}])
    rendered = "\n".join(c.content for c in tables)
    check("table_rows_headers_numbers_and_sheet_survive", lambda: require(
        len(tables) > 1 and all("| Marker | Amount |" in c.content for c in tables)
        and all(f"row{i}" in rendered and f"-{i}.75" in rendered for i in range(30))
        and all(c.metadata.source_metadata.get("sheet") == "Measurements"
                and c.metadata.source_metadata.get("cell_range") == "A1:B31" for c in tables)),
        chunks=len(tables), maximum=max(c.token_count for c in tables))
    ordered = cleaner.media_segments("[00:02] First segment\n[00:07] Second segment\n[00:11] Third segment")
    check("ordered_media_segment_boundaries", lambda: require(
        [b["timestamp_start"] for b in ordered] == [2, 7, 11]
        and [b.get("timestamp_end") for b in ordered] == [7, 11, None]))
    audio_chunks = chunker.chunk_content_list(ordered)
    check("audio_chunks_keep_segment_start_and_end", lambda: require(
        len(audio_chunks) == 3
        and [c.metadata.timestamp_start for c in audio_chunks] == [2, 7, 11]
        and [c.metadata.timestamp_end for c in audio_chunks] == [7, 11, None]))
    rejected = False
    try:
        reversed_segments = cleaner.media_segments("[00:07] First segment\n[00:02] Earlier segment")
    except ValueError:
        rejected = True
        reversed_segments = []
    check("reversed_media_never_publishes_negative_duration", lambda: require(all(
        b.get("timestamp_end") is None or b["timestamp_end"] >= b["timestamp_start"] for b in reversed_segments)),
        segments=reversed_segments, rejected_before_publication=rejected)
    # A request dominated by its query must not receive an independent chunk allocation.
    context = ContextBudgetManager(max_tokens=8000)
    query = "q" * 28000
    allocation = context.allocate_context(query, [], ["e" * 12000], [])
    check("context_respects_query_plus_reserved_prompt_budget", lambda: require(
        allocation.total_tokens + context._estimate_tokens(query) + 500 <= 8000),
        allocated_tokens=allocation.total_tokens, query_tokens=context._estimate_tokens(query), reserved_prompt_tokens=500)
    after = source_hash()
    result = {"source_before": before, "source_after": after, "source_stable": before == after,
              "passed": before == after and all(c["status"] == "PASS" for c in checks), "checks": checks,
              "scope": "Actual cleaner/chunker with configured locally cached embedding tokenizer and one local embedding query. Synthetic golden inputs and counterexamples; no upload, cloud provider, UI locator or scientific quality claim."}
    (output / "probe.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"checks": len(checks), "failed": [c["name"] for c in checks if c["status"] == "FAIL"]}))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    raise SystemExit(run(parser.parse_args().output_dir))
