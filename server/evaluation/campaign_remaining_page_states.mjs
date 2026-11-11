import './legacy_frontend_guard.mjs';
// Remaining route read-error/recovery checks, using owned labelled API fixtures.
import { createHash, randomBytes } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
const routeOption = process.argv.find(value => value.startsWith('--routes='));
const routes = routeOption ? routeOption.slice('--routes='.length).split(',') : ['memory', 'ai-config', 'transformations', 'settings'];
if (!routes.length || routes.some(route => !['memory', 'ai-config', 'transformations', 'settings', 'dashboard', 'knowledge', 'analytics'].includes(route))) throw new Error('Unsupported owned route');
if (!label || !/^[A-Za-z0-9_-]+$/.test(label)) throw new Error('New label required');
const root = 'server/evaluation/results/final_verification_campaign', out = path.join(root, label);
await mkdir(out);
const result = { checks: [], views: [], errors: [], blocked_writes: [], labelled_failures: [],
  scope: 'Actual read-only browser routes on a newly registered disposable account, with labelled GET 503 and recovery. Not generation, every control, Google consent or full site acceptance.' };
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); console.log(name, Boolean(passed)); };
const files = ['routes/MemoryManagement.tsx', 'routes/AIConfig.tsx', 'routes/Settings.tsx', 'routes/Transformations.tsx',
  'routes/Dashboard.tsx', 'routes/KnowledgeBase.tsx', 'routes/Analytics.tsx',
  'components/memori/FactManagementPanel.tsx', 'hooks/useMemori.ts', 'lib/i18n/translations/en.ts', 'lib/i18n/translations/vi.ts'];
async function fingerprint() {
  const hash = createHash('sha256');
  for (const name of files) { hash.update(name); hash.update(await readFile('frontend/src/' + name)); }
  return hash.digest('hex');
}
result.source_before = await fingerprint();
let browser, fault = false, phase = 'setup';
try {
  const email = 'page-states-' + randomBytes(12).toString('hex') + '@example.com';
  const password = 'Acceptance!9' + randomBytes(16).toString('hex');
  const post = async (route, body, access) => {
    const response = await fetch('http://127.0.0.1:8000/api/v1/' + route, { method: 'POST',
      headers: { 'Content-Type': 'application/json', ...(access ? { Authorization: 'Bearer ' + access } : {}) },
      body: JSON.stringify(body), signal: AbortSignal.timeout(20000) });
    if (!response.ok) throw new Error('Disposable setup rejected: ' + route + ':' + response.status);
    return response.json();
  };
  await post('auth/register', { email, password, full_name: 'Disposable page-state review' });
  const pair = await post('auth/login', { email, password });
  const access = pair.access_token, uid = pair.user.id;
  const workspace = await post('workspaces', { name: 'Page state ' + label }, access);
  const wid = workspace.id;
  result.fixture = { user_id: uid, workspace_id: wid, newly_registered: true, empty_not_generated: true };
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA,
    'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  const page = await browser.newPage();
  page.on('pageerror', error => result.errors.push({ phase, name: error.name }));
  await page.evaluateOnNewDocument(({ uid, wid, access }) => {
    localStorage.setItem('accessToken', access);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: { id: uid, name: 'Disposable page-state review', role: 'user' }, accessToken: access }));
    localStorage.setItem('currentWorkspaceId', wid);
  }, { uid, wid, access });
  await page.setRequestInterception(true);
  page.on('request', req => {
    const url = new URL(req.url());
    const local = ['http://127.0.0.1:5173', 'http://localhost:8000', 'http://127.0.0.1:8000'].includes(url.origin);
    if (local && !['GET', 'HEAD', 'OPTIONS'].includes(req.method())) {
      result.blocked_writes.push({ phase, path: url.pathname, method: req.method() }); void req.abort('blockedbyclient');
    } else if (fault && req.method() === 'GET' && url.pathname.startsWith('/api/v1/')
      && !['/api/v1/auth/me', '/api/v1/workspaces', '/api/v1/notifications/inbox', '/api/v1/health'].includes(url.pathname)) {
      result.labelled_failures.push({ phase, path: url.pathname });
      void req.respond({ status: 503, contentType: 'application/json', headers: { 'Access-Control-Allow-Origin': 'http://127.0.0.1:5173' },
        body: JSON.stringify({ detail: 'Labelled acceptance data unavailable' }) });
    } else if (local || ['data:', 'blob:'].includes(url.protocol)) void req.continue();
    else void req.abort('blockedbyclient');
  });
  for (const [device, width, height, locale, theme] of [['desktop_en', 1440, 900, 'en', 'light'], ['mobile_vi', 390, 844, 'vi', 'dark']]) {
    await page.setViewport({ width, height });
    await page.goto('http://127.0.0.1:5173/settings', { waitUntil: 'networkidle2', timeout: 60000 });
    await page.evaluate(({ locale, theme }) => {
      localStorage.setItem('ocr_ink_language', locale); localStorage.setItem('theme', theme);
    }, { locale, theme });
    for (const route of routes) {
      phase = device + '_' + route + '_fault'; fault = true;
      await page.goto('http://127.0.0.1:5173/' + route, { waitUntil: 'networkidle2', timeout: 60000 });
      await new Promise(resolve => setTimeout(resolve, routeOption ? 8000 : 1800));
      const state = await page.evaluate(() => {
        const text = document.body.innerText;
        return { warning: /unavailable|could not .*load|failed to load|couldn't .*load|unable to load|labelled acceptance|không thể|không tải|chưa tải|tải.*thất bại|lỗi.*tải/i.test(text),
          main_exists: Boolean(document.querySelector('main')), no_overflow: document.documentElement.scrollWidth <= innerWidth + 1,
          text: text.slice(0, 12000) };
      });
      const witnessed = result.labelled_failures.some(row => row.phase === phase);
      result.views.push({ phase, ...state });
      check(phase + '_failure_reached_route', witnessed);
      check(phase + '_failure_not_silent', witnessed && state.warning);
      check(phase + '_page_visible_and_fits', state.main_exists && state.no_overflow);
      await page.screenshot({ path: path.join(out, phase + '.png') });
      fault = false; phase = device + '_' + route + '_recovery';
      await page.reload({ waitUntil: 'networkidle2', timeout: 60000 });
      await new Promise(resolve => setTimeout(resolve, 500));
      check(phase, !page.url().includes('/login') && await page.$('main') !== null);
    }
  }
} catch (error) { result.error_type = error.name; console.log('Page-state probe stopped', error.name, String(error.message).slice(0, 160)); }
finally {
  if (browser) await browser.close();
  result.source_after = await fingerprint();
  result.passed = !result.error_type && !result.errors.length && !result.blocked_writes.length
    && result.checks.length === routes.length * 8 && result.checks.every(row => row.passed) && result.source_before === result.source_after;
  await writeFile(path.join(out, 'probe.json'), JSON.stringify(result, null, 2) + '\n');
  console.log(JSON.stringify({ passed: result.passed, checks: result.checks.length, failures: result.checks.filter(row => !row.passed).length, error_type: result.error_type }));
}
process.exitCode = result.passed ? 0 : 1;
