"""Source-scoped reproduction of a reported RAG-only dialogue, not a benchmark."""
from __future__ import annotations

import argparse
import asyncio
from pathlib import Path
from uuid import UUID

from sqlalchemy import select

from app.db.models import Message, Conversation, WorkspaceUser
from app.db.session import AsyncSessionLocal, async_engine
from app.services.conversation.chat_pipeline import ChatPipeline
from app.services.core.retriever_service import RetrievalResult
from app.services.core.reranker_service import get_reranker_service
from app.services.search.hybrid_retriever_service import HybridRetriever
from evaluation.product_acceptance_round import _source_fingerprint, write_json


async def run(args):
    output = Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=False)
    uid, message_id = UUID(args.user_id), UUID(args.message_id)
    before = _source_fingerprint()
    rows = []
    try:
        async with AsyncSessionLocal() as db:
            target = await db.get(Message, message_id)
            assert target and target.role == "user" and target.created_by == uid
            conversation = await db.get(Conversation, target.conversation_id)
            wid = conversation.workspace_id
            assert await db.scalar(select(WorkspaceUser.user_id).where(WorkspaceUser.workspace_id == wid, WorkspaceUser.user_id == uid))
            messages = list((await db.scalars(select(Message).where(Message.conversation_id == target.conversation_id,
                Message.created_at < target.created_at).order_by(Message.created_at.desc()).limit(8))).all())
            history = [{"role": m.role, "content": m.content} for m in reversed(messages)]
            selected = [UUID(v) for v in (target.message_metadata or {}).get("document_ids", [])] or None
            pipeline = ChatPipeline(db)
            current = target.content
            topic = next((m["content"] for m in reversed(history) if m["role"] == "user"), current)
            queries = {"original": current, "preceding_user_topic": topic,
                "current_contextualizer": pipeline._build_contextual_retrieval_query(current, history)}
            write_json(output / "manifest.json", {"question": current, "workspace_id": str(wid),
                "user_id": str(uid), "document_ids": [str(v) for v in selected] if selected else None,
                "queries": queries, "source_before": before, "scope": "Owned user-reported dialogue; no future messages or AI generation, not research"})
            for name, query in queries.items():
                retriever = HybridRetriever(db)
                results = await retriever.retrieve(query, wid, top_k=20, document_ids=selected,
                    use_graph=False, use_visual=False, use_table=False, use_rerank=False, use_hyde=False)
                citations = pipeline._normalize_citation_scores([{"chunk_id": str(r.chunk_id),
                    "document_id": str(r.document_id), "document_title": r.document_title,
                    "content": r.content, "score": r.score, "score_source": "rrf"} for r in results])
                candidates = pipeline._diversify_rerank_candidates(citations, 10)
                ranked = await get_reranker_service().rerank(query, [RetrievalResult(
                    chunk_id=c["chunk_id"], document_id=c["document_id"], document_title=c["document_title"],
                    content=c["content"], score=c["score"]) for c in candidates], top_k=len(candidates))
                normalized = pipeline._normalize_citation_scores([{
                    "chunk_id": str(r.chunk_id), "document_id": str(r.document_id), "document_title": r.document_title,
                    "content": r.content, "score": r.rerank_score if r.rerank_score is not None else r.score,
                    "rerank_score": r.rerank_score, "retrieval_score": r.score,
                    "score_source": "cross_encoder" if r.rerank_score is not None else "retrieval"} for r in ranked], query=query)
                relevant = pipeline._relevant_citations(normalized)
                row = {"name": name, "query": query, "retrieval_diagnostics": retriever.diagnostics,
                    "raw_candidate_count": len(results), "final_relevant_count": len(relevant),
                    "ranked": [{"chunk_id": c["chunk_id"], "document_id": c["document_id"], "title": c["document_title"],
                        "raw_score": c["raw_score"], "score": c["score"], "content_excerpt": c["content"][:700]} for c in normalized[:5]]}
                rows.append(row)
                write_json(output / "progress.json", rows)
                print(name, "candidates", len(results), "relevant", len(relevant), flush=True)
    finally:
        write_json(output / "summary.json", {"rows": rows, "source_before": before, "source_after": _source_fingerprint()})
        await async_engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--user-id", required=True)
    parser.add_argument("--message-id", required=True)
    parser.add_argument("--output-dir", required=True)
    asyncio.run(run(parser.parse_args()))
