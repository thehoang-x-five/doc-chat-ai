import asyncio
from app.db.session import AsyncSessionLocal
from app.db.models import MemoriKnowledgeGraph
from sqlalchemy import select

async def main():
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(
                MemoriKnowledgeGraph.id,
                MemoriKnowledgeGraph.subject_name,
                MemoriKnowledgeGraph.predicate,
                MemoriKnowledgeGraph.object_name,
                MemoriKnowledgeGraph.memory_type,
                MemoriKnowledgeGraph.source_type
            )
        )
        rows = result.all()
        print(f"Total Triples in Database: {len(rows)}")
        for r in rows:
            print(f"ID: {r[0]} | {r[1]} --[{r[2]}]--> {r[3]} | MemoryType: {r[4]} | SourceType: {r[5]}")

if __name__ == "__main__":
    asyncio.run(main())
