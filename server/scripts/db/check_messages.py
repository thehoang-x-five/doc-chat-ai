"""Check all messages in the database containing specific text."""
import asyncio
from sqlalchemy import select
from app.db.session import async_engine
from app.db.models import Message, Conversation

async def check_serialization():
    async with async_engine.connect() as conn:
        result = await conn.execute(
            select(
                Message.id,
                Message.conversation_id,
                Conversation.title,
                Message.role,
                Message.content,
                Message.created_at
            )
            .join(Conversation, Message.conversation_id == Conversation.id)
            .where(Message.content.ilike("%khỏe%"))
            .order_by(Message.created_at.desc())
        )
        messages = result.all()
        print(f"\nFound {len(messages)} messages containing 'khỏe':")
        for m in messages:
            print(f"- ID: {m.id} | Conv: {m.title} ({m.conversation_id}) | Role: {m.role} | Content: {m.content[:50]}... | Created: {m.created_at}")

if __name__ == "__main__":
    asyncio.run(check_serialization())


