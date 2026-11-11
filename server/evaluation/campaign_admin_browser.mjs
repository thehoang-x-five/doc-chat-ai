import './legacy_frontend_guard.mjs';
// Read races and cancelled/failed confirmations on disposable principals only.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
if (!label || !/^[a-zA-Z0-9_-]+$/.test(label)) throw new Error('Unique label required');
const root = 'server/evaluation/results/final_verification_campaign', output = path.resolve(root, label);
await mkdir(output);
const source = JSON.parse(await readFile(root + '/20261025_study_lifecycle/api.json', 'utf8'));
const operations = JSON.parse(await readFile(root + '/20261025_remaining_operations_v2/api.json', 'utf8'));
const admin = operations.fixture.user_ids.UA, a = source.fixture.user_ids.UO, b = source.fixture.user_ids.UE;
const tag = label + '-review';
const origin = 'http://127.0.0.1:5173', api = 'http://127.0.0.1:8000/api/v1', secrets = [];
const result = { checks: [], requests: [], errors: [], blocked_writes: [], error_type: null,
  scope: 'Actual Users browser on known disposable principals only. ADMIN is explicitly seeded then restored to USER. Two owned display names are restored. Delayed GET and failed PATCH are labelled controls; no successful security/role mutation in browser, no admin signup/production-last-admin claim.' };
