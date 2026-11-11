import './legacy_frontend_guard.mjs';
// Separate real browser contexts and negative file selection, with no write forwarding.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
const inventoryOnly = process.argv.includes('--inventory-only');
if (!label || !/^[a-zA-Z0-9_-]+$/.test(label)) throw new Error('Unique label required');
const base = 'server/evaluation/results/final_verification_campaign';
const out = path.resolve(base, label);
await mkdir(out);
const setup = JSON.parse(await readFile(path.join(base, '20261031_to125_setup_v3/setup.json'), 'utf8'));
if (!setup.passed || !setup.admin_restored) throw new Error('Complete owned fixture batch required');
const result = { scope: 'Three separate browser contexts for fresh editor/viewer/outsider. Real profile/workspace reads; auth session injection is not a new form/OAuth login. Actual empty/no-extension/oversized File selection must reject without a POST. Environment inventory is not fault/load readiness.',
  checks: [], errors: [], blocked_writes: [], contexts: [] };
const sourceFiles = ['frontend/src/routes/Settings.tsx', 'frontend/src/routes/KnowledgeBase.tsx', 'frontend/src/lib/authStore.ts',
  'frontend/src/lib/api.ts', 'frontend/src/lib/queryClient.ts', 'frontend/src/App.tsx', 'frontend/src/utils/file.ts',
  'frontend/src/components/chat/FloatingChatBubble.tsx', 'server/app/main.py', 'server/app/queue/celery_app.py'];
async function fingerprint() {
  const hash = createHash('sha256');
  for (const name of sourceFiles) { hash.update(name); hash.update(await readFile(name)); }
  return hash.digest('hex');
}
const python = code => execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', `import base64;exec(base64.b64decode('${Buffer.from(code).toString('base64')}'))`],
  { encoding: 'utf8', timeout: 30000, stdio: ['ignore', 'pipe', 'pipe'] }).trim();
