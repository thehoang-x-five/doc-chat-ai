// Uses Puppeteer bundled with the already-cached chrome-devtools CLI; no install.
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const args = Object.fromEntries(process.argv.slice(2).reduce((pairs, value, index, all) => {
  if (index % 2 === 0) pairs.push([value.replace(/^--/, ''), all[index + 1]]);
  return pairs;
}, []));
const output = path.resolve(args.output || 'server/evaluation/results/full_flow_55/20261019_live_auth_browser.browser.json');
const origin = args.origin || 'http://localhost:5173';
const parsed = new URL(origin);
if (!['localhost', '127.0.0.1'].includes(parsed.hostname) || parsed.protocol !== 'http:' || parsed.username || parsed.password) {
  throw new Error('Only a local HTTP frontend is permitted');
}
const evidence = {
  started_at: new Date().toISOString(), outcome: 'fail',
  engine: 'Puppeteer bundled in cached chrome-devtools-mcp 1.10.1',
  scope: 'Real unauthenticated login page only; empty-form validation, visibility toggle, desktop/mobile layout. No credentials, UI login, OAuth, providers, or authenticated routes.',
  isolation: 'New temporary browser profile; not attached to existing Chrome; all non-frontend network requests blocked.',
  views: [], blocked_requests: [], page_error_count: 0,
};
await mkdir(path.dirname(output), { recursive: true });
let browser;
try {
  const { puppeteer } = await import(pathToFileURL(path.resolve(args['automation-module'])).href);
  browser = await puppeteer.launch({
    executablePath: args.chrome || 'C:/Program Files/Google/Chrome/Application/chrome.exe',
    headless: true,
    args: ['--disable-background-networking', '--disable-component-update', '--no-first-run', '--disable-sync'],
  });
  for (const [name, width, height, isMobile] of [['desktop', 1440, 1000, false], ['mobile', 390, 844, true]]) {
    const context = await browser.createBrowserContext();
    const page = await context.newPage();
    await page.setViewport({ width, height, isMobile, hasTouch: isMobile, deviceScaleFactor: 1 });
    await page.setRequestInterception(true);
    page.on('request', request => {
      const url = new URL(request.url());
      if (['data:', 'blob:'].includes(url.protocol) ||
          (url.origin === parsed.origin && request.method() === 'GET' && !url.pathname.startsWith('/api/'))) {
        request.continue();
      } else {
        evidence.blocked_requests.push({ view: name, method: request.method(), origin: url.origin, path: url.pathname });
        request.abort('blockedbyclient');
      }
    });
    page.on('pageerror', () => { evidence.page_error_count += 1; });
    const response = await page.goto(`${parsed.origin}/login`, { waitUntil: 'networkidle0', timeout: 45000 });
    await page.waitForSelector('#email', { visible: true, timeout: 20000 });
    await page.evaluate(() => document.fonts.ready);
    const layout = await page.evaluate(() => {
      const selectors = ['#email', '#password', 'button[type="submit"]'];
      const controls = selectors.map(selector => {
        const element = document.querySelector(selector);
        const bounds = element.getBoundingClientRect();
        return { selector, x: Math.round(bounds.x), y: Math.round(bounds.y),
          width: Math.round(bounds.width), height: Math.round(bounds.height),
          visible: bounds.width > 0 && bounds.height > 0 && getComputedStyle(element).visibility !== 'hidden',
          horizontal_fit: bounds.left >= 0 && bounds.right <= innerWidth + 1,
        };
      });
      return { width: innerWidth, height: innerHeight, scroll_width: document.documentElement.scrollWidth,
        scroll_height: document.documentElement.scrollHeight, controls,
        password_masked: document.querySelector('#password').type === 'password',
        no_saved_credentials: localStorage.getItem('accessToken') === null && localStorage.getItem('refreshToken') === null,
      };
    });
    await page.click('button[type="submit"]');
    const emptyFormBlocked = await page.evaluate(() => !document.querySelector('#email').validity.valid);
    const toggle = await page.$('#password + button');
    let visibilityToggle = false;
    if (toggle) {
      await toggle.click();
      const revealed = await page.$eval('#password', el => el.type === 'text');
      await toggle.click();
      visibilityToggle = revealed && await page.$eval('#password', el => el.type === 'password');
    }
    await page.evaluate(() => { document.activeElement?.blur(); window.scrollTo(0, 0); });
    const screenshot = `20261019_live_auth_browser_${name}.png`;
    await page.screenshot({ path: path.join(path.dirname(output), screenshot), fullPage: false });
    const sha256 = createHash('sha256').update(await readFile(path.join(path.dirname(output), screenshot))).digest('hex');
    evidence.views.push({ name, viewport: { width, height, isMobile }, http_status: response.status(),
      route: new URL(page.url()).pathname, layout, screenshot, sha256,
      checks: {
        login_http_200: response.status() === 200,
        remains_on_login: new URL(page.url()).pathname === '/login',
        requested_viewport: layout.width === width && layout.height === height,
        no_horizontal_overflow: layout.scroll_width <= layout.width + 1,
        controls_visible_and_fit: layout.controls.every(control => control.visible && control.horizontal_fit),
        controls_in_first_viewport: layout.controls.every(control => control.y >= 0 && control.y + control.height <= height + 1),
        password_masked: layout.password_masked,
        visibility_toggle_roundtrip: visibilityToggle,
        empty_form_validation: emptyFormBlocked,
        no_saved_credentials: layout.no_saved_credentials,
      },
    });
    await context.close();
  }
  evidence.outcome = evidence.views.length === 2 && evidence.page_error_count === 0 &&
    evidence.views.every(view => Object.values(view.checks).every(Boolean)) ? 'pass' : 'fail';
} catch (error) {
  evidence.error_type = error?.constructor?.name || 'Error';
  // No error messages: browser errors can contain URLs or page content.
} finally {
  if (browser) await browser.close();
  evidence.finished_at = new Date().toISOString();
  await writeFile(output, `${JSON.stringify(evidence, null, 2)}\n`, 'utf8');
}
console.log(`BROWSER ${evidence.outcome}; views=${evidence.views.length}; page_errors=${evidence.page_error_count}; ${output}`);
process.exitCode = evidence.outcome === 'pass' ? 0 : 1;
