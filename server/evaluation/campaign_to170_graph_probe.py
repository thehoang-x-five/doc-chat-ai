"""Owned two-user shared-edge deletion control; no graph extraction calls."""
import argparse
import asyncio
import json
from pathlib import Path
from uuid import UUID

from sqlalchemy import select, func

from app.db.models import MemoriEntity, MemoriEntityFact, MemoriFactGraphLink, MemoriKnowledgeGraph
from app.db.session import AsyncSessionLocal, async_engine
from evaluation.product_acceptance_round import AcceptanceProbe, _source_fingerprint, write_json
from evaluation.upload_chat_e2e import _auth


async def run(output):
    out = Path(output)
    out.mkdir(parents=True, exist_ok=False)
    setup = json.loads(Path('evaluation/results/final_verification_campaign/20261101_to170_live_v2/setup.json').read_text())
    assert setup['passed']
    f = setup['fixture']
    p, error, cleanup = AcceptanceProbe(out), None, False
    before = _source_fingerprint()
    ids = {}
    try:
        token = await _auth(UUID(f['actors']['UE']))
        p.accounts['UE'] = {'id': f['actors']['UE'], 'token': token}
        p.secret_values.append(token)
        async with AsyncSessionLocal() as db:
            own = f['UE_entity']
            other = MemoriEntity(external_id=f['actors']['UV'], workspace_id=UUID(f['workspace']))
            db.add(other)
            await db.flush()
            facts = [MemoriEntityFact(entity_id=eid, content=f'Edge evidence {out.name} {i}', memory_type='memory', source_type='manual')
                     for i, eid in enumerate((own, own, other.id))]
            edges = [MemoriKnowledgeGraph(entity_id=eid, subject_name='fixture', predicate='related_to',
                      object_name=out.name + suffix, memory_type='memory', source_type='manual') for eid, suffix in ((own, '-own'), (other.id, '-other'))]
            db.add_all([*facts, *edges])
            await db.flush()
            db.add_all([MemoriFactGraphLink(fact_id=facts[0].id, graph_id=edges[0].id),
                        MemoriFactGraphLink(fact_id=facts[1].id, graph_id=edges[0].id),
                        MemoriFactGraphLink(fact_id=facts[2].id, graph_id=edges[1].id)])
            ids = {'facts': [x.id for x in facts], 'edges': [x.id for x in edges]}
            await db.commit()
        for i in (0, 1):
            code, _ = await p.request('UE', 'DELETE', f"/memori/facts/{ids['facts'][i]}?workspace_id={f['workspace']}")
            async with AsyncSessionLocal() as db:
                first = await db.get(MemoriKnowledgeGraph, ids['edges'][0])
                second = await db.get(MemoriKnowledgeGraph, ids['edges'][1])
                other_fact = await db.get(MemoriEntityFact, ids['facts'][2])
                links = await db.scalar(select(func.count()).select_from(MemoriFactGraphLink).where(MemoriFactGraphLink.graph_id == ids['edges'][0]))
            p.record('shared_edge_delete_' + str(i), ['MEM-13'], code == 200 and
                (first is not None if i == 0 else first is None) and links == (1 if i == 0 else 0)
                and second is not None and other_fact is not None, remaining_own_edge_links=links,
                foreign_edge_preserved=second is not None, foreign_fact_preserved=other_fact is not None)
    except Exception as exc:
        error = type(exc).__name__
    finally:
        if 'UE' in p.accounts:
            code, _ = await p.request('UE', 'POST', '/auth/logout')
            cleanup = code == 200
        result = {'source_before': before, 'source_after': _source_fingerprint(), 'checks': p.results,
            'error_type': error, 'fixture_ids': ids, 'sessions_revoked': cleanup,
            'passed': error is None and cleanup and before == _source_fingerprint() and len(p.results) == 2 and all(c['status'] == 'PASS' for c in p.results),
            'scope': 'Two disposable users, seeded canonical PostgreSQL graph/link fixtures; actual fact-delete API. No Neo4j extraction, embedding or semantic graph-quality claim.'}
        write_json(out / 'probe.json', result)
        await p.client.aclose()
        await async_engine.dispose()
    return result['passed']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args().output_dir)) else 1)
