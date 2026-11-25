import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const origin = process.env.FE_TEST_ORIGIN || 'http://127.0.0.1:5174';
const output = path.join(root, 'test-results', `sources-${new Date().toISOString().replaceAll(':', '-')}`);
await mkdir(output, { recursive: true });
const { puppeteer } = await import(pathToFileURL(process.env.PUPPETEER_MODULE || path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
const browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, ignoreDefaultArgs: ['--hide-scrollbars'], args: ['--disable-background-networking', '--disable-sync', '--no-first-run'] });
const result = { scope: 'Chrome with explicit synthetic API doubles. No real account, storage upload, AI call or production mutation.', checks: [], errors: [], unexpected: [], screenshots: [] };
const summaryOnly = process.argv.includes('--summary-only');
if (summaryOnly) result.scope += ' Focused real-pointer and keyboard category-summary handoff.';
const readerLayoutOnly = process.argv.includes('--reader-layout-only');
if (readerLayoutOnly) result.scope += ' Focused reader header dimensions and expansion across content while keeping sidebar visible.';
async function fingerprint() {
  const files = [];
  async function walk(dir) { for (const entry of await readdir(path.join(root, dir), { withFileTypes: true })) { const file = `${dir}/${entry.name}`; if (entry.isDirectory()) await walk(file); else files.push(file); } }
  await walk('src'); files.push('scripts/source-library-browser.mjs', 'package.json', 'package-lock.json');
  return Object.fromEntries(await Promise.all(files.sort().map(async file => [file, createHash('sha256').update(await readFile(path.join(root, file))).digest('hex')])));
}
result.before = await fingerprint();
const uid = '11000000-0000-4000-8000-000000000001';
const ws = '22000000-0000-4000-8000-000000000001';
const catId = '33000000-0000-4000-8000-000000000001';
const docId = '44000000-0000-4000-8000-000000000001';
const secondId = '44000000-0000-4000-8000-000000000002';
const stamp = '2026-11-03T01:00:00Z';
const workspace = { id: ws, name: 'Nguồn kiểm thử', owner_id: uid, created_at: stamp, updated_at: stamp };
const cats = [{ id: catId, workspace_id: ws, name: 'Kỹ thuật AI', slug: 'ky-thuat-ai', content_summary: '# Tóm tắt đã lưu\n\nTóm tắt danh mục cũ không tạo lại khi mở.', keywords: [], display_order: 0 }];
const docs = [
  { id: docId, workspace_id: ws, title: 'Hoc-lieu-A.txt', mime_type: 'text/plain', status: 'READY_ENRICHED', category_id: catId, size: 120, chunk_count: 4, version: 1, created_at: stamp },
  { id: secondId, workspace_id: ws, title: 'Hoc-lieu-B.txt', mime_type: 'text/plain', status: 'READY_BASIC', processing_step: 'ENRICHMENT_QUEUED', processing_progress: 20, size: 220, chunk_count: 3, version: 1, created_at: stamp },
];
let role = 'OWNER'; let failDelete = null; let failRename = false;
let pendingUpload = null;
const calls = [];
const check = (name, ok, detail) => { result.checks.push({ name, passed: Boolean(ok), detail }); console.log(`${ok ? 'PASS' : 'FAIL'} ${name}`); assert(ok, name); };
let page;
try {
  const context = await browser.createBrowserContext(); page = await context.newPage();
  page.on('pageerror', error => result.errors.push(error.message));
  await page.setRequestInterception(true);
  page.on('request', request => { void (async () => {
    const url = new URL(request.url());
    const apiOrigin = [origin, 'http://localhost:8000', 'http://127.0.0.1:8000'].includes(url.origin);
    if (!url.pathname.startsWith('/api/')) {
      if (url.origin !== origin && !['data:', 'blob:'].includes(url.protocol)) return request.abort();
      return request.continue();
    }
    if (!apiOrigin) return request.abort();
    const endpoint = url.pathname, method = request.method();
    const body = request.postData() && request.headers()['content-type']?.includes('application/json') ? JSON.parse(request.postData()) : {};
    const cors = { 'Access-Control-Allow-Origin': origin, 'Access-Control-Allow-Headers': 'authorization,content-type', 'Access-Control-Allow-Methods': 'GET,POST,PUT,PATCH,DELETE,OPTIONS' };
    if (method === 'OPTIONS') return request.respond({ status: 204, headers: cors });
    const respond = (data, status = 200, type = 'application/json') => request.respond({ status, headers: cors, contentType: type, body: type === 'application/json' ? JSON.stringify(data) : data });
    calls.push({ endpoint, method, body, query: url.search });
    if (endpoint === '/api/v1/preferences' && method === 'GET') return respond({ revision: 0, display: { text_size: 14, line_spacing: 'normal', code_wrap: false, code_line_numbers: false }, reminders: { enabled: false, hour: 18, timezone: 'Asia/Bangkok', reviews: true, goals: true, tasks: true, unfinished: true, calendar: true } });
    if (endpoint === '/api/v1/auth/me') return respond({ id: uid, full_name: 'Source Fixture', email: 'source@example.invalid', role_global: 'user' });
    if (endpoint === '/api/v1/workspaces') return respond({ workspaces: [workspace], total: 1 });
    if (endpoint.endsWith('/members')) return respond([{ user_id: uid, role, full_name: 'Source Fixture', email: 'source@example.invalid' }]);
    if (endpoint === '/api/v1/models') return respond({ models: [], total: 0 });
    if (endpoint.includes('/notifications')) return respond({ items: [], unread_count: 0 });
    if (endpoint.endsWith('/conversations')) return respond({ items: [], total: 0 });
    if (endpoint.includes('/memori/')) return respond(endpoint.includes('/stats/') ? {} : []);
    if (endpoint === '/api/v1/documents' && method === 'GET') {
      const active = docs.filter(doc => !doc.deleted && (url.searchParams.get('include_archived') === 'true' || doc.status !== 'ARCHIVED'));
      const skip = Number(url.searchParams.get('skip') || 0), limit = Number(url.searchParams.get('limit') || 50);
      return respond({ documents: active.slice(skip, skip + limit), total: active.length });
    }
    const doc = docs.find(doc => endpoint.includes(doc.id));
    if (doc && endpoint === `/api/v1/documents/${doc.id}` && method === 'GET') return respond(doc);
    if (doc && endpoint.endsWith('/download')) return request.respond({ status: 200, contentType: 'text/plain', headers: { ...cors, 'Content-Disposition': `attachment; filename="${doc.title}"` }, body: `Original fixture for ${doc.id}` });
    if (doc && /\/text$/.test(endpoint)) return respond(`# Original\n\nFixture ${doc.title}`, 200, 'text/plain');
    if (method !== 'GET' && role === 'VIEWER') return respond({ detail: 'Forbidden fixture' }, 403);
    if (endpoint.endsWith('/presigned-upload')) { pendingUpload = { ...docs[0], id: crypto.randomUUID(), title: body.filename, status: 'NEW', category_id: null, deleted: false }; return respond({ document_id: pendingUpload.id, upload_url: `${origin}/api/fixture-upload` }); }
    if (endpoint === '/api/fixture-upload' && method === 'PUT') return respond(null, 204);
    if (endpoint.endsWith('/presigned-confirm') && pendingUpload) { docs.push(pendingUpload); return respond(pendingUpload); }
    if (doc && endpoint.endsWith('/title') && method === 'PATCH') { if (failRename) return respond({ detail: 'Rename failure fixture' }, 503); doc.title = body.title; return respond(null, 204); }
    if (doc && endpoint === `/api/v1/documents/${doc.id}` && method === 'DELETE') { if (failDelete === doc.id) return respond({ detail: 'Delete failure fixture' }, 503); doc.deleted = true; return respond({}); }
    if (doc && endpoint.endsWith('/retry-enrichment')) { doc.processing_step = 'ENRICHMENT_QUEUED'; return respond({ id: 'job-fixture' }); }
    if (doc && endpoint.endsWith('/archive')) { doc.status = 'ARCHIVED'; return respond({}); }
    if (doc && endpoint.endsWith('/restore')) { doc.status = 'READY_BASIC'; return respond({}); }
    if (doc && endpoint.endsWith('/reindex')) { doc.status = 'INDEXING'; return respond({ id: 'reindex-fixture' }); }
    if (doc && endpoint.endsWith('/category')) { doc.category_id = body.category_id; return respond({}); }
    if (doc && endpoint.endsWith('/categorize')) { doc.category_id = cats[0].id; return respond({ success: true, category_id: cats[0].id, category_name: cats[0].name }); }
    if (endpoint === `/api/v1/categories/${ws}` && method === 'GET') return respond({ categories: cats, total: cats.length });
    if (endpoint === `/api/v1/categories/${ws}` && method === 'POST') { const row = { ...cats[0], id: crypto.randomUUID(), name: body.name, description: body.description, content_summary: null }; cats.push(row); return respond(row); }
    const cat = cats.find(cat => endpoint.includes(cat.id));
    if (cat && endpoint.endsWith('/refresh-summary')) { cat.content_summary = 'Tóm tắt mới từ fixture AI.'; return respond({ summary: cat.content_summary }); }
    if (cat && method === 'PUT') { Object.assign(cat, body); return respond(cat); }
    if (cat && method === 'DELETE') { cats.splice(cats.indexOf(cat), 1); for (const doc of docs) if (doc.category_id === cat.id) doc.category_id = null; return respond({}); }
    result.unexpected.push({ endpoint, method }); return respond({ detail: 'Unexpected fixture request' }, 503);
  })().catch(error => { result.errors.push(error.message); if (!request.isInterceptResolutionHandled()) void request.abort(); }); });
  await page.setViewport({ width: 1440, height: 960 });
  await page.goto(origin + '/login', { waitUntil: 'networkidle2' });
  await page.evaluate(({ uid, ws, stamp }) => {
    const user = { id: uid, name: 'Source Fixture', email: 'source@example.invalid', role: 'user', createdAt: stamp };
    localStorage.setItem('accessToken', 'fixture-only-not-a-key');
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user, accessToken: 'fixture-only-not-a-key' }));
    localStorage.setItem('currentWorkspaceId', ws); localStorage.setItem('ocr_ink_language', 'vi');
  }, { uid, ws, stamp });
  const shot = async name => { await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name); };
  const settled = selector => page.$eval(selector, async el => { await Promise.all(el.getAnimations({ subtree: true }).filter(animation => animation.effect?.getTiming().iterations !== Infinity).map(animation => animation.finished.catch(() => {}))); });
  const choose = async (selector, text) => { await page.waitForSelector(selector, { visible: true }); for (const el of await page.$$(selector)) { if ((await el.evaluate(el => el.textContent.trim())).includes(text)) { await el.click(); return; } } throw new Error(`Missing item ${text}`); };
  const readyTrigger = async selector => { await page.waitForNetworkIdle({ idleTime: 150 }); await page.waitForFunction(selector => { const el = document.querySelector(selector); return el && !el.disabled && !document.querySelector('.source-library-dialog') && getComputedStyle(el).pointerEvents !== 'none'; }, {}, selector); await page.locator(selector).click(); };
  const organize = async text => { await readyTrigger('[data-source-organize]'); await choose('[data-source-organize-menu] [role=menuitem]', text); };
  const filter = async text => { await readyTrigger('[data-source-filter]'); await choose('[data-source-filter-menu] [role^=menuitem]', text); };
  const docAction = async (id, text) => { await readyTrigger(`[data-source-menu="${id}"]`); await choose('[data-source-actions] [role=menuitem]', text); };
  const catAction = async (id, text) => { await readyTrigger(`[data-category-menu="${id}"]`); await choose('[data-category-actions] [role=menuitem]', text); };
  const expandLabels = async () => { await page.$$eval('.source-label-toggle[aria-expanded=false]', els => els.forEach(el => el.click())); };
  await page.goto(origin + '/knowledge', { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-source-library] [data-source-id]');
  await page.waitForFunction(() => !document.querySelector('[data-add-source]').disabled);
  if (readerLayoutOnly) {
    await expandLabels(); await page.locator(`[data-source-id="${docId}"] .source-document`).click();
    await page.waitForSelector('[data-reader-pane] .embedded-document-viewer');
    await settled('.embedded-document-viewer');
    const firstNode = await page.$('.embedded-document-viewer');
    const headers = () => page.evaluate(() => {
      const chat = document.querySelector('.chat-session-toolbar').getBoundingClientRect().height;
      const tabs = document.querySelector('[data-reader-file-tabs]').getBoundingClientRect().height;
      const toolbar = document.querySelector('[role=tabpanel]:not([hidden]) .reader-source-toolbar');
      const r = toolbar.getBoundingClientRect();
      return { chat, tabs, toolbar: r.height, childrenFit: [...toolbar.children].every(el => { const b = el.getBoundingClientRect(); return b.left >= r.left && b.right <= r.right && b.top >= r.top && b.bottom <= r.bottom; }) };
    });
    for (const width of [1440, 1920, 1180]) {
      await page.setViewport({ width, height: 960 });
      const geometry = await headers();
      check(`reader_both_headers_match_chat_${width}`, geometry.chat === 52 && geometry.tabs === geometry.chat && geometry.toolbar === geometry.chat && geometry.childrenFit, geometry);
      await page.locator('[role=tabpanel]:not([hidden]) [data-viewer-expand]').click();
      await page.waitForSelector('.workspace-reader.reader-expanded');
      const expanded = await page.$eval('[data-reader-pane]', el => {
        const r = el.getBoundingClientRect(), inner = el.querySelector('.embedded-document-viewer > div').getBoundingClientRect(), content = document.querySelector('.workspace-content-row').getBoundingClientRect(), sidebar = document.querySelector('.workspace-desktop-navigation').getBoundingClientRect();
        return { left: r.left, right: r.right, width: r.width, inner: inner.width, height: r.height, contentLeft: content.left, contentWidth: content.width, contentHeight: content.height, sidebarRight: sidebar.right };
      });
      check(`reader_expanded_fills_content_and_preserves_sidebar_${width}`, expanded.left === expanded.contentLeft && expanded.left >= expanded.sidebarRight && Math.abs(expanded.width - expanded.contentWidth) <= 1 && Math.abs(expanded.inner - expanded.width) <= 1 && expanded.height === expanded.contentHeight, expanded);
      check(`expand_keeps_existing_viewer_${width}`, await page.evaluate(node => node.isConnected, firstNode));
      if (width === 1920) await shot('reader-expanded-wide.png');
      await page.locator('[role=tabpanel]:not([hidden]) [data-viewer-expand]').click();
      await page.waitForSelector('.workspace-reader:not(.reader-expanded)');
    }
    await shot('reader-headers-desktop.png');
    await page.locator('[aria-label="Đóng trình đọc"]').click(); await page.waitForSelector('[data-reader-pane]', { hidden: true });
    await page.setViewport({ width: 390, height: 844 }); await page.waitForSelector('.workspace-mobile-navigation[data-state=open]'); await settled('.workspace-mobile-navigation');
    await expandLabels(); await page.locator(`[data-source-id="${docId}"] .source-document`).click();
    await page.waitForSelector('[data-reader-pane] .embedded-document-viewer'); await settled('.workspace-mobile-reader'); await settled('.embedded-document-viewer');
    const mobileHeaders = await headers();
    check('reader_both_headers_match_chat_on_mobile_without_wrapping', mobileHeaders.chat === 52 && mobileHeaders.tabs === 52 && mobileHeaders.toolbar === 52 && mobileHeaders.childrenFit, mobileHeaders);
    await shot('reader-headers-mobile.png');
    check('no_uncaught_errors', !result.errors.length, result.errors);
    check('no_unexpected_requests', !result.unexpected.length, result.unexpected);
  } else if (summaryOnly) {
    for (let attempt = 0; attempt < 3; attempt++) {
      await catAction(catId, 'Xem tóm tắt'); await page.waitForNetworkIdle({ idleTime: 300 });
      check(`pointer_summary_stays_open_${attempt}`, Boolean(await page.$('[data-category-summary]')));
      await page.locator('[data-category-summary]').click();
      check(`summary_content_click_does_not_close_${attempt}`, Boolean(await page.$('[data-category-summary]')));
      await page.keyboard.press('Escape'); await page.waitForSelector('[data-category-summary]', { hidden: true });
    }
    await readyTrigger(`[data-category-menu="${catId}"]`); await page.waitForSelector('[data-category-actions]');
    await settled('[data-category-actions]');
    await page.focus('[data-category-actions] [role=menuitem]'); await page.keyboard.press('ArrowDown');
    result.keyboardFocus = await page.evaluate(() => document.activeElement?.textContent);
    check('keyboard_selection_targets_summary_item', result.keyboardFocus?.includes('Xem tóm tắt'));
    await page.keyboard.press('Enter');
    await page.waitForNetworkIdle({ idleTime: 300 });
    check('keyboard_summary_stays_open', Boolean(await page.$('[data-category-summary]')));
    await shot('category-summary-pointer-desktop.png');
    await page.locator('[data-chat-input]').click(); await page.waitForSelector('[data-category-summary]', { hidden: true });
    check('genuine_outside_click_closes_summary', !await page.$('[data-category-summary]'));
    await page.setViewport({ width: 390, height: 844 }); await page.waitForSelector('.workspace-mobile-navigation[data-state=open]'); await settled('.workspace-mobile-navigation');
    await catAction(catId, 'Xem tóm tắt'); await page.waitForNetworkIdle({ idleTime: 300 });
    check('mobile_pointer_summary_stays_open', Boolean(await page.$('[data-category-summary]')));
    await shot('category-summary-pointer-mobile.png');
    check('opening_summary_never_regenerates_saved_content', !calls.some(call => call.endpoint.endsWith('/refresh-summary')));
    check('no_uncaught_errors', !result.errors.length, result.errors);
    check('no_unexpected_requests', !result.unexpected.length, result.unexpected);
  } else {
  check('old_knowledge_page_is_replaced_by_sources_shelf', new URL(page.url()).pathname === '/chat' && !await page.$('.knowledge-workspace') && Boolean(await page.$('[data-sidebar-resources][aria-pressed=true]')));
  check('labels_are_collapsed_by_default', await page.$eval('.source-label-toggle', el => el.getAttribute('aria-expanded') === 'false') && !await page.$(`[data-source-id="${docId}"]`));
  check('select_all_and_batch_delete_are_icon_only_toolbar_controls', await page.$eval('.source-select-all', el => !el.textContent.trim()) && Boolean(await page.$('[data-source-batch-toggle]')));
  await expandLabels(); await page.waitForSelector(`[data-source-id="${docId}"]`);
  check('labels_and_files_have_own_menus_and_source_checkboxes', Boolean(await page.$(`[data-category-menu="${catId}"]`)) && Boolean(await page.$(`[data-source-menu="${docId}"]`)) && (await page.$$('.source-library input[type=checkbox]')).length >= 3);
  check('enriched_and_pending_enrichment_are_distinct', await page.$eval('[data-source-library]', el => el.innerText.includes('Đã làm giàu') && el.innerText.includes('Đang làm giàu')));
  await shot('sources-desktop.png');
  await readyTrigger('[data-source-organize]');
  check('organize_menu_contains_only_label_commands', await page.$eval('[data-source-organize-menu]', el => el.querySelectorAll('[role=menuitem]').length === 2 && !el.textContent.includes('Tất cả các nguồn')));
  await page.keyboard.press('Escape');
  await filter('Nguồn chưa gắn nhãn');
  check('unlabelled_filter_hides_labelled_sources', !await page.$(`[data-source-id="${docId}"]`) && Boolean(await page.$(`[data-source-id="${secondId}"]`)));
  await filter('Tất cả các nguồn');
  await filter('Chế độ xem danh sách');
  await readyTrigger('[aria-label="Thứ tự nguồn"]'); await choose('[role=menuitemradio]', 'Kích thước lớn nhất');
  check('size_sort_orders_largest_first', await page.$eval('[data-source-id]', el => el.getAttribute('data-source-id') === '44000000-0000-4000-8000-000000000002'));
  await filter('Chế độ xem danh sách');
  await page.click('[data-source-processing]'); await page.waitForSelector('[data-source-progress-list]');
  check('progress_opens_file_list_with_backend_percentage', await page.$eval(`[data-progress-id="${secondId}"] progress`, el => el.value === 20));
  docs[1].processing_progress = 65;
  await page.waitForFunction(id => document.querySelector(`[data-progress-id="${id}"] progress`)?.value === 65, { timeout: 10000 }, secondId);
  check('progress_updates_from_polled_backend_without_reopening', true);
  await shot('source-progress-desktop.png');
  docs[1].status = 'READY_ENRICHED'; docs[1].processing_step = 'ENRICHMENT_COMPLETE'; docs[1].processing_progress = 100;
  await page.waitForFunction(id => document.querySelector(`[data-progress-id="${id}"]`)?.textContent.includes('Đã làm giàu'), { timeout: 10000 }, secondId);
  check('progress_keeps_completed_row_and_stops_counting_it_as_active', await page.$eval('[data-source-processing]', el => el.textContent.includes('0')));
  await page.keyboard.press('Escape'); await page.waitForSelector('[data-source-progress-list]', { hidden: true });
  await catAction(catId, 'Xem tóm tắt');
  await page.waitForSelector('[data-category-summary]');
  check('summary_is_anchored_popover_without_centered_overlay', Boolean(await page.$('.source-library-popover')) && !await page.$('[data-radix-dialog-overlay]'));
  check('category_summary_reuses_saved_content_without_ai_call', await page.$eval('[data-category-summary]', el => el.innerText.includes('Tóm tắt danh mục cũ')) && !calls.some(call => call.endpoint.endsWith('/refresh-summary')));
  await shot('category-summary.png');
  await page.keyboard.press('Escape');
  await page.waitForSelector('[data-category-summary]', { hidden: true });
  await organize('Thêm nhãn'); await page.waitForSelector('[data-source-name-input]');
  await page.type('[data-source-name-input]', 'Nhãn thủ công'); await page.click('[data-source-save]');
  await page.waitForSelector('[data-source-name-input]', { hidden: true });
  check('create_label_uses_persisted_category_api', cats.some(cat => cat.name === 'Nhãn thủ công'));
  const createdId = cats.find(cat => cat.name === 'Nhãn thủ công').id;
  await catAction(createdId, 'Đổi tên'); await page.waitForSelector('[data-source-name-input]');
  await page.$eval('[data-source-name-input]', el => { el.select(); }); await page.type('[data-source-name-input]', 'Nhãn đã đổi'); await page.click('[data-source-save]');
  await page.waitForSelector('[data-source-name-input]', { hidden: true });
  check('rename_label_uses_existing_update_contract', cats.find(cat => cat.id === createdId).name === 'Nhãn đã đổi');
  await page.click(`[data-source-menu="${docId}"]`);
  await choose('[data-source-actions] [role=menuitem]', 'Chuyển đến');
  await page.waitForSelector('[data-source-label-options]');
  await choose('[data-source-label-options] [role=menuitem]', 'Nhãn đã đổi');
  await expandLabels();
  await page.waitForFunction(({ id, label }) => document.querySelector(`[data-source-category="${label}"]`)?.parentElement.querySelector(`[data-source-id="${id}"]`), {}, { id: docId, label: createdId });
  check('move_to_label_persists_single_category_assignment', docs[0].category_id === createdId);
  await docAction(secondId, 'AI phân loại');
  await page.waitForFunction(() => document.querySelector('.source-library-message')?.textContent.includes('Đã gửi phân loại'));
  check('explicit_ai_categorization_uses_existing_tool', calls.some(call => call.endpoint.endsWith(`${secondId}/categorize`) && call.method === 'POST'));
  await catAction(catId, 'Xem tóm tắt'); await page.waitForSelector('[data-category-summary]');
  await choose('.source-library-dialog > button', 'Cập nhật tóm tắt AI');
  await page.waitForFunction(() => document.querySelector('[data-category-summary]')?.textContent.includes('Tóm tắt mới'));
  check('category_ai_summary_refresh_is_explicit_and_persisted', calls.filter(call => call.endpoint.endsWith('/refresh-summary')).length === 1);
  await page.waitForFunction(() => [...document.querySelectorAll('.source-library-dialog button')].some(button => button.textContent.includes('Cập nhật tóm tắt AI') && !button.disabled));
  await page.keyboard.press('Escape'); await page.waitForSelector('[data-category-summary]', { hidden: true });
  await page.waitForFunction(() => !document.querySelector('[role=dialog]') && !document.querySelector('[data-add-source]').disabled && getComputedStyle(document.body).pointerEvents !== 'none');
  await page.click('[data-add-source]'); await page.waitForSelector('[data-library-upload]'); await settled('.source-library-popover');
  check('upload_dropzone_is_full_width_and_generous', await page.$eval('[data-source-dropzone]', el => el.getBoundingClientRect().height >= 160 && el.getBoundingClientRect().width >= el.parentElement.clientWidth - 40));
  await shot('source-upload-desktop.png');
  const beforeVideo = calls.filter(call => call.endpoint.endsWith('/presigned-upload')).length;
  await (await page.$('[data-library-upload]')).uploadFile(path.join(root, 'scripts/fixtures/source-disabled.mp4'));
  await page.waitForFunction(() => document.querySelector('.source-library-dialog [role=alert]')?.textContent.includes('video_not_supported'));
  check('disabled_video_never_reaches_upload_api', calls.filter(call => call.endpoint.endsWith('/presigned-upload')).length === beforeVideo);
  await page.$eval('[data-source-dropzone]', el => { const data = new DataTransfer(); data.items.add(new File(['Synthetic source for upload and label fixture.'], 'source-upload.txt', { type: 'text/plain' })); el.dispatchEvent(new DragEvent('drop', { bubbles: true, cancelable: true, dataTransfer: data })); });
  await page.waitForSelector('[data-library-upload]', { hidden: true });
  check('file_upload_uses_presign_put_confirm_and_categorization', calls.some(call => call.endpoint === '/api/fixture-upload' && call.method === 'PUT') && docs.some(doc => doc.title === 'source-upload.txt') && calls.some(call => call.endpoint.endsWith('/presigned-confirm')));
  await docAction(docId, 'Tải về'); await page.waitForNetworkIdle();
  await readyTrigger('[aria-label="Lịch sử tải về"]'); await page.waitForSelector('.source-history li');
  check('download_history_separates_heading_filename_and_timestamp', await page.$eval('.source-history', el => Boolean(el.querySelector('h3') && el.querySelector('li span') && el.querySelector('li time'))));
  await shot('source-history-desktop.png');
  await page.evaluate(() => document.documentElement.classList.add('dark'));
  check('dark_history_heading_is_visually_distinct_from_file_items', await page.$eval('.source-history', el => getComputedStyle(el).backgroundColor !== 'rgb(255, 255, 255)' && getComputedStyle(el.querySelector('h3')).color !== getComputedStyle(el.querySelector('li span')).color));
  await shot('source-history-dark.png');
  await page.evaluate(() => document.documentElement.classList.remove('dark')); await page.keyboard.press('Escape');
  await docAction(docId, 'Lưu trữ'); await page.waitForFunction(id => !document.querySelector(`[data-source-id="${id}"]`), {}, docId);
  check('source_archive_removes_active_row_without_delete', docs[0].status === 'ARCHIVED' && !docs[0].deleted);
  await filter('Nguồn lưu trữ'); await page.waitForSelector('[data-source-view="archived"]'); await page.waitForSelector(`[data-source-id="${docId}"]`, { visible: true });
  await docAction(docId, 'Khôi phục'); await page.waitForFunction(id => !document.querySelector(`[data-source-id="${id}"]`), {}, docId);
  await filter('Nguồn lưu trữ'); await page.waitForSelector('[data-source-view="active"]'); await page.waitForSelector(`[data-source-id="${docId}"]`, { visible: true });
  check('restore_uses_real_restore_contract', docs[0].status === 'READY_BASIC' && calls.some(call => call.endpoint.endsWith('/restore')));
  await docAction(docId, 'Đổi tên nguồn'); await page.waitForSelector('[data-source-name-input]');
  failRename = true; await page.$eval('[data-source-name-input]', el => el.select()); await page.type('[data-source-name-input]', 'Đổi tên.txt'); await page.click('[data-source-save]');
  await page.waitForFunction(() => document.querySelector('.source-library-dialog [role=alert]')?.textContent.includes('Rename failure'));
  check('rename_failure_keeps_dialog_and_original_name', docs[0].title === 'Hoc-lieu-A.txt' && Boolean(await page.$('[data-source-save]')));
  failRename = false; await page.click('[data-source-save]'); await page.waitForSelector('[data-source-save]', { hidden: true });
  check('source_rename_is_server_backed_and_identity_unchanged', docs[0].title === 'Đổi tên.txt' && docs[0].id === docId && calls.some(call => call.endpoint.endsWith('/title') && call.method === 'PATCH'));
  await page.click(`[data-source-id="${docId}"] .source-document`); await page.waitForSelector('[data-reader-pane] .embedded-document-viewer');
  await page.waitForSelector('[data-reader-file-tabs] [role=tab]');
  const firstNode = await page.$('[data-reader-pane] .embedded-document-viewer');
  await page.click(`[data-source-id="${secondId}"] .source-document`); await page.waitForFunction(() => document.querySelectorAll('[data-reader-file-tabs] [role=tab]').length === 2);
  check('opening_second_file_creates_another_tab', (await page.$$('[data-reader-file-tabs] [role=tab]')).length === 2);
  check('reader_has_no_duplicate_top_header_or_mime_subtitle', !await page.$('[data-reader-pane] .document-viewer-toolbar') && Boolean(await page.$('[role=tabpanel]:not([hidden]) .reader-source-toolbar [data-viewer-download]')));
  check('reader_expand_is_beside_download', await page.$eval('[role=tabpanel]:not([hidden]) [data-viewer-expand]', el => el.previousElementSibling.hasAttribute('data-viewer-download')));
  await page.click('[role=tabpanel]:not([hidden]) [data-viewer-expand]'); await page.waitForSelector('.workspace-reader.reader-expanded');
  await page.click('[role=tabpanel]:not([hidden]) [data-viewer-expand]'); await page.waitForSelector('.workspace-reader:not(.reader-expanded)');
  await page.click(`[id="reader-tab-${docId}"]`);
  check('switching_file_tabs_preserves_first_viewer_node', await page.evaluate(node => node.isConnected && !node.closest('[role=tabpanel]').hidden, firstNode));
  await page.click(`[data-source-id="${docId}"] .source-document`);
  check('reopening_file_does_not_duplicate_tab', (await page.$$('[data-reader-file-tabs] [role=tab]')).length === 2);
  await shot('multiple-files-desktop.png');
  await page.click(`[data-close-reader-tab="${docId}"]`);
  check('closing_one_file_keeps_other_reader_tab', (await page.$$('[data-reader-file-tabs] [role=tab]')).length === 1 && await page.$eval('[data-reader-file-tabs] [role=tab]', el => el.id.endsWith('000000000002')));
  await page.click('[aria-label="Đóng trình đọc"]');
  await page.waitForSelector('[data-reader-pane]', { hidden: true });
  const selectBefore = await page.$eval('[data-source-id] input', el => el.checked);
  await readyTrigger('[data-source-batch-toggle]');
  check('bulk_delete_has_separate_selection_from_chat_sources', await page.$eval('[data-source-id] input', el => !el.checked) && selectBefore === true);
  await page.click(`[data-source-id="${docId}"] input`); await page.click(`[data-source-id="${secondId}"] input`); await page.click('[data-source-bulk-delete]');
  await page.waitForSelector('[data-confirm-source-delete]');
  check('bulk_confirmation_lists_exact_two_sources', await page.$eval('.source-delete-list', el => el.children.length === 2));
  await page.keyboard.press('Escape'); await page.waitForSelector('[data-confirm-source-delete]', { hidden: true });
  check('cancel_bulk_delete_has_no_backend_side_effect', !docs.some(doc => doc.deleted));
  await page.click('[data-source-bulk-delete]'); await page.waitForSelector('[data-confirm-source-delete]');
  failDelete = secondId; await page.click('[data-confirm-source-delete]');
  await page.waitForFunction(() => document.querySelector('.source-delete-list')?.children.length === 1);
  check('partial_bulk_failure_keeps_only_failed_file_selected', docs[0].deleted && !docs[1].deleted && await page.$eval('.source-delete-list', el => el.innerText.includes('Hoc-lieu-B')));
  failDelete = null; await page.click('[data-confirm-source-delete]'); await page.waitForSelector('[data-confirm-source-delete]', { hidden: true });
  check('retry_bulk_deletes_only_remaining_failure', docs[1].deleted && calls.filter(call => call.endpoint === `/api/v1/documents/${docId}` && call.method === 'DELETE').length === 1);
  check('bulk_delete_does_not_touch_unselected_uploaded_source', !docs.find(doc => doc.title === 'source-upload.txt').deleted);
  docs[0].deleted = false; docs[1].deleted = false;
  await page.click('[aria-label="Làm mới học liệu"]'); await page.waitForSelector(`[data-source-id="${docId}"]`);
  await page.click('[aria-label="Hủy chọn"]');
  await catAction(catId, 'Xóa nhãn'); await page.waitForSelector('[data-confirm-source-delete]'); await page.click('[data-confirm-source-delete]'); await page.waitForSelector('[data-confirm-source-delete]', { hidden: true });
  check('deleting_label_keeps_source_files', !cats.some(cat => cat.id === catId) && !docs.some(doc => doc.deleted) && docs[1].category_id === null);
  const baseCount = docs.length;
  for (let index = 0; index < 120; index++) docs.push({ ...docs[0], id: crypto.randomUUID(), title: `Page fixture ${index}.txt`, deleted: false });
  await page.locator('[aria-label="Làm mới học liệu"]').click();
  await page.waitForFunction(count => document.querySelectorAll('[data-source-id]').length === count, {}, docs.length);
  const paged = await page.$$eval('[data-source-id]', elements => elements.map(el => el.dataset.sourceId));
  check('source_catalog_fetches_beyond_first_50_or_100_items', paged.length === docs.length && new Set(paged).size === docs.length && calls.some(call => call.query.includes('skip=100')));
  docs.splice(baseCount);
  role = 'VIEWER';
  await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-source-library] [data-source-id]');
  await expandLabels();
  check('viewer_can_read_but_add_is_disabled', await page.$eval('[data-add-source]', el => el.disabled));
  await page.click(`[data-source-menu="${docId}"]`); await page.waitForSelector('[data-source-actions]');
  check('viewer_mutating_menu_items_are_disabled', await page.$$eval('[data-source-actions] [role=menuitem]', els => els.filter(el => /Đổi tên|Xóa nguồn|Chuyển đến/.test(el.textContent)).every(el => el.getAttribute('aria-disabled') === 'true')));
  await page.keyboard.press('Escape');
  role = 'OWNER'; await page.reload({ waitUntil: 'networkidle2' }); await page.waitForFunction(() => document.querySelector('[data-add-source]') && !document.querySelector('[data-add-source]').disabled);
  await page.setViewport({ width: 390, height: 844 }); await page.waitForSelector('.workspace-mobile-navigation[data-state=open]'); await settled('.workspace-mobile-navigation');
  check('mobile_source_list_has_no_horizontal_overflow', await page.$eval('[data-source-library]', el => el.scrollWidth <= el.clientWidth + 1 && el.getBoundingClientRect().right <= innerWidth));
  await shot('sources-mobile.png');
  await readyTrigger('[data-add-source]'); await page.waitForSelector('[data-source-dropzone]'); await settled('.source-library-popover');
  check('mobile_upload_popover_fits_viewport', await page.$eval('.source-library-popover', el => { const r = el.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1 && r.bottom <= innerHeight + 1; }));
  await shot('source-upload-mobile.png'); await page.keyboard.press('Escape'); await page.waitForSelector('.source-library-popover', { hidden: true });
  await expandLabels(); await page.waitForSelector(`[data-source-id="${docId}"]`);
  await page.locator(`[data-source-id="${docId}"] .source-document`).click(); await page.waitForSelector('[data-reader-pane]'); await settled('.workspace-mobile-reader');
  check('mobile_opening_file_closes_sources_drawer', !await page.$('.workspace-mobile-navigation[data-state=open]') && Boolean(await page.$('[data-reader-pane]')));
  await shot('reader-mobile.png');
  check('no_uncaught_errors', !result.errors.length, result.errors);
  check('no_unexpected_requests', !result.unexpected.length, result.unexpected);
  }
} catch (error) {
  result.errors.push(error.stack); result.checks.push({ name: 'harness_completed', passed: false, detail: error.message });
  if (page) await page.screenshot({ path: path.join(output, 'failure.png') }).catch(() => {});
} finally {
  await browser.close(); result.after = await fingerprint();
  result.api_calls = calls.map(({ endpoint, method, query }) => ({ endpoint, method, query }));
  result.checks.push({ name: 'source_unchanged', passed: JSON.stringify(result.before) === JSON.stringify(result.after) });
  await writeFile(path.join(output, 'result.json'), JSON.stringify(result, null, 2)); console.log(`Receipt: ${output}`);
  if (result.errors.length || result.checks.some(check => !check.passed)) process.exitCode = 1;
}
