"""Serving HTTP memory lifecycle and Notebook admission; no provider calls or old-data cleanup."""
import argparse
import asyncio
from datetime import datetime, timezone
import logging
from pathlib import Path
import sys
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import httpx
from sqlalchemy import func, select, update
from app.db.models import AgentDefinition, AgentMemoryAudit, AgentMemoryEmbedding, AgentMemoryEntry, AgentRun, RefreshToken
from app.db.session import AsyncSessionLocal, async_engine
from evaluation.huhuhu_workspace_acceptance import HuhuhuAcceptance, WORKSPACE, digest, protected_snapshot


class ScopedAcceptance(HuhuhuAcceptance):
    async def snapshot(self, original_agents, original_memory):
        async with AsyncSessionLocal() as db:
            result = await protected_snapshot(db)
            for key, model, identifiers in [('agents', AgentDefinition, original_agents), ('memory', AgentMemoryEntry, original_memory)]:
                rows = [dict(row) for row in (await db.execute(select(model.__table__).where(model.id.in_(identifiers)).order_by(model.id))).mappings()]
                result[key] = {'count': len(rows), 'sha256': digest(rows)}
            return result

    async def lifecycle(self, kind, target):
        route = f'/agents/memory/{kind}/{target}'
        async def request(method, tail='', **kwargs):
            return await self.request(method, route + tail, params=self.scope, **kwargs)
        first = await request('POST', expected=201, json={'content': f'QA {kind}: prefer short examples', 'expiry_days': 7})
        second = await request('POST', expected=201, json={'content': f'QA {kind}: use Python examples', 'expiry_days': 7})
        self.state.setdefault('memory_ids', []).extend([first['id'], second['id']])
        changed = await request('PUT', '/' + first['id'], json={'content': f'QA {kind}: corrected preference', 'expected_revision': 1})
        self.check(kind + '_update_keeps_absolute_expiry', changed['revision'] == 2 and first['expires_at'] == changed['expires_at'])
        await request('PUT', '/' + first['id'], expected=409, json={'content': 'stale', 'expected_revision': 1})
        self.check(kind + '_stale_revision_rejected', True)
        restored = await request('POST', '/' + first['id'] + '/restore', json={'expected_revision': 2, 'target_revision': 1})
        self.check(kind + '_restore_original_as_new_revision', restored['revision'] == 3 and restored['content'] == first['content'])
        sources = [{'id': restored['id'], 'expected_revision': 3}, {'id': second['id'], 'expected_revision': 1}]
        body = {'id': str(uuid4()), 'content': f'QA {kind}: reviewed merged preference', 'sources': sources, 'expiry_days': 7}
        merged = await request('POST', '/merge', expected=201, json=body)
        self.state['memory_ids'].append(merged['id'])
        replay = await request('POST', '/merge', expected=201, json=body)
        listed = await request('GET')
        self.check(kind + '_merge_hides_originals_and_replays', replay['id'] == merged['id'] and [row['id'] for row in listed['items']] == [merged['id']])
        await request('POST', '/' + merged['id'] + '/undo-merge', json={'expected_revision': 1})
        listed = await request('GET')
        self.check(kind + '_undo_restores_both_originals', {row['id'] for row in listed['items']} == {first['id'], second['id']})
        body = {**body, 'id': str(uuid4()), 'sources': [{'id': row['id'], 'expected_revision': row['revision']} for row in listed['items']]}
        merged = await request('POST', '/merge', expected=201, json=body)
        self.state['memory_ids'].append(merged['id'])
        await request('POST', '/' + merged['id'] + '/review', json={'expected_revision': 1, 'action': 'delete'})
        await request('POST', '/' + merged['id'] + '/restore', expected=404, json={'expected_revision': 2, 'target_revision': 1})
        listed = await request('GET')
        async with AsyncSessionLocal() as db:
            keys = [UUID(value) for value in self.state['memory_ids']]
            retained = await db.scalar(select(func.count()).select_from(AgentMemoryEntry).where(AgentMemoryEntry.id.in_(keys), AgentMemoryEntry.content != ''))
            snapshots = await db.scalar(select(func.count()).select_from(AgentMemoryAudit).where(AgentMemoryAudit.entry_id.in_(keys), AgentMemoryAudit.snapshot_json != {}))
            vectors = await db.scalar(select(func.count()).select_from(AgentMemoryEmbedding).where(AgentMemoryEmbedding.entry_id.in_(keys)))
        self.check(kind + '_delete_purges_merged_originals_snapshots_vectors', not listed['items'] and retained == snapshots == vectors == 0)

    async def run(self):
        before = None
        self.state['scope'] = 'Actual serving HTTP in confirmed huhuhu. New QA Agent/group memory only; Notebook admission/reset. Zero provider calls, not AI-quality acceptance.'
        try:
            async with httpx.AsyncClient(base_url='http://127.0.0.1:8000', timeout=30, trust_env=False) as self.client:
                await self.setup()
                async with AsyncSessionLocal() as db:
                    original_agents = list(await db.scalars(select(AgentDefinition.id).where(AgentDefinition.workspace_id == WORKSPACE)))
                    original_memory = list(await db.scalars(select(AgentMemoryEntry.id).where(AgentMemoryEntry.workspace_id == WORKSPACE)))
                before = await self.snapshot(original_agents, original_memory)
                agents = []
                for suffix in ('A', 'B'):
                    agents.append(await self.request('POST', '/agents', params=self.scope, expected=201, json={
                        'name': 'QA Memory21/11 - ' + suffix, 'config': {'capability': 'AssistantAgent', 'model': self.state['model'], 'tool_ids': []}}))
                self.state['qa_agents'] = agents
                room = await self.request('POST', '/agents/groups', params=self.scope, expected=201, json={
                    'name': 'QA Memory21/11 - lifecycle', 'member_ids': [row['id'] for row in agents],
                    'coordinator_id': agents[0]['id'], 'document_ids': [], 'skill_ids': [], 'memory': [], 'max_rounds': 2})
                target = room.get('id') or room.get('conversation_id')
                self.state['conversations'].append({'id': target, 'surface': 'group'})
                await self.lifecycle('agent', agents[0]['id'])
                await self.lifecycle('group', target)
                page = 'draft-' + str(uuid4())
                self.state['notebook_page'] = page
                route = '/study/notebook-assistant/' + page
                history = await self.request('GET', route, params=self.scope)
                self.check('notebook_new_page_empty_without_hidden_chat', history['revision'] == 0 and not history['messages'])
                await self.request('POST', route + '/stream', expected=422, json={**self.scope, 'question': 'Describe image',
                    'expected_revision': 0, 'idempotency_key': str(uuid4()), 'has_image': True, 'image_data': 'https://example.invalid/x.png', 'image_mime_type': 'image/png'})
                self.check('notebook_remote_image_rejected_before_provider', True)
                reset = await self.request('DELETE', route, params={**self.scope, 'expected_revision': 0})
                self.check('notebook_reset_empty_page_is_scoped', not reset['messages'])
        except Exception as exc:
            self.state['error'] = str(exc) if isinstance(exc, RuntimeError) else type(exc).__name__
        finally:
            if before is not None:
                after = await self.snapshot(original_agents, original_memory)
                self.state.update(protected_before=before, protected_after=after)
                self.check('original_documents_versions_agents_skills_memory_unchanged', before == after)
            async with AsyncSessionLocal() as db:
                await db.execute(update(RefreshToken).where(RefreshToken.id == self.session_id).values(revoked_at=datetime.now(timezone.utc)))
                await db.commit()
                active = await db.scalar(select(func.count()).select_from(AgentRun).where(AgentRun.workspace_id == WORKSPACE, AgentRun.status.in_(['running', 'resume_queued'])))
            self.state.update(finished_at=datetime.now(timezone.utc).isoformat(), evaluation_session_revoked=True,
                active_agent_runs=active, pass_checks=not self.state.get('error') and bool(self.state['checks']) and all(row['passed'] for row in self.state['checks']))
            self.save()
            await async_engine.dispose()
        return self.state


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--resume', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Use a fresh receipt')
    logging.basicConfig(level=logging.WARNING)
    result = asyncio.run(ScopedAcceptance(args).run())
    print({'passed': result['pass_checks'], 'checks': len(result['checks']), 'error': result.get('error'), 'live_requests': result['live_requests']})
    raise SystemExit(0 if result['pass_checks'] else 1)
