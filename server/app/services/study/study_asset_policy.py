"""Authorize persisted object references independently of artifact-row access."""
from typing import Any


SERVER_ASSET_FIELDS = frozenset({
    "export_assets", "export_jobs", "visual_assets", "visual_shots",
})


def owns_artifact_asset(artifact: Any, key: Any) -> bool:
    if not isinstance(key, str) or "\\" in key or "\x00" in key:
        return False
    parts = key.split("/")
    if any(part in {"", ".", ".."} for part in parts):
        return False
    owner = getattr(artifact, "created_by", None)
    artifact_id = getattr(artifact, "id", None)
    return bool(owner and artifact_id and len(parts) > 3 and
                parts[:3] == ["study-artifacts", str(owner), str(artifact_id)])
