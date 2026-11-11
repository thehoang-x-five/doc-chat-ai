import './legacy_frontend_guard.mjs';
// Labelled read-failure and expired-session controls; never invoke AI tools.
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
const secrets = [], files = ['lib/api.ts', 'lib/authStore.ts', 'routes/Dashboard.tsx', 'routes/Analytics.tsx', 'routes/KnowledgeBase.tsx', 'routes/Settings.tsx'];
const result = { scope: 'Real browser/API on a newly registered disposable account. Read HTTP 503 and correctly signed expired JWT are explicitly labelled controls. No real session lifetime wait, Google consent, email, generation, load or full-site acceptance claim.', checks: [], requests: [], errors: [], blocked_writes: [], views: [], error_type: null };
const check = (name, passed, cases, facts = {}) => {
  result.checks.push({ name, passed: Boolean(passed), case_ids: cases, ...facts });
  console.log(name, passed ? 'PASS' : 'FAIL');
};
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));
const safe = text => secrets.reduce((value, secret) => secret ? value.replaceAll(secret, '[redacted]') : value, String(text));
async function fingerprint() {
  const digest = createHash('sha256');
  for (const file of files) { digest.update(file); digest.update(await readFile('frontend/src/' + file)); }
  return digest.digest('hex');
}
async function request(token, method, route, body) {
  const response = await fetch(api + route, { method, signal: AbortSignal.timeout(20000),
    headers: { ...(token ? { Authorization: 'Bearer ' + token } : {}), ...(body ? { 'Content-Type': 'application/json' } : {}) },
    ...(body ? { body: JSON.stringify(body) } : {}) });
  const data = response.status === 204 ? null : await response.json();
  return { status: response.status, data };
}
result.source_before = await fingerprint();
let browser, page, fault = false, phase = 'setup', pair, latestTokens;
try {
  const email = 'resilience-' + randomBytes(12).toString('hex') + '@example.com';
  const password = 'Acceptance!9' + randomBytes(16).toString('hex');
  secrets.push(email, password);
  if ((await request(null, 'POST', '/auth/register', { email, password, full_name: 'Disposable resilience review' })).status !== 201) throw new Error('Disposable registration unavailable');
  const login = await request(null, 'POST', '/auth/login', { email, password });
  if (login.status !== 200) throw new Error('Disposable login unavailable');
  pair = login.data;
  secrets.push(pair.access_token, pair.refresh_token);
  const created = await request(pair.access_token, 'POST', '/workspaces', { name: 'Labelled resilience ' + label });
  if (created.status !== 201) throw new Error('Owned workspace unavailable');
  const wid = created.data.id, uid = pair.user.id, cids = [];
  for (let i = 0; i < 3; i++) {
    const created = await request(pair.access_token, 'POST', `/chat/workspaces/${wid}/conversations`, { title: 'Labelled resilience fixture ' + i });
    if (created.status !== 201) throw new Error('Owned conversation unavailable');
    cids.push(created.data.id);
  }
  result.fixture = { workspace_id: wid, user_id: uid, conversation_ids: cids, empty_not_generated: true };
  const python = "import json,sys; from datetime import datetime,timedelta,timezone; from jose import jwt; from app.core.config import settings; claims=jwt.decode(json.load(sys.stdin)['token'],settings.jwt_secret_key,algorithms=[settings.jwt_algorithm]); claims['exp']=datetime.now(timezone.utc)-timedelta(minutes=1); print(jwt.encode(claims,settings.jwt_secret_key,algorithm=settings.jwt_algorithm))";
  const expired = execFileSync('docker', ['exec', '-i', 'thedocai-backend', 'python', '-c', python], {
    input: JSON.stringify({ token: pair.access_token }), encoding: 'utf8', stdio: ['pipe', 'pipe', 'pipe'], timeout: 30000 }).trim();
  secrets.push(expired);
  const modulePath = path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js');
  const { puppeteer } = await import(pathToFileURL(modulePath).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  page = await browser.newPage();
  await page.setViewport({ width: 1440, height: 900 });
  page.on('pageerror', error => result.errors.push({ phase, type: error.name }));
  await page.setRequestInterception(true);
  page.on('request', req => {
    const url = new URL(req.url());
    const local = [origin, 'http://localhost:8000', 'http://127.0.0.1:8000'].includes(url.origin);
    const authWrite = req.method() === 'POST' && ['/api/v1/auth/refresh', '/api/v1/auth/logout'].includes(url.pathname);
    if (local && !['GET', 'HEAD', 'OPTIONS'].includes(req.method()) && !authWrite) {
      result.blocked_writes.push({ phase, method: req.method(), path: url.pathname }); void req.abort('blockedbyclient');
    } else if (fault && req.method() === 'GET' && url.pathname.startsWith('/api/v1/')
      && !['/api/v1/workspaces', '/api/v1/auth/me', '/api/v1/notifications/inbox', '/api/v1/health'].includes(url.pathname)) {
      result.requests.push({ phase, method: req.method(), path: url.pathname, status: 503, labelled: true });
      void req.respond({ status: 503, contentType: 'application/json', headers: { 'Access-Control-Allow-Origin': origin },
        body: JSON.stringify({ error: { code: 'LABELLED_ACCEPTANCE_503', message: 'Labelled acceptance read failure' } }) });
    } else if (local || ['data:', 'blob:'].includes(url.protocol)) void req.continue();
    else void req.abort('blockedbyclient');
  });
  page.on('response', response => {
    const url = new URL(response.url());
    if (url.pathname.startsWith('/api/v1/')) result.requests.push({ phase, method: response.request().method(), path: url.pathname, status: response.status() });
  });
  await page.goto(origin + '/login', { waitUntil: 'networkidle2' });
  await page.evaluate(({ pair, wid }) => {
    localStorage.setItem('accessToken', pair.access_token);
    localStorage.setItem('refreshToken', pair.refresh_token);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: { id: pair.user.id, name: 'Disposable resilience review', role: 'user' }, accessToken: pair.access_token, refreshToken: pair.refresh_token, accessTokenExpiresAt: null }));
    localStorage.setItem('currentWorkspaceId', wid); localStorage.setItem('ocr_ink_language', 'en'); localStorage.setItem('theme', 'light');
  }, { pair, wid });
  for (const [route, name, cases] of [['/', 'dashboard', ['OPSUI-01', 'FE-02']], ['/analytics', 'analytics', ['OPSUI-02', 'FE-02']], ['/knowledge', 'knowledge', ['FE-02']]]) {
    phase = name + '_ready'; fault = false;
    await page.goto(origin + route, { waitUntil: 'networkidle2', timeout: 60000 });
    await sleep(500);
    check(name + '_ready_has_main', await page.$('main') !== null && !page.url().includes('/login'), cases);
    await page.screenshot({ path: path.join(output, name + '_ready.png') });
    phase = name + '_labelled_read_failure'; fault = true;
    await page.reload({ waitUntil: 'networkidle2', timeout: 60000 });
    await sleep(1500);
    const view = await page.evaluate(() => {
      const root = document.querySelector('main') || document.body;
      const text = root.innerText;
      const visible = el => { const rect = el.getBoundingClientRect(); return rect.width > 0 && rect.height > 0; };
      return { warning: /temporarily unavailable|could not .*load|failed to load|couldn't .*load|some data is unavailable|unable to load|labelled acceptance read failure/i.test(text),
        alert_count: [...root.querySelectorAll('[role="alert"],svg.lucide-alert-circle,svg.lucide-alert-triangle')].filter(visible).length,
        spinner_count: [...root.querySelectorAll('.animate-spin')].filter(visible).length, text };
    });
    view.text = safe(view.text).slice(0, 15000);
    result.views.push({ name, ...view });
    const witnessed = result.requests.some(row => row.phase === phase && row.labelled);
    check(name + '_503_witnessed', witnessed, cases);
    check(name + '_read_failure_is_not_silent_empty_success', witnessed && (view.warning || view.alert_count > 0), cases);
    check(name + '_read_failure_does_not_claim_empty_or_zero_assessment',
      !/No activity in this workspace yet|No study materials yet|No learning history|More review needed|0\/100/.test(view.text), cases);
    await page.screenshot({ path: path.join(output, name + '_labelled_503.png') });
    fault = false;
    phase = name + '_recovery';
    await page.reload({ waitUntil: 'networkidle2', timeout: 60000 });
    check(name + '_recovers_after_real_read', !page.url().includes('/login') && await page.$('main') !== null, cases);
  }
  await page.setViewport({ width: 390, height: 844 });
  await page.evaluate(() => { localStorage.setItem('ocr_ink_language', 'vi'); localStorage.setItem('theme', 'dark'); });
  for (const [route, name] of [['/', 'dashboard'], ['/analytics', 'analytics'], ['/knowledge', 'knowledge']]) {
    phase = name + '_mobile_vi_dark_failure'; fault = true;
    await page.goto(origin + route, { waitUntil: 'networkidle2', timeout: 60000 });
    await sleep(1500);
    const state = await page.evaluate(() => {
      const root = document.querySelector('main') || document.body;
      const alerts = [...root.querySelectorAll('[role="alert"]')].filter(el => el.getBoundingClientRect().height > 0);
      return { alerts: alerts.length, fits: alerts.every(el => {
        const r = el.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1;
      }), translated: alerts.some(el => /không thể|chưa|khả dụng|dữ liệu/i.test(el.textContent)) };
    });
    check(name + '_mobile_error_visible_translated_and_fits', state.alerts > 0 && state.fits && state.translated, ['FE-02', 'FE-09', 'FE-11'], state);
    await page.screenshot({ path: path.join(output, name + '_mobile_vi_dark_503.png') });
    fault = false; phase = name + '_mobile_recovery';
    await page.reload({ waitUntil: 'networkidle2', timeout: 60000 });
    check(name + '_mobile_recovers', !page.url().includes('/login') && await page.$('main') !== null, ['FE-02']);
  }
  await page.setViewport({ width: 1440, height: 900 });
  phase = 'session_ready'; fault = false;
  await page.goto(origin + '/settings', { waitUntil: 'networkidle2', timeout: 60000 });
  phase = 'expired_access_concurrent_reads';
  const refreshed = await page.evaluate(async ({ expired }) => {
    const { apiClient } = await import('/src/lib/api.ts');
    const original = localStorage.getItem('refreshToken');
    apiClient.setTokens({ accessToken: expired, refreshToken: original, tokenType: 'bearer', expiresIn: -1 });
    const results = await Promise.allSettled(Array.from({ length: 8 }, () => apiClient.getMe()));
    return { statuses: results.map(row => row.status), ids: results.filter(row => row.status === 'fulfilled').map(row => row.value.id),
      rotated: localStorage.getItem('refreshToken') !== original, changed_access: localStorage.getItem('accessToken') !== expired };
  }, { expired });
  const refreshRequests = result.requests.filter(row => row.phase === phase && row.method === 'POST' && row.path === '/api/v1/auth/refresh');
  check('eight_expired_reads_recover_correct_principal', refreshed.statuses.every(value => value === 'fulfilled') && refreshed.ids.every(id => id === uid), ['AUTH-07'], refreshed);
  check('one_refresh_for_concurrent_expired_reads', refreshRequests.length === 1 && refreshRequests[0].status === 200, ['AUTH-07'], { refresh_requests: refreshRequests.length });
  check('refresh_rotates_both_stored_tokens', refreshed.rotated && refreshed.changed_access, ['AUTH-07']);
  await page.reload({ waitUntil: 'networkidle2', timeout: 60000 });
  check('refreshed_session_survives_reload', !page.url().includes('/login') && await page.$('main') !== null, ['AUTH-07']);
  latestTokens = await page.evaluate(() => ({ access: localStorage.getItem('accessToken'), refresh: localStorage.getItem('refreshToken') }));
  secrets.push(latestTokens.access, latestTokens.refresh);
  phase = 'expired_access_invalid_refresh';
  const failedRefresh = await page.evaluate(async ({ expired }) => {
    const { apiClient } = await import('/src/lib/api.ts');
    apiClient.setTokens({ accessToken: expired, refreshToken: 'labelled-invalid-refresh-not-a-credential', tokenType: 'bearer', expiresIn: -1 });
    await Promise.allSettled(Array.from({ length: 4 }, () => apiClient.getMe()));
    await new Promise(resolve => setTimeout(resolve, 1500));
    return { token_cleared: !localStorage.getItem('accessToken') && !localStorage.getItem('refreshToken'),
      auth_cleared: !localStorage.getItem('ocr-ink-auth'), pathname: location.pathname };
  }, { expired });
  const failedRequests = result.requests.filter(row => row.phase === phase && row.method === 'POST' && row.path === '/api/v1/auth/refresh');
  check('invalid_refresh_clears_session_and_redirects', failedRefresh.token_cleared && failedRefresh.auth_cleared && failedRefresh.pathname === '/login', ['AUTH-07'], failedRefresh);
  check('invalid_refresh_does_not_loop', failedRequests.length === 1 && failedRequests[0].status === 401, ['AUTH-07'], { refresh_requests: failedRequests.length });
  await page.screenshot({ path: path.join(output, 'invalid_refresh_login.png') });
} catch (error) {
  result.error_type = error.name;
  result.error_message = safe(error.message).slice(0, 300);
  if (page) await page.screenshot({ path: path.join(output, 'failure.png') }).catch(() => {});
} finally {
  if (browser) await browser.close();
  if (latestTokens?.access) await request(latestTokens.access, 'POST', '/auth/logout', { refresh_token: latestTokens.refresh }).catch(() => {});
  result.source_after = await fingerprint();
  result.passed = !result.error_type && !result.errors.length && !result.blocked_writes.length && result.source_before === result.source_after && result.checks.every(row => row.passed);
  const serialized = JSON.stringify(result, null, 2);
  if (secrets.some(secret => secret && serialized.includes(secret))) throw new Error('Secret output guard');
  await writeFile(path.join(output, 'probe.json'), serialized + '\n');
  console.log(JSON.stringify({ checks: result.checks.length, failures: result.checks.filter(row => !row.passed).length, error_type: result.error_type }));
}
process.exitCode = result.passed ? 0 : 1;
