// Real Settings/component/auth/query/transport; explicit API doubles, no live model calls.
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL, fileURLToPath } from 'node:url';

const fe = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const origin = process.env.FE_TEST_ORIGIN || 'http://127.0.0.1:5174';
const out = path.join(fe, 'test-results', 'execution-diagnostics-' + new Date().toISOString().replaceAll(':', '-'));
const source = await fetch(origin + '/src/components/settings/AIExecutionDiagnostics.tsx').then(r => r.text());
const reactUrl = source.match(/from\s+"([^"]*\/react\.js[^"]*)"/)?.[1];
const queryUrl = source.match(/from\s+"([^"]*react-query[^"]*)"/)?.[1];
const routeSource = await fetch(origin + '/src/routes/Settings.tsx').then(r => r.text());
const routerUrl = routeSource.match(/from\s+"([^"]*react-router-dom[^"]*)"/)?.[1];
assert.ok(reactUrl && queryUrl && routerUrl);
const modulePath = process.env.PUPPETEER_MODULE || path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js');
const { puppeteer } = await import(pathToFileURL(modulePath).href);
const browser = await puppeteer.launch({ executablePath: process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
const receipt = { scope: 'Real Settings and admin diagnostics with explicit API doubles, not serving auth/DB or AI quality.', checks: [], errors: [], unexpected: [] };
const check = (name, passed) => { receipt.checks.push({ name, passed: Boolean(passed) }); console.log((passed ? 'PASS ' : 'FAIL ') + name); assert.ok(passed, name); };
const harness = `
import React from ${JSON.stringify(reactUrl)};
import ReactDOM from '/node_modules/.vite/deps/react-dom_client.js';
import { QueryClient, QueryClientProvider } from ${JSON.stringify(queryUrl)};
import { MemoryRouter, Routes, Route, Outlet } from ${JSON.stringify(routerUrl)};
import { AuthProvider } from '/src/lib/auth.tsx';
import { useAuthStore } from '/src/lib/authStore.ts';
import { I18nProvider, useI18n } from '/src/lib/i18n/index.tsx';
import { advanceSession } from '/src/lib/sessionScope.ts';
import Settings from '/src/routes/Settings.tsx';
import '/src/index.css';
import '/src/workspace.css';
const h = React.createElement;
const client = new QueryClient({ defaultOptions: { queries: { retry: false, refetchOnWindowFocus: false } } });
useAuthStore.setState({ user: { id: 'fixture-admin', role: 'admin', name: 'Fixture', email: 'fixture@example.invalid' }, bootstrapped: true, loading: false });
function Frame() {
 const { setLanguage } = useI18n();
 window.probe = {
  setLanguage,
  refresh() { client.invalidateQueries({ queryKey: ['execution-diagnostics'] }); },
  role(role) { advanceSession(); useAuthStore.setState({ user: { id: 'fixture-' + role, role, name: 'Fixture', email: 'fixture@example.invalid' } }); }
 };
 return h(Outlet, { context: { pushToast() {}, theme: 'dark', setTheme() {} } });
}
ReactDOM.createRoot(document.getElementById('root')).render(h(MemoryRouter, { initialEntries: ['/settings?section=ai-diagnostics'] },
 h(QueryClientProvider, { client }, h(AuthProvider, null, h(I18nProvider, null,
 h(Routes, null, h(Route, { element: h(Frame) }, h(Route, { path: '/settings', element: h(Settings) }))))))));
`;
let page;
try {
 await mkdir(out, { recursive: true });
 page = await browser.newPage();
 page.on('pageerror', error => receipt.errors.push(error.message));
 page.on('console', msg => { if (msg.type() === 'error') receipt.errors.push(msg.text()); });
 await page.setRequestInterception(true);
 page.on('request', request => {
  const url = new URL(request.url());
  if (url.pathname === '/src/main.tsx') return void request.respond({ status: 200, contentType: 'application/javascript', body: harness });
  if (url.pathname.startsWith('/api/') || (url.origin !== origin && !['data:', 'blob:'].includes(url.protocol))) {
   receipt.unexpected.push(request.url()); return void request.abort();
  }
  void request.continue();
 });
 await page.evaluateOnNewDocument(() => {
  document.addEventListener('DOMContentLoaded', () => document.documentElement.classList.add('dark'), { once: true });
  localStorage.setItem('ocr_ink_language', 'en');
  localStorage.setItem('accessToken', 'fixture-only');
  const f = window.fixture = { requests: [], mode: 'normal', acknowledgements: 0 };
  const original = window.fetch.bind(window);
  const json = (data, status = 200) => new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } });
  const span = (n, trace = 'a'.repeat(32)) => ({ span_id: String(n).padStart(32, '0'), trace_id: trace,
   parent_span_id: n === 1 ? null : '1'.padStart(32, '0'), instance_id: 'b'.repeat(32), surface: 'group',
   operation: 'completion', status: n === 2 ? 'failed' : 'succeeded', error_code: n === 2 ? 'timeout' : 'none',
   started_at: '2026-11-23T15:00:00Z', finished_at: '2026-11-23T15:00:01Z', duration_ms: n === 2 ? null : 1200 });
  f.summary = { schema_version: 'execution-store:v1', scope: 'central', since: '2026-11-23T14:00:00Z', generated_at: '2026-11-23T15:00:00Z', enabled: true,
   retention_days: 30, unclosed_spans: 0, delivery: 'bounded-best-effort', quality_score: null, billing_cost: null,
   groups: [{ surface: 'group', operation: 'completion', status: 'succeeded', error_code: 'none', count: 3, p95_ms: 1200 },
    { surface: 'group', operation: 'completion', status: 'failed', error_code: 'timeout', count: 2, p95_ms: 100000 }],
   instances: [{ instance_id: 'b'.repeat(32), last_seen_at: '2026-11-23T15:00:00Z', queued: 0, dropped: 0, write_failures: 0, stale: false }],
   alerts: [{ alert_key: '123:group:completion:error_rate', window_start: '2026-11-23T15:00:00Z', surface: 'group', operation: 'completion', kind: 'error_rate', observed: .4, threshold: .25, sample_count: 10, acknowledged_at: null }],
   retention: null, thresholds: { window_seconds: 300, minimum_samples: 10, error_rate: .25, p95_ms: 90000 } };
  window.fetch = async (input, options = {}) => {
   const url = new URL(typeof input === 'string' ? input : input.url || input, location.origin);
   if (!url.pathname.startsWith('/api/')) return original(input, options);
   options.signal?.throwIfAborted();
   f.requests.push({ path: url.pathname, query: Object.fromEntries(url.searchParams), method: options.method || 'GET', cache: options.cache });
   if (url.pathname === '/api/v1/admin/ai-execution/summary') {
    if (f.mode === 'late') await new Promise(resolve => { f.release = resolve; });
    return f.mode === 'error' ? json({ detail: 'Unavailable' }, 503) : json(f.summary);
   }
   if (url.pathname === '/api/v1/admin/ai-execution/spans') return f.mode === 'error' ? json({ detail: 'Unavailable' }, 503) : json(url.searchParams.get('offset') === '0' ? { items: [span(1), span(2)], next_offset: 2 } : { items: [span(3, 'c'.repeat(32))], next_offset: null });
   if (url.pathname === '/api/v1/admin/ai-execution/traces/' + 'a'.repeat(32)) return json({ items: [span(1), span(2)], next_offset: null });
   if (url.pathname.endsWith('/ack')) { f.acknowledgements++; f.summary.alerts[0].acknowledged_at = '2026-11-23T15:01:00Z'; return json({ alert_key: f.summary.alerts[0].alert_key, acknowledged_at: f.summary.alerts[0].acknowledged_at }); }
   if (url.pathname === '/api/v1/auth/me') return json({ id: 'fixture-user', email: 'fixture@example.invalid', full_name: 'Fixture', role_global: 'USER' });
   if (url.pathname === '/api/v1/workspaces') return json([]);
   if (url.pathname.includes('/account/activity')) return json({ items: [] });
   if (url.pathname === '/api/health' || url.pathname === '/api/v1/health') return json({ status: 'healthy' });
   throw new Error('Unexpected API ' + url.pathname);
  };
 });
 await page.setViewport({ width: 1440, height: 900 });
 await page.goto(origin, { waitUntil: 'networkidle0' });
 await page.waitForSelector('[data-execution-count="succeeded"]');
 check('aggregate counts render distinct outcomes', await page.$eval('[data-execution-count="succeeded"]', node => node.textContent === '3'));
 check('unknown latency remains unknown', (await page.$eval('[data-execution-diagnostics]', node => node.textContent)).includes('--'));
 check('admin navigation available', Boolean(await page.$('[data-settings-section="ai-diagnostics"]')));
 check('no-store transport', await page.evaluate(() => window.fixture.requests.filter(row => row.path.includes('/ai-execution/')).every(row => row.cache === 'no-store')));
 const traceButton = await page.$('.execution-trace-button'); await traceButton.click();
 await page.waitForSelector('[data-execution-trace] li');
 check('trace parent/child details available', await page.$$eval('[data-execution-trace] li', rows => rows.length === 2 && rows[1].textContent.includes('0000000000')));
 await page.click('.execution-alert button');
 await page.waitForFunction(() => window.fixture.acknowledgements === 1 && document.querySelector('.execution-alert button')?.disabled);
 check('alert acknowledged once', await page.evaluate(() => window.fixture.acknowledgements === 1));
 await page.$$eval('.execution-section button', buttons => buttons.find(button => button.textContent.includes('Load more'))?.click());
 await page.waitForFunction(() => document.querySelectorAll('.execution-trace-button').length === 3);
 check('pagination retains prior spans', await page.$$eval('.execution-trace-button', rows => rows.length === 3));
 await page.screenshot({ path: path.join(out, 'desktop.png'), fullPage: true });
 await page.evaluate(() => window.probe.setLanguage('vi'));
 await page.waitForFunction(() => document.querySelector('.execution-toolbar h2')?.textContent === 'Giám sát AI');
 check('Vietnamese labels present', (await page.$eval('[data-execution-diagnostics]', node => node.textContent)).includes('Cảnh báo'));
 for (const width of [390, 320]) {
  await page.setViewport({ width, height: 844 });
  await page.screenshot({ path: path.join(out, 'mobile-' + width + '.png'), fullPage: true });
  check('no document overflow ' + width, await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth));
 }
 await page.evaluate(() => { window.fixture.mode = 'error'; window.probe.refresh(); });
 await page.waitForSelector('[data-execution-diagnostics] [role="alert"]');
 check('failed refresh hides cached private rows', await page.$$eval('.execution-trace-button', rows => rows.length === 0));
 await page.evaluate(() => { window.fixture.mode = 'normal'; window.probe.refresh(); });
 await page.waitForSelector('.execution-trace-button');
 await page.evaluate(() => { window.fixture.mode = 'late'; window.probe.refresh(); });
 await page.waitForFunction(() => Boolean(window.fixture.release));
 await page.evaluate(() => { window.probe.role('user'); window.fixture.release(); });
 await page.waitForFunction(() => !document.querySelector('[data-execution-diagnostics]'));
 check('non-admin loses diagnostics and nav on session change', !await page.$('[data-settings-section="ai-diagnostics"]'));
 check('no unhandled browser errors', receipt.errors.length === 0);
 check('no unexpected network', receipt.unexpected.length === 0);
 receipt.passed = receipt.checks.every(row => row.passed);
} catch (error) {
 receipt.failure = error.message;
 if (page) await page.screenshot({ path: path.join(out, 'failure.png'), fullPage: true }).catch(() => {});
 throw error;
} finally {
 await writeFile(path.join(out, 'result.json'), JSON.stringify(receipt, null, 2));
 await browser.close();
 console.log(out);
}
