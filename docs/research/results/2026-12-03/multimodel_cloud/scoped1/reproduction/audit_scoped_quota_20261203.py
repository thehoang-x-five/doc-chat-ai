"""Inspect authorized account quota metadata without any generation requests."""
import asyncio
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from uuid import UUID

import multimodel_20261203 as base

HERE = Path(__file__).resolve().parent
ROOT = HERE / "results/multimodel_20261203_v6_completion2"
PARENT = ROOT.with_name("multimodel_20261203_v6_scoped1")
MODELS = ["gemini-3.1-flash-image", "gemini-2.5-flash", "gemini-3-flash"]


async def main():
    from app.db.models import User
    from app.db.session import AsyncSessionLocal
    from app.services.infrastructure.ai_providers import cloudcode_provider_service as cc
    from app.services.infrastructure.ai_providers.user_scope import user_ai_provider_scope

    pin = json.loads((PARENT / 'account_preflight.json').read_text())["pinned_account_sha256"]
    manager = await cc.init_cloudcode_manager()
    records = []
    try:
        async with AsyncSessionLocal() as db:
            user = await db.get(User, UUID(base.campaign.OWNER))
            if user is None:
                raise RuntimeError("AUTHORIZED_OWNER_MISSING")
            async with user_ai_provider_scope(db, user):
                accounts = list(manager._accounts_for_request())
                for account in accounts:
                    digest = hashlib.sha256(str(account.id).encode()).hexdigest()
                    row = {"account_tag": digest[:12], "is_campaign_pin": digest == pin,
                           "account_available": account.is_available,
                           "cached": {m: {"percentage": account.get_model_quota(m),
                                "known_model": m in account.quotas,
                                "reset_at_utc": account.quotas[m].reset_time.isoformat()
                                    if m in account.quotas and account.quotas[m].reset_time else None}
                                      for m in MODELS}}
                    if account.is_available:
                        try:
                            token = await asyncio.wait_for(manager._ensure_fresh_token(account), 30)
                            quotas = await asyncio.wait_for(manager._client.fetch_quota(token, account.token.project_id), 45)
                            row["fresh_metadata"] = {m: {"percentage": quotas[m].percentage,
                                "reset_at_utc": quotas[m].reset_time.isoformat() if quotas[m].reset_time else None}
                                if m in quotas else {"percentage": None, "missing": True} for m in MODELS}
                        except Exception as exc:
                            row["metadata_error_type"] = type(exc).__name__
                        await asyncio.sleep(1)
                    records.append(row)
    finally:
        await manager.close()
    summary = {"checked_at_utc": datetime.now(timezone.utc).isoformat(), "generation_calls": 0,
        "authorized_accounts": len(records), "available_accounts": sum(r["account_available"] for r in records),
        "by_model": {m: {"accounts_reporting_positive_fresh_quota": sum(
            (r.get("fresh_metadata", {}).get(m, {}).get("percentage") or 0) > 0 for r in records)} for m in MODELS},
        "quota_metadata_does_not_prove_generation_success": True, "accounts": records}
    base.write(ROOT / "quota_metadata_audit.json", summary)
    print(json.dumps(summary), flush=True)


if __name__ == "__main__":
    asyncio.run(main())
