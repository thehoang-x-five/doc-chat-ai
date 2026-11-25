// Authenticated read-only serving probe. Never submits Chat/model or edits existing data.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

const output = path.resolve('test-results', `file-library-serving-${Date.now()}`);
await mkdir(output, { recursive: true });
const workspace = '322ee8a9-ddc2-445d-9f71-af0b9f91829b';
const failedRoom = 'bf0cb57a-fead-43d9-98c6-c294fb29742f';
const result = { scope: 'Read-only huhuhu serving UI/API; no model requests, creation, deletion or configuration writes.', checks: [], browser_errors: [], writes: [], screenshots: [] };
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); console.log(`${passed ? 'PASS' : 'FAIL'} ${name}`); };
const py = code => execFileSync('docker', ['exec', '-w', '/app', 'thedocai-backend', 'python', '-c', code], { encoding: 'utf8', maxBuffer: 1024 * 1024 });
let session, browser;
try {
  session = JSON.parse(py(`import asyncio,json,logging
from sqlalchemy import select,func
from uuid import UUID,uuid4
from app.db.models import User,Workspace,RefreshToken
from app.db.session import AsyncSessionLocal,async_engine
from app.core.security import create_token_pair
from evaluation.huhuhu_workspace_acceptance import protected_snapshot
async def main():
 async with AsyncSessionLocal() as db:
  u=await db.scalar(select(User).where(func.lower(User.email)=='52300065@student.tdtu.edu.vn',User.is_active.is_(True)))
  w=await db.get(Workspace,UUID('${workspace}')); assert u and w and w.name=='huhuhu' and w.owner_id==u.id
  before=await protected_snapshot(db); sid=uuid4(); pair,digest,expiry=create_token_pair(str(u.id),u.role_global,str(sid))
  db.add(RefreshToken(id=sid,user_id=u.id,token_hash=digest,expires_at=expiry,ip_address='127.0.0.1')); await db.commit()
  value={'session_id':str(sid),'access_token':pair.access_token,'refresh_token':pair.refresh_token,'before':before,'user':{'id':str(u.id),'email':u.email,'name':u.full_name or '', 'role':'admin' if u.role_global=='ADMIN' else 'user','createdAt':u.created_at.isoformat()}}
 await async_engine.dispose(); return value
logging.disable(logging.CRITICAL)
print(json.dumps(asyncio.run(main())))`));
  result.protected_before = session.before;
  const api = async route => {
    const response = await fetch(`http://localhost:8000/api/v1${route}`, { headers: { Authorization: `Bearer ${session.access_token}` }, signal: AbortSignal.timeout(30000) });
    assert.ok(response.ok, `${response.status} ${route}`); return response.json();
  };
  const catalog = await api('/chat/capabilities');
  check('serving_catalog_lists_json_without_granting_authority', catalog.file_formats.includes('json') && catalog.authorization_evaluated === false);
  const jsonFiles = await api(`/study/files?workspace_id=${workspace}&format=json`);
  check('serving_json_filter_accepts_native_format_without_creating_files', Array.isArray(jsonFiles.items) && jsonFiles.items.every(file => file.format === 'json'));
  const listed = await api(`/study/files?workspace_id=${workspace}`);
  result.listed_files = listed.items;
  check('real_library_excludes_failed_word', !listed.items.some(file => file.id === '22ebdcaa-8823-56ee-a07d-4bfa4602cca6'));
  check('file_metadata_identifies_its_origin', listed.items.length > 0 && listed.items.every(file => file.source_kind && file.source_title));
  let inspected = 0;
  for (const file of listed.items) {
    const preview = await api(`/study/artifacts/${file.id}`);
    const download = await fetch(`http://localhost:8000/api/v1/study/artifacts/${file.id}/download`, { headers: { Authorization: `Bearer ${session.access_token}` } });
    assert.ok(preview.content_markdown?.trim() && download.ok && (await download.arrayBuffer()).byteLength > 0);
    inspected++;
  }
  result.inspected_files = inspected;
  check('all_listed_files_preview_and_download', inspected === listed.items.length && inspected > 0);
  const denied = await fetch('http://localhost:8000/api/v1/study/artifacts/22ebdcaa-8823-56ee-a07d-4bfa4602cca6/download', { headers: { Authorization: `Bearer ${session.access_token}` } });
  check('historical_failed_word_download_denied', denied.status === 409);
  const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  const page = await browser.newPage();
  page.on('pageerror', error => result.browser_errors.push(error.message));
  page.on('request', request => { if (new URL(request.url()).pathname.startsWith('/api/') && request.method() !== 'GET' && request.method() !== 'OPTIONS') result.writes.push({ route: new URL(request.url()).pathname, method: request.method() }); });
  const checkMenuWithoutDeleting = async (surface, count) => {
    if (await page.$('[data-chat-panel=group]')) { await page.click('[data-chat-panel=group] .chat-panel-header [aria-label="Đóng"]'); await page.waitForSelector('[data-chat-panel=group]', { hidden: true }); }
    await page.waitForSelector('[data-chat-actions]:not(:disabled)'); await page.click('[data-chat-actions]'); await page.waitForSelector('[data-chat-actions-menu]');
    check(`serving_${surface}_menu_has_scoped_actions`, (await page.$$('[data-chat-actions-menu] [role=menuitem]')).length === count);
    const disabled = await page.$eval('[data-chat-delete-conversation]', el => el.getAttribute('aria-disabled') === 'true');
    if (disabled) { check(`serving_${surface}_delete_unavailable_without_room`, true); await page.keyboard.press('Escape'); await page.waitForSelector('[data-chat-actions-menu]', { hidden: true }); return; }
    const before = result.writes.length;
    await page.click('[data-chat-delete-conversation]'); await page.waitForSelector('[data-chat-action-confirm]');
    await page.locator('[role=alertdialog] button').filter(el => el.textContent === 'Hủy').click(); await page.waitForSelector('[role=alertdialog]', { hidden: true });
    check(`serving_${surface}_delete_cancel_sends_no_write`, result.writes.length === before);
  };
  await page.goto('http://localhost:5173', { waitUntil: 'networkidle2' });
  await page.evaluate(({ session, workspace }) => {
    localStorage.setItem('accessToken', session.access_token); localStorage.setItem('refreshToken', session.refresh_token);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: session.user, accessToken: session.access_token, refreshToken: session.refresh_token, accessTokenExpiresAt: new Date(Date.now() + 900000).toISOString() }));
    localStorage.setItem('currentWorkspaceId', workspace); localStorage.setItem('ocr_ink_language', 'vi'); localStorage.setItem('theme', 'dark');
  }, { session, workspace });
  await page.setViewport({ width: 1440, height: 960 });
  await page.goto(`http://localhost:5173/chat?workspace_id=${workspace}&conversation_id=${failedRoom}`, { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-chat-files]');
  await page.waitForFunction(() => [...document.querySelectorAll('[data-answer-body]')].filter(body => /kiểm chứng xong|dịch vụ AI hiện chưa/.test(body.textContent)).length === 2);
  await checkMenuWithoutDeleting('chat', 3);
  check('failed_historical_message_has_no_download_or_export', await page.$$eval('[data-answer-body]', bodies => {
    const failed = bodies.filter(body => /kiểm chứng xong|dịch vụ AI hiện chưa/.test(body.textContent));
    return failed.length === 2 && failed.every(body => !body.querySelector('[data-agent-file]') && !body.parentElement.querySelector('[data-document-export]'));
  }));
  await page.click('[data-chat-files]'); await page.waitForSelector('[data-chat-panel=files] [data-file-type]');
  await page.waitForFunction(() => document.querySelector('[data-chat-panel=files] [aria-busy]')?.getAttribute('aria-busy') === 'false');
  const firstFile = listed.items.find(file => file.conversation_id && !file.draft);
  assert.ok(firstFile, 'A saved conversation file is required for the real preview/navigation check');
  await page.click(`[data-file-open="${firstFile.id}"]`); await page.waitForSelector('[data-file-preview-content]');
  check('real_file_name_opens_content_preview', await page.$eval('[data-file-preview-content]', el => Boolean(el.textContent.trim())));
  await page.click(`[data-file-source="${firstFile.id}"]`); await page.waitForSelector('[data-file-preview]', { hidden: true });
  check('real_file_source_opens_original_conversation', new URL(page.url()).searchParams.get('conversation_id') === firstFile.conversation_id);
  await page.waitForSelector('[data-chat-files]'); await page.click('[data-chat-files]'); await page.waitForSelector('[data-chat-panel=files] [data-file-type]');
  for (const format of ['docx', 'pdf', 'xlsx', 'pptx', 'csv', 'json', 'txt', 'md', 'image']) {
    await page.click('[data-file-type]'); await page.waitForSelector(`[data-file-type-option=${format}]`); await page.click(`[data-file-type-option=${format}]`);
    await page.waitForSelector('[role=listbox]', { hidden: true });
    check(`serving_filter_${format}`, await page.$eval('[data-file-type]', (el, value) => el.textContent.includes(value === 'image' ? 'Hình ảnh' : value.toUpperCase()), format));
  }
  for (const width of [1440, 390, 320]) {
    await page.setViewport({ width, height: 960 });
    check(`serving_file_panel_fits_${width}`, await page.$eval('[data-chat-panel=files]', el => el.scrollWidth <= el.clientWidth + 1 && el.getBoundingClientRect().right <= innerWidth + 1));
    const name = `files-${width}.png`; await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name);
  }
  const groups = await api(`/agents/groups?workspace_id=${workspace}&limit=50&offset=0`);
  if (groups.items.length) {
    await page.goto(`http://localhost:5173/agents?view=groups&workspace_id=${workspace}`, { waitUntil: 'networkidle2' }); await page.waitForSelector('[data-group-directory] [data-group-card]');
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: 960 });
      check(`serving_group_directory_compact_${width}`, await page.$$eval('[data-group-directory] [data-group-card]', rows => { const el = document.querySelector('.agents-page-content > [data-group-directory]'), r = el.getBoundingClientRect(), p = el.parentElement.getBoundingClientRect(); return r.width <= 1040 && r.left - p.left >= 11 && p.right - r.right >= 11 && Math.abs((r.left - p.left) - (p.right - r.right)) <= 18 && rows.length > 0 && rows.every(row => row.getBoundingClientRect().height <= 90 && getComputedStyle(row.querySelector('h3')).fontSize === '13px'); }));
      const name = `group-directory-${width}.png`; await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name);
    }
    await page.click('[data-group-configure]'); await page.waitForSelector('[data-chat-panel=group] [data-group-edit-name]');
    check('serving_group_configuration_opens_its_chat_profile_not_another_page', new URL(page.url()).pathname === '/chat' && new URL(page.url()).searchParams.get('conversation_id') === groups.items[0].conversation_id && !await page.$('.agent-group-detail'));
    await page.waitForSelector('[data-chat-context=group] [data-chat-group]');
    await checkMenuWithoutDeleting('group', 3);
    await page.waitForSelector('[data-chat-group]'); await page.click('[data-chat-group]'); await page.waitForSelector('[data-group-view=profile]:not(:disabled)');
    const selectView = async view => {
      await page.waitForSelector(`[data-group-view=${view}]`); await page.click(`[data-group-view=${view}]`);
      await page.waitForFunction(value => document.querySelector('[data-chat-panel=group]')?.dataset.groupActiveView === value, {}, view);
    };
    check('serving_group_combined_profile_identity', !!await page.$('[data-group-profile-form] [data-group-edit-name]'));
    check('serving_group_combined_profile_members', !!await page.$('[data-group-profile-form] [data-group-members] [data-group-coordinator]'));
    check('serving_group_combined_profile_resources_and_pins', !!await page.$('[data-group-profile-form] [data-group-resources]') && !!await page.$('[data-group-profile-form] [data-group-whiteboard]'));
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: 960 });
      check(`serving_combined_group_header_fits_${width}`, await page.$eval('[data-chat-panel=group] .chat-panel-header', el => el.scrollWidth <= el.clientWidth + 1 && getComputedStyle(el.querySelector('h3')).fontSize === '13px'));
      const name = `combined-group-profile-${width}.png`; await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name);
    }
    check('group_old_files_section_removed', !await page.$('[data-agent-files]'));
    await selectView('tasks');
    await page.waitForSelector('[data-group-tasks], [data-group-tasks-empty]');
    check('serving_group_tasks_projects_public_history_or_explicit_empty_state', !!await page.$('[data-group-tasks], [data-group-tasks-empty]') && !await page.$('[data-group-config-footer]'));
    check('serving_group_tasks_is_a_compact_header_tab', await page.$eval('[data-group-view=tasks]', el => el.getAttribute('aria-selected') === 'true' && el.title === 'Nhiệm vụ' && el.getBoundingClientRect().width === 26 && el.getBoundingClientRect().height === 26));
    const tasksShot = 'group-tasks-serving-320.png'; await page.screenshot({ path: path.join(output, tasksShot) }); result.screenshots.push(tasksShot);
    await selectView('profile');
    check('serving_group_files_trigger_below_bound_documents', await page.$eval('[data-group-resources] [data-agent-files-section]', el => el.previousElementSibling?.textContent.includes('Học liệu được gắn')));
    check('serving_files_section_has_title_separate_from_view_button', await page.$eval('[data-agent-files-section]', el => el.querySelector('h4')?.textContent === 'Tệp đã tạo' && el.querySelector('[data-agent-files-trigger]')?.textContent === 'Xem tệp'));
    await page.locator('[data-group-resources] [data-agent-files-trigger]').click(); await page.waitForSelector('[data-group-file-library]');
    check('serving_file_popover_has_no_outer_border_rounding_or_padding', await page.$eval('[data-agent-files-popover]', el => { const s = getComputedStyle(el); return [s.borderTopWidth, s.borderRightWidth, s.borderBottomWidth, s.borderLeftWidth, s.borderTopLeftRadius, s.borderTopRightRadius, s.borderBottomLeftRadius, s.borderBottomRightRadius, s.paddingTop, s.paddingRight, s.paddingBottom, s.paddingLeft].every(value => parseFloat(value) === 0); }));
    const scoped = await api(`/study/files?workspace_id=${workspace}&conversation_id=${groups.items[0].conversation_id}`);
    check('group_files_api_is_room_scoped', scoped.items.every(file => file.conversation_id === groups.items[0].conversation_id));
    check('group_files_view_present', !!await page.$('[data-group-file-library] [data-file-type]'));
    check('group_files_only_in_profile_not_chat_header', !await page.$('[data-chat-files]'));
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-agent-files-popover]', { hidden: true });
    await page.click('[data-chat-panel=group] [aria-label="Đóng"]'); await page.waitForSelector('[data-chat-panel=group]', { hidden: true });
  }
  await page.setViewport({ width: 1440, height: 960 });
  await page.goto(`http://localhost:5173/agents?view=personal&workspace_id=${workspace}`, { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-agent-row]');
  check('directory_header_title_is_14px', await page.$eval('[data-agents-breadcrumb] h1', el => getComputedStyle(el).fontSize === '14px'));
  for (const width of [1440, 390, 320]) {
    await page.setViewport({ width, height: 960 });
    check(`serving_personal_directory_compact_${width}`, await page.$$eval('[data-agent-directory-row]', rows => { const el = document.querySelector('.agents-page-content > [data-agent-manager]'), r = el.getBoundingClientRect(), p = el.parentElement.getBoundingClientRect(); return r.width <= 1040 && r.left - p.left >= 11 && p.right - r.right >= 11 && Math.abs((r.left - p.left) - (p.right - r.right)) <= 18 && rows.length > 0 && rows.every(row => row.getBoundingClientRect().height <= 90 && getComputedStyle(row.querySelector('h3')).fontSize === '13px'); }));
    const name = `personal-directory-${width}.png`; await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name);
  }
  await page.click('[data-agent-row]');
  await page.waitForFunction(() => location.pathname !== '/agents');
  await page.waitForSelector('[data-agent-detail-new], [data-chat-context=agent]');
  check('directory_agent_opens_chat_entry_not_split_editor', !await page.$('[data-agent-list]'));
  await checkMenuWithoutDeleting('agent', 7);
  await page.click('[data-agent-profile-open]'); await page.waitForSelector('[data-agent-profile-tab=configure]'); await page.click('[data-agent-profile-tab=configure]'); await page.waitForSelector('[data-agent-compact-actions]');
  check('serving_configuration_compact_actions_without_version_heading', await page.$eval('[data-agent-form]', el => { const a = el.querySelector('[data-agent-save]'), b = el.querySelector('[data-agent-history]'), save = a.getBoundingClientRect(), history = b.getBoundingClientRect(); return !el.querySelector('h3') && save.height === 28 && history.height === 28 && save.width <= 120 && history.width <= 120 && a.textContent.trim() === 'Lưu' && b.textContent.trim() === 'Phiên bản' && Math.abs(save.top - history.top) < 1; }));
  check('serving_agent_files_trigger_below_bound_documents', await page.$eval('[data-agent-profile-panel] [data-agent-files-section]', el => el.previousElementSibling?.textContent.includes('Học liệu được gắn')));
  await page.locator('[data-agent-profile-panel] [data-agent-files-trigger]').click(); await page.waitForSelector('[data-agent-file-library] [data-file-type]');
  check('serving_agent_files_inside_configuration_popover_not_header_tab', !await page.$('[data-chat-files]') && await page.$$eval('[data-agent-profile-tab]', tabs => tabs.map(tab => tab.dataset.agentProfileTab).join(',') === 'configure,memory,history') && Boolean(await page.$('[data-agent-files-popover]')));
  const agentId = await page.$eval('[data-agent-file-library]', el => el.dataset.agentFileLibrary);
  const agentFiles = await api(`/study/files?workspace_id=${workspace}&agent_id=${agentId}`);
  const agentImages = await api(`/chat/workspace/${workspace}/images?agent_id=${agentId}`);
  check('serving_agent_scoped_files_and_images_api', Array.isArray(agentFiles.items) && Array.isArray(agentImages));
  await page.waitForFunction(() => document.querySelector('[data-agent-file-library] [aria-busy]')?.getAttribute('aria-busy') === 'false');
  check('serving_agent_scoped_files_no_error', !await page.$('[data-agent-file-library] [role=alert]'));
  await page.screenshot({ path: path.join(output, 'agent-profile-files.png') }); result.screenshots.push('agent-profile-files.png');
  await page.setViewport({ width: 1440, height: 960 });
  await page.goto('http://localhost:5173/agents?view=personal&new=1', { waitUntil: 'networkidle2' }); await page.waitForSelector('[data-agent-name]');
  await page.locator('[data-agent-name]').fill('QA unsaved navigation only');
  const allAgents = '.workspace-desktop-navigation [data-agent-sidebar] a[href="/agents?view=personal"]';
  await page.click(allAgents); await page.waitForSelector('[data-agent-confirm]');
  await page.locator('[role=alertdialog] button').filter(el => el.textContent === 'Hủy').click(); await page.waitForSelector('[role=alertdialog]', { hidden: true });
  check('real_all_agents_cancel_retains_unsaved_draft', await page.$eval('[data-agent-name]', el => el.value === 'QA unsaved navigation only'));
  await page.click(allAgents); await page.waitForSelector('[data-agent-confirm]'); await page.click('[data-agent-confirm]'); await page.waitForSelector('[data-agent-form]', { hidden: true });
  check('real_all_agents_returns_to_directory_without_saving', !!await page.$('[data-agent-row]'));
  check('no_model_or_data_writes', result.writes.length === 0);
  check('no_browser_errors', result.browser_errors.length === 0);
} catch (error) {
  result.error = error.stack; process.exitCode = 1;
  if (browser) {
    const pages = await browser.pages(), failed = pages.at(-1);
    if (failed) {
      result.failure_url = failed.url();
      result.failure_header = await failed.$eval('[data-chat-header-right]', el => ({ html: el.outerHTML, width: innerWidth, buttons: [...el.querySelectorAll('button')].map(button => ({ label: button.getAttribute('aria-label'), rect: button.getBoundingClientRect().toJSON() })) })).catch(() => null);
      await failed.screenshot({ path: path.join(output, 'failure.png') });
    }
  }
}
finally {
  if (browser) await browser.close();
  if (session) {
    result.protected_after = JSON.parse(py(`import asyncio,json,logging
from uuid import UUID
from datetime import datetime,timezone
from sqlalchemy import update
from app.db.models import RefreshToken
from app.db.session import AsyncSessionLocal,async_engine
from evaluation.huhuhu_workspace_acceptance import protected_snapshot
async def main():
 async with AsyncSessionLocal() as db:
  await db.execute(update(RefreshToken).where(RefreshToken.id==UUID('${session.session_id}')).values(revoked_at=datetime.now(timezone.utc))); await db.commit()
  after=await protected_snapshot(db)
 await async_engine.dispose(); return after
logging.disable(logging.CRITICAL)
print(json.dumps(asyncio.run(main())))`));
    result.evaluation_session_revoked = true;
    check('protected_data_unchanged', JSON.stringify(result.protected_before) === JSON.stringify(result.protected_after));
  }
  result.passed = !result.error && result.checks.every(check => check.passed);
  if (!result.passed) process.exitCode = 1;
  await writeFile(path.join(output, 'result.json'), JSON.stringify(result, null, 2));
  console.log(JSON.stringify({ output, passed: result.passed, checks: result.checks.length, error: result.error }));
}
