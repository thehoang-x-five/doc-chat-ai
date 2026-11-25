// Isolated component probe: real providers/renderers/transport, explicit fetch/SSE doubles.
// Reuses Vite; exercises the real BlockNote editor with explicit API doubles, not auth/DB/models.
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
const filesSource = await fetch(`${origin}/src/components/chat/GeneratedFilesPanel.tsx`).then(response => response.text());
const routerUrl = filesSource.match(/from\s+"([^"]*react-router-dom[^\"]*)"/)?.[1];
assert.ok(routerUrl, 'Files source navigation uses the same Router as the real application');
const { puppeteer } = await import(pathToFileURL(modulePath).href);
const browser = await puppeteer.launch({ executablePath: process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
const result = { scope: 'Isolated NoteCompanion and BlockNote editor with real context providers, MessageContent and apiClient; explicit API/SSE doubles, not live auth/DB/provider acceptance.', checks: [], errors: [], unexpected: [] };
const uid = '10000000-0000-4000-8000-000000000001';
const ws = '20000000-0000-4000-8000-000000000001';
const workspaceTwo = '20000000-0000-4000-8000-000000000002';
const harness = `
import React from ${JSON.stringify(reactUrl)};
import ReactDOM from '/node_modules/.vite/deps/react-dom_client.js';
import { QueryClient, QueryClientProvider } from ${JSON.stringify(queryUrl)};
import { MemoryRouter } from ${JSON.stringify(routerUrl)};
import { AuthProvider } from ${JSON.stringify(authUrl)};
import { useAuthStore } from ${JSON.stringify(authStoreUrl)};
import { WorkspaceProvider } from ${JSON.stringify(workspaceUrl)};
import { I18nProvider } from '/src/lib/i18n/index.tsx';
import { advanceSession } from '/src/lib/sessionScope.ts';
import { NoteCompanion } from '/src/components/notebook/NoteCompanion.tsx';
import NotePageEditor from '/src/components/notebook/NotePageEditor.tsx';
import '/src/index.css';
import '/src/workspace.css';
import '/src/components/notebook/notebook.css';
const h = React.createElement;
const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
function Harness() {
  const [, rerender] = React.useReducer(value => value + 1, 0);
  const [markdown, setMarkdown] = React.useState('# Source page\\n\\nOriginal text.');
  const [savedMarkdown, setSavedMarkdown] = React.useState('# Source page\\n\\nOriginal text.');
  const [editorRevision, setEditorRevision] = React.useState(0);
  const [selection, setSelection] = React.useState('Original text.');
  const [applying, setApplying] = React.useState(false);
  const [pageKey, setPageKey] = React.useState('note-1');
  const [mounted, setMounted] = React.useState(true);
  window.probe = { setMarkdown, setPageKey, setMounted, setSelection, markSaved(value) { setMarkdown(value); setSavedMarkdown(value); window.fixture.savedPage = value; setEditorRevision(value => value + 1); }, switchPrincipal() { advanceSession(); window.fixture.principal = 'other'; useAuthStore.setState({ user: { ...useAuthStore.getState().user, id: '10000000-0000-4000-8000-000000000002' } }); }, switchSession() { advanceSession(); rerender(); }, switchWorkspace(id) { localStorage.setItem('currentWorkspaceId', id); window.dispatchEvent(new Event('workspace-changed')); } };
  return h('main', { className: 'workspace-main notebook-console', style: { height: '100dvh' } },
    h('div', { className: 'note-writing-workspace', style: { display: 'flex', height: '100%' } },
      h('div', { className: 'note-writing-main' }, h('header', { className: 'notebook-shelf-header' }, 'Notebook'), h('div', { className: 'note-writing-scroll' }, h(NotePageEditor, { key: editorRevision, initialMarkdown: markdown, disabled: applying, onChange: setMarkdown }))),
      mounted && h(NoteCompanion, { markdown, savedMarkdown, selection, pageKey, disabled: applying, onPageApplying: setApplying,
        onPageApplied(before, after) { if (markdown !== before) throw new Error('Fixture draft changed'); window.fixture.applications.push(after); setMarkdown(after); setSavedMarkdown(after); setEditorRevision(value => value + 1); },
        onClose: () => setMounted(false), onInsert: text => { window.fixture.insertions.push(text); setMarkdown(value => value + '\\n\\n' + text); } })));
}
ReactDOM.createRoot(document.getElementById('root')).render(h(MemoryRouter, null, h(QueryClientProvider, { client }, h(AuthProvider, null, h(I18nProvider, null, h(WorkspaceProvider, null, h(Harness)))))));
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
    const f = window.fixture = { mode: 'normal', principal: uid, requests: [], fileReads: [], insertions: [], aborts: 0, reads: 0, threads: {}, unexpected: [], getFailure: false, resetConflict: false,
      catalogs: {}, proposals: {}, threadRequests: [], proposalRequests: [], applications: [], savedPage: '# Source page\n\nOriginal text.' };
    const originalFetch = window.fetch.bind(window);
    const json = (data, status = 200) => new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } });
    const hash = async value => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(value)))].map(byte => byte.toString(16).padStart(2, '0')).join('');
    window.fetch = async (input, options = {}) => {
      const url = new URL(typeof input === 'string' ? input : input.url || input, location.origin);
      if (!url.pathname.startsWith('/api/')) return originalFetch(input, options);
      options.signal?.throwIfAborted();
      const method = options.method || 'GET';
      if (url.pathname === '/api/v1/study/files' && method === 'GET') { f.fileReads.push(Object.fromEntries(url.searchParams)); return json({ items: [], next_offset: null }); }
      const workspaceRoute = url.pathname.match(/^\/api\/v1\/study\/notebook-assistant\/([^/]+)\/(threads|proposals)(?:\/([^/]+)\/resolve)?$/);
      if (workspaceRoute) {
        const body = options.body ? JSON.parse(options.body) : null;
        const pageKey = decodeURIComponent(workspaceRoute[1]);
        const workspace = body?.workspace_id || url.searchParams.get('workspace_id');
        const key = JSON.stringify([f.principal, workspace, pageKey]);
        if (workspaceRoute[2] === 'threads') {
          f.threadRequests.push({ method, pageKey, body });
          const catalog = f.catalogs[key] ||= [];
          if (method === 'GET') return json({ page_key: pageKey, items: catalog, next_offset: null });
          const previous = catalog.find(item => item.fixture_key === body.idempotency_key);
          if (previous) return json(previous);
          const row = { id: crypto.randomUUID(), title: body.title, is_default: false, revision: 0, created_at: new Date().toISOString(), updated_at: new Date().toISOString(), fixture_key: body.idempotency_key };
          catalog.push(row); return json(row);
        }
        const threadId = body?.thread_id || url.searchParams.get('thread_id');
        const threadKey = threadId ? JSON.stringify([f.principal, workspace, pageKey, threadId]) : key;
        const proposals = f.proposals[threadKey] ||= [];
        f.proposalRequests.push({ method, body, pageKey, proposalId: workspaceRoute[3] });
        if (method === 'GET') return json({ items: [...proposals].reverse(), next_offset: null });
        if (workspaceRoute[3]) {
          const row = Object.values(f.proposals).flat().find(item => item.id === workspaceRoute[3]);
          if (!row) return json({ detail: 'Proposal missing fixture' }, 404);
          if (body.decision === 'reject') { row.status = 'rejected'; return json({ proposal: { id: row.id, status: row.status } }); }
          if (await hash(f.savedPage) !== row.base_hash || body.expected_page_hash !== row.base_hash) return json({ detail: 'Page changed; proposal was not applied' }, 409);
          const chars = Array.from(f.savedPage);
          if (row.operation !== 'comment') f.savedPage = chars.slice(0, row.start).join('') + (row.operation === 'delete' ? '' : row.replacement) + chars.slice(row.end).join('');
          row.status = 'accepted'; row.result_hash = await hash(f.savedPage);
          return json({ proposal: row, page_content: f.savedPage, page_hash: row.result_hash });
        }
        const answer = f.threads[threadKey]?.messages.find(message => message.id === body.message_id && message.role === 'assistant');
        if (!answer || await hash(f.savedPage) !== body.page_hash || answer.page_hash !== body.page_hash) return json({ detail: 'Page changed since answer' }, 409);
        const chars = Array.from(f.savedPage);
        const row = { id: crypto.randomUUID(), message_id: answer.id, thread_id: threadId, operation: body.operation,
          base_hash: body.page_hash, start: body.start, end: body.end, original: chars.slice(body.start, body.end).join(''),
          replacement: body.operation === 'delete' ? '' : answer.content, status: 'pending', anchor_version: 'page-codepoint:v1' };
        proposals.push(row); return json(row);
      }
      const match = url.pathname.match(/^\/api\/v1\/study\/notebook-assistant\/([^/]+)(\/stream)?$/);
      if (match) {
        const body = options.body ? JSON.parse(options.body) : null;
        const workspace = body?.workspace_id || url.searchParams.get('workspace_id');
        const pageKey = decodeURIComponent(match[1]);
        const threadId = body?.thread_id || url.searchParams.get('thread_id');
        const key = threadId ? JSON.stringify([f.principal, workspace, pageKey, threadId]) : JSON.stringify([f.principal, workspace, pageKey]);
        const thread = f.threads[key] ||= { page_key: pageKey, thread_id: threadId, revision: 0, messages: [] };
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
        const citations = body.has_image ? [{ evidence_id: crypto.randomUUID(), modality: 'image', origin: 'image',
          document_title: 'User attached image', display_index: 1, chunk_id: null, document_id: null,
          quote: 'Synthetic visible observation, not a live Vision result.' }] : body.document_ids?.length ? [{ chunk_id: '30000000-0000-4000-8000-000000000001',
          document_id: body.document_ids[0], document_title: 'Reference fixture.json', display_index: 1,
          quote: 'Explicit source fixture, not real evidence.' }] : [];
        const answer = `Answer ${thread.revision + 1}: **completed** response.${citations.length ? ' [1]' : ''}`;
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
                  thread.messages.push({ id: userId, role: 'user', content: body.question,
                    attached_image: body.has_image ? `data:${body.image_mime_type};base64,${body.image_data}` : null,
                    model: null, provider: null, ...common }, { id, role: 'assistant', content: answer, citations, model: 'fixture-model', provider: 'fixture-provider', ...common });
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
      if (url.pathname === '/api/v1/documents') return json({ documents: [
        { id: '30000000-0000-4000-8000-000000000002', workspace_id: ws, title: 'Reference fixture.json', status: 'READY_ENRICHED' },
        { id: '30000000-0000-4000-8000-000000000003', workspace_id: ws, title: 'Archived fixture', status: 'ARCHIVED' }], total: 2 });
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
  check('header_has_one_new_thread_and_no_duplicate_reset_or_counter', await page.$$eval('.note-companion > div > header', nodes => nodes.length === 1 && nodes[0].querySelectorAll('[data-note-thread-new]').length === 1 && !nodes[0].querySelector('[aria-label="Reset this conversation"]') && !nodes[0].querySelector('[data-note-files]')));
  check('healthy_thread_toolbar_has_only_selector', await page.$$eval('[data-note-thread-toolbar] > button', nodes => nodes.length === 1));
  const openConversationMenu = async () => {
    await page.waitForSelector('[role=alertdialog]', { hidden: true });
    await page.waitForSelector('[role=menu]', { hidden: true });
    await page.click('[data-note-menu]');
    await page.waitForSelector('[role=menu][data-state=open]', { visible: true });
  };
  await openConversationMenu();
  await page.click('[data-note-files]'); await page.waitForSelector('[data-chat-panel=files]');
  await page.waitForFunction(() => fixture.fileReads.length === 1);
  check('notebook_files_are_page_scoped_without_model_call', await page.evaluate(() => fixture.fileReads[0].page_key === 'note-1' && fixture.fileReads[0].workspace_id === fixture.requests[0].workspace && fixture.requests.every(request => request.method === 'GET')));
  await page.click('[data-file-type]'); await page.waitForSelector('[data-file-type-option=docx]');
  check('notebook_file_filter_has_eight_formats_not_workspace_images', await page.$$eval('[data-file-type-option]', nodes => ['all', 'md', 'txt', 'csv', 'json', 'pdf', 'docx', 'xlsx', 'pptx'].every(value => nodes.some(node => node.dataset.fileTypeOption === value)) && nodes.length === 9) && !await page.$('[data-file-type-option=image]'));
  await page.keyboard.press('Escape'); await page.waitForSelector('[role=listbox]', { hidden: true });
  await page.click('[data-chat-panel=files] [aria-label=Close]'); await page.waitForSelector('[data-chat-panel=files]', { hidden: true });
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
  await page.waitForSelector('[role=option]', { hidden: true });
  await page.keyboard.press('Escape');
  await page.waitForFunction(() => document.querySelector('[aria-label="Model and language"]')?.getAttribute('aria-expanded') === 'false');
  await page.waitForSelector('.note-assistant-popover', { hidden: true });
  await page.click('[aria-label="Reference sources"]');
  await page.waitForSelector('fieldset input[type=checkbox]');
  check('only_ready_sources_are_selectable', await page.$$eval('fieldset input[type=checkbox]', nodes => nodes.length === 1));
  await page.click('fieldset input[type=checkbox]');
  await page.keyboard.press('Escape');
  await send('First question'); await idle();
  check('explicit_source_selection_sent', await page.evaluate(() => fixture.requests.find(item => item.method === 'POST').body.document_ids?.[0] === '30000000-0000-4000-8000-000000000002'));
  check('saved_citation_renders_after_authoritative_history_reload', Boolean(await page.$('[data-note-message] button[aria-label*="1"]')));
  check('reply_actions_are_accessible_icon_only_28px', await page.$$eval('.note-companion-reply-actions button', nodes =>
    nodes.length === 4 && nodes.every(node => !node.textContent.trim() && node.title && node.getAttribute('aria-label')
      && node.getBoundingClientRect().width === 28 && node.getBoundingClientRect().height === 28)));
  for (const width of [1440, 390, 320]) {
    await page.setViewport({ width, height: 960 });
    check(`source_reply_no_horizontal_overflow_${width}`, await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.screenshot({ path: path.join(output, `source-reply-${width}.png`), fullPage: true });
  }
  await page.setViewport({ width: 1440, height: 960 });
  await page.click('[aria-label="Reference sources"]');
  await page.waitForSelector('fieldset input[type=checkbox]');
  await page.click('fieldset input[type=checkbox]');
  await page.keyboard.press('Escape');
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
    check(`composer_controls_share_one_bottom_row_${width}`, await page.$eval('.note-companion-composer', el => {
      const input = el.querySelector('textarea').getBoundingClientRect(), toolbar = el.querySelector('[data-note-composer-tools]'), row = toolbar.getBoundingClientRect();
      const buttons = [...toolbar.querySelectorAll('button')].map(button => button.getBoundingClientRect());
      return input.bottom <= row.top && buttons.length === 4 && row.right <= innerWidth && toolbar.scrollWidth <= toolbar.clientWidth + 1 && buttons.every(button => Math.abs(button.top - row.top) < 1 && button.right <= row.right && button.left >= row.left);
    }));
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
  await openConversationMenu();
  await page.click('[aria-label="Reset this conversation"]');
  await page.waitForSelector('[role=alertdialog]');
  check('reset_requires_confirmation_without_page_change', await page.evaluate(() => fixture.requests.filter(item => item.method === 'DELETE').length === 0));
  await page.click('[role=alertdialog] button:last-child'); await idle();
  check('reset_conflict_reloads_without_erasing_history', await page.$$eval('[data-note-message]', nodes => nodes.length === 4));
  await page.evaluate(() => { fixture.resetConflict = false; });
  await openConversationMenu();
  await page.click('[aria-label="Reset this conversation"]');
  await page.waitForSelector('[role=alertdialog]');
  await page.click('[role=alertdialog] button:last-child'); await idle();
  check('reset_uses_CAS_and_server_response', await page.$$eval('[data-note-message]', nodes => nodes.length === 0) && await page.evaluate(() => fixture.requests.filter(item => item.method === 'DELETE').every(item => item.expected !== null)));
  const imagePath = path.join(output, 'synthetic-white-pixel.png');
  await writeFile(imagePath, Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aKz8AAAAASUVORK5CYII=', 'base64'));
  await (await page.$('[data-note-image-input]')).uploadFile(imagePath);
  await page.waitForSelector('[data-note-image-preview]');
  check('notebook_image_preview_can_be_removed_explicitly', Boolean(await page.$('[data-note-image-preview]')));
  await page.click('[aria-label="Remove image"]');
  await page.waitForSelector('[data-note-image-preview]', { hidden: true });
  await (await page.$('[data-note-image-input]')).uploadFile(imagePath);
  await page.waitForSelector('[data-note-image-preview]');
  await page.evaluate(() => { fixture.mode = 'normal'; });
  await send('Describe the attached image'); await idle();
  check('notebook_image_sent_only_on_explicit_turn', await page.evaluate(() => {
    const request = fixture.requests.filter(row => row.method === 'POST').at(-1).body;
    return request.has_image && request.image_mime_type === 'image/png' && request.image_data.startsWith('iVBOR');
  }));
  check('notebook_saved_image_and_citation_survive_authoritative_reload', Boolean(await page.$('[data-note-message] img'))
    && Boolean(await page.$('[data-note-message] button[aria-label*="1"]')) && !await page.$('[data-note-image-preview]'));
  for (const width of [1440, 390, 320]) {
    await page.setViewport({ width, height: 960 });
    check(`notebook_image_fits_${width}`, await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    await page.screenshot({ path: path.join(output, `notebook-image-${width}.png`) });
  }
  // End-to-end review UI with the real Markdown editor, not a mocked apply callback alone.
  await page.evaluate(() => { probe.markSaved('# Source page\n\nOriginal text.'); probe.setSelection('Original text.'); });
  await send('Rewrite the selected passage'); await idle();
  await (await page.$$('[data-note-suggest]')).at(-1).click();
  await page.waitForSelector('[data-note-proposal-create]:not(:disabled)');
  await page.click('[data-note-proposal-create]');
  await page.waitForSelector('[data-note-proposal-accept]:not(:disabled)');
  check('proposal_preview_does_not_edit_saved_or_local_page', await page.evaluate(() => fixture.applications.length === 0 && fixture.savedPage === '# Source page\n\nOriginal text.')
    && await page.$eval('[data-note-editor]', el => el.textContent.includes('Original text.')));
  for (const width of [1440, 390, 320]) {
    await page.setViewport({ width, height: 960 });
    check(`proposal_preview_fits_${width}`, await page.$eval('[data-note-proposals]', el => el.scrollWidth <= el.clientWidth + 1 && document.documentElement.scrollWidth <= innerWidth));
    await page.screenshot({ path: path.join(output, `proposal-preview-${width}.png`), fullPage: true });
  }
  await page.setViewport({ width: 1440, height: 960 });
  await page.click('[data-note-proposal-accept]');
  await page.waitForFunction(() => fixture.applications.length === 1);
  await idle();
  await page.waitForFunction(() => document.querySelector('[data-note-editor]')?.textContent.includes('completed'));
  check('accepted_proposal_updates_real_blocknote_and_retains_title', await page.$eval('[data-note-editor]', el => el.textContent.includes('Source page') && el.textContent.includes('completed') && !el.textContent.includes('Original text.'))
    && await page.evaluate(() => fixture.savedPage === fixture.applications[0]));
  await page.evaluate(() => probe.setSelection('# Source page'));
  await send('Comment on the selected heading'); await idle();
  await (await page.$$('[data-note-suggest]')).at(-1).click();
  await page.click('[data-note-proposal-compose] [role=combobox]');
  await page.waitForSelector('[role=option]');
  await (await page.$$('[role=option]')).at(-1).click();
  await page.waitForSelector('[role=option]', { hidden: true });
  await page.waitForFunction(() => document.querySelector('[data-note-proposal-compose] [role=combobox]')?.textContent.includes('Comment on passage'));
  await page.click('[data-note-proposal-create]');
  await page.waitForSelector('[data-note-proposal-reject]:not(:disabled)');
  await page.click('[data-note-proposal-reject]'); await idle();
  check('reject_keeps_page_and_records_rejected_proposal', await page.evaluate(() => fixture.applications.length === 1 && Object.values(fixture.proposals).flat().some(row => row.operation === 'comment' && row.status === 'rejected')));
  await send('Prepare one more reviewed change'); await idle();
  await (await page.$$('[data-note-suggest]')).at(-1).click();
  await page.click('[data-note-proposal-create]');
  await page.waitForSelector('[data-note-proposal-accept]:not(:disabled)');
  await page.evaluate(() => { fixture.savedPage = 'Concurrent server-only edit'; });
  await page.click('[data-note-proposal-accept]'); await idle();
  await page.waitForSelector('[data-note-proposals] [role=alert]');
  check('server_page_conflict_keeps_pending_and_never_overwrites_draft', await page.evaluate(() => fixture.applications.length === 1 && fixture.savedPage === 'Concurrent server-only edit' && Object.values(fixture.proposals).flat().some(row => row.status === 'pending')));
  await page.click('[data-note-proposal-reject]'); await idle();
  await page.evaluate(() => { fixture.savedPage = fixture.applications[0]; });
  await page.click('[aria-label="Model and language"]');
  await page.click('[aria-labelledby="note-assistant-model-label"]');
  await page.waitForSelector('[role=option]');
  await page.click('[role=option]:nth-child(2)');
  await page.keyboard.press('Escape');
  const defaultCount = await page.$$eval('[data-note-message]', nodes => nodes.length);
  const beforeThreadPosts = await posts();
  await page.click('[data-note-thread-new]'); await idle();
  await page.waitForFunction(() => document.querySelectorAll('[data-note-message]').length === 0);
  check('new_thread_does_not_reset_old_history_or_call_model', await posts() === beforeThreadPosts && await page.evaluate(() => fixture.threadRequests.filter(row => row.method === 'POST').length === 1));
  await send('Question in the separate thread'); await idle();
  check('separate_thread_sends_its_id_and_preserves_manual_model', await page.evaluate(() => {
    const body = fixture.requests.filter(row => row.method === 'POST').at(-1).body;
    return Boolean(body.thread_id) && body.expected_revision === 0 && body.model === 'fixture-model';
  }));
  await page.click('[aria-label="Page conversations"]');
  await page.waitForSelector('[role=option]'); await page.click('[role=option]:first-child');
  await idle();
  await page.waitForFunction(count => document.querySelectorAll('[data-note-message]').length === count, {}, defaultCount);
  check('switching_back_restores_only_default_conversation', !await page.$$eval('[data-note-message]', nodes => nodes.some(node => node.textContent.includes('Question in the separate thread'))));

  await page.evaluate(() => { fixture.getFailure = true; probe.setPageKey('note-2'); }); await idle();
  check('history_error_has_retry_and_blocks_send', await page.$eval('.note-companion-composer button[type=submit]', el => el.disabled) && Boolean(await page.$('.note-assistant-error button')));
  await page.evaluate(() => { fixture.getFailure = false; });
  await page.click('.note-assistant-error button'); await idle();
  check('history_retry_restores_ready_state', Boolean(await page.$('.note-companion-actions button:not(:disabled)')));
  await page.evaluate(() => { fixture.mode = 'normal'; });
  await send('Reply before source removal'); await idle();
  await page.evaluate(() => {
    for (const thread of Object.values(fixture.threads)) {
      const answer = thread.messages.filter(message => message.role === 'assistant').at(-1);
      if (answer) Object.assign(answer, { content: '', citations: [], quality: { source_unavailable: true } });
    }
    probe.setMounted(false);
  });
  await page.waitForSelector('[data-note-companion]', { hidden: true });
  await page.evaluate(() => probe.setMounted(true)); await idle();
  await openConversationMenu();
  check('withdrawn_source_history_is_redacted_without_trapping_page', await page.$$eval('[role=status]', nodes => nodes.some(node => node.textContent.includes('reference source for this earlier reply')))
    && await page.$eval('[aria-label="Reset this conversation"]', node => node.getAttribute('aria-disabled') !== 'true'));
  await page.keyboard.press('Escape');
  check('redacted_reply_has_no_insert_action', await page.$$eval('[data-note-message] .note-companion-reply-actions', nodes => nodes.length === 0));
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
