// Real local browser/auth sessions; Google redirects/exchange are labelled doubles.
import { randomBytes, createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
if (!label || !/^[a-zA-Z0-9_-]+$/.test(label)) throw new Error('Unique run label required');
const output = path.resolve('server/evaluation/results/final_verification_campaign', label);
await mkdir(output);
const result = { scope: 'Local browser regression on both loopback origins. Newly registered password user; Google start/return/exchange are explicit browser doubles, NOT real Google consent or verified Google identity.',
  checks: [], phases: [], error_type: null };
result.source_files = ['frontend/src/routes/AuthCallback.tsx', 'frontend/src/routes/Login.tsx',
  'frontend/src/lib/authStore.ts', 'frontend/src/lib/api.ts'];
async function fingerprint() {
  const hash = createHash('sha256');
  for (const file of result.source_files) { hash.update(file); hash.update(await readFile(file)); }
  return hash.digest('hex');
}
result.source_before = await fingerprint();
const secrets = [];
let browser;
let pair;
const api = 'http://127.0.0.1:8000';
const check = (name, passed) => result.checks.push({ name, passed: Boolean(passed) });
try {
  const email = `google-return-${randomBytes(12).toString('hex')}@example.com`;
  const password = `Fixture!9${randomBytes(16).toString('hex')}`;
  secrets.push(email, password);
  const registered = await fetch(api + '/api/v1/auth/register', { method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password, full_name: 'Owned Google return regression' }) });
  if (registered.status !== 201) throw new Error('Owned registration unavailable');
  const loggedIn = await fetch(api + '/api/v1/auth/login', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password }) });
  if (loggedIn.status !== 200) throw new Error('Owned session unavailable');
  pair = await loggedIn.json();
  secrets.push(pair.access_token, pair.refresh_token);
  const modulePath = path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js');
  const { puppeteer } = await import(pathToFileURL(modulePath).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  for (const origin of ['http://127.0.0.1:5173', 'http://localhost:5173']) {
    for (const mode of ['success', 'missing_nonce', 'exchange_failed', 'exchange_offline', 'failed_return_old_session', 'not_configured', 'consent_denied']) {
      const name = new URL(origin).hostname + '_' + mode;
      result.phases.push(name);
      const context = await browser.createBrowserContext();
      const page = await context.newPage();
      let exchanges = 0, startOriginCorrect = false, verifierMatched = false, leakedTokenUrl = false;
      const errors = [];
      page.on('pageerror', error => errors.push(error.name));
      const nonce = randomBytes(32).toString('hex');
      const code = 'owned-browser-code-' + randomBytes(12).toString('hex');
      secrets.push(nonce, code);
      await page.evaluateOnNewDocument(({ pair, mode, nonce }) => {
        localStorage.setItem('ocr_ink_language', 'vi');
        if (!sessionStorage.getItem('fixture-initialized')) {
          sessionStorage.setItem('fixture-initialized', '1');
          if (mode !== 'success') {
            localStorage.setItem('accessToken', pair.access_token);
            localStorage.setItem('refreshToken', pair.refresh_token);
            localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: { ...pair.user, role: 'user', name: pair.user.full_name },
              accessToken: pair.access_token, refreshToken: pair.refresh_token, accessTokenExpiresAt: null }));
          }
          if (mode === 'exchange_failed' || mode === 'exchange_offline') sessionStorage.setItem('thedocai:google-login-nonce', nonce);
        }
      }, { pair, mode, nonce });
      await page.setRequestInterception(true);
      page.on('request', request => {
        const url = new URL(request.url());
        leakedTokenUrl ||= ['access_token', 'refresh_token', 'accessToken', 'refreshToken'].some(key => url.searchParams.has(key));
        leakedTokenUrl ||= [pair.access_token, pair.refresh_token].some(token => token &&
          (request.url().includes(token) || String(request.headers().referer || '').includes(token)));
        if (url.pathname === '/api/v1/auth/google/login') {
          startOriginCorrect = url.searchParams.get('frontend_origin') === origin;
          void request.respond({ status: 302, headers: { Location: origin + '/auth/callback?code=' + code } });
        } else if (url.pathname === '/api/v1/auth/google/exchange' && request.method() === 'POST') {
          exchanges += 1;
          const payload = JSON.parse(request.postData());
          verifierMatched = payload.code === code && (mode === 'success' ? typeof payload.browser_nonce === 'string' && payload.browser_nonce.length >= 32 : payload.browser_nonce === nonce);
          if (mode === 'exchange_offline') { void request.abort('connectionfailed'); return; }
          void request.respond({ status: mode === 'exchange_failed' ? 400 : 200, contentType: 'application/json',
            headers: { 'Access-Control-Allow-Origin': origin, 'Access-Control-Allow-Credentials': 'true' },
            body: JSON.stringify(mode === 'exchange_failed' ? { detail: 'OAuth exchange code is invalid or expired' } : pair) });
        } else if ([origin, api, 'http://localhost:8000'].includes(url.origin) || ['data:', 'blob:'].includes(url.protocol)) {
          void request.continue();
        } else void request.abort('blockedbyclient');
      });
      if (mode === 'success') {
        await page.goto(origin + '/login', { waitUntil: 'domcontentloaded' });
        await page.waitForSelector('#email');
        const clicked = await page.evaluate(() => {
          const button = [...document.querySelectorAll('button')].find(node => node.textContent.includes('Google'));
          button?.click(); return Boolean(button);
        });
        check(name + '_google_button', clicked);
        await page.waitForFunction(() => location.pathname === '/dashboard', { timeout: 30000 });
        check(name + '_origin_bound', startOriginCorrect);
        check(name + '_one_exchange_with_verifier', exchanges === 1 && verifierMatched);
        check(name + '_no_error', !await page.evaluate(() => document.body.innerText.includes('Không thể hoàn tất đăng nhập Google')));
      } else if (mode === 'failed_return_old_session' || mode === 'not_configured' || mode === 'consent_denied') {
        await page.goto(origin + '/login?google_error=' + (mode === 'not_configured' ? 'google_not_configured' : mode === 'consent_denied' ? 'google_authorization_denied' : 'google_login_failed'), { waitUntil: 'domcontentloaded' });
        await page.waitForSelector('#email');
        await new Promise(resolve => setTimeout(resolve, 1200));
        check(name + '_no_false_success_redirect', new URL(page.url()).pathname === '/login');
        check(name + '_failure_visible', await page.evaluate(mode => document.body.innerText.includes(mode === 'not_configured'
          ? 'Máy chủ chưa cấu hình đăng nhập Google' : 'Không thể hoàn tất đăng nhập Google'), mode));
        check(name + '_no_exchange', exchanges === 0);
      } else {
        await page.goto(origin + '/auth/callback?code=' + code, { waitUntil: 'domcontentloaded' });
        await page.waitForFunction(() => document.body.innerText.includes('Không thể hoàn tất đăng nhập Google'), { timeout: 30000 });
        check(name + '_no_tokens_or_saved_auth', await page.evaluate(() => !localStorage.getItem('accessToken')
          && !localStorage.getItem('refreshToken') && !localStorage.getItem('ocr-ink-auth')));
        check(name + '_nonce_removed', await page.evaluate(() => !sessionStorage.getItem('thedocai:google-login-nonce')));
        check(name + '_code_removed', new URL(page.url()).search === '');
        check(name + '_exchange_count', exchanges === (mode === 'missing_nonce' ? 0 : 1));
        await page.evaluate(() => [...document.querySelectorAll('button')].find(node => node.textContent.includes('đăng nhập'))?.click());
        await page.waitForSelector('#email', { timeout: 30000 });
        check(name + '_back_stays_login', new URL(page.url()).pathname === '/login');
      }
      const referrer = await page.evaluate(() => document.referrer);
      check(name + '_no_token_url_referrer_or_network_query', !leakedTokenUrl &&
        !/[?&](?:access_token|refresh_token|accessToken|refreshToken)=/.test(page.url()) &&
        ![pair.access_token, pair.refresh_token].some(token => token && (page.url().includes(token) || referrer.includes(token))));
      if (mode === 'success') {
        check(name + '_success_code_and_nonce_removed', new URL(page.url()).search === '' &&
          await page.evaluate(() => !sessionStorage.getItem('thedocai:google-login-nonce')));
      }
      check(name + '_no_browser_exceptions', errors.length === 0);
      await page.screenshot({ path: path.join(output, name + '.png') });
      await context.close();
    }
  }
} catch (error) {
  result.error_type = error.name;
} finally {
  if (browser) await browser.close();
  if (pair) {
    const logout = await fetch(api + '/api/v1/auth/logout', { method: 'POST', headers: { 'Content-Type': 'application/json', Authorization: 'Bearer ' + pair.access_token }, body: JSON.stringify({ refresh_token: pair.refresh_token }) }).catch(() => null);
    const me = await fetch(api + '/api/v1/auth/me', { headers: { Authorization: 'Bearer ' + pair.access_token } }).catch(() => null);
    result.sessions_revoked = logout?.status === 200 && me?.status === 401;
  }
  result.source_after = await fingerprint();
  result.passed = !result.error_type && result.phases.length === 14 && result.checks.every(row => row.passed)
    && result.sessions_revoked && result.source_before === result.source_after;
  const encoded = JSON.stringify(result, null, 2);
  if (secrets.some(value => value && encoded.includes(value))) throw new Error('Secret guard');
  await writeFile(path.join(output, 'probe.json'), encoded + '\n');
}
console.log(JSON.stringify(result));
process.exitCode = result.passed ? 0 : 1;
