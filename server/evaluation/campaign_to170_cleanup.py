"""Revoke only this batch's retained disposable auth sessions, preserving data."""
import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID

import httpx
from sqlalchemy import select, func

from app.db.models import RefreshToken, User
from app.db.session import AsyncSessionLocal, async_engine
from evaluation.product_acceptance_round import write_json, _source_fingerprint
from evaluation.upload_chat_e2e import _auth


async def run(output):
    out = Path(output)
    out.mkdir(parents=True, exist_ok=False)
    before, rows = _source_fingerprint(), []
    async with httpx.AsyncClient(base_url='http://127.0.0.1:8000/api/v1', timeout=30, trust_env=False) as client:
        for label in ('20261101_to170_live_v1', '20261101_to170_live_v2', '20261101_to170_live_v3'):
            setup = json.loads((Path('evaluation/results/final_verification_campaign') / label / 'setup.json').read_text())
            for actor, uid in setup['fixture']['actors'].items():
                async with AsyncSessionLocal() as db:
                    user = await db.get(User, UUID(uid))
                    assert user.full_name == 'Disposable acceptance ' + actor and user.role_global == 'USER'
                    active = await db.scalar(select(func.count()).select_from(RefreshToken).where(
                        RefreshToken.user_id == UUID(uid), RefreshToken.revoked_at.is_(None), RefreshToken.expires_at > datetime.now(timezone.utc)))
                codes = []
                for _ in range(active):
                    token = await _auth(UUID(uid))
                    response = await client.post('/auth/logout', headers={'Authorization': 'Bearer ' + token})
                    codes.append(response.status_code)
                async with AsyncSessionLocal() as db:
                    remaining = await db.scalar(select(func.count()).select_from(RefreshToken).where(
                        RefreshToken.user_id == UUID(uid), RefreshToken.revoked_at.is_(None), RefreshToken.expires_at > datetime.now(timezone.utc)))
                rows.append({'label': label, 'actor': actor, 'user_id': uid, 'active_before': active,
                    'logout_statuses': codes, 'active_after': remaining, 'passed': remaining == 0 and all(c == 200 for c in codes)})
    result = {'rows': rows, 'source_before': before, 'source_after': _source_fingerprint(),
        'passed': len(rows) == 12 and all(r['passed'] for r in rows) and before == _source_fingerprint(),
        'scope': 'Only twelve explicitly owned fixture principals, real logout when needed and DB verification. Workspaces, failed runs, observations and earlier error receipts retained.'}
    write_json(out / 'probe.json', result)
    await async_engine.dispose()
    print(json.dumps({'passed': result['passed'], 'principals': len(rows), 'revoked_sessions': sum(r['active_before'] for r in rows)}))
    return result['passed']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args().output_dir)) else 1)
