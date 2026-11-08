"""Pending visibility regression; query echo is not a recalled fact."""
import argparse
import asyncio
import json
from pathlib import Path
from uuid import UUID

from sqlalchemy import select, func

from app.db.models import MemoriEntity, MemoriEntityFact, MemoriKnowledgeGraph, MemoriPendingFact
from app.db.session import AsyncSessionLocal, async_engine
from app.services.memori.pending_fact_service import PendingFactService
from evaluation.product_acceptance_round import AcceptanceProbe, _source_fingerprint, write_json
from evaluation.upload_chat_e2e import _auth


async def run(output):
    out = Path(output)
    out.mkdir(parents=True, exist_ok=False)
    setup = json.loads(Path('evaluation/results/final_verification_campaign/20261101_to170_live_v3/setup.json').read_text())
    assert setup['passed']
    fixture = setup['fixture']
    uid, wid = fixture['actors']['UV'], fixture['workspace']
    p, error = AcceptanceProbe(out), None
    before = _source_fingerprint()
    cleanup = False
    try:
        token = await _auth(UUID(uid))
        p.accounts['UV'] = {'id': uid, 'token': token}
        p.secret_values.append(token)
        marker = 'Pending staged-only marker ' + out.name
        async with AsyncSessionLocal() as db:
            pending = await PendingFactService(db).create_candidates(entity_id=uid, workspace_id=UUID(wid), conversation_id=None, facts=[marker])
            entity = await db.scalar(select(MemoriEntity.id).where(MemoriEntity.external_id == uid, MemoriEntity.workspace_id == UUID(wid)))
            await db.commit()
        code, result = await p.request('UV', 'POST', f'/memori/recall?workspace_id={wid}', body={'query': marker, 'limit': 10, 'entity_id': uid})
        graph_code, graph = await p.request('UV', 'GET', f'/memori/knowledge-graph/{uid}?workspace_id={wid}')
        async with AsyncSessionLocal() as db:
            active = await db.scalar(select(func.count()).select_from(MemoriEntityFact).where(MemoriEntityFact.entity_id == entity, MemoriEntityFact.content == marker))
            edges = await db.scalar(select(func.count()).select_from(MemoriKnowledgeGraph).where(MemoriKnowledgeGraph.entity_id == entity))
        # RecallResponse.query deliberately echoes the request; only facts count.
        facts = result.get('facts', []) if isinstance(result, dict) else []
        p.record('pending_is_not_recalled_or_published_as_graph', ['MEM-08'], code == graph_code == 200 and active == edges == 0
            and all(row.get('content') != marker for row in facts) and marker not in str(graph),
            query_echo_present=result.get('query') == marker, returned_fact_count=len(facts), active_rows=active, graph_rows=edges)
        code, _ = await p.request('UV', 'DELETE', f'/memori/pending-facts/{uid}/{pending[0]}?workspace_id={wid}')
        async with AsyncSessionLocal() as db:
            active = await db.scalar(select(func.count()).select_from(MemoriEntityFact).where(MemoriEntityFact.entity_id == entity, MemoriEntityFact.content == marker))
            candidate = await db.get(MemoriPendingFact, pending[0])
        p.record('reject_does_not_create_active_fact', ['MEM-09'], code == 200 and candidate is None and active == 0)
    except Exception as exc:
        error = type(exc).__name__
    finally:
        if 'UV' in p.accounts:
            code, _ = await p.request('UV', 'POST', '/auth/logout')
            cleanup = code == 200
        result = {'checks': p.results, 'source_before': before, 'source_after': _source_fingerprint(), 'error_type': error,
            'sessions_revoked': cleanup, 'passed': error is None and cleanup and before == _source_fingerprint()
                and len(p.results) == 2 and all(c['status'] == 'PASS' for c in p.results),
            'scope': 'Seeded candidate for fresh viewer fixture. Actual recall/graph endpoints; query echo excluded from facts. No extraction/provider/research claim.'}
        write_json(out / 'probe.json', result)
        await p.client.aclose()
        await async_engine.dispose()
    return result['passed']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args().output_dir)) else 1)
