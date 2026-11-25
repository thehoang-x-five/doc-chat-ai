"""PostgreSQL execution diagnostics. Never stores prompts, tools or provider errors."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, delete, func, select, text
from sqlalchemy.dialects.postgresql import insert

from app.db.models import AIExecutionAlert, AIExecutionInstance, AIExecutionMaintenance, AIExecutionSpan

SPAN = AIExecutionSpan.__table__
INSTANCE = AIExecutionInstance.__table__
ALERT = AIExecutionAlert.__table__
MAINTENANCE = AIExecutionMaintenance.__table__


def persist_batch(connection, events, health, *, now=None):
    now = now or datetime.now(timezone.utc)
    for event in events:
        values = {key: event[key] for key in ("span_id", "trace_id", "parent_span_id", "instance_id",
            "surface", "operation", "status", "error_code", "started_at", "finished_at", "duration_ms")}
        stmt = insert(SPAN).values(**values)
        # A late start/retry cannot downgrade or replace a terminal receipt.
        connection.execute(stmt.on_conflict_do_update(index_elements=[SPAN.c.span_id],
            set_={key: getattr(stmt.excluded, key) for key in ("status", "error_code", "finished_at", "duration_ms")},
            where=and_(SPAN.c.status == "running", *[
                SPAN.c[key].is_not_distinct_from(getattr(stmt.excluded, key))
                for key in ("trace_id", "parent_span_id", "instance_id", "surface", "operation", "started_at")])))
    stmt = insert(INSTANCE).values(last_seen_at=now, **health)
    connection.execute(stmt.on_conflict_do_update(index_elements=[INSTANCE.c.instance_id],
        set_={key: getattr(stmt.excluded, key) for key in ("last_seen_at", "queued", "dropped", "write_failures")}))


def maintain_store(connection, settings, *, now=None):
    """One collector lease per transaction, bounded deletion, durable aggregate audit."""
    now = now or datetime.now(timezone.utc)
    if not connection.scalar(text("SELECT pg_try_advisory_xact_lock(hashtext('thedocai:execution-maintenance:v1'))")):
        return
    previous = connection.execute(select(MAINTENANCE).where(MAINTENANCE.c.key == "retention")).mappings().first()
    if previous and now - previous["updated_at"] < timedelta(seconds=30):
        return
    counts = {}
    for name, table, column, cutoff in (
        ("spans", SPAN, SPAN.c.started_at, now - timedelta(days=settings.AI_EXECUTION_RETENTION_DAYS)),
        ("alerts", ALERT, ALERT.c.window_start, now - timedelta(days=90)),
        ("instances", INSTANCE, INSTANCE.c.last_seen_at, now - timedelta(days=7)),
    ):
        pk = next(iter(table.primary_key.columns))
        ids = select(pk).where(column < cutoff).order_by(column, pk).limit(5000)
        counts[name] = connection.execute(delete(table).where(pk.in_(ids))).rowcount
    stmt = insert(MAINTENANCE).values(key="retention", updated_at=now,
        **{name + "_deleted": count for name, count in counts.items()})
    connection.execute(stmt.on_conflict_do_update(index_elements=[MAINTENANCE.c.key],
        set_={"updated_at": now, **{name + "_deleted": MAINTENANCE.c[name + "_deleted"] + count
                                  for name, count in counts.items()}}))
    evaluate_alerts(connection, settings, now=now)


def evaluate_alerts(connection, settings, *, now):
    # Revisit closed five-minute windows for late deliveries. No LLM grading.
    boundary = datetime.fromtimestamp(int(now.timestamp()) // 300 * 300, timezone.utc)
    for offset in range(3):
        end = boundary - timedelta(minutes=5 * offset)
        start = end - timedelta(minutes=5)
        rows = connection.execute(select(SPAN.c.surface, SPAN.c.operation,
            func.count().label("samples"),
            func.count().filter(SPAN.c.status == "failed").label("failures"),
            func.percentile_disc(0.95).within_group(SPAN.c.duration_ms).label("p95_ms"))
            .where(SPAN.c.started_at >= start, SPAN.c.started_at < end,
                   SPAN.c.status.in_(["succeeded", "failed"]))
            .group_by(SPAN.c.surface, SPAN.c.operation)).mappings()
        for row in rows:
            if row["samples"] < settings.AI_EXECUTION_ALERT_MIN_SAMPLES:
                continue
            for kind, observed, threshold in (
                ("error_rate", row["failures"] / row["samples"], settings.AI_EXECUTION_ERROR_RATE),
                ("latency_p95", float(row["p95_ms"] or 0), settings.AI_EXECUTION_SLOW_MS),
            ):
                if observed < threshold:
                    continue
                key = f"{int(start.timestamp())}:{row['surface']}:{row['operation']}:{kind}"
                stmt = insert(ALERT).values(alert_key=key, window_start=start,
                    surface=row["surface"], operation=row["operation"], kind=kind,
                    observed=observed, threshold=threshold, sample_count=row["samples"])
                connection.execute(stmt.on_conflict_do_update(index_elements=[ALERT.c.alert_key],
                    set_={name: getattr(stmt.excluded, name) for name in ("observed", "threshold", "sample_count")}))


def span_statement(*, since, surface=None, trace_id=None):
    stmt = select(SPAN).where(SPAN.c.started_at >= since)
    if surface:
        stmt = stmt.where(SPAN.c.surface == surface)
    if trace_id:
        stmt = stmt.where(SPAN.c.trace_id == trace_id)
    return stmt


async def dashboard(db, *, minutes, surface=None):
    from app.core.config import settings
    now = datetime.now(timezone.utc)
    since = now - timedelta(minutes=minutes)
    conditions = [SPAN.c.started_at >= since]
    if surface:
        conditions.append(SPAN.c.surface == surface)
    groups = list((await db.execute(select(SPAN.c.surface, SPAN.c.operation, SPAN.c.status,
        SPAN.c.error_code, func.count().label("count"),
        func.percentile_disc(0.95).within_group(SPAN.c.duration_ms).label("p95_ms"))
        .where(*conditions).group_by(SPAN.c.surface, SPAN.c.operation, SPAN.c.status, SPAN.c.error_code)))
        .mappings())
    instances = [dict(row) for row in (await db.execute(select(INSTANCE).where(
        INSTANCE.c.last_seen_at >= now - timedelta(days=1)).order_by(INSTANCE.c.last_seen_at.desc()))).mappings()]
    for instance in instances:
        instance["stale"] = instance["last_seen_at"] < now - timedelta(seconds=90)
    # Missing finishes may mean a crash, not an ongoing execution or a success.
    stale = await db.scalar(select(func.count()).select_from(SPAN).where(*conditions,
        SPAN.c.status == "running", SPAN.c.started_at < now - timedelta(minutes=5)))
    alert_query = select(ALERT).where(ALERT.c.window_start >= since)
    if surface:
        alert_query = alert_query.where(ALERT.c.surface == surface)
    alerts = list((await db.execute(alert_query.order_by(ALERT.c.window_start.desc(), ALERT.c.alert_key).limit(100))).mappings())
    maintenance = (await db.execute(select(MAINTENANCE).where(MAINTENANCE.c.key == "retention"))).mappings().first()
    return {"schema_version": "execution-store:v1", "scope": "central", "since": since,
        "generated_at": now, "enabled": settings.AI_EXECUTION_STORE_ENABLED,
        "retention_days": settings.AI_EXECUTION_RETENTION_DAYS, "groups": [dict(row) for row in groups],
        "instances": [dict(row) for row in instances], "unclosed_spans": stale,
        "alerts": [dict(row) for row in alerts], "retention": dict(maintenance) if maintenance else None,
        "thresholds": {"window_seconds": 300, "minimum_samples": settings.AI_EXECUTION_ALERT_MIN_SAMPLES,
                       "error_rate": settings.AI_EXECUTION_ERROR_RATE, "p95_ms": settings.AI_EXECUTION_SLOW_MS},
        "delivery": "bounded-best-effort", "quality_score": None, "billing_cost": None}
