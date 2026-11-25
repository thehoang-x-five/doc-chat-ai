// Read-only huhuhu acceptance. Only two owned QA auth sessions are created/revoked.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { createHash, randomUUID } from 'node:crypto';
import { readFile, writeFile } from 'node:fs/promises';

const label = process.argv[2];
assert.match(label || '', /^[a-z0-9-]+$/);
const origin = 'http://127.0.0.1:5173';
const result = { scope: 'Serving Notebook auth/ACL/schema/history and rejected input only. No model or business-data writes.', checks: [], source_sha256: {} };
const python = input => execFileSync('docker', ['exec', '-i', '-w', '/app', 'thedocai-backend', 'python', '-'], { input, encoding: 'utf8', maxBuffer: 4 * 1024 * 1024 });
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); console.log(`${passed ? 'PASS' : 'FAIL'} ${name}`); assert(passed, name); };
const snapshotCode = `async def notebook_snapshot(db):
 result={}
 for table,condition in [('notebook_assistant_threads','TRUE'),('notebook_assistant_turns','TRUE'),('notebook_edit_proposals','TRUE'),('memori_entity_facts',"memory_type='study'")]:
  rows=list((await db.execute(text('SELECT to_jsonb(t) FROM '+table+' t WHERE '+condition+' ORDER BY id'))).scalars())
  result[table]={'count':len(rows),'sha256':hashlib.sha256(json.dumps(rows,sort_keys=True,default=str,ensure_ascii=False).encode()).hexdigest()}
 return result
`;
let state;
try {
  for (const file of ['server/app/services/study/notebook_workspace.py', 'server/app/services/study/notebook_edit_contract.py',
    'server/app/services/study/notebook_assistant_service.py', 'server/app/services/study/document_file_repository.py',
    'server/app/api/v1/notebook_assistant.py', 'server/app/api/v1/memori.py', 'server/app/db/notebook_assistant_models.py',
    'server/app/schemas/notebook_assistant.py', 'server/alembic/versions/add_notebook_threads_proposals.py',
    'fe/src/components/notebook/NoteCompanion.tsx', 'fe/src/components/notebook/NotebookNotes.tsx',
    'fe/src/components/notebook/NoteEditProposals.tsx', 'fe/src/lib/notebookEdits.ts']) {
    result.source_sha256[file] = createHash('sha256').update(await readFile(file)).digest('hex');
  }
  state = JSON.parse(python(`import asyncio,json,hashlib,logging
from uuid import UUID,uuid4
from sqlalchemy import select,text
from app.db.models import User,Workspace,WorkspaceUser,RefreshToken,MemoriEntity,MemoriEntityFact
from app.db.session import AsyncSessionLocal,async_engine
from app.core.security import create_token_pair
from evaluation.huhuhu_workspace_acceptance import protected_snapshot
${snapshotCode}
async def main():
 async with AsyncSessionLocal() as db:
  workspace=await db.get(Workspace,UUID('322ee8a9-ddc2-445d-9f71-af0b9f91829b'))
  assert workspace and workspace.name=='huhuhu'
  owner=await db.get(User,workspace.owner_id)
  assert owner and owner.is_active
  assert await db.scalar(select(WorkspaceUser.user_id).where(WorkspaceUser.user_id==owner.id,WorkspaceUser.workspace_id==workspace.id))
  other=await db.scalar(select(User).where(User.id!=owner.id,User.is_active.is_(True)).order_by(User.id).limit(1))
  assert other is not None
  note=await db.scalar(select(MemoriEntityFact.id).join(MemoriEntity).where(MemoriEntity.external_id==str(owner.id),MemoriEntity.workspace_id==workspace.id,MemoriEntityFact.memory_type=='study').order_by(MemoriEntityFact.id).limit(1))
  before=await protected_snapshot(db); notebook=await notebook_snapshot(db)
  entries=[]
  for kind,user in [('owner',owner),('other',other)]:
   sid=uuid4(); pair,digest,expiry=create_token_pair(str(user.id),user.role_global,str(sid))
   db.add(RefreshToken(id=sid,user_id=user.id,token_hash=digest,expires_at=expiry,ip_address='127.0.0.1'))
   entries.append({'kind':kind,'id':str(sid),'token':pair.access_token})
  await db.commit()
  value={'workspace':str(workspace.id),'page_key':'note-'+str(note) if note else 'draft-'+str(uuid4()),'saved_page':bool(note),'entries':entries,'before':before,'notebook_before':notebook}
 await async_engine.dispose(); return value
logging.disable(logging.CRITICAL)
print(json.dumps(asyncio.run(main())))`).trim().split('\n').at(-1));
  result.workspace_id = state.workspace;
  result.saved_page_used = state.saved_page;
  const owner = state.entries.find(item => item.kind === 'owner').token;
  const other = state.entries.find(item => item.kind === 'other').token;
  const base = `/api/v1/study/notebook-assistant/${state.page_key}`;
  const request = (path, token = owner, body) => fetch(origin + path, {
    method: body ? 'POST' : 'GET', headers: { ...(token ? { Authorization: `Bearer ${token}` } : {}), ...(body ? { 'Content-Type': 'application/json' } : {}) },
    ...(body ? { body: JSON.stringify(body) } : {}), signal: AbortSignal.timeout(15000), cache: 'no-store',
  });
  const query = `workspace_id=${state.workspace}`;
  check('anonymous_catalog_denied', (await request(`${base}/threads?${query}`, null)).status === 401);
  const catalog = await request(`${base}/threads?${query}`);
  const catalogData = await catalog.json();
  check('owner_catalog_no_store', catalog.status === 200 && catalog.headers.get('cache-control') === 'no-store' && Array.isArray(catalogData.items));
  const history = await request(`${base}?${query}`);
  const historyData = await history.json();
  check('legacy_default_history_readable', history.status === 200 && historyData.page_key === state.page_key && Number.isInteger(historyData.revision) && Array.isArray(historyData.messages));
  const proposals = await request(`${base}/proposals?${query}`);
  const proposalData = await proposals.json();
  check('owner_proposals_no_store', proposals.status === 200 && proposals.headers.get('cache-control') === 'no-store' && Array.isArray(proposalData.items));
  const explicit = catalogData.items.find(row => !row.is_default)?.id;
  const threadQuery = query + (explicit ? '&thread_id=' + explicit : '');
  for (let round = 0; round < 5; round++) {
    const responses = await Promise.all([request(`${base}/threads?${query}`),
      request(`${base}?${threadQuery}`), request(`${base}/proposals?${threadQuery}`)]);
    result.concurrent_statuses = [...(result.concurrent_statuses || []), responses.map(response => response.status)];
    check('concurrent_catalog_history_proposals_no_busy_' + round,
      responses.every(response => response.status === 200));
    await Promise.all(responses.map(response => response.arrayBuffer()));
  }
  const cross = await request(`${base}/threads?${query}`, other);
  check('cross_owner_has_no_saved_page_access', state.saved_page ? cross.status === 404 : cross.status === 404 || cross.status === 200 && (await cross.json()).items.length === 0);
  check('guessed_thread_history_denied', (await request(`${base}?${query}&thread_id=${randomUUID()}`)).status === 404);
  check('guessed_thread_proposals_denied', (await request(`${base}/proposals?${query}&thread_id=${randomUUID()}`)).status === 404);
  check('unknown_workspace_denied', (await request(`${base}/threads?workspace_id=${randomUUID()}`)).status === 404);
  check('invalid_page_key_rejected', (await request(`/api/v1/study/notebook-assistant/note-0/threads?${query}`)).status === 422);
  check('create_rejects_client_authority', (await request(`${base}/threads`, owner, { workspace_id: state.workspace, idempotency_key: randomUUID(), grants: ['all'] })).status === 422);
  const body = { workspace_id: state.workspace, thread_id: randomUUID(), message_id: randomUUID(), operation: 'replace', page_hash: '0'.repeat(64), start: 0, end: 1, idempotency_key: randomUUID() };
  check('proposal_rejects_client_output', (await request(`${base}/proposals`, owner, { ...body, replacement: 'Not authoritative' })).status === 422);
  check('proposal_missing_thread_never_writes', (await request(`${base}/proposals`, owner, body)).status === (state.saved_page ? 404 : 409));
  check('resolve_missing_proposal_never_writes', (await request(`${base}/proposals/${randomUUID()}/resolve`, owner, { workspace_id: state.workspace, decision: 'reject', expected_page_hash: '0'.repeat(64) })).status === (state.saved_page ? 404 : 409));
} catch (error) { result.failure = error.message; process.exitCode = 1; }
finally {
  if (state) {
    const cleanup = JSON.parse(python(`import asyncio,json,hashlib,logging
from uuid import UUID
from datetime import datetime,timezone
from sqlalchemy import text,update
from app.db.models import RefreshToken
from app.db.session import AsyncSessionLocal,async_engine
from evaluation.huhuhu_workspace_acceptance import protected_snapshot
${snapshotCode}
async def main():
 async with AsyncSessionLocal() as db:
  revoked=await db.execute(update(RefreshToken).where(RefreshToken.id.in_([UUID(value) for value in ${JSON.stringify(state.entries.map(item => item.id))}])).values(revoked_at=datetime.now(timezone.utc)))
  await db.commit(); after=await protected_snapshot(db); notebook=await notebook_snapshot(db)
  value={'sessions_revoked':revoked.rowcount,'after':after,'notebook_after':notebook}
 await async_engine.dispose(); return value
logging.disable(logging.CRITICAL)
print(json.dumps(asyncio.run(main())))`).trim().split('\n').at(-1));
    result.sessions_revoked = cleanup.sessions_revoked;
    result.protected_unchanged = JSON.stringify(cleanup.after) === JSON.stringify(state.before);
    result.notebook_unchanged = JSON.stringify(cleanup.notebook_after) === JSON.stringify(state.notebook_before);
    check('qa_sessions_revoked', cleanup.sessions_revoked === 2);
    check('documents_agents_skills_memory_unchanged', result.protected_unchanged);
    check('notebook_notes_history_proposals_unchanged', result.notebook_unchanged);
  }
  result.passed = !result.failure && result.checks.every(item => item.passed);
  await writeFile(`server/evaluation/results/notebook-serving-${label}.json`, JSON.stringify(result, null, 2), { flag: 'wx' });
}
