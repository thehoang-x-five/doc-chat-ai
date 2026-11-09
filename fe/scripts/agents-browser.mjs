import assert from 'node:assert/strict';
import { createHash, randomUUID } from 'node:crypto';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const origin = process.env.FE_TEST_ORIGIN || 'http://127.0.0.1:5174';
const output = path.join(root, 'test-results', `agents-${new Date().toISOString().replaceAll(':', '-')}`);
await mkdir(output, { recursive: true });
// Reuse an existing Playwright installation; this script installs no packages.
const playwright = await import(pathToFileURL(process.env.PLAYWRIGHT_MODULE || path.join(root, 'test-results/tools/node_modules/playwright/index.mjs')).href);
const browser = await playwright.chromium.launch({
  executablePath: process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe',
  headless: true,
  args: ['--disable-background-networking', '--disable-sync', '--no-first-run'],
});
const result = {
  scope: 'Real Chrome pointer/keyboard interactions with explicit synthetic API fixtures. No live provider, real account, database mutation or dispatch acceptance.',
  origin, checks: [], errors: [], unexpected: [], calls: [], screenshots: [],
};
const uid = '19000000-0000-4000-8000-000000000001';
const uid2 = '19000000-0000-4000-8000-000000000002';
const ws = '29000000-0000-4000-8000-000000000001';
const ws2 = '29000000-0000-4000-8000-000000000002';
const stamp = '2026-11-09T01:00:00Z';
const config = { capability: 'MultimodalEvidenceAgent', instructions: 'Use only authorized selected sources.', model: null, temperature: 0.2, max_output_tokens: 1024, tool_ids: ['search_semantic_evidence:v2'] };
const catalog = {
  features: { management: true, direct_dispatch: false, conversation_membership: true },
  icons: ['bot', 'book', 'search', 'graduation-cap', 'shield'],
  schema_version: '1.0',
  capabilities: [{ id: 'MultimodalEvidenceAgent', version: '1', tool_ids: ['search_semantic_evidence:v2'] }],
  tools: [{ id: 'search_semantic_evidence:v2', name: 'Search selected documents', capability: 'MultimodalEvidenceAgent' }],
  models: [{ id: 'fixture-text-a', name: 'Fixture Text A', available: true, availability_status: 'available' }, { id: 'fixture-text-b', name: 'Fixture Text B', available: true, availability_status: 'available' }, { id: 'fixture-disabled', name: 'Unavailable fixture model', available: false, availability_status: 'missing_key' }],
  templates: [{ id: 'source-assistant', name: 'Source assistant', description: 'Synthetic source assistant template.', icon: 'book', config }],
};
const stores = new Map();
const histories = new Map();
let conflictNext = false;
let holdNextMutation = false;
let heldMutation;
let viewerOnly = false;
const check = (name, passed, detail) => {
  result.checks.push({ name, passed: Boolean(passed), ...(detail === undefined ? {} : { detail }) });
  console.log(`${passed ? 'PASS' : 'FAIL'} ${name}`);
  assert(passed, name);
};
const storeFor = (actor, workspace) => {
  const key = `${actor}:${workspace}`;
  if (!stores.has(key)) stores.set(key, []);
  return stores.get(key);
};
const fixtures = [ws, ws2].map((id, i) => ({ id, name: `Agent fixture ${i + 1}`, owner_id: uid, created_at: stamp, updated_at: stamp }));
const userFor = id => ({ id, full_name: id === uid ? 'Agent Fixture' : 'Second Agent Fixture', email: `${id}@example.invalid`, role_global: 'user', created_at: stamp });
const addRevision = agent => {
  const key = agent.id;
  if (!histories.has(key)) histories.set(key, []);
  histories.get(key).unshift({ id: randomUUID(), agent_id: key, revision: agent.current_revision, snapshot: { name: agent.name, description: agent.description, icon: agent.icon, status: agent.status, config: structuredClone(agent.config) }, created_at: stamp, created_by: agent.owner_id });
};
const create = (body, actor, workspace) => {
  const agent = { id: body.id || randomUUID(), workspace_id: workspace, owner_id: actor, name: body.name, description: body.description || '', icon: body.icon || 'bot', status: body.status || 'enabled', current_revision: 1, config: structuredClone(body.config || config), created_at: stamp, updated_at: stamp, can_manage: true };
  storeFor(actor, workspace).push(agent); addRevision(agent); return agent;
};
const fingerprints = async () => {
  const files = ['scripts/agents-browser.mjs', 'src/components/agents/AgentManager.tsx', 'src/lib/agentsApi.ts', 'src/routes/Settings.tsx'];
  const hashes = {};
  for (const file of files) { try { hashes[file] = createHash('sha256').update(await readFile(path.join(root, file))).digest('hex'); } catch { /* Optional path varies with integration. */ } }
  return hashes;
};
result.before = await fingerprints();
let page;
try {
  const context = await browser.newContext({ viewport: { width: 1440, height: 960 } });
  await context.addInitScript(({ uid, ws, stamp }) => {
    const user = { id: uid, name: 'Agent Fixture', email: 'agent@example.invalid', role: 'user', createdAt: stamp };
    localStorage.setItem('accessToken', `agent-fixture:${uid}`);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user, accessToken: `agent-fixture:${uid}` }));
    localStorage.setItem('currentWorkspaceId', ws);
    localStorage.setItem('ocr_ink_language', 'en');
    localStorage.setItem('theme', 'light');
  }, { uid, ws, stamp });
  await context.route('**/*', async route => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.origin !== origin && !['data:', 'blob:'].includes(url.protocol)) return route.abort();
    if (!url.pathname.startsWith('/api/')) return route.continue();
    const method = request.method(), endpoint = url.pathname;
    let body = {};
    try { body = request.postDataJSON() || {}; } catch { /* Bodyless GET/DELETE. */ }
    const actor = request.headers().authorization?.split('agent-fixture:')[1] || uid;
    const workspace = url.searchParams.get('workspace_id') || ws;
    result.calls.push({ endpoint, method, workspace, actor, body });
    const respond = (data, status = 200) => route.fulfill({ status, contentType: 'application/json', headers: { 'Access-Control-Allow-Origin': origin, 'Access-Control-Allow-Headers': 'authorization,content-type' }, body: JSON.stringify(data) });
    if (method === 'OPTIONS') return respond({}, 200);
    if (endpoint === '/api/health') return respond({ ok: true, version: 'synthetic-agent-fixture' });
    if (endpoint === '/api/v1/auth/me') return respond(userFor(actor));
    if (endpoint === '/api/v1/auth/recent-activity') return respond({ items: [] });
    if (endpoint === '/api/v1/workspaces') return respond({ workspaces: fixtures, total: fixtures.length });
    if (endpoint.endsWith('/members')) return respond([{ user_id: actor, full_name: 'Agent Fixture', email: 'agent@example.invalid', joined_at: stamp, role: viewerOnly ? 'VIEWER' : 'OWNER' }]);
    if (endpoint === '/api/v1/documents') return respond({ documents: [], total: 0 });
    if (endpoint.startsWith('/api/v1/categories/')) return respond({ categories: [], total: 0 });
    if (endpoint === '/api/v1/models' || endpoint === '/api/v1/models/available') return respond({ models: [], total: 0 });
    if (endpoint.includes('/notifications')) return respond({ items: [], unread_count: 0 });
    if (endpoint.includes('/learning/planner/reminders')) return respond({ created: 0, items: [] });
    if (endpoint.endsWith('/conversations')) return respond({ items: [], total: 0 });
    if (endpoint === '/api/v1/agents/catalog') return respond(catalog);
    if (endpoint === '/api/v1/agents' && method === 'GET') {
      const items = storeFor(actor, workspace).filter(item => item.status !== 'deleted');
      return respond({ items, total: items.length });
    }
    if (endpoint === '/api/v1/agents' && method === 'POST') return respond(create(body, actor, workspace), 201);
    const match = endpoint.match(/^\/api\/v1\/agents\/([^/]+)(?:\/(clone|revisions))?$/);
    if (match) {
      const [, id, action] = match;
      const agent = storeFor(actor, workspace).find(item => item.id === id && item.status !== 'deleted');
      if (!agent) return respond({ detail: 'Agent not found.' }, 404);
      if (method === 'GET' && action === 'revisions') return respond({ items: histories.get(id) || [], total: histories.get(id)?.length || 0 });
      if (method === 'GET') return respond(agent);
      if (holdNextMutation) {
        holdNextMutation = false;
        await new Promise(resolve => { heldMutation = { release: resolve, endpoint, body, actor, workspace }; });
      }
      const expected = method === 'DELETE' ? Number(url.searchParams.get('expected_revision')) : body.expected_revision;
      if (conflictNext || expected !== agent.current_revision) {
        conflictNext = false;
        return respond({ detail: 'Agent configuration changed. Reload before saving.' }, 409);
      }
      if (action === 'clone') return respond(create({ ...agent, ...body, status: 'enabled', config: structuredClone(agent.config) }, actor, workspace), 201);
      if (method === 'DELETE') { agent.status = 'deleted'; agent.current_revision += 1; return respond({ id, status: 'deleted' }); }
      if (method === 'PUT') {
        for (const key of ['name', 'description', 'icon', 'status', 'config']) if (Object.hasOwn(body, key)) agent[key] = structuredClone(body[key]);
        agent.current_revision += 1; addRevision(agent); return respond(agent);
      }
    }
    result.unexpected.push({ endpoint, method });
    return respond({ detail: 'Unexpected synthetic fixture request.' }, 503);
  });
  page = await context.newPage();
  page.on('pageerror', error => result.errors.push(error.stack || error.message));
  const click = selector => page.locator(selector).click();
  const fill = (selector, value) => page.locator(selector).fill(String(value));
  const text = selector => page.locator(selector).innerText();
  const visible = selector => page.locator(selector).isVisible();
  const shot = async name => { await page.getByRole('alertdialog').waitFor({ state: 'detached' }); await page.screenshot({ path: path.join(output, name), fullPage: true }); result.screenshots.push(name); };
  const open = async id => { await click(`[data-agent-row="${id}"]`); await page.locator('[data-agent-form]').waitFor(); };
  const close = async (dirty = false) => { await page.getByRole('button', { name: 'Close configuration', exact: true }).click(); if (dirty) await click('[data-agent-confirm]'); await page.locator('[data-agent-form]').waitFor({ state: 'hidden' }); };
  const save = async () => {
    const response = page.waitForResponse(response => response.url().includes('/api/v1/agents') && ['POST', 'PUT'].includes(response.request().method()));
    await click('[data-agent-save]'); await response;
    await page.locator('[data-agent-save]').waitFor({ state: 'visible' });
    await page.waitForFunction(() => document.querySelector('[data-agent-save]')?.disabled);
  };
  const chooseModel = async label => {
    await click('[data-agent-model]');
    await page.getByRole('option', { name: label, exact: true }).click();
  };
  const changeWorkspace = next => page.evaluate(next => {
    localStorage.setItem('currentWorkspaceId', next);
    window.dispatchEvent(new CustomEvent('workspace-changed', { detail: { workspaceId: next } }));
  }, next);
  const changePrincipal = next => page.evaluate(async next => {
    const moduleUrl = suffix => performance.getEntriesByType('resource').filter(entry => new URL(entry.name).pathname === suffix).at(-1)?.name || suffix;
    const { apiClient } = await import(moduleUrl('/src/lib/api.ts'));
    const { useAuthStore } = await import(moduleUrl('/src/lib/authStore.ts'));
    apiClient.setTokens({ accessToken: `agent-fixture:${next}`, refreshToken: 'synthetic-refresh', tokenType: 'bearer' });
    useAuthStore.setState({ user: { id: next, name: 'Second Agent Fixture', email: 'second@example.invalid', role: 'user', createdAt: '2026-11-09T01:00:00Z' }, accessToken: `agent-fixture:${next}` });
  }, next);
  await page.goto(`${origin}/settings?section=agents`, { waitUntil: 'networkidle' });
  await page.locator('[data-agent-manager]').waitFor();
  check('manager_opens_in_settings', new URL(page.url()).pathname === '/settings');
  check('empty_list_has_creation_control', await visible('[data-agent-new]'));
  if (process.argv.includes('--model-only')) {
    await click('[data-agent-new]'); await page.locator('[data-agent-form]').waitFor(); await click('[data-agent-model]');
    const unavailable = page.getByRole('option', { name: 'Unavailable fixture model', exact: true });
    check('unavailable_model_is_disabled_in_portalled_picker', await unavailable.getAttribute('aria-disabled') === 'true');
    await page.keyboard.press('Escape');
    check('disabled_choice_does_not_change_saved_selection', (await text('[data-agent-model]')).includes('Auto'));
    await fill('[data-agent-name]', 'Source Analyst'); await fill('[data-agent-instructions]', 'Read selected internal sources and preserve evidence provenance.');
    await chooseModel('Fixture Text A'); await save();
    await shot('agents-desktop-saved-editor.png');
    await page.setViewportSize({ width: 390, height: 844 });
    await shot('agents-mobile-saved-editor.png');
    await close(); await shot('agents-mobile-list.png');
  } else {
  const createAgent = async (name, instructions, model) => {
    await click('[data-agent-new]'); await page.locator('[data-agent-form]').waitFor();
    await fill('[data-agent-name]', name); await fill('[data-agent-instructions]', instructions);
    await chooseModel(model); await save();
    const agent = storeFor(uid, ws).find(item => item.name === name);
    assert(agent, `create ${name}`);
    await page.locator(`[data-agent-row="${agent.id}"]`).waitFor();
    await close(); return agent;
  };
  const first = await createAgent('Source Analyst', 'Read only the selected internal source evidence.', 'Fixture Text A');
  const second = await createAgent('Learning Coach', 'Explain learning choices without inventing assessed mastery.', 'Fixture Text B');
  check('creates_two_agents_with_distinct_persisted_configs', first.config.model !== second.config.model && first.config.instructions !== second.config.instructions);
  check('create_requests_keep_current_workspace', result.calls.filter(call => call.endpoint === '/api/v1/agents' && call.method === 'POST').every(call => call.workspace === ws));
  await open(first.id); await fill('[data-agent-instructions]', 'Updated instruction with source provenance.'); await fill('[data-agent-temperature]', 0.4); await save();
  check('edit_saves_new_revision_with_config', first.current_revision === 2 && first.config.temperature === 0.4 && first.config.instructions.startsWith('Updated'));
  await click('[data-agent-history]'); await page.locator('[data-agent-revisions] details').first().waitFor();
  await page.locator('[data-agent-revisions] summary').first().click();
  check('history_displays_immutable_revision_snapshot', await text('[data-agent-revisions]') && (await text('[data-agent-revisions]')).includes('Updated instruction with source provenance.'));
  await close(); await page.reload({ waitUntil: 'networkidle' });
  await open(first.id);
  check('saved_configuration_survives_reload', await page.locator('[data-agent-instructions]').inputValue() === first.config.instructions);
  await fill('[data-agent-name]', 'Draft retained after revision conflict'); conflictNext = true;
  await click('[data-agent-save]'); await page.locator('[data-agent-error]').waitFor();
  check('revision_conflict_keeps_unsaved_editor', await visible('[data-agent-form]') && await page.locator('[data-agent-name]').inputValue() === 'Draft retained after revision conflict');
  check('revision_conflict_does_not_change_server_record', first.name === 'Source Analyst' && first.current_revision === 2);
  await close(true); await open(first.id);
  await click('[data-agent-clone]');
  await page.waitForFunction(() => document.querySelectorAll('[data-agent-row]').length === 3);
  const clone = storeFor(uid, ws).find(item => ![first.id, second.id].includes(item.id));
  check('clone_has_new_identity_and_same_config', clone && clone.id !== first.id && JSON.stringify(clone.config) === JSON.stringify(first.config));
  await page.locator('[data-agent-enabled]').uncheck(); await save();
  await page.waitForFunction(id => document.querySelector(`[data-agent-row="${id}"]`)?.textContent?.match(/disabled|vô hiệu/i), clone.id);
  check('disable_updates_status_and_revision', clone.status === 'disabled' && clone.current_revision === 2);
  const deletesBefore = result.calls.filter(call => call.method === 'DELETE').length;
  await click('[data-agent-delete]');
  await page.locator('[data-agent-confirm]').waitFor();
  check('delete_waits_for_explicit_confirmation', result.calls.filter(call => call.method === 'DELETE').length === deletesBefore);
  await page.keyboard.press('Escape');
  check('escape_cancels_delete_without_mutation', clone.status === 'disabled');
  await click('[data-agent-delete]'); await click('[data-agent-confirm]');
  await page.locator(`[data-agent-row="${clone.id}"]`).waitFor({ state: 'hidden' });
  check('confirmed_delete_sends_current_revision', clone.status === 'deleted' && result.calls.some(call => call.method === 'DELETE' && call.endpoint.endsWith(clone.id)));
  await shot('agents-desktop.png');
  await open(first.id); await fill('[data-agent-name]', 'Workspace race private draft'); holdNextMutation = true;
  await click('[data-agent-save]');
  for (let i = 0; i < 100 && !heldMutation; i++) await page.waitForTimeout(20);
  assert(heldMutation, 'held workspace mutation');
  await changeWorkspace(ws2); await page.locator(`[data-agent-row="${first.id}"]`).waitFor({ state: 'hidden' });
  heldMutation.release(); heldMutation = null;
  await page.waitForLoadState('networkidle');
  check('workspace_switch_discards_old_draft_and_late_response', !await visible('[data-agent-form]') && !(await text('[data-agent-manager]')).includes('Workspace race private draft'));
  await changeWorkspace(ws); await page.locator(`[data-agent-row="${second.id}"]`).waitFor();
  await open(second.id); await fill('[data-agent-name]', 'Principal race private draft'); holdNextMutation = true;
  await click('[data-agent-save]');
  for (let i = 0; i < 100 && !heldMutation; i++) await page.waitForTimeout(20);
  assert(heldMutation, 'held principal mutation');
  await changePrincipal(uid2);
  await page.locator(`[data-agent-row="${second.id}"]`).waitFor({ state: 'hidden' });
  heldMutation.release(); heldMutation = null;
  await page.waitForLoadState('networkidle');
  check('principal_switch_discards_old_draft_and_late_response', !await visible('[data-agent-form]') && !(await text('[data-agent-manager]')).includes('Principal race private draft'));
  await page.setViewportSize({ width: 390, height: 844 });
  await click('[data-agent-new]'); await fill('[data-agent-name]', 'Mobile keyboard Agent');
  await page.locator('[data-agent-name]').focus(); await page.keyboard.press('Tab');
  check('form_supports_keyboard_navigation', await page.evaluate(() => document.activeElement !== document.querySelector('[data-agent-name]')));
  check('mobile_editor_has_no_horizontal_overflow', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await shot('agents-mobile-editor.png');
  await close(true);
  check('mobile_manager_fits_viewport', await page.evaluate(() => { const box = document.querySelector('[data-agent-manager]').getBoundingClientRect(); return document.documentElement.scrollWidth <= innerWidth && box.left >= 0 && box.right <= innerWidth + 1; }));
  await shot('agents-mobile.png');
  viewerOnly = true;
  await changeWorkspace(ws2);
  await page.waitForFunction(() => document.querySelector('[data-agent-new]')?.disabled);
  check('viewer_cannot_open_creation_form', await page.locator('[data-agent-new]').isDisabled() && !await visible('[data-agent-form]'));
  }
  check('no_uncaught_browser_errors', result.errors.length === 0, result.errors);
  check('no_unexpected_api_requests', result.unexpected.length === 0, result.unexpected);
} catch (error) {
  result.failure = error.stack || String(error); process.exitCode = 1;
  console.error(result.failure);
  if (page) { try { await page.screenshot({ path: path.join(output, 'failure.png'), fullPage: true }); } catch { /* Browser may have closed. */ } }
} finally {
  if (heldMutation) heldMutation.release();
  result.after = await fingerprints();
  result.sourceUnchanged = JSON.stringify(result.before) === JSON.stringify(result.after);
  await writeFile(path.join(output, 'receipt.json'), JSON.stringify(result, null, 2));
  await browser.close();
  console.log(`Receipt: ${path.join(output, 'receipt.json')}`);
}
