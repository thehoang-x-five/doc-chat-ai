// Read-only authenticated route probe. Auth injection is setup, not a login test.
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const root = process.cwd();
const options = new Map();
for (let i = 2; i < process.argv.length; i += 2) options.set(process.argv[i], process.argv[i + 1]);
const label = options.get('--label') || '20261019_authenticated_ui';
if (!/^[a-zA-Z0-9_-]+$/.test(label)) throw new Error('Invalid output label');
const output = path.join(root, 'server/evaluation/results/full_flow_55', label);
const owner = '01ddb1f6-3c93-49d9-9fc2-c21b152561fb';
const workspaceNames = new Map([
  ['322ee8a9-ddc2-445d-9f71-af0b9f91829b', 'huhuhu'],
  ['f5234304-a9f0-4632-8813-eca5d6d81b1a', 'huhuhu-regression-20261019'],
]);
const workspace = options.get('--workspace-id') || '322ee8a9-ddc2-445d-9f71-af0b9f91829b';
const workspaceName = workspaceNames.get(workspace);
if (!workspaceName) throw new Error('Workspace is outside the public-test allowlist');
const runId = options.get('--run-id') || '4bc116f3-e88a-4c4a-bdfe-843e8480e49e';
if (!/^[a-f0-9-]{36}$/.test(runId)) throw new Error('Invalid run ID');
let artifactId;
let artifactType;
const origin = 'http://localhost:5173';
const api = 'http://localhost:8000';
const apiOrigins = [origin, api, 'http://127.0.0.1:8000'];
const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
const evidence = {
  started_at: new Date().toISOString(), outcome: 'incomplete',
  setup: 'Existing active owner session via docker exec _auth; GET auth/me; session injection, NOT credentialed login.',
  isolation: 'Separate Puppeteer browser and incognito context. In-memory Storage facade; JWT never passed to persistent browser storage. No HAR, trace, cookies, headers, or response bodies saved.',
  scope: { owner_id: owner, workspace_id: workspace, workspace_name: workspaceName, target_run_id: runId,
    routes: ['/transformations', '/knowledge', `/transformations?run=${runId}`],
    forbidden: 'All mutations, provider probes/calls, exports/downloads, job creation, existing account changes, service restarts; only the explicitly selected run may be opened.',
    screenshot_policy: 'Only requested public-test workspace; identity, other workspace names, document/result metadata and summary body redacted in screenshots. Content presence/layout measured before redaction.' },
  setup_requests: [], network: [], blocked_requests: [], request_failures: [], http_failures: [],
  js_errors: [], console_errors: [], views: [], checks: {},
};
let token = '';
let browser;
let phase = 'setup';
const safe = value => String(value).replaceAll(token || '\0', '[REDACTED]')
  .replace(/eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+/g, '[JWT REDACTED]')
  .replace(/[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}/gi, '[EMAIL REDACTED]')
  .replace(/([?&](?:token|code|key|auth|signature)=)[^&\s]+/gi, '$1[REDACTED]').slice(0, 1200);
