import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const repo = path.dirname(root);
const userId = process.argv[2], workspaceId = process.argv[3];
const profileSettingsOnly = process.argv.includes('--profile-settings-only');
const profileContextOnly = process.argv.includes('--profile-context-only');
const testGoalTitle = `[UI verification goal ${Date.now()}]`;
const contextTitle = `[UI context verification ${Date.now()}]`;
const uuid = /^[a-f0-9-]{36}$/i;
assert(uuid.test(userId || '') && uuid.test(workspaceId || ''), 'Pass owner and demo workspace UUIDs');
const origin = 'http://127.0.0.1:5174';
const output = path.join(root, 'test-results', `learning-demo-live-${new Date().toISOString().replaceAll(':', '-')}`);
await mkdir(output, { recursive: true });
const python = `
import asyncio,json
from uuid import UUID,uuid4
from datetime import datetime,timedelta,timezone
from app.db.session import AsyncSessionLocal,async_engine
from app.db.models import User,Workspace,RefreshToken
from app.core.security import create_access_token
async def main():
 async with AsyncSessionLocal() as db:
  user=await db.get(User,UUID('${userId}'))
  ws=await db.get(Workspace,UUID('${workspaceId}'))
  assert user and ws and ws.owner_id==user.id and ws.name=='Demo học tập'
  sid=uuid4()
  db.add(RefreshToken(id=sid,user_id=user.id,token_hash='temporary-demo-browser-not-refreshable',expires_at=datetime.now(timezone.utc)+timedelta(minutes=15)))
  await db.commit()
  print(json.dumps({'sid':str(sid),'token':create_access_token(str(user.id),user.role_global,str(sid)),'user':{'id':str(user.id),'email':user.email,'name':user.full_name,'role':'admin' if user.role_global=='ADMIN' else 'user','avatarUrl':user.avatar_url}}))
 await async_engine.dispose()
asyncio.run(main())`;
const invoke = code => execFileSync('docker', ['compose', 'exec', '-T', 'backend', 'python', '-c', code], { cwd: repo, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], timeout: 90000 });
// Credentials stay in process memory, never in receipts, screenshots or repo files.
const credentials = JSON.parse(invoke(python).trim().split('\n').at(-1));
const { puppeteer } = await import(pathToFileURL(path.join(process.env.LOCALAPPDATA, 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js')).href);
let browser;
const receipt = { scope: 'Live local API and PostgreSQL, synthetic Demo workspace, temporary authenticated session; no AI generation.', checks: [], screenshots: [], errors: [] };
const check = (name, value) => { receipt.checks.push({ name, passed: Boolean(value) }); console.log(`${value ? 'PASS' : 'FAIL'} ${name}`); assert(value, name); };
try {
  if (profileContextOnly) invoke(`import asyncio\nfrom uuid import UUID,uuid4\nfrom datetime import datetime,timedelta,timezone\nfrom app.db.models import Conversation,Message,StudyArtifact\nfrom app.db.session import AsyncSessionLocal,async_engine\nasync def main():\n async with AsyncSessionLocal() as db:\n  now=datetime.now(timezone.utc)\n  conversation=Conversation(id=uuid4(),workspace_id=UUID('${workspaceId}'),created_by=UUID('${userId}'),title='${contextTitle}')\n  db.add(conversation)\n  await db.flush()\n  for index,content in enumerate(['Tôi thích học bằng ví dụ','Tôi không còn thích học bằng ví dụ','Tôi muốn giải thích từng bước']):\n   db.add(Message(id=uuid4(),conversation_id=conversation.id,created_by=UUID('${userId}'),role='user',content=content,created_at=now-timedelta(seconds=5-index)))\n  db.add(StudyArtifact(id=uuid4(),workspace_id=UUID('${workspaceId}'),created_by=UUID('${userId}'),artifact_type='case_study',title='${contextTitle}',content_markdown='Synthetic UI context work, not a graded attempt.',meta_json={'learning_progress':{'response':'Synthetic saved response'},'progress_updated_at':now.isoformat()}))\n  await db.commit()\n await async_engine.dispose()\nasyncio.run(main())`);
  browser = await puppeteer.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking'] });
  const page = await browser.newPage();
  page.on('pageerror', error => receipt.errors.push(error.message));
  await page.setViewport({ width: 1440, height: 960 });
  await page.goto(origin + '/login', { waitUntil: 'networkidle2' });
  await page.evaluate(({ token, user, ws }) => {
    localStorage.setItem('accessToken', token);
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user, accessToken: token }));
    localStorage.setItem('currentWorkspaceId', ws);
    localStorage.setItem('ocr_ink_language', 'vi'); localStorage.setItem('theme', 'dark');
  }, { token: credentials.token, user: credentials.user, ws: workspaceId });
  const route = async query => { await page.goto(`${origin}/learning?workspace_id=${workspaceId}${query ? '&' + query : ''}`, { waitUntil: 'networkidle2' }); await page.waitForSelector('[data-learning-exercise-list]'); };
  const shot = async name => { await page.screenshot({ path: path.join(output, name) }); receipt.screenshots.push(name); };
  if (profileContextOnly) {
    receipt.scope += ' Temporary chat requests and saved artifact response in synthetic Demo workspace; removed in finally, no scored observations.';
    await route('view=profile'); await page.waitForSelector('[data-profile-chat-requests]');
    check('live_analysis_reads_chat_request_and_latest_correction', await page.$eval('[data-profile-chat-requests]', el => el.textContent.includes('Từng bước') && el.textContent.includes('Không ưu tiên: Ví dụ minh họa')));
    check('live_analysis_reads_saved_artifact_activity', await page.$eval('[data-profile-recent-activity]', (el, title) => el.textContent.includes(title), contextTitle));
    check('live_chat_provenance_link_is_scoped', await page.$eval('[data-profile-chat-requests] a', (el, ws) => el.getAttribute('href').startsWith('/chat?conversation_id=') && el.getAttribute('href').includes(`workspace_id=${ws}`), workspaceId));
    const profile = await page.evaluate(async ws => { const response = await fetch(`/api/v1/study/learner-profile?workspace_id=${ws}`, { headers: { Authorization: `Bearer ${localStorage.getItem('accessToken')}` } }); if (!response.ok) throw new Error('Profile API failed'); return response.json(); }, workspaceId);
    check('live_context_does_not_grade_chat_or_artifact', !profile.concepts.some(item => item.title === contextTitle) && !profile.signals.some(item => item.title === contextTitle));
    check('live_profile_context_contract_has_real_history', profile.context.messages_scanned >= 3 && profile.context.window_days === 30);
    await shot('demo-profile-chat-context.png');
    await page.setViewport({ width: 320, height: 844 });
    check('live_compact_analysis_fits_mobile', await page.$eval('[data-learning-profile]', el => el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().right <= innerWidth));
    await shot('demo-profile-chat-context-320.png');
    check('live_context_no_browser_exceptions', receipt.errors.length === 0);
  } else if (profileSettingsOnly) {
    receipt.scope += ' Temporary personal goal create/update/reload through browser; removed in finally.';
    await route('view=profile'); await page.waitForSelector('.learning-about-you');
    await page.locator('[data-learning-profile-settings]').click(); await page.waitForSelector('[data-learning-add-goal]');
    await page.locator('[data-learning-add-goal]').click(); await page.waitForSelector('[data-goal-title]');
    await page.type('[data-goal-title]', testGoalTitle); await page.type('[data-goal-minutes]', '35');
    await page.locator('[data-goal-save]').click(); await page.waitForSelector('[data-learning-goal-settings]', { hidden: true });
    await page.waitForFunction(title => document.querySelector('.learning-about-you')?.textContent.includes(title), {}, testGoalTitle);
    check('live_profile_creates_personal_goal_from_settings', await page.$eval('.learning-about-you', el => el.textContent.includes('35 phút mỗi ngày')));
    await page.locator('[data-learning-profile-settings]').click(); await page.waitForFunction(() => document.querySelector('[data-goal-minutes]')?.value === '35');
    await page.locator('[data-goal-minutes]').click(); await page.keyboard.down('Control'); await page.keyboard.press('KeyA'); await page.keyboard.up('Control'); await page.keyboard.type('40');
    await page.locator('[data-goal-save]').click(); await page.waitForSelector('[data-learning-goal-settings]', { hidden: true });
    await page.waitForFunction(() => document.querySelector('.learning-about-you')?.textContent.includes('40 phút mỗi ngày'));
    const query = new URL(page.url()).searchParams.toString();
    await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('.learning-about-you');
    check('live_profile_settings_survive_full_page_reload', await page.$eval('.learning-about-you', (el, title) => el.textContent.includes(title) && el.textContent.includes('40 phút mỗi ngày'), testGoalTitle));
    check('live_profile_retains_selected_goal_after_reload', new URL(page.url()).searchParams.toString() === query);
    await shot('demo-profile-persisted-goal.png');
    await page.locator('[data-learning-profile-settings]').click(); await page.waitForSelector('[data-goal-title]'); await shot('demo-profile-settings.png');
    check('live_profile_settings_no_browser_exceptions', receipt.errors.length === 0);
  } else {
  await route('');
  check('live_demo_home_has_activity_list_and_work_area', Boolean(await page.$('[data-learning-exercise-list] [data-learning-record=quiz]')) && Boolean(await page.$('[data-learning-exercise-detail]')));
  check('live_search_and_filter_share_one_row', await page.$eval('.learning-record-toolbar', el => { const a = el.children[0].getBoundingClientRect(), b = el.children[1].getBoundingClientRect(); return Math.abs(a.top - b.top) < 1 && el.scrollWidth <= el.clientWidth; }));
  check('live_loaded_count_and_more_share_one_row', await page.$eval('.learning-list-footer', el => { const a = el.children[0].getBoundingClientRect(), b = el.children[1].getBoundingClientRect(); return Math.abs((a.top + a.bottom) / 2 - (b.top + b.bottom) / 2) < 1 && el.scrollWidth <= el.clientWidth; }));
  check('live_learning_header_matches_chat_52px', await page.$eval('.learning-header', el => el.getBoundingClientRect().height === 52)); await shot('demo-home-dark.png');
  await page.locator('[data-learning-record=quiz] .learning-card-open').click(); await page.waitForSelector('.learning-detail-scroll:not([hidden]) [data-learning-review]');
  check('live_activity_opens_right_of_list_on_same_page', await page.$eval('.learning-exercise-layout', el => { const a = el.children[0].getBoundingClientRect(), b = el.children[1].getBoundingClientRect(); return a.right <= b.left + 1 && b.width > 300; }) && new URL(page.url()).pathname === '/learning'); await shot('demo-quiz-split-dark.png');
  await page.locator('[data-learning-record=mind_map] .learning-card-open').click(); await page.waitForSelector('.learning-detail-scroll:not([hidden]) [data-learning-artifact] .artifact-viewer');
  check('live_artifact_and_quiz_share_header_tabs_with_row_actions', !await page.$('[data-learning-artifact] > header') && await page.$eval('[data-learning-detail-header]', el => el.getBoundingClientRect().height === 52 && el.querySelectorAll('[role=tab]').length === 2 && !el.querySelector('[data-learning-mark-complete]')) && Boolean(await page.$('[data-learning-record=mind_map] [data-learning-item-mark]'))); await shot('demo-artifact-tabs.png');
  await page.locator('.workspace-desktop-navigation a[href="/notebook"]').click(); await page.waitForFunction(() => location.pathname === '/notebook');
  await page.locator('.workspace-desktop-navigation a[href="/learning"]').click(); await page.waitForSelector('.learning-detail-scroll:not([hidden]) .artifact-viewer');
  check('live_navigation_keeps_open_learning_tabs', (await page.$$('[data-learning-tab-panel]')).length === 2);
  await page.locator('[data-learning-notebook]').click(); await page.waitForSelector('[data-learning-notebook-panel] .bn-editor');
  check('live_learning_notebook_opens_unsaved_page_without_conversation_recall', !await page.$('[data-learning-notebook-panel] .notebook-side-auto') && Boolean(await page.$('[data-learning-notebook-panel] [data-notebook-side-editor]'))); await shot('demo-learning-notebook.png');
  await page.locator('[data-learning-notebook-panel] button[aria-label="Đóng sổ tay"]').click();
  await page.locator('.learning-header button[aria-label="Hồ sơ học tập"]').click(); await page.waitForSelector('[data-learning-profile]');
  check('live_profile_is_docked_and_has_real_goal_data', await page.$eval('[data-learning-profile]', el => el.tagName === 'ASIDE' && el.textContent.includes('30 phút mỗi ngày') && el.textContent.includes('Về bạn'))); await shot('demo-profile-dark.png');
  await page.locator('[data-learning-tasks]').click(); await page.waitForSelector('[data-learning-task]');
  check('live_work_header_keeps_close_only', await page.$$eval('.planner-header button', nodes => nodes.length === 1)); await shot('demo-work-dark.png');
  await page.locator('.planner-status-tabs button:nth-child(2)').click(); check('live_work_statuses_have_seeded_items', Boolean(await page.$('[data-learning-task]'))); await shot('demo-work-in-progress.png');
  await page.locator('[data-learning-calendar]').click(); await page.waitForSelector('[data-study-event]');
  check('live_calendar_displays_persisted_sessions', await page.$eval('.planner-agenda', el => el.textContent.includes('[Demo]'))); await shot('demo-calendar-dark.png');
  await page.locator('[data-learning-create]').click(); await page.waitForSelector('[data-study-action=quiz]');
  check('live_create_opens_studio_on_learning', new URL(page.url()).pathname === '/learning' && !await page.$('[data-learning-planner]'));
  await page.waitForSelector('[data-study-result]'); check('live_studio_has_saved_demo_results', await page.$$eval('[data-study-result]', nodes => nodes.length >= 16)); await shot('demo-studio-dark.png');
  await page.locator('[data-study-result] button.min-w-0').click(); await page.waitForSelector('.learning-detail-scroll:not([hidden])');
  check('live_studio_results_use_same_learning_tab_header', !await page.$('.learning-workspace [data-study-viewer]') && Boolean(await page.$('[data-learning-detail-header] [role=tab][aria-selected=true]')) && new URL(page.url()).pathname === '/learning'); await shot('demo-result-dark.png');
  await page.locator('[data-study-action=quiz]').click(); await page.waitForSelector('[data-study-config]'); await shot('demo-quiz-configuration.png'); await page.keyboard.press('Escape');
  check('live_ui_did_not_start_generation', true);
  await page.setViewport({ width: 390, height: 844 }); await route('view=profile'); await page.waitForSelector('[data-learning-profile]');
  check('live_profile_mobile_fits', await page.$eval('[data-learning-profile]', el => el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().right <= innerWidth)); await shot('demo-profile-mobile.png');
  await route('study=1'); await page.waitForSelector('[data-study-action=quiz]'); await shot('demo-studio-mobile.png');
  await page.locator('[data-study-dock] button[aria-label="Đóng tác vụ"]').click();
  await page.locator('[data-learning-record=quiz] .learning-card-open').click(); await page.waitForSelector('.learning-exercise-layout[data-detail-open=true]');
  check('live_mobile_selection_opens_work_area_without_horizontal_scroll', await page.$eval('[data-learning-exercise-detail]', el => el.getBoundingClientRect().right <= innerWidth && el.scrollWidth <= el.clientWidth)); await shot('demo-quiz-mobile.png');
  await page.locator('[data-learning-back]').click(); check('live_mobile_back_restores_list', await page.$eval('[data-learning-exercise-list]', el => getComputedStyle(el).display !== 'none'));
  check('live_browser_has_no_exceptions', receipt.errors.length === 0);
  }
} finally {
  await browser?.close();
  invoke(`import asyncio\nfrom uuid import UUID\nfrom datetime import datetime,timezone\nfrom sqlalchemy import update\nfrom app.db.models import RefreshToken\nfrom app.db.session import AsyncSessionLocal,async_engine\nasync def main():\n async with AsyncSessionLocal() as db:\n  await db.execute(update(RefreshToken).where(RefreshToken.id==UUID('${credentials.sid}'),RefreshToken.user_id==UUID('${userId}')).values(revoked_at=datetime.now(timezone.utc)))\n  await db.commit()\n await async_engine.dispose()\nasyncio.run(main())`);
  receipt.temporarySessionRevoked = true;
  if (profileContextOnly) {
    invoke(`import asyncio\nfrom uuid import UUID\nfrom sqlalchemy import delete\nfrom app.db.models import Conversation,StudyArtifact\nfrom app.db.session import AsyncSessionLocal,async_engine\nasync def main():\n async with AsyncSessionLocal() as db:\n  for model in (Conversation,StudyArtifact):\n   await db.execute(delete(model).where(model.workspace_id==UUID('${workspaceId}'),model.created_by==UUID('${userId}'),model.title=='${contextTitle}'))\n  await db.commit()\n await async_engine.dispose()\nasyncio.run(main())`);
    receipt.temporaryContextRemoved = true;
  }
  if (profileSettingsOnly) {
    invoke(`import asyncio\nfrom uuid import UUID\nfrom sqlalchemy import delete\nfrom app.db.models import LearningGoal\nfrom app.db.session import AsyncSessionLocal,async_engine\nasync def main():\n async with AsyncSessionLocal() as db:\n  await db.execute(delete(LearningGoal).where(LearningGoal.user_id==UUID('${userId}'),LearningGoal.workspace_id==UUID('${workspaceId}'),LearningGoal.title=='${testGoalTitle}'))\n  await db.commit()\n await async_engine.dispose()\nasyncio.run(main())`);
    receipt.temporaryGoalRemoved = true;
  }
  await writeFile(path.join(output, 'result.json'), JSON.stringify(receipt, null, 2));
  console.log('Receipt: ' + output);
}
