// Real shared response components; explicit synthetic data, no model/auth/DB claims.
import assert from 'node:assert/strict';
import { mkdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const origin = process.env.FE_TEST_ORIGIN || 'http://127.0.0.1:5174';
const output = path.join(root, 'test-results', `team-chat-${new Date().toISOString().replaceAll(':', '-')}`);
const source = await fetch(`${origin}/src/components/chat/AnswerActions.tsx`).then(response => response.text());
const preferences = await fetch(`${origin}/src/lib/personalPreferences.ts`).then(response => response.text());
const feedbackSource = await fetch(`${origin}/src/components/chat/FeedbackButtons.tsx`).then(response => response.text());
const router = feedbackSource.match(/from\s+"([^"]*react-router-dom[^\"]*)"/)?.[1];
const api = feedbackSource.match(/from\s+"([^"]*\/lib\/api\.ts[^\"]*)"/)?.[1];
const react = source.match(/from\s+"([^"]*\/react\.js[^\"]*)"/)?.[1];
const query = preferences.match(/from\s+"([^"]*react-query[^\"]*)"/)?.[1];
const auth = preferences.match(/from\s+"([^"]*\/auth\.tsx[^\"]*)"/)?.[1];
assert.ok(react && query && auth && router && api, 'Existing Vite5174 must serve current source');
const modulePath = process.env.PUPPETEER_MODULE || path.join(process.env.LOCALAPPDATA || '', 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js');
const { puppeteer } = await import(pathToFileURL(modulePath).href);
const browser = await puppeteer.launch({ executablePath: process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
const result = { scope: 'Shared response/actions/Markdown and group activity components with synthetic data; no live provider, DB or full Chat transport acceptance.', checks: [], errors: [], screenshots: [] };
let remoteEvents = [];
let activityReads = 0;
const mutations = [];
const check = (name, passed) => { result.checks.push({ name, passed: Boolean(passed) }); assert.ok(passed, name); console.log(`PASS ${name}`); };
const content = '### Kế hoạch học Python\n\nTheo đề xuất của Lan, nhóm sẽ tập trung vào `for`, `list` và ví dụ thực hành.\n\n---\n\n```python\nfor item in [1, 2, 3]:\n    print(item)\n# --- remains code\n```\n\nĐối chiếu kết quả trước khi chuyển sang bài tiếp theo.';
const harness = `
import React from ${JSON.stringify(react)};
import ReactDOM from '/node_modules/.vite/deps/react-dom_client.js';
import { QueryClient, QueryClientProvider } from ${JSON.stringify(query)};
import { AuthProvider } from ${JSON.stringify(auth)};
import { I18nProvider } from '/src/lib/i18n/index.tsx';
import { AnswerActions } from '/src/components/chat/AnswerActions.tsx';
import { CompletedAnswerActions } from '/src/components/chat/CompletedAnswerActions.tsx';
import { answerActionsReady, peerAnswerActionsReady } from '/src/lib/answerActions.ts';
import { apiClient } from ${JSON.stringify(api)};
import { MemoryRouter, Routes, Route, Outlet } from ${JSON.stringify(router)};
import { MessageContent } from '/src/components/chat/MessageContent.tsx';
import { AgentReplies } from '/src/components/agents/AgentReplies.tsx';
import { AgentReplyMetadata } from '/src/components/agents/AgentReplyMetadata.tsx';
import { GroupThinking } from '/src/components/agents/GroupThinking.tsx';
import { ContextUsageSummary } from '/src/components/agents/ContextUsageSummary.tsx';
import '/src/index.css'; import '/src/workspace.css';
const h = React.createElement, content = ${JSON.stringify(content)};
const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
const groupFixture = { revision: 1, config: { whiteboard: [] } };
function Harness() {
  const [events, setEvents] = React.useState([]);
  const [poll, setPoll] = React.useState(false);
  const [peerName, setPeerName] = React.useState('Lan · Chuyên gia luyện tập');
  const [message, setMessage] = React.useState({ id: 'saved-root', content, status: 'saved' });
  const [peerCompleted, setPeerCompleted] = React.useState(true);
  const [group, setGroup] = React.useState(groupFixture);
  window.probe = { setEvents, setPoll, setPeerName, setMessage, setPeerCompleted, authorize: () => apiClient.setTokens({ accessToken: 'synthetic-response-token', refreshToken: 'synthetic-refresh-token' }), inserts: window.probe?.inserts || [], toasts: window.probe?.toasts || [] };
  const insert = value => window.probe.inserts.push(value);
  const actions = { ready: answerActionsReady(message), messageId: message.id, conversationId: 'room', workspaceId: 'workspace', vi: true, group, active: true, onGroupSaved: setGroup, onNotebook: insert };
  return h('main', { className: 'workspace-main', style: { maxWidth: 960, margin: '0 auto', padding: 20, minHeight: '100vh' } },
    h(ContextUsageSummary, { vi: true, usage: { version: 'scoped-context:v1', surface: 'group', memory_scope: 'group', items: [{ kind: 'recent', id: 'one' }, { kind: 'summary', id: 'two' }], memory_items: [{ id: 'approved', revision: 2 }] } }),
    h(GroupThinking, { events, runId: 'root', vi: true, poll }),
    h(AgentReplies, { vi: true, coordinatorId: 'lead', renderActions: exchange => h(CompletedAnswerActions, { ...actions, ready: peerAnswerActionsReady(exchange, 'root', actions.ready), sourceRunId: 'root', content: exchange.content, exchangeId: exchange.id }), exchanges: [
      { id: 'request', actor_run_id: 'lead-run', author: { id: 'lead', name: 'Minh · Trưởng nhóm' }, kind: 'request', content: 'Lan hãy đề xuất bài tập dựa trên mục tiêu hiện tại.', recipient_id: 'peer' },
      ...(peerCompleted ? [{ id: 'reply', actor_run_id: 'peer-run', reply_to: 'request', author: { id: 'peer', name: peerName }, kind: 'response', content, source_policy: { version: 'shared-evidence:v1', state: 'partial', basis: 'sources', next_action: 'offer_web' }, metrics: { status: 'completed', model_used: 'Peer model', total_tokens: 120, latency_ms: 1230, usage_source: 'provider' } }] : []),
    ] }),
    h('section', { 'data-probe-root': true, style: { marginTop: 24, paddingLeft: 42 } },
      h('p', { className: 'mb-2 text-xs text-muted-foreground' }, 'Minh · Trưởng nhóm'),
      h('div', { 'data-answer-body': true }, h(MessageContent, { content: message.content })),
      actions.ready && h(AgentReplyMetadata, { vi: true, metrics: { status: 'completed', model_used: 'Lead model', total_tokens: 340, latency_ms: 3200, usage_source: 'provider' } }),
      h(CompletedAnswerActions, { ...actions, content: message.content })),
    h('div', { 'data-empty-actions-probe': true }, h(AnswerActions, { content: '', vi: true }), h(AnswerActions, { content, disabled: true, vi: true })));
}
function Layout() { return h(Outlet, { context: { pushToast: toast => window.probe.toasts.push(toast) } }); }
ReactDOM.createRoot(document.getElementById('root')).render(h(QueryClientProvider, { client }, h(AuthProvider, null, h(I18nProvider, null, h(MemoryRouter, null, h(Routes, null, h(Route, { element: h(Layout) }, h(Route, { path: '*', element: h(Harness) }))))))));
`;
let page;
try {
  await mkdir(output, { recursive: true });
  page = await browser.newPage();
  page.on('pageerror', error => result.errors.push(error.message));
  await page.setRequestInterception(true);
  page.on('request', request => {
    const url = new URL(request.url());
    const headers = { 'Access-Control-Allow-Origin': origin, 'Access-Control-Allow-Headers': 'authorization,content-type', 'Access-Control-Allow-Methods': 'GET,POST,OPTIONS' };
    if (request.method() === 'OPTIONS') return void request.respond({ status: 204, headers });
    if (url.pathname === '/src/main.tsx') return void request.respond({ status: 200, contentType: 'application/javascript', body: harness });
    if (request.method() === 'POST' && (url.pathname.includes('/feedback/') || url.pathname.endsWith('/whiteboard'))) {
      const body = JSON.parse(request.postData());
      mutations.push({ path: url.pathname, body, authorized: request.headers().authorization === 'Bearer synthetic-response-token' });
      return void request.respond({ status: 200, headers, contentType: 'application/json', body: JSON.stringify(url.pathname.endsWith('/whiteboard') ? { revision: body.expected_revision + 1, config: { whiteboard: [{ source_message_id: body.source_message_id || null, source_run_id: body.source_run_id || null, source_exchange_id: body.source_exchange_id || null }] } } : { success: true, feedback_id: 'synthetic-feedback' }) });
    }
    if (url.pathname.endsWith('/agent-runs/root/events')) {
      activityReads++;
      const cursor = Number(url.searchParams.get('after_sequence') || 0);
      return void request.respond({ status: 200, headers, contentType: 'application/json', body: JSON.stringify({ items: remoteEvents.filter(event => event.sequence > cursor), next_sequence: Math.max(0, ...remoteEvents.map(event => event.sequence)) }) });
    }
    if (url.pathname.startsWith('/api/')) return void request.respond({ status: 200, headers, contentType: 'application/json', body: '{}' });
    if (url.origin !== origin && !['data:', 'blob:'].includes(url.protocol)) return void request.abort();
    void request.continue();
  });
  await page.evaluateOnNewDocument(() => { localStorage.removeItem('accessToken'); localStorage.removeItem('auth-storage'); localStorage.setItem('ocr_ink_language', 'vi'); });
  await page.setViewport({ width: 1440, height: 960 });
  await page.goto(origin, { waitUntil: 'networkidle0' });
  await page.waitForSelector('[data-probe-root] [data-answer-actions]');
  check('peer_and_root_share_core_actions', await page.$$eval('[data-answer-actions]', rows => rows.length === 2 && rows.every(row => row.querySelector('[data-answer-to-notebook]') && row.querySelector('button[aria-label="Sao chép trả lời"]'))));
  check('peer_source_metadata_does_not_render_info_icon_or_popover', await page.$('[data-agent-reply] [aria-label="Thông tin nguồn"], [data-agent-reply] [aria-label="Source details"], [data-source-policy], [data-source-details]') === null);
  check('legacy_source_metadata_does_not_restore_web_action', await page.$('[aria-label="Tìm nguồn trên web"]') === null);
  await page.click('[data-context-usage] summary');
  check('context_usage_reports_supplied_counts_not_private_memory_text', await page.$eval('[data-context-usage]', el => el.textContent.includes('Tin nhắn gần đây') && el.textContent.includes('Ghi nhớ nhóm') && el.querySelectorAll('dd').length === 3 && !el.textContent.includes('PRIVATE')));
  check('assignment_handoff_not_rendered', await page.$('[data-agent-handoff]') === null);
  check('markdown_horizontal_rules_not_rendered', await page.$('.chat-markdown hr') === null);
  check('empty_and_disabled_action_rows_not_rendered', await page.$('[data-empty-actions-probe] [data-answer-actions]') === null);
  check('all_agents_share_all_seven_actions', await page.$$eval('[data-answer-actions]', rows => rows.length === 2 && rows.every(row => row.querySelectorAll('button').length === 7)));
  check('no_mixed_response_card_borders', await page.$$eval('[data-answer-body]', rows => rows.every(row => getComputedStyle(row).borderTopWidth === '0px' && getComputedStyle(row).backgroundColor === 'rgba(0, 0, 0, 0)')));
  check('real_code_blocks_remain_code', await page.$$eval('.chat-markdown pre', rows => rows.length === 2 && rows.every(row => row.textContent.includes('print(item)'))));
  check('inline_keywords_have_no_heavy_border', await page.$$eval('.chat-inline-code', rows => rows.length === 4 && rows.every(row => getComputedStyle(row).borderTopWidth === '0px' && getComputedStyle(row, '::before').content === 'none')));
  await page.click('[data-agent-reply] [data-answer-to-notebook]');
  check('peer_can_write_exact_response_to_notebook', await page.evaluate(expected => window.probe.inserts[0] === expected, content));
  await page.evaluate(() => window.probe.authorize());
  await page.click('[data-agent-reply] button[title="Hữu ích"]');
  await page.waitForFunction(() => document.querySelector('[data-agent-reply] button[title="Hữu ích"]')?.className.includes('bg-green'));
  check('peer_feedback_is_authenticated_and_exchange_scoped', mutations.some(item => item.path.endsWith('/like') && item.body.source_exchange_id === 'reply' && item.body.source_run_id === 'root' && !item.body.message_id && item.authorized));
  await page.click('[data-agent-reply] [data-answer-pin]');
  await page.waitForSelector('[data-answer-pin-confirm]');
  await page.click('[data-answer-pin-confirm]');
  await page.waitForSelector('[data-answer-pin-popover]', { hidden: true });
  check('peer_pin_is_authenticated_and_exchange_scoped', mutations.some(item => item.path.endsWith('/whiteboard') && item.body.source_exchange_id === 'reply' && item.body.quote === content && item.authorized));
  check('each_agent_has_own_model_tokens_and_time', await page.$$eval('[data-agent-reply-metadata]', rows => rows.length === 2 && rows[0].textContent.includes('Peer model · Tokens: 120 · Thời gian: 1.2s') && rows[1].textContent.includes('Lead model · Tokens: 340 · Thời gian: 3.2s')));
  for (const value of [
    { id: 'streaming-123', content: '', status: 'pending', isLocalStreaming: true },
    { id: 'saved-root', content: 'Partial response', status: 'pending' },
    { id: 'saved-root', content, status: 'saved', isLocalStreaming: true },
    { id: 'saved-root', content, status: 'error' },
    { id: 'saved-root', content, status: 'cancelled' },
  ]) {
    await page.evaluate(message => window.probe.setMessage(message), value);
    await page.waitForSelector('[data-probe-root] [data-answer-actions]', { hidden: true });
    check(`finished_peer_remains_actionable_parent_${value.status}_${value.content ? 'text' : 'empty'}_${Boolean(value.isLocalStreaming)}`, await page.$$eval('[data-answer-actions]', rows => rows.length === 1 && Boolean(rows[0].closest('[data-agent-reply]'))));
  }
  await page.evaluate(message => window.probe.setMessage(message), { id: 'saved-root', content, status: 'saved' });
  await page.waitForSelector('[data-answer-actions]');
  const event = (sequence, actor, state = 'thinking') => ({ event_id: String(sequence), run_id: 'root', sequence, event_type: 'agent_activity', payload: { group: true, actor_run_id: actor, author: { id: actor, name: actor === 'lead' ? 'Minh' : 'Lan' }, state } });
  await page.evaluate(value => window.probe.setEvents(value), [event(1, 'lead')]);
  await page.waitForSelector('[data-active-count="1"]');
  check('one_actual_thinker', true);
  await page.evaluate(value => window.probe.setEvents(value), [event(1, 'lead'), event(2, 'lead', 'waiting_peer'), event(3, 'peer')]);
  await page.waitForFunction(() => document.querySelector('[data-group-thinking] span[title]')?.getAttribute('title') === 'Lan');
  check('waiting_lead_not_counted_as_thinking', true);
  await page.evaluate(value => window.probe.setEvents(value), [event(1, 'lead'), event(2, 'peer')]);
  await page.waitForSelector('[data-active-count="2"]');
  await page.evaluate(message => window.probe.setMessage(message), { id: 'streaming-123', content: '', status: 'pending', isLocalStreaming: true });
  await page.evaluate(() => window.probe.setPeerCompleted(false));
  await page.waitForSelector('[data-answer-actions]', { hidden: true });
  check('thinking_group_has_no_action_rows', await page.$$eval('[data-answer-actions]', rows => rows.length === 0));
  await page.screenshot({ path: path.join(output, 'thinking-no-actions.png'), fullPage: true }); result.screenshots.push('thinking-no-actions.png');
  await page.evaluate(() => window.probe.setPeerCompleted(true));
  await page.evaluate(value => window.probe.setEvents(value), [event(1, 'lead'), event(2, 'peer', 'completed')]);
  await page.waitForSelector('[data-active-count="1"]');
  await page.waitForSelector('[data-agent-reply] [data-answer-actions]');
  check('first_agent_footer_and_actions_appear_while_lead_is_thinking', await page.evaluate(() => document.querySelectorAll('[data-answer-actions]').length === 1 && document.querySelector('[data-agent-reply-metadata]')?.textContent.includes('Tokens: 120') && !document.querySelector('[data-probe-root] [data-answer-actions]')));
  await page.evaluate(() => window.probe.authorize());
  await page.click('[data-agent-reply] button[title="Hữu ích"]');
  await page.waitForFunction(() => document.querySelector('[data-agent-reply] button[title="Hữu ích"]')?.className.includes('bg-green'));
  check('finished_peer_feedback_during_pending_parent_never_uses_temp_message_id', mutations.at(-1)?.body.source_run_id === 'root' && !mutations.at(-1)?.body.message_id);
  await page.click('[data-agent-reply] [data-answer-pin]');
  await page.waitForSelector('[data-answer-pin-confirm]');
  await page.click('[data-answer-pin-confirm]');
  await page.waitForSelector('[data-answer-pin-popover]', { hidden: true });
  check('finished_peer_pin_during_pending_parent_uses_public_run', mutations.at(-1)?.body.source_run_id === 'root' && !mutations.at(-1)?.body.source_message_id);
  await page.screenshot({ path: path.join(output, 'peer-done-lead-thinking.png'), fullPage: true }); result.screenshots.push('peer-done-lead-thinking.png');
  await page.evaluate(message => { window.probe.setMessage(message); window.probe.setEvents([]); }, { id: 'saved-root', content, status: 'saved' });
  await page.waitForSelector('[data-answer-actions]');
  for (const dark of [false, true]) {
    await page.evaluate(value => document.documentElement.classList.toggle('dark', value), dark);
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: width === 1440 ? 960 : 844 });
      await new Promise(resolve => setTimeout(resolve, 200));
      check(`layout_${dark ? 'dark' : 'light'}_${width}`, await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll('[data-answer-actions] button')].every(button => button.getBoundingClientRect().right <= innerWidth)));
      const name = `${dark ? 'dark' : 'light'}-${width}.png`;
      await page.screenshot({ path: path.join(output, name), fullPage: true }); result.screenshots.push(name);
    }
  }
  await page.evaluate(value => window.probe.setEvents(value), [event(1, 'lead'), { event_id: 'done', run_id: 'root', sequence: 3, event_type: 'completed', payload: {} }]);
  await page.waitForSelector('[data-group-thinking]', { hidden: true });
  check('terminal_root_removes_typing', true);
  remoteEvents = [event(1, 'peer')];
  await page.evaluate(() => { window.probe.setEvents([]); window.probe.setPoll(true); });
  await page.waitForSelector('[data-active-count="1"]');
  check('reconnect_reads_persisted_activity_without_resubmission', activityReads > 0);
  remoteEvents.push({ event_id: 'remote-done', run_id: 'root', sequence: 2, event_type: 'completed', payload: {} });
  await page.waitForSelector('[data-group-thinking]', { hidden: true });
  check('remote_terminal_clears_activity', true);
  await page.evaluate(() => window.probe.setPeerName('Agent' + 'X'.repeat(95)));
  await page.waitForFunction(() => document.querySelector('[data-agent-reply]')?.textContent.includes('XXXXX'));
  check('long_unbroken_agent_name_fits_mobile320', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  check('no_browser_errors', result.errors.length === 0);
} finally {
  result.mutations = mutations;
  await writeFile(path.join(output, 'result.json'), JSON.stringify(result, null, 2));
  await browser.close();
  console.log(output);
}
