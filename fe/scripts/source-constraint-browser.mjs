import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const origin = process.env.FE_TEST_ORIGIN || 'http://127.0.0.1:5174';
const output = path.join(root, 'test-results', `source-constraint-${new Date().toISOString().replaceAll(':', '-')}`);
await mkdir(output, { recursive: true });
const { chromium } = await import(pathToFileURL(process.env.PLAYWRIGHT_MODULE || path.join(root, 'test-results/tools/node_modules/playwright/index.mjs')).href);
const browser = await chromium.launch({ executablePath: process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--disable-sync', '--no-first-run'] });
const result = { scope: 'Explicit synthetic Chat API/SSE fixtures; real pointer and keyboard. Tests request serialization and scoped UI state, not live retrieval, provider answers or backend enforcement.', checks: [], errors: [], unexpected: [], calls: [] };
const uid = '19000000-0000-4000-8000-000000000011';
const uid2 = '19000000-0000-4000-8000-000000000012';
const ws = '29000000-0000-4000-8000-000000000011';
const ws2 = '29000000-0000-4000-8000-000000000012';
const docId = '39000000-0000-4000-8000-000000000011';
const convId = '49000000-0000-4000-8000-000000000011';
const stamp = '2026-11-09T02:00:00Z';
const workspaces = [ws, ws2].map((id, i) => ({ id, name: `Source constraint fixture ${i + 1}`, owner_id: uid, created_at: stamp, updated_at: stamp }));
const conversation = { id: convId, workspace_id: ws, title: 'Synthetic source policy', created_by: uid, is_archived: false, created_at: stamp, updated_at: stamp };
const messages = [];
let page;
const check = (name, condition, detail) => { result.checks.push({ name, passed: Boolean(condition), detail }); console.log(`${condition ? 'PASS' : 'FAIL'} ${name}`); assert(condition, name); };
try {
  const context = await browser.newContext({ viewport: { width: 1440, height: 960 } });
  await context.addInitScript(({ uid, ws, convId, stamp }) => {
    const user = { id: uid, name: 'Source Constraint Fixture', email: 'source-constraint@example.invalid', role: 'user', createdAt: stamp };
    localStorage.setItem('accessToken', 'synthetic-source-constraint-token');
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user, accessToken: 'synthetic-source-constraint-token' }));
    localStorage.setItem('currentWorkspaceId', ws);
    localStorage.setItem(`lastConversationId:${ws}`, convId);
    localStorage.setItem('ocr_ink_language', 'en');
  }, { uid, ws, convId, stamp });
  await context.route('**/*', async route => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.origin !== origin && !['blob:', 'data:'].includes(url.protocol)) return route.abort();
    if (!url.pathname.startsWith('/api/')) return route.continue();
    const endpoint = url.pathname, method = request.method();
    let body = {}; try { body = request.postDataJSON() || {}; } catch { /* No JSON body. */ }
    result.calls.push({ endpoint, method, body, query: url.search });
    const respond = (data, status = 200) => route.fulfill({ status, contentType: 'application/json', body: JSON.stringify(data) });
    if (endpoint === '/api/v1/auth/me') return respond({ id: uid, full_name: 'Source Constraint Fixture', email: 'source-constraint@example.invalid', role_global: 'user', created_at: stamp });
    if (endpoint === '/api/v1/workspaces') return respond({ workspaces, total: 2 });
    if (endpoint.endsWith('/members')) return respond([{ user_id: uid, full_name: 'Source Constraint Fixture', email: 'source-constraint@example.invalid', role: 'OWNER', joined_at: stamp }]);
    if (endpoint === '/api/v1/documents') {
      const workspaceId = url.searchParams.get('workspace_id') || ws;
      return respond({ documents: [{ id: docId, workspace_id: workspaceId, title: 'Synthetic source.txt', mime_type: 'text/plain', status: 'READY_ENRICHED', chunk_count: 1, size: 128, created_at: stamp }], total: 1 });
    }
    if (endpoint.startsWith('/api/v1/categories/')) return respond({ categories: [], total: 0 });
    if (endpoint === '/api/v1/models') return respond({ models: [{ id: 'synthetic-text-model', name: 'Synthetic text model', provider: 'gemini', upstream_id: 'synthetic-text-model', type: 'text', available: true, availability_status: 'available' }], total: 1 });
    if (endpoint.includes('/notifications')) return respond({ items: [], unread_count: 0 });
    if (endpoint.endsWith('/reminders')) return respond({ created: 0 });
    if (endpoint.endsWith('/images') || endpoint.endsWith('/citations')) return respond([]);
    if (endpoint.endsWith('/conversations') && method === 'GET') return respond({ items: endpoint.includes(ws2) ? [] : [conversation], total: endpoint.includes(ws2) ? 0 : 1 });
    if (endpoint.endsWith('/conversations') && method === 'POST') return respond({ ...conversation, id: randomUUID(), workspace_id: body.workspace_id || ws });
    if (endpoint === `/api/v1/chat/conversations/${convId}`) return respond(conversation);
    if (endpoint.includes('/conversations/') && endpoint.endsWith('/messages')) return respond({ items: messages, conversation_id: convId });
    if (endpoint.startsWith('/api/v1/memori/')) return respond(endpoint.includes('/stats/') ? { total_facts: 0, total_triples: 0 } : []);
    if (endpoint === '/api/v1/study/runs' || endpoint === '/api/v1/study/artifacts') return respond({ items: [], total: 0 });
    if (endpoint === '/api/v1/chat/stream' || (endpoint.endsWith('/edit') && method === 'PUT')) {
      const editing = endpoint.endsWith('/edit');
      const userId = editing ? endpoint.split('/').at(-2) : randomUUID();
      const assistantId = randomUUID();
      const old = messages.findIndex(item => item.id === userId);
      if (editing && old >= 0) messages.splice(old);
      messages.push({ id: userId, role: 'user', conversation_id: convId, created_by: uid, content: body.question || body.content, created_at: stamp });
      messages.push({ id: assistantId, role: 'assistant', conversation_id: convId, content: 'Synthetic response for UI serialization only.', model: 'synthetic-text-model', created_at: stamp, citations: [] });
      const events = [['token', { content: 'Synthetic response for UI serialization only.' }], ['metadata', { model: 'synthetic-text-model' }], ['saved', { message_id: assistantId, user_message_id: userId, conversation_id: convId }], ['done', { total_time_ms: 1 }]];
      return route.fulfill({ status: 200, contentType: 'text/event-stream', body: events.map(([event, data]) => `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`).join('') });
    }
    result.unexpected.push({ endpoint, method });
    return respond({ detail: 'Unexpected synthetic source-constraint request.' }, 503);
  });
  page = await context.newPage(); page.on('pageerror', error => result.errors.push(error.stack || error.message));
  await page.goto(`${origin}/chat`, { waitUntil: 'networkidle' });
  await page.locator('[data-chat-input]').waitFor();
  const sources = async () => { await page.locator('[data-chat-sources]').click(); await page.locator('[data-chat-source-only]').waitFor(); };
  const ready = async () => page.waitForFunction(() => { const input = document.querySelector('[data-chat-input]'); return input && !input.disabled; });
  const send = async question => {
    await ready(); await page.locator('[data-chat-input]').fill(question);
    const response = page.waitForResponse(response => response.url().includes('/api/v1/chat/stream') && response.request().method() === 'POST');
    await page.locator('[data-chat-input]').press('Enter'); await response;
    await ready();
  };
  await sources(); check('source_only_defaults_off', !await page.locator('[data-chat-source-only]').isChecked()); await page.keyboard.press('Escape');
  await send('General explanation fixture');
  const firstSend = result.calls.find(call => call.endpoint === '/api/v1/chat/stream');
  check('default_send_omits_source_constraint_field', firstSend && !Object.hasOwn(firstSend.body, 'source_constraint'));
  await sources(); await page.locator('[data-chat-source-only]').check(); await page.keyboard.press('Escape');
  await send('Find the fact only inside the selected repository documents.');
  const constrainedSend = result.calls.filter(call => call.endpoint === '/api/v1/chat/stream').at(-1);
  check('checked_send_serializes_source_only', constrainedSend?.body.source_constraint === 'source_only');
  await page.reload({ waitUntil: 'networkidle' }); await sources();
  check('source_constraint_survives_reload_in_same_workspace', await page.locator('[data-chat-source-only]').isChecked()); await page.keyboard.press('Escape');
  await page.locator('[data-edit-message]').first().click(); await page.locator('[data-chat-edit-save]').waitFor();
  await page.locator('[data-chat-main] textarea:not([data-chat-input])').fill('Edited source-only prompt fixture');
  const editResponse = page.waitForResponse(response => response.url().endsWith('/edit') && response.request().method() === 'PUT');
  await page.locator('[data-chat-edit-save]').click(); await editResponse; await ready();
  const edit = result.calls.find(call => call.endpoint.endsWith('/edit'));
  check('edit_serializes_source_only', edit?.body.source_constraint === 'source_only' && edit.body.content === 'Edited source-only prompt fixture');
  await page.evaluate(ws2 => { localStorage.setItem('currentWorkspaceId', ws2); window.dispatchEvent(new CustomEvent('workspace-changed', { detail: { workspaceId: ws2 } })); }, ws2);
  await page.waitForLoadState('networkidle'); await sources();
  check('new_workspace_does_not_inherit_source_constraint', !await page.locator('[data-chat-source-only]').isChecked()); await page.keyboard.press('Escape');
  await page.evaluate(ws => { localStorage.setItem('currentWorkspaceId', ws); window.dispatchEvent(new CustomEvent('workspace-changed', { detail: { workspaceId: ws } })); }, ws);
  await page.waitForLoadState('networkidle'); await sources();
  check('return_to_workspace_restores_its_source_constraint', await page.locator('[data-chat-source-only]').isChecked()); await page.keyboard.press('Escape');
  await page.evaluate(async uid2 => {
    const suffix = '/src/lib/authStore.ts';
    const actual = performance.getEntriesByType('resource').filter(entry => new URL(entry.name).pathname === suffix).at(-1)?.name || suffix;
    const { useAuthStore } = await import(actual);
    useAuthStore.setState({ user: { id: uid2, name: 'Second Source Fixture', email: 'second-source@example.invalid', role: 'user', createdAt: '2026-11-09T02:00:00Z' } });
  }, uid2);
  await page.waitForLoadState('networkidle'); await sources();
  check('principal_switch_clears_previous_source_constraint', !await page.locator('[data-chat-source-only]').isChecked()); await page.keyboard.press('Escape');
  check('no_uncaught_browser_errors', result.errors.length === 0, result.errors);
  check('no_unexpected_requests', result.unexpected.length === 0, result.unexpected);
  await page.screenshot({ path: path.join(output, 'chat-source-constraint.png') });
} catch (error) {
  result.failure = error.stack || String(error); process.exitCode = 1; console.error(result.failure);
  if (page) { try { await page.screenshot({ path: path.join(output, 'failure.png') }); } catch { /* Browser can be unavailable. */ } }
} finally {
  await writeFile(path.join(output, 'receipt.json'), JSON.stringify(result, null, 2));
  await browser.close(); console.log(`Receipt: ${path.join(output, 'receipt.json')}`);
}
