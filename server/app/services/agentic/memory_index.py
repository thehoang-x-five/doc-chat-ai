"""Private pgvector recall plus a bounded entity co-occurrence graph, never evidence."""
import asyncio
import math
from collections import Counter

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.db.models import AgentMemoryEmbedding, AgentMemoryEntry
from app.services.agentic.memory_lineage import memory_source_valid
from app.services.conversation.context_ranking import ContextItem, lexical_relevance, terms

STOP = set("the and for with this that have from your about would should these those are was our their they them "
    "toi cua chung nhung mot voi trong cho cac nay khi hay ghi nho rang ban minh dung lam duoc thi van "
    "prefer remember please examples example".split())


def entities(content):
    return sorted(word for word in terms(content) - STOP if len(word) >= 3)[:48]


def valid_vector(vector):
    return len(vector) == 768 and all(math.isfinite(float(value)) for value in vector) and any(vector)


async def recall_candidates(repository, query, *, allow_reviewed_legacy=False):
    page = await repository.list("approved", limit=500, for_actor=True)
    rows = [row for row in page["items"] if (allow_reviewed_legacy and row["provenance"].get("source") == "agent_proposal"
        and not row["provenance"].get("source_message_id")) or await memory_source_valid(repository.db,
            repository.user_id, repository.workspace_id, row)]
    items = [ContextItem(id=f"memory:{row['id']}", kind="memory", content=row["content"],
        source_id=str(row["id"]), source_hash=row["content_hash"], revision=row["revision"],
        trust=1, updated_at=row["updated_at"]) for row in rows]
    scores, method = {}, "lexical"
    if not rows or not query.strip():
        return items, scores, method
    from app.services.core import embedding_service
    service = embedding_service._embedding_service_instance
    if service is not None and service.provider == "sentence-transformers" and service._st_model is not None:
        model_key = f"sentence-transformers:{service.model_name}:768"
        stored = {row.entry_id: row for row in await repository.db.scalars(select(AgentMemoryEmbedding)
            .where(AgentMemoryEmbedding.entry_id.in_([row["id"] for row in rows]), AgentMemoryEmbedding.model_key == model_key))}
        missing = [row for row in rows if row["id"] not in stored or stored[row["id"]].revision != row["revision"]
            or stored[row["id"]].content_hash != row["content_hash"]]
        missing = sorted(missing, key=lambda row: -lexical_relevance(query, row["content"]))[:64]
        try:
            # Only the already-loaded local encoder; no provider API, model download or raw-text cache.
            vectors = await asyncio.wait_for(asyncio.to_thread(service._st_model.encode,
                [query[:1000], *[row["content"] for row in missing]], normalize_embeddings=True,
                show_progress_bar=False), timeout=2.0)
            normalize = getattr(service, "_normalize_embedding_dim", lambda vector: vector)
            vectors = [list(map(float, normalize(list(map(float, vector))))) for vector in vectors]
            if len(vectors) != len(missing) + 1 or not all(valid_vector(vector) for vector in vectors):
                raise ValueError("Invalid local memory vectors")
            for row, vector in sorted(zip(missing, vectors[1:]), key=lambda pair: str(pair[0]["id"])):
                current = await repository.db.scalar(repository.query().where(AgentMemoryEntry.id == row["id"])
                    .with_for_update(read=True).execution_options(populate_existing=True))
                if (not current or current.status != "approved" or current.revision != row["revision"]
                        or current.content_hash != row["content_hash"] or current.provenance_json.get("superseded_by")
                        or not await memory_source_valid(repository.db, repository.user_id, repository.workspace_id, current)):
                    continue
                values = dict(entry_id=row["id"], revision=row["revision"], content_hash=row["content_hash"],
                    model_key=model_key, embedding=vector, entities_json=entities(row["content"]))
                statement = insert(AgentMemoryEmbedding).values(**values)
                await repository.db.execute(statement.on_conflict_do_update(index_elements=["entry_id"], set_=values))
            pairs = (await repository.db.execute(select(AgentMemoryEmbedding.entry_id,
                AgentMemoryEmbedding.embedding.cosine_distance(vectors[0])).join(AgentMemoryEntry)
                .where(AgentMemoryEmbedding.entry_id.in_([row["id"] for row in rows]),
                    AgentMemoryEmbedding.model_key == model_key, AgentMemoryEntry.status == "approved",
                    AgentMemoryEmbedding.revision == AgentMemoryEntry.revision,
                    AgentMemoryEmbedding.content_hash == AgentMemoryEntry.content_hash))).all()
            for key, distance in pairs:
                value = 1 - float(distance)
                if math.isfinite(value) and value >= 0.4:
                    scores[f"memory:{key}"] = value
            method = "persistent_local_pgvector"
        except (TimeoutError, ValueError, TypeError, AttributeError):
            method = "lexical_local_index_unavailable"
    # Edges mean shared entity terms, NOT asserted relationships or verified facts.
    nodes = {item.id: set(entities(item.content)) for item in items}
    frequencies = Counter(term for values in nodes.values() for term in values)
    roots = [item for item in items if max(lexical_relevance(query, item.content), scores.get(item.id, 0)) >= 0.4]
    roots = sorted(roots, key=lambda item: -max(lexical_relevance(query, item.content), scores.get(item.id, 0)))[:4]
    expanded = False
    for item in items:
        if item in roots:
            continue
        if any(len({term for term in nodes[item.id] & nodes[root.id] if frequencies[term] <= 12}) >= 2 for root in roots):
            scores[item.id] = max(scores.get(item.id, 0), 0.42)
            expanded = True
    return items, scores, method + ("+scoped_entity_graph" if expanded else "")
