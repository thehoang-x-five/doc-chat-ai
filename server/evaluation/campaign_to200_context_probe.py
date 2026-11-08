"""Actual ChatPipeline with owned DB sources and a labelled deterministic LLM."""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import UUID, uuid4

from app.db.models import Chunk, Conversation, Document, DocumentVersion, Workspace
from app.db.session import AsyncSessionLocal, async_engine
from app.services.conversation.chat_pipeline import ChatPipeline, StreamEventType
from app.services.tools.function_calling_service import FunctionCallingService
from evaluation.product_acceptance_round import AcceptanceProbe, _source_fingerprint, write_json


class LocalModel:
    cached_provider = "synthetic-provider"
    providers = {"synthetic-provider": SimpleNamespace(model="fixture-no-cloud")}

    def __init__(self):
        self.stream_calls = 0

    async def stream_chat_completion(self, *args, **kwargs):
        self.stream_calls += 1
        yield "The synthetic routing fixture states that measured delay is 12.5 ms. [1]"

    async def generate_completion(self, *args, **kwargs):
        return "Supported by the supplied fixture.", "synthetic-provider", "fixture-no-cloud"


async def run(output):
    output.mkdir(exist_ok=False)
    probe = AcceptanceProbe(output)
    before, error = _source_fingerprint(), None
    try:
        await probe.account("UO")
        wid = UUID(await probe.workspace("UO", "to200-context-" + output.name))
        user = UUID(probe.accounts["UO"]["id"])
        selected_id, excluded_id, conversation = uuid4(), uuid4(), uuid4()
        async with AsyncSessionLocal() as db:
            for doc_id, title, content in [(selected_id, "Routing fixture", "The synthetic routing fixture states that measured delay is 12.5 ms."),
                                            (excluded_id, "Excluded fixture", "This excluded fixture must not enter the prompt.")]:
                db.add(Document(id=doc_id, workspace_id=wid, title=title, doc_type="txt", source="upload", status="READY", created_by=user))
                await db.flush()
                version = DocumentVersion(id=uuid4(), document_id=doc_id, version=1,
                    original_file_key="metadata-only/no-object/" + str(doc_id), mime_type="text/plain", size_bytes=len(content))
                db.add(version)
                await db.flush()
                db.add(Chunk(document_version_id=version.id, chunk_index=0, content=content,
                             page_start=2, page_end=2, importance_score=0.9))
            db.add(Conversation(id=conversation, workspace_id=wid, created_by=user, title="Synthetic context probe"))
            await db.commit()
        manager = LocalModel()
        retrieval = AsyncMock(side_effect=AssertionError("Context tools must not retrieve twice"))
        memory = AsyncMock(side_effect=AssertionError("Exact tools must not recall Memory again"))
        async with AsyncSessionLocal() as db:
            pipeline = ChatPipeline(db)
            with patch("app.services.infrastructure.ai_providers.manager.get_ai_provider_manager", return_value=manager), \
                 patch.object(pipeline, "_retrieve_hybrid_chunks", retrieval), \
                 patch("app.services.conversation.parallel_executor.ParallelMemoryExecutor.execute_memory_recall", memory), \
                 patch("celery.app.task.Task.apply_async", return_value=SimpleNamespace(id="synthetic-no-delivery")):
                events = []
                async def collect():
                    async for event in pipeline.stream_response(query='Mở tài liệu "Routing fixture".', workspace_id=wid,
                            conversation_id=conversation, request_user_id=user, document_ids=[selected_id]):
                        events.append(event)
                await asyncio.wait_for(collect(), 120)
            metadata = [e.data for e in events if e.type == StreamEventType.METADATA]
            errors = [e.data.get("code") for e in events if e.type == StreamEventType.ERROR]
            quality = metadata[-1].get("quality", {}) if metadata else {}
            probe.record("exact_context_single_generation_no_duplicate_retrieval", ["TOOL-03"],
                manager.stream_calls == 1 and retrieval.await_count == memory.await_count == 0
                and not errors and any(e.type == StreamEventType.DONE for e in events)
                and quality.get("tool_context", {}).get("retrieval_reused") is True,
                stream_calls=manager.stream_calls, retrieval_calls=retrieval.await_count, memory_calls=memory.await_count,
                error_codes=errors, quality=quality, labelled_model_and_task_delivery_doubles=True,
                evidence_kind="INTEGRATION (actual pipeline/DB; model and delivery doubles)")
            citations = [c for e in events if e.type == StreamEventType.CITATIONS for c in e.data.get("citations", [])]
            probe.record("context_citations_keep_selected_document_and_page", ["TOOL-03"],
                bool(citations) and all(c.get("document_id") == str(selected_id) and c.get("page") == 2 for c in citations),
                evidence_kind="INTEGRATION (actual pipeline/DB; model and delivery doubles)")
            workspace = await db.get(Workspace, wid)
            workspace.allow_function_calling = False
            await db.commit()
            blocked_execute = AsyncMock(side_effect=AssertionError("Disabled tools executed"))
            with patch("app.services.tools.function_calling_service.execute_tool", blocked_execute):
                disabled = await FunctionCallingService(db, wid).process_question('Mở tài liệu "Routing fixture".', user_id=user)
            probe.record("disabled_workspace_does_not_execute_tools", ["TOOL-08"],
                disabled.get("short_circuit") and disabled.get("tool_calls") == [] and blocked_execute.await_count == 0,
                execution_calls=blocked_execute.await_count, intent_handled=disabled.get("used_function_calling"),
                evidence_kind="INTEGRATION (actual DB policy; execution spy)")
    except Exception as exc:
        error = type(exc).__name__
    finally:
        await probe.save(error)
        write_json(output / "summary.json", {"passed": error is None and all(r["status"] == "PASS" for r in probe.results),
            "source_before": before, "source_after": _source_fingerprint(), "error_type": error,
            "scope": "In-process actual pipeline with fresh owned PostgreSQL sources, deterministic model and no Celery delivery. Not cloud generation, live SSE browser, upload or factual quality research."})
        await async_engine.dispose()
    return error is None and all(r["status"] == "PASS" for r in probe.results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args().output_dir)) else 1)