function location(url) {
  const u = new URL(url);
  return { origin: u.origin, path: [origin, api, 'http://127.0.0.1:8000'].includes(u.origin) ? u.pathname : '[external path redacted]',
    scope: Object.fromEntries(['workspace_id', 'active_only', 'limit', 'offset', 'run'].filter(k => u.searchParams.has(k)).map(k => [k, u.searchParams.get(k)])) };
}
async function get(endpoint) {
  const response = await fetch(api + endpoint, { headers: { Authorization: `Bearer ${token}` }, redirect: 'error', signal: AbortSignal.timeout(20000) });
  evidence.setup_requests.push({ method: 'GET', ...location(api + endpoint), status: response.status });
  if (!response.ok) throw new Error(`Setup GET failed: ${response.status}`);
  return response.json();
}
function allowedApi(u) {
  if (u.pathname === '/api/v1/auth/me' || u.pathname === '/api/v1/workspaces') return true;
  if (u.pathname === '/api/v1/notifications/inbox') return true;
  if (u.pathname === `/api/v1/study/runs/${runId}`) return true;
  if (artifactId && (u.pathname === `/api/v1/study/artifacts/${artifactId}`
    || new RegExp(`^/api/v1/study/artifacts/${artifactId}/visuals/\\d+(?:/shots/\\d+)?$`).test(u.pathname))) return true;
  if (u.pathname === `/api/v1/categories/${workspace}`) return true;
  return ['/api/v1/documents', '/api/v1/study/runs', '/api/v1/study/quizzes', '/api/v1/study/flashcards', '/api/v1/study/artifacts'].includes(u.pathname)
    && u.searchParams.get('workspace_id') === workspace;
}
async function snapshot(page, name) {
  await page.evaluate(() => document.fonts.ready);
  const layout = await page.evaluate(() => {
    const modal = document.querySelector('[role="dialog"]');
    const bounds = el => { const r = el.getBoundingClientRect(); return { x: r.x, y: r.y, width: r.width, height: r.height, right: r.right, bottom: r.bottom }; };
    const body = modal?.lastElementChild;
    const visible = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
    return {
      viewport: { width: innerWidth, height: innerHeight }, scroll_width: document.documentElement.scrollWidth,
      workspace_id: localStorage.getItem('currentWorkspaceId'), route: location.pathname,
      modal: modal ? { bounds: bounds(modal), semantic_role: modal.getAttribute('role'), aria_modal: modal.getAttribute('aria-modal'),
        content_characters: body?.innerText.length || 0, content_scroll_height: body?.scrollHeight,
        content_client_height: body?.clientHeight, close_control: !!modal.querySelector('button[aria-label]'),
        controls: [...modal.querySelectorAll('button')].filter(visible).map(el => ({ label: el.getAttribute('aria-label') || el.getAttribute('title') || el.innerText, ...bounds(el) })),
        heading_present: !!modal.querySelector('h2')?.textContent.trim() } : null,
      modal_images: modal ? [...modal.querySelectorAll('img')].filter(visible).map(el => ({ loaded: el.complete && el.naturalWidth > 0, width: el.naturalWidth, height: el.naturalHeight })) : [],
      headings_count: document.querySelectorAll('h1,h2,h3').length,
      visible_buttons: [...document.querySelectorAll('button')].filter(visible).length,
    };
  });
  // Redact all API-derived display strings and content without changing layout.
  const redactions = await page.evaluate(() => {
    const changes = [];
    const mask = el => { if (el && !changes.some(([node]) => node === el)) { changes.push([el, el.style.visibility]); el.style.visibility = 'hidden'; } };
    mask(document.querySelector('header button[title]'));
    const modal = document.querySelector('[role="dialog"]');
    if (modal) { mask(modal.querySelector('h2')); mask(modal.lastElementChild); }
    for (const el of document.querySelectorAll('main h3, main h4, main aside p, main aside h2, main aside h3')) mask(el);
    // Hiding source/result text also covers unverified/private filenames in test workspaces.
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    const terms = window.__probeRedactTerms || [];
    const textChanges = [];
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (terms.some(term => term.length >= 3 && node.nodeValue.includes(term))) {
        textChanges.push([node, node.nodeValue]); node.nodeValue = node.nodeValue.replace(/\S/g, 'x');
      }
    }
    window.__probeRestore = () => { for (const [el, visibility] of changes) el.style.visibility = visibility; for (const [node, text] of textChanges) node.nodeValue = text; delete window.__probeRestore; };
    return { hidden_elements: changes.length, redacted_text_nodes: textChanges.length };
  });
  const filename = `${name}.png`;
  try { await page.screenshot({ path: path.join(output, filename), fullPage: false }); }
  finally { await page.evaluate(() => window.__probeRestore?.()); }
  const bytes = await readFile(path.join(output, filename));
  evidence.views.push({ name, route: new URL(page.url()).pathname, layout, redactions,
    screenshot: filename, sha256: createHash('sha256').update(bytes).digest('hex'),
    no_horizontal_overflow: layout.scroll_width <= layout.viewport.width + 1,
    correct_workspace: layout.workspace_id === workspace,
  });
}
await mkdir(output, { recursive: true });
try {
  const previous = await readFile(path.join(output, 'probe.json'), 'utf8');
  const stamp = JSON.parse(previous).started_at.replace(/[^0-9]/g, '');
  await writeFile(path.join(output, `attempt_${stamp}.json`), previous, 'utf8');
} catch (error) { if (error.code !== 'ENOENT') throw error; }
try {
  console.log('SETUP: acquire active-session access token in private subprocess pipe');
  const python = [
    'import asyncio, contextlib, io, sys',
    'with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):',
    ' from evaluation.upload_chat_e2e import _auth, DEFAULT_USER_ID',
    ' token = asyncio.run(_auth(DEFAULT_USER_ID))',
    'sys.stdout.write(token)',
  ].join('\n');
  const result = await promisify(execFile)('docker', ['exec', '-w', '/app', 'thedocai-celery-index', 'python', '-B', '-c', python], { timeout: 40000, maxBuffer: 1024 * 1024, windowsHide: true });
  token = result.stdout.trim();
  result.stdout = ''; result.stderr = '';
  if (!/^eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(token)) throw new Error('Invalid private token transport');
  const me = await get('/api/v1/auth/me');
  if (me.id !== owner || me.is_active === false) throw new Error('Owner session verification failed');
  evidence.checks.auth_me_owner = true;
  const user = { id: me.id, email: me.email, name: me.full_name || me.name || '',
    role: String(me.role_global || me.role).toLowerCase() === 'admin' ? 'admin' : 'user',
    isActive: me.is_active ?? true, createdAt: me.created_at || me.createdAt,
    updatedAt: me.updated_at || me.updatedAt, lastLogin: me.last_login_at || me.lastLogin,
    emailVerifiedAt: me.email_verified_at || me.emailVerifiedAt, createdBy: me.created_by || me.createdBy, googleId: me.google_id || me.googleId,
    avatarUrl: me.avatar_url || me.avatarUrl };
  const workspacesData = await get('/api/v1/workspaces');
  const workspaces = workspacesData.items || workspacesData.workspaces || workspacesData;
  evidence.checks.workspace_visible = Array.isArray(workspaces) && workspaces.some(w => w.id === workspace && w.name === workspaceName);
  if (!evidence.checks.workspace_visible) throw new Error('Target workspace not visible');
  const run = await get(`/api/v1/study/runs/${runId}`);
  evidence.target_run = { id: run.id, workspace_id: run.workspace_id, status: run.status, artifact_type: run.artifact_type,
    result_kind: run.result?.kind, output_id: run.result?.output_id };
  evidence.checks.completed_target = run.workspace_id === workspace && run.status === 'DONE' && run.result?.kind === 'artifact';
  if (!evidence.checks.completed_target) throw new Error('Completed target run verification failed');
  artifactId = run.result.output_id;
  artifactType = run.artifact_type;
  const redactTerms = [me.email, me.full_name, me.name, ...workspaces.filter(w => w.id !== workspace).map(w => w.name)].filter(Boolean);
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--disable-component-update', '--no-first-run', '--disable-sync', '--disable-breakpad', '--disable-crash-reporter', '--disable-extensions', '--disk-cache-size=0'] });
  const context = await browser.createBrowserContext();
  const page = await context.newPage();
  await page.setCacheEnabled(false);
  await page.setBypassServiceWorker(true);
  await page.setRequestInterception(true);
  page.on('request', request => {
    const u = new URL(request.url());
    const fact = { phase, method: request.method(), ...location(request.url()), resource_type: request.resourceType() };
    if (apiOrigins.includes(u.origin) && ['GET', 'OPTIONS'].includes(request.method()) && u.pathname === '/api/v1/models') {
      evidence.blocked_requests.push({ ...fact, reason: 'model catalog replaced with empty fixture; no provider probes' });
      void request.respond({ status: request.method() === 'OPTIONS' ? 204 : 200, contentType: 'application/json',
        headers: { 'access-control-allow-origin': origin, 'access-control-allow-methods': 'GET, OPTIONS',
          'access-control-allow-headers': 'authorization, content-type' },
        body: request.method() === 'OPTIONS' ? '' : JSON.stringify({ models: [] }) });
      return;
    }
    const allowed = (request.method() === 'OPTIONS' && apiOrigins.includes(u.origin) && allowedApi(u)) || (request.method() === 'GET' && (
      (u.origin === origin && !u.pathname.startsWith('/api/')) ||
      (apiOrigins.includes(u.origin) && allowedApi(u)) || ['data:', 'blob:'].includes(u.protocol)));
    if (allowed) { evidence.network.push(fact); void request.continue(); }
    else {
      evidence.blocked_requests.push({ ...fact, reason: u.pathname.startsWith('/api/v1/models') ? 'provider_probe_endpoint' : 'outside_read_only_allowlist' });
      void request.abort('blockedbyclient');
    }
  });
  page.on('response', response => {
    const fact = { phase, method: response.request().method(), ...location(response.url()), status: response.status() };
    const request = evidence.network.findLast(item => item.origin === fact.origin && item.path === fact.path && item.status === undefined);
    if (request) request.status = fact.status;
    if (response.status() >= 400) evidence.http_failures.push(fact);
  });
  page.on('requestfailed', request => evidence.request_failures.push({ phase, method: request.method(), ...location(request.url()), error: safe(request.failure()?.errorText) }));
  page.on('pageerror', error => evidence.js_errors.push({ phase, name: error.name, message: safe(error.message) }));
  page.on('console', message => { if (['error', 'warn'].includes(message.type())) evidence.console_errors.push({ phase, type: message.type(), message: safe(message.text()) }); });
  page.on('dialog', dialog => { evidence.js_errors.push({ phase, name: 'UnexpectedBrowserDialog' }); void dialog.dismiss(); });
  await page.evaluateOnNewDocument((accessToken, userPayload, targetWorkspace, terms) => {
    // Preserve normal Storage API usage while preventing any disk-backed auth write.
    const makeStorage = () => {
      const map = new Map();
      return { get length() { return map.size; }, key: index => [...map.keys()][index] ?? null,
        getItem: key => map.get(String(key)) ?? null, setItem: (key, value) => map.set(String(key), String(value)),
        removeItem: key => map.delete(String(key)), clear: () => map.clear() };
    };
    const storage = makeStorage();
    Object.defineProperty(window, 'localStorage', { value: storage });
    Object.defineProperty(window, 'sessionStorage', { value: makeStorage() });
    storage.setItem('accessToken', accessToken);
    storage.setItem('ocr-ink-auth', JSON.stringify({ user: userPayload, accessToken, refreshToken: null, accessTokenExpiresAt: null }));
    storage.setItem('currentWorkspaceId', targetWorkspace);
    storage.setItem('ocr_ink_language', 'en');
    window.__probeRedactTerms = terms;
  }, token, user, workspace, redactTerms);
  // Record only metadata strings for screenshot redaction, never response bodies.
  page.on('response', async response => {
    if (!response.ok() || !response.url().includes('/api/v1/')) return;
    try {
      const data = await response.json();
      const terms = [];
      function collect(value) {
        if (Array.isArray(value)) { for (const item of value) collect(item); }
        else if (value && typeof value === 'object') for (const [key, item] of Object.entries(value)) {
          if (['title', 'name', 'original_name', 'originalName', 'content_summary', 'description', 'summary'].includes(key) && typeof item === 'string' && item !== workspaceName) terms.push(item);
          else if (item && typeof item === 'object') collect(item);
        }
      }
      collect(data);
      if (terms.length && !page.isClosed()) await page.evaluate(items => window.__probeRedactTerms?.push(...items), terms);
    } catch { /* A response can finish after its route has been replaced. */ }
  });
  const navigate = async route => {
    const response = await page.goto(origin + route, { waitUntil: 'domcontentloaded', timeout: 45000 });
    if (response?.status() !== 200) throw new Error('Frontend route did not return HTTP 200');
    await page.waitForSelector('header button[role="combobox"]', { timeout: 45000 });
    await pause(600);
  };
  for (const [device, width, height, mobile] of [['desktop', 1440, 1000, false], ['mobile', 390, 844, true]]) {
    console.log(`BROWSER: ${device} transformations, knowledge, completed ${artifactType}`);
    await page.setViewport({ width, height, isMobile: mobile, hasTouch: mobile, deviceScaleFactor: 1 });
    phase = `${device}_transformations`;
    await navigate('/transformations');
    if (device === 'desktop') {
      evidence.checks.desktop_workspace_seeded_setup = await page.evaluate(
        target => localStorage.getItem('currentWorkspaceId') === target, workspace,
      );
    }
    await snapshot(page, phase);
    phase = `${device}_knowledge`;
    await navigate('/knowledge');
    await snapshot(page, phase);
    phase = `${device}_${artifactType}`;
    await navigate(`/transformations?run=${runId}`);
    try { await page.waitForSelector('[role="dialog"] h2', { visible: true, timeout: 15000 }); }
    catch { evidence.checks[`${device}_deep_link_dialog`] = false; }
    if (artifactType === 'five_min_lesson') {
      try {
        await page.waitForFunction(() => [...document.querySelectorAll('[role="dialog"] img')]
          .some(img => img.complete && img.naturalWidth > 0), { timeout: 20000 });
        // Offscreen thumbnails are intentionally lazy. Scroll them into view
        // before asserting decode, rather than treating lazy loading as failure.
        for (const img of await page.$$('[role="dialog"] img[loading="lazy"]')) {
          await img.evaluate(el => el.scrollIntoView({ block: 'nearest' }));
          await page.waitForFunction(el => el.complete && el.naturalWidth > 0,
            { timeout: 10000 }, img);
        }
        await page.evaluate(() => {
          for (const el of document.querySelectorAll('[role="dialog"] *')) {
            if (el.scrollHeight > el.clientHeight) el.scrollTop = 0;
          }
        });
      } catch { evidence.checks[`${device}_lesson_images_loaded`] = false; }
    }
    await snapshot(page, phase);
    const view = evidence.views.at(-1);
    evidence.checks[`${device}_deep_link_dialog`] = !!view.layout.modal;
    evidence.checks[`${device}_artifact_content`] = (view.layout.modal?.content_characters || 0) > 100;
    if (artifactType === 'five_min_lesson') evidence.checks[`${device}_lesson_images_loaded`] =
      view.layout.modal_images.length > 0 && view.layout.modal_images.every(img => img.loaded);
    evidence.checks[`${device}_dialog_fits`] = !!view.layout.modal && view.layout.modal.bounds.x >= 0 && view.layout.modal.bounds.right <= width + 1 && view.layout.modal.bounds.y >= 0 && view.layout.modal.bounds.bottom <= height + 1;
    evidence.checks[`${device}_dialog_semantics`] = view.layout.modal?.semantic_role === 'dialog' && view.layout.modal?.aria_modal === 'true';
    if (view.layout.modal) {
      const controls = await page.$$('[role="dialog"] button:not([disabled])');
      if (controls.length) {
        await controls.at(-1).focus();
        await page.keyboard.press('Tab');
        evidence.checks[`${device}_dialog_focus_trapped`] = await page.evaluate(
          () => !!document.querySelector('[role="dialog"]')?.contains(document.activeElement),
        );
      } else evidence.checks[`${device}_dialog_focus_trapped`] = false;
      await page.keyboard.press('Escape'); await pause(150);
      evidence.checks[`${device}_dialog_escape_dismisses`] = !(await page.$('[role="dialog"]'));
      if (!evidence.checks[`${device}_dialog_escape_dismisses`]) {
        const buttons = await page.$$('[role="dialog"] button[aria-label]');
        if (buttons.length) await buttons.at(-1).click();
      }
      evidence.checks[`${device}_dialog_close_control`] = !(await page.$('[role="dialog"]'));
    }
  }
  evidence.checks.no_js_exceptions = evidence.js_errors.length === 0;
  evidence.checks.no_http_failures = evidence.http_failures.length === 0;
  evidence.checks.only_reads_and_cors_preflights_sent = evidence.network.every(item => ['GET', 'OPTIONS'].includes(item.method));
  evidence.checks.six_views_captured = evidence.views.length === 6;
  evidence.checks.all_routes_in_target_workspace = evidence.views.every(view => view.correct_workspace);
  evidence.checks.no_horizontal_overflow = evidence.views.every(view => view.no_horizontal_overflow);
  evidence.outcome = Object.values(evidence.checks).every(Boolean) ? 'pass_with_scoped_network_blocks' : 'findings';
  await page.evaluate(() => { localStorage.clear(); sessionStorage.clear(); });
  await context.close();
} catch (error) {
  evidence.error = { phase, name: error.constructor?.name || 'Error', message: safe(error.message) };
  evidence.outcome = 'failed';
} finally {
  if (browser) await browser.close();
  token = '';
  evidence.finished_at = new Date().toISOString();
  await writeFile(path.join(output, 'probe.json'), JSON.stringify(evidence, null, 2) + '\n', 'utf8');
}
console.log(JSON.stringify({ outcome: evidence.outcome, views: evidence.views.length, js_errors: evidence.js_errors.length, http_failures: evidence.http_failures.length, blocked_requests: evidence.blocked_requests.length, error: evidence.error, checks: evidence.checks, output }));
process.exitCode = evidence.outcome === 'failed' ? 1 : 0;
