"""Read-only live API and ACL probes for the isolated full-flow workspace."""

from __future__ import annotations

import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import httpx
from sqlalchemy import select

from app.db.models import RefreshToken, User, WorkspaceUser
from app.db.session import AsyncSessionLocal
from evaluation.upload_chat_e2e import DEFAULT_USER_ID, _auth


async def _foreign_user(workspace_id: UUID) -> UUID | None:
    async with AsyncSessionLocal() as session:
        members = select(WorkspaceUser.user_id).where(WorkspaceUser.workspace_id == workspace_id)
        result = await session.execute(
            select(User.id)
            .where(User.is_active.is_(True), User.id != DEFAULT_USER_ID, ~User.id.in_(members))
            .where(select(RefreshToken.id).where(
                RefreshToken.user_id == User.id,
                RefreshToken.revoked_at.is_(None),
                RefreshToken.expires_at > datetime.now(timezone.utc),
            ).exists())
            .limit(1)
        )
        return result.scalar_one_or_none()


async def run(args: argparse.Namespace) -> dict:
    workspace_id = UUID(args.workspace_id)
    owner_headers = {"Authorization": f"Bearer {await _auth(DEFAULT_USER_ID)}"}
    foreign_id = await _foreign_user(workspace_id)
    foreign_headers = (
        {"Authorization": f"Bearer {await _auth(foreign_id)}"} if foreign_id else None
    )
    checks: dict[str, dict] = {}

    async with httpx.AsyncClient(
        base_url=args.base_url.rstrip("/"),
        timeout=httpx.Timeout(30.0, connect=10.0),
        trust_env=False,
    ) as client:
        async def check(name: str, path: str, headers: dict[str, str] | None, expected: set[int]) -> None:
            response = await client.get(path, headers=headers)
            checks[name] = {
                "status": response.status_code,
                "expected": sorted(expected),
                "pass": response.status_code in expected,
            }
            print(f"{name}: HTTP {response.status_code}", flush=True)

        ws = str(workspace_id)
        await check("health", "/api/health", None, {200})
        await check("documents_owner", f"/api/v1/documents?workspace_id={ws}&limit=1", owner_headers, {200})
        await check("documents_unauthenticated", f"/api/v1/documents?workspace_id={ws}&limit=1", None, {401, 403})
        await check("model_catalog_owner", "/api/v1/models", owner_headers, {200})
        await check("memory_owner", f"/api/v1/memori/pending-facts/{DEFAULT_USER_ID}?workspace_id={ws}", owner_headers, {200})
        await check("analytics_owner", f"/api/v1/analytics/dashboard?workspace_id={ws}", owner_headers, {200})
        await check("agent_owner", f"/api/v1/agent-runs/{args.run_id}", owner_headers, {200})
        await check("agent_events_owner", f"/api/v1/agent-runs/{args.run_id}/events", owner_headers, {200})
        await check("study_owner", f"/api/v1/study/runs/{args.study_run_id}", owner_headers, {200})
        if foreign_headers:
            await check("documents_foreign", f"/api/v1/documents?workspace_id={ws}&limit=1", foreign_headers, {403, 404})
            await check("search_foreign", f"/api/v1/search/index?workspace_id={ws}&query=Iris", foreign_headers, {403, 404})
            await check("memory_foreign", f"/api/v1/memori/pending-facts/{DEFAULT_USER_ID}?workspace_id={ws}", foreign_headers, {403, 404})
            await check("analytics_foreign", f"/api/v1/analytics/dashboard?workspace_id={ws}", foreign_headers, {403, 404})
            await check("agent_foreign", f"/api/v1/agent-runs/{args.run_id}", foreign_headers, {403, 404})
            await check("study_foreign", f"/api/v1/study/runs/{args.study_run_id}", foreign_headers, {403, 404})

    result = {
        "tested_at": datetime.now(timezone.utc).isoformat(),
        "workspace_id": str(workspace_id),
        "foreign_account_available": foreign_id is not None,
        "checks": checks,
        "passed": sum(bool(item["pass"]) for item in checks.values()),
        "total": len(checks),
    }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"SUMMARY {result['passed']}/{result['total']} {output}", flush=True)
    return result


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace-id", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--study-run-id", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    return parser.parse_args()


if __name__ == "__main__":
    asyncio.run(run(parse_args()))
