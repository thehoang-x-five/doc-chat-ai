"""Close missing scoped UUID/pending boundaries using retained disposable sessions."""
import argparse
import asyncio
import json
from pathlib import Path
from uuid import UUID, uuid4

from sqlalchemy import select, func

from app.db.models import AgentRun, MemoriEntityFact, MemoriKnowledgeGraph, MemoriPendingFact
from app.db.session import AsyncSessionLocal, async_engine
from app.services.memori.pending_fact_service import PendingFactService
from evaluation.product_acceptance_round import AcceptanceProbe, _source_fingerprint, write_json
from evaluation.upload_chat_e2e import _auth


async def run(output):
    out = Path(output)
    out.mkdir(parents=True, exist_ok=False)
    setup = json.loads(Path('evaluation/results/final_verification_campaign/20261101_to170_live_v3/setup.json').read_text())
    assert setup['passed']
    f = setup['fixture']
    p = AcceptanceProbe(out)
    before = _source_fingerprint()
    error = None
    try:
        for actor in ('UE', 'UX'):
            token = await _auth(UUID(f['actors'][actor]))
            p.accounts[actor] = {'id': f['actors'][actor], 'token': token}
            p.secret_values.append(token)
        run_id = uuid4()
        async with AsyncSessionLocal() as db:
            db.add(AgentRun(id=run_id, user_id=UUID(f['actors']['UE']), workspace_id=UUID(f['workspace']),
                goal='Labelled terminal ACL fixture; no workflow execution', route='multi_agent', variant='p1',
                status='failed', workflow_version='fixture-only:v1', provenance_json={'acceptance_fixture': True}))
            await db.commit()
        for actor in ('UE', 'UX'):
            code, body = await p.request(actor, 'GET', f'/agent-runs/{run_id}')
            p.record('agent_run_' + actor, ['ACL-07'], code == (200 if actor == 'UE' else 404))
            code, body = await p.request(actor, 'POST', '/search/details', body={'chunk_ids': [f['chunk']]})
            p.record('chunk_details_' + actor, ['ACL-07'], code == 200 and
                (len(body) == 1 and body[0]['id'] == f['chunk'] if actor == 'UE' else body == []))
        uid, wid = f['actors']['UE'], f['workspace']
        marker = 'Pending staged-only marker ' + out.name
        async with AsyncSessionLocal() as db:
            pending = await PendingFactService(db).create_candidates(entity_id=uid, workspace_id=UUID(wid), conversation_id=None, facts=[marker])
            await db.commit()
        code, result = await p.request('UE', 'POST', f'/memori/recall?workspace_id={wid}', body={'query': marker, 'limit': 10, 'entity_id': uid})
        graph_code, graph = await p.request('UE', 'GET', f'/memori/knowledge-graph/{uid}?workspace_id={wid}')
        async with AsyncSessionLocal() as db:
            active = await db.scalar(select(func.count()).select_from(MemoriEntityFact).where(MemoriEntityFact.entity_id == f['UE_entity'], MemoriEntityFact.content == marker))
            edges = await db.scalar(select(func.count()).select_from(MemoriKnowledgeGraph).where(MemoriKnowledgeGraph.entity_id == f['UE_entity']))
        p.record('pending_is_not_recalled_or_published_as_graph', ['MEM-08'], code == graph_code == 200 and active == edges == 0
            and marker not in str(result) and marker not in str(graph), active_rows=active, graph_rows=edges,
            scope='Actual recall query and graph API; no extraction/generation quality claim')
        code, _ = await p.request('UE', 'DELETE', f'/memori/pending-facts/{uid}/{pending[0]}?workspace_id={wid}')
        async with AsyncSessionLocal() as db:
            active = await db.scalar(select(func.count()).select_from(MemoriEntityFact).where(MemoriEntityFact.entity_id == f['UE_entity'], MemoriEntityFact.content == marker))
            candidate = await db.get(MemoriPendingFact, pending[0])
        p.record('reject_keeps_pending_marker_out_of_active_memory', ['MEM-09'], code == 200 and candidate is None and active == 0)
    except Exception as exc:
        error = type(exc).__name__
    finally:
        cleanup = []
        for actor in p.accounts:
            code, _ = await p.request(actor, 'POST', '/auth/logout')
            cleanup.append(code == 200)
        write_json(out / 'probe.json', {'source_before': before, 'source_after': _source_fingerprint(),
            'checks': p.results, 'requests': p.requests, 'error_type': error, 'sessions_revoked': all(cleanup),
            'passed': error is None and before == _source_fingerprint() and all(cleanup) and len(p.results) == 6
                and all(r['status'] == 'PASS' for r in p.results),
            'scope': 'Owned seeded terminal AgentRun and pending marker; actual HTTP ACL/recall/graph. Not an Agent generation, dataset or active-job mutation.'})
        await p.client.aclose()
        await async_engine.dispose()
    return error is None and len(p.results) == 6 and all(r['status'] == 'PASS' for r in p.results) and all(cleanup)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args().output_dir)) else 1)
