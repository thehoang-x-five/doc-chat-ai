// Local-only acceptance probe. Credentials are generated in memory and never logged.
import { randomBytes, createHash } from 'node:crypto';
import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const options = new Map();
for (let i = 2; i < process.argv.length; i += 2) options.set(process.argv[i], process.argv[i + 1]);
const knowledgeOnly = options.get('--only') === 'knowledge';
const transformationsOnly = options.get('--only') === 'transformations';
const readyMatrix = options.get('--matrix') === 'ready';
const viewports = readyMatrix
  ? [['desktop', 1440, 900, false], ['tablet', 1024, 768, false], ['mobile', 390, 844, true], ['landscape', 844, 390, true]]
  : [['desktop', 1440, 1000, false], ['mobile', 390, 844, true]];
const appearances = readyMatrix
  ? [['vi', 'light'], ['vi', 'dark'], ['en', 'light'], ['en', 'dark']]
  : [['en', null]];
const routes = knowledgeOnly ? ['/knowledge'] : transformationsOnly ? ['/transformations']
  : ['/', '/chat', '/knowledge', '/transformations', '/memory', '/ai-config', '/analytics', '/settings'];
const label = options.get('--label') || '20261020_product_account_browser';
if (!/^[a-zA-Z0-9_-]+$/.test(label)) throw new Error('Invalid evidence label');
const output = path.resolve('server/evaluation/results/full_flow_55', label);
const origin = 'http://localhost:5173';
const api = 'http://localhost:8000';
const accounts = [];
const secrets = [];
const workspaces = new Set();
const disposableArtifacts = new Set();
const evidence = {
  started_at: new Date().toISOString(), outcome: 'incomplete', checks: {}, requests: [], views: [],
  page_errors: [], unexpected_http_errors: [], blocked_requests: [],
  scope: readyMatrix
    ? 'Real form login; eight main routes across four viewports, VI/EN and light/dark. Owned empty workspace and labelled manual summary fixture. Ready/empty geometry only, not all loading/error/stale states, admin, OAuth, ingestion, AI semantics or Study interaction.'
    : knowledgeOnly
    ? 'Focused Knowledge Base layout regression, real form login and owned workspace only; desktop/mobile. No generation, upload, OTP or full-page acceptance claim.'
    : 'Two newly registered disposable accounts; own workspace membership CRUD/revocation; actual browser login, authenticated page reads, theme/language and logout. No existing credentials or workspaces are modified. No OAuth/OTP/provider generation/production scanner claim.',
};
let browser;
let activePage;
let phase = 'setup';
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const check = (name, value) => { evidence.checks[name] = Boolean(value); };
const safeMessage = value => {
  let message = String(value || '');
  for (const secret of secrets) if (secret) message = message.replaceAll(secret, '[redacted]');
  return message.replace(/eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+/g, '[redacted]')
    .replace(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi, '[email]').slice(0, 500);
};
async function save() {
  const serialized = JSON.stringify(evidence, null, 2);
  if (secrets.some(secret => secret && serialized.includes(secret))) throw new Error('Secret evidence guard');
  await writeFile(path.join(output, 'probe.json'), serialized + '\n', 'utf8');
}
async function request(account, method, route, body) {
  const response = await fetch(api + '/api/v1' + route, {
    method, redirect: 'error', signal: AbortSignal.timeout(45000),
    headers: { ...(account?.token ? { Authorization: `Bearer ${account.token}` } : {}),
      ...(body ? { 'Content-Type': 'application/json' } : {}) },
    ...(body ? { body: JSON.stringify(body) } : {}),
  });
  evidence.requests.push({ phase, method, route: route.split('?')[0], status: response.status });
  let data;
  try { data = await response.json(); } catch { data = null; }
  return { status: response.status, ok: response.ok, data };
}
async function createAccount(index) {
  const account = { email: `product-${Date.now()}-${index}-${randomBytes(4).toString('hex')}@example.com`,
    password: `Acceptance!9${randomBytes(16).toString('hex')}`, token: null, refresh: null };
  secrets.push(account.password);
  accounts.push(account);
  const registered = await request(null, 'POST', '/auth/register', {
    email: account.email, password: account.password, full_name: `Product acceptance disposable ${index}`,
  });
  check(`account_${index}_registered`, registered.status === 201);
  if (!registered.ok) throw new Error('Registration failed');
  account.id = registered.data.user.id;
  const login = await request(null, 'POST', '/auth/login', { email: account.email, password: account.password });
  check(`account_${index}_api_login`, login.status === 200);
  if (!login.ok) throw new Error('API login failed');
  account.token = login.data.access_token;
  account.refresh = login.data.refresh_token;
  secrets.push(account.token, account.refresh);
  return account;
}

