"""Owned schemas on an explicitly isolated PostgreSQL DB; never serving data."""
import os
from pathlib import Path
import sys
from uuid import uuid4

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
os.environ["DEBUG"] = "false"
os.environ["AI_EXECUTION_STORE_ENABLED"] = "false"


@pytest.fixture
def store(tmp_path, monkeypatch):
    import sqlalchemy as sa
    from sqlalchemy.engine import make_url
    from app.core.config import settings
    from app.db.models import AIExecutionSpan, AIExecutionInstance, AIExecutionAlert, AIExecutionMaintenance
    from app.services.conversation import execution_store as module
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        pytest.fail("An explicitly isolated TEST_DATABASE_URL is required")
    parsed = make_url(url)
    assert (parsed.database or "").startswith("agent_review_"), "Never use the serving DB"
    schema = "execution_test_" + uuid4().hex
    engine = sa.create_engine(parsed.set(drivername="postgresql+psycopg2"))
    monkeypatch.setattr(settings, "STORAGE_DIR", tmp_path)
    with engine.begin() as connection:
        connection.execute(sa.schema.CreateSchema(schema))
    owned = sa.create_engine(parsed.set(drivername="postgresql+psycopg2"),
        connect_args={"options": f"-c search_path={schema}"})
    tables = [AIExecutionSpan.__table__, AIExecutionInstance.__table__, AIExecutionAlert.__table__, AIExecutionMaintenance.__table__]
    with owned.begin() as connection:
        for table in tables:
            table.create(connection)
    try:
        yield type("Scope", (), {"engine": owned, "url": url, "schema": schema, "module": module,
                               "settings": settings})()
    finally:
        owned.dispose()
        with engine.begin() as connection:
            # The target is a generated, validated schema owned by this fixture only.
            assert schema.startswith("execution_test_") and len(schema) == 47
            connection.execute(sa.schema.DropSchema(schema, cascade=True))
        engine.dispose()
