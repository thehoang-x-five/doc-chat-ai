"""Retrying publisher for durable agent workflow outbox events."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi.encoders import jsonable_encoder
from sqlalchemy import exists, select, update
from sqlalchemy.orm import aliased

from app.core.config import settings
from app.db.models import WorkflowOutbox
from app.db.session import AsyncSessionLocal
from app.services.infrastructure.redis_manager import get_redis


class WorkflowOutboxDispatcher:
    stream_name = "agent-workflow-events:v1"

    async def dispatch_once(
        self,
        redis_client=None,
        *,
        run_id: UUID | None = None,
    ) -> int:
        redis_client = redis_client or await get_redis()
        if redis_client is None:
            raise RuntimeError("Redis is unavailable")

        now = datetime.now(timezone.utc)
        async with AsyncSessionLocal() as session:
            prior = aliased(WorkflowOutbox)
            query = select(WorkflowOutbox).where(
                WorkflowOutbox.status == "pending",
                WorkflowOutbox.available_at <= now,
                ~exists(
                    select(prior.event_id).where(
                        prior.run_id == WorkflowOutbox.run_id,
                        prior.sequence < WorkflowOutbox.sequence,
                        prior.status != "published",
                    )
                ),
            )
            if run_id is not None:
                query = query.where(WorkflowOutbox.run_id == run_id)
            rows = list(
                (
                    await session.execute(
                        query
                        .order_by(WorkflowOutbox.created_at, WorkflowOutbox.sequence)
                        .limit(settings.AGENTIC_OUTBOX_BATCH_SIZE)
                        .with_for_update(skip_locked=True)
                    )
                ).scalars().all()
            )
            published = 0
            for row in rows:
                payload = json.dumps(
                    jsonable_encoder(
                        {
                            "event_id": row.event_id,
                            "schema_version": row.schema_version,
                            "run_id": row.run_id,
                            "sequence": row.sequence,
                            "event_type": row.event_type,
                            "occurred_at": row.created_at,
                            "payload": row.payload_json,
                        }
                    ),
                    ensure_ascii=False,
                    separators=(",", ":"),
                )
                try:
                    await redis_client.xadd(
                        self.stream_name,
                        {"event": payload},
                        maxlen=settings.AGENTIC_OUTBOX_STREAM_MAXLEN,
                        approximate=True,
                    )
                except Exception as exc:
                    row.attempts += 1
                    row.last_error = str(exc)[:2000]
                    if row.attempts >= settings.AGENTIC_OUTBOX_MAX_ATTEMPTS:
                        row.status = "dead_letter"
                        await session.execute(
                            update(WorkflowOutbox)
                            .where(
                                WorkflowOutbox.run_id == row.run_id,
                                WorkflowOutbox.sequence > row.sequence,
                                WorkflowOutbox.status == "pending",
                            )
                            .values(
                                status="dead_letter",
                                last_error=(
                                    f"BLOCKED_BY_DEAD_LETTER:{row.event_id}"
                                ),
                            )
                        )
                    else:
                        delay = min(300, 2 ** min(row.attempts, 8))
                        row.available_at = now + timedelta(seconds=delay)
                    continue

                row.status = "published"
                row.attempts += 1
                row.published_at = now
                row.last_error = None
                published += 1
            if rows:
                await session.commit()
            return published
