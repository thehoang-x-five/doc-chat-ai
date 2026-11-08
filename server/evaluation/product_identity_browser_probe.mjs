// Real form/route identity checks; generated credentials never enter evidence.
import { randomBytes } from 'node:crypto';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const origin = 'http://localhost:5173';
const api = 'http://localhost:8000';
const label = process.argv[2];
if (!label || !/^[a-zA-Z0-9_-]+$/.test(label)) throw new Error('Unique evidence label required');
const output = path.resolve('server/evaluation/results/final_verification_round3', label);
await mkdir(output); // Never overwrite another run.
const email = `identity-ui-${randomBytes(12).toString('hex')}@example.com`;
const password = `Fixture!9${randomBytes(16).toString('hex')}`;
const secrets = [email, password];
const result = { started_at: new Date().toISOString(), scope: 'Owned disposable identities; real forms, session/role/reload/logout and next-user cache. One labelled browser 429 fixture verifies presentation, not server enforcement. No OAuth, mail delivery, password reset or full-page matrix claim.', checks: [], requests: [], page_errors: [], cleanup: {} };
const check = (name, caseIds, passed, facts = {}) => result.checks.push({ name, case_ids: caseIds, passed: Boolean(passed), ...facts });
let browser, page, token, refresh, userId, workspaceId;
let phase = 'browser_setup';
let loginDelayMs = 0;
let networkMode = 'allow';
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
async function call(method, route, body, authToken = token) {
  const response = await fetch(api + '/api/v1' + route, { method, signal: AbortSignal.timeout(30000),
    headers: { ...(authToken ? { Authorization: `Bearer ${authToken}` } : {}), ...(body ? { 'Content-Type': 'application/json' } : {}) },
    ...(body ? { body: JSON.stringify(body) } : {}) });
  return { status: response.status, body: await response.json().catch(() => null) };
}
async function fill(selector, value) {
  await page.click(selector);
  await page.keyboard.down('Control'); await page.keyboard.press('A'); await page.keyboard.up('Control');
  await page.type(selector, value);
  if (!await page.$eval(selector, (input, expected) => input.value === expected, value))
    throw new Error(`Native field replacement failed: ${selector}`);
}
try {
  const modulePath = path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js');
  const { puppeteer } = await import(pathToFileURL(modulePath).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  await writeFile(path.join(output, 'progress.json'), JSON.stringify({ phase, browser_pid: browser.process()?.pid }));
  const context = await browser.createBrowserContext();
  page = await context.newPage();
  await page.setViewport({ width: 1440, height: 1000 });
  await page.evaluateOnNewDocument(() => localStorage.setItem('ocr_ink_language', 'en'));
  page.on('pageerror', error => result.page_errors.push({ type: error.name }));
  page.on('request', request => {
    const url = new URL(request.url());
    if ([origin, api, 'http://127.0.0.1:8000'].includes(url.origin) && url.pathname.startsWith('/api/'))
      result.requests.push({ method: request.method(), path: url.pathname });
  });
  await page.setRequestInterception(true);
  page.on('request', request => {
    const url = new URL(request.url());
    if (networkMode === 'logout_failure' && url.pathname === '/api/v1/auth/logout')
      setTimeout(() => { void request.abort('failed').catch(() => {}); }, 1000);
    else if (networkMode === 'rate_fixture' && url.pathname === '/api/v1/auth/login' && request.method() === 'POST')
      void request.respond({ status: 429, contentType: 'application/json', headers: {
        'Retry-After': '1', 'Access-Control-Allow-Origin': origin, 'Access-Control-Allow-Credentials': 'true' },
        body: JSON.stringify({ success: false, error: { code: 'TOO_MANY_REQUESTS', message: 'Too many authentication attempts' } }) }).catch(() => {});
    else if (loginDelayMs && url.pathname === '/api/v1/auth/login' && request.method() === 'POST')
      setTimeout(() => { void request.continue().catch(() => {}); }, loginDelayMs);
    else if (['data:', 'blob:'].includes(url.protocol) || [origin, api, 'http://127.0.0.1:8000'].includes(url.origin)) void request.continue().catch(() => {});
    else void request.abort('blockedbyclient').catch(() => {});
  });
  phase = 'registration_form';
  await page.goto(origin + '/register', { waitUntil: 'domcontentloaded' });
  await page.waitForSelector('#confirmPassword', { visible: true });
  await fill('#name', 'Disposable identity UI');
  await fill('#email', email);
  await fill('#password', 'Ab1!xy7');
  await fill('#confirmPassword', 'Ab1!xy7');
  await page.click('button[type="submit"]'); await sleep(350);
  check('registration_short_password_blocked_in_form', ['AUTH-03'], !result.requests.some(r => r.path === '/api/v1/auth/register'));
  await fill('#password', password);
  await fill('#confirmPassword', 'Different!Fixture123');
  await page.click('button[type="submit"]'); await sleep(350);
  check('registration_confirmation_mismatch_blocked', ['AUTH-03'], !result.requests.some(r => r.path === '/api/v1/auth/register'));
  await page.click('label:has(#password) button[type="button"]');
  check('password_show_control', ['AUTH-03'], await page.$eval('#password', input => input.type === 'text'));
  await page.click('label:has(#password) button[type="button"]');
  check('password_hide_control', ['AUTH-03'], await page.$eval('#password', input => input.type === 'password'));
  await fill('#confirmPassword', password);
  const registered = page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/auth/register' && r.request().method() === 'POST');
  await page.click('button[type="submit"]', { clickCount: 2 });
  const registration = await registered;
  check('registration_real_form_http', ['AUTH-01'], registration.status() === 201, { http_status: registration.status() });
  await page.waitForFunction(() => Boolean(localStorage.getItem('accessToken')), { timeout: 45000 });
  ({ token, refresh } = await page.evaluate(() => ({ token: localStorage.getItem('accessToken'), refresh: localStorage.getItem('refreshToken') })));
  secrets.push(token, refresh);
  const me = await call('GET', '/auth/me'); userId = me.body?.id;
  check('registration_form_api_principal_matches', ['AUTH-01', 'AUTH-06'], me.status === 200 && me.body.email === email && me.body.role_global === 'USER');
  check('registration_double_click_single_request', ['AUTH-05'], result.requests.filter(r => r.method === 'POST' && r.path === '/api/v1/auth/register').length === 1);
  phase = 'workspace_setup';
  const created = await call('POST', '/workspaces', { name: `Identity UI ${label}` }); workspaceId = created.body?.id;
  if (created.status !== 201) throw new Error('Owned workspace setup failed');
  await writeFile(path.join(output, 'progress.json'), JSON.stringify({ phase, browser_pid: browser.process()?.pid, actor_id: userId, workspace_id: workspaceId }));
  await page.evaluate(id => localStorage.setItem('currentWorkspaceId', id), workspaceId);
  phase = 'session_reload';
  await page.goto(origin + '/settings', { waitUntil: 'domcontentloaded' });
  await page.waitForSelector('header');
  await page.reload({ waitUntil: 'domcontentloaded' });
  await page.waitForSelector('header');
  const serverMe = await page.evaluate(async () => {
    const r = await fetch('http://localhost:8000/api/v1/auth/me', { headers: { Authorization: `Bearer ${localStorage.getItem('accessToken')}` } });
    const data = await r.json(); return { status: r.status, id: data.id, role: data.role_global };
  });
  check('me_after_reload_is_same_server_principal', ['AUTH-06'], serverMe.status === 200 && serverMe.id === userId && serverMe.role === 'USER');
  phase = 'admin_boundary';
  await page.goto(origin + '/users', { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => location.pathname !== '/users');
  const admin = await call('GET', '/admin/users');
  check('nonadmin_browser_and_api_denied', ['ADMIN-01'], new URL(page.url()).pathname !== '/users' && admin.status === 403);
  phase = 'login_enter';
  const logout = await call('POST', '/auth/logout', { refresh_token: refresh });
  check('server_logout_http', ['AUTH-11'], logout.status === 200);
  await page.evaluate(() => { localStorage.removeItem('accessToken'); localStorage.removeItem('refreshToken'); localStorage.removeItem('ocr-ink-auth'); });
  await page.goto(origin + '/login', { waitUntil: 'domcontentloaded' });
  await page.waitForSelector('#email', { visible: true });
  await fill('#email', email); await fill('#password', password);
  const beforeLoginCount = result.requests.filter(r => r.method === 'POST' && r.path === '/api/v1/auth/login').length;
  const loggedIn = page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/auth/login' && r.request().method() === 'POST');
  loginDelayMs = 750;
  await page.click('button[type="submit"]', { clickCount: 2 });
  check('login_pending_disables_submit_and_shows_spinner', ['AUTH-05'],
    await page.$eval('button[type="submit"]', button => button.disabled && Boolean(button.querySelector('.animate-spin'))));
  await page.focus('#password'); await page.keyboard.press('Enter');
  check('login_double_click_enter_http', ['AUTH-05'], (await loggedIn).status() === 200);
  loginDelayMs = 0;
  await page.waitForFunction(() => !location.pathname.startsWith('/login'));
  check('login_enter_single_request', ['AUTH-05'], result.requests.filter(r => r.method === 'POST' && r.path === '/api/v1/auth/login').length === beforeLoginCount + 1);
  ({ token, refresh } = await page.evaluate(() => ({ token: localStorage.getItem('accessToken'), refresh: localStorage.getItem('refreshToken') })));
  secrets.push(token, refresh);
  phase = 'logout_network_failure';
  networkMode = 'logout_failure';
  await page.waitForSelector('button[title="Log out"]', { timeout: 15000 });
  await page.click('button[title="Log out"]');
  await page.waitForSelector('button.bg-destructive', { visible: true });
  await page.click('button.bg-destructive');
  await page.waitForFunction(() => location.pathname === '/login');
  await page.waitForFunction(() => !localStorage.getItem('accessToken') && !localStorage.getItem('refreshToken')
    && (document.body.textContent.toLowerCase().includes('server') || document.body.textContent.toLowerCase().includes('confirm')),
    { timeout: 15000 });
  const logoutState = await page.evaluate(() => ({ tokenCleared: !localStorage.getItem('accessToken') && !localStorage.getItem('refreshToken'),
    warning: document.body.textContent.toLowerCase().includes('server') || document.body.textContent.toLowerCase().includes('confirm') }));
  check('logout_failure_clears_local_tokens_and_warns', ['AUTH-12'], logoutState.tokenCleared && logoutState.warning);
  await page.goto(origin + '/chat', { waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => location.pathname === '/login');
  check('protected_deep_link_after_logout_redirects', ['AUTH-18'], new URL(page.url()).pathname === '/login');
  await page.goBack({ waitUntil: 'domcontentloaded' });
  await page.waitForFunction(() => location.pathname === '/login');
  check('history_back_does_not_restore_protected_page', ['AUTH-18'], new URL(page.url()).pathname === '/login');
  phase = 'rate_limit_ui_fixture';
  await page.waitForSelector('#email', { visible: true });
  await fill('#email', email); await fill('#password', password);
  networkMode = 'rate_fixture';
  const limited = page.waitForResponse(r => new URL(r.url()).pathname === '/api/v1/auth/login' && r.status() === 429);
  await page.click('button[type="submit"]'); await limited;
  await page.waitForFunction(() => !document.querySelector('button[type="submit"]').disabled);
  check('login_429_fixture_shows_error_and_stops_loading', ['AUTH-19'], await page.evaluate(() =>
    document.body.textContent.toLowerCase().includes('too many') && !localStorage.getItem('accessToken')), { evidence_kind: 'BROWSER-RESPONSE-FIXTURE' });
  phase = 'next_identity_cache';
  networkMode = 'allow';
  const peerEmail = `identity-peer-${randomBytes(12).toString('hex')}@example.com`;
  const peerPassword = `Fixture!9${randomBytes(16).toString('hex')}`;
  secrets.push(peerEmail, peerPassword);
  const peer = await call('POST', '/auth/register', { email: peerEmail, password: peerPassword, full_name: 'Owned next identity' }, null);
  if (peer.status !== 201) throw new Error('Next owned identity setup failed');
  await fill('#email', peerEmail); await fill('#password', peerPassword);
  await page.click('button[type="submit"]');
  await page.waitForFunction(() => !location.pathname.startsWith('/login'));
  const peerAuth = await page.evaluate(() => ({ token: localStorage.getItem('accessToken'), refresh: localStorage.getItem('refreshToken') }));
  secrets.push(peerAuth.token, peerAuth.refresh);
  const peerMe = await call('GET', '/auth/me', null, peerAuth.token);
  const peerWorkspaces = await call('GET', '/workspaces', null, peerAuth.token);
  const bodyText = await page.$eval('body', body => body.textContent);
  check('next_identity_cannot_restore_previous_workspace_cache', ['AUTH-18'],
    peerMe.status === 200 && peerMe.body.id === peer.body.user.id && peerMe.body.id !== userId
      && peerWorkspaces.status === 200 && !JSON.stringify(peerWorkspaces.body).includes(workspaceId)
      && !bodyText.includes(`Identity UI ${label}`));
  result.cleanup.peer_session_logout = (await call('POST', '/auth/logout', { refresh_token: peerAuth.refresh }, peerAuth.token)).status === 200;
  check('no_browser_exceptions', [], result.page_errors.length === 0);
} catch (error) {
  result.error_type = error.name;
  result.error_phase = phase;
  let message = String(error.message);
  for (const secret of secrets) if (secret) message = message.replaceAll(secret, '[redacted]');
  result.error_message = message.slice(0, 600);
  check('completed_without_exception', [], false);
} finally {
  if (browser) await browser.close();
  if (workspaceId && token) result.cleanup.workspace_deleted = (await call('DELETE', '/workspaces/' + workspaceId).catch(() => ({ status: 0 }))).status === 200;
  if (token) result.cleanup.session_logout = (await call('POST', '/auth/logout', refresh ? { refresh_token: refresh } : null).catch(() => ({ status: 0 }))).status === 200;
  result.actor_id = userId;
  result.completed_at = new Date().toISOString();
  result.outcome = result.checks.length > 10 && result.checks.every(x => x.passed) && Object.values(result.cleanup).every(Boolean) ? 'pass' : 'findings';
  const serialized = JSON.stringify(result, null, 2);
  if (secrets.some(value => value && serialized.includes(value))) throw new Error('Secret evidence guard');
  await writeFile(path.join(output, 'probe.json'), serialized + '\n', 'utf8');
}
console.log(JSON.stringify({ outcome: result.outcome, checks: result.checks, cleanup: result.cleanup, output }));
process.exitCode = result.outcome === 'pass' ? 0 : 1;
