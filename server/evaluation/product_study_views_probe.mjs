// Read-only inspection of newly generated public-course Study results.
import { execFile } from 'node:child_process';
import { promisify } from 'node:util';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const options = new Map();
for (let i = 2; i < process.argv.length; i += 2) options.set(process.argv[i], process.argv[i + 1]);
const label = options.get('--label') || '20261020_product_study_views';
if (!/^[a-zA-Z0-9_-]+$/.test(label)) throw new Error('Invalid label');
const workspace = 'f5234304-a9f0-4632-8813-eca5d6d81b1a';
const root = process.cwd();
const output = path.join(root, 'server/evaluation/results/full_flow_55', label);
const files = [options.get('--runs-file') || 'server/evaluation/results/full_flow_55/20261020_product_study16.json'];
if (options.get('--additional-runs-file')) files.push(options.get('--additional-runs-file'));
const targets = new Map();
for (const file of files) {
  const source = JSON.parse((await readFile(file, 'utf8')).replace(/^\uFEFF/, ''));
  if (source.workspace_id !== workspace) throw new Error('Unexpected workspace');
  for (const [type, run] of Object.entries(source.results)) if (run.status === 'DONE' && run.verified) targets.set(type, run.run_id);
}
if (!targets.size) throw new Error('No completed results');
const origin = 'http://localhost:5173';
const api = 'http://localhost:8000';
const evidence = { started_at: new Date().toISOString(), outcome: 'incomplete', workspace_id: workspace,
  scope: 'Read-only public-course outputs. Existing session injection is setup, not credentialed login. No playback, mutation or independent factual-quality claim.',
  input_files: files, input_type_count: targets.size, views: [], errors: [], http_errors: [], blocked_count: 0 };
