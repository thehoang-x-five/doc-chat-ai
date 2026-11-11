import './legacy_frontend_guard.mjs';
// Real owned Memory controls; injected valid local sessions are not OAuth tests.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
if (!/^[A-Za-z0-9_-]+$/.test(label || '')) throw Error('Unique label required');
const base = 'server/evaluation/results/final_verification_campaign';
const out = path.resolve(base, label);
await mkdir(out);
const setupLabel = process.argv[3] || '20261101_to170_live_v2';
if (!/^[A-Za-z0-9_-]+$/.test(setupLabel)) throw Error('Simple setup label required');
const setup = JSON.parse(await readFile(path.join(base, setupLabel, 'setup.json'), 'utf8'));
if (!setup.passed) throw Error('Successful owned setup required');
const fixture = setup.fixture, origin = 'http://127.0.0.1:5173', api = 'http://127.0.0.1:8000/api/v1';
const sourceFiles = ['frontend/src/routes/MemoryManagement.tsx', 'frontend/src/components/memori/FactManagementPanel.tsx',
  'frontend/src/hooks/useMemori.ts', 'frontend/src/lib/api.ts', 'frontend/src/lib/authStore.ts', 'frontend/src/lib/queryClient.ts'];
const hash = async () => { const h = createHash('sha256'); for (const f of sourceFiles) { h.update(f); h.update(await readFile(f)); } return h.digest('hex'); };
const python = code => execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', `import base64;exec(base64.b64decode('${Buffer.from(code).toString('base64')}'))`],
  { encoding: 'utf8', timeout: 30000, stdio: ['ignore', 'pipe', 'pipe'] }).trim();
const result = { checks: [], errors: [], requests: [], views: [], source_files: sourceFiles,
  scope: 'Actual owned Memory creation/type/pin/importance/browser reload, live API and session cleanup. Valid fixture session injection, not a form/OAuth login. No provider generation, graph-quality, KPI or whole-app acceptance.' };
