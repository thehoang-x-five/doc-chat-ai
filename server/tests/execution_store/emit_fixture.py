"""Subprocess helper, only the parent test's generated schema is writable."""
from datetime import datetime, timezone
import os
from pathlib import Path
import sys
import time
from uuid import uuid4

import sqlalchemy as sa

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from app.services.conversation.execution_exporter import ExecutionExporter
from app.services.conversation.execution_store import persist_batch

url = sa.engine.make_url(os.environ["TEST_DATABASE_URL"])
schema = os.environ["EXECUTION_TEST_SCHEMA"]
assert url.database.startswith("agent_review_")
assert schema.startswith("execution_test_") and len(schema) == 47
engine = sa.create_engine(url.set(drivername="postgresql+psycopg2"), connect_args={"options": f"-c search_path={schema}"})
def write(events, health):
    with engine.begin() as connection:
        persist_batch(connection, events, health)
exporter = ExecutionExporter(writer_factory=lambda: write, interval=.01)
exporter.start()
for _ in range(3):
    exporter.offer({"schema_version": "turn-execution:v1", "event": "execution_finished", "trace_id": uuid4().hex,
        "span_id": uuid4().hex, "parent_span_id": None, "surface": "agent", "operation": "tool",
        "status": "succeeded", "error_code": "none", "duration_ms": 1}, started_at=datetime.now(timezone.utc))
assert exporter.close()
assert exporter.dropped == 0 and exporter.write_failures == 0
engine.dispose()
