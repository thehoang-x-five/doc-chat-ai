"""Real PostgreSQL index publication/fault boundaries; storage/model are doubles."""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from sqlalchemy import event, func, select

from app.core.config import settings
from app.db.models import Chunk, Document, DocumentVersion, Job, User, Workspace, WorkspaceUser
from app.db.session import async_engine
from app.queue.tasks import index as index_task
from evaluation.runner import _source_fingerprint


class SyntheticRetry(Exception):
    pass


class FixtureStorage:
    def download(self, key):
        if key.endswith("structured.json"):
            return json.dumps({"content_list": [{"type": "text", "page_idx": i, "text": (word + " ") * 90}
                for i, word in enumerate(("alpha", "beta", "gamma"))]}).encode()
        return b"alpha beta gamma " * 90


class FixtureEmbedding:
    def __init__(self, fail=False):
        self.fail = fail

    def get_tokenizer_functions(self):
        return str.split, lambda tokens: " ".join(tokens), "synthetic-word-tokenizer"

    def get_max_input_tokens(self):
        return 128

    def embed_batch(self, texts):
        return ([] if self.fail else [[0.01] * 768 for _ in texts],
                SimpleNamespace(provider="fixture", name="fixture", dimension=768))


def run(output):
    assert async_engine.url.database == "thedocai_acceptance_20261024_r1"
    output.mkdir(exist_ok=False)
    before = _source_fingerprint()
    checks, error = [], None
    factory = index_task._make_sync_session()
    owner, wid = uuid4(), uuid4()

    def record(name, passed, cases, **facts):
        checks.append(dict(name=name, passed=bool(passed), case_ids=cases, **facts))
        print(name + ": " + ("PASS" if passed else "FAIL"), flush=True)

    def seed(prior=False):
        did, version_id, jid = uuid4(), uuid4(), uuid4()
        old_id, old_chunk = uuid4(), uuid4()
        with factory() as db:
            db.add(Document(id=did, workspace_id=wid, created_by=owner, source="upload", doc_type="txt",
                            title="Synthetic index transaction fixture", status="READY_BASIC" if prior else "INDEXING"))
            db.flush()
            if prior:
                db.add(DocumentVersion(id=old_id, document_id=did, version=1, original_file_key="fixture/old.txt", mime_type="text/plain"))
                db.flush()
                db.add(Chunk(id=old_chunk, document_version_id=old_id, chunk_index=0, content="Unchanged old published source",
                             token_count=5, hash="original", chunk_type="text"))
            db.add(DocumentVersion(id=version_id, document_id=did, version=2 if prior else 1,
                original_file_key="fixture/source.txt", extracted_text_key="fixture/text.txt", structured_json_key="fixture/structured.json", mime_type="text/plain"))
            db.flush()
            db.add(Job(id=jid, workspace_id=wid, created_by=owner, document_version_id=version_id, type="INDEX", status="QUEUED"))
            db.commit()
        return did, version_id, jid, old_chunk

    def execute(jid, version):
        index_task.process_index.push_request(retries=3)
        try:
            return index_task.process_index.run(str(jid), str(version), {"chunk_size": 64, "chunk_overlap": 0})
        finally:
            index_task.process_index.pop_request()

    try:
        with factory() as db:
            db.add(User(id=owner, email=f"index-contract-{owner}@example.com", password_hash="unusable", full_name="Index fixture"))
            db.flush()
            db.add(Workspace(id=wid, owner_id=owner, name="to255 isolated index faults"))
            db.flush()
            db.add(WorkspaceUser(workspace_id=wid, user_id=owner, role="OWNER"))
            db.commit()
        with patch.object(settings, "ENABLE_NATIVE_MULTIMODAL_RAG", False), patch.object(settings, "STRICT_NEO4J", False), \
                patch("app.storage.object_store.ObjectStore", FixtureStorage), \
                patch.object(index_task.process_index, "retry", side_effect=SyntheticRetry("Labelled retry, never delivered")):
            for mode in ("cardinality", "second_insert"):
                did, version, jid, old = seed(prior=mode == "second_insert")
                inserts = []
                writes_inside_failure = []

                def stop_second(_mapper, connection, row):
                    if row.document_version_id == version:
                        inserts.append(row.id)
                        if len(inserts) == 2:
                            connection.execute(Chunk.__table__.insert().values(id=uuid4(), document_version_id=version,
                                chunk_index=99999, content="Injected transaction-only marker", token_count=4,
                                hash="transaction-marker", chunk_type="text"))
                            writes_inside_failure.append(connection.scalar(select(func.count()).select_from(Chunk).where(Chunk.document_version_id == version)))
                            raise RuntimeError("Labelled second chunk failure")

                if mode == "second_insert":
                    event.listen(Chunk, "before_insert", stop_second)
                try:
                    with patch("app.services.core.embedding_service.get_embedding_service", return_value=FixtureEmbedding(mode == "cardinality")):
                        try:
                            execute(jid, version)
                        except SyntheticRetry:
                            pass
                finally:
                    if mode == "second_insert":
                        event.remove(Chunk, "before_insert", stop_second)
                with factory() as db:
                    doc, job = db.get(Document, did), db.get(Job, jid)
                    count = db.scalar(select(func.count()).select_from(Chunk).where(Chunk.document_version_id == version))
                    record(mode + "_does_not_publish_partial_chunks", count == 0 and job.status == "ERROR"
                        and doc.status == ("READY_BASIC" if mode == "second_insert" else "FAILED"), ["INDEX-03", "PIPE-18"])
                    if mode == "second_insert":
                        record("failed_reindex_keeps_old_chunk_identity", db.get(Chunk, old).content == "Unchanged old published source"
                               and len(inserts) == 2 and writes_inside_failure == [1], ["INDEX-03", "PIPE-15"],
                               in_transaction_insert_observed=True)
            did, version, jid, _ = seed()
            with patch("app.services.core.embedding_service.get_embedding_service", return_value=FixtureEmbedding()):
                with ThreadPoolExecutor(max_workers=2) as workers:
                    outcomes = list(workers.map(lambda _: execute(jid, version), range(2)))
                with factory() as db:
                    ids = list(db.scalars(select(Chunk.id).where(Chunk.document_version_id == version)))
                    record("duplicate_deliveries_publish_one_immutable_index", len(ids) > 1 and len(ids) == len(set(ids))
                           and db.get(Job, jid).status == "DONE" and all(r["status"] == "success" for r in outcomes), ["PIPE-14", "INDEX-03"])
                execute(jid, version)
                with factory() as db:
                    again = set(db.scalars(select(Chunk.id).where(Chunk.document_version_id == version)))
                    record("redelivery_keeps_identical_chunk_ids", again == set(ids), ["PIPE-14"])
    except Exception as exc:
        error = type(exc).__name__
    finally:
        # Keep labelled isolated DB fixtures/error jobs for traceability.
        index_task._sync_engine.dispose()
    result = dict(passed=error is None and len(checks) == 5 and all(c["passed"] for c in checks), checks=checks,
        error_type=error, source_before=before, source_after=_source_fingerprint(), database="thedocai_acceptance_20261024_r1",
        scope="Actual sync worker, real PostgreSQL advisory lock, concurrent redelivery and injected second-insert failure. Storage/embedding/queue retry doubles; no OCR accuracy, native graph, actual broker retry, reindex API or serving DB touched.")
    (output / "probe.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(dict(passed=result["passed"], checks=len(checks), error_type=error)))
    return result["passed"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    raise SystemExit(0 if run(parser.parse_args().output_dir) else 1)
