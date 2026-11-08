// Read-only browser inspection of real generated task results, not content grading.
import { execFileSync } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const [label, ...inputs] = process.argv.slice(2);
if (!label || !/^[A-Za-z0-9_-]+$/.test(label) || !inputs.length) throw new Error('New label and generation receipt paths required');
const output = path.resolve('server/evaluation/results/final_verification_campaign', label);
await mkdir(output);
const snapshots = await Promise.all(inputs.map(file => readFile(file, 'utf8').then(JSON.parse)));
if (snapshots.some(s => !s.source_unchanged || s.workspace_id !== snapshots[0].workspace_id)) throw new Error('Stable same-workspace receipts required');
const tasks = new Map();
for (const snapshot of snapshots) for (const [kind, row] of Object.entries(snapshot.results)) {
  if (row.verified && row.status === 'DONE') tasks.set(kind, row);
}
const uid = '01ddb1f6-3c93-49d9-9fc2-c21b152561fb', wid = snapshots[0].workspace_id;
const origin = 'http://127.0.0.1:5173';
const result = { scope: 'Read-only real generated output modals, desktop EN/light and mobile VI/dark. No independent content, audio playback, export or exhaustive control assertion.',
  checks: [], views: [], errors: [], blocked_writes: [], error_type: null, input_receipts: inputs };
let browser;
try {
  const code = `import asyncio;from uuid import UUID;from evaluation.upload_chat_e2e import _auth;from app.db.session import async_engine\nasync def main():\n print(await _auth(UUID('${uid}')))\n await async_engine.dispose()\nasyncio.run(main())`;
  const access = execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', code], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 45000 }).trim();
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  for (const view of [{ name: 'desktop', width: 1440, height: 900, lang: 'en', theme: 'light' },
    { name: 'mobile', width: 390, height: 844, lang: 'vi', theme: 'dark' }]) {
    const page = await browser.newPage();
    page.on('pageerror', error => result.errors.push({ view: view.name, type: error.name }));
    await page.setViewport({ width: view.width, height: view.height });
    await page.evaluateOnNewDocument(({ access, uid, wid, view }) => {
      localStorage.setItem('accessToken', access);
      localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: { id: uid, name: 'Acceptance learner', role: 'user' }, accessToken: access }));
      localStorage.setItem('currentWorkspaceId', wid);
      localStorage.setItem('ocr_ink_language', view.lang);
      localStorage.setItem('theme', view.theme);
    }, { access, uid, wid, view });
    await page.setRequestInterception(true);
    page.on('request', request => {
      const url = new URL(request.url());
      const local = [origin, 'http://localhost:8000', 'http://127.0.0.1:8000'].includes(url.origin);
      if (local && !['GET', 'HEAD', 'OPTIONS'].includes(request.method())) {
        result.blocked_writes.push({ path: url.pathname, method: request.method() });
        void request.abort('blockedbyclient');
      } else if (local || ['data:', 'blob:'].includes(url.protocol)) void request.continue();
      else void request.abort('blockedbyclient');
    });
    for (const [kind, task] of tasks) {
      const row = { view: view.name, kind, run_id: task.run_id };
      try {
        await page.goto(`${origin}/transformations?tab=${kind}&run=${task.run_id}`, { waitUntil: 'networkidle2', timeout: 60000 });
        await page.waitForSelector('[role="dialog"]', { visible: true, timeout: 30000 });
        row.geometry = await page.$eval('[role="dialog"]', element => {
          const rect = element.getBoundingClientRect();
          return { x: rect.x, y: rect.y, width: rect.width, height: rect.height,
            viewportWidth: innerWidth, viewportHeight: innerHeight, textLength: element.innerText.trim().length,
            tables: element.querySelectorAll('table').length, checkboxes: element.querySelectorAll('[role="checkbox"],input[type="checkbox"]').length };
        });
        const g = row.geometry;
        const fits = g.x >= -1 && g.y >= -1 && g.x + g.width <= g.viewportWidth + 1 && g.y + g.height <= g.viewportHeight + 1;
        result.checks.push({ name: `${view.name}_${kind}_visible_and_fits`, passed: fits && g.textLength > 40, ...row });
        await page.screenshot({ path: path.join(output, `${view.name}_${kind}.png`) });
        await page.keyboard.press('Escape');
        await page.waitForFunction(() => !document.querySelector('[role="dialog"]'), { timeout: 5000 });
        result.checks.push({ name: `${view.name}_${kind}_escape_closes`, passed: true });
      } catch (error) {
        row.error_type = error.name;
        result.checks.push({ name: `${view.name}_${kind}_opens`, passed: false, error_type: error.name });
      }
      result.views.push(row);
      console.log(view.name, kind, row.error_type || 'inspected');
    }
    await page.close();
  }
} catch (error) { result.error_type = error.name; }
finally {
  if (browser) await browser.close();
  result.passed = !result.error_type && !result.errors.length && !result.blocked_writes.length && result.checks.length > 0 && result.checks.every(c => c.passed);
  await writeFile(path.join(output, 'probe.json'), JSON.stringify(result, null, 2) + '\n');
  console.log(JSON.stringify({ passed: result.passed, tasks: tasks.size, checks: result.checks.length, failures: result.checks.filter(c => !c.passed).length, error_type: result.error_type }));
}
process.exitCode = result.passed ? 0 : 1;
