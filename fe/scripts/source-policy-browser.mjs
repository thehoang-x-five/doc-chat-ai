// Real source-policy UI, synthetic API only. No public search or model call.
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const origin = process.env.FE_TEST_ORIGIN || 'http://127.0.0.1:5174';
const output = path.join(root, 'test-results', `source-policy-${new Date().toISOString().replaceAll(':', '-')}`);
const source = await fetch(`${origin}/src/components/chat/SourcePolicyNotice.tsx`).then(r => r.text());
const react = source.match(/from\s+"([^"]*\/react\.js[^\"]*)"/)?.[1];
const api = source.match(/from\s+"([^"]*\/lib\/api\.ts[^\"]*)"/)?.[1];
assert.ok(react && api, 'Current source must be available on Vite5174');
const { puppeteer } = await import(pathToFileURL(process.env.PUPPETEER_MODULE || path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
const browser = await puppeteer.launch({ executablePath: process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
const result = { scope: 'Real SourcePolicyNotice with API doubles. No live web/model/auth/DB quality acceptance.', checks: [], errors: [], screenshots: [] };
const requests = [], pending = [];
let configured = false, hold = false;
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); assert.ok(passed, name); console.log(`PASS ${name}`); };
const harness = `
import React from ${JSON.stringify(react)};
import ReactDOM from '/node_modules/.vite/deps/react-dom_client.js';
import { SourcePolicyNotice } from '/src/components/chat/SourcePolicyNotice.tsx';
import { WebResearchStatus } from '/src/components/settings/WebResearchStatus.tsx';
import { apiClient } from ${JSON.stringify(api)};
import '/src/index.css'; import '/src/workspace.css';
const h = React.createElement;
const policy = {version:'shared-evidence:v1',state:'missing',basis:'limitation',next_action:'offer_web'};
function Harness(){
 const [value,setValue]=React.useState(policy),[active,setActive]=React.useState(true);
 window.probe={setValue,setActive,ready:window.probe?.ready||[],authorize:()=>apiClient.setTokens({accessToken:'synthetic-web-token',refreshToken:'synthetic-refresh-token'})};
 return h('main',{className:'workspace-main',style:{minHeight:'100vh',padding:16}},h(WebResearchStatus,{vi:true}),h(SourcePolicyNotice,{policy:value,vi:true,active,research:{workspaceId:'workspace',conversationId:'room',onReady:id=>window.probe.ready.push(id)}}));
}
ReactDOM.createRoot(document.getElementById('root')).render(h(Harness));`;
let page;
try {
  await mkdir(output, { recursive: true });
  page = await browser.newPage();
  page.on('pageerror', error => result.errors.push(error.message));
  await page.setRequestInterception(true);
  page.on('request', request => {
    const url = new URL(request.url());
    const headers = { 'Access-Control-Allow-Origin': origin, 'Access-Control-Allow-Headers': 'authorization,content-type', 'Access-Control-Allow-Methods': 'GET,POST,DELETE,OPTIONS' };
    if (request.method() === 'OPTIONS') return void request.respond({ status: 204, headers });
    if (url.pathname === '/src/main.tsx') return void request.respond({ status: 200, contentType: 'application/javascript', body: harness });
    if (url.pathname.startsWith('/api/v1/chat/research')) {
      requests.push({ method: request.method(), body: request.postData() ? JSON.parse(request.postData()) : null, authorized: request.headers().authorization === 'Bearer synthetic-web-token' });
      if (request.method() === 'GET') return void request.respond({ status: 200, headers, contentType: 'application/json', body: JSON.stringify({ available: configured, max_queries:2, max_pages:4, expires_in:600 }) });
      if (request.method() === 'DELETE') return void request.respond({ status: 204, headers });
      if (hold) { pending.push(request); return; }
      return void request.respond({ status: 201, headers, contentType: 'application/json', body: JSON.stringify({ id: 'synthetic-pack', source_count: 1 }) });
    }
    if (url.pathname.startsWith('/api/')) return void request.respond({ status: 200, headers, contentType: 'application/json', body: '{}' });
    if (url.origin !== origin) return void request.abort();
    void request.continue();
  });
  await page.goto(origin, { waitUntil: 'networkidle0' });
  await page.waitForFunction(() => Boolean(window.probe));
  await page.evaluate(() => window.probe.authorize());
  const open = async () => { await page.click('button[aria-label="Tìm nguồn trên web"]'); await page.waitForSelector('[data-web-consent]'); };
  await open();
  await page.waitForFunction(() => document.body.textContent.includes('chưa được cấu hình'));
  check('disabled_provider_is_visible_and_search_disabled', await page.$eval('[data-web-consent] button', el => el.disabled));
  check('no_private_query_is_prefilled', await page.$eval('textarea', el => el.value === ''));
  check('consent_is_not_prechecked', await page.$eval('[type=checkbox]', el => !el.checked));
  check('opening_does_not_search', requests.every(row => row.method === 'GET'));
  check('settings_displays_actual_disabled_capability', await page.$eval('[data-web-research-status]', el => el.textContent.includes('Chưa cấu hình')));
  await page.keyboard.press('Escape');
  configured = true;
  await page.click('[aria-label="Kiểm tra dịch vụ web"]');
  await page.waitForFunction(() => document.querySelector('[data-web-research-status]').textContent.includes('Sẵn sàng'));
  check('settings_refreshes_read_only_capability', requests.every(row => row.method === 'GET'));
  await open();
  await page.type('textarea', 'public Python release');
  check('query_alone_does_not_enable_search', await page.$eval('[data-web-consent] button', el => el.disabled));
  await page.click('[type=checkbox]');
  await page.type('textarea', 's');
  check('changing_query_requires_new_consent', await page.$eval('[type=checkbox]', el => !el.checked));
  await page.keyboard.press('Backspace');
  await page.click('[type=checkbox]');
  await page.waitForFunction(() => !document.querySelector('[data-web-consent] button').disabled);
  await page.screenshot({ path: path.join(output, 'consent.png') });
  result.screenshots.push('consent.png');
  await page.click('[data-web-consent] button');
  await page.waitForFunction(() => window.probe.ready.length === 1);
  const sent = requests.find(row => row.method === 'POST');
  check('only_exact_approved_query_and_scope_are_sent', sent.authorized && JSON.stringify(sent.body.queries) === JSON.stringify(['public Python release']) && sent.body.consent === true && !('history' in sent.body) && !('memory' in sent.body));
  check('source_pack_starts_one_new_turn', await page.evaluate(() => window.probe.ready[0] === 'synthetic-pack' && window.probe.ready.length === 1));
  await page.click('[aria-label="Thu hồi quyền dùng nguồn web"]');
  await page.waitForFunction(() => !document.querySelector('[aria-label="Thu hồi quyền dùng nguồn web"]'));
  check('revocation_requires_authenticated_server_success', requests.some(row => row.method === 'DELETE' && row.authorized));
  for (const theme of ['light', 'dark']) {
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: 900 });
      await page.evaluate(theme => { document.documentElement.classList.toggle('dark', theme === 'dark'); window.probe.setValue({ version:'shared-evidence:v1', state:'partial', basis:'sources', next_action:'ask_source', sources:[{id:'one',origin:'web',url:'https://example.com/paper',title:'Public source with a very long title '.repeat(8)},{id:'bad',origin:'web',url:'javascript:alert(1)',title:'Unsafe'}] }); }, theme);
      await page.waitForFunction(() => document.querySelector('[data-source-policy=partial]'));
      check(`layout_${theme}_${width}`, await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll('a')].length === 1 && !document.querySelector('[data-source-policy]').textContent.includes('%')));
      const screenshot = `${theme}-${width}.png`;
      await page.screenshot({ path: path.join(output, screenshot) }); result.screenshots.push(screenshot);
    }
  }
  await page.evaluate(() => window.probe.setValue({version:'shared-evidence:v1',state:'missing',basis:'limitation',source_only:true,next_action:'offer_web'}));
  await page.waitForFunction(() => !document.querySelector('[aria-label="Tìm nguồn trên web"]'));
  check('source_only_never_offers_web_escape', await page.$('[aria-label="Tìm nguồn trên web"]') === null);
  await page.evaluate(() => window.probe.setValue({version:'shared-evidence:v1',state:'missing',basis:'limitation',next_action:'offer_web'}));
  await open(); await page.type('textarea', 'public question'); await page.click('[type=checkbox]');
  await page.waitForFunction(() => !document.querySelector('[data-web-consent] button').disabled);
  hold = true;
  await page.click('[data-web-consent] button');
  await page.waitForFunction(() => document.querySelector('[data-web-consent] button').disabled);
  while (!pending.length) await new Promise(resolve => setTimeout(resolve, 20));
  await page.evaluate(() => window.probe.setActive(false));
  await pending.shift().respond({ status: 201, contentType: 'application/json', body: JSON.stringify({ id: 'late-pack' }), headers: { 'Access-Control-Allow-Origin': origin } });
  await new Promise(resolve => setTimeout(resolve, 150));
  check('route_exit_fences_late_research_reply', await page.evaluate(() => window.probe.ready.length === 1 && !document.querySelector('[data-web-consent]')));
  check('no_browser_errors', result.errors.length === 0);
} catch (error) { result.error = error.stack; process.exitCode = 1; }
finally {
  await writeFile(path.join(output, 'result.json'), JSON.stringify(result, null, 2));
  await browser.close();
  console.log(JSON.stringify({ output, checks: result.checks.length, failed: result.checks.filter(row => !row.passed).length, error: result.error }));
}
