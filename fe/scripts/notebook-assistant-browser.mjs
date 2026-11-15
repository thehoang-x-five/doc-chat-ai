// Isolated component probe: real providers/renderers/transport, explicit fetch/SSE doubles.
// Reuses an existing Vite server. Does not exercise BlockNote, real auth, DB or models.
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const origin = process.env.FE_TEST_ORIGIN || 'http://127.0.0.1:5174';
const modulePath = process.env.PUPPETEER_MODULE || path.join(process.env.LOCALAPPDATA || '', 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js');
const output = path.join(root, 'test-results', `notebook-assistant-${new Date().toISOString().replaceAll(':', '-')}`);
const source = await fetch(`${origin}/src/components/notebook/NoteCompanion.tsx`, { signal: AbortSignal.timeout(5000) }).then(response => response.text());
assert.ok(source.includes('streamNotebookAssistant'), 'Existing server must serve current source; do not rebuild or start a server for this probe.');
const reactUrl = source.match(/from\s+"([^"]*\/react\.js[^\"]*)"/)?.[1];
const queryUrl = source.match(/from\s+"([^"]*react-query[^\"]*)"/)?.[1];
assert.ok(reactUrl && queryUrl, 'Expected Vite-transformed dependency URLs');
const imported = (code, pathname) => [...code.matchAll(/from\s+"([^"]+)"/g)].map(match => match[1]).find(url => new URL(url, origin).pathname === pathname);
const authUrl = imported(source, '/src/lib/auth.tsx');
const workspaceUrl = imported(source, '/src/components/workspace/WorkspaceContext.tsx');
const authSource = await fetch(new URL(authUrl, origin)).then(response => response.text());
const authStoreUrl = imported(authSource, '/src/lib/authStore.ts');
const { puppeteer } = await import(pathToFileURL(modulePath).href);
const browser = await puppeteer.launch({ executablePath: process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
const result = { scope: 'Isolated NoteCompanion component with real context providers, MessageContent and apiClient; explicit in-memory API/SSE doubles, not live auth/DB/provider or BlockNote acceptance.', checks: [], errors: [], unexpected: [] };
const uid = '10000000-0000-4000-8000-000000000001';
const ws = '20000000-0000-4000-8000-000000000001';
const workspaceTwo = '20000000-0000-4000-8000-000000000002';
const harness = `
import React from ${JSON.stringify(reactUrl)};
import ReactDOM from '/node_modules/.vite/deps/react-dom_client.js';
import { QueryClient, QueryClientProvider } from ${JSON.stringify(queryUrl)};
import { AuthProvider } from ${JSON.stringify(authUrl)};
import { useAuthStore } from ${JSON.stringify(authStoreUrl)};
import { WorkspaceProvider } from ${JSON.stringify(workspaceUrl)};
import { I18nProvider } from '/src/lib/i18n/index.tsx';
import { advanceSession } from '/src/lib/sessionScope.ts';
import { NoteCompanion } from '/src/components/notebook/NoteCompanion.tsx';
import '/src/index.css';
import '/src/workspace.css';
import '/src/components/notebook/notebook.css';
const h = React.createElement;
const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
function Harness() {
  const [, rerender] = React.useReducer(value => value + 1, 0);
  const [markdown, setMarkdown] = React.useState('# Source page\\n\\nOriginal text.');
  const [pageKey, setPageKey] = React.useState('note-1');
  const [mounted, setMounted] = React.useState(true);
  window.probe = { setMarkdown, setPageKey, setMounted, switchPrincipal() { advanceSession(); window.fixture.principal = 'other'; useAuthStore.setState({ user: { ...useAuthStore.getState().user, id: '10000000-0000-4000-8000-000000000002' } }); }, switchSession() { advanceSession(); rerender(); }, switchWorkspace(id) { localStorage.setItem('currentWorkspaceId', id); window.dispatchEvent(new Event('workspace-changed')); } };
  return h('main', { className: 'workspace-main notebook-console', style: { height: '100dvh' } },
    h('div', { className: 'note-writing-workspace', style: { display: 'flex', height: '100%' } },
      h('div', { className: 'note-writing-main' }, h('header', { className: 'notebook-shelf-header' }, 'Notebook'), h('textarea', { 'data-probe-page': true, value: markdown, onChange: event => setMarkdown(event.target.value), style: { flex: 1, minWidth: 0 } })),
      mounted && h(NoteCompanion, { markdown, selection: 'Original text.', pageKey, disabled: false, onClose: () => setMounted(false), onInsert: text => { window.fixture.insertions.push(text); setMarkdown(value => value + '\\n\\n' + text); } })));
}
ReactDOM.createRoot(document.getElementById('root')).render(h(QueryClientProvider, { client }, h(AuthProvider, null, h(I18nProvider, null, h(WorkspaceProvider, null, h(Harness))))));
`;
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); console.log(`${passed ? 'PASS' : 'FAIL'} ${name}`); assert.ok(passed, name); };
let page;
try {
  await mkdir(output, { recursive: true });
  page = await browser.newPage();
  page.on('pageerror', error => result.errors.push(error.message));
  page.on('console', message => { if (message.type() === 'error') result.errors.push(message.text()); });
  page.on('response', response => { if (response.status() >= 400) result.errors.push(`HTTP ${response.status()} ${response.url()}`); });
  await page.setRequestInterception(true);
  page.on('request', request => {
    const url = new URL(request.url());
    if (url.pathname === '/src/main.tsx') return void request.respond({ status: 200, contentType: 'application/javascript', body: harness });
    if (url.pathname.startsWith('/api/') || (url.origin !== origin && !['data:', 'blob:'].includes(url.protocol))) {
      result.unexpected.push(request.url()); return void request.abort();
    }
    void request.continue();
  });
  await page.evaluateOnNewDocument(({ uid, ws, workspaceTwo }) => {
    localStorage.setItem('accessToken', 'fixture-only-not-a-credential');
    localStorage.setItem('ocr_ink_language', 'en');
    localStorage.setItem('currentWorkspaceId', ws);
    const f = window.fixture = { mode: 'normal', principal: uid, requests: [], insertions: [], aborts: 0, reads: 0, threads: {}, unexpected: [], getFailure: false, resetConflict: false };
    const originalFetch = window.fetch.bind(window);
    const json = (data, status = 200) => new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } });
    const hash = async value => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(value)))].map(byte => byte.toString(16).padStart(2, '0')).join('');
    window.fetch = async (input, options = {}) => {
      const url = new URL(typeof input === 'string' ? input : input.url || input, location.origin);
      if (!url.pathname.startsWith('/api/')) return originalFetch(input, options);
      options.signal?.throwIfAborted();
      const method = options.method || 'GET';
      const match = url.pathname.match(/^\/api\/v1\/study\/notebook-assistant\/([^/]+)(\/stream)?$/);
      if (match) {
        const body = options.body ? JSON.parse(options.body) : null;
        const workspace = body?.workspace_id || url.searchParams.get('workspace_id');
        const pageKey = decodeURIComponent(match[1]);
        const key = JSON.stringify([f.principal, workspace, pageKey]);
        const thread = f.threads[key] ||= { page_key: pageKey, revision: 0, messages: [] };
        f.requests.push({ method, pageKey, workspace, body, expected: url.searchParams.get('expected_revision') });
        if (method === 'GET') {
          f.reads++;
          if (f.getFailure) return json({ detail: 'History offline fixture' }, 503);
          return json(thread);
        }
        if (method === 'DELETE') {
          if (f.resetConflict) { thread.revision++; return json({ detail: 'Revision conflict fixture' }, 409); }
          if (Number(url.searchParams.get('expected_revision')) !== thread.revision) return json({ detail: 'Revision conflict' }, 409);
          thread.revision++; thread.messages = []; return json(thread);
        }
        if (body.expected_revision !== thread.revision || f.mode === 'conflict') return json({ detail: 'Revision conflict fixture' }, 409);
        const mode = f.mode;
        const answer = `Answer ${thread.revision + 1}: **completed** response.`;
        const digest = await hash(body.page_content);
        let timer, closed = false;
        const encoder = new TextEncoder();
        return new Response(new ReadableStream({
          start(controller) {
            const event = (name, data) => controller.enqueue(encoder.encode(`event: ${name}\ndata: ${JSON.stringify(data)}\n\n`));
            const abort = () => { if (!closed) { closed = true; f.aborts++; clearTimeout(timer); controller.error(new DOMException('Cancelled locally', 'AbortError')); } };
            options.signal?.addEventListener('abort', abort, { once: true });
            if (options.signal?.aborted) { abort(); return; }
            event('progress', { step: 'notebook', progress: 0, message: 'Processing fixture' });
            event('metadata', { runtime_version: 'fixture:v1' });
            timer = setTimeout(() => {
              if (closed) return;
              if (mode === 'error') event('error', { code: 'MODEL_ERROR', message: 'Provider failure fixture' });
              else {
                event('token', { content: answer, index: 0 });
                if (!['eof', 'done-only'].includes(mode)) {
                  thread.revision++;
                  const userId = crypto.randomUUID(), id = crypto.randomUUID();
                  const common = { page_hash: digest, created_at: new Date().toISOString() };
                  thread.messages.push({ id: userId, role: 'user', content: body.question, model: null, provider: null, ...common }, { id, role: 'assistant', content: answer, model: 'fixture-model', provider: 'fixture-provider', ...common });
                  thread.messages = thread.messages.slice(-40);
                  event('saved', { message_id: id, user_message_id: userId, revision: thread.revision, page_hash: digest });
                }
                if (mode !== 'eof' && mode !== 'saved-only') event('done', { total_time_ms: 10 });
              }
              closed = true; options.signal?.removeEventListener('abort', abort); controller.close();
            }, mode === 'slow' ? 3000 : 80);
          },
        }), { headers: { 'Content-Type': 'text/event-stream' } });
      }
      if (url.pathname === '/api/v1/auth/me') return json({ id: uid, email: 'fixture@example.invalid', full_name: 'Fixture', role_global: 'user' });
      if (url.pathname === '/api/v1/workspaces') return json({ workspaces: [{ id: ws, name: 'Fixture one', owner_id: uid }, { id: workspaceTwo, name: 'Fixture two', owner_id: uid }], total: 2 });
      if (url.pathname === '/api/v1/documents') return json({ documents: [], total: 0 });
      if (url.pathname === '/api/v1/preferences') return json({ revision: 0, display: { text_size: 14, line_spacing: 'normal', code_wrap: false, code_line_numbers: false }, reminders: { enabled: false } });
      if (url.pathname === '/api/v1/models') return json({ models: [{ id: 'fixture-model', name: 'Fixture model', provider: 'fixture-provider', type: 'text', available: true }, { id: 'disabled-model', name: 'Disabled model with a long descriptive name and upstream identifier for responsive wrapping', provider: 'fixture-provider', type: 'text', available: false }], total: 2 });
      f.unexpected.push({ method, path: url.pathname });
      return json({ detail: 'Unexpected API blocked by notebook probe' }, 500);
    };
  }, { uid, ws, workspaceTwo });
  await page.setViewport({ width: 1440, height: 960 });
  await page.goto(origin, { waitUntil: 'networkidle0', timeout: 60000 });
  await page.waitForSelector('.note-companion-actions button:not(:disabled)');
  check('all_16_study_actions_unchanged', await page.$$eval('[data-note-study-task]', nodes => nodes.length === 16));
  const posts = () => page.evaluate(() => fixture.requests.filter(item => item.method === 'POST').length);
  const send = async question => {
    await page.$eval('.note-companion-composer textarea', (el, value) => {
      Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(el, value);
      el.dispatchEvent(new Event('input', { bubbles: true }));
    }, question);
    await page.click('.note-companion-composer button[type=submit]');
  };
  const idle = () => page.waitForFunction(() => document.querySelector('.note-companion-scroll')?.getAttribute('aria-busy') === 'false');
  await page.click('[aria-label="Model and language"]');
  await page.click('[aria-labelledby="note-assistant-model-label"]');
  await page.waitForSelector('[role=option]');
  check('unavailable_model_disabled', await page.$$eval('[role=option]', nodes => nodes.some(el => el.textContent.includes('Disabled model') && el.hasAttribute('data-disabled'))));
  await page.waitForFunction(() => document.activeElement?.getAttribute('role') === 'option');
  await page.keyboard.press('ArrowDown');
  await page.waitForFunction(() => document.activeElement?.textContent.includes('Fixture model'));
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => document.querySelector('[aria-labelledby="note-assistant-model-label"]')?.textContent.includes('Fixture model'));
  check('manual_model_keyboard_selection', true);
  await page.click('[aria-labelledby="note-assistant-model-label"]');
  await page.waitForFunction(() => document.activeElement?.getAttribute('role') === 'option');
  await page.click('[role=option]:first-child');
  await page.waitForFunction(() => document.querySelector('[aria-labelledby="note-assistant-model-label"]')?.textContent.includes('Auto'));
  await page.click('[aria-labelledby="note-assistant-model-label"]');
  await page.waitForFunction(() => document.activeElement?.getAttribute('role') === 'option');
  check('manual_model_pointer_hit_target', await page.$eval('[role=option]:nth-child(2)', el => { const box = el.getBoundingClientRect(); return el.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2)); }));
  await page.click('[role=option]:nth-child(2)');
  await page.waitForFunction(() => document.querySelector('[aria-labelledby="note-assistant-model-label"]')?.textContent.includes('Fixture model'));
  await page.click('[aria-labelledby="note-assistant-language-label"]');
  await page.waitForFunction(() => document.activeElement?.getAttribute('role') === 'option');
  await page.click('[role=option]:first-child');
  await page.waitForFunction(() => document.querySelector('[aria-labelledby="note-assistant-language-label"]')?.textContent.includes('Tiếng Việt'));
  await page.keyboard.press('Escape');
  await send('First question'); await idle();
  check('explicit_model_language_context_and_revision', await page.evaluate(() => {
    const body = fixture.requests.find(item => item.method === 'POST').body;
    return body.model === 'fixture-model' && body.output_language === 'vi' && body.selection === 'Original text.' && body.page_content.includes('Original text.') && body.expected_revision === 0 && Boolean(body.idempotency_key);
  }));
  await send('Follow up'); await idle();
  check('followup_uses_advanced_revision_and_no_client_history', await page.evaluate(() => { const p = fixture.requests.filter(item => item.method === 'POST'); return p.length === 2 && p[1].body.expected_revision === 1 && !('messages' in p[1].body) && p[0].body.idempotency_key !== p[1].body.idempotency_key; }));
  check('no_automatic_insertion', await page.evaluate(() => fixture.insertions.length === 0));
  await page.evaluate(() => probe.setMounted(false)); await page.waitForSelector('[data-note-companion]', { hidden: true });
  await page.evaluate(() => probe.setMounted(true)); await idle();
  check('remount_loads_persisted_history_without_resubmission', await page.$$eval('[data-note-message]', nodes => nodes.length === 4) && await posts() === 2);
  await page.click('.note-companion-reply-actions button:first-child');
  check('unchanged_restored_hash_inserts_without_confirmation', !await page.$('[role=alertdialog]') && await page.evaluate(() => fixture.insertions.length === 1));
  await page.evaluate(() => probe.setMarkdown('Changed page'));
  await (await page.$$('.note-companion-reply-actions button:first-child')).at(-1).click();
  await page.waitForSelector('[role=alertdialog]');
  check('changed_page_requires_confirmation', await page.evaluate(() => fixture.insertions.length === 1));
  await page.click('[role=alertdialog] button:last-child');
  await page.waitForSelector('[role=alertdialog]', { hidden: true });
  check('explicit_confirm_inserts_once', await page.evaluate(() => fixture.insertions.length === 2));
  for (const width of [1440, 390, 320]) {
    await page.setViewport({ width, height: 844 });
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    const geometry = await page.$eval('[data-note-companion]', el => {
      const box = el.getBoundingClientRect(), header = el.querySelector('header');
      return box.left >= 0 && box.right <= innerWidth + 1 && box.bottom <= innerHeight + 1 && el.scrollWidth <= el.clientWidth + 1 && header.offsetHeight === 52 && getComputedStyle(header.querySelector('h2')).fontSize === '14px';
    });
    check(`compact_pane_fits_${width}`, geometry);
    await page.screenshot({ path: path.join(output, `notebook-assistant-${width}.png`) });
    if (width === 1440 || width === 320) {
      await page.click('[aria-label="Model and language"]');
      await page.click('[aria-labelledby="note-assistant-model-label"]');
      await page.waitForFunction(() => document.activeElement?.getAttribute('role') === 'option');
      check(`model_option_viewport_fits_${width}`, await page.$eval('.note-assistant-options', el => { const box = el.getBoundingClientRect(); return box.left >= 0 && box.right <= innerWidth + 1 && box.top >= 0 && box.bottom <= innerHeight + 1 && el.scrollWidth <= el.clientWidth + 1; }));
      await page.screenshot({ path: path.join(output, `notebook-assistant-model-${width}.png`) });
      await page.keyboard.press('Escape'); await page.keyboard.press('Escape');
    }
  }
  await page.setViewport({ width: 1440, height: 960 });
  for (const mode of ['error', 'eof', 'done-only', 'conflict']) {
    await page.evaluate(mode => { fixture.mode = mode; }, mode);
    const before = await posts();
    await send(`Retain ${mode}`); await idle();
    check(`${mode}_retains_input_and_does_not_resubmit`, await page.$eval('.note-companion-composer textarea', (el, expected) => el.value === expected, `Retain ${mode}`) && await posts() === before + 1);
    check(`${mode}_partial_not_insertable`, !await page.$('[data-note-pending]'));
  }
  await page.evaluate(() => { fixture.mode = 'slow'; });
  await send('Cancelled question');
  await page.waitForSelector('[aria-label="Stop waiting (local cancellation)"]');
  await page.click('[aria-label="Stop waiting (local cancellation)"]'); await idle();
  check('stop_aborts_fetch_reloads_history_and_preserves_question', await page.evaluate(() => fixture.aborts > 0) && await page.$eval('.note-companion-composer textarea', el => el.value === 'Cancelled question') && await page.$eval('.note-assistant-error', el => el.textContent.includes('Provider execution may continue')));
  await page.evaluate(() => { fixture.resetConflict = true; });
  await page.click('[aria-label="New conversation"]');
  await page.click('.note-assistant-confirm-actions button:last-child'); await idle();
  check('reset_conflict_reloads_without_erasing_history', await page.$$eval('[data-note-message]', nodes => nodes.length === 4));
  await page.evaluate(() => { fixture.resetConflict = false; });
  await page.click('[aria-label="New conversation"]');
  await page.click('.note-assistant-confirm-actions button:last-child'); await idle();
  check('reset_uses_CAS_and_server_response', await page.$$eval('[data-note-message]', nodes => nodes.length === 0) && await page.evaluate(() => fixture.requests.filter(item => item.method === 'DELETE').every(item => item.expected !== null)));
  await page.evaluate(() => { fixture.getFailure = true; probe.setPageKey('note-2'); }); await idle();
  check('history_error_has_retry_and_blocks_send', await page.$eval('.note-companion-composer button[type=submit]', el => el.disabled) && Boolean(await page.$('.note-assistant-error button')));
  await page.evaluate(() => { fixture.getFailure = false; });
  await page.click('.note-assistant-error button'); await idle();
  check('history_retry_restores_ready_state', Boolean(await page.$('.note-companion-actions button:not(:disabled)')));
  for (const boundary of ['page', 'workspace', 'principal', 'session', 'unmount']) {
    await page.evaluate(() => { fixture.mode = 'slow'; });
    const before = await page.evaluate(() => fixture.aborts);
    await send(`Late ${boundary}`);
    await page.waitForSelector('[aria-label="Stop waiting (local cancellation)"]');
    await page.evaluate(({ boundary, workspaceTwo }) => {
      if (boundary === 'page') probe.setPageKey('note-3');
      if (boundary === 'workspace') probe.switchWorkspace(workspaceTwo);
      if (boundary === 'principal') probe.switchPrincipal();
      if (boundary === 'session') probe.switchSession();
      if (boundary === 'unmount') probe.setMounted(false);
    }, { boundary, workspaceTwo });
    if (boundary !== 'unmount') await idle();
    else await page.waitForSelector('[data-note-companion]', { hidden: true });
    check(`${boundary}_fences_and_aborts_inflight_request`, await page.evaluate(before => fixture.aborts > before, before) && !await page.$('[data-note-pending]'));
  }
  check('no_private_history_in_localStorage', await page.evaluate(() => !Object.values(localStorage).some(value => value.includes('First question') || value.includes('Follow up') || value.includes('completed response'))));
  check('no_unexpected_API_or_browser_errors', result.errors.length === 0 && result.unexpected.length === 0 && await page.evaluate(() => fixture.unexpected.length === 0));
} catch (error) {
  result.failure = error.stack; process.exitCode = 1;
  if (page) result.debug = await page.evaluate(() => ({ html: document.body.innerHTML, requests: window.fixture?.requests, unexpected: window.fixture?.unexpected })).catch(() => null);
  if (page) await page.screenshot({ path: path.join(output, 'failure.png') }).catch(() => {});
  console.error(error.message);
} finally {
  await writeFile(path.join(output, 'result.json'), JSON.stringify(result, null, 2));
  await browser.close();
  console.log(`Receipt: ${output}`);
}
