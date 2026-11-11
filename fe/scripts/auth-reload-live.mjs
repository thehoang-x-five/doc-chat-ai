// Real service-issued sessions; Google exchange alone is a labelled double.
import { randomBytes } from 'node:crypto';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const label = process.argv[2];
if (!label || !/^[a-z0-9_-]+$/.test(label)) throw new Error('Unique receipt label required');
const output = path.join(root, 'server/evaluation/results', `auth-reload-live-${label}.json`);
const result = { scope: 'Real HTTP registration/login/refresh/revocation and F5 in Chrome on localhost/127.0.0.1:5173. Google start/exchange is a double using real test-user tokens, not real Google consent.', fixtures: [], checks: [], failure: null };
const secrets = [];
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); if (!passed) throw new Error(name); };
const api = 'http://127.0.0.1:8000';
const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
const browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
try {
  for (const origin of ['http://localhost:5173', 'http://127.0.0.1:5173']) {
    const host = new URL(origin).hostname;
    const email = `auth-reload-${randomBytes(12).toString('hex')}@example.com`;
    const password = `Probe!9${randomBytes(16).toString('hex')}`;
    secrets.push(password);
    const registered = await fetch(api + '/api/v1/auth/register', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password, full_name: 'Disposable auth reload probe' }) });
    check(`${host}_registration`, registered.status === 201);
    const registration = await registered.json(); result.fixtures.push({ id: registration.user.id, email });
    const login = await fetch(api + '/api/v1/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password }) });
    check(`${host}_real_login`, login.status === 200);
    const pair = await login.json(); secrets.push(pair.access_token, pair.refresh_token);
    const context = await browser.createBrowserContext(); const page = await context.newPage();
    let exchanges = 0;
    await page.setRequestInterception(true);
    page.on('request', request => {
      const url = new URL(request.url());
      if (url.pathname === '/api/v1/auth/google/login') { void request.respond({ status: 302, headers: { Location: origin + '/auth/callback?code=disposable-browser-code' } }); return; }
      if (url.pathname === '/api/v1/auth/google/exchange') { exchanges++; void request.respond({ status: 200, contentType: 'application/json', body: JSON.stringify(pair) }); return; }
      if ([origin, api, 'http://localhost:8000'].includes(url.origin) || ['data:', 'blob:'].includes(url.protocol)) void request.continue();
      else void request.abort();
    });
    await page.goto(origin + '/login', { waitUntil: 'networkidle2' });
    await page.waitForSelector('#email');
    await page.evaluate(() => [...document.querySelectorAll('button')].find(button => button.textContent.includes('Google')).click());
    await page.waitForSelector('#workspace-main', { timeout: 30000 });
    check(`${host}_google_completion_uses_one_exchange`, exchanges === 1 && new URL(page.url()).pathname === '/chat');
    for (let round = 1; round <= 3; round++) {
      await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('#workspace-main');
      check(`${host}_real_session_survives_reload_${round}`, new URL(page.url()).pathname === '/chat');
    }
    await page.evaluate(() => { const saved = JSON.parse(localStorage.getItem('ocr-ink-auth')); saved.accessTokenExpiresAt = '2000-01-01T00:00:00Z'; localStorage.setItem('ocr-ink-auth', JSON.stringify(saved)); });
    await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('#workspace-main');
    check(`${host}_stale_local_expiry_does_not_destroy_valid_session`, new URL(page.url()).pathname === '/chat');
    const rotated = await page.evaluate(async () => {
      const response = await fetch('/api/v1/auth/refresh', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ refresh_token: localStorage.getItem('refreshToken') }) });
      if (!response.ok) return response.status;
      const pair = await response.json();
      localStorage.setItem('accessToken', pair.access_token); localStorage.setItem('refreshToken', pair.refresh_token);
      return response.status;
    });
    check(`${host}_real_single_use_rotation`, rotated === 200);
    await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('#workspace-main');
    check(`${host}_reload_repairs_legacy_record_after_real_rotation`, await page.evaluate(() => JSON.parse(localStorage.getItem('ocr-ink-auth')).accessToken === localStorage.getItem('accessToken')));
    const revoked = await page.evaluate(async () => (await fetch('/api/v1/auth/logout', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${localStorage.getItem('accessToken')}` }, body: JSON.stringify({ refresh_token: localStorage.getItem('refreshToken') }) })).status);
    check(`${host}_real_revocation`, revoked === 200);
    await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('#email');
    check(`${host}_revoked_session_cannot_reenter_on_reload`, new URL(page.url()).pathname === '/login' && await page.evaluate(() => !localStorage.getItem('ocr-ink-auth')));
    await context.close();
  }
} catch (error) { result.failure = error.name + ': ' + error.message; }
finally {
  await browser.close(); result.passed = !result.failure && result.checks.every(check => check.passed);
  const encoded = JSON.stringify(result, null, 2); if (secrets.some(secret => secret && encoded.includes(secret))) throw new Error('Secret guard');
  await mkdir(path.dirname(output), { recursive: true }); await writeFile(output, encoded, { flag: 'wx' });
  console.log(JSON.stringify({ passed: result.passed, checks: result.checks.length, failure: result.failure, output }));
}
process.exitCode = result.passed ? 0 : 1;