let browser;
let phase = 'setup';
await mkdir(output, { recursive: true });
const save = async () => writeFile(path.join(output, 'probe.json'), JSON.stringify(evidence, null, 2) + '\n');
try {
  const python = "import asyncio; from evaluation.upload_chat_e2e import _auth,DEFAULT_USER_ID; print(asyncio.run(_auth(DEFAULT_USER_ID)))";
  const { stdout } = await promisify(execFile)('docker', ['compose', 'exec', '-T', 'celery-worker-agentic', 'python', '-c', python],
    { cwd: root, timeout: 60000, windowsHide: true });
  const token = stdout.trim();
  if (!/^eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$/.test(token)) throw new Error('Invalid private token transport');
  const response = await fetch(api + '/api/v1/auth/me', { headers: { Authorization: `Bearer ${token}` }, signal: AbortSignal.timeout(20000) });
  if (!response.ok) throw new Error('Active session required');
  const me = await response.json();
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA,
    'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-component-update'] });
  const context = await browser.createBrowserContext();
  const page = await context.newPage();
  await page.evaluateOnNewDocument((access, user, ws) => {
    const data = new Map();
    Object.defineProperty(window, 'localStorage', { value: {
      get length() { return data.size; }, key: n => [...data.keys()][n] ?? null,
      getItem: key => data.get(String(key)) ?? null, setItem: (key, value) => data.set(String(key), String(value)),
      removeItem: key => data.delete(String(key)), clear: () => data.clear(),
    } });
    localStorage.setItem('accessToken', access);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: { id: user.id, email: user.email,
      name: user.full_name, role: String(user.role_global).toLowerCase(), isActive: true }, accessToken: access }));
    localStorage.setItem('currentWorkspaceId', ws);
    localStorage.setItem('ocr_ink_language', 'en');
  }, token, me, workspace);
  await page.setRequestInterception(true);
  page.on('request', req => {
    const u = new URL(req.url());
    const local = [origin, api, 'http://127.0.0.1:8000'].includes(u.origin);
    if (local && u.pathname === '/api/v1/models' && ['GET', 'OPTIONS'].includes(req.method())) {
      evidence.blocked_count += 1;
      void req.respond({ status: req.method() === 'OPTIONS' ? 204 : 200,
        headers: { 'access-control-allow-origin': origin, 'access-control-allow-headers': 'authorization, content-type',
          'access-control-allow-methods': 'GET, OPTIONS' }, contentType: 'application/json',
        body: req.method() === 'OPTIONS' ? '' : JSON.stringify({ models: [] }) });
    } else if (['data:', 'blob:'].includes(u.protocol) || local && ['GET', 'OPTIONS'].includes(req.method())) void req.continue();
    else { evidence.blocked_count += 1; void req.abort('blockedbyclient'); }
  });
  page.on('pageerror', error => evidence.errors.push({ phase, type: error.name }));
  page.on('response', r => { if (r.status() >= 400) evidence.http_errors.push({ phase, path: new URL(r.url()).pathname, status: r.status() }); });
  for (const [device, width, height, mobile] of [['desktop', 1440, 1000, false], ['mobile', 390, 844, true]]) {
    await page.setViewport({ width, height, isMobile: mobile, hasTouch: mobile, deviceScaleFactor: 1 });
    for (const [type, runId] of targets) {
      phase = `${device}_${type}`;
      const result = { device, type, run_id: runId, passed: false };
      try {
        await page.goto(origin + '/transformations?run=' + runId, { waitUntil: 'domcontentloaded', timeout: 60000 });
        await page.waitForSelector('[role="dialog"] h2', { visible: true, timeout: 45000 });
        await page.waitForFunction(kind => {
          const modal = document.querySelector('[role="dialog"]');
          return modal?.lastElementChild?.innerText.length > 150 || kind === 'five_min_lesson'
            && [...(modal?.querySelectorAll('img') || [])].some(img => img.complete && img.naturalWidth > 0);
        }, { timeout: 30000 }, type);
        if (['audio_script', 'five_min_lesson'].includes(type)) {
          const selector = '[role="dialog"] input[type="range"]';
          const slider = await page.$(selector);
          if (!slider) throw new Error('Media seek control missing');
          const before = await slider.evaluate(element => Number(element.value));
          await slider.focus();
          await page.keyboard.press('ArrowRight');
          await page.waitForFunction((query, value) => Number(document.querySelector(query)?.value) > value,
            { timeout: 5000 }, selector, before);
          await page.keyboard.press('ArrowLeft');
          await page.waitForFunction((query, value) => Number(document.querySelector(query)?.value) === value,
            { timeout: 5000 }, selector, before);
          result.paused_seek_forward_and_back = true;
          if (type === 'five_min_lesson') {
            await page.click('[role="dialog"] button[aria-label="Next scene"]');
            await page.waitForFunction(query => Number(document.querySelector(query)?.value) > 0,
              { timeout: 5000 }, selector);
            await page.click('[role="dialog"] button[aria-label="Previous scene"]');
            await page.waitForFunction(query => Number(document.querySelector(query)?.value) === 0,
              { timeout: 5000 }, selector);
            result.scene_navigation = true;
          }
        }
        result.layout = await page.evaluate(kind => {
          const modal = document.querySelector('[role="dialog"]');
          const bounds = modal.getBoundingClientRect();
          const body = modal.lastElementChild;
          return { content_characters: body.innerText.length,
            width: innerWidth, scroll_width: document.documentElement.scrollWidth,
            modal_fits: bounds.left >= 0 && bounds.right <= innerWidth + 1 && bounds.top >= 0 && bounds.bottom <= innerHeight + 1,
            tables: modal.querySelectorAll('table').length, diagrams: modal.querySelectorAll('svg[role="img"]').length,
            sliders: modal.querySelectorAll('[role="slider"],input[type="range"]').length,
            buttons: modal.querySelectorAll('button').length,
            structured_output: ['key_concepts', 'compare_sources'].includes(kind) ? modal.querySelectorAll('table').length > 0
              : kind === 'mind_map' ? modal.querySelectorAll('svg[role="img"]').length > 0 : true };
        }, type);
        result.passed = result.layout.modal_fits && result.layout.scroll_width <= width + 1 && result.layout.structured_output;
        await page.evaluate(() => { document.querySelector('header')?.setAttribute('style', 'visibility:hidden'); });
        const screenshot = phase + '.png';
        await page.screenshot({ path: path.join(output, screenshot), fullPage: false });
        result.screenshot = screenshot;
        await page.keyboard.press('Escape');
        await page.waitForFunction(() => !document.querySelector('[role="dialog"]'), { timeout: 10000 });
        result.escape_closes = true;
      } catch (error) { result.error_type = error?.constructor?.name || 'Error'; }
      evidence.views.push(result);
      await save();
      console.log(`VIEW ${phase} passed=${result.passed} chars=${result.layout?.content_characters || 0}`);
    }
  }
  evidence.outcome = evidence.views.length === targets.size * 2 && evidence.views.every(v => v.passed && v.escape_closes)
    && !evidence.errors.length && !evidence.http_errors.length ? 'pass_with_scoped_network_blocks' : 'findings';
} catch (error) { evidence.error_type = error?.constructor?.name || 'Error'; evidence.failure_phase = phase; }
finally { if (browser) await browser.close(); evidence.completed_at = new Date().toISOString(); await save(); }
console.log(JSON.stringify({ outcome: evidence.outcome, views: evidence.views.length, errors: evidence.errors.length, http_errors: evidence.http_errors.length, output }));
process.exitCode = evidence.outcome === 'pass_with_scoped_network_blocks' ? 0 : 1;
