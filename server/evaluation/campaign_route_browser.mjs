import './legacy_frontend_guard.mjs';
// Direct-route/refresh/auth-gate acceptance; no AI, uploads or content mutation.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
if (!label || !/^[a-zA-Z0-9_-]+$/.test(label)) throw new Error('Unique label required');
const base = 'server/evaluation/results/final_verification_campaign';
const output = path.resolve(base, label);
await mkdir(output);
const fixture = JSON.parse(await readFile(path.join(base, '20261031_settings_before_v8/probe.json'), 'utf8')).fixture;
const [uid, adminId] = fixture.user_ids;
const files = ['frontend/src/App.tsx', 'frontend/src/components/auth/ProtectedRoute.tsx', 'frontend/src/routes/AuthCallback.tsx'];
const result = { scope: 'Every declared static frontend route opened directly and refreshed on local Vite, plus anonymous auth gates and disposable admin route. Sessions injected from real existing fixture sessions; not OAuth consent, every page state or production proxy fallback.', checks: [], errors: [], blocked_writes: [], cleanup: false };
const secrets = [];
let browser;
async function fingerprint() {
  const hash = createHash('sha256');
  for (const file of files) { hash.update(file); hash.update(await readFile(file)); }
  return hash.digest('hex');
}
function python(code) {
  return execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', `import base64;exec(base64.b64decode('${Buffer.from(code).toString('base64')}'))`],
    { encoding: 'utf8', timeout: 30000, stdio: ['ignore', 'pipe', 'pipe'] }).trim();
}
async function actor(id, promote = false) {
  return JSON.parse(python(`import asyncio,json\nfrom uuid import UUID\nfrom app.db.models import User\nfrom app.db.session import AsyncSessionLocal,async_engine\nfrom evaluation.upload_chat_e2e import _auth\nasync def main():\n async with AsyncSessionLocal() as db:\n  u=await db.get(User,UUID('${id}'))\n  assert u and u.full_name.startswith('Settings acceptance ') and u.email.startswith('settings-')\n  ${promote ? "u.role_global='admin'; await db.commit()" : 'pass'}\n  data={'id':str(u.id),'email':u.email,'name':u.full_name,'role':u.role_global}\n token=await _auth(UUID('${id}'))\n print(json.dumps({'user':data,'token':token}))\n await async_engine.dispose()\nasyncio.run(main())`));
}
const check = (name, passed, detail) => { result.checks.push({ name, passed: Boolean(passed), detail }); console.log(name, passed ? 'PASS' : 'FAIL'); };
result.source_before = await fingerprint();
try {
  const app = await readFile('frontend/src/App.tsx', 'utf8');
  const declared = [...app.matchAll(/<Route path="([^"]+)"/g)].map(match => match[1]);
  const publicRoutes = ['/login', '/register', '/auth/callback'];
  const protectedRoutes = declared.filter(route => route !== '*' && !publicRoutes.includes(route));
  result.declared_routes = declared;
  const ordinary = await actor(uid), admin = await actor(adminId, true);
  secrets.push(ordinary.token, admin.token);
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  const origin = 'http://127.0.0.1:5173';
  async function pageFor(session, workspaceId) {
    const context = await browser.createBrowserContext();
    const page = await context.newPage();
    page.on('pageerror', error => result.errors.push(error.name));
    await page.setViewport({ width: 1440, height: 900 });
    await page.evaluateOnNewDocument(({ session, workspaceId }) => {
      localStorage.setItem('ocr_ink_language', 'en');
      if (session && !localStorage.getItem('ocr-ink-auth')) {
        localStorage.setItem('accessToken', session.token);
        localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: session.user, accessToken: session.token, refreshToken: null }));
        localStorage.setItem('currentWorkspaceId', workspaceId);
      }
    }, { session, workspaceId });
    await page.setRequestInterception(true);
    page.on('request', req => {
      const url = new URL(req.url());
      const local = ['http://127.0.0.1:5173', 'http://localhost:5173', 'http://127.0.0.1:8000', 'http://localhost:8000'].includes(url.origin);
      if (local && !['GET', 'HEAD', 'OPTIONS'].includes(req.method())) {
        result.blocked_writes.push({ path: url.pathname, method: req.method() }); void req.abort('blockedbyclient');
      } else if (local || ['blob:', 'data:'].includes(url.protocol)) void req.continue();
      else void req.abort('blockedbyclient');
    });
    return { context, page };
  }
  const normal = await pageFor(ordinary, fixture.workspace_ids[0]);
  const redirects = { '/': '/dashboard', '/account': '/settings', '/help': '/settings', '/users': '/dashboard', '/workspaces': '/dashboard' };
  for (const route of protectedRoutes) {
    let navigations = 0;
    const listener = frame => { if (frame === normal.page.mainFrame()) navigations++; };
    normal.page.on('framenavigated', listener);
    for (const operation of ['direct', 'refresh']) {
      const response = operation === 'direct'
        ? await normal.page.goto(origin + route, { waitUntil: 'networkidle2', timeout: 45000 })
        : await normal.page.reload({ waitUntil: 'networkidle2', timeout: 45000 });
      const expected = redirects[route] || route;
      await normal.page.waitForFunction(expected => location.pathname === expected && document.querySelector('main')?.innerText.trim().length > 0, {}, expected);
      check(`user_${route}_${operation}`, [200, 304].includes(response?.status()) && new URL(normal.page.url()).pathname === expected && navigations <= 6,
        { input: route, expected, http: response?.status() });
    }
    normal.page.off('framenavigated', listener);
  }
  await normal.page.goto(origin + '/missing-acceptance-route', { waitUntil: 'networkidle2' });
  check('authenticated_unknown_route_404', await normal.page.$eval('h1', el => el.textContent === '404'));
  await normal.context.close();
  const administrator = await pageFor(admin, fixture.workspace_ids[1]);
  for (const route of ['/users', '/workspaces']) {
    for (const operation of ['direct', 'refresh']) {
      if (operation === 'direct') await administrator.page.goto(origin + route, { waitUntil: 'networkidle2' });
      else await administrator.page.reload({ waitUntil: 'networkidle2' });
      await administrator.page.waitForFunction(() => location.pathname === '/users' && document.querySelector('main h1'));
      check(`admin_${route}_${operation}`, await administrator.page.$eval('main', el => el.innerText.length > 20));
    }
  }
  await administrator.page.screenshot({ path: path.join(output, 'admin_users.png') });
  await administrator.context.close();
  const anonymous = await pageFor(null, null);
  for (const route of protectedRoutes) {
    await anonymous.page.goto(origin + route, { waitUntil: 'networkidle2' });
    await anonymous.page.waitForFunction(() => location.pathname === '/login' && document.querySelector('form'));
    check(`anonymous_${route}_blocked`, new URL(anonymous.page.url()).pathname === '/login');
  }
  for (const route of publicRoutes) {
    for (const operation of ['direct', 'refresh']) {
      if (operation === 'direct') await anonymous.page.goto(origin + route, { waitUntil: 'networkidle2' });
      else await anonymous.page.reload({ waitUntil: 'networkidle2' });
      await anonymous.page.waitForFunction(route => location.pathname === route && (document.querySelector('form') || document.querySelector('button')), {}, route);
      check(`public_${route}_${operation}`, new URL(anonymous.page.url()).pathname === route);
    }
  }
  await anonymous.page.goto(origin + '/missing-acceptance-route', { waitUntil: 'networkidle2' });
  check('anonymous_unknown_route_404', await anonymous.page.$eval('h1', el => el.textContent === '404'));
  check('declared_route_inventory_complete', new Set([...protectedRoutes, ...publicRoutes, '*']).size === new Set(declared).size);
  await anonymous.context.close();
} catch (error) {
  result.error_type = error.name;
  let message = String(error.message);
  for (const secret of secrets) message = message.replaceAll(secret, '[redacted]');
  result.error_message = message.slice(0, 300);
} finally {
  if (browser) await browser.close();
  try {
    python(`import asyncio\nfrom uuid import UUID\nfrom app.db.models import User\nfrom app.db.session import AsyncSessionLocal,async_engine\nasync def main():\n async with AsyncSessionLocal() as db:\n  u=await db.get(User,UUID('${adminId}'))\n  assert u and u.full_name.startswith('Settings acceptance ') and u.email.startswith('settings-')\n  u.role_global='user'; await db.commit()\n await async_engine.dispose()\nasyncio.run(main())`);
    result.cleanup = true;
  } catch { result.cleanup = false; }
  result.source_after = await fingerprint();
  result.passed = !result.error_type && result.cleanup && !result.errors.length && !result.blocked_writes.length
    && result.checks.length > 0 && result.checks.every(check => check.passed) && result.source_before === result.source_after;
  const serialized = JSON.stringify(result, null, 2);
  if (secrets.some(secret => serialized.includes(secret))) throw new Error('Secret output guard');
  await writeFile(path.join(output, 'probe.json'), serialized + '\n');
}
console.log(JSON.stringify({ passed: result.passed, checks: result.checks.length, error_type: result.error_type }));
process.exitCode = result.passed ? 0 : 1;
