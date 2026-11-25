"""Central execution diagnostics are admin-only and never expose private content."""
from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db, require_admin
from app.db.models import User
from app.services.conversation.execution_store import ALERT, dashboard, span_statement

router = APIRouter(prefix="/ai-execution", tags=["Admin"])
Surface = Literal["chat", "agent", "group", "notebook", "study"]


def response(value):
    return JSONResponse(jsonable_encoder(value), headers={"Cache-Control": "no-store"})


@router.get("/summary")
async def summary(minutes: int = Query(60, ge=5, le=1440), surface: Surface | None = None,
                  db: AsyncSession = Depends(get_db), _admin: User = Depends(require_admin)):
    return response(await dashboard(db, minutes=minutes, surface=surface))


@router.get("/spans")
async def spans(minutes: int = Query(60, ge=5, le=1440), surface: Surface | None = None,
                offset: int = Query(0, ge=0, le=10000), limit: int = Query(50, ge=1, le=100),
                db: AsyncSession = Depends(get_db), _admin: User = Depends(require_admin)):
    query = span_statement(since=datetime.now(timezone.utc) - timedelta(minutes=minutes), surface=surface)
    table = query.selected_columns
    rows = list((await db.execute(query.order_by(table.started_at.desc(), table.span_id)
        .offset(offset).limit(limit + 1))).mappings())
    return response({"items": [dict(row) for row in rows[:limit]],
                     "next_offset": offset + limit if len(rows) > limit else None})


@router.get("/traces/{trace_id}")
async def trace(trace_id: str, offset: int = Query(0, ge=0, le=10000),
                limit: int = Query(100, ge=1, le=500), db: AsyncSession = Depends(get_db),
                _admin: User = Depends(require_admin)):
    from app.services.conversation.turn_observability import _CORRELATION
    from app.core.config import settings
    if not _CORRELATION.fullmatch(trace_id):
        raise HTTPException(422, "Invalid trace ID")
    query = span_statement(since=datetime.now(timezone.utc) - timedelta(days=settings.AI_EXECUTION_RETENTION_DAYS),
                           trace_id=trace_id)
    table = query.selected_columns
    rows = list((await db.execute(query.order_by(table.started_at, table.span_id)
        .offset(offset).limit(limit + 1))).mappings())
    if not rows and offset == 0:
        raise HTTPException(404, "Trace not found")
    return response({"items": [dict(row) for row in rows[:limit]],
                     "next_offset": offset + limit if len(rows) > limit else None})


@router.post("/alerts/{alert_key}/ack")
async def acknowledge(alert_key: str, db: AsyncSession = Depends(get_db),
                      _admin: User = Depends(require_admin)):
    if len(alert_key) > 120:
        raise HTTPException(422, "Invalid alert key")
    row = (await db.execute(update(ALERT).where(ALERT.c.alert_key == alert_key)
        .values(acknowledged_at=func.coalesce(ALERT.c.acknowledged_at, datetime.now(timezone.utc)))
        .returning(ALERT.c.alert_key, ALERT.c.acknowledged_at))).mappings().first()
    if row is None:
        raise HTTPException(404, "Alert not found")
    await db.commit()
    return response(dict(row))