await mkdir(output, { recursive: true });
try {
  const owner = await createAccount(1);
  const peer = await createAccount(2);
  evidence.account_ids = accounts.map(account => account.id);
  phase = 'workspace_api';
  const created = await request(owner, 'POST', '/workspaces', { name: `Product acceptance ${label}` });
  check('workspace_created', created.status === 201);
  if (!created.ok) throw new Error('Workspace setup failed');
  const workspace = created.data.id;
  workspaces.add(workspace);
  evidence.workspace_id = workspace;
  const route = `/workspaces/${workspace}`;
  const forbidden = await request(peer, 'GET', route);
  check('foreign_workspace_denied', [403, 404].includes(forbidden.status));
  const added = await request(owner, 'POST', route + '/members', { email: peer.email, role: 'VIEWER' });
  check('viewer_added', added.status === 201 && added.data.role === 'VIEWER');
  const visible = await request(peer, 'GET', route);
  check('viewer_can_read', visible.status === 200);
  const viewerWrite = await request(peer, 'PUT', route, { name: 'Forbidden viewer rename' });
  check('viewer_cannot_change_workspace', viewerWrite.status === 403);
  const viewerDelete = await request(peer, 'DELETE', route);
  check('viewer_cannot_delete_workspace', viewerDelete.status === 403);
  const promoted = await request(owner, 'PUT', route + `/members/${peer.id}`, { role: 'EDITOR' });
  check('editor_role_updated', promoted.status === 200 && promoted.data.role === 'EDITOR');
  const editorWrite = await request(peer, 'PUT', route, { name: 'Forbidden editor rename' });
  check('editor_cannot_change_owner_settings', editorWrite.status === 403);
  const removed = await request(owner, 'DELETE', route + `/members/${peer.id}`);
  check('member_revoked', removed.status === 200);
  const revokedRead = await request(peer, 'GET', route);
  check('revoked_session_denied_immediately', [403, 404].includes(revokedRead.status));
  const updated = await request(owner, 'PUT', route, { name: `Product acceptance verified ${label}` });
  check('owner_updates_workspace', updated.status === 200);
  const ownerLeave = await request(owner, 'POST', route + '/leave');
  check('owner_cannot_orphan_workspace', ownerLeave.status === 403);
  await save();

  const modulePath = options.get('--automation-module') || path.join(process.env.LOCALAPPDATA,
    'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js');
  const { puppeteer } = await import(pathToFileURL(modulePath).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe',
    headless: true, args: ['--disable-background-networking', '--disable-component-update', '--no-first-run', '--disable-sync'] });
  for (const [device, width, height, mobile] of viewports) {
    const fixtureTitle = `Acceptance ${device} disposable summary`;
    const fixture = knowledgeOnly ? null : await request(owner, 'POST', '/study/artifacts', {
      workspace_id: workspace, artifact_type: 'summary', title: fixtureTitle,
      content_markdown: '# Acceptance summary\n\n**Verified UI fixture**, not AI-generated evidence.\n\n| Topic | Value |\n|---|---|\n| Example | 42 |\n\n$x^2 + y^2 = z^2$',
    });
    if (fixture) {
      check(`${device}_manual_fixture_created`, fixture.status === 200);
      if (!fixture.ok) throw new Error('Disposable artifact setup failed');
      disposableArtifacts.add(fixture.data.id);
    }
    const context = await browser.createBrowserContext();
    const page = await context.newPage();
    activePage = page;
    await page.setViewport({ width, height, isMobile: mobile, hasTouch: mobile, deviceScaleFactor: 1 });
    await page.evaluateOnNewDocument(() => {
      // Exercise normal auth Storage in an isolated disposable browser context.
      if (!localStorage.getItem('ocr_ink_language')) localStorage.setItem('ocr_ink_language', 'en');
    });
    await page.setRequestInterception(true);
    page.on('request', req => {
      const url = new URL(req.url());
      const local = [origin, api, 'http://127.0.0.1:8000'].includes(url.origin);
      const authWrite = req.method() === 'POST' && ['/api/v1/auth/login', '/api/v1/auth/logout', '/api/v1/auth/refresh'].includes(url.pathname);
      const fixtureDelete = fixture && req.method() === 'DELETE' && url.pathname === `/api/v1/study/artifacts/${fixture.data.id}`;
      const fixtureExport = fixture && req.method() === 'POST' && url.pathname === `/api/v1/study/artifacts/${fixture.data.id}/export`;
      if (['data:', 'blob:'].includes(url.protocol) || local && (['GET', 'OPTIONS'].includes(req.method()) || authWrite || fixtureDelete || fixtureExport)) {
        void req.continue();
      } else {
        evidence.blocked_requests.push({ phase, method: req.method(), path: local ? url.pathname : '[external]' });
        void req.abort('blockedbyclient');
      }
    });
    page.on('pageerror', error => evidence.page_errors.push({ phase, type: error.name, message: safeMessage(error.message) }));
    page.on('response', response => {
      if (response.status() >= 400) {
        const url = new URL(response.url());
        evidence.unexpected_http_errors.push({ phase, path: url.pathname, status: response.status() });
      }
    });
    phase = `${device}_form_login`;
    await page.goto(origin + '/login', { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForSelector('#email', { visible: true, timeout: 60000 });
    await page.type('#email', owner.email);
    await page.type('#password', owner.password);
    const loginResponse = page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/auth/login' && r.request().method() === 'POST', { timeout: 45000 });
    await page.click('button[type="submit"]');
    check(`${device}_form_login_http`, (await loginResponse).status() === 200);
    await page.waitForFunction(() => location.pathname !== '/login', { timeout: 45000 });
    const auth = await page.evaluate(() => ({ access: localStorage.getItem('accessToken'), refresh: localStorage.getItem('refreshToken') }));
    if (!auth.access) throw new Error('Browser login did not store auth');
    secrets.push(auth.access, auth.refresh);
    check(`${device}_form_login_authenticated`, Boolean(auth.access));
    await page.evaluate(id => localStorage.setItem('currentWorkspaceId', id), workspace);
    for (const [locale, theme] of appearances) {
    await page.evaluate(({ locale, theme }) => {
      localStorage.setItem('ocr_ink_language', locale);
      if (theme) localStorage.setItem('theme', theme);
    }, { locale, theme });
    for (const route of routes) {
      const viewId = readyMatrix ? `${device}_${locale}_${theme}` : device;
      phase = `${viewId}_${route.replaceAll('/', '_') || 'home'}`;
      const response = await page.goto(origin + route, { waitUntil: 'domcontentloaded', timeout: 60000 });
      await page.waitForSelector('header', { timeout: 45000 });
      await page.waitForFunction(() => document.querySelector('main h1, main h2, main h3')
        && document.body.innerText.length > 100, { timeout: 45000 });
      await sleep(500);
      const layout = await page.evaluate(() => ({ route: location.pathname, width: innerWidth,
        scroll_width: document.documentElement.scrollWidth, body_characters: document.body.innerText.length,
        login_form_visible: Boolean(document.querySelector('#email') && document.querySelector('#password')),
        workspace_id: localStorage.getItem('currentWorkspaceId'), headings: document.querySelectorAll('h1,h2,h3').length,
        actual_locale: localStorage.getItem('ocr_ink_language'), dark: document.documentElement.classList.contains('dark') }));
      // A cached navigation may expose 304 while the actual DOM loads normally.
      // Authentication, content, geometry and appearance checks still apply.
      const passed = [200, 304].includes(response.status()) && !layout.login_form_visible && layout.body_characters > 100
        && layout.scroll_width <= layout.width + 1 && layout.workspace_id === workspace
        && (!readyMatrix || layout.actual_locale === locale && layout.dark === (theme === 'dark'));
      if (route === '/knowledge') {
        const content = await page.$eval('[data-testid="knowledge-main"]', element => {
          const rect = element.getBoundingClientRect();
          return { left: rect.left, right: rect.right, top: rect.top, width: rect.width,
            viewport: innerWidth, visible_height: Math.min(rect.bottom, innerHeight) - Math.max(0, rect.top) };
        });
        check(`${viewId}_knowledge_main_not_clipped`, content.width >= 240 && content.left >= 0
          && content.right <= content.viewport + 1 && content.visible_height >= 120);
      }
      if (route === '/transformations') {
        const tasks = await page.$$eval('[data-testid="study-task-card"]', nodes => nodes.map(node => {
          const rect = node.getBoundingClientRect();
          return { left: rect.left, right: rect.right, top: rect.top, bottom: rect.bottom,
            width: rect.width, height: rect.height };
        }));
        const overlap = tasks.some((a, index) => tasks.slice(index + 1).some(b =>
          Math.min(a.right, b.right) - Math.max(a.left, b.left) > 1
          && Math.min(a.bottom, b.bottom) - Math.max(a.top, b.top) > 1));
        layout.task_cards = tasks;
        check(`${viewId}_study_tasks_nonoverlapping`, tasks.length > 0 && !overlap
          && tasks.every(rect => rect.width >= 80 && rect.height >= 72));
      }
      check(`${viewId}_route_${route}`, passed);
      const filename = `${viewId}_${route.replaceAll('/', '') || 'dashboard'}.png`;
      await page.screenshot({ path: path.join(output, filename), fullPage: false });
      evidence.views.push({ device, locale, theme, requested_route: route, http_status: response.status(), layout,
        screenshot: filename, sha256: createHash('sha256').update(await readFile(path.join(output, filename))).digest('hex'), passed });
      await save();
    }
    }
    if (knowledgeOnly || transformationsOnly || readyMatrix) {
      const signedOut = await request({ token: auth.access }, 'POST', '/auth/logout');
      check(`${device}_focused_session_logout`, signedOut.status === 200);
      await context.close();
      continue;
    }
    phase = `${device}_study_output_controls`;
    await page.goto(origin + '/transformations', { waitUntil: 'domcontentloaded', timeout: 60000 });
    const deleteSelector = `button[aria-label="Delete result: ${fixtureTitle}"]`;
    const downloadSelector = `button[aria-label="Download result: ${fixtureTitle}"]`;
    await page.waitForSelector(deleteSelector, { visible: true, timeout: 45000 });
    const fixtureOpened = await page.evaluate(title => {
      const titleNode = [...document.querySelectorAll('p')].find(node => node.textContent.trim() === title);
      const button = titleNode?.closest('button');
      if (!button) return false;
      button.click(); return true;
    }, fixtureTitle);
    check(`${device}_study_open_button`, fixtureOpened);
    await page.waitForSelector('[role="dialog"] .katex', { timeout: 30000 });
    check(`${device}_study_math_and_table_rendered`, await page.evaluate(() => {
      const modal = document.querySelector('[role="dialog"]');
      return Boolean(modal?.querySelector('.katex') && modal?.querySelector('table') && modal?.querySelector('strong'));
    }));
    await page.keyboard.press('Escape');
    await page.waitForFunction(() => !document.querySelector('[role="dialog"]'), { timeout: 10000 });
    const downloadResponse = page.waitForResponse(r => new URL(r.url()).pathname.includes(`/artifacts/${fixture.data.id}/download`), { timeout: 30000 });
    const downloadDir = path.join(output, `downloads-${device}`);
    await mkdir(downloadDir, { recursive: true });
    const cdp = await page.createCDPSession();
    await cdp.send('Page.setDownloadBehavior', { behavior: 'allow', downloadPath: downloadDir });
    await page.click(downloadSelector);
    const downloaded = await downloadResponse;
    check(`${device}_study_download_http`, downloaded.status() === 200);
    let downloadFile;
    for (let attempt = 0; attempt < 60; attempt += 1) {
      downloadFile = (await readdir(downloadDir)).find(file => !file.endsWith('.crdownload') && !file.endsWith('.tmp'));
      if (downloadFile) break;
      await sleep(500);
    }
    if (!downloadFile) throw new Error('Browser download did not complete');
    const bytes = await readFile(path.join(downloadDir, downloadFile));
    check(`${device}_study_download_content`, bytes.length > 40 && bytes.toString('utf8').includes('Acceptance summary'));
    await page.click(deleteSelector);
    const cancelSelector = '[data-radix-popper-content-wrapper] button';
    await page.waitForSelector(cancelSelector, { visible: true, timeout: 10000 });
    const cancelled = await page.evaluate(() => {
      const button = [...document.querySelectorAll('[data-radix-popper-content-wrapper] button')].find(b => b.textContent.trim() === 'Cancel');
      if (!button) return false;
      button.click(); return true;
    });
    check(`${device}_study_delete_confirmation_cancel`, cancelled);
    const retained = await request(owner, 'GET', `/study/artifacts/${fixture.data.id}`);
    check(`${device}_study_cancel_keeps_result`, retained.status === 200);
    await page.click(deleteSelector);
    await page.waitForSelector(cancelSelector, { visible: true });
    const deleteResponse = page.waitForResponse(r => r.request().method() === 'DELETE' && new URL(r.url()).pathname === `/api/v1/study/artifacts/${fixture.data.id}`, { timeout: 30000 });
    await page.evaluate(() => [...document.querySelectorAll('[data-radix-popper-content-wrapper] button')]
      .find(b => b.textContent.trim() === 'Delete result')?.click());
    check(`${device}_study_confirm_delete`, (await deleteResponse).status() === 204);
    const deleted = await request(owner, 'GET', `/study/artifacts/${fixture.data.id}`);
    check(`${device}_study_deleted_unavailable`, deleted.status === 404);
    disposableArtifacts.delete(fixture.data.id);
    await page.goto(origin + '/settings', { waitUntil: 'domcontentloaded', timeout: 60000 });
    await page.waitForSelector('#settings-appearance', { timeout: 45000 });
    phase = `${device}_settings_controls`;
    const clickText = async text => page.evaluate(value => {
      const button = [...document.querySelectorAll('button')].find(b => b.textContent.trim() === value);
      if (!button) return false;
      button.click(); return true;
    }, text);
    check(`${device}_dark_button`, await clickText('Dark'));
    await page.waitForFunction(() => document.documentElement.classList.contains('dark'), { timeout: 10000 });
    check(`${device}_dark_applied`, true);
    check(`${device}_light_button`, await clickText('Light'));
    await page.waitForFunction(() => !document.documentElement.classList.contains('dark'), { timeout: 10000 });
    check(`${device}_light_applied`, true);
    check(`${device}_vietnamese_button`, await clickText('Tiếng Việt'));
    await sleep(400);
    check(`${device}_vietnamese_persisted`, await page.evaluate(() => localStorage.getItem('ocr_ink_language') === 'vi'));
    check(`${device}_english_button`, await clickText('English'));
    await sleep(400);
    check(`${device}_english_persisted`, await page.evaluate(() => localStorage.getItem('ocr_ink_language') === 'en'));
    phase = `${device}_logout`;
    const logoutResponse = page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/auth/logout', { timeout: 30000 });
    check(`${device}_logout_button`, await clickText('Log out') || await clickText('Logout') || await clickText('Sign out'));
    check(`${device}_logout_http`, (await logoutResponse).status() === 200);
    await page.waitForFunction(() => location.pathname === '/login', { timeout: 30000 });
    await page.waitForFunction(() => !localStorage.getItem('accessToken') && !localStorage.getItem('refreshToken'), { timeout: 15000 });
    check(`${device}_logout_cleared`, await page.evaluate(() => !localStorage.getItem('accessToken') && !localStorage.getItem('refreshToken')));
    const revoked = await fetch(api + '/api/v1/auth/me', { headers: { Authorization: `Bearer ${auth.access}` }, signal: AbortSignal.timeout(20000) });
    check(`${device}_logged_out_session_revoked`, revoked.status === 401);
    await context.close();
    console.log(`BROWSER ${device}: credentialed routes and controls completed`);
  }
  check('no_browser_exceptions', evidence.page_errors.length === 0);
  check('no_unexpected_browser_http_errors', evidence.unexpected_http_errors.length === 0);
} catch (error) {
  evidence.failure_phase = phase;
  evidence.error_type = error?.constructor?.name || 'Error';
  evidence.error_message = safeMessage(error?.message);
  if (activePage && !activePage.isClosed()) {
    evidence.failure_view = await activePage.evaluate(() => ({
      path: location.pathname, ready_state: document.readyState,
      body_characters: document.body.innerText.length,
      headings: [...document.querySelectorAll('h1,h2,h3')].map(node => node.textContent),
      email_input: Boolean(document.querySelector('#email')),
      dialog_count: document.querySelectorAll('[role="dialog"]').length,
    })).catch(() => null);
  }
  check('completed_without_exception', false);
} finally {
  if (browser) await browser.close();
  phase = 'cleanup';
  for (const id of disposableArtifacts) {
    try {
      const response = await request(accounts[0], 'DELETE', '/study/artifacts/' + id);
      check('disposable_artifact_cleanup', [204, 404].includes(response.status));
    } catch { check('disposable_artifact_cleanup', false); }
  }
  for (const id of workspaces) {
    try {
      const response = await request(accounts[0], 'DELETE', '/workspaces/' + id);
      check('own_workspace_deleted_after_probe', response.status === 200);
      const after = await request(accounts[0], 'GET', '/workspaces/' + id);
      check('deleted_workspace_unavailable', [403, 404].includes(after.status));
    } catch { check('own_workspace_cleanup', false); }
  }
  for (const [index, account] of accounts.entries()) {
    if (!account.token) continue;
    try {
      const response = await request(account, 'POST', '/auth/logout', { refresh_token: account.refresh });
      check(`account_${index + 1}_api_session_logout`, response.status === 200);
    } catch { check(`account_${index + 1}_api_session_logout`, false); }
  }
  evidence.finished_at = new Date().toISOString();
  evidence.outcome = Object.values(evidence.checks).every(Boolean)
    && evidence.views.length === routes.length * viewports.length * appearances.length ? 'pass' : 'findings';
  await save();
}
console.log(JSON.stringify({ outcome: evidence.outcome, checks: evidence.checks, views: evidence.views.length,
  failure_phase: evidence.failure_phase, output }));
process.exitCode = evidence.outcome === 'pass' ? 0 : 1;
