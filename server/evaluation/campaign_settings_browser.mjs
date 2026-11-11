import './legacy_frontend_guard.mjs';
// Settings acceptance: real owned accounts/API reads plus labelled network/race faults.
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
const cors = { 'Access-Control-Allow-Origin': origin, 'Access-Control-Allow-Credentials': 'true' };
const result = { scope: 'Settings profile/activity/preferences/routes/liveness on two new disposable accounts. Explicit HTTP fault and delayed-response doubles; not real email, OAuth, AI readiness or all-page user-cache isolation.', checks: [], errors: [], blocked_writes: [] };
const secrets = [];
const files = ['frontend/src/routes/Settings.tsx', 'frontend/src/lib/authStore.ts', 'frontend/src/lib/api.ts',
  'frontend/src/App.tsx', 'frontend/src/lib/i18n/translations/en.ts', 'frontend/src/lib/i18n/translations/vi.ts'];
async function fingerprint() {
  const hash = createHash('sha256');
  for (const file of files) { hash.update(file); hash.update(await readFile(file)); }
  return hash.digest('hex');
}
const check = (name, passed, cases) => {
  result.checks.push({ name, passed: Boolean(passed), cases });
  console.log(name, passed ? 'PASS' : 'FAIL');
};
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
async function request(actor, method, route, body) {
  result.last_fixture_request = { method, path: route.split('?')[0] };
  const response = await fetch(api + route, { method, signal: AbortSignal.timeout(20000),
    headers: { ...(actor ? { Authorization: `Bearer ${actor.token}` } : {}), ...(body ? { 'Content-Type': 'application/json' } : {}) },
    ...(body ? { body: JSON.stringify(body) } : {}) });
  if (!response.ok) throw new Error(`Fixture API ${route.split('?')[0]} HTTP ${response.status}`);
  return response.json();
}
async function account(name) {
  const actor = { email: `settings-${Date.now()}-${randomBytes(4).toString('hex')}@example.com`, password: `Fixture!9${randomBytes(16).toString('hex')}` };
  secrets.push(actor.password);
  const registered = await request(null, 'POST', '/auth/register', { email: actor.email, password: actor.password, full_name: `Settings acceptance ${name}` });
  actor.id = registered.user.id;
  const login = await request(null, 'POST', '/auth/login', { email: actor.email, password: actor.password });
  actor.token = login.access_token; actor.refresh = login.refresh_token;
  secrets.push(actor.token, actor.refresh);
  const workspace = await request(actor, 'POST', '/workspaces', { name: `Settings ${name} ${label}` });
  actor.workspaceId = workspace.id;
  return actor;
}
let browser, page;
let healthMode = 'real', activityMode = 'real', delayedMe = false, heldMe, heldHealth;
result.source_before = await fingerprint();
try {
  const a = await account('A'), b = await account('B');
  const seed = `import asyncio,json\nfrom uuid import UUID\nfrom datetime import datetime,timezone,timedelta\nfrom app.db.models import User,Workspace,WorkspaceUser\nfrom app.db.session import AsyncSessionLocal,async_engine\nasync def main():\n async with AsyncSessionLocal() as db:\n  now=datetime.now(timezone.utc)\n  for uid,wid in ${JSON.stringify([[a.id, a.workspaceId], [b.id, b.workspaceId]])}:\n   u=await db.get(User,UUID(uid)); w=await db.get(Workspace,UUID(wid)); m=await db.get(WorkspaceUser,(UUID(wid),UUID(uid)))\n   u.created_at=now-timedelta(days=30); u.last_login_at=now-timedelta(hours=1); w.created_at=now-timedelta(days=20); m.joined_at=now-timedelta(days=2)\n  await db.commit()\n await async_engine.dispose()\nasyncio.run(main())`;
  execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', `import base64;exec(base64.b64decode('${Buffer.from(seed).toString('base64')}'))`], { timeout: 30000, stdio: ['ignore', 'pipe', 'pipe'] });
  for (const actor of [a, b]) {
    actor.rawUser = await request(actor, 'GET', '/auth/me');
    actor.user = { id: actor.id, name: actor.rawUser.full_name, email: actor.email, role: actor.rawUser.role_global,
      createdAt: actor.rawUser.created_at, lastLogin: actor.rawUser.last_login_at, googleId: actor.rawUser.google_id };
  }
  result.fixture = { user_ids: [a.id, b.id], workspace_ids: [a.workspaceId, b.workspaceId], dates_explicitly_seeded: true };
  const events = await request(a, 'GET', '/auth/recent-activity?limit=20');
  const workspaces = await request(a, 'GET', '/workspaces');
  const joined = events.items.find(item => item.id === `workspace:${a.workspaceId}`);
  const workspace = workspaces.workspaces.find(item => item.id === a.workspaceId);
  const members = await request(a, 'GET', `/workspaces/${a.workspaceId}/members`);
  const member = members.find(item => item.user_id === a.id);
  check('api_activity_uses_membership_not_workspace_creation', joined?.occurred_at === member?.joined_at && joined?.occurred_at !== workspace?.created_at, ['OPSUI-10']);
  check('api_activity_uses_actual_last_login', events.items.find(item => item.type === 'last_login')?.occurred_at === a.rawUser.last_login_at, ['OPSUI-10']);
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  page = await browser.newPage();
  page.on('pageerror', error => result.errors.push(error.name));
  page.on('requestfailed', req => {
    const url = new URL(req.url());
    if (url.pathname.startsWith('/src/')) (result.module_failures ||= []).push({ path: url.pathname, error: req.failure()?.errorText });
  });
  await page.setViewport({ width: 1440, height: 900 });
  await page.evaluateOnNewDocument(actor => {
    performance.setResourceTimingBufferSize(5000);
    if (!localStorage.getItem('ocr-ink-auth')) {
      localStorage.setItem('accessToken', actor.token);
      localStorage.setItem('refreshToken', actor.refresh);
      localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: actor.user, accessToken: actor.token, refreshToken: actor.refresh }));
      localStorage.setItem('currentWorkspaceId', actor.workspaceId);
      localStorage.setItem('ocr_ink_language', 'en');
      localStorage.setItem('theme', 'light');
    }
  }, a);
  await page.setRequestInterception(true);
  page.on('request', req => {
    const url = new URL(req.url());
    const local = ['http://127.0.0.1:5173', 'http://localhost:5173', 'http://localhost:8000', 'http://127.0.0.1:8000'].includes(url.origin);
    if (local && !['GET', 'HEAD', 'OPTIONS'].includes(req.method())) {
      result.blocked_writes.push({ method: req.method(), path: url.pathname });
      void req.abort('blockedbyclient');
    } else if (url.pathname === '/api/v1/auth/me' && delayedMe) {
      delayedMe = false; heldMe = req;
    } else if (url.pathname === '/api/health' && healthMode === 'hang') heldHealth = req;
    else if (url.pathname === '/api/health' && healthMode === 'offline') void req.abort('failed');
    else if (url.pathname === '/api/health' && healthMode === 'liveness') void req.respond({ status: 200, headers: cors, contentType: 'application/json',
      body: JSON.stringify({ ok: true, version: 'liveness-fixture', aiProviders: { ready: false }, cloudCode: { ready: false } }) });
    else if (url.pathname === '/api/v1/auth/recent-activity' && activityMode === 'fail') void req.respond({ status: 503, headers: cors,
      contentType: 'application/json', body: JSON.stringify({ detail: 'Labelled profile panel outage' }) });
    else if (local || ['blob:', 'data:'].includes(url.protocol)) void req.continue();
    else void req.abort('blockedbyclient');
  });
  const ready = () => page.waitForFunction(() => document.querySelector('#settings-profile') && !document.querySelector('main header button[aria-label]')?.disabled);
  const sectionButton = (id, text) => page.evaluate(({ id, text }) => {
    const button = [...document.querySelectorAll(`[aria-labelledby="${id}"] button`)].find(el => el.textContent.trim() === text);
    if (!button) throw new Error('Expected settings command unavailable');
    button.click();
  }, { id, text });
  await page.goto(origin + '/settings', { waitUntil: 'networkidle2', timeout: 60000 });
  await ready();
  check('profile_real_user_and_creation_date', await page.evaluate(actor => {
    const section = document.querySelector('[aria-labelledby="settings-profile"]');
    return section.textContent.includes(actor.user.name) && [...section.querySelectorAll('dd')].some(el => el.textContent === new Date(actor.rawUser.created_at).toLocaleDateString('en-US'));
  }, a), ['OPSUI-10']);
  await page.click('[role="tab"][aria-controls$="-content-activity"]');
  await page.waitForSelector('time');
  check('activity_dom_uses_exact_event_timestamps', await page.evaluate(items => {
    const values = [...document.querySelectorAll('main time')].map(el => el.dateTime);
    return items.every(item => values.includes(item.occurred_at));
  }, events.items), ['OPSUI-10']);
  await page.click('[role="tab"][aria-controls$="-content-profile"]');
  for (const [locale, theme, width, height] of [['en', 'dark', 1440, 900], ['vi', 'light', 390, 844]]) {
    await page.setViewport({ width, height });
    await sectionButton('settings-appearance', locale === 'en' ? 'English' : 'Tiếng Việt');
    await sectionButton('settings-appearance', locale === 'en' ? (theme === 'dark' ? 'Dark' : 'Light') : (theme === 'dark' ? 'Tối' : 'Sáng'));
    await page.reload({ waitUntil: 'networkidle2' }); await ready();
    check(`${locale}_${theme}_persists_after_reload`, await page.evaluate(({ locale, theme }) =>
      localStorage.getItem('ocr_ink_language') === locale && localStorage.getItem('theme') === theme
      && document.documentElement.classList.contains('dark') === (theme === 'dark'), { locale, theme }), ['OPSUI-12']);
    check(`${locale}_settings_fits_viewport`, await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), ['OPSUI-12']);
    await page.screenshot({ path: path.join(output, `${locale}_${theme}.png`) });
  }
  for (const route of ['/account', '/help']) {
    await page.goto(origin + route, { waitUntil: 'networkidle2' }); await ready();
    check(`${route.slice(1)}_redirects_to_settings`, new URL(page.url()).pathname === '/settings', ['OPSUI-12']);
  }
  for (const route of ['/ai-config', '/knowledge', '/memory']) {
    await page.click(`[aria-labelledby="settings-tools"] a[href="${route}"]`);
    await page.waitForFunction(route => location.pathname === route, {}, route);
    check(`management_link_${route.slice(1)}_navigates`, true, ['OPSUI-12']);
    await page.goBack({ waitUntil: 'networkidle2' }); await ready();
  }
  await sectionButton('settings-appearance', 'English');
  await page.waitForFunction(() => document.documentElement.lang === 'en');
  const refreshProfile = () => page.click('main header button[aria-label]');
  await page.type('input[autocomplete="current-password"]', 'Labelled unsaved local draft');
  activityMode = 'fail'; await refreshProfile(); await ready();
  check('partial_profile_failure_visible_and_valid_panel_retained', await page.evaluate(name => Boolean(document.querySelector('main [role="alert"]'))
    && document.querySelector('[aria-labelledby="settings-profile"]').textContent.includes(name), a.user.name), ['OPSUI-11']);
  check('refresh_does_not_overwrite_password_draft', await page.$eval('input[autocomplete="current-password"]', el => el.value === 'Labelled unsaved local draft'), ['OPSUI-11']);
  activityMode = 'real'; await refreshProfile(); await ready();
  check('profile_retry_recovers_without_app_reload', await page.evaluate(() => !document.querySelector('main [role="alert"]')), ['OPSUI-11']);
  const refreshHealth = () => page.click('[aria-labelledby="settings-system"] button');
  const healthSettled = () => page.waitForFunction(() => !document.querySelector('[aria-labelledby="settings-system"] button').disabled);
  healthMode = 'liveness'; await refreshHealth(); await healthSettled();
  result.liveness_panel = await page.$eval('[aria-labelledby="settings-system"]', el => el.textContent);
  check('health_is_only_api_connection_not_ai_readiness', await page.$eval('[aria-labelledby="settings-system"]', el =>
    el.textContent.includes('API connection') && el.textContent.includes('Connected') && !/AI.*ready|provider.*ready/i.test(el.textContent)), ['OPSUI-13']);
  healthMode = 'offline'; await refreshHealth(); await healthSettled();
  check('health_offline_has_retryable_failure', await page.$eval('[aria-labelledby="settings-system"]', el => el.textContent.includes('Disconnected')), ['OPSUI-13']);
  healthMode = 'hang'; await refreshHealth(); await sleep(11500);
  check('hung_health_exits_spinner_within_eleven_seconds', await page.$eval('[aria-labelledby="settings-system"] button', el => !el.disabled), ['OPSUI-13']);
  if (heldHealth && !heldHealth.isInterceptResolutionHandled()) await heldHealth.abort('failed').catch(() => {});
  healthMode = 'real'; await healthSettled(); await refreshHealth(); await healthSettled();
  check('health_retry_recovers_real_connection', await page.$eval('[aria-labelledby="settings-system"]', el => el.textContent.includes('Connected')), ['OPSUI-13']);
  const moduleLoader = async () => page.evaluate(async () => {
    const loaded = part => performance.getEntriesByType('resource').filter(e => new URL(e.name).pathname === part).at(-1)?.name || new URL(part, location.origin).href;
    const storeUrl = loaded('/src/lib/authStore.ts');
    const apiUrl = loaded('/src/lib/api.ts');
    const { useAuthStore } = await import(storeUrl);
    const { apiClient } = await import(apiUrl);
    window.__settingsProbe = { useAuthStore, apiClient };
    return { store: new URL(storeUrl).pathname + new URL(storeUrl).search, api: new URL(apiUrl).pathname + new URL(apiUrl).search };
  });
  result.module_urls = await moduleLoader();
  for (const staleError of [false, true]) {
    heldMe = null; delayedMe = true;
    await page.evaluate(() => { window.__settingsPendingReload = window.__settingsProbe.useAuthStore.getState().reloadUser(); });
    for (let i = 0; i < 50 && !heldMe; i++) await sleep(100);
    if (!heldMe) throw new Error('Out-of-order profile request was not observed');
    await page.evaluate(() => window.__settingsProbe.useAuthStore.getState().reloadUser());
    await heldMe.respond({ status: staleError ? 503 : 200, headers: cors, contentType: 'application/json',
      body: JSON.stringify(staleError ? { detail: 'Labelled obsolete profile failure' } : { ...a.rawUser, full_name: 'Labelled obsolete profile name' }) });
    check(staleError ? 'obsolete_same_user_error_is_discarded' : 'older_same_user_response_cannot_overwrite_newer_profile', await page.evaluate(async actor => {
      try { await window.__settingsPendingReload; } catch { return false; }
      const state = window.__settingsProbe.useAuthStore.getState();
      const saved = JSON.parse(localStorage.getItem('ocr-ink-auth') || '{}');
      return state.user?.id === actor.id && state.user?.name === actor.user.name && saved.user?.name === actor.user.name;
    }, a), ['OPSUI-11']);
  }
  heldMe = null; delayedMe = true;
  await page.evaluate(() => { window.__settingsPendingReload = window.__settingsProbe.useAuthStore.getState().reloadUser(); });
  for (let i = 0; i < 50 && !heldMe; i++) await sleep(100);
  if (!heldMe) throw new Error('Delayed profile request was not observed');
  await page.evaluate(actor => {
    const { apiClient, useAuthStore } = window.__settingsProbe;
    apiClient.setTokens({ accessToken: actor.token, refreshToken: actor.refresh });
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: actor.user, accessToken: actor.token, refreshToken: actor.refresh }));
    useAuthStore.setState({ user: actor.user, accessToken: actor.token, refreshToken: actor.refresh });
  }, b);
  await heldMe.respond({ status: 200, headers: cors, contentType: 'application/json', body: JSON.stringify(a.rawUser) });
  const stale = await page.evaluate(async uid => {
    await window.__settingsPendingReload;
    return { kept: window.__settingsProbe.useAuthStore.getState().user?.id === uid,
      stored: JSON.parse(localStorage.getItem('ocr-ink-auth') || '{}').user?.id };
  }, b.id);
  check('late_profile_a_cannot_replace_user_b', stale.kept && stale.stored !== a.id, ['OPSUI-11']);
  await ready(); await sleep(500);
  result.switch_view = await page.evaluate(actor => {
    const profile = document.querySelector('[aria-labelledby="settings-profile"]');
    return { profile_matches: profile.textContent.includes(actor.user.name), password_cleared: document.querySelector('input[autocomplete="current-password"]').value === '' };
  }, b);
  check('settings_switches_to_new_user_without_old_profile_or_password', result.switch_view.profile_matches && result.switch_view.password_cleared, ['OPSUI-11']);
  await page.screenshot({ path: path.join(output, 'user_switch.png') });
  // Restore the fixture session before the independent logout race.
  await page.evaluate(actor => {
    const { apiClient, useAuthStore } = window.__settingsProbe;
    apiClient.setTokens({ accessToken: actor.token, refreshToken: actor.refresh });
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: actor.user, accessToken: actor.token, refreshToken: actor.refresh }));
    useAuthStore.setState({ user: actor.user, accessToken: actor.token, refreshToken: actor.refresh });
  }, b);
  await ready(); await sleep(300); heldMe = null; delayedMe = true;
  await page.evaluate(() => { window.__settingsPendingReload = window.__settingsProbe.useAuthStore.getState().reloadUser(); });
  for (let i = 0; i < 50 && !heldMe; i++) await sleep(100);
  if (!heldMe) throw new Error('Delayed logout profile request not observed');
  await page.evaluate(() => window.__settingsProbe.useAuthStore.getState().clearLocalSession());
  await heldMe.respond({ status: 200, headers: cors, contentType: 'application/json', body: JSON.stringify(b.rawUser) });
  check('late_profile_after_local_logout_stays_cleared', await page.evaluate(async () => {
    await window.__settingsPendingReload;
    const state = window.__settingsProbe.useAuthStore.getState();
    return state.user === null && !state.accessToken && !localStorage.getItem('ocr-ink-auth');
  }), ['OPSUI-11']);
} catch (error) {
  result.error_type = error.name;
  result.error_code = error.cause?.code;
  let message = String(error.message);
  for (const secret of secrets) message = message.replaceAll(secret, '[redacted]');
  result.error_message = message.slice(0, 400);
  if (page) await page.screenshot({ path: path.join(output, 'failure.png') }).catch(() => {});
} finally {
  if (browser) await browser.close();
  result.source_after = await fingerprint();
  result.passed = !result.error_type && !result.errors.length && !result.blocked_writes.length
    && result.source_before === result.source_after && result.checks.length > 0 && result.checks.every(row => row.passed);
  const serialized = JSON.stringify(result, null, 2);
  if (secrets.some(secret => secret && serialized.includes(secret))) throw new Error('Secret output guard');
  await writeFile(path.join(output, 'probe.json'), serialized + '\n');
}
console.log(JSON.stringify({ passed: result.passed, checks: result.checks.length, error_type: result.error_type }));
process.exitCode = result.passed ? 0 : 1;