const check = (name, passed, case_ids) => { result.checks.push({ name, passed: !!passed, case_ids }); console.log(name, passed ? 'PASS' : 'FAIL'); };
const tokens = [];
let browser, token;
async function request(method, route, body) {
  const response = await fetch(api + route, { method, headers: { Authorization: `Bearer ${token}`, ...(body ? { 'Content-Type': 'application/json' } : {}) },
    ...(body ? { body: JSON.stringify(body) } : {}), signal: AbortSignal.timeout(30000) });
  return { code: response.status, data: await response.json().catch(() => null) };
}
try {
  result.source_before = await hash();
  const uid = fixture.actors.UO, wid = fixture.workspace;
  const actor = JSON.parse(python(`import asyncio,json\nfrom uuid import UUID\nfrom app.db.models import User\nfrom app.db.session import AsyncSessionLocal,async_engine\nfrom evaluation.upload_chat_e2e import _auth\nasync def m():\n async with AsyncSessionLocal() as db:\n  u=await db.get(User,UUID('${uid}')); assert u.full_name=='Disposable acceptance UO'; user={'id':str(u.id),'name':u.full_name,'role':'user'}\n print(json.dumps({'user':user,'token':await _auth(UUID('${uid}'))}))\n await async_engine.dispose()\nasyncio.run(m())`));
  token = actor.token; tokens.push(token);
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  const context = await browser.createBrowserContext(), page = await context.newPage();
  page.on('pageerror', err => result.errors.push(err.name));
  await page.evaluateOnNewDocument(({ actor, wid }) => {
    if (!sessionStorage.getItem('to170-init')) {
      sessionStorage.setItem('to170-init', '1');
      localStorage.setItem('accessToken', actor.token);
      localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: actor.user, accessToken: actor.token, refreshToken: null }));
      localStorage.setItem('currentWorkspaceId', wid);
      localStorage.setItem('ocr_ink_language', 'en');
      sessionStorage.setItem('memory-management-filter', 'memory');
    }
  }, { actor, wid });
  await page.setRequestInterception(true);
  page.on('request', req => {
    const u = new URL(req.url());
    const local = ['http://127.0.0.1:8000', 'http://localhost:8000', origin, 'http://localhost:5173'].includes(u.origin);
    if (local && !['GET', 'HEAD', 'OPTIONS'].includes(req.method())) {
      const allowed = u.pathname.startsWith('/api/v1/memori/facts/') && u.searchParams.get('workspace_id') === wid;
      result.requests.push({ method: req.method(), path: u.pathname, allowed });
      if (!allowed) { void req.abort('blockedbyclient'); return; }
    }
    if (local || ['blob:', 'data:'].includes(u.protocol)) void req.continue(); else void req.abort('blockedbyclient');
  });
  await page.setViewport({ width: 1440, height: 900 });
  await page.goto(origin + '/memory', { waitUntil: 'networkidle2', timeout: 60000 });
  const tab = async kind => {
    await page.$$eval('header button[aria-pressed]', (buttons, index) => buttons[index].click(), kind === 'study' ? 1 : 0);
    await page.waitForFunction((kind) => [...document.querySelectorAll('header button[aria-pressed]')][kind === 'study' ? 1 : 0]?.getAttribute('aria-pressed') === 'true', {}, kind);
    await page.waitForSelector('textarea[rows="3"]');
  };
  const created = [];
  for (const kind of ['memory', 'study', 'memory']) {
    await tab(kind);
    const marker = `Browser ${kind} ${created.length} Việt English owned ${label}`;
    await page.$eval('textarea[rows="3"]', (el, value) => {
      Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(el, value);
      el.dispatchEvent(new Event('input', { bubbles: true }));
    }, marker);
    const response = page.waitForResponse(r => r.request().method() === 'POST' && new URL(r.url()).pathname === `/api/v1/memori/facts/${uid}`);
    await page.$$eval('button', buttons => buttons.find(b => b.textContent.trim() === 'Add Fact').click());
    const saved = await response, ids = await saved.json();
    let row;
    for (let readback = 0; readback < 10; readback++) {
      const reread = await request('GET', `/memori/facts/${uid}?workspace_id=${wid}&memory_type=${kind}`);
      row = reread.data?.find(f => f.id === ids[0]);
      if (row) break;
      await new Promise(resolve => setTimeout(resolve, 100));
    }
    created.push({ kind, id: ids[0], content: marker });
    check('browser_create_matches_active_type_' + created.length, saved.status() === 200 && row?.content === marker && row.memory_type === kind
      && row.source_type === (kind === 'study' ? 'study_note' : 'manual'), ['MEM-01', 'MEM-02']);
  }
  result.created = created;
  await page.reload({ waitUntil: 'networkidle2' });
  check('active_type_persists_reload', await page.evaluate(() => sessionStorage.getItem('memory-management-filter') === 'memory'), ['MEM-01']);
  const note = created[1];
  await tab('study');
  await page.waitForFunction(text => document.body.textContent.includes(text), {}, note.content);
  check('study_tab_excludes_new_long_term_items', await page.evaluate(items => items.filter(i => i.kind === 'memory').every(i => !document.body.textContent.includes(i.content)), created), ['MEM-01']);
  // Actual pin control and persisted score restoration, not optimistic state alone.
  const pin = async title => {
    await page.waitForFunction(text => {
      const p = [...document.querySelectorAll('p')].find(p => p.textContent === text);
      return [...(p?.parentElement?.parentElement?.querySelectorAll('button') || [])].some(b => b.querySelector('.lucide-pin') && !b.disabled);
    }, {}, note.content);
    const response = page.waitForResponse(r => r.request().method() === 'POST' && new URL(r.url()).pathname === `/api/v1/memori/facts/${note.id}/pin`)
      .then(r => r.status()).catch(() => 0);
    await page.evaluate(({ text }) => {
      const p = [...document.querySelectorAll('p')].find(p => p.textContent === text);
      const card = p?.parentElement?.parentElement;
      const b = [...(card?.querySelectorAll('button') || [])].find(b => b.querySelector('.lucide-pin'));
      if (!b) throw Error('Fact pin control not found'); b.click();
    }, { text: note.content });
    if (await response !== 200) return 0;
    // Pin mutates the visible control synchronously; validate persistence through
    // bounded readbacks rather than a listener installed after the request.
    for (let i = 0; i < 20; i++) {
      const facts = await request('GET', `/memori/facts/${uid}?workspace_id=${wid}&memory_type=study`);
      if (facts.data.find(f => f.id === note.id)?.is_pinned === (title === 'pin')) return 200;
      await new Promise(resolve => setTimeout(resolve, 100));
    }
    return 0;
  };
  check('browser_pin_persistence_success', await pin('pin') === 200, ['MEM-04']);
  let facts = await request('GET', `/memori/facts/${uid}?workspace_id=${wid}&memory_type=study`);
  check('pin_persists_score_and_type', facts.data.find(f => f.id === note.id)?.is_pinned && facts.data.find(f => f.id === note.id)?.importance_score === 10, ['MEM-04']);
  check('browser_unpin_persistence_success', await pin('unpin') === 200, ['MEM-04']);
  facts = await request('GET', `/memori/facts/${uid}?workspace_id=${wid}&memory_type=study`);
  check('unpin_restores_prior_importance', facts.data.find(f => f.id === note.id)?.importance_score === 1 && !facts.data.find(f => f.id === note.id)?.is_pinned, ['MEM-04']);
  for (const [name, width, height] of [['desktop', 1440, 900], ['mobile', 390, 844]]) {
    await page.setViewport({ width, height });
    await page.reload({ waitUntil: 'networkidle2' });
    await page.waitForSelector('textarea[rows="3"]');
    const okay = await page.$eval('textarea[rows="3"]', el => { const b = el.getBoundingClientRect(); return b.width > 150 && b.left >= 0 && b.right <= innerWidth + 1; });
    result.views.push({ name, width, height });
    check(name + '_creation_control_visible', okay, ['MEM-01', 'MEM-02']);
    await page.screenshot({ path: path.join(out, name + '.png') });
  }
} catch (err) {
  result.error_type = err.name;
  result.error_message = String(err.message).slice(0, 180);
} finally {
  if (browser) await browser.close();
  result.sessions_revoked = true;
  for (const t of tokens) {
    const r = await fetch(api + '/auth/logout', { method: 'POST', headers: { Authorization: `Bearer ${t}` }, signal: AbortSignal.timeout(15000) }).catch(() => null);
    if (!r?.ok) result.sessions_revoked = false;
  }
  result.setup_label = setupLabel;
  result.source_after = await hash();
  result.passed = !result.error_type && !result.errors.length && result.sessions_revoked && result.source_before === result.source_after
    && result.checks.length >= 11 && result.checks.every(c => c.passed) && result.requests.every(r => r.allowed);
  await writeFile(path.join(out, 'probe.json'), JSON.stringify(result, null, 2) + '\n');
}
console.log(JSON.stringify({ passed: result.passed, checks: result.checks.length, error_type: result.error_type, error_message: result.error_message }));
process.exitCode = result.passed ? 0 : 1;