const check = (name, passed, cases, facts = {}) => { result.checks.push({ name, passed: Boolean(passed), case_ids: cases, ...facts }); console.log(name, passed ? 'PASS' : 'FAIL'); };
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const python = code => execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', code], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 30000 }).trim();
async function fingerprint() {
  const hash = createHash('sha256');
  for (const file of ['frontend/src/routes/Users.tsx', 'frontend/src/lib/api.ts', 'frontend/src/lib/queryClient.ts']) { hash.update(file); hash.update(await readFile(file)); }
  return hash.digest('hex');
}
result.source_before = await fingerprint();
let browser, page, access, originalNames, delayedUser = null, failedMutation = false, phase = 'setup';
async function request(method, route, body) {
  const response = await fetch(api + route, { method, headers: { Authorization: 'Bearer ' + access, ...(body ? { 'Content-Type': 'application/json' } : {}) },
    ...(body ? { body: JSON.stringify(body) } : {}), signal: AbortSignal.timeout(15000) });
  return { status: response.status, data: await response.json() };
}
async function select(name) {
  await page.waitForFunction(name => [...document.querySelectorAll('main section:first-of-type button')].some(button => button.textContent.includes(name)), { timeout: 15000 }, name);
  await page.$$eval('main section:first-of-type button', (buttons, name) => {
    const button = buttons.find(el => el.textContent.includes(name));
    if (!button) throw new Error('Owned user row unavailable');
    button.click();
  }, name);
}
async function openDisable() {
  await page.$$eval('main section:nth-of-type(2) button', buttons => {
    const button = buttons.find(el => el.querySelector('svg.lucide-ellipsis'));
    if (!button) throw new Error('User actions unavailable');
    button.click();
  });
  await page.$$eval('[data-radix-popper-content-wrapper] button', buttons => buttons.find(el => el.textContent.trim() === 'Disable account').click());
  await page.waitForSelector('[role="dialog"]', { visible: true });
}
try {
  const setup = JSON.parse(python(`import asyncio,json\nfrom uuid import UUID\nfrom app.db.session import AsyncSessionLocal,async_engine\nfrom app.db.models import User\nfrom evaluation.upload_chat_e2e import _auth\nasync def main():\n async with AsyncSessionLocal() as db:\n  admin=await db.get(User,UUID('${admin}')); admin.role_global='ADMIN'\n  original={}\n  for uid,name in [('${a}','${tag}-A'),('${b}','${tag}-B')]:\n   row=await db.get(User,UUID(uid)); original[uid]=row.full_name; row.full_name=name\n  await db.commit()\n print(json.dumps({'names':original,'access':await _auth(UUID('${admin}'))}))\n await async_engine.dispose()\nasyncio.run(main())`));
  access = setup.access; originalNames = setup.names; secrets.push(access);
  const extra = await request('POST', `/admin/users/${b}/workspaces`, { name: 'Labelled B-only workspace ' + label });
  if (extra.status !== 201) throw new Error('Disposable B workspace unavailable');
  const aBefore = await request('GET', `/admin/users/${a}/workspaces`), bBefore = await request('GET', `/admin/users/${b}/workspaces`);
  const aIds = aBefore.data.workspaces.map(item => item.id).sort(), bIds = bBefore.data.workspaces.map(item => item.id).sort();
  result.fixture = { admin_user_id: admin, a_user_id: a, b_user_id: b, a_workspace_ids: aIds, b_workspace_ids: bIds, admin_is_explicit_fixture: true };
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  page = await browser.newPage(); await page.setViewport({ width: 1440, height: 900 });
  page.on('pageerror', error => result.errors.push({ phase, type: error.name }));
  await page.evaluateOnNewDocument(({ access, admin, tag, a }) => {
    localStorage.setItem('accessToken', access);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: { id: admin, name: 'Disposable admin review', role: 'admin' }, accessToken: access }));
    localStorage.setItem('ocr_ink_language', 'en'); localStorage.setItem('theme', 'light');
    sessionStorage.setItem('adminUsersViewState', JSON.stringify({ query: tag, roleFilter: 'all', includeInactive: true, offset: 0, selectedUserId: a }));
  }, { access, admin, tag, a });
  await page.setRequestInterception(true);
  page.on('request', req => {
    const url = new URL(req.url()), local = [origin, 'http://localhost:8000', 'http://127.0.0.1:8000'].includes(url.origin);
    if (local && req.method() === 'PATCH' && url.pathname === `/api/v1/admin/users/${a}` && failedMutation) {
      result.requests.push({ phase, method: 'PATCH', path: url.pathname, labelled_failure: true });
      setTimeout(() => void req.respond({ status: 503, contentType: 'application/json', headers: { 'Access-Control-Allow-Origin': origin },
        body: JSON.stringify({ error: { code: 'LABELLED_ADMIN_503', message: 'Labelled admin operation failed' } }) }), 600);
    } else if (local && !['GET', 'HEAD', 'OPTIONS'].includes(req.method())) {
      result.blocked_writes.push({ phase, method: req.method(), path: url.pathname }); void req.abort('blockedbyclient');
    } else if (local && req.method() === 'GET' && delayedUser && url.pathname === `/api/v1/admin/users/${delayedUser}/workspaces`) {
      result.requests.push({ phase, method: 'GET', path: url.pathname, labelled_delay_ms: 1800 });
      setTimeout(() => void req.continue(), 1800);
    } else if (local || ['data:', 'blob:'].includes(url.protocol)) void req.continue();
    else void req.abort('blockedbyclient');
  });
  for (const [slow, final, finalName, expected] of [[a, b, tag+'-B', bIds], [b, a, tag+'-A', aIds]]) {
    phase = 'delayed_' + (slow === a ? 'A_to_B' : 'B_to_A'); delayedUser = slow;
    await page.goto(origin + '/users', { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForSelector('main h2', { visible: true, timeout: 25000 });
    await select(slow === a ? tag+'-A' : tag+'-B');
    await sleep(100);
    await select(finalName);
    await sleep(2600);
    const state = await page.evaluate(() => ({ selected: document.querySelector('main section:nth-of-type(2) h2')?.textContent,
      workspaces: [...document.querySelectorAll('main section:nth-of-type(2) h4')].map(el => el.textContent) }));
    const expectedNames = (final === a ? aBefore : bBefore).data.workspaces.map(item => item.name).sort();
    check(phase + '_delay_witnessed', result.requests.some(row => row.phase === phase && row.labelled_delay_ms === 1800), ['ADMIN-09']);
    check(phase + '_final_user_and_workspaces_match', state.selected === finalName && JSON.stringify(state.workspaces.sort()) === JSON.stringify(expectedNames), ['ADMIN-09'], { expected_count: expected.length, displayed_count: state.workspaces.length });
  }
  delayedUser = null; phase = 'cancel_confirmation'; await select(tag+'-A');
  await openDisable(); await page.keyboard.press('Escape');
  await page.waitForFunction(() => !document.querySelector('[role="dialog"]'), { timeout: 5000 });
  check('admin_cancel_does_not_submit', !result.requests.some(row => row.method === 'PATCH') && !await page.$('[role="dialog"]'), ['ADMIN-08']);
  phase = 'failed_confirmation'; failedMutation = true;
  await openDisable();
  const confirm = await page.evaluateHandle(() => [...document.querySelectorAll('[role="dialog"] button')].find(button => button.textContent.trim() === 'Confirm'));
  await confirm.asElement().click({ clickCount: 2, delay: 30 });
  await sleep(1400);
  const mutations = result.requests.filter(row => row.labelled_failure);
  const stillActive = (await request('GET', '/admin/users?q=' + tag)).data.users.find(row => row.id === a)?.is_active;
  const retryState = await page.$eval('[role="dialog"]', el => ({ retry_enabled: [...el.querySelectorAll('button')].some(button => button.textContent.trim() === 'Confirm' && !button.disabled) }));
  check('admin_failure_keeps_confirmation_and_no_false_commit', mutations.length === 1 && stillActive && retryState.retry_enabled, ['ADMIN-08', 'FE-15'], { mutation_requests: mutations.length, server_active: stillActive });
  await page.keyboard.press('Escape');
  for (const [device, width, height] of [['desktop',1440,900],['mobile',390,844]]) {
    await page.setViewport({ width, height });
    await sleep(700);
    if (device === 'mobile') await page.reload({ waitUntil: 'networkidle2' });
    await page.evaluate(() => {
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT); let node;
      while ((node = walker.nextNode())) if (/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/i.test(node.textContent)) node.textContent = node.textContent.replace(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi, '[disposable email]');
    });
    const geometry = await page.evaluate(() => ({ width: innerWidth, scroll_width: document.documentElement.scrollWidth,
      main_width: document.querySelector('main')?.getBoundingClientRect().width }));
    check(device+'_admin_no_document_overflow', geometry.scroll_width <= width+1, ['FE-09'], geometry);
    await page.screenshot({ path: path.join(output, device+'.png') });
  }
} catch (error) {
  result.error_type = error.name; result.error_message = String(error.message).slice(0,180);
} finally {
  if (browser) await browser.close();
  if (originalNames) {
    const encoded = Buffer.from(JSON.stringify(originalNames)).toString('base64');
    python(`import asyncio,json,base64\nfrom uuid import UUID\nfrom app.db.session import AsyncSessionLocal,async_engine\nfrom app.db.models import User\nasync def main():\n async with AsyncSessionLocal() as db:\n  (await db.get(User,UUID('${admin}'))).role_global='USER'\n  for uid,name in json.loads(base64.b64decode('${encoded}')).items():\n   (await db.get(User,UUID(uid))).full_name=name\n  await db.commit()\n await async_engine.dispose()\nasyncio.run(main())`);
    result.fixture_roles_and_names_restored = true;
  }
  result.source_after = await fingerprint();
  result.passed = !result.error_type && !result.errors.length && !result.blocked_writes.length && result.source_before === result.source_after && result.checks.every(row => row.passed);
  const serialized = JSON.stringify(result,null,2);
  if (secrets.some(secret => secret && serialized.includes(secret))) throw new Error('Secret output guard');
  await writeFile(path.join(output,'probe.json'), serialized+'\n');
  console.log(JSON.stringify({ checks:result.checks.length, failures:result.checks.filter(row=>!row.passed).length,error_type:result.error_type }));
}
process.exitCode = result.passed ? 0 : 1;
