import './legacy_frontend_guard.mjs';
// Actual inbox interactions on a disposable campaign account; no provider calls.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
if (!label || !/^[a-zA-Z0-9_-]+$/.test(label)) throw new Error('Unique label required');
const root = 'server/evaluation/results/final_verification_campaign';
const output = path.resolve(root, label);
await mkdir(output);
const prior = JSON.parse(await readFile(path.join(root, '20261025_remaining_api_v2/api.json'), 'utf8'));
if (!prior.passed) throw new Error('Completed disposable API fixture required');
const uid = prior.fixture.user_ids.UO, wid = prior.fixture.workspace_id, cid = prior.fixture.conversations.at(-1);
const result = { checks: [], errors: [], blocked_writes: [], scope: 'Actual browser notification read-one/deep link/read-all/reload on an owned disposable account. Three new notifications explicitly seeded; prior 101-item API fixture retained. Auth injected, no OAuth/login or delivery claim.', error_type: null };
const secrets = [];
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); console.log(name, passed ? 'PASS' : 'FAIL'); };
const files = ['frontend/src/components/layout/Header.tsx', 'frontend/src/routes/Chat.tsx', 'frontend/src/lib/api.ts'];
async function fingerprint() {
  const hash = createHash('sha256');
  for (const file of files) { hash.update(file); hash.update(await readFile(file)); }
  return hash.digest('hex');
}
result.source_before = await fingerprint();
await writeFile(path.join(output, 'manifest.json'), JSON.stringify({ workspace_id: wid, user_id: uid, conversation_id: cid,
  expected: 'Notification opens matching conversation, persists read-once and read-all, unread badge agrees after reload, recipient isolation is covered separately in the API fixture.', provider_call_budget: 0 }, null, 2));
