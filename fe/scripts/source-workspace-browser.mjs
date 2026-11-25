// Serving UI + real retained synthetic messages, no API/model doubles or new AI turns.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const [receiptName, ownerEmail] = process.argv.slice(2);
const polish = process.argv.includes('--ui-polish');
const capabilities = process.argv.includes('--capability-checks');
assert.match(receiptName || '', /^agent-workspace-acceptance-[a-z0-9-]+\.json$/);
assert.match(ownerEmail || '', /^[^\s@]+@[^\s@]+$/);
const receipt = JSON.parse(await readFile(path.join(root, 'server/evaluation/results', receiptName), 'utf8'));
const fileTurn = receipt.cases.find(item => item.expected === 'file' && item.passed);
const sourceTurn = receipt.cases.find(item => item.expected === 'supported' && item.surface === 'group' && item.passed);
const chatTurn = receipt.cases.find(item => item.expected === 'supported' && item.surface === 'chat' && item.passed);
assert.ok(fileTurn && sourceTurn && chatTurn, 'Completed actual Chat, file and group-source cases required');
const workspace = receipt.workspace_id;
assert.match(workspace, /^[0-9a-f-]{36}$/);
const output = path.join(root, 'fe/test-results', `source-workspace-${Date.now()}`);
const result = { scope: 'Serving5173, retained actual model replies, isolated service-issued owner session. No new model turns or Google consent test.', workspace_id: workspace, checks: [], screenshots: [], errors: [] };
if (capabilities) result.scope += ' Capability fault injection aborts one discovery GET; stored conversations and all other API responses are real.';
const archiveOriginals = new Map();
const check = (name, ok) => { result.checks.push({ name, passed: Boolean(ok) }); console.log(`${ok ? 'PASS' : 'FAIL'} ${name}`); assert.ok(ok, name); };
const python = `import asyncio,json,logging
from sqlalchemy import select,func
from uuid import UUID,uuid4
from app.db.models import User,Workspace,RefreshToken
from app.db.session import AsyncSessionLocal,async_engine
from app.core.security import create_token_pair
async def main():
 async with AsyncSessionLocal() as db:
  users=list(await db.scalars(select(User).where(func.lower(User.email)==${JSON.stringify(ownerEmail.toLowerCase())},User.is_active.is_(True))))
  assert len(users)==1
  u=users[0]; w=await db.get(Workspace,UUID('${workspace}'))
  assert w and w.owner_id==u.id and w.name.startswith('Kiểm thử Agent')
  sid=uuid4(); pair,digest,expiry=create_token_pair(str(u.id),u.role_global,str(sid))
  db.add(RefreshToken(id=sid,user_id=u.id,token_hash=digest,expires_at=expiry,ip_address='127.0.0.1')); await db.commit()
  value={'session_id':str(sid),'workspace_id':str(w.id),'access_token':pair.access_token,'refresh_token':pair.refresh_token,'expires_in':pair.expires_in,'user':{'id':str(u.id),'email':u.email,'name':u.full_name or '', 'role':'admin' if u.role_global=='ADMIN' else 'user','createdAt':u.created_at.isoformat()}}
 await async_engine.dispose(); return value
logging.disable(logging.CRITICAL)
print(json.dumps(asyncio.run(main())))`;
const fixture = JSON.parse(execFileSync('docker', ['exec', '-w', '/app', 'thedocai-backend', 'python', '-c', python], { cwd: root, encoding: 'utf8', maxBuffer: 1048576 }));
const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
let browser;
try {
  await mkdir(output, { recursive: true });
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
  const page = await browser.newPage();
  let streamPosts = 0, webRequests = 0, capabilityRequests = 0;
  page.on('pageerror', error => result.errors.push(error.message));
  page.on('request', request => {
    if (new URL(request.url()).pathname === '/api/v1/chat/stream' && request.method() === 'POST') streamPosts++;
    if (new URL(request.url()).pathname.startsWith('/api/v1/chat/research')) webRequests++;
    if (new URL(request.url()).pathname === '/api/v1/chat/capabilities') capabilityRequests++;
  });
  await page.goto('http://localhost:5173', { waitUntil: 'networkidle2' });
  await page.evaluate(s => {
    localStorage.setItem('accessToken', s.access_token); localStorage.setItem('refreshToken', s.refresh_token);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: s.user, accessToken: s.access_token, refreshToken: s.refresh_token, accessTokenExpiresAt: new Date(Date.now() + s.expires_in * 1000).toISOString() }));
    localStorage.setItem('currentWorkspaceId', s.workspace_id); localStorage.setItem('ocr_ink_language', 'vi'); localStorage.setItem('theme', 'dark');
  }, fixture);
  await page.setViewport({ width: 1440, height: 960 });
  const inspectComposerMenu = async surface => {
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: 960 });
      await page.click('[data-chat-add-toggle]');
      await page.waitForSelector('[data-chat-add-menu]');
      if (surface === 'chat') await page.waitForFunction(() => !document.querySelector('[data-chat-image-input]').disabled);
      await page.waitForFunction(() => !document.querySelector('[data-chat-add-menu]').getAnimations().some(animation => animation.playState === 'running'));
      check(`composer_menu_compact_type_${surface}_${width}`, await page.$eval('[data-chat-add-menu]', el => {
        const titles = [...el.querySelectorAll('[data-chat-add-title]')];
        const descriptions = [...el.querySelectorAll('[data-chat-add-description]')];
        return titles.length === 4 && descriptions.length === 3
          && titles.every(item => getComputedStyle(item).fontSize === '13px')
          && descriptions.every(item => getComputedStyle(item).fontSize === '11px');
      }));
      check(`composer_menu_fits_${surface}_${width}`, await page.$eval('[data-chat-add-menu]', el => {
        const box = el.getBoundingClientRect();
        return box.left >= 0 && box.right <= innerWidth && box.top >= 0 && box.bottom <= innerHeight
          && [...el.querySelectorAll('button, span')].every(item => item.scrollWidth <= item.clientWidth + 1);
      }));
      check(`composer_media_readiness_${surface}_${width}`, await page.$eval('[data-chat-add-menu]', (el, surface) => {
        const image = el.querySelector('[data-chat-image-input]');
        const generation = el.querySelector('[data-chat-image-generation]');
        return image.disabled === (surface !== 'chat') && generation.disabled === (surface !== 'chat');
      }, surface));
      const filename = `composer-${surface}-${width}.png`;
      await page.screenshot({ path: path.join(output, filename) }); result.screenshots.push(filename);
      await page.click('[data-chat-add-toggle]');
      await page.waitForSelector('[data-chat-add-menu]', { hidden: true });
    }
    await page.setViewport({ width: 1440, height: 960 });
  };
  const route = id => `http://localhost:5173/chat?workspace_id=${workspace}&conversation_id=${id}`;
  await page.goto(route(chatTurn.conversation_id), { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-chat-messages] button[aria-label^="Nguồn "]', { timeout: 60000 });
  await page.waitForSelector('[data-chat-context=chat] [data-memory-scope=personal]');
  check('ordinary_chat_has_personal_memory_not_group_profile', await page.$('[data-chat-group]') === null);
  check('ordinary_reply_has_no_source_info_icon', await page.$('[data-chat-messages] [aria-label="Thông tin nguồn"], [data-chat-messages] [aria-label="Source details"], [data-source-policy], [data-source-details]') === null);
  check('ordinary_reply_keeps_real_inline_citation', await page.$('[data-chat-messages] button[aria-label^="Nguồn "]') !== null);
  await page.click('[data-chat-messages] button[aria-label^="Nguồn "]');
  await page.waitForSelector('[data-reader-pane] [role=tab][aria-selected=true]');
  check('ordinary_citation_still_opens_its_source_reader', await page.$('[data-reader-load-error]') === null);
  await page.click('[data-reader-pane] [aria-label="Đóng trình đọc"]');
  await page.waitForSelector('[data-reader-pane]', { hidden: true });
  if (polish) await inspectComposerMenu('chat');
  // Test a carried personal-memory pane across an in-app room switch, not only full reload.
  if (!await page.$('[data-chat-panel=memory]')) await page.click('[data-memory-scope=personal]');
  await page.waitForSelector('[data-chat-panel=memory]');
  await page.waitForSelector(`[data-conversation-row="${sourceTurn.conversation_id}"] [data-conversation-id]`);
  await page.click(`[data-conversation-row="${sourceTurn.conversation_id}"] [data-conversation-id]`);
  await page.waitForSelector('[data-chat-context=group]');
  check('switching_to_group_never_keeps_personal_memory_panel', await page.$('[data-chat-panel=memory]') === null && await page.$('[data-chat-memory]') === null);
  await page.click('[data-chat-group]'); await page.waitForSelector('[data-group-overview]');
  await page.click('[data-group-reviewed-memory]'); await page.waitForSelector('[data-agent-memory=group]');
  check('group_memory_is_accessible_inside_group_profile', await page.$('[data-agent-memory=agent]') === null && await page.$('[data-chat-panel=memory]') === null);
  await page.click('[data-chat-panel=group] button[aria-label="Đóng"]');
  await page.goto(route(fileTurn.conversation_id), { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-agent-answer-files] [data-agent-file]', { timeout: 60000 });
  const directAgent = await page.evaluate(async workspace => {
    const id = document.querySelector('[data-responding-agent]').getAttribute('data-responding-agent');
    const response = await fetch(`/api/v1/agents/${id}?workspace_id=${workspace}`, { headers: { Authorization: `Bearer ${localStorage.getItem('accessToken')}` } });
    if (!response.ok) throw new Error(`Cannot load current Agent: ${response.status}`);
    const agent = await response.json(); return { id: agent.id, revision: agent.current_revision };
  }, workspace);
  await page.goto(`${route(fileTurn.conversation_id)}&agent_id=${directAgent.id}&agent_revision=${directAgent.revision}`, { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-chat-context=agent] [data-agent-profile-open]');
  check('direct_agent_header_does_not_show_group_profile', await page.$('[data-chat-group]') === null);
  if (polish) await inspectComposerMenu('agent');
  await page.click('[data-agent-profile-open]'); await page.waitForSelector('[data-agent-profile-panel]');
  await page.click('[data-agent-profile-tab=memory]'); await page.waitForSelector('[data-agent-memory=agent]');
  check('direct_memory_opens_current_agent_not_personal_memori', new URL(page.url()).pathname === '/chat' && await page.$('[data-agent-profile-panel]') !== null && await page.$('[data-chat-panel=memory]') === null);
  await page.goto(route(fileTurn.conversation_id), { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-agent-answer-files] [data-agent-file]');
  check('file_and_spoken_reply_have_one_root_avatar', await page.evaluate(() => document.querySelectorAll('[data-responding-agent]').length === 1 && document.querySelectorAll('[data-agent-reply]').length === 0));
  check('spoken_file_confirmation_is_visible', await page.$eval('[data-chat-messages]', el => el.textContent.includes('qa-review.md')));
  check('direct_reply_has_no_source_info_icon', await page.$('[data-chat-messages] [aria-label="Thông tin nguồn"], [data-chat-messages] [aria-label="Source details"], [data-source-policy], [data-source-details]') === null);
  await page.screenshot({ path: path.join(output, 'file-with-spoken-answer.png') }); result.screenshots.push('file-with-spoken-answer.png');
  await page.reload({ waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-agent-answer-files] [data-agent-file]');
  check('f5_preserves_session_and_combined_reply', new URL(page.url()).pathname === '/chat');
  await page.waitForSelector(`[data-conversation-menu="${fileTurn.conversation_id}"]`);
  await page.click(`[data-conversation-menu="${fileTurn.conversation_id}"]`);
  await page.waitForSelector('[data-conversation-actions]');
  await page.evaluate(() => [...document.querySelectorAll('[data-conversation-actions] [role=menuitem]')].find(item => item.textContent.toLowerCase().includes('bong bóng'))?.click());
  await page.waitForSelector('[data-floating-chat]');
  check('actual_floating_chat_has_no_mode_label', await page.$eval('[data-floating-chat]', el => !el.textContent.includes('Học liệu + AI') && !el.textContent.includes('Chỉ học liệu') && !el.textContent.includes('Chỉ AI')));
  if (polish) {
    check('floating_title_is_compact_and_regular', await page.$eval('[data-floating-chat-title]', el => getComputedStyle(el).fontSize === '12px' && getComputedStyle(el).fontWeight === '400'));
    check('floating_user_prompt_uses_neutral_muted_background', await page.$eval('[data-floating-message-role=user]', el => {
      const sample = document.createElement('i'); sample.style.backgroundColor = 'hsl(var(--muted))'; document.body.append(sample);
      const same = getComputedStyle(el).backgroundColor === getComputedStyle(sample).backgroundColor; sample.remove(); return same;
    }));
  }
  await page.screenshot({ path: path.join(output, 'floating-chat.png') }); result.screenshots.push('floating-chat.png');
  await page.click('[data-floating-chat] button[title="Đóng"]');
  await page.goto(route(sourceTurn.conversation_id), { waitUntil: 'networkidle2' });
  await page.waitForSelector('[data-agent-reply] button[aria-label^="Nguồn "]', { timeout: 60000 });
  check('peer_renders_its_own_real_citation', await page.$('[data-agent-reply] button[aria-label^="Nguồn "]') !== null);
  check('group_replies_have_no_source_info_icon', await page.$('[data-chat-messages] [aria-label="Thông tin nguồn"], [data-chat-messages] [aria-label="Source details"], [data-source-policy], [data-source-details]') === null);
  await page.waitForSelector('[data-chat-context=group] [data-chat-group]');
  check('group_header_has_profile_but_no_personal_memory_or_agent_settings', await page.evaluate(() => Boolean(document.querySelector('[data-chat-group]')) && !document.querySelector('[data-chat-memory], [data-agent-configure], [data-agent-history-open]')));
  await page.click('[data-agent-reply] button[aria-label^="Nguồn "]');
  await page.waitForSelector('[data-reader-pane] [role=tab][aria-selected=true]');
  check('peer_citation_still_opens_its_source_reader', await page.$('[data-reader-load-error]') === null);
  await page.click('[data-reader-pane] [aria-label="Đóng trình đọc"]');
  await page.waitForSelector('[data-reader-pane]', { hidden: true });
  if (polish) {
    await inspectComposerMenu('group');
    const choose = async text => {
      const item = await page.waitForFunction(text => [...document.querySelectorAll('[data-conversation-actions] [role=menuitem]')].find(el => el.textContent.trim() === text), {}, text);
      await item.asElement().click();
    };
    await page.goto(`${route(sourceTurn.conversation_id)}&agent_group=1`, { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-agent-sidebar]');
    await page.waitForSelector('[data-agent-sidebar] a[href*="agent_group=1"]', { timeout: 60000 });
    check('group_names_use_compact_sidebar_type', await page.$$eval('[data-agent-sidebar] a[href*="agent_group=1"]', links => links.length > 0 && links.every(el => getComputedStyle(el).fontSize === '12px')));
    const row = `[data-conversation-row="${sourceTurn.conversation_id}"]`;
    await page.hover(`${row} [data-conversation-id]`);
    check('conversation_and_menu_share_one_hover_background', await page.$eval(row, el => {
      const menu = el.querySelector('[data-conversation-menu]'), link = el.querySelector('[data-conversation-id]');
      return getComputedStyle(el).backgroundColor !== 'rgba(0, 0, 0, 0)' && [link, menu].every(child => getComputedStyle(child).backgroundColor === 'rgba(0, 0, 0, 0)');
    }));
    const adjacent = await page.$eval('[data-conversation-select]', el => el.nextElementSibling.hasAttribute('data-conversation-archive-toggle'));
    check('archive_toggle_is_next_to_multiselect', adjacent);
    for (const [kind, turn] of [['group', sourceTurn], ['agent', fileTurn]]) {
      await page.goto(`${route(turn.conversation_id)}${kind === 'group' ? '&agent_group=1' : ''}`, { waitUntil: 'networkidle2' });
      await page.waitForSelector(`[data-conversation-menu="${turn.conversation_id}"]`, { timeout: 60000 });
      const original = await page.evaluate(async id => {
        const r = await fetch(`/api/v1/chat/conversations/${id}`, { headers: { Authorization: `Bearer ${localStorage.getItem('accessToken')}` } });
        if (!r.ok) throw new Error(`Cannot read test room: ${r.status}`); return r.json();
      }, turn.conversation_id);
      assert.equal(original.workspace_id, workspace); assert.equal(original.is_archived, false);
      archiveOriginals.set(turn.conversation_id, original.is_archived);
      await page.click(`[data-conversation-menu="${turn.conversation_id}"]`); await choose('Lưu trữ');
      await page.waitForFunction(id => !document.querySelector(`[data-conversation-row="${id}"]`), {}, turn.conversation_id);
      await page.waitForSelector('[data-conversation-archive-toggle]'); await page.click('[data-conversation-archive-toggle]');
      await page.waitForSelector('[data-conversation-timeline][data-archived=true]');
      await page.waitForSelector(`[data-conversation-row="${turn.conversation_id}"]`);
      check(`${kind}_archive_list_contains_saved_room`, true);
      if (kind === 'group') {
        await page.waitForFunction(id => !document.querySelector(`[data-agent-sidebar] a[href*="conversation_id=${id}"][href*="agent_group=1"]`), { timeout: 15000 }, turn.conversation_id);
        check('archived_group_is_not_in_quick_groups', await page.$(`[data-agent-sidebar] a[href*="conversation_id=${turn.conversation_id}"][href*="agent_group=1"]`) === null);
      }
      await page.click(`[data-conversation-id="${turn.conversation_id}"]`); await page.reload({ waitUntil: 'networkidle2' });
      await page.waitForSelector('[data-conversation-timeline][data-archived=true]');
      check(`${kind}_archive_view_survives_open_and_f5`, new URL(page.url()).searchParams.get('archive') === '1');
      await page.click(`[data-conversation-menu="${turn.conversation_id}"]`); await choose('Hủy lưu trữ');
      await page.waitForFunction(id => !document.querySelector(`[data-conversation-row="${id}"]`), {}, turn.conversation_id);
      await page.click('[data-conversation-archive-toggle]');
      await page.waitForSelector('[data-conversation-timeline][data-archived=false]');
      await page.waitForSelector(`[data-conversation-row="${turn.conversation_id}"]`);
      check(`${kind}_restore_returns_room_to_active_list`, true);
    }
    await page.click('[data-sidebar-resources]'); await page.waitForSelector('[data-source-filter]');
    await page.click('[data-source-organize]'); await page.waitForSelector('[data-source-organize-menu]');
    check('source_organize_has_two_label_commands_only', await page.$eval('[data-source-organize-menu]', el => el.querySelectorAll('[role=menuitem]').length === 2 && !el.textContent.includes('Tất cả các nguồn')));
    await page.keyboard.press('Escape');
    await page.click('[data-source-filter]'); await page.waitForSelector('[data-source-filter-menu]');
    check('source_filter_has_four_choices', await page.$eval('[data-source-filter-menu]', el => el.querySelectorAll('[role^=menuitem]').length === 4));
    await page.screenshot({ path: path.join(output, 'separate-source-filter.png') }); result.screenshots.push('separate-source-filter.png');
    await page.keyboard.press('Escape');
    await page.goto(`http://localhost:5173/settings?workspace_id=${workspace}`, { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-settings-workspace]');
    check('settings_no_longer_contains_archive_section', await page.$('[data-settings-section=archived]') === null);
    await page.goto(`http://localhost:5173/settings?section=archived&workspace_id=${workspace}`, { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-conversation-timeline][data-archived=true]');
    check('old_settings_archive_link_redirects_preserving_workspace', new URL(page.url()).pathname === '/chat' && new URL(page.url()).searchParams.get('workspace_id') === workspace);
    await page.goto(`${route(sourceTurn.conversation_id)}&agent_group=1`, { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-agent-reply]');
    await page.screenshot({ path: path.join(output, 'compact-agent-sidebar.png') }); result.screenshots.push('compact-agent-sidebar.png');
  }
  for (const width of [1440, 390, 320]) {
    await page.setViewport({ width, height: 960 });
    check(`no_horizontal_overflow_${width}`, await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    const name = `group-source-${width}.png`;
    await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name);
  }
  if (await page.$('[data-chat-panel=group]')) {
    await page.click('[data-chat-panel=group] button[aria-label="Đóng"]');
    await page.waitForSelector('[data-chat-panel=group]', { hidden: true });
  }
  for (const width of [1440, 390, 320]) {
    await page.setViewport({ width, height: 960 });
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    check(`actual_chat_answer_fits_without_profile_overlay_${width}`, await page.$eval('[data-chat-messages]', el => {
      const rect = el.getBoundingClientRect();
      return rect.width > 0 && rect.left >= 0 && rect.right <= innerWidth + 1 && el.scrollWidth <= el.clientWidth + 1;
    }));
    const name = `chat-answer-${width}.png`;
    await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name);
  }
  if (capabilities) {
    await page.setViewport({ width: 1440, height: 960 });
    await page.setRequestInterception(true);
    const holdDiscovery = request => {
      if (new URL(request.url()).pathname !== '/api/v1/chat/capabilities') void request.continue();
    };
    page.on('request', holdDiscovery);
    const before = capabilityRequests;
    await page.goto(route(chatTurn.conversation_id), { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-chat-context=chat]');
    check('capability_discovery_is_lazy_until_menu_opens', capabilityRequests === before);
    const pendingRequest = page.waitForRequest(request => new URL(request.url()).pathname === '/api/v1/chat/capabilities');
    await page.click('[data-chat-add-toggle]');
    const held = await pendingRequest;
    check('capability_pending_keeps_media_disabled', await page.$$eval('[data-chat-image-input], [data-chat-image-generation]', items => items.length === 2 && items.every(item => item.disabled)));
    await held.abort();
    await page.waitForFunction(() => document.querySelector('[data-chat-image-input]')?.title.includes('Chưa tải được'));
    check('capability_error_keeps_media_disabled', await page.$$eval('[data-chat-image-input], [data-chat-image-generation]', items => items.every(item => item.disabled)));
    page.off('request', holdDiscovery);
    await page.setRequestInterception(false);
    await page.click('[data-chat-add-toggle]');
    await page.waitForSelector('[data-chat-add-menu]', { hidden: true });
    const recoveredDiscovery = page.waitForResponse(response => new URL(response.url()).pathname === '/api/v1/chat/capabilities' && response.status() === 200);
    await page.click('[data-chat-add-toggle]');
    await recoveredDiscovery;
    await page.waitForSelector('[data-chat-add-menu]');
    await page.waitForFunction(() => {
      const input = document.querySelector('[data-chat-image-input]');
      return input !== null && !input.disabled;
    });
    result.capability_recovery = { requests_before: before, requests_after: capabilityRequests, stream_posts: streamPosts };
    check('capability_menu_reopen_recovers_without_model_request', capabilityRequests === before + 2);
    await page.click('[data-chat-add-toggle]');
    await page.evaluate(workspace => {
      const key = `chat-ui:${workspace}`;
      sessionStorage.setItem(key, JSON.stringify({ ...JSON.parse(sessionStorage.getItem(key) || '{}'), isImageGenMode: true }));
    }, workspace);
    await page.goto(route(sourceTurn.conversation_id), { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-chat-context=group]');
    await page.click('[data-chat-add-toggle]');
    await page.waitForSelector('[data-chat-image-generation]');
    check('unsupported_group_can_disable_persisted_image_mode', await page.$eval('[data-chat-image-generation]', item => !item.disabled && item.textContent.includes('Đang bật')));
    await page.click('[data-chat-image-generation]'); await page.click('[data-chat-add-toggle]');
    await page.waitForSelector('[data-chat-image-generation]');
    check('clearing_persisted_image_mode_does_not_enable_unsupported_media', await page.$eval('[data-chat-image-generation]', item => item.disabled && !item.textContent.includes('Đang bật')));
    await page.click('[data-chat-add-toggle]');
  }
  check('no_old_trace_or_mode_chip', await page.evaluate(() => !document.body.textContent.includes('Quy trình đa tác tử') && !document.querySelector('[data-floating-chat]')?.textContent.includes('Học liệu + AI')));
  check('inspection_and_reload_do_not_resubmit_model', streamPosts === 0);
  check('no_automatic_web_requests', webRequests === 0);
  check('no_browser_errors', result.errors.length === 0);
} catch (error) {
  result.error = error.stack; process.exitCode = 1;
  const pages = browser ? await browser.pages() : [];
  const page = pages.at(-1);
  if (page) {
    result.failure_links = await page.$$eval('[data-agent-sidebar] a', links => links.map(el => ({ href: el.getAttribute('href'), text: el.textContent })));
    await page.screenshot({ path: path.join(output, 'failure.png') }); result.screenshots.push('failure.png');
  }
}
finally {
  // Restore only the validated synthetic test rooms, even after a UI assertion fails.
  result.archive_states_restored = true;
  for (const [id, archived] of archiveOriginals) {
    try {
      const response = await fetch(`http://127.0.0.1:8000/api/v1/chat/conversations/${id}/archive?is_archived=${archived}`, { method: 'PUT', headers: { Authorization: `Bearer ${fixture.access_token}` } });
      assert.ok(response.ok); const value = await response.json(); assert.equal(value.workspace_id, workspace); assert.equal(value.is_archived, archived);
    } catch { result.archive_states_restored = false; result.error ||= 'Could not restore a synthetic test room archive state'; process.exitCode = 1; }
  }
  const cleanup = `import asyncio\nfrom uuid import UUID\nfrom sqlalchemy import update\nfrom datetime import datetime,timezone\nfrom app.db.models import RefreshToken\nfrom app.db.session import AsyncSessionLocal,async_engine\nasync def main():\n async with AsyncSessionLocal() as db:\n  await db.execute(update(RefreshToken).where(RefreshToken.id==UUID('${fixture.session_id}')).values(revoked_at=datetime.now(timezone.utc))); await db.commit()\n await async_engine.dispose()\nasyncio.run(main())`;
  execFileSync('docker', ['exec', '-w', '/app', 'thedocai-backend', 'python', '-c', cleanup], { cwd: root, stdio: 'pipe' });
  result.evaluation_session_revoked = true;
  if (browser) await browser.close();
  await mkdir(output, { recursive: true });
  await writeFile(path.join(output, 'result.json'), JSON.stringify(result, null, 2));
  console.log(JSON.stringify({ output, passed: !result.error && result.checks.every(item => item.passed), checks: result.checks.length, error: result.error }));
}
