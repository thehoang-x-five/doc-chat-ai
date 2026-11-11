import './legacy_frontend_guard.mjs';
// Read-only browser review of a completed owned Chat pilot; no provider calls.
import { execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const label = process.argv[2];
const layoutOnly = process.argv[3] === '--layout-only';
if (!label || !/^[a-zA-Z0-9_-]+$/.test(label)) throw new Error('Unique label required');
const root = 'server/evaluation/results/final_verification_campaign';
const output = path.resolve(root, label);
await mkdir(output);
const summary = JSON.parse(await readFile(path.join(root, '20261025_chat_selection_live_v3/summary.json'), 'utf8'));
const manifest = JSON.parse(await readFile(path.join(root, '20261025_chat_selection_live_v3/manifest.json'), 'utf8'));
const conversation = JSON.parse(await readFile(path.join(root, '20261025_chat_selection_live_v3/conversation.json'), 'utf8'));
if (!summary.protocol_passed) throw new Error('Completed owned pilot required');
const result = { scope: 'Read-only real browser rendering of an owned saved eleven-case Chat pilot. Auth session injected from an existing authorized session, not a login/OAuth test. No generation, edit or deletion.', checks: [], views: [], errors: [], blocked_writes: [], error_type: null };
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); console.log(name, passed ? 'PASS' : 'FAIL'); };
const secrets = [];
async function fingerprint() {
  const digest = createHash('sha256');
  for (const name of ['routes/Chat.tsx', 'components/chat/CollapsibleCitations.tsx', 'components/chat/MessageContent.tsx',
    'components/chat/CitationModal.tsx', 'components/ui/sheet.tsx', 'hooks/use-mobile.tsx', 'index.css',
    'lib/i18n/translations/en.ts', 'lib/i18n/translations/vi.ts', 'utils/citationParser.ts']) {
    digest.update(name);
    digest.update(await readFile(path.join('frontend/src', name)));
  }
  return digest.digest('hex');
}
result.source_before = await fingerprint();
result.harness_sha256 = createHash('sha256').update(await readFile(new URL(import.meta.url))).digest('hex');
let browser, page;
let unusedSourceFixture = false;
try {
  const code = `import asyncio\nfrom uuid import UUID\nfrom evaluation.upload_chat_e2e import _auth\nfrom app.db.session import async_engine\nasync def main():\n    print(await _auth(UUID('${manifest.user_id}')))\n    await async_engine.dispose()\nasyncio.run(main())`;
  const encoded = Buffer.from(code).toString('base64');
  const access = execFileSync('docker', ['exec', 'thedocai-backend', 'python', '-c', `import base64; exec(base64.b64decode('${encoded}'))`], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 30000 }).trim();
  if (!/^[\w-]+\.[\w-]+\.[\w-]+$/.test(access)) throw new Error('In-memory auth unavailable');
  secrets.push(access);
  const meResponse = await fetch('http://127.0.0.1:8000/api/v1/auth/me', { headers: { Authorization: 'Bearer ' + access }, signal: AbortSignal.timeout(15000) });
  if (!meResponse.ok) throw new Error('Authorized session required');
  const me = await meResponse.json();
  secrets.push(me.email);
  const modulePath = path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js');
  const { puppeteer } = await import(pathToFileURL(modulePath).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  const context = await browser.createBrowserContext();
  page = await context.newPage();
  page.on('pageerror', error => result.errors.push(error.name));
  await page.evaluateOnNewDocument(({ access, user, workspaceId }) => {
    localStorage.setItem('accessToken', access);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user, accessToken: access, refreshToken: null, accessTokenExpiresAt: null }));
    localStorage.setItem('currentWorkspaceId', workspaceId);
  }, { access, user: { id: me.id, name: 'Scoped acceptance review', role: 'user' }, workspaceId: manifest.workspace_id });
  await page.setRequestInterception(true);
  page.on('request', async req => {
    const url = new URL(req.url());
    const local = ['http://127.0.0.1:5173', 'http://localhost:8000', 'http://127.0.0.1:8000'].includes(url.origin);
    if (local && !['GET', 'HEAD', 'OPTIONS'].includes(req.method())) {
      result.blocked_writes.push({ method: req.method(), path: url.pathname });
      void req.abort('blockedbyclient');
    } else if (local && unusedSourceFixture && url.pathname === `/api/v1/chat/conversations/${conversation.id}/messages`) {
      try {
        const response = await fetch(req.url(), { headers: { Authorization: 'Bearer ' + access }, signal: AbortSignal.timeout(15000) });
        if (!response.ok) throw new Error('Fixture source response unavailable');
        const body = await response.json();
        const target = summary.results.find(row => row.case_id === 'selected_source');
        const message = body.items.find(row => row.id === target.reload.message_id);
        if (!message?.citations?.length) throw new Error('Real unused-source control requires stored citations');
        message.content = target.answer.replace(/\[\d+\]/g, '').trim();
        result.unused_source_fixture = { labelled: true, scope: 'GET response only: remove inline markers but keep actual stored sources, original answer words and lexical overlap. No DB edits.',
          source_count: message.citations.length, message_id: message.id };
        await req.respond({ status: 200, contentType: 'application/json', headers: { 'access-control-allow-origin': 'http://127.0.0.1:5173' }, body: JSON.stringify(body) });
      } catch (error) {
        result.errors.push('UnusedSourceFixture:' + error.name);
        await req.abort('failed');
      }
    } else if (local || ['data:', 'blob:'].includes(url.protocol)) void req.continue();
    else void req.abort('blockedbyclient');
  });
  const url = `http://127.0.0.1:5173/chat?workspace_id=${manifest.workspace_id}&conversation_id=${conversation.id}`;
  await page.goto(url, { waitUntil: 'networkidle2', timeout: 60000 });
  const viewports = layoutOnly ? [['tablet', 768, 1024]] : [['desktop', 1440, 900], ['tablet', 768, 1024], ['landscape', 844, 390], ['mobile', 390, 844], ['narrow', 320, 640]];
  for (const [device, width, height] of viewports) {
    for (const locale of layoutOnly ? ['vi'] : ['en', 'vi']) for (const theme of layoutOnly ? ['light'] : ['light', 'dark']) {
      const name = `${device}_${locale}_${theme}`;
      await page.setViewport({ width, height });
      await page.evaluate(({ locale, theme }) => {
        localStorage.setItem('ocr_ink_language', locale);
        localStorage.setItem('theme', theme);
      }, { locale, theme });
      await page.goto(url, { waitUntil: 'networkidle2', timeout: 60000 });
      const first = summary.results.find(row => row.case_id === 'selected_source');
      const selector = '#message-' + first.reload.message_id;
      await page.waitForSelector(selector + ' .chat-markdown button[aria-label]', { visible: !layoutOnly, timeout: 45000 });
      const layout = await page.$eval('[data-chat-main]', el => {
        const r = el.getBoundingClientRect();
        const input = el.querySelector('input:not([type="file"])')?.getBoundingClientRect();
        return { left: r.left, right: r.right, width: r.width, bottom: r.bottom,
          fits: r.left >= 0 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1,
          usable: r.width >= Math.min(220, innerWidth - 100),
          composer_visible: input && input.width >= 40 && input.left >= 0 && input.right <= innerWidth && input.bottom <= innerHeight };
      });
      check(name + '_main_and_composer_usable', layout.fits && layout.usable && layout.composer_visible);
      if (layoutOnly) {
        result.views.push({ name, layout });
        await page.screenshot({ path: path.join(output, name + '_layout.png') });
        continue;
      }
      if (device !== 'desktop') {
        for (const panel of ['memory', 'search', 'gallery']) {
          await page.click('[data-chat-conversations]');
          await page.waitForSelector('[role="dialog"]', { visible: true });
          await new Promise(resolve => setTimeout(resolve, 550));
          const titles = { memory: locale === 'vi' ? 'Bộ nhớ' : 'Memory', search: locale === 'vi' ? 'Tìm kiếm' : 'Search', gallery: locale === 'vi' ? 'Thư viện ảnh' : 'Image Gallery' };
          await page.$eval(`[role="dialog"] button[title="${titles[panel]}"]`, el => el.click());
          await page.waitForFunction(title => Array.from(document.querySelectorAll('[role="dialog"]')).some(el => el.querySelector('h2')?.textContent === title), {}, titles[panel]);
          await new Promise(resolve => setTimeout(resolve, 550));
          const drawer = await page.$eval('[role="dialog"]', el => {
            const r = el.getBoundingClientRect();
            return { fits: r.left >= -1 && r.right <= innerWidth + 1 && r.top >= -1 && r.bottom <= innerHeight + 1,
              width: r.width, title: el.querySelector('h2')?.textContent };
          });
          check(name + '_' + panel + '_drawer_usable', drawer.fits && drawer.width >= Math.min(360, width - 40));
          await page.screenshot({ path: path.join(output, name + '_' + panel + '.png') });
          await page.keyboard.press('Escape');
          await page.waitForSelector('[role="dialog"]', { hidden: true });
        }
      }
      const messages = await page.evaluate(rows => rows.map(row => {
        const bubble = document.getElementById('message-' + row.reload.message_id);
        return { case_id: row.case_id, found: Boolean(bubble), inline_count: bubble?.querySelectorAll('.chat-markdown button[aria-label]').length || 0,
          footer_count: bubble?.querySelectorAll('button[title] .lucide-file-text').length || 0 };
      }), summary.results);
      check(name + '_all_saved_answers_rendered', messages.every(m => m.found));
      check(name + '_attribution_only_for_cited_messages', messages.every((m, i) => summary.results[i].citation_count > 0
        ? m.inline_count > 0 && m.footer_count === 1 : m.inline_count === 0 && m.footer_count === 0));
      await page.$eval(selector, element => element.scrollIntoView({ block: 'center' }));
      await new Promise(resolve => setTimeout(resolve, 350));
      await page.locator(selector + ' .chat-markdown button[aria-label]').click();
      await page.waitForSelector('[role="dialog"] h2', { visible: true });
      await new Promise(resolve => setTimeout(resolve, 250));
      const modal = await page.$eval('[role="dialog"]', el => {
        const r = el.getBoundingClientRect();
        return { title: el.querySelector('h2')?.textContent, quote_contains_source: el.textContent.includes('supports supervised and unsupervised learning'),
          fits: r.left >= 0 && r.top >= 0 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1 };
      });
      check(name + '_citation_opens_matching_quote', modal.title === '05_scikit_getting_started.txt' && modal.quote_contains_source);
      check(name + '_citation_modal_fits_viewport', modal.fits);
      await page.screenshot({ path: path.join(output, name + '_modal.png') });
      await page.keyboard.press('Escape');
      await page.waitForSelector('[role="dialog"]', { hidden: true });
      await page.$$eval(selector + ' button[title]', buttons => buttons.find(b => b.querySelector('.lucide-file-text')).click());
      await page.waitForFunction(() => Array.from(document.querySelectorAll('[data-radix-popper-content-wrapper]')).some(el => el.textContent.includes('05_scikit_getting_started.txt')));
      await new Promise(resolve => setTimeout(resolve, 300));
      const popover = await page.evaluate(() => {
        const el = Array.from(document.querySelectorAll('[data-radix-popper-content-wrapper]')).find(e => e.textContent.includes('05_scikit_getting_started.txt'));
        const r = el.getBoundingClientRect();
        return { width: r.width, fits: r.left >= -1 && r.top >= -1 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1 };
      });
      check(name + '_source_popover_fits_viewport', popover.fits);
      await page.screenshot({ path: path.join(output, name + '_sources.png') });
      result.views.push({ name, layout, messages, modal, popover });
      await page.keyboard.press('Escape');
    }
  }
  if (!layoutOnly) {
  unusedSourceFixture = true;
  for (const [device, width, height] of [['desktop', 1440, 900], ['narrow', 320, 640]]) {
    await page.setViewport({ width, height });
    await page.evaluate(() => { for (const key of Object.keys(localStorage)) if (key.startsWith('messages_')) localStorage.removeItem(key); });
    await page.goto(url, { waitUntil: 'networkidle2' });
    const target = summary.results.find(row => row.case_id === 'selected_source');
    const selector = '#message-' + target.reload.message_id;
    await page.waitForSelector(selector + ' .chat-markdown', { visible: true });
    const fixture = await page.$eval(selector, el => ({
      same_claims: el.textContent.includes('scikit-learn') && el.textContent.includes('supervised learning'),
      inline: el.querySelectorAll('.chat-markdown button[aria-label]').length,
      footer: el.querySelectorAll('button[title] .lucide-file-text').length,
    }));
    check(device + '_unused_source_retains_claim_text', fixture.same_claims && result.unused_source_fixture?.source_count > 0);
    check(device + '_unused_source_has_no_inline_or_footer', fixture.inline === 0 && fixture.footer === 0);
    await page.$eval(selector, el => el.scrollIntoView({ block: 'center' }));
    await new Promise(resolve => setTimeout(resolve, 300));
    await page.screenshot({ path: path.join(output, device + '_labelled_unused_source.png') });
  }
  }
} catch (error) {
  result.error_type = error.name;
  result.error_message = String(error.message).slice(0, 500);
  if (page) await page.screenshot({ path: path.join(output, 'failure.png') }).catch(() => {});
  console.log('chat source browser stopped', error.name);
} finally {
  if (browser) await browser.close();
  result.source_after = await fingerprint();
  result.layout_only = layoutOnly;
  result.passed = !result.error_type && result.views.length === (layoutOnly ? 1 : 20) && result.source_before === result.source_after && !result.errors.length && !result.blocked_writes.length && result.checks.every(c => c.passed);
  const serialized = JSON.stringify(result, null, 2);
  if (secrets.some(secret => secret && serialized.includes(secret))) throw new Error('Secret evidence guard');
  await writeFile(path.join(output, 'probe.json'), serialized + '\n');
}
process.exitCode = result.passed ? 0 : 1;
