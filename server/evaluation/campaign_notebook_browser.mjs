// Owned notebook UI regression. Only the labelled save-error response is doubled.
import { randomBytes } from 'node:crypto';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
if (!label || !/^[a-zA-Z0-9_-]+$/.test(label)) throw new Error('Unique label required');
const output = path.resolve('server/evaluation/results/final_verification_campaign', label);
await mkdir(output);
const api = 'http://127.0.0.1:8000/api/v1';
const origin = 'http://127.0.0.1:5173';
const result = { scope: 'Owned manual study note; actual local browser/API saves and reloads. One explicitly intercepted HTTP 503 tests editor recovery only. No OAuth, AI content, full Memory or full-site acceptance claim.', checks: [], views: [], errors: [], error_type: null };
const secrets = [];
let pair, browser, workspace, factId;
let failNextSave = false;
let saveRequests = 0;
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); console.log(name, passed ? 'PASS' : 'FAIL'); };
async function request(method, route, body) {
  const response = await fetch(api + route, { method, signal: AbortSignal.timeout(30000),
    headers: { ...(pair ? { Authorization: `Bearer ${pair.access_token}` } : {}), ...(body ? { 'Content-Type': 'application/json' } : {}) },
    ...(body ? { body: JSON.stringify(body) } : {}) });
  const data = await response.json().catch(() => null);
  if (!response.ok) throw new Error('API status ' + response.status);
  return data;
}
const value = async (page, text) => page.$eval('[role="dialog"] textarea', (el, value) => {
  Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(el, value);
  el.dispatchEvent(new Event('input', { bubbles: true }));
}, text);
try {
  const email = `notebook-${randomBytes(10).toString('hex')}@example.com`;
  const password = `Fixture!9${randomBytes(16).toString('hex')}`;
  secrets.push(email, password);
  await request('POST', '/auth/register', { email, password, full_name: 'Owned notebook acceptance' });
  pair = await request('POST', '/auth/login', { email, password });
  secrets.push(pair.access_token, pair.refresh_token);
  workspace = await request('POST', '/workspaces', { name: 'final-notebook-' + label });
  const original = 'Synthetic notebook\n\nAlfa session lasts 5 minutes.\nSecond line for editing.';
  [factId] = await request('POST', `/memori/facts/${pair.user.id}?workspace_id=${workspace.id}`,
    [{ content: original, memory_type: 'study', source_type: 'manual', importance_score: 4 }]);
  result.fixture = { workspace_id: workspace.id, fact_id: factId, user_id: pair.user.id, manual_not_generated: true };
  const modulePath = path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js');
  const { puppeteer } = await import(pathToFileURL(modulePath).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  const context = await browser.createBrowserContext();
  const page = await context.newPage();
  page.on('pageerror', error => result.errors.push(error.name));
  await page.evaluateOnNewDocument(({ pair, workspace }) => {
    if (!sessionStorage.getItem('owned-notebook-initialized')) {
      sessionStorage.setItem('owned-notebook-initialized', '1');
      sessionStorage.setItem('memory-management-filter', 'study');
      localStorage.setItem('accessToken', pair.access_token);
      localStorage.setItem('refreshToken', pair.refresh_token);
      localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: { ...pair.user, role: 'user', name: pair.user.full_name }, accessToken: pair.access_token, refreshToken: pair.refresh_token, accessTokenExpiresAt: null }));
      localStorage.setItem('currentWorkspaceId', workspace.id);
      localStorage.setItem('ocr_ink_language', 'en');
    }
  }, { pair, workspace });
  await page.setRequestInterception(true);
  page.on('request', req => {
    const url = new URL(req.url());
    if (req.method() === 'PATCH' && url.pathname === `/api/v1/memori/facts/${factId}/content`) {
      saveRequests++;
      if (failNextSave) {
        failNextSave = false;
        void req.respond({ status: 503, contentType: 'application/json', headers: { 'Access-Control-Allow-Origin': origin }, body: JSON.stringify({ detail: 'Labelled notebook save failure fixture' }) });
        return;
      }
    }
    if (['http://localhost:8000', 'http://127.0.0.1:8000', origin].includes(url.origin) || ['data:', 'blob:'].includes(url.protocol)) void req.continue();
    else void req.abort('blockedbyclient');
  });
  const open = async () => {
    await page.waitForSelector('button[aria-label="Open notebook"]', { visible: true, timeout: 45000 });
    await page.click('button[aria-label="Open notebook"]');
    await page.waitForSelector('[role="dialog"] textarea', { visible: true });
  };
  await page.setViewport({ width: 1440, height: 900 });
  await page.goto(origin + '/memory', { waitUntil: 'networkidle2', timeout: 60000 });
  await open();
  check('editor_opens_original_note', await page.$eval('[role="dialog"] textarea', (el, expected) => el.value === expected, original));
  await value(page, original + '\nDiscard this change');
  const beforeCancel = saveRequests;
  await page.keyboard.press('Escape');
  await page.waitForSelector('[role="dialog"]', { hidden: true });
  await open();
  check('cancel_escape_does_not_save', saveRequests === beforeCancel && await page.$eval('[role="dialog"] textarea', (el, expected) => el.value === expected, original));
  const updated = original.replace('Second line for editing.', 'Updated line.\nAdded line.');
  await value(page, updated);
  const saved = page.waitForResponse(r => r.request().method() === 'PATCH' && new URL(r.url()).pathname === `/api/v1/memori/facts/${factId}/content`);
  await page.$eval('[role="dialog"] footer button:last-child', el => el.click());
  check('save_http_success', (await saved).status() === 200);
  await page.waitForSelector('[role="dialog"]', { hidden: true });
  await page.reload({ waitUntil: 'networkidle2' });
  await open();
  check('save_persists_after_reload', await page.$eval('[role="dialog"] textarea', (el, expected) => el.value === expected, updated));
  failNextSave = true;
  await value(page, updated + '\nUnsaved failure draft');
  const failed = page.waitForResponse(r => r.request().method() === 'PATCH' && new URL(r.url()).pathname === `/api/v1/memori/facts/${factId}/content`);
  await page.$eval('[role="dialog"] footer button:last-child', el => el.click());
  check('labelled_save_error_response', (await failed).status() === 503);
  await page.waitForFunction(() => !document.querySelector('[role="dialog"] textarea')?.disabled);
  check('save_failure_retains_editable_draft', await page.$eval('[role="dialog"] textarea', el => el.value.endsWith('Unsaved failure draft')));
  const facts = await request('GET', `/memori/facts/${pair.user.id}?workspace_id=${workspace.id}&memory_type=study`);
  check('save_failure_does_not_change_database', facts.find(f => f.id === factId)?.content === updated);
  await page.keyboard.press('Escape');
  await page.waitForSelector('[role="dialog"]', { hidden: true });
  for (const [device, width, height] of [['desktop', 1440, 900], ['tablet', 1024, 768], ['mobile', 390, 844], ['landscape', 844, 390]]) {
    for (const locale of ['en', 'vi']) for (const theme of ['light', 'dark']) {
      await page.setViewport({ width, height });
      await page.evaluate(({ locale, theme }) => {
        localStorage.setItem('ocr_ink_language', locale);
        localStorage.setItem('theme', theme);
      }, { locale, theme });
      await page.reload({ waitUntil: 'networkidle2' });
      const selector = 'button[aria-label]';
      await page.waitForFunction(() => Array.from(document.querySelectorAll('button')).some(b => b.querySelector('.lucide-notebook-pen')), { timeout: 45000 });
      await page.$$eval(selector, buttons => buttons.find(b => b.querySelector('.lucide-notebook-pen')).click());
      await page.waitForSelector('[role="dialog"] textarea', { visible: true });
      await new Promise(resolve => setTimeout(resolve, 300));
      const geometry = await page.evaluate(() => {
        const dialog = document.querySelector('[role="dialog"]');
        const footer = dialog.querySelector('footer').getBoundingClientRect();
        const d = dialog.getBoundingClientRect();
        const area = dialog.querySelector('textarea').getBoundingClientRect();
        return { dialog: { x: d.x, y: d.y, width: d.width, height: d.height }, footer_bottom: footer.bottom,
          area_height: area.height, viewport: { width: innerWidth, height: innerHeight },
          fits: d.x >= 0 && d.y >= 0 && d.right <= innerWidth + 1 && d.bottom <= innerHeight + 1 && footer.bottom <= d.bottom + 1 && footer.top >= d.top && area.height >= 60 && area.bottom <= footer.top };
      });
      const name = `${device}_${locale}_${theme}`;
      check(name + '_editor_geometry', geometry.fits);
      check(name + '_editor_usable_height', geometry.area_height >= Math.min(240, height * 0.3));
      let focusContained = true;
      for (const key of ['Tab', 'Tab', 'Tab', 'Tab', 'Tab', 'Tab', 'Shift+Tab', 'Shift+Tab']) {
        if (key === 'Shift+Tab') {
          await page.keyboard.down('Shift');
          await page.keyboard.press('Tab');
          await page.keyboard.up('Shift');
        } else await page.keyboard.press(key);
        focusContained &&= await page.evaluate(() => Boolean(document.activeElement.closest('[role="dialog"]')));
      }
      check(name + '_focus_stays_in_dialog', focusContained);
      result.views.push({ name, ...geometry });
      await page.screenshot({ path: path.join(output, name + '.png') });
      await page.keyboard.press('Escape');
      await page.waitForSelector('[role="dialog"]', { hidden: true });
      check(name + '_focus_returns_to_opener', await page.evaluate(() => Boolean(document.activeElement.querySelector('.lucide-notebook-pen'))));
    }
  }
} catch (error) {
  result.error_type = error.name;
  console.log('notebook probe stopped', error.name);
} finally {
  if (browser) await browser.close();
  result.passed = !result.error_type && !result.errors.length && result.checks.every(c => c.passed);
  const serialized = JSON.stringify(result, null, 2);
  if (secrets.some(secret => secret && serialized.includes(secret))) throw new Error('Secret evidence guard');
  await writeFile(path.join(output, 'probe.json'), serialized + '\n');
}
process.exitCode = result.passed ? 0 : 1;
