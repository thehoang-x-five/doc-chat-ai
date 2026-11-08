from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.services.rag_patterns.pipeline.utils import insert_text_content


class Store:
    def __init__(self):
        self.rows = {}
        self.index_done_callback = AsyncMock()

    async def get_by_id(self, key):
        return self.rows.get(key)

    async def get_by_ids(self, keys):
        return [self.rows.get(key) for key in keys]

    async def upsert(self, rows):
        self.rows.update(rows)


class SourceScopedSDK:
    def __init__(self):
        self.doc_status, self.full_docs, self.text_chunks = Store(), Store(), Store()
        self.chunk_token_size, self.chunk_overlap_token_size = 1200, 100
        self.tokenizer = object()
        self.chunking_func = lambda tokenizer, text, *args: [{"content": part} for part in text.split("\n\n")]
        self.ainsert = AsyncMock()
        self.fail = False

    async def ainsert_custom_chunks(self, text, chunks, doc_id):
        if self.fail:
            raise RuntimeError("labelled extraction failure")
        chunk_ids = [f"{doc_id}:chunk:{index}" for index in range(len(chunks))]
        await self.text_chunks.upsert({key: {"content": value, "full_doc_id": doc_id, "file_path": "unknown_source"}
                                      for key, value in zip(chunk_ids, chunks)})
        await self.full_docs.upsert({doc_id: {"content": text}})
        await self.doc_status.upsert({doc_id: {"status": "processed", "chunks_list": chunk_ids}})


@pytest.mark.asyncio
async def test_identical_text_in_two_explicit_sources_keeps_both_identities_and_paths():
    sdk = SourceScopedSDK()
    text = "Alfa has 3 steps.\n\nThe rate is 0.25."
    for doc_id in ("version-a:job-a", "version-b:job-b"):
        await insert_text_content(sdk, text, ids=doc_id, file_paths=f"workspace/{doc_id}")
    assert set(sdk.doc_status.rows) == {"version-a:job-a", "version-b:job-b"}
    assert len(sdk.text_chunks.rows) == 4
    for key, row in sdk.text_chunks.rows.items():
        assert row["file_path"] == "workspace/" + row["full_doc_id"]
        assert row["content"] in text
    assert all(row["content"] == text for row in sdk.full_docs.rows.values())
    sdk.ainsert.assert_not_awaited()
    # Deleting one document's chunks cannot delete the identical second source.
    for key in sdk.doc_status.rows["version-a:job-a"]["chunks_list"]:
        sdk.text_chunks.rows.pop(key)
    assert {row["full_doc_id"] for row in sdk.text_chunks.rows.values()} == {"version-b:job-b"}


@pytest.mark.asyncio
async def test_explicit_source_preserves_chunker_configuration_and_async_chunker():
    sdk = SourceScopedSDK()
    sdk.chunking_func = AsyncMock(return_value=[{"content": "Unchanged source"}])
    await insert_text_content(sdk, "Unchanged source", "\n", True, "doc-a", "path/a")
    sdk.chunking_func.assert_awaited_once_with(sdk.tokenizer, "Unchanged source", "\n", True, 100, 1200)


@pytest.mark.asyncio
@pytest.mark.parametrize("ids,paths", [(["a", "b"], ["p"]), (["a", "a"], ["p", "q"])])
async def test_explicit_sources_reject_misaligned_or_duplicate_identity(ids, paths):
    sdk = SourceScopedSDK()
    with pytest.raises(ValueError, match="aligned"):
        await insert_text_content(sdk, ["A", "B"], ids=ids, file_paths=paths)
    assert not sdk.doc_status.rows


@pytest.mark.asyncio
async def test_failed_graph_insert_is_not_reported_as_success():
    sdk = SourceScopedSDK()
    sdk.fail = True
    with pytest.raises(RuntimeError, match="extraction"):
        await insert_text_content(sdk, "Source", ids="doc-a", file_paths="path/a")
    assert not sdk.doc_status.rows


@pytest.mark.asyncio
async def test_legacy_sdk_and_content_identity_keep_existing_raw_path():
    sdk = SimpleNamespace(ainsert=AsyncMock())
    await insert_text_content(sdk, "Source", ids="legacy-id", file_paths="source.pdf")
    sdk.ainsert.assert_awaited_once()
    current = SourceScopedSDK()
    await insert_text_content(current, "Source")
    current.ainsert.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["failed", "foreign_chunk", "missing_chunk", "empty"])
async def test_incomplete_graph_provenance_fails_closed(failure):
    sdk = SourceScopedSDK()
    original = sdk.ainsert_custom_chunks

    async def invalid_insert(text, chunks, doc_id):
        await original(text, chunks, doc_id)
        if failure == "failed":
            sdk.doc_status.rows[doc_id]["status"] = "failed"
        elif failure == "foreign_chunk":
            next(iter(sdk.text_chunks.rows.values()))["full_doc_id"] = "foreign"
        elif failure == "missing_chunk":
            sdk.text_chunks.rows.clear()
        else:
            sdk.doc_status.rows[doc_id]["chunks_list"] = []

    sdk.ainsert_custom_chunks = invalid_insert
    with pytest.raises(RuntimeError):
        await insert_text_content(sdk, "Source", ids="doc-a", file_paths="path/a")


@pytest.mark.asyncio
async def test_actual_lightrag_sdk_preserves_duplicate_sources_and_delete_isolation(tmp_path):
    """Real SDK/storage; embeddings and entity extraction are labelled doubles."""
    import numpy as np
    from lightrag import LightRAG
    from lightrag.kg.shared_storage import initialize_pipeline_status
    from lightrag.utils import EmbeddingFunc

    async def embed(texts):
        return np.ones((len(texts), 16), dtype=np.float32)

    async def extract(*args, **kwargs):
        return "<|COMPLETE|>"

    tokenizer = SimpleNamespace(encode=lambda text: list(text.encode()),
                                decode=lambda values: bytes(values).decode(errors="replace"))
    sdk = LightRAG(working_dir=str(tmp_path), workspace="identity-" + uuid4().hex,
        tokenizer=tokenizer, llm_model_func=extract, entity_extract_max_gleaning=0,
        embedding_func=EmbeddingFunc(embedding_dim=16, func=embed, model_name="labelled-test-double"))
    await sdk.initialize_storages()
    await initialize_pipeline_status(workspace=sdk.workspace)
    try:
        text = "Alfa has three steps. The rate is 0.25."
        await insert_text_content(sdk, text, ids="document-a", file_paths="workspace/document-a")
        await insert_text_content(sdk, text, ids="document-b", file_paths="workspace/document-b")
        a = await sdk.doc_status.get_by_id("document-a")
        b = await sdk.doc_status.get_by_id("document-b")
        assert a["chunks_list"] and b["chunks_list"]
        assert set(a["chunks_list"]).isdisjoint(b["chunks_list"])
        for doc_id, row in (("document-a", a), ("document-b", b)):
            assert row["file_path"] == "workspace/" + doc_id
            chunks = await sdk.text_chunks.get_by_ids(row["chunks_list"])
            assert all(c["full_doc_id"] == doc_id and c["file_path"] == row["file_path"] for c in chunks)
            assert (await sdk.full_docs.get_by_id(doc_id))["content"] == text
        await sdk.adelete_by_doc_id("document-a")
        assert await sdk.doc_status.get_by_id("document-a") is None
        assert (await sdk.doc_status.get_by_id("document-b"))["chunks_list"] == b["chunks_list"]
        assert all(await sdk.text_chunks.get_by_ids(b["chunks_list"]))
    finally:
        await sdk.finalize_storages()