let browser, page;
try {
  const code = `import asyncio,json\nfrom uuid import UUID\nfrom app.db.session import AsyncSessionLocal,async_engine\nfrom app.db.models import Notification\nfrom evaluation.upload_chat_e2e import _auth\nasync def main():\n async with AsyncSessionLocal() as db:\n  rows=[Notification(recipient_user_id=UUID('${uid}'),title='Labelled browser notice %d' % i,message='Synthetic inbox interaction fixture',type='system',severity='info',action_url='/chat?workspace_id=${wid}&conversation_id=${cid}') for i in range(3)]\n  db.add_all(rows)\n  await db.flush()\n  ids=[str(row.id) for row in rows]\n  await db.commit()\n token=await _auth(UUID('${uid}'))\n print(json.dumps({'access':token,'ids':ids}))\n await async_engine.dispose()\nasyncio.run(main())`;
  const raw = execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', `import base64; exec(base64.b64decode('${Buffer.from(code).toString('base64')}'))`], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 30000 });
  const setup = JSON.parse(raw.trim());
  secrets.push(setup.access);
  result.fixture = { workspace_id: wid, user_id: uid, conversation_id: cid, notification_ids: setup.ids, seeded_not_delivered: true };
  const headers = { Authorization: 'Bearer ' + setup.access };
  const api = 'http://127.0.0.1:8000/api/v1';
  const getInbox = async () => {
    const response = await fetch(api + '/notifications/inbox?limit=100', { headers, signal: AbortSignal.timeout(15000) });
    if (!response.ok) throw new Error('Authorized inbox unavailable');
    return response.json();
  };
  check('new_notices_are_unread', (await getInbox()).unread_count === 3);
  const modulePath = path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js');
  const { puppeteer } = await import(pathToFileURL(modulePath).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  page = await browser.newPage();
  page.on('pageerror', error => result.errors.push(error.name));
  await page.evaluateOnNewDocument(({ access, uid, wid }) => {
    localStorage.setItem('accessToken', access);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: { id: uid, name: 'Disposable notification review', role: 'user' }, accessToken: access, refreshToken: null, accessTokenExpiresAt: null }));
    localStorage.setItem('currentWorkspaceId', wid);
  }, { access: setup.access, uid, wid });
  await page.setRequestInterception(true);
  page.on('request', req => {
    const url = new URL(req.url());
    const local = ['http://127.0.0.1:5173', 'http://localhost:8000', 'http://127.0.0.1:8000'].includes(url.origin);
    const allowedWrite = req.method() === 'PUT' && /^\/api\/v1\/notifications\/(read-all|[\w-]+\/read)$/.test(url.pathname);
    if (local && !['GET', 'HEAD', 'OPTIONS'].includes(req.method()) && !allowedWrite) {
      result.blocked_writes.push({ method: req.method(), path: url.pathname });
      void req.abort('blockedbyclient');
    } else if (local || ['blob:', 'data:'].includes(url.protocol)) void req.continue();
    else void req.abort('blockedbyclient');
  });
  for (const [name, width, height, locale, theme] of [['desktop', 1440, 900, 'en', 'light'], ['mobile', 390, 844, 'vi', 'dark']]) {
    await page.setViewport({ width, height });
    await page.goto('http://127.0.0.1:5173/chat', { waitUntil: 'networkidle2', timeout: 60000 });
    await page.evaluate(({ locale, theme }) => { localStorage.setItem('ocr_ink_language', locale); localStorage.setItem('theme', theme); }, { locale, theme });
    await page.reload({ waitUntil: 'networkidle2' });
    const bell = locale === 'en' ? 'Notifications' : 'Thông báo';
    await page.click(`button[aria-label="${bell}"]`);
    await page.waitForFunction(() => Array.from(document.querySelectorAll('[data-radix-popper-content-wrapper] button')).some(el => el.textContent.includes('Labelled browser notice')));
    await new Promise(resolve => setTimeout(resolve, 250));
    const bounds = await page.evaluate(() => {
      const el = Array.from(document.querySelectorAll('[data-radix-popper-content-wrapper]')).find(el => el.textContent.includes('Labelled browser notice'));
      const r = el.getBoundingClientRect();
      return { fits: r.left >= 0 && r.right <= innerWidth + 1 && r.top >= 0 && r.bottom <= innerHeight + 1,
        reminders_off: el.querySelector('[role="switch"]')?.getAttribute('aria-checked') === 'false' };
    });
    check(name + '_inbox_fits_and_reminder_default_off', bounds.fits && bounds.reminders_off);
    await page.screenshot({ path: path.join(output, name + '_inbox.png') });
    if (name === 'desktop') {
      const read = page.waitForResponse(response => /\/notifications\/[\w-]+\/read$/.test(new URL(response.url()).pathname) && response.request().method() === 'PUT');
      await page.$$eval('[data-radix-popper-content-wrapper] button', buttons => buttons.find(el => el.textContent.includes('Labelled browser notice')).click());
      check('click_persists_mark_read', (await read).status() === 200);
      await page.waitForFunction(({ wid, cid }) => new URL(location.href).searchParams.get('workspace_id') === wid && new URL(location.href).searchParams.get('conversation_id') === cid, {}, { wid, cid });
      check('notification_deep_link_opens_exact_conversation', true);
      check('read_one_reduces_unread_to_two', (await getInbox()).unread_count === 2);
      await page.reload({ waitUntil: 'networkidle2' });
      check('read_one_survives_reload', (await getInbox()).unread_count === 2);
    } else {
      const all = page.waitForResponse(response => new URL(response.url()).pathname === '/api/v1/notifications/read-all' && response.request().method() === 'PUT');
      await page.$$eval('[data-radix-popper-content-wrapper] button', buttons => buttons.find(el => el.querySelector('.lucide-check-check')).click());
      check('read_all_http_success', (await all).status() === 200);
      check('read_all_api_unread_zero', (await getInbox()).unread_count === 0);
      await page.reload({ waitUntil: 'networkidle2' });
      await page.waitForFunction(label => !document.querySelector(`button[aria-label="${label}"] span`), {}, bell);
      check('read_all_badge_gone_after_reload', true);
    }
  }
} catch (error) {
  result.error_type = error.name;
  result.error_message = String(error.message).slice(0, 350);
  if (page) await page.screenshot({ path: path.join(output, 'failure.png') }).catch(() => {});
} finally {
  if (browser) await browser.close();
  result.source_after = await fingerprint();
  result.passed = !result.error_type && !result.errors.length && !result.blocked_writes.length && result.source_before === result.source_after && result.checks.every(check => check.passed);
  const serialized = JSON.stringify(result, null, 2);
  if (secrets.some(secret => secret && serialized.includes(secret))) throw new Error('Secret output guard');
  await writeFile(path.join(output, 'probe.json'), serialized + '\n');
}
console.log(JSON.stringify({ checks: result.checks.length, passed: result.passed, error_type: result.error_type }));
process.exitCode = result.passed ? 0 : 1;
