import './legacy_frontend_guard.mjs';
// Owned pagination and conversation state checks; one labelled pin-error double.
import { execFileSync } from 'node:child_process';
import { createHash, randomBytes } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
if (!label || !/^[a-zA-Z0-9_-]+$/.test(label)) throw new Error('Unique label required');
const output = path.resolve('server/evaluation/results/final_verification_campaign', label);
await mkdir(output);
const origin = 'http://127.0.0.1:5173', api = 'http://127.0.0.1:8000/api/v1';
const result = { scope: 'New owned workspace and 101 explicitly seeded empty conversations. Browser performs actual pin/archive/note/bulk operations. One labelled 503 pin response; no generation or OAuth test.', checks: [], errors: [], labelled_faults: [], error_type: null };
const secrets = [];
let browser, pair, workspace, failPin = false, failArchive = false, failNote = false, bulkRequests = 0;
const check = (name, passed, cases, facts = {}) => { result.checks.push({ name, passed: Boolean(passed), case_ids: cases, ...facts }); console.log(name, passed ? 'PASS' : 'FAIL'); };
const sourcePaths = ['frontend/src/routes/Chat.tsx', 'frontend/src/lib/hooks/useConversations.ts', 'frontend/src/lib/api.ts'];
async function fingerprint() {
  const digest = createHash('sha256');
  for (const file of sourcePaths) { digest.update(file); digest.update(await readFile(file)); }
  return digest.digest('hex');
}
result.source_before = await fingerprint();
result.expected = { pagination: '100 then 101 unique loaded rows; accurate server total', pin_failure: '503 leaves server and displayed pin false with usable UI; do not leave optimistic pinned state', archive: 'row moves between active and archived caches; restore visible after switching back', bulk: 'Escape cancels without a delete; selecting one item confirms exactly one deletion and survives reload' };
await writeFile(path.join(output, 'manifest.json'), JSON.stringify({ source_before: result.source_before, expected: result.expected, provider_call_budget: 0, destructive_scope: 'Only newly owned seeded conversations' }, null, 2));
async function request(method, route, body) {
  const response = await fetch(api + route, { method, signal: AbortSignal.timeout(30000), headers: {
    ...(pair ? { Authorization: 'Bearer ' + pair.access_token } : {}), ...(body ? { 'Content-Type': 'application/json' } : {}) },
    ...(body ? { body: JSON.stringify(body) } : {}) });
  const value = await response.json().catch(() => null);
  if (!response.ok) throw new Error('Owned setup/read status ' + response.status);
  return value;
}
let page;
try {
  const email = `conversation-${randomBytes(10).toString('hex')}@example.com`;
  const password = `Fixture!9${randomBytes(16).toString('hex')}`;
  secrets.push(email, password);
  await request('POST', '/auth/register', { email, password, full_name: 'Owned conversation acceptance' });
  pair = await request('POST', '/auth/login', { email, password });
  secrets.push(pair.access_token, pair.refresh_token);
  workspace = await request('POST', '/workspaces', { name: 'final-conversation-' + label });
  const seed = `import asyncio\nfrom uuid import UUID\nfrom app.db.session import AsyncSessionLocal,async_engine\nfrom app.db.models import Conversation\nasync def main():\n async with AsyncSessionLocal() as db:\n  db.add_all([Conversation(workspace_id=UUID('${workspace.id}'),created_by=UUID('${pair.user.id}'),title='Labelled browser row %03d' % i) for i in range(101)])\n  await db.commit()\n await async_engine.dispose()\nasyncio.run(main())`;
  execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', `import base64; exec(base64.b64decode('${Buffer.from(seed).toString('base64')}'))`], { stdio: ['ignore', 'pipe', 'pipe'], timeout: 30000 });
  result.fixture = { workspace_id: workspace.id, user_id: pair.user.id, rows: 101, seeded_not_generated: true };
  const modulePath = path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js');
  const { puppeteer } = await import(pathToFileURL(modulePath).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  page = await browser.newPage();
  page.on('pageerror', error => result.errors.push(error.name));
  await page.evaluateOnNewDocument(({ pair, workspace }) => {
    localStorage.setItem('accessToken', pair.access_token);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: { ...pair.user, name: pair.user.full_name, role: 'user' }, accessToken: pair.access_token, refreshToken: null, accessTokenExpiresAt: null }));
    localStorage.setItem('currentWorkspaceId', workspace.id);
    localStorage.setItem('ocr_ink_language', 'en');
    localStorage.setItem('theme', 'light');
  }, { pair, workspace });
  await page.setRequestInterception(true);
  page.on('request', req => {
    const url = new URL(req.url());
    if (url.pathname === '/api/v1/chat/stream' || url.pathname.startsWith('/api/v1/study/')) { void req.abort('blockedbyclient'); return; }
    if (req.method() === 'POST' && url.pathname === '/api/v1/chat/conversations/bulk-delete') bulkRequests++;
    if (req.method() === 'PUT' && ((failPin && url.pathname.endsWith('/pin')) || (failArchive && url.pathname.endsWith('/archive')) || (failNote && url.pathname.endsWith('/note')))) {
      failPin = false; failArchive = false; failNote = false;
      result.labelled_faults.push({ kind: 'conversation_mutation_http_503', path: url.pathname });
      void req.respond({ status: 503, contentType: 'application/json', headers: { 'Access-Control-Allow-Origin': origin }, body: JSON.stringify({ detail: 'Labelled pin failure fixture' }) });
    } else if ([origin, 'http://localhost:8000', 'http://127.0.0.1:8000'].includes(url.origin) || ['data:', 'blob:'].includes(url.protocol)) void req.continue();
    else void req.abort('blockedbyclient');
  });
  await page.setViewport({ width: 1440, height: 900 });
  await page.goto(origin + '/chat', { waitUntil: 'networkidle2', timeout: 60000 });
  const rows = '.conversation-scrollbar > .group';
  await page.waitForFunction(selector => document.querySelectorAll(selector).length === 100, {}, rows);
  check('initial_page_has_100_rows', (await request('GET', `/chat/workspaces/${workspace.id}/conversations?limit=100`)).total === 101, ['STREAM-11']);
  await page.$$eval('.conversation-scrollbar button', buttons => buttons.find(el => el.textContent.includes('Load more')).click());
  await page.waitForFunction(selector => document.querySelectorAll(selector).length === 101, {}, rows);
  check('load_more_merges_101_unique_titles', await page.$$eval(rows, elements => new Set(elements.map(el => el.querySelector('p')?.textContent)).size === 101), ['STREAM-11']);
  await page.screenshot({ path: path.join(output, 'loaded_101.png') });
  const firstTitle = await page.$eval(rows + ' p:first-child', el => el.textContent);
  const all = await request('GET', `/chat/workspaces/${workspace.id}/conversations?limit=100`);
  const target = all.items.find(row => row.title === firstTitle);
  result.target_conversation_id = target.id;
  const menu = async icon => {
    await page.$$eval(rows, (elements, title) => elements.find(el => el.querySelector('p')?.textContent === title).querySelector('button[title="Options"]').click(), firstTitle);
    await page.$$eval(rows + ' button', (buttons, icon) => buttons.find(el => el.querySelector('.lucide-' + icon) && el.querySelector('span')).click(), icon);
  };
  failPin = true;
  const failed = page.waitForResponse(response => new URL(response.url()).pathname.endsWith('/pin') && response.request().method() === 'PUT');
  await menu('pin');
  check('labelled_pin_failure_received', (await failed).status() === 503, ['FE-05']);
  await new Promise(resolve => setTimeout(resolve, 800));
  const shownPinned = await page.$$eval(rows, (elements, title) => Boolean(elements.find(el => el.querySelector('p')?.textContent === title)?.querySelector('.lucide-pin.fill-primary')), firstTitle);
  const saved = await request('GET', '/chat/conversations/' + target.id);
  check('failed_pin_rolls_back_display_to_server', !shownPinned && saved.is_pinned === false, ['FE-05'], { shown_pinned: shownPinned, stored_pinned: saved.is_pinned });
  await page.screenshot({ path: path.join(output, 'labelled_pin_failure.png') });
  await page.reload({ waitUntil: 'networkidle2' });
  await page.waitForSelector(rows);
  const pinned = page.waitForResponse(response => new URL(response.url()).pathname.endsWith('/pin') && response.status() === 200);
  await menu('pin');
  await pinned;
  check('successful_pin_persisted', (await request('GET', '/chat/conversations/' + target.id)).is_pinned === true, ['STREAM-11']);
  failArchive = true;
  const archiveError = page.waitForResponse(response => new URL(response.url()).pathname.endsWith('/archive') && response.request().method() === 'PUT');
  await menu('archive');
  check('labelled_archive_failure_received', (await archiveError).status() === 503, ['FE-05']);
  await new Promise(resolve => setTimeout(resolve, 800));
  const archiveVisible = await page.$$eval(rows, (elements, title) => elements.some(el => el.querySelector('p')?.textContent === title), firstTitle);
  check('failed_archive_restores_row_and_server_state', archiveVisible && (await request('GET', '/chat/conversations/' + target.id)).is_archived === false, ['FE-05']);
  failNote = true;
  await page.$$eval(rows, (elements, title) => elements.find(el => el.querySelector('p')?.textContent === title).querySelector('p[title]').click(), firstTitle);
  await page.waitForSelector(rows + ' input[type="text"]');
  await page.type(rows + ' input[type="text"]', 'Labelled rejected note');
  const noteError = page.waitForResponse(response => new URL(response.url()).pathname.endsWith('/note') && response.request().method() === 'PUT');
  await page.keyboard.press('Enter');
  check('labelled_note_failure_received', (await noteError).status() === 503, ['FE-05']);
  await new Promise(resolve => setTimeout(resolve, 800));
  const noteVisible = await page.$$eval(rows, (elements, title) => elements.find(el => el.querySelector('p')?.textContent === title).innerText.includes('Labelled rejected note'), firstTitle);
  check('failed_note_rolls_back_display_and_server', !noteVisible && !(await request('GET', '/chat/conversations/' + target.id)).note, ['FE-05']);
  const archived = page.waitForResponse(response => new URL(response.url()).pathname.endsWith('/archive') && response.status() === 200);
  await menu('archive');
  await archived;
  await page.waitForFunction((selector, title) => !Array.from(document.querySelectorAll(selector + ' p')).some(el => el.textContent === title), {}, rows, firstTitle);
  check('archived_row_removed_from_active', (await request('GET', `/chat/workspaces/${workspace.id}/conversations?include_archived=true`)).total === 1, ['STREAM-11']);
  await page.$$eval('button', buttons => buttons.find(el => el.textContent.trim() === 'View archive').click());
  await page.waitForFunction(selector => document.querySelectorAll(selector).length === 1, {}, rows);
  check('archive_cache_fetches_owned_row', await page.$eval(rows + ' p:first-child', (el, expected) => el.textContent === expected, firstTitle), ['STREAM-11']);
  const restored = page.waitForResponse(response => new URL(response.url()).pathname.endsWith('/archive') && response.status() === 200);
  await menu('archive');
  await restored;
  await page.$$eval('button', buttons => buttons.find(el => el.textContent.trim() === 'Back to messages').click());
  await page.waitForFunction((selector, title) => Array.from(document.querySelectorAll(selector + ' p')).some(el => el.textContent === title), {}, rows, firstTitle);
  check('restored_row_returns_to_active_cache', (await request('GET', '/chat/conversations/' + target.id)).is_archived === false, ['STREAM-11']);
  await page.click('button[aria-label="Select multiple"]');
  await page.$eval(rows + ' input[type="checkbox"]', el => el.click());
  await page.click('button[aria-label="Delete selected"]');
  await page.waitForSelector('[role="alertdialog"]');
  const beforeCancel = bulkRequests;
  await page.keyboard.press('Escape');
  await page.waitForSelector('[role="alertdialog"]', { hidden: true });
  check('bulk_escape_cancels_without_request', bulkRequests === beforeCancel && (await request('GET', '/chat/conversations/' + target.id)).id === target.id, ['STREAM-11', 'FE-14']);
  await page.click('button[aria-label="Delete selected"]');
  await page.waitForSelector('[role="alertdialog"]');
  const deletion = page.waitForResponse(response => new URL(response.url()).pathname.endsWith('/conversations/bulk-delete') && response.request().method() === 'POST');
  await page.$$eval('[role="alertdialog"] button', buttons => buttons.find(el => el.textContent.trim() === 'Delete 1').click());
  const deleted = await deletion;
  const deletedPayload = await deleted.json();
  check('confirm_deletes_exactly_one', deleted.status() === 200 && deletedPayload.deleted_count === 1 && deletedPayload.deleted_ids[0] === target.id, ['STREAM-11']);
  await page.reload({ waitUntil: 'networkidle2' });
  await page.waitForFunction(selector => document.querySelectorAll(selector).length === 100, {}, rows);
  const remaining = await request('GET', `/chat/workspaces/${workspace.id}/conversations?limit=100`);
  check('reload_after_delete_has_100_no_deleted_row', remaining.total === 100 && remaining.items.every(item => item.id !== target.id), ['STREAM-11']);
  await page.screenshot({ path: path.join(output, 'after_bulk_reload.png') });
} catch (error) {
  result.error_type = error.name;
  result.error_message = String(error.message).slice(0, 350);
  if (page) await page.screenshot({ path: path.join(output, 'failure.png') }).catch(() => {});
} finally {
  if (browser) await browser.close();
  result.source_after = await fingerprint();
  result.passed = !result.error_type && !result.errors.length && result.source_before === result.source_after && result.checks.every(row => row.passed);
  const serialized = JSON.stringify(result, null, 2);
  if (secrets.some(secret => secret && serialized.includes(secret))) throw new Error('Secret output guard');
  await writeFile(path.join(output, 'probe.json'), serialized + '\n');
}
console.log(JSON.stringify({ checks: result.checks.length, failed: result.checks.filter(row => !row.passed).map(row => row.name), error_type: result.error_type }));
process.exitCode = result.passed ? 0 : 1;