const check = (name, passed, case_ids) => {
  result.checks.push({ name, passed: Boolean(passed), case_ids }); console.log(name, passed ? 'PASS' : 'FAIL');
};
let browser;
const sessions = [];
try {
  result.source_before = await fingerprint();
  const environment = JSON.parse(await readFile(path.join(base, '20261031_to125_environment_v1/environment.json'), 'utf8'));
  result.worker_inventory = environment.workers;
  result.queue_routes = environment.configured_routes;
  result.external_dependencies = environment.external_dependencies;
  result.periodic_schedule = environment.periodic_schedule_task_names;
  result.reconcilers = JSON.parse(python("import ast,json\nfrom pathlib import Path\ntree=ast.parse(Path('app/main.py').read_text())\nprint(json.dumps(sorted({kw.value.value for node in ast.walk(tree) if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr=='create_task' for kw in node.keywords if kw.arg=='name' and isinstance(kw.value,ast.Constant)})))"));
  const schema = await (await fetch('http://127.0.0.1:8000/openapi.json', { signal: AbortSignal.timeout(15000) })).json();
  const paths = Object.keys(schema.paths);
  result.surface_groups = Object.fromEntries(['/api/v1/admin', '/api/v1/workspaces', '/api/v1/chat', '/api/v1/memori', '/api/rag'].map(prefix => [prefix, paths.filter(name => name.startsWith(prefix))]));
  result.floating_chat_source = 'frontend/src/components/chat/FloatingChatBubble.tsx';
  result.reconciler_scope = 'Named create_task declarations in startup source; not a process-kill, heartbeat or recovery proof.';
  check('worker_queue_dependency_inventory_complete', environment.passed && Object.keys(environment.workers).length === 6
    && environment.external_dependencies.length >= 7, ['ENV-05']);
  check('startup_reconciler_inventory_complete', ['agent-run-reconciler', 'agent-outbox-dispatcher', 'study-dispatch-reconciler', 'ingestion-dispatch-reconciler']
    .every(name => result.reconcilers.includes(name)), ['ENV-05']);
  check('admin_legacy_and_floating_surfaces_in_inventory', Object.values(result.surface_groups).every(rows => rows.length > 0), ['ENV-05']);
  result.conditional_dependencies = [];
  for (const [dependency, source, symbol] of [
    ['SMTP transport/mailbox', 'server/app/core/email.py', 'smtplib'],
    ['Google OAuth/consent', 'server/app/api/v1/auth.py', 'GoogleOAuth'],
    ['Public web and YouTube transcripts', 'server/app/services/documents/source_extraction_service.py', 'youtube_transcript_api'],
    ['Edge TTS speech service', 'server/app/services/study/study_artifact_export_service.py', 'edge_tts'],
  ]) {
    const content = await readFile(source);
    result.conditional_dependencies.push({ dependency, source, sha256: createHash('sha256').update(content).digest('hex'), symbol_present: content.toString('utf8').includes(symbol) });
  }
  check('conditional_mail_oauth_sources_and_tts_dependencies_in_inventory', result.conditional_dependencies.every(row => row.symbol_present), ['ENV-05']);
  if (!inventoryOnly) {
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  for (const role of ['UE', 'UV', 'UX']) {
    const uid = setup.fixture.actors[role];
    const wid = role === 'UX' ? setup.fixture.outsider_workspace : setup.fixture.shared_workspace;
    const actor = JSON.parse(python(`import asyncio,json\nfrom uuid import UUID\nfrom app.db.models import User\nfrom app.db.session import AsyncSessionLocal,async_engine\nfrom evaluation.upload_chat_e2e import _auth\nasync def main():\n async with AsyncSessionLocal() as db:\n  u=await db.get(User,UUID('${uid}')); assert u.full_name=='Disposable acceptance ${role}'\n  user={'id':str(u.id),'name':u.full_name,'role':u.role_global.lower()}\n print(json.dumps({'user':user,'token':await _auth(UUID('${uid}'))}))\n await async_engine.dispose()\nasyncio.run(main())`));
    sessions.push(actor.token);
    const context = await browser.createBrowserContext();
    const page = await context.newPage();
    await page.setViewport({ width: 1440, height: 900 });
    page.on('pageerror', error => result.errors.push(error.name));
    await page.evaluateOnNewDocument(({ actor, wid, role }) => {
      window.__to125InitialStorageEmpty = localStorage.length === 0 && sessionStorage.length === 0;
      localStorage.setItem('accessToken', actor.token);
      localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: actor.user, accessToken: actor.token, refreshToken: null }));
      localStorage.setItem('currentWorkspaceId', wid);
      localStorage.setItem('ocr_ink_language', 'en');
      sessionStorage.setItem('acceptance-context', role);
    }, { actor, wid, role });
    await page.setRequestInterception(true);
    page.on('request', req => {
      const url = new URL(req.url());
      const local = ['http://127.0.0.1:5173', 'http://localhost:5173', 'http://127.0.0.1:8000', 'http://localhost:8000'].includes(url.origin);
      if (local && !['GET', 'HEAD', 'OPTIONS'].includes(req.method())) {
        result.blocked_writes.push({ role, method: req.method(), path: url.pathname }); void req.abort('blockedbyclient');
      } else if (local || ['blob:', 'data:'].includes(url.protocol)) void req.continue();
      else void req.abort('blockedbyclient');
    });
    await page.goto('http://127.0.0.1:5173/settings', { waitUntil: 'networkidle2', timeout: 45000 });
    await page.waitForFunction(name => document.querySelector('[aria-labelledby="settings-profile"]')?.textContent.includes(name), {}, actor.user.name);
    const state = await page.evaluate(async ({ token, role }) => {
      const read = async route => (await fetch('http://127.0.0.1:8000/api/v1' + route, { headers: { Authorization: `Bearer ${token}` } })).json();
      const user = await read('/auth/me'), spaces = await read('/workspaces');
      return { initially_empty: window.__to125InitialStorageEmpty, principal: user.id,
        stored_principal: JSON.parse(localStorage.getItem('ocr-ink-auth')).user.id,
        workspace_ids: spaces.workspaces.map(row => row.id), marker: sessionStorage.getItem('acceptance-context') === role };
    }, { token: actor.token, role });
    result.contexts.push({ role, user_id: uid, workspace_id: wid, ...state });
    check(role + '_context_has_isolated_storage', state.initially_empty && state.marker && state.stored_principal === uid, ['SETUP-05']);
    check(role + '_live_principal_and_workspace_match', state.principal === uid && state.workspace_ids.length === 1 && state.workspace_ids[0] === wid, ['SETUP-05']);
    if (role === 'UV') {
      await page.goto('http://127.0.0.1:5173/knowledge', { waitUntil: 'networkidle2' });
      for (const [name, size, expected] of [['empty.txt', 0, 'Empty file'], ['missing_extension', 15, 'not supported'], ['oversized.txt', 50 * 1024 * 1024 + 1, 'maximum size']]) {
        await page.waitForFunction(() => !document.querySelector('[class*="fixed"][class*="bottom-6"] p'));
        await page.click('button[title="Add material"]');
        await page.waitForSelector('input[type="file"][multiple]');
        await page.$eval('input[type="file"][multiple]', (input, { name, size }) => {
          const transfer = new DataTransfer(); transfer.items.add(new File([new Uint8Array(size)], name, { type: 'text/plain' }));
          input.files = transfer.files; input.dispatchEvent(new Event('change', { bubbles: true }));
        }, { name, size });
        await page.waitForFunction(expected => [...document.querySelectorAll('[class*="fixed"][class*="bottom-6"] p')].some(el => el.textContent.includes(expected)), {}, expected);
        check('browser_rejects_' + name + '_before_POST', !result.blocked_writes.length, ['UPLOAD-03']);
      }
      await page.screenshot({ path: path.join(out, 'oversized_file_rejected.png') });
    }
  }
  }
} catch (error) {
  result.error_type = error.name;
  result.error_message = String(error.message).slice(0, 250);
} finally {
  if (browser) await browser.close();
  result.source_after = await fingerprint();
  result.passed = !result.error_type && !result.errors.length && !result.blocked_writes.length && result.source_before === result.source_after
    && result.checks.length === (inventoryOnly ? 4 : 13) && result.checks.every(row => row.passed);
  if (inventoryOnly) result.scope = 'Read-only worker/queue/startup-reconciler and mounted/conditional dependency inventory, including floating Chat/admin/legacy surfaces. No browser sessions, jobs, external delivery, recovery or load test.';
  if (result.passed) {
    result.browser_sessions_revoked = true;
    for (const token of sessions) {
      const response = await fetch('http://127.0.0.1:8000/api/v1/auth/logout', { method: 'POST', headers: { Authorization: `Bearer ${token}` }, signal: AbortSignal.timeout(15000) });
      if (!response.ok) result.browser_sessions_revoked = false;
    }
    result.passed = result.browser_sessions_revoked;
  }
  await writeFile(path.join(out, 'probe.json'), JSON.stringify(result, null, 2) + '\n');
}
console.log(JSON.stringify({ passed: result.passed, checks: result.checks.length, error_type: result.error_type }));
process.exitCode = result.passed ? 0 : 1;
