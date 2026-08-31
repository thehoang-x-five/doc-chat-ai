"""UTC time helpers shared by legacy database and runtime code."""

from datetime import datetime, timezone


def utc_now() -> datetime:
    """Return naive UTC for columns and JSON written by the existing schema.

    The instant is created as timezone-aware UTC first. Removing ``tzinfo`` at
    the boundary preserves compatibility with existing naive timestamps while
    avoiding the deprecated ``datetime.utcnow()`` API.
    """
    return datetime.now(timezone.utc).replace(tzinfo=None)
