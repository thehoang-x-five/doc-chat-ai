import assert from 'node:assert/strict';
import { createHash, randomUUID } from 'node:crypto';
import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { strToU8, zipSync } from 'fflate';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const output = path.join(root, 'test-results', `workspace-${new Date().toISOString().replaceAll(':', '-')}`);
await mkdir(output, { recursive: true });
const origin = process.env.FE_TEST_ORIGIN || 'http://127.0.0.1:5174';
const fixtureApiOrigins = new Set([origin, 'http://127.0.0.1:8000', 'http://localhost:8000']);
const modulePath = process.env.PUPPETEER_MODULE || path.join(process.env.LOCALAPPDATA || '', 'npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js');
const { puppeteer } = await import(pathToFileURL(modulePath).href);
const browser = await puppeteer.launch({ executablePath: process.env.CHROME_PATH || 'C:/Program Files/Google/Chrome/Application/chrome.exe', headless: true, ignoreDefaultArgs: ['--hide-scrollbars'], args: ['--disable-background-networking', '--no-first-run', '--disable-sync'] });
const result = { scope: 'Real browser, explicit in-memory API/SSE doubles; no production authentication, AI call, upload, worker or billing mutation.', checks: [], errors: [], unhandled: [], screenshots: [] };
const panelsOnly = process.argv.includes('--panels-only');
const workspaceMenuOnly = process.argv.includes('--workspace-menu-only');
const stateCacheOnly = process.argv.includes('--state-cache-only');
const resourceAccessOnly = process.argv.includes('--resource-access-only');
const readerCitationOnly = process.argv.includes('--reader-citation-only');
const chatCoreOnly = process.argv.includes('--chat-core-only');
const documentFilesOnly = process.argv.includes('--document-files-only');
const groupTasksOnly = process.argv.includes('--group-tasks-only');
const fileLibraryOnly = process.argv.includes('--file-library-only') || groupTasksOnly;
const libraryReads = [];
let libraryError = false;
const documentFileRequests = [];
let documentFileError = false;
let documentFileDelay = 0;
const documentFileFormats = ['docx', 'pdf', 'xlsx', 'pptx', 'csv', 'json', 'txt', 'md'];
const documentFileBytes = documentFilesOnly || fileLibraryOnly ? Object.fromEntries(await Promise.all(documentFileFormats.map(async extension => [extension, await readFile(path.join(root, '../server/evaluation/results', extension === 'json' ? 'document-files-json-20261123-v1' : 'document-files-20261122-v3', `bao-cao.${extension}`))]))) : {};
const agentLifecycleOnly = process.argv.includes('--agent-lifecycle-only');
const chatGroupsOnly = process.argv.includes('--chat-groups-only');
const authRefreshOnly = process.argv.includes('--auth-refresh-only');
const agentMemoryOnly = process.argv.includes('--agent-memory-only');
const agentProfileOnly = process.argv.includes('--agent-profile-only');
const agentEntryOnly = process.argv.includes('--agent-entry-only');
const conversationActionsOnly = process.argv.includes('--conversation-actions-only');
const agentDirectoryOnly = process.argv.includes('--agent-directory-only') || agentMemoryOnly || agentProfileOnly || agentEntryOnly || fileLibraryOnly || conversationActionsOnly;
const chatAgentsOnly = process.argv.includes('--chat-agents-only') || chatGroupsOnly || agentDirectoryOnly || agentLifecycleOnly;
async function selectGroupView(page, view) {
  if (['overview', 'members', 'settings'].includes(view)) view = 'profile';
  await page.waitForSelector(`[data-group-view="${view}"]`);
  await page.click(`[data-group-view="${view}"]`);
  await page.waitForFunction(expected => document.querySelector('[data-chat-panel=group]')?.dataset.groupActiveView === expected, {}, view);
}
const settingsUpgradeFast = process.argv.includes('--settings-upgrade-fast');
const settingsUpgradeOnly = process.argv.includes('--settings-upgrade-only') || settingsUpgradeFast;
const settingsOnly = process.argv.includes('--settings-only') || workspaceMenuOnly || settingsUpgradeOnly;
const navigationOnly = process.argv.includes('--navigation-only');
if (navigationOnly) result.scope += ' Focused Studio navigation regression only.';
const headerPanelsOnly = process.argv.includes('--header-panels-only');
if (headerPanelsOnly) result.scope += ' Focused nonmodal Chat-header panels regression only.';
const studyTabsOnly = process.argv.includes('--study-tabs-only');
const studyViewersOnly = process.argv.includes('--study-viewers-only');
const notebookStudyOnly = process.argv.includes('--notebook-study-only');
const notebookOnly = process.argv.includes('--notebook-only') || notebookStudyOnly;
const notebookPanelOnly = process.argv.includes('--notebook-panel-only');
const learningDetailOnly = process.argv.includes('--learning-detail-only');
const learningTabsOnly = process.argv.includes('--learning-tabs-only') || studyViewersOnly;
const learningProfileOnly = process.argv.includes('--learning-profile-only');
const learningOnly = process.argv.includes('--learning-only') || learningDetailOnly || learningTabsOnly || learningProfileOnly || stateCacheOnly;
if (learningOnly) result.scope += ' Personal learning progress, all 16 types and existing practice renderers with explicit API doubles; not live DB/provider or evidence of learning gains.';
if (notebookPanelOnly) result.scope += ' Focused Chat notebook panel, actual BlockNote editing, scoped API doubles; no live semantic-quality or provider acceptance.';
const memoryLayoutOnly = process.argv.includes('--memory-layout-only');
const memoryOnly = process.argv.includes('--memory-only') || memoryLayoutOnly;
if (memoryOnly) result.scope += ' Focused long-term-memory Chat panel with real pointer/keyboard interactions and explicit API doubles; not live extraction/enrichment acceptance.';
if (notebookOnly) result.scope += ' Focused notebook cards, browser-local appearance, Markdown editing and Study AI-edit doubles; not live provider acceptance.';
if (studyViewersOnly) result.scope += ' All 16 Study result viewers, layout and representative interactions with synthetic payloads; not live media/provider acceptance.';
if (studyTabsOnly) result.scope += ' Focused Study tab overflow, custom selects and notebook block selector.';
const sourceSelectionOnly = process.argv.includes('--source-selection-only');
if (sourceSelectionOnly) result.scope += ' Focused select-all source layout with long names and many documents.';
if (panelsOnly) result.scope += ' Focused sidebar/header panels subset, not the complete workspace regression.';
async function fingerprint() {
  async function walk(directory) {
    const entries = await readdir(path.join(root, directory), { withFileTypes: true });
    const nested = await Promise.all(entries.map(entry => entry.isDirectory() ? walk(`${directory}/${entry.name}`) : [`${directory}/${entry.name}`]));
    return nested.flat();
  }
  const files = [...await walk('src'), 'vite.config.ts', 'package.json', 'package-lock.json', 'scripts/workspace-browser.mjs'].sort();
  return Object.fromEntries(await Promise.all(files.map(async file => [file, createHash('sha256').update(await readFile(path.join(root, file))).digest('hex')])));
}
result.source_before = await fingerprint();
const uid = '10000000-0000-4000-8000-000000000001';
const authJwt = version => `fixture.${Buffer.from(JSON.stringify({ sub: uid, version })).toString('base64url')}.not-a-real-signature`;
let authTokenVersion = 0, authRefreshCalls = 0, authScenario = 'normal';
let authAccess = authJwt(0);
const ws = '20000000-0000-4000-8000-000000000001';
const docId = '30000000-0000-4000-8000-000000000001';
const convId = '40000000-0000-4000-8000-000000000001';
const stamp = '2026-11-02T00:00:00Z';
const workspace = { id: ws, name: 'Không gian kiểm thử FE', owner_id: uid, member_count: 1, created_at: stamp, updated_at: stamp };
const settingsWorkspaces = [workspace, { ...workspace, id: '20000000-0000-4000-8000-000000000002', name: 'Workspace chỉ được xem', owner_id: 'other-owner' }];
const settingsAccounts = [{ id: 'own-account', email: 'owner@example.invalid', name: 'Kết nối cá nhân', is_default: true, is_own: true, disconnectScope: 'account', canRevokeSharing: true, total_requests: 12 }, { id: 'shared-account', email: 'shared@example.invalid', name: 'Kết nối được chia sẻ', is_default: false, is_own: false, disconnectScope: 'link', canRevokeSharing: false, total_requests: 2 }];
const settingsKeys = [{ provider: 'groq', hasKey: true, isValid: null, status: 'unverified' }];
const settingsWrites = [];
let settingsScenario = 'normal', settingsRole = 'admin';
let preferenceFixture = { revision: 0, display: { text_size: 14, line_spacing: 'normal', code_wrap: false, code_line_numbers: false }, reminders: { enabled: false, hour: 18, timezone: 'Asia/Bangkok', reviews: true, goals: true, tasks: true, unfinished: true, calendar: true } };
const preferenceWrites = [], notificationReads = [];
let reminderSyncs = 0;
const document = { id: docId, workspace_id: ws, title: 'Hoc-lieu-kiem-thu.txt', mime_type: 'text/plain', status: 'READY_ENRICHED', size: 128, version: 1, created_at: stamp, updated_at: stamp, chunk_count: 1 };
const sourceDocuments = sourceSelectionOnly ? [document, ...Array.from({ length: 18 }, (_, index) => ({ ...document, id: `32000000-0000-4000-8000-${String(index).padStart(12, '0')}`, title: `Học_liệu_không_có_khoảng_trắng_${'ten_file_rat_dai_'.repeat(18)}${index}.txt` }))] : notebookStudyOnly ? [document, { ...document, id: '33000000-0000-4000-8000-000000000001', title: 'Nguồn đối chiếu thứ hai.txt' }] : [document];
const conversation = { id: convId, workspace_id: ws, title: 'Hội thoại kiểm thử', created_at: stamp, updated_at: stamp, message_count: 2 };
const conversationMutations = [];
const extraConversations = [];
let failConversationNote = false;
let failConversationDelete = false;
const citation = { document_id: docId, document_title: document.title, chunk_id: '50000000-0000-4000-8000-000000000001', quote: 'Bằng chứng từ học liệu kiểm thử.', display_index: 1, page: 1, relevance_score: .8 };
const messages = [{ id: '60000000-0000-4000-8000-000000000001', conversation_id: convId, role: 'user', content: 'Tóm tắt học liệu kiểm thử.', created_at: stamp }, { id: '60000000-0000-4000-8000-000000000002', conversation_id: convId, role: 'assistant', content: 'Nội dung kiểm thử có nguồn [1].', citations: [citation], created_at: stamp, message_metadata: { mode: 'hybrid' } }];
if (documentFilesOnly) messages[1].message_metadata.document_files = [{ artifact_id: 'file-docx', filename: 'bao-cao.docx', format: 'docx', download_path: '/api/v1/study/artifacts/file-docx/download', draft: false }];
const lifecycleRun = { id: 'a9300000-0000-4000-8000-000000000001', conversation_id: convId,
  request_message_id: messages[0].id, response_message_id: null, status: 'running', state_version: 8,
  event_sequence: 205, error_code: null, created_at: stamp, updated_at: stamp };
const lifecycleEvents = Array.from({ length: 205 }, (_, index) => ({ event_id: `lifecycle-${index + 1}`,
  run_id: lifecycleRun.id, schema_version: 'agent-event:v1', sequence: index + 1, occurred_at: stamp,
  event_type: index ? 'step_started' : 'run_started', payload: { step_key: 'actor', agent: 'Synthetic actor' } }));
let lifecycleReadStatus = 200, lifecycleStopStatus = 503;
const lifecycleCursors = [], lifecycleStops = [];
let streamRequests = [];
const dispatchAgent = { id: 'a9000000-0000-4000-8000-000000000001', workspace_id: ws, owner_id: uid, name: 'Trợ lý học tập', description: 'Synthetic Coordinator', icon: 'bot', status: 'enabled', current_revision: 3,
  config: { capability: 'CoordinatorAgent', instructions: 'PRIVATE FIXTURE - never public', model: 'fixture-model', temperature: .2, max_output_tokens: 720, tool_ids: [] }, created_at: stamp, updated_at: stamp };
const dispatchUnsupported = { ...dispatchAgent, id: 'a9000000-0000-4000-8000-000000000002', name: 'Evidence chưa nối', config: { ...dispatchAgent.config, capability: 'MultimodalEvidenceAgent' } };
const directoryAgents = [dispatchAgent, dispatchUnsupported];
const directoryAgentWrites = [];
const dispatchMembers = [];
let groupFixture = { revision: chatGroupsOnly ? 1 : 0, config: { enabled: false, coordinator_id: null, skill_ids: [], document_ids: [], memory: [], member_instructions: {}, whiteboard: [], max_rounds: 2 } };
const groupWrites = [];
const groupPinWrites = [];
let groupPinConflict = false;
let groupPinDelay = 0;
let groupStatus = 200;
const agentMemoryWrites = [];
let agentMemoryStatus = 200, agentMemoryConflict = false, agentMemoryDelayMs = 0;
let agentDefinitionDelayMs = 0;
let agentCatalogDelayMs = 0;
let agentRecallEmpty = false;
let agentRecallStatus = 200;
const agentRecallRequests = [];
const agentMemoryRows = [
  { id: 'a9200000-0000-4000-8000-000000000001', kind: 'agent', target: dispatchAgent.id, content: 'PRIVATE ALPHA: prefer Python examples', status: 'approved' },
  { id: 'a9200000-0000-4000-8000-000000000002', kind: 'agent', target: dispatchUnsupported.id, content: 'PRIVATE BETA: never share', status: 'approved' },
  { id: 'a9200000-0000-4000-8000-000000000003', kind: 'agent', target: dispatchAgent.id, content: 'I learn 30 minutes daily', status: 'pending' },
  { id: 'a9200000-0000-4000-8000-000000000004', kind: 'agent', target: dispatchAgent.id, content: 'I prefer short answers', status: 'pending' },
  { id: 'a9200000-0000-4000-8000-000000000005', kind: 'group', target: convId, content: 'GROUP: compare verified sources', status: 'approved' },
  { id: 'a9200000-0000-4000-8000-000000000006', kind: 'group', target: convId, content: 'GROUP: pending shared preference', status: 'pending' },
].map(row => ({ ...row, revision: 1, content_hash: 'b'.repeat(64), expires_at: null, created_at: stamp, updated_at: stamp, provenance: { source: row.status === 'pending' ? 'agent_proposal' : 'manual', ...(row.status === 'pending' ? { source_quote: row.content } : {}) } }));
const agentMemoryAudit = new Map(agentMemoryRows.map(row => [row.id, [{ revision: 1, action: row.status === 'pending' ? 'propose' : 'create', content_hash: row.content_hash, occurred_at: stamp }]]));
const directoryGroups = [], directorySkills = [{ id: 'review', name: 'Critical review', description: 'Check explicit evidence', tags: ['review'], version: 'fixture-hash', revision: 1, builtin: true, markdown: '---\nname: Critical review\ndescription: Check explicit evidence\n---\n# Review\nPreserve facts.' }];
let skillConflict = false;
let dispatchInviteError = false;
let editRequests = 0;
let messagesStatus = 200, documentStatus = 200;
const studyRequests = [];
const noteRequests = [];
const memoryReads = [];
const searchReads = [];
const categoryReads = [];
const runs = [];
const facts = [];
const pendingFacts = [];
const memoryRequests = [];
let memoryScenario = 'normal';
const notebookPanelRequests = [];
let notebookPanelScenario = 'normal';
if (notebookPanelOnly) facts.push(...Array.from({ length: 55 }, (_, index) => ({
  id: 601 + index, content: `# Ghi chú Python ${index + 1}\n\nVòng lặp và xử lý dữ liệu.`, memory_type: 'study', source_type: 'study_note', importance_score: 1, created_at: stamp,
})));
if (memoryOnly) {
  facts.push(...[
    { id: 101, content: 'Tôi thích học bằng ví dụ Python.', source_type: 'conversation' },
    { id: 102, content: 'Tôi học 30 phút mỗi buổi tối.', source_type: 'manual' },
    { id: 103, content: 'Mục tiêu là hiểu đồ thị tri thức.', source_type: 'manual' },
  ].map(f => ({ ...f, memory_type: 'memory', importance_score: 2, is_pinned: false, created_at: stamp })));
  pendingFacts.push(...[201, 202].map(id => ({ id, content: `Sự kiện đề xuất từ hội thoại ${id}`, importance_score: 3, conversation_id: convId, created_at: stamp })));
}
if (notebookOnly) facts.push(...[
  { id: 11, content: '# Kế hoạch học tập\n\nĐọc bài giảng và thực hành mỗi ngày.' },
  { id: 12, content: '# Ghi chú nghiên cứu\n\nNguồn dữ liệu cần được kiểm tra trước khi thực nghiệm.' },
  { id: 13, content: '# Cuộc trao đổi học tập\n\nCác ý chính đã ghi lại.' },
].map(note => ({ ...note, memory_type: 'study', source_type: 'study_note', importance_score: 1, created_at: stamp })));
const noteAiRequests = [];
const notebookHistories = new Map(), notebookProposals = new Map();
const notebookAppliedEdits = [];
const notePatches = [];
let noteAiScenario = 'success';
let releaseNotebookDelay;
let noteTaskScenario = 'normal';
const artifactId = '80000000-0000-4000-8000-000000000001';
const quizId = '80000000-0000-4000-8000-000000000002';
const deckId = '80000000-0000-4000-8000-000000000003';
const artifacts = [{ id: artifactId, workspace_id: ws, title: 'Bản tóm tắt kiểm thử', artifact_type: 'summary', content_markdown: '# Kết quả kiểm thử\n\nNội dung tóm tắt từ nguồn fixture.', document_ids: [docId], source_chunks: [], created_at: stamp }];
if (studyViewersOnly || learningOnly) {
  const payload = {
    sections: [{ title: 'Nội dung học liệu', body: 'Đây là dữ liệu kiểm thử giao diện, không phải kết quả nghiên cứu.', items: ['Kiểm tra nguồn', 'Phân tích dữ liệu'] }],
    columns: [{ id: 'one', title: 'Thu thập', cards: ['Kiểm tra dữ liệu'] }, { id: 'two', title: 'Phân tích', cards: ['Đối chiếu kết quả'] }],
    nodes: [{ id: 'root', label: 'Học liệu' }, { id: 'branch', parent_id: 'root', label: 'Phân tích' }],
    annotations: Array.from({ length: 18 }, (_, i) => ({ id: String(i), title: `Đoạn ${i + 1} về phân tích dữ liệu`, excerpt: 'Học từ dữ liệu cần kiểm chứng bằng nguồn rõ ràng.', annotation: 'Kiểm tra nội dung và nguồn.', significance: 'Tránh kết luận thiếu cơ sở.', connection: 'Liên hệ thực nghiệm.', question: 'Vì sao cần kiểm chứng?' })),
    podcast: { speakers: [{ slot: 0, name: 'Giảng viên', role: 'Giải thích' }, { slot: 1, name: 'Người học', role: 'Đặt câu hỏi' }], turns: Array.from({ length: 24 }, (_, i) => ({ speaker: i % 2, speaker_name: i % 2 ? 'Người học' : 'Giảng viên', segment: `Phân đoạn ${i + 1}`, text: `Nội dung lượt thoại ${i + 1}. ${'Phân tích dữ liệu cần đối chiếu bằng chứng. '.repeat(5)}` })) },
    study_schedule: { total_minutes: 40, days: [{ title: 'Ngày 1', objective: 'Ôn tập', duration_minutes: 20, tasks: [{ label: 'Đọc', text: 'Đọc học liệu' }] }, { title: 'Ngày 2', objective: 'Thực hành', duration_minutes: 20, tasks: [{ label: 'Quiz', text: 'Tự kiểm tra' }] }] },
    exam_outline: { total_weight: 100, topics: [{ title: 'Phân tích dữ liệu', priority: 'high', weight_percent: 100, knowledge: 'Đọc dữ liệu', common_errors: 'Thiếu nguồn', mastery_check: 'Giải thích được kết quả' }] },
    lesson_video: { total_seconds: 60, scenes: Array.from({ length: 3 }, (_, i) => ({ number: i + 1, title: `Cảnh ${i + 1}`, duration_seconds: 20, narration: 'Đây là lời dẫn kiểm thử.', message: 'Kiểm tra minh họa' })) },
    explanations: [{ question: 'Vì sao cần đối chiếu?', answer: 'Để kiểm chứng kết quả.', hint: 'Xem nguồn.', explanation: 'Mỗi kết luận cần bằng chứng.' }],
    comparison: { headers: ['Tiêu chí', 'Nguồn A', 'Nguồn B'], rows: [{ criterion: 'Nội dung', values: ['Phân tích', 'Đánh giá'] }] },
    exam: { duration_minutes: 30, questions: [{ id: 'q1', number: 1, type: 'multiple_choice', title: 'Chọn đáp án có nguồn?', options: [{ key: 'A', text: 'Có bằng chứng' }, { key: 'B', text: 'Không cần bằng chứng' }], correct_option: 'A' }] },
    case: { context: [{ title: 'Bối cảnh', body: 'Phân tích học liệu.' }], tasks: [{ title: 'Yêu cầu', body: 'Giải thích bằng chứng.' }], hints: [{ title: 'Gợi ý', body: 'Đọc nguồn.' }], rubric: [{ title: 'Đủ bằng chứng', body: 'Có đối chiếu' }] },
  };
  artifacts.splice(0, artifacts.length, ...['summary', 'study_guide', 'key_concepts', 'faq', 'compare_sources', 'mind_map', 'audio_script', 'mock_exam', 'study_plan', 'annotated_reading', 'canvas_board', 'case_study', 'exam_outline', 'five_min_lesson'].map((type, i) => ({ ...artifacts[0], id: `82000000-0000-4000-8000-${String(i).padStart(12, '0')}`, title: `Kết quả ${type} với tên dài để kiểm tra bố cục`, artifact_type: type, meta: { render_payload: payload } })));
}
if (studyTabsOnly) for (let index = 0; index < 12; index++) artifacts.push({ ...artifacts[0], id: `81000000-0000-4000-8000-${String(index).padStart(12, '0')}`, title: `Kết quả tác vụ có tiêu đề rất dài để kiểm tra bố cục ${index}`, content_markdown: `# Nội dung kết quả ${index}\n\nNguồn fixture dùng kiểm tra tab.` });
const quizzes = [{ id: quizId, workspace_id: ws, title: 'Quiz kiểm thử', questions: [{ id: 'q1', question: 'Chọn đáp án kiểm thử?', options: ['Đáp án A', 'Đáp án B'], correct_index: 0 }], document_ids: [docId], source_chunks: [], created_at: stamp }];
const decks = [{ id: deckId, workspace_id: ws, title: 'Thẻ ôn tập kiểm thử', cards: [{ id: 'c1', front: 'Mặt trước kiểm thử', back: 'Mặt sau kiểm thử' }], document_ids: [docId], source_chunks: [], created_at: stamp }];
const exportRequests = [];
const downloadRequests = [];
let learningScenario = 'normal';
const practiceRequests = [];
const reminderRequests = [];
const inboxFixture = learningOnly ? [
  { id: '91000000-0000-4000-8000-000000000001', type: 'study_review', title: 'Thẻ ghi nhớ đến lịch ôn', action_url: `/analytics?workspace_id=${ws}&view=practice&type=flashcards&deck=${deckId}` },
  { id: '91000000-0000-4000-8000-000000000002', type: 'learning_goal', title: 'Xem lại mục tiêu học tập', action_url: `/analytics?workspace_id=${ws}&view=profile` },
  { id: '91000000-0000-4000-8000-000000000003', type: 'learning_continue', title: 'Tiếp tục bài học đang làm', action_url: `/analytics?workspace_id=${ws}&view=practice&type=case_study&artifact=${artifacts.find(item => item.artifact_type === 'case_study').id}` },
].map(item => ({ ...item, recipient_user_id: uid, message: 'Personal learning reminder fixture.', severity: 'info', is_read: false, created_at: stamp })) : [];
if (settingsUpgradeOnly) inboxFixture.push(...Array.from({ length: 31 }, (_, index) => ({ id: `notice-${index}`, recipient_user_id: uid, type: index % 2 ? 'job' : 'learning_task', title: index % 2 ? `Tác vụ ${index}: đã hoàn tất` : `Việc học ${index}: ôn hồi quy`, message: `Đến hạn ngày 09/11/2026.\nWorkspace: Không gian kiểm thử FE\n${'Nội dung nhắc cụ thể. '.repeat(12)}`, severity: 'info', is_read: false, created_at: stamp, action_url: `/learning?workspace_id=${ws}&panel=tasks` })));
let badgeUnreadFixture = agentDirectoryOnly ? 2 : null;
const check = (name, passed, detail = undefined) => {
  result.checks.push({ name, passed: Boolean(passed), detail });
  console.log(`${passed ? 'PASS' : 'FAIL'} ${name}`);
};
const scrollTheme = async page => page.evaluate(() => {
  const root = getComputedStyle(document.documentElement);
  const probe = document.createElement('pre');
  probe.style.cssText = 'position:fixed;left:-10000px;top:0;width:80px;height:40px;overflow:auto;';
  probe.textContent = ('A'.repeat(100) + '\n').repeat(20);
  document.body.append(probe);
  probe.style.color = `hsl(${root.getPropertyValue('--scrollbar-thumb')})`;
  probe.style.backgroundColor = `hsl(${root.getPropertyValue('--scrollbar-track')})`;
  const expected = `${getComputedStyle(probe).color} ${getComputedStyle(probe).backgroundColor}`;
  probe.scrollTop = 10; probe.scrollLeft = 10;
  const codeScrolls = probe.scrollTop > 0 && probe.scrollLeft > 0;
  const selectors = ['.studio-actions', '.studio-results-scroll', '.chat-scrollbar', '.study-result-tabs'];
  const regions = selectors.map(selector => document.querySelector(selector)).filter(Boolean);
  const styles = [...regions, probe].map(el => ({ width: getComputedStyle(el).scrollbarWidth, color: getComputedStyle(el).scrollbarColor }));
  const value = { scheme: root.colorScheme, expected, codeScrolls, styles, matching: styles.every(style => style.width === 'thin' && style.color === expected) };
  probe.remove();
  return value;
});
const modelPopoverGeometry = async page => page.$eval('[data-chat-model-popover]', async el => {
  await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
  await Promise.all(el.getAnimations({ subtree: true }).filter(animation => animation.effect?.getTiming().iterations !== Infinity).map(animation => animation.finished.catch(() => {})));
  const box = el.getBoundingClientRect();
  const points = [[box.left + 8, box.top + 8], [box.right - 8, box.top + 8], [box.left + 8, box.bottom - 8], [box.right - 8, box.bottom - 8]];
  return { portalled: !el.closest('[data-chat-main]'), fits: box.left >= 0 && box.right <= innerWidth && box.top >= 0 && box.bottom <= innerHeight, uncovered: points.every(([x, y]) => el.contains(document.elementFromPoint(x, y))), width: box.width, height: box.height };
});
const plannerWork = [], plannerEvents = [], plannerRequests = [];
const plannerGoals = [{ id: '92000000-0000-4000-8000-000000000001', workspace_id: ws, title: 'Hiểu phân tích dữ liệu', available_minutes_per_day: 30, target_at: null, created_at: stamp, updated_at: null }];
let plannerScenario = 'normal';
let page;
try {
  await (async () => {
  const context = await browser.createBrowserContext();
  page = await context.newPage();
  const downloadFolder = path.join(output, 'downloads');
  await mkdir(downloadFolder, { recursive: true });
  const cdp = await page.createCDPSession();
  await cdp.send('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: downloadFolder, browserContextId: context.id });
  page.on('pageerror', error => result.errors.push(error.message));
  await page.setRequestInterception(true);
  const interceptRequest = request => {
    void (async () => {
      const url = new URL(request.url());
      if (url.origin !== origin && !(fixtureApiOrigins.has(url.origin) && url.pathname.startsWith('/api/')) && !['blob:', 'data:'].includes(url.protocol)) return request.abort();
      if (!url.pathname.startsWith('/api/')) return request.continue();
      const endpoint = url.pathname;
      const method = request.method();
      const respond = (body, status = 200, contentType = 'application/json') => request.respond({ status, contentType,
        headers: { 'Access-Control-Allow-Origin': origin, 'Access-Control-Allow-Headers': 'authorization,content-type', 'Access-Control-Allow-Methods': 'GET,POST,PUT,PATCH,DELETE,OPTIONS' },
        body: contentType === 'application/json' ? JSON.stringify(body) : body });
      if (method === 'OPTIONS') return respond({});
      if (fileLibraryOnly && endpoint === '/api/v1/study/files' && method === 'GET') {
        libraryReads.push(Object.fromEntries(url.searchParams));
        if (libraryError) return respond({ detail: 'Explicit file-library unavailable fixture' }, 503);
        const scopes = [{ id: convId, title: 'Hội thoại xuất báo cáo', prefix: '', author: dispatchAgent.id }, ...directoryGroups.map(group => ({ id: group.conversation_id, title: group.name, prefix: 'group-', author: dispatchUnsupported.id }))];
        const rows = scopes.filter(scope => !url.searchParams.has('agent_id') || url.searchParams.get('agent_id') === scope.author).flatMap(scope => Object.keys(documentFileBytes).map(format => ({ id: `${scope.prefix}file-${format}`, filename: `bao-cao.${format}`, format, created_at: stamp, conversation_id: scope.id, source_kind: 'chat', source_title: scope.title, draft: false })))
          .filter(file => (!url.searchParams.has('format') || url.searchParams.get('format') === file.format) && (!url.searchParams.has('conversation_id') || url.searchParams.get('conversation_id') === file.conversation_id));
        const offset = Number(url.searchParams.get('offset') || 0);
        return respond({ items: url.searchParams.has('format') ? rows : rows.slice(offset, offset + 2), next_offset: !url.searchParams.has('format') && offset + 2 < rows.length ? offset + 2 : null });
      }
      if (fileLibraryOnly && endpoint.startsWith('/api/v1/agents/memory/')) return respond({ items: [], total: 0, method: 'fixture-only' });
      if (fileLibraryOnly && /^\/api\/v1\/study\/artifacts\/(group-)?file-[a-z]+$/.test(endpoint)) return respond({ id: endpoint.split('/').at(-1), workspace_id: ws, title: 'Báo cáo', artifact_type: 'generated_document', content_markdown: '# Nội dung tệp đã lưu\n\nBản xem trước có nguồn gốc.', source_mode: 'saved_response_export', document_ids: [], source_chunks: [], meta: {}, created_at: stamp });
      if (documentFilesOnly && endpoint === '/api/v1/study/files') {
        const body = JSON.parse(request.postData()); documentFileRequests.push(body);
        if (documentFileError) return respond({ detail: 'FILE_SOURCE_UNAVAILABLE' }, 409);
        return respond({ artifact_id: `file-${body.format}`, filename: `bao-cao.${body.format}`, format: body.format, download_path: `/api/v1/study/artifacts/file-${body.format}/download`, draft: false }, 201);
      }
      if ((documentFilesOnly || fileLibraryOnly) && /^\/api\/v1\/study\/artifacts\/file-[a-z]+\/download$/.test(endpoint)) {
        const extension = endpoint.split('/')[5].slice(5);
        if (documentFileDelay) await new Promise(resolve => setTimeout(resolve, documentFileDelay));
        return request.respond({ status: 200, contentType: 'application/octet-stream', headers: { 'Access-Control-Allow-Origin': origin, 'Access-Control-Expose-Headers': 'Content-Disposition', 'Content-Disposition': `attachment; filename="bao-cao.${extension}"` }, body: documentFileBytes[extension] });
      }
      if ((documentFilesOnly || fileLibraryOnly) && /^\/api\/v1\/study\/artifacts\/file-[a-z]+\/export$/.test(endpoint)) {
        const extension = endpoint.split('/')[5].slice(5);
        return respond({ artifact_id: `file-${extension}`, extension, status: 'completed', progress: 100, stage: 'completed', download_ready: true }, 202);
      }
      if ((agentMemoryOnly || agentProfileOnly) && endpoint.startsWith('/api/v1/agents/memory/')) {
        const [, , , , , kind, target, entryId, operation] = endpoint.split('/');
        if (method === 'GET' && !entryId) {
          if (agentMemoryDelayMs) await new Promise(resolve => setTimeout(resolve, agentMemoryDelayMs));
          if (agentMemoryStatus !== 200) return respond({ detail: 'Memory resource unavailable' }, agentMemoryStatus);
          const matched = agentMemoryRows.filter(row => row.kind === kind && row.target === target && !row.provenance.superseded_by && row.status === url.searchParams.get('status') && row.content.toLowerCase().includes((url.searchParams.get('query') || '').toLowerCase()));
          const offset = Number(url.searchParams.get('offset') || 0);
          return respond({ items: matched.slice(offset, offset + 25), total: matched.length });
        }
        const payload = ['POST', 'PUT'].includes(method) ? JSON.parse(request.postData()) : {};
        if (entryId === 'recall' && method === 'POST') {
          agentRecallRequests.push({ kind, target, query: payload.query });
          if (agentMemoryStatus !== 200) return respond({ detail: 'Recall unavailable' }, agentMemoryStatus);
          if (agentRecallStatus !== 200) return respond({ detail: 'Recall unavailable' }, agentRecallStatus);
          return respond({ items: agentRecallEmpty ? [] : agentMemoryRows.filter(row => row.kind === kind && row.target === target && row.status === 'approved' && !row.provenance.superseded_by).slice(0, 1).map(({ id, revision, content }) => ({ id, revision, content })), method: 'explicit-preview-fixture' });
        }
        agentMemoryWrites.push({ kind, target, entryId, operation, ...structuredClone(payload) });
        if (entryId === 'merge' && method === 'POST') {
          const sources = payload.sources.map(item => agentMemoryRows.find(row => row.id === item.id && row.kind === kind && row.target === target && row.revision === item.expected_revision));
          if (sources.some(row => !row)) return respond({ detail: 'Merge source changed' }, 409);
          for (const row of sources) { row.provenance.superseded_by = payload.id; row.revision++; }
          const row = { id: payload.id, kind, target, content: payload.content, revision: 1, status: 'approved', content_hash: 'e'.repeat(64), expires_at: null, created_at: stamp, updated_at: stamp, provenance: { source: 'manual' } };
          agentMemoryRows.push(row);
          agentMemoryAudit.set(row.id, [{ revision: 1, action: 'merge', is_merge: true, preview: row.content, occurred_at: stamp }]);
          return respond(row, 201);
        }
        if (method === 'POST' && !entryId) {
          if (agentMemoryConflict) return respond({ detail: 'Memory changed. Keep draft and retry.' }, 409);
          const row = { ...payload, kind, target, revision: 1, status: 'approved', content_hash: 'c'.repeat(64), expires_at: null, created_at: stamp, updated_at: stamp, provenance: { source: 'manual' } };
          agentMemoryRows.push(row); agentMemoryAudit.set(row.id, [{ revision: 1, action: 'create', preview: row.content, content_hash: row.content_hash, occurred_at: stamp }]); return respond(row, 201);
        }
        const row = agentMemoryRows.find(item => item.kind === kind && item.target === target && item.id === entryId);
        if (!row) return respond({ detail: 'Memory not found' }, 404);
        if (operation === 'history') return respond({ items: (agentMemoryAudit.get(entryId) || []).map(item => ({ ...item, restorable: item.revision < row.revision && Boolean(item.preview) && row.status === 'approved' })) });
        if (operation === 'restore') {
          if (payload.expected_revision !== row.revision) return respond({ detail: 'Memory changed' }, 409);
          const old = agentMemoryAudit.get(row.id).find(item => item.revision === payload.target_revision);
          row.content = old.preview; row.revision++;
          agentMemoryAudit.get(row.id).push({ revision: row.revision, action: 'restore', preview: row.content, occurred_at: stamp });
          return respond(row);
        }
        if (operation === 'undo-merge') {
          if (payload.expected_revision !== row.revision) return respond({ detail: 'Memory changed' }, 409);
          for (const original of agentMemoryRows.filter(item => item.provenance.superseded_by === row.id)) {
            delete original.provenance.superseded_by; original.revision++;
          }
          row.status = 'deleted'; row.content = ''; row.revision++;
          agentMemoryAudit.set(row.id, []);
          return respond(row);
        }
        if (method === 'PUT') {
          if (agentMemoryConflict || payload.expected_revision !== row.revision) return respond({ detail: 'Memory changed' }, 409);
          row.content = payload.content; row.revision++;
          agentMemoryAudit.get(row.id).push({ revision: row.revision, action: 'update', preview: row.content, content_hash: row.content_hash, occurred_at: stamp });
          return respond(row);
        }
        if (payload.expected_revision !== row.revision) return respond({ detail: 'Memory changed' }, 409);
        row.revision++; row.status = { approve: 'approved', reject: 'rejected', delete: 'deleted' }[payload.action];
        if (payload.action === 'delete') { row.content = ''; row.provenance = { source: 'deleted' }; }
        agentMemoryAudit.get(row.id).push({ revision: row.revision, action: payload.action, content_hash: row.content_hash, occurred_at: stamp });
        return respond(row);
      }
      if (authRefreshOnly) {
        const identity = { id: uid, email: 'auth-fixture@example.invalid', full_name: 'Reload fixture', role_global: 'USER', created_at: stamp };
        if (endpoint === '/api/v1/auth/refresh') {
          authRefreshCalls++;
          if (authScenario === 'refresh-offline') return respond({ detail: 'Temporary refresh outage' }, 503);
          if (authScenario === 'revoked') return respond({ detail: 'Session revoked' }, 401);
          authAccess = authJwt(++authTokenVersion);
          return respond({ user: identity, access_token: authAccess, refresh_token: `fixture-refresh-${authTokenVersion}`, token_type: 'bearer', expires_in: 900 });
        }
        if (endpoint === '/api/v1/auth/me') {
          if (authScenario === 'me-offline') return respond({ detail: 'Temporary identity-check outage' }, 503);
          if (authScenario === 'revoked' || request.headers().authorization !== `Bearer ${authAccess}`) return respond({ detail: 'Expired access fixture' }, 401);
          return respond(identity);
        }
      }
      if (agentDirectoryOnly && endpoint.startsWith('/api/v1/agents')) {
        const payload = request.postData() ? JSON.parse(request.postData()) : {};
        if (endpoint.endsWith('/catalog') && agentCatalogDelayMs) await new Promise(resolve => setTimeout(resolve, agentCatalogDelayMs));
        if (endpoint.endsWith('/catalog')) return respond({ schema_version: 'agent-definitions:v1', features: { management: true, direct_dispatch: true, conversation_membership: true, collaboration: true }, dispatch_capabilities: ['CoordinatorAgent', 'MultimodalEvidenceAgent'], skills: directorySkills, templates: [{ ...dispatchAgent, id: 'CoordinatorAgent' }], models: [{ id: 'fixture-model', name: 'Fixture model', available: true }], capabilities: [{ id: 'CoordinatorAgent', tool_ids: agentProfileOnly ? ['memory_read:v1', 'memory_search:v1'] : [], version: 'v1' }, { id: 'MultimodalEvidenceAgent', tool_ids: [], version: 'v1' }], icons: ['bot', 'search'] });
        if (endpoint === '/api/v1/agents/skills') {
          if (method === 'GET') return respond({ items: directorySkills, total: directorySkills.length });
          const row = { ...payload, name: 'Personal review', description: 'Personal Markdown instructions', tags: [], builtin: false, revision: 1, version: 'fixture-custom' }; directorySkills.push(row); return respond(row, 201);
        }
        if (endpoint.startsWith('/api/v1/agents/skills/')) {
          const index = directorySkills.findIndex(item => endpoint.endsWith('/' + item.id));
          if (index < 0) return respond({ detail: 'Skill unavailable' }, 404);
          if (method === 'GET') return respond(directorySkills[index]);
          if (method === 'DELETE') { directorySkills.splice(index, 1); return request.respond({ status: 204 }); }
          if (skillConflict) return respond({ detail: 'Skill changed; draft retained.' }, 409);
          directorySkills[index] = { ...directorySkills[index], markdown: payload.markdown, revision: directorySkills[index].revision + 1 }; return respond(directorySkills[index]);
        }
        if (endpoint === '/api/v1/agents/groups') {
          if (method === 'GET') return respond({ items: directoryGroups, total: directoryGroups.length });
          const { id, member_ids, ...config } = payload; groupFixture = { revision: 1, config };
          const row = { ...groupFixture, conversation_id: id, name: config.name, updated_at: stamp }; directoryGroups.push(row);
          extraConversations.push({ ...conversation, id, title: config.name });
          dispatchMembers.length = 0;
          for (const agent of [dispatchAgent, dispatchUnsupported].filter(item => member_ids.includes(item.id))) dispatchMembers.push({ agent_id: agent.id, name: agent.name, description: agent.description, icon: agent.icon, status: 'active', version: 1, agent_status: 'enabled', added_at: stamp, updated_at: stamp });
          return respond(row, 201);
        }
        if (endpoint === '/api/v1/agents') {
          if (method === 'GET') return respond({ items: directoryAgents.filter(agent => !agent.deleted), total: directoryAgents.filter(agent => !agent.deleted).length });
          const agent = { ...payload, workspace_id: ws, owner_id: uid, current_revision: 1, created_at: stamp, updated_at: stamp };
          directoryAgentWrites.push(structuredClone(payload)); directoryAgents.push(agent); return respond(agent, 201);
        }
        const target = directoryAgents.find(agent => endpoint === `/api/v1/agents/${agent.id}` || endpoint.startsWith(`/api/v1/agents/${agent.id}/`));
        if (target && endpoint.endsWith('/revisions') && method === 'GET') return respond({ items: [{ id: crypto.randomUUID(), revision: target.current_revision, created_at: stamp, snapshot: structuredClone(target) }], total: 1 });
        if (target && endpoint.endsWith('/clone')) {
          if (payload.expected_revision !== target.current_revision) return respond({ detail: 'Agent changed' }, 409);
          const clone = { ...structuredClone(target), id: payload.id, name: payload.name, current_revision: 1 }; directoryAgents.push(clone); return respond(clone, 201);
        }
        if (target && endpoint === `/api/v1/agents/${target.id}`) {
          if (method === 'GET') { if (agentDefinitionDelayMs) await new Promise(resolve => setTimeout(resolve, agentDefinitionDelayMs)); return target.deleted ? respond({ detail: 'Agent not found' }, 404) : respond(target); }
          if (method === 'DELETE') { target.deleted = true; return request.respond({ status: 204 }); }
          if (payload.expected_revision !== target.current_revision) return respond({ detail: 'Agent changed' }, 409);
          const { expected_revision, ...write } = payload; Object.assign(target, write, { current_revision: expected_revision + 1 }); directoryAgentWrites.push(structuredClone(payload)); return respond(target);
        }
        if (endpoint.endsWith('/conversations')) {
          if (method === 'GET') { const rooms = extraConversations.filter(room => !room.deleted); return respond({ items: rooms.map(room => ({ id: room.id, title: room.title, updated_at: stamp, archived: !!room.is_archived })), total: rooms.length }); }
          extraConversations.push({ ...conversation, id: payload.id, title: dispatchAgent.name });
          if (!dispatchMembers.some(item => item.agent_id === dispatchAgent.id)) dispatchMembers.push({ agent_id: dispatchAgent.id, name: dispatchAgent.name, icon: 'bot', status: 'active', version: 1, agent_status: 'enabled', added_at: stamp, updated_at: stamp });
          return respond({ conversation_id: payload.id, agent_id: dispatchAgent.id, agent_revision: dispatchAgent.current_revision }, 201);
        }
        if (endpoint === `/api/v1/agents/${dispatchAgent.id}`) { if (agentDefinitionDelayMs) await new Promise(resolve => setTimeout(resolve, agentDefinitionDelayMs)); return respond(dispatchAgent); }
      }
      if (endpoint.endsWith('/files') && endpoint.startsWith('/api/v1/agents/conversations/')) return respond({ items: [], total: 0 });
      if (!chatAgentsOnly && endpoint.endsWith('/group') && endpoint.startsWith('/api/v1/agents/conversations/')) return respond({ revision: 0, config: { enabled: false, coordinator_id: null, skill_ids: [], document_ids: [], memory: [], max_rounds: 2 } });
      if (chatAgentsOnly && endpoint.startsWith('/api/v1/agents')) {
        if (chatGroupsOnly && endpoint.includes('/whiteboard')) {
          const body = method === 'POST' ? JSON.parse(request.postData()) : { expected_revision: Number(url.searchParams.get('expected_revision')) };
          groupPinWrites.push({ method, ...body });
          if (groupPinConflict || body.expected_revision !== groupFixture.revision) return respond({ detail: 'Group changed. Reload before pinning.' }, 409);
          if (method === 'POST') {
            const source = messages.find(message => message.id === body.source_message_id && message.role === 'assistant');
            if (!source || !source.content.includes(body.quote)) return respond({ detail: 'Choose an exact passage' }, 422);
            groupFixture.config.whiteboard = [{ id: 'a9100000-0000-4000-8000-000000000001', source_message_id: source.id, source_hash: 'a'.repeat(64), author_id: source.message_metadata?.responding_agent?.id || null, author_name: source.message_metadata?.responding_agent?.name || 'Assistant', quote: body.quote, pinned_at: stamp }];
          } else groupFixture.config.whiteboard = [];
          groupFixture.revision++;
          if (groupPinDelay) await new Promise(resolve => setTimeout(resolve, groupPinDelay));
          return respond(groupFixture);
        }
        if (endpoint === '/api/v1/agents/groups') return respond({ items: directoryGroups, total: directoryGroups.length });
        if (method === 'GET' && [dispatchAgent, dispatchUnsupported].some(agent => endpoint === `/api/v1/agents/${agent.id}`)) return respond([dispatchAgent, dispatchUnsupported].find(agent => endpoint === `/api/v1/agents/${agent.id}`));
        if (endpoint.endsWith('/catalog')) return respond({ schema_version: 'agent-definitions:v1', features: { management: true, direct_dispatch: true, conversation_membership: true, collaboration: chatGroupsOnly }, dispatch_capabilities: chatGroupsOnly ? ['CoordinatorAgent', 'MultimodalEvidenceAgent'] : ['CoordinatorAgent'], skills: [{ id: 'review', name: 'Critical review', version: 'v1' }], templates: [], models: [], capabilities: [], icons: ['bot'] });
        if (endpoint.endsWith('/group')) {
          if (method === 'GET') return respond(groupStatus === 200 ? groupFixture : { detail: 'Group access unavailable' }, groupStatus);
          const body = JSON.parse(request.postData()); groupWrites.push(structuredClone(body));
          if (body.expected_revision !== groupFixture.revision) return respond({ detail: 'Group changed' }, 409);
          delete body.expected_revision;
          groupFixture = { revision: groupFixture.revision + 1, config: body };
          return respond(groupFixture);
        }
        if (endpoint === '/api/v1/agents') return respond({ items: [dispatchAgent, dispatchUnsupported], total: 2 });
        if (endpoint.endsWith('/members')) {
          if (method === 'GET') return respond({ items: dispatchMembers, total: dispatchMembers.length });
          if (dispatchInviteError) return respond({ detail: 'Agent is disabled. Reload members.' }, 409);
          if (chatGroupsOnly) {
            const agent = [dispatchAgent, dispatchUnsupported].find(item => item.id === JSON.parse(request.postData()).agent_id);
            const row = { agent_id: agent.id, name: agent.name, description: '', icon: 'bot', version: 1, status: 'active', agent_status: 'enabled', added_at: stamp, updated_at: stamp };
            dispatchMembers.push(row); return respond(row, 201);
          }
          if (chatAgentsOnly && !dispatchMembers.length) await new Promise(resolve => setTimeout(resolve, 1500));
          if (!dispatchMembers.length) dispatchMembers.push({ agent_id: dispatchAgent.id, name: dispatchAgent.name, description: '', icon: 'bot', version: 1, status: 'active', agent_status: 'enabled', added_at: stamp, updated_at: stamp });
          return respond(dispatchMembers[0], 201);
        }
        if (method === 'PUT') { const body = JSON.parse(request.postData()); const row = dispatchMembers.find(m => endpoint.endsWith(m.agent_id)); row.status = body.status; row.version++; return respond(row); }
      }
      if (endpoint === '/api/v1/preferences') {
        if (settingsScenario === 'preferences-offline') return respond({ detail: 'Preferences temporarily unavailable' }, 503);
        if (method === 'GET') return respond(preferenceFixture);
        const value = JSON.parse(request.postData());
        preferenceWrites.push(value);
        if (settingsScenario === 'preferences-conflict' || value.revision !== preferenceFixture.revision) return respond({ detail: 'Preferences changed. Reload before saving.' }, 409);
        if (value.reminders.timezone === 'Invalid/Timezone') return respond({ detail: 'Unknown timezone' }, 422);
        preferenceFixture = { ...value, revision: preferenceFixture.revision + 1 };
        return respond(preferenceFixture);
      }
      if (endpoint === '/api/v1/notifications/sync' && method === 'POST') { reminderSyncs++; return settingsScenario === 'sync-offline' ? respond({ detail: 'Reminder sync unavailable' }, 503) : respond({ created: 0 }); }
      if (settingsOnly) {
        const payload = request.postData() ? JSON.parse(request.postData()) : {};
        if (endpoint.startsWith('/api/v1/admin/')) { result.unhandled.push({ endpoint, method }); return respond({ detail: 'Admin API forbidden in personal settings' }, 403); }
        if (endpoint === '/api/v1/auth/me') return respond({ id: uid, email: 'fe-fixture@example.invalid', full_name: 'FE Fixture', role_global: settingsRole, created_at: stamp });
        if (endpoint === '/api/v1/auth/otp/request' && method === 'POST') { settingsWrites.push({ endpoint, method }); return respond({ success: true }); }
        if (endpoint === '/api/v1/workspaces' && method === 'GET') return respond({ workspaces: settingsWorkspaces, total: settingsWorkspaces.length });
        if (endpoint === '/api/v1/workspaces' && method === 'POST') { const row = { ...workspace, id: '20000000-0000-4000-8000-000000000003', name: payload.name }; settingsWorkspaces.push(row); settingsWrites.push({ endpoint, method }); return respond(row); }
        if (endpoint.startsWith('/api/v1/workspaces/') && ['PUT', 'DELETE'].includes(method)) {
          settingsWrites.push({ endpoint, method });
          if (settingsScenario === 'workspace-error') return respond({ detail: 'Explicit workspace mutation failure' }, 503);
          const index = settingsWorkspaces.findIndex(row => endpoint.endsWith('/' + row.id));
          if (index < 0 || settingsWorkspaces[index].owner_id !== uid) return respond({ detail: 'Forbidden' }, 403);
          if (method === 'PUT') { settingsWorkspaces[index].name = payload.name; return respond(settingsWorkspaces[index]); }
          settingsWorkspaces.splice(index, 1); return request.respond({ status: 204 });
        }
        if (endpoint === '/api/v1/cloudcode/accounts' && method === 'GET') return settingsScenario === 'partial' ? respond({ detail: 'Account list unavailable fixture' }, 503) : respond(settingsAccounts);
        if (endpoint.startsWith('/api/v1/cloudcode/accounts/')) {
          if (endpoint.endsWith('/details')) return respond({ ...settingsAccounts.find(row => endpoint.includes(row.id)), models: [{ name: 'Fixture reasoning model', percentage: 64, resetTime: '2026-11-10T00:00:00Z' }], totalRequests: 12, dailyRequests: 2, weeklyRequests: 8, successRate: 90 });
          settingsWrites.push({ endpoint, method });
          if (endpoint.endsWith('/default')) settingsAccounts.forEach(row => { row.is_default = endpoint.includes(row.id); });
          if (method === 'DELETE') { const index = settingsAccounts.findIndex(row => endpoint.endsWith('/' + row.id)); if (index >= 0) settingsAccounts.splice(index, 1); }
          return respond({ success: 2, failed: 0, total: 2 });
        }
        if (endpoint.startsWith('/api/v1/apikeys')) {
          if (method === 'GET') return respond(settingsKeys);
          settingsWrites.push({ endpoint, method, provider: payload.provider });
          if (endpoint.endsWith('/test')) return respond({ valid: settingsScenario !== 'key-test-error', status: settingsScenario === 'key-test-error' ? 'unavailable' : 'ready' });
          if (settingsScenario === 'key-save-error') return respond({ detail: 'Explicit key save failure' }, 503);
          if (method === 'POST') { const row = settingsKeys.find(row => row.provider === payload.provider); if (row) Object.assign(row, { isValid: null, status: 'unverified' }); else settingsKeys.push({ provider: payload.provider, hasKey: true, isValid: null, status: 'unverified' }); }
          if (method === 'DELETE') { const index = settingsKeys.findIndex(row => endpoint.endsWith('/' + row.provider)); if (index >= 0) settingsKeys.splice(index, 1); }
          return respond({ success: true });
        }
      }
      if (endpoint.startsWith('/api/v1/learning/planner/')) {
        const payload = request.postData() ? JSON.parse(request.postData()) : null;
        plannerRequests.push({ endpoint, method, payload, workspace: url.searchParams.get('workspace_id') });
        if (endpoint.endsWith('/reminders')) return respond({ created: 0 });
        if (plannerScenario === 'offline') return respond({ detail: 'Planner offline fixture' }, 503);
        if (endpoint.includes('/goals')) {
          const id = endpoint.split('/').at(-1), row = plannerGoals.find(item => item.id === id);
          if (method === 'GET') return row ? respond(row) : respond({ detail: 'Not found' }, 404);
          if (method === 'POST') { const created = { ...payload, workspace_id: ws, created_at: stamp, updated_at: null }; plannerGoals.push(created); return respond(created, 201); }
          if (method === 'PUT') { if (plannerScenario === 'conflict') return respond({ detail: 'Goal changed' }, 409); Object.assign(row, payload, { updated_at: '2026-11-04T10:00:00Z' }); return respond(row); }
        }
        const rows = endpoint.includes('/tasks') ? plannerWork : plannerEvents;
        const id = endpoint.split('/').at(-1);
        if (method === 'POST') { const row = { ...payload, workspace_id: ws, version: 1, created_at: stamp, updated_at: stamp }; rows.push(row); return respond(row, 201); }
        if (method === 'PUT') {
          if (plannerScenario === 'conflict') return respond({ detail: 'This item changed. Reload before saving.' }, 409);
          const row = rows.find(row => row.id === id); Object.assign(row, payload, { version: row.version + 1 }); return respond(row);
        }
        if (method === 'DELETE') { rows.splice(rows.findIndex(row => row.id === id), 1); return request.respond({ status: 204 }); }
        if (endpoint.endsWith('/tasks')) { const items = plannerWork.filter(row => Boolean(row.archived) === (url.searchParams.get('archived') === 'true')); return respond({ items, total: items.length }); }
        if (endpoint.endsWith('/calendar')) return respond({ events: plannerEvents.map(row => ({ ...row, event_id: row.id, occurrence_key: row.start, series_start: row.start, series_end: row.end })), tasks: plannerWork.filter(row => row.due_date && !row.archived), goals: [], reviews: [], timezone: 'Asia/Bangkok' });
        if (endpoint.endsWith('/export')) return respond({ filename: 'thedocai-study.ics', content: 'BEGIN:VCALENDAR\\r\\nVERSION:2.0\\r\\nEND:VCALENDAR\\r\\n' });
        throw new Error('Unhandled planner fixture');
      }
      if (notebookPanelOnly && endpoint.startsWith('/api/v1/memori/')) {
        const payload = request.postData() ? JSON.parse(request.postData()) : null;
        notebookPanelRequests.push({ endpoint, method, payload, workspace: url.searchParams.get('workspace_id'), type: url.searchParams.get('memory_type'), offset: url.searchParams.get('offset') || '0' });
        if (notebookPanelScenario === 'error') return respond({ detail: 'Explicit notebook fixture unavailable' }, 503);
        if (endpoint.endsWith('/recall')) {
          const scenario = notebookPanelScenario;
          if (scenario === 'delay') await new Promise(resolve => setTimeout(resolve, 1600));
          return respond({ facts: payload.query.includes('không tồn tại') ? [] : [facts[51], facts[0], { id: 99999, content: 'LONG_TERM_PRIVATE_NOT_A_NOTE', memory_type: 'memory' }].filter(Boolean).map(f => ({ ...f, similarity: .82 })), query: payload.query, total_found: 3 });
        }
        if (endpoint === `/api/v1/memori/facts/${uid}`) {
          if (method === 'POST') {
            if (notebookPanelScenario === 'duplicate') return respond([]);
            const ids = payload.map((item, index) => { const id = 800 + facts.length + index; facts.push({ ...item, id, created_at: stamp }); return id; });
            return respond(ids);
          }
          const offset = Number(url.searchParams.get('offset') || 0);
          return respond(facts.slice(offset, offset + Number(url.searchParams.get('limit') || 50)));
        }
        if (endpoint.includes('/stats/')) return respond({ total_facts: 0, total_triples: 0 });
        if (endpoint.includes('/knowledge-graph/') || endpoint.includes('/pending-facts/')) return respond([]);
        result.unhandled.push({ endpoint, method });
        return respond({ detail: 'Uncovered notebook fixture' }, 404);
      }
      if (memoryOnly && endpoint.startsWith('/api/v1/memori/')) {
        const payload = request.postData() ? JSON.parse(request.postData()) : null;
        memoryRequests.push({ endpoint, method, payload, workspace: url.searchParams.get('workspace_id'), type: url.searchParams.get('memory_type') });
        if (memoryScenario === 'error') return respond({ detail: 'Fixture memory unavailable' }, 503);
        if (endpoint.includes('/pending-facts/')) {
          const id = Number(endpoint.split('/')[6]);
          if (method === 'GET') return respond(pendingFacts);
          const index = pendingFacts.findIndex(f => f.id === id);
          if (index < 0) return respond({ detail: 'Candidate missing' }, 404);
          const [candidate] = pendingFacts.splice(index, 1);
          if (method === 'POST') facts.push({ ...candidate, id: 300 + id, memory_type: 'memory', source_type: 'conversation', importance_score: payload.importance_score });
          return respond({ success: true });
        }
        if (endpoint.includes('/knowledge-graph/')) return respond([
          { subject_name: 'Người học', subject_type: 'person', predicate: 'prefers', object_name: 'Python', object_type: 'concept' },
          { subject_name: 'Người học', subject_type: 'person', predicate: 'studies', object_name: 'Đồ thị', object_type: 'concept' },
          { subject_name: 'Python', subject_type: 'concept', predicate: 'used_for', object_name: 'Phân tích dữ liệu', object_type: 'concept' },
        ]);
        if (endpoint.includes('/stats/')) return respond({ total_facts: facts.length, total_triples: 3, memory_facts: facts.length });
        if (endpoint.endsWith('/recall')) return respond({ facts: facts.filter(f => payload.query !== 'không tồn tại').slice(0, 2).map(f => ({ ...f, similarity: 0.84 })), query: payload.query, total_found: 2 });
        if (endpoint.endsWith('/bulk-delete')) {
          const ids = memoryScenario === 'partial' ? payload.fact_ids.slice(0, 1) : payload.fact_ids;
          for (let i = facts.length - 1; i >= 0; i--) if (ids.includes(facts[i].id)) facts.splice(i, 1);
          return respond({ deleted_ids: ids, deleted_count: ids.length });
        }
        if (/\/facts\/\d+\/(pin|importance)$/.test(endpoint)) {
          const fact = facts.find(f => f.id === Number(endpoint.split('/').at(-2)));
          if (!fact) return respond({ detail: 'Fact missing' }, 404);
          if (endpoint.endsWith('/pin')) fact.is_pinned = url.searchParams.get('pinned') === 'true';
          else fact.importance_score = Number(url.searchParams.get('importance_score'));
          return respond({ success: true, fact_id: fact.id, pinned: fact.is_pinned, importance_score: fact.importance_score });
        }
        if (/\/facts\/\d+$/.test(endpoint) && method === 'DELETE') {
          const index = facts.findIndex(f => f.id === Number(endpoint.split('/').at(-1)));
          if (index >= 0) facts.splice(index, 1);
          return respond({ success: true });
        }
        if (endpoint === `/api/v1/memori/facts/${uid}`) {
          if (method === 'POST') {
            const scenario = memoryScenario;
            if (scenario === 'delay') await new Promise(resolve => setTimeout(resolve, 1500));
            const ids = payload.map((f, index) => { const id = 900 + facts.length + index; facts.push({ id, ...f, created_at: stamp }); return id; });
            return respond(ids);
          }
          const offset = Number(url.searchParams.get('offset') || 0);
          return respond(facts.slice(offset, offset + Number(url.searchParams.get('limit') || 50)));
        }
        result.unhandled.push({ method, endpoint });
        return respond({ detail: 'Uncovered memory fixture' }, 404);
      }
      const notebookRoute = notebookOnly && endpoint.match(/^\/api\/v1\/study\/notebook-assistant\/([^/]+)(?:\/(stream|threads|proposals)(?:\/([^/]+)\/resolve)?)?$/);
      if (notebookRoute) {
        const body = request.postData() ? JSON.parse(request.postData()) : null;
        const pageKey = decodeURIComponent(notebookRoute[1]);
        const selectedThread = body?.thread_id || url.searchParams.get('thread_id') || 'default';
        const key = `${pageKey}:${selectedThread}`;
        const row = notebookHistories.get(key) || { page_key: pageKey, thread_id: randomUUID(), revision: 0, messages: [] };
        notebookHistories.set(key, row);
        const note = facts.find(item => `note-${item.id}` === pageKey);
        const hash = value => createHash('sha256').update(value).digest('hex');
        const part = notebookRoute[2];
        if (part === 'threads') return respond({ page_key: pageKey, items: [], next_offset: null });
        if (part === 'proposals') {
          if (method === 'GET') return respond({ items: [...notebookProposals.values()].filter(item => item.fixture_key === key).reverse(), next_offset: null });
          if (notebookRoute[3]) {
            const proposal = notebookProposals.get(notebookRoute[3]);
            if (!proposal || !note) return respond({ detail: 'Proposal missing fixture' }, 404);
            if (body.decision === 'reject') { proposal.status = 'rejected'; return respond({ proposal: { id: proposal.id, status: 'rejected' } }); }
            if (hash(note.content) !== proposal.base_hash || body.expected_page_hash !== proposal.base_hash) return respond({ detail: 'Page conflict fixture' }, 409);
            const chars = Array.from(note.content);
            if (proposal.operation !== 'comment') note.content = chars.slice(0, proposal.start).join('') + (proposal.operation === 'delete' ? '' : proposal.replacement) + chars.slice(proposal.end).join('');
            proposal.status = 'accepted'; proposal.result_hash = hash(note.content);
            notebookAppliedEdits.push({ id: proposal.id, content: note.content });
            return respond({ proposal, page_content: note.content, page_hash: proposal.result_hash });
          }
          const answer = row.messages.find(item => item.id === body.message_id && item.role === 'assistant');
          if (!answer || !note || hash(note.content) !== body.page_hash || answer.page_hash !== body.page_hash) return respond({ detail: 'Page changed fixture' }, 409);
          const proposal = { id: randomUUID(), fixture_key: key, thread_id: row.thread_id, message_id: answer.id,
            operation: body.operation, status: 'pending', base_hash: body.page_hash, start: body.start, end: body.end,
            original: Array.from(note.content).slice(body.start, body.end).join(''),
            replacement: body.operation === 'delete' ? '' : (body.operation === 'insert' && !note.content.endsWith('\n\n') ? '\n\n' : '') + answer.content,
            anchor_version: 'page-codepoint:v1' };
          notebookProposals.set(proposal.id, proposal); return respond(proposal);
        }
        if (method === 'GET') return respond(row);
        if (method === 'DELETE') {
          if (Number(url.searchParams.get('expected_revision')) !== row.revision) return respond({ detail: 'History changed fixture' }, 409);
          row.revision++; row.messages = [];
          for (const [id, item] of notebookProposals) if (item.fixture_key === key) notebookProposals.delete(id);
          return respond(row);
        }
        noteAiRequests.push(body);
        const scenario = noteAiScenario;
        if (scenario === 'delay') await new Promise(resolve => { releaseNotebookDelay = resolve; });
        if (scenario === 'error') return respond({ detail: 'Fixture provider unavailable' }, 503);
        if (body.expected_revision !== row.revision) return respond({ detail: 'History changed fixture' }, 409);
        const answer = scenario === 'delay' ? 'Kết quả muộn không được chèn.' : '## Nội dung đề xuất\n\nĐối chiếu kết quả với nguồn trước khi kết luận.';
        const id = randomUUID(), userId = randomUUID(), pageHash = hash(body.page_content), created = new Date().toISOString();
        row.revision++;
        row.messages.push({ id: userId, role: 'user', content: body.question, page_hash: pageHash, created_at: created },
          { id, role: 'assistant', content: answer, page_hash: pageHash, created_at: created, model: 'fixture-model', provider: 'fixture', citations: [] });
        const event = (name, data) => `event: ${name}\ndata: ${JSON.stringify(data)}\n\n`;
        return respond(event('token', { content: answer, index: 0 }) + event('saved', { message_id: id, user_message_id: userId, revision: row.revision, page_hash: pageHash }) + event('done', { total_time_ms: 1 }), 200, 'text/event-stream');
      }
      if (notebookOnly && endpoint === '/api/v1/study/ai-edit' && method === 'POST') {
        noteAiRequests.push(JSON.parse(request.postData()));
        const scenario = noteAiScenario;
        if (scenario === 'delay') await new Promise(resolve => setTimeout(resolve, 1800));
        if (scenario === 'error') return respond({ detail: 'Fixture provider unavailable' }, 503);
        return respond({ edited_text: scenario === 'delay' ? 'Kết quả muộn không được chèn.' : '## Nội dung đề xuất\n\nĐối chiếu kết quả với nguồn trước khi kết luận.', provider: 'fixture', model_used: 'fixture-model', mode: 'insert_after' });
      }
      if (studyViewersOnly && /\/study\/artifacts\/[^/]+\/visuals\//.test(endpoint) && method === 'GET') return respond('<svg xmlns="http://www.w3.org/2000/svg" width="960" height="540"><rect width="960" height="540" fill="#204d48"/><rect x="80" y="180" width="220" height="160" rx="8" fill="#77c8b8"/><path d="M320 260H580" stroke="white" stroke-width="6"/><rect x="600" y="180" width="220" height="160" rx="8" fill="#d9bd70"/><text x="480" y="100" text-anchor="middle" fill="white" font-size="30">LAYOUT FIXTURE - NOT GENERATED MEDIA</text></svg>', 200, 'image/svg+xml');
      if (endpoint.endsWith('/edit') && method === 'PUT') {
        editRequests++;
        return respond('event: error\ndata: {"message":"Fixture edit failed; previous branch preserved","code":"FIXTURE_EDIT_ERROR"}\n\nevent: done\ndata: {}\n\n', 200, 'text/event-stream');
      }
      if (endpoint === '/api/v1/fixture/session-read') {
        await new Promise(resolve => setTimeout(resolve, 500));
        return respond({ content: 'Private fixture for the obsolete session' });
      }
      if (endpoint === '/api/v1/chat/stream' && method === 'POST') {
        const payload = JSON.parse(request.postData());
        streamRequests.push(payload);
        const saved = `60000000-0000-4000-8000-${String(messages.length + 2).padStart(12, '0')}`;
        messages.push({ id: crypto.randomUUID(), conversation_id: convId, role: 'user', content: payload.question, created_at: stamp });
        const metadata = { model: 'fixture-model', citations: [citation], ...(chatAgentsOnly && (payload.agent_id || chatGroupsOnly) ? { responding_agent: { id: dispatchAgent.id, revision: 3, name: dispatchAgent.name, icon: 'bot' } } : {}), ...(chatGroupsOnly ? { group_revision: groupFixture.revision, collaboration: [{ id: 'exchange1', author: { id: dispatchAgent.id, name: dispatchAgent.name, icon: 'bot' }, kind: 'request', content: 'Build a measurable plan', recipient_id: dispatchUnsupported.id, reply_to: null, sequence: 1 }, { id: 'exchange2', author: { id: dispatchUnsupported.id, name: dispatchUnsupported.name, icon: 'search' }, kind: 'response', content: 'Practice two exercises, then self-check.', recipient_id: dispatchAgent.id, reply_to: 'exchange1', sequence: 2 }] } : {}) };
        messages.push({ id: saved, conversation_id: convId, role: 'assistant', content: 'Phản hồi SSE kiểm thử [1].', citations: [citation], created_at: stamp, message_metadata: metadata });
        const events = [ ['token', { content: 'Phản hồi SSE kiểm thử [1].' }], ['citations', { citations: [citation] }], ['metadata', metadata], ['saved', { message_id: saved, conversation_id: convId }], ['done', { total_time_ms: 100 }] ];
        return respond(events.map(([event, payload]) => `event: ${event}\ndata: ${JSON.stringify(payload)}\n\n`).join(''), 200, 'text/event-stream');
      }
      if (endpoint === '/api/v1/study/runs' && method === 'POST') {
        const payload = JSON.parse(request.postData());
        studyRequests.push(payload);
        if (notebookStudyOnly && noteTaskScenario === 'error') return respond({ detail: 'Explicit capacity failure' }, 429);
        const run = { id: `70000000-0000-4000-8000-${String(runs.length + 1).padStart(12, '0')}`, workspace_id: ws, title: payload.title, artifact_type: payload.artifact_type, status: 'QUEUED', stage: 'queued', progress: 0, created_at: stamp, updated_at: stamp, result: {} };
        runs.unshift(run);
        return respond(run);
      }
      if (endpoint.startsWith('/api/v1/study/runs/') && method === 'POST') {
        const run = runs.find(run => endpoint.includes(run.id));
        if (run && endpoint.endsWith('/cancel')) { run.status = 'CANCELED'; run.stage = 'canceled'; return respond(run); }
        if (run && endpoint.endsWith('/retry')) { run.status = 'QUEUED'; run.stage = 'queued'; return respond(run); }
      }
      if (endpoint === `/api/v1/study/artifacts/${artifactId}/export` && method === 'POST') {
        exportRequests.push(endpoint);
        return respond({ artifact_id: artifactId, extension: 'md', status: 'completed', progress: 100, download_ready: true });
      }
      if (endpoint === `/api/v1/memori/facts/${uid}` && method === 'POST') {
        const payload = JSON.parse(request.postData());
        noteRequests.push(payload);
        const ids = payload.map(item => { const id = facts.length + 1; facts.push({ id, ...item, created_at: stamp }); return id; });
        return respond(ids);
      }
      if (endpoint === '/api/v1/memori/facts/bulk-delete' && method === 'POST') {
        const payload = JSON.parse(request.postData());
        const ids = payload.fact_ids;
        for (let index = facts.length - 1; index >= 0; index--) if (ids.includes(facts[index].id)) facts.splice(index, 1);
        return respond({ deleted_ids: ids, deleted_count: ids.length });
      }
      if (/\/memori\/facts\/\d+\/(content|importance|pin)$/.test(endpoint)) {
        const id = Number(endpoint.split('/').at(-2));
        const note = facts.find(fact => fact.id === id);
        if (note && endpoint.endsWith('/content')) { note.content = JSON.parse(request.postData()).content; notePatches.push({ id, content: note.content }); return respond({ success: true, fact_id: id, content: note.content }); }
        if (note && endpoint.endsWith('/importance')) { note.importance_score = Number(url.searchParams.get('importance_score')); return respond({ success: true, fact_id: id, importance_score: note.importance_score }); }
        if (note && endpoint.endsWith('/pin')) { note.is_pinned = url.searchParams.get('pinned') === 'true'; return respond({ success: true, fact_id: id, pinned: note.is_pinned, importance_score: note.importance_score }); }
      }
      if (endpoint === `/api/v1/study/quizzes/${quizId}/attempt` && method === 'PATCH') {
        const payload = JSON.parse(request.postData());
        practiceRequests.push({ endpoint, payload });
        const quiz = quizzes[0];
        const score = payload.answers[0] === 0 ? 1 : 0;
        quiz.last_score = score;
        quiz.last_total = 1;
        quiz.meta = { attempts: [...(quiz.meta?.attempts || []), { score, total: 1, completed_at: new Date().toISOString() }] };
        return respond(quiz);
      }
      if (endpoint === `/api/v1/study/flashcards/${deckId}/cards/c1` && method === 'PATCH') {
        const payload = JSON.parse(request.postData());
        practiceRequests.push({ endpoint, payload });
        Object.assign(decks[0].cards[0], { status: payload.status, last_reviewed_at: new Date().toISOString(), next_review_at: new Date(Date.now() + 86400000).toISOString() });
        return respond(decks[0]);
      }
      if (endpoint.startsWith('/api/v1/chat/conversations/') && ['PUT', 'DELETE'].includes(method)) {
        const id = endpoint.split('/')[5];
        const row = [conversation, ...extraConversations].find(item => item.id === id);
        const payload = request.postData() ? JSON.parse(request.postData()) : {};
        conversationMutations.push({ endpoint, method, payload });
        if (!row) return respond({ detail: 'Fixture conversation missing' }, 404);
        if (endpoint.endsWith('/pin')) row.is_pinned = url.searchParams.get('is_pinned') === 'true';
        else if (endpoint.endsWith('/archive')) row.is_archived = url.searchParams.get('is_archived') === 'true';
        else if (endpoint.endsWith('/note')) {
          if (failConversationNote) return respond({ detail: 'Explicit note failure fixture' }, 503);
          row.note = payload.note;
        } else if (method === 'DELETE') { if (failConversationDelete) return respond({ detail: 'Explicit delete failure fixture' }, 503); row.deleted = true; return respond({}); }
        return respond(row);
      }
      if (endpoint === '/api/v1/chat/conversations/bulk-delete' && method === 'POST') {
        const payload = JSON.parse(request.postData());
        conversationMutations.push({ endpoint, method, payload });
        for (const row of extraConversations) if (payload.conversation_ids.includes(row.id)) row.deleted = true;
        return respond({ deleted_ids: payload.conversation_ids, deleted_count: payload.conversation_ids.length });
      }
      if (endpoint === '/api/v1/memori/recall' && method === 'POST') return respond({ facts: [], triples: [], context: '' });
      if (endpoint === '/api/v1/notifications/review-reminder' && method === 'POST') { reminderRequests.push(url.searchParams.get('timezone_name')); return respond({ created: true }); }
      if (endpoint === '/api/v1/notifications/read-all' && method === 'PUT') { if (settingsScenario === 'read-offline') return respond({ detail: 'Read failed' }, 503); inboxFixture.forEach(item => { item.is_read = true; }); return respond({ success: true }); }
      if (endpoint.startsWith('/api/v1/notifications/') && endpoint.endsWith('/read') && method === 'PUT') {
        if (settingsScenario === 'read-offline') return respond({ detail: 'Read failed' }, 503);
        const item = inboxFixture.find(item => endpoint.includes(item.id));
        if (!item) return respond({ detail: 'Notification missing' }, 404);
        item.is_read = true; return respond(item);
      }
      if (endpoint === '/api/v1/search/details' && method === 'POST') { searchReads.push({ endpoint }); return respond([{ id: citation.chunk_id, document_id: docId, document_title: document.title, content: 'Nội dung chunk đầy đủ từ học liệu fixture.', page_start: 1, page_end: 1, created_at: stamp }]); }
      const changingArtifact = artifacts.find(item => endpoint === `/api/v1/study/artifacts/${item.id}/progress`);
      if (changingArtifact && method === 'PATCH') {
        const payload = JSON.parse(request.postData()); practiceRequests.push({ endpoint, payload });
        if (learningScenario === 'save-error') return respond({ detail: 'Save failed' }, 503);
        changingArtifact.meta ||= {};
        if ('progress' in payload) { changingArtifact.meta.learning_progress = payload.progress; changingArtifact.meta.progress_updated_at = new Date().toISOString(); }
        if (payload.study_status) changingArtifact.meta.study_status = { status: payload.study_status, updated_at: new Date().toISOString() };
        return respond(changingArtifact);
      }
      if (learningTabsOnly && method === 'DELETE' && /^\/api\/v1\/study\/(artifacts|quizzes|flashcards)\/[^/]+$/.test(endpoint)) {
        practiceRequests.push({ endpoint, method });
        if (learningScenario === 'delete-error') return respond({ detail: 'Explicit delete failure' }, 503);
        const collection = endpoint.includes('/artifacts/') ? artifacts : endpoint.includes('/quizzes/') ? quizzes : decks;
        const index = collection.findIndex(item => endpoint.endsWith('/' + item.id));
        if (index < 0) return respond({ detail: 'Not found' }, 404);
        collection.splice(index, 1); return request.respond({ status: 204 });
      }
      if (learningTabsOnly && endpoint.endsWith('/export') && method === 'POST') {
        const item = artifacts.find(item => endpoint.includes(item.id));
        if (item) { exportRequests.push(endpoint); return respond({ artifact_id: item.id, extension: 'md', status: 'completed', progress: 100, download_ready: true }); }
      }
      if (learningTabsOnly && endpoint === '/api/v1/study/outputs/notebook' && method === 'POST') {
        noteRequests.push(JSON.parse(request.postData()));
        return respond({ saved: true, already_saved: false });
      }
      if (agentLifecycleOnly && endpoint === `/api/v1/agent-runs/${lifecycleRun.id}/stop` && method === 'POST') {
        lifecycleStops.push(lifecycleStopStatus);
        if (lifecycleStopStatus !== 200) return respond({ detail: 'Explicit Stop outage fixture' }, lifecycleStopStatus);
        lifecycleRun.status = 'cancelled'; lifecycleRun.error_code = 'CLIENT_CANCELLED'; lifecycleRun.state_version++;
        const event = { ...lifecycleEvents[0], event_id: 'lifecycle-stop', sequence: 206, event_type: 'failed', payload: { status: 'cancelled', error_code: 'CLIENT_CANCELLED' } };
        if (!lifecycleEvents.some(item => item.event_id === event.event_id)) lifecycleEvents.push(event);
        return respond(event);
      }
      if (method !== 'GET') {
        result.unhandled.push({ method, endpoint });
        return respond({ detail: 'Mutation blocked by frontend fixture harness' }, 503);
      }
      if (endpoint === '/api/v1/agent-runs') return lifecycleReadStatus === 200
        ? respond(agentLifecycleOnly ? [lifecycleRun] : []) : respond({ detail: 'Run access revoked' }, lifecycleReadStatus);
      if (agentLifecycleOnly && endpoint === `/api/v1/agent-runs/${lifecycleRun.id}/events`) {
        const cursor = Number(url.searchParams.get('after_sequence') || 0); lifecycleCursors.push(cursor);
        const items = lifecycleEvents.filter(event => event.sequence > cursor).slice(0, 100);
        return respond({ items, next_sequence: items.at(-1)?.sequence || cursor });
      }
      if (endpoint === '/api/v1/workspaces') return respond({ workspaces: [workspace], total: 1 });
      if (endpoint.endsWith('/overview')) return settingsScenario === 'overview-offline' ? respond({ detail: 'Overview unavailable' }, 503) : respond({ document_count: 1, ready_document_count: 1, conversation_count: 1, memory_count: 0, artifact_count: 0, member_count: 1 });
      if (endpoint.endsWith('/members')) return respond([{ user_id: uid, email: 'fe-fixture@example.invalid', full_name: 'FE Fixture', role: 'OWNER', joined_at: stamp }]);
      if (endpoint === '/api/v1/documents') return respond({ documents: sourceDocuments, total: sourceDocuments.length });
      if (endpoint === `/api/v1/documents/${docId}`) return respond(documentStatus === 200 ? document : { detail: 'Fixture resource unavailable' }, documentStatus);
      if (endpoint.includes(`/documents/${docId}/`) && /download|content|preview|text/.test(endpoint)) return respond('Bằng chứng từ học liệu kiểm thử.', 200, 'text/plain');
      if (endpoint.startsWith('/api/v1/categories/')) { categoryReads.push(endpoint); return respond({ categories: [], total: 0 }); }
      if (endpoint.includes('/conversations/') && endpoint.endsWith('/messages')) return respond(messagesStatus === 200 ? { items: messages, conversation_id: convId } : { detail: 'Fixture resource unavailable' }, messagesStatus);
      if (endpoint === `/api/v1/chat/conversations/${convId}`) return respond(conversation);
      if (method === 'GET' && endpoint.startsWith('/api/v1/chat/conversations/')) {
        const row = extraConversations.find(item => endpoint === `/api/v1/chat/conversations/${item.id}`);
        if (row) return respond(row);
      }
      if (endpoint.endsWith('/conversations')) {
        const includeArchived = url.searchParams.get('include_archived') === 'true';
        const items = [conversation, ...extraConversations].filter(row => !row.deleted && Boolean(row.is_archived) === includeArchived);
        return respond({ items, total: items.length, limit: 100, offset: 0 });
      }
      if (endpoint.endsWith('/citations')) return respond([citation]);
      if (endpoint.endsWith('/images')) return respond([]);
      if (endpoint === '/api/v1/search/index') {
        searchReads.push({ endpoint, workspaceId: url.searchParams.get('workspace_id') });
        return respond([{ id: citation.chunk_id, document_id: docId, document_title: document.title, snippet: 'Bằng chứng học liệu kiểm thử.', score: .8, page_start: 1, created_at: stamp }]);
      }
      if (endpoint === '/api/v1/models') return respond({ models: [{ id: 'fixture-model', name: 'Fixture model', upstream_id: 'fixture-model', provider: 'cloudcode', type: 'text', available: true, availability_status: 'available', quota: 98.7121600007 }, { id: 'disabled-fixture-model', name: 'Unavailable fixture model with a long descriptive name for checking menu wrapping', upstream_id: 'unavailable-fixture-model-with-a-long-upstream-identifier', provider: 'cloudcode', type: 'text', available: false, availability_status: 'missing_key' }], total: 2 });
      if (endpoint === '/api/v1/cloudcode/accounts') return respond([]);
      if (/api.?keys/.test(endpoint)) return respond([]);
      if (endpoint === '/api/v1/admin/users') return respond({ users: [], total: 0, active_count: 0, admin_count: 0 });
      if (endpoint === '/api/v1/study/runs') return respond({ items: runs, total: runs.length });
      if (endpoint.startsWith('/api/v1/study/runs/')) return respond(runs.find(run => endpoint.endsWith(run.id)) || {});
      if (endpoint === '/api/v1/study/artifacts') return respond({ items: artifacts, total: artifacts.length });
      if (endpoint === '/api/v1/study/learner-profile') return learningScenario === 'profile-error' ? respond({ detail: 'Unavailable profile' }, 503) : respond({
        user_id: learningScenario === 'foreign-profile' ? 'foreign-user' : uid, workspace_id: ws,
        concepts: learningScenario === 'analysis-empty' ? [] : [{ concept_key: 'data', title: 'Phân tích dữ liệu', mastery: .4, confidence: .6, attempts: 3, last_observed_at: stamp, source_ids: [quizId] }],
        goals: plannerGoals.map(item => ({ ...item, target_date: item.target_at })), profile_confidence: .6, generated_at: stamp,
        context: { window_days: 30, messages_scanned: learningScenario === 'analysis-empty' ? 0 : 12, messages_limit: 100, chat_truncated: false,
          chat_requests: learningScenario === 'analysis-empty' ? [] : [{ kind: 'step_by_step', preferred: true, message_id: messages[0].id, conversation_id: convId, observed_at: stamp }, { kind: 'examples', preferred: false, message_id: messages[0].id, conversation_id: convId, observed_at: stamp }],
          recent_activity: learningScenario === 'analysis-empty' ? [] : [{ kind: 'artifact', source_id: artifacts[0].id, title: 'Bài phân tích đã lưu câu trả lời với tên rất dài để kiểm tra co giãn giao diện', observed_at: stamp }] },
        suggested_step: { action_type: learningScenario === 'analysis-empty' ? 'diagnostic_quiz' : 'review_concept', concept_key: learningScenario === 'analysis-empty' ? null : 'data', topic: learningScenario === 'analysis-empty' ? null : 'Phân tích dữ liệu', estimated_minutes: 20, rationale: 'Synthetic deterministic recommendation from recorded practice.' },
        quiz_trends: learningScenario === 'analysis-empty' ? [] : [{ quiz_id: quizId, title: 'Quiz kiểm thử', previous_percent: 40, latest_percent: 80, previous_at: '2026-11-01T00:00:00Z', latest_at: stamp }],
      });
      if (endpoint === '/api/v1/study/artifact-summaries') {
        const items = learningScenario === 'empty' ? [] : artifacts.map(({ content_markdown, ...item }) => ({ ...item, learning_progress: item.meta?.learning_progress || {}, progress_updated_at: item.meta?.progress_updated_at, study_status: item.meta?.study_status || {} }));
        const offset = Number(url.searchParams.get('offset') || 0);
        return respond({ items: items.slice(offset, offset + Number(url.searchParams.get('limit') || 100)), total: items.length });
      }
      if (endpoint === '/api/v1/study/quizzes') return learningScenario === 'partial'
        ? respond({ detail: 'Explicit unavailable quiz fixture' }, 503)
        : respond({ items: learningScenario === 'empty' ? [] : quizzes, total: learningScenario === 'empty' ? 0 : quizzes.length });
      if (endpoint === '/api/v1/study/flashcards') return respond({ items: learningScenario === 'empty' ? [] : decks, total: learningScenario === 'empty' ? 0 : decks.length });
      if (learningTabsOnly) {
        const item = [...quizzes, ...decks].find(item => endpoint.endsWith('/' + item.id));
        if (item) return respond(item);
        const download = artifacts.find(item => endpoint === `/api/v1/study/artifacts/${item.id}/download`);
        if (download) { downloadRequests.push(endpoint); return request.respond({ status: 200, contentType: 'text/markdown', headers: { 'Content-Disposition': 'attachment; filename="fixture-summary.md"' }, body: download.content_markdown }); }
      }
      if (endpoint === `/api/v1/study/artifacts/${artifactId}/download`) {
        downloadRequests.push(endpoint);
        return request.respond({ status: 200, contentType: 'text/markdown', headers: { 'Content-Disposition': 'attachment; filename="fixture-summary.md"' }, body: artifacts[0].content_markdown });
      }
      const learningArtifact = artifacts.find(item => endpoint === `/api/v1/study/artifacts/${item.id}` || endpoint === `/api/v1/study/artifacts/${item.id}/progress`);
      if (learningArtifact && method === 'GET') return respond(learningArtifact);
      if (endpoint.startsWith('/api/v1/study/')) return respond({ items: [], total: 0 });
      if (endpoint === `/api/v1/memori/facts/${uid}`) { memoryReads.push(url.searchParams.get('memory_type')); return respond(facts.filter(fact => !url.searchParams.get('memory_type') || fact.memory_type === url.searchParams.get('memory_type'))); }
      if (endpoint.includes('/memori/')) return respond(endpoint.includes('/stats/') ? {} : []);
      if (endpoint === '/api/v1/notifications' || endpoint === '/api/v1/notifications/inbox') {
        notificationReads.push(Object.fromEntries(url.searchParams));
        if (settingsScenario === 'inbox-offline') return respond({ detail: 'Inbox unavailable' }, 503);
        const category = url.searchParams.get('category') || 'all', learningTypes = ['study_review', 'learning_goal', 'learning_task', 'learning_continue', 'learning_schedule'];
        const rows = inboxFixture.filter(row => (!url.searchParams.get('unread_only') || url.searchParams.get('unread_only') !== 'true' || !row.is_read) && (category === 'all' || (category === 'learning' ? learningTypes.includes(row.type) : category === 'jobs' ? row.type === 'job' : row.type === category)));
        const offset = Number(url.searchParams.get('offset') || 0), limit = Number(url.searchParams.get('limit') || 20);
        return respond({ items: rows.slice(offset, offset + limit), total: rows.length, unread_count: badgeUnreadFixture ?? inboxFixture.filter(item => !item.is_read).length });
      }
      if (endpoint === '/api/v1/auth/recent-activity') return respond({ items: [] });
      if (endpoint === '/api/v1/auth/me') return respond({ id: uid, email: 'fe-fixture@example.invalid', full_name: 'FE Fixture', role_global: 'admin', created_at: stamp });
      if (endpoint.includes('health')) return respond({ ok: true, version: 'fixture', providers: [] });
      result.unhandled.push({ method, endpoint });
      return respond({ detail: 'GET not covered by fixture' }, 404);
    })().catch(error => { result.errors.push(`Harness: ${error.message}`); if (!request.isInterceptResolutionHandled()) void request.abort(); });
  };
  page.on('request', interceptRequest);
  await page.setViewport({ width: 1440, height: 960 });
  await page.goto(origin + '/chat', { waitUntil: 'networkidle2', timeout: 90000 });
  await page.waitForFunction(() => location.pathname === '/login', { timeout: 30000 });
  check('anonymous_chat_requires_login', new URL(page.url()).pathname === '/login');
  await page.waitForSelector('.workspace-auth input[type=email]');
  check('login_uses_single_column_workspace_theme', await page.$eval('.workspace-auth', el => {
    const section = el.querySelector('section');
    const box = section.getBoundingClientRect();
    return box.width <= 440 && getComputedStyle(el).backgroundImage === 'none' && el.querySelectorAll('h1').length === 1;
  }));
  await page.screenshot({ path: path.join(output, 'login-desktop.png') }); result.screenshots.push('login-desktop.png');
  await page.setViewport({ width: 390, height: 844 });
  check('login_form_fits_mobile_without_horizontal_scroll', await page.$eval('.workspace-auth form', el => { const box = el.getBoundingClientRect(); return box.width > 250 && box.left >= 0 && box.right <= innerWidth && document.documentElement.scrollWidth <= innerWidth; }));
  await page.screenshot({ path: path.join(output, 'login-mobile.png') }); result.screenshots.push('login-mobile.png');
  await page.setViewport({ width: 1440, height: 960 });
  await page.evaluate(({ uid, ws, convId, stamp }) => {
    const user = { id: uid, email: 'fe-fixture@example.invalid', name: 'FE Fixture', role: 'admin', createdAt: stamp };
    localStorage.setItem('accessToken', 'fixture-only-not-a-credential');
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user, accessToken: 'fixture-only-not-a-credential' }));
    localStorage.setItem('currentWorkspaceId', ws);
    localStorage.setItem(`lastConversationId:${ws}`, convId);
    localStorage.setItem('ocr_ink_language', 'vi');
    sessionStorage.setItem(`chat-ui:${ws}`, JSON.stringify({ selectedCategoryIds: ['obsolete-category-fixture'], selectAllDocs: false }));
  }, { uid, ws, convId, stamp });
  if (authRefreshOnly) await page.evaluate(({ uid, token }) => {
    const user = { id: uid, email: 'auth-fixture@example.invalid', name: 'Reload fixture', role: 'user', createdAt: '' };
    localStorage.setItem('accessToken', token); localStorage.setItem('refreshToken', 'fixture-refresh-initial');
    localStorage.setItem('ocr-ink-auth', JSON.stringify({ user, accessToken: token, refreshToken: 'fixture-refresh-initial', accessTokenExpiresAt: '2000-01-01T00:00:00Z' }));
  }, { uid, token: authJwt(-1) });
  await page.goto(origin + '/chat', { waitUntil: 'networkidle2', timeout: 90000 });
  if (authRefreshOnly && new URL(page.url()).pathname === '/login') {
    check('expired_access_refreshes_instead_of_forcing_login', false);
    return;
  }
  await page.waitForSelector('[data-chat-main]');
  await page.waitForSelector('[data-conversation-timeline] [data-conversation-id]');
  if (conversationActionsOnly) {
    result.scope += ' Shared conversation menus, confirmed soft-delete and failure/running guards using API doubles only; no real workspace deletion.';
    for (const surface of ['chat', 'agent', 'group']) {
      conversation.deleted = false;
      groupFixture = { revision: surface === 'group' ? 1 : 0, config: { name: 'QA group menu', description: '', enabled: surface === 'group', coordinator_id: dispatchAgent.id, skill_ids: [], document_ids: [], memory: [], member_instructions: {}, whiteboard: [], max_rounds: 2 } };
      dispatchMembers.length = 0;
      if (surface !== 'chat') dispatchMembers.push({ agent_id: dispatchAgent.id, name: dispatchAgent.name, icon: 'bot', status: 'active', version: 1, agent_status: 'enabled', added_at: stamp, updated_at: stamp });
      const suffix = surface === 'agent' ? `&agent_id=${dispatchAgent.id}&agent_revision=${dispatchAgent.current_revision}` : surface === 'group' ? '&agent_group=1' : '';
      await page.goto(`${origin}/chat?workspace_id=${ws}&conversation_id=${convId}${suffix}`, { waitUntil: 'networkidle2' });
      await page.waitForSelector(`[data-chat-context=${surface}] [data-chat-actions]`);
      for (const width of [1440, 390, 320]) {
        await page.setViewport({ width, height: 960 });
        check(`${surface}_header_with_actions_fits_${width}`, await page.$eval('.chat-session-toolbar', el => el.scrollWidth <= el.clientWidth + 1 && el.getBoundingClientRect().right <= innerWidth + 1));
      }
      await page.click('[data-chat-actions]'); await page.waitForSelector('[data-chat-actions-menu]');
      check(`${surface}_menu_has_only_relevant_actions`, (await page.$$('[data-chat-actions-menu] [role=menuitem]')).length === (surface === 'agent' ? 7 : 3) && !!await page.$('[data-chat-delete-conversation]'));
      const shot = `${surface}-conversation-actions-320.png`; await page.screenshot({ path: path.join(output, shot) }); result.screenshots.push(shot);
      await page.click('[data-chat-delete-conversation]'); await page.waitForSelector('[data-chat-action-confirm]');
      const before = conversationMutations.length;
      await page.locator('[role=alertdialog] button').filter(el => el.textContent === 'Hủy').click(); await page.waitForSelector('[role=alertdialog]', { hidden: true });
      check(`${surface}_delete_cancel_preserves_room_and_agent`, !conversation.deleted && !dispatchAgent.deleted && conversationMutations.length === before);
      await page.evaluate(async id => { const suffix = '/src/stores/chatStore.ts'; const url = performance.getEntriesByType('resource').findLast(entry => new URL(entry.name).pathname === suffix)?.name || suffix; const { useChatStore } = await import(url); useChatStore.getState().setSending(id, true); }, convId);
      await page.click('[data-chat-actions]'); await page.waitForSelector('[data-chat-delete-conversation][aria-disabled=true]');
      check(`${surface}_delete_disabled_while_sending`, await page.$eval('[data-chat-delete-conversation]', el => el.getAttribute('aria-disabled') === 'true'));
      await page.keyboard.press('Escape'); await page.waitForSelector('[data-chat-actions-menu]', { hidden: true });
      await page.evaluate(async id => { const suffix = '/src/stores/chatStore.ts'; const url = performance.getEntriesByType('resource').findLast(entry => new URL(entry.name).pathname === suffix)?.name || suffix; const { useChatStore } = await import(url); useChatStore.getState().setSending(id, false); }, convId);
      failConversationDelete = true;
      await page.click('[data-chat-actions]'); await page.waitForSelector('[data-chat-delete-conversation]:not([aria-disabled=true])'); await page.click('[data-chat-delete-conversation]'); await page.waitForSelector('[data-chat-action-confirm]'); await page.click('[data-chat-action-confirm]');
      await page.waitForFunction(() => document.body.textContent.includes('Chưa xóa được hội thoại'));
      check(`${surface}_failed_delete_keeps_current_room`, !conversation.deleted && new URL(page.url()).searchParams.get('conversation_id') === convId);
      failConversationDelete = false;
      await page.waitForSelector('[role=alertdialog]', { hidden: true });
      await new Promise(resolve => setTimeout(resolve, 350));
      await page.waitForSelector('[data-chat-actions]:not(:disabled)'); await page.click('[data-chat-actions]'); await page.waitForSelector('[data-chat-delete-conversation]'); await page.click('[data-chat-delete-conversation]'); await page.waitForSelector('[data-chat-action-confirm]'); await page.click('[data-chat-action-confirm]');
      await page.waitForFunction(id => new URL(location.href).searchParams.get('conversation_id') !== id, {}, convId);
      check(`${surface}_confirmed_delete_uses_existing_soft_delete_only`, conversation.deleted && !dispatchAgent.deleted && conversationMutations.at(-1)?.endpoint === `/api/v1/chat/conversations/${convId}` && conversationMutations.at(-1)?.method === 'DELETE');
    }
    check('conversation_actions_never_call_model_or_change_agent_configuration', streamRequests.length === 0 && directoryAgentWrites.length === 0);
    return;
  }
  if (agentEntryOnly) {
    result.scope += ' Agent directory typography and chat/profile entry only; no model or persisted mutations.';
    for (const theme of ['light', 'dark']) {
      await page.evaluate(value => { localStorage.setItem('theme', value); document.documentElement.classList.toggle('dark', value === 'dark'); }, theme);
      for (const view of ['personal', 'groups', 'skills']) {
        await page.goto(`${origin}/agents?view=${view}`, { waitUntil: 'networkidle2' });
        await page.waitForSelector('[data-agents-breadcrumb] h1');
        for (const width of [1440, 390, 320]) {
          await page.setViewport({ width, height: 960 });
          check(`agent_${view}_title_14px_${theme}_${width}`, await page.$eval('[data-agents-breadcrumb] h1', el => {
            const style = getComputedStyle(el), header = el.closest('header');
            return style.fontSize === '14px' && style.fontWeight === '400' && header.scrollWidth <= header.clientWidth + 1;
          }));
          if (view === 'personal') {
            await page.waitForSelector('[data-agent-directory-row]');
            check(`personal_directory_rows_compact_${theme}_${width}`, await page.$$eval('[data-agent-directory-row]', rows => rows.every(row => row.getBoundingClientRect().height <= 90 && getComputedStyle(row.querySelector('h3')).fontSize === '13px' && [...row.querySelectorAll('.workspace-icon-button')].every(button => button.getBoundingClientRect().width === 28 && button.getBoundingClientRect().height === 28 && !button.textContent.trim() && !!button.title))));
          }
        }
      }
    }
    await page.setViewport({ width: 1440, height: 960 });
    const directory = `${origin}/agents?view=personal`;
    await page.goto(directory, { waitUntil: 'networkidle2' });
    await page.waitForSelector(`[data-agent-row="${dispatchAgent.id}"]`);
    check('directory_does_not_show_configuration_on_entry', !await page.$('[data-agent-form]') && await page.$$eval('[data-agent-template]', entries => entries.every(el => el.getClientRects().length === 0)));
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: 960 });
      check(`personal_directory_has_balanced_gutters_${width}`, await page.$eval('.agents-page-content > [data-agent-manager]', el => { const r = el.getBoundingClientRect(), p = el.parentElement.getBoundingClientRect(); return r.width <= 1040 && r.left - p.left >= 11 && p.right - r.right >= 11 && Math.abs((r.left - p.left) - (p.right - r.right)) <= 18; }));
    }
    await page.setViewport({ width: 1440, height: 960 });
    await page.click(`[data-agent-row="${dispatchAgent.id}"]`);
    await page.waitForSelector('[data-agent-detail-new]');
    check('agent_card_opens_launcher_not_legacy_split_editor', new URL(page.url()).pathname === `/agents/${dispatchAgent.id}` && !await page.$('[data-agent-form]'));
    await page.click('[data-agent-detail-actions]'); await page.waitForSelector('[data-agent-detail-menu]');
    check('agent_actions_menu_exists_before_first_chat', (await page.$$('[data-agent-detail-menu] [role=menuitem]')).length === 7 && await page.$eval('[data-agent-download-chat]', el => el.getAttribute('aria-disabled') === 'true') && await page.$eval('[data-chat-delete-conversation]', el => el.getAttribute('aria-disabled') === 'true'));
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-agent-detail-menu]', { hidden: true });
    await page.goto(directory, { waitUntil: 'networkidle2' });
    await page.waitForSelector(`[data-agent-configure="${dispatchAgent.id}"]`);
    await page.click(`[data-agent-configure="${dispatchAgent.id}"]`);
    await page.waitForSelector('.agent-profile-panel [data-agent-form]');
    check('explicit_configuration_uses_right_profile_panel', !!await page.$('[data-agent-detail-main]') && await page.$$eval('[data-agent-list] [data-agent-row]', rows => rows.every(el => el.getClientRects().length === 0)));
    check('configuration_has_no_redundant_large_version_heading', await page.$eval('[data-agent-form]', el => !el.querySelector('h3') && Number(el.dataset.agentConfigRevision) > 0));
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: 960 });
      await page.$eval('[data-agent-compact-actions]', el => el.scrollIntoView({ block: 'center' }));
      check(`configuration_actions_are_compact_same_row_${width}`, await page.$eval('[data-agent-compact-actions]', el => {
        const save = el.querySelector('[data-agent-save]'), history = el.querySelector('[data-agent-history]');
        const a = save.getBoundingClientRect(), b = history.getBoundingClientRect();
        return a.width >= 50 && a.width <= 120 && a.height === 28 && b.width >= 50 && b.width <= 120 && b.height === 28 && Math.abs(a.top - b.top) < 1 && save.textContent.trim() === 'Lưu' && history.textContent.trim() === 'Phiên bản' && getComputedStyle(history).borderTopWidth === '1px' && !!save.title && !!history.title && el.scrollWidth <= el.clientWidth + 1;
      }));
      const name = `agent-config-actions-${width}.png`; await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name);
    }
    await page.click('[data-agent-form] [data-agent-history]'); await page.waitForSelector('[data-agent-revisions]');
    check('compact_configuration_history_still_opens', !!await page.$('[data-agent-revisions]'));
    await page.goto(directory, { waitUntil: 'networkidle2' });
    await page.waitForSelector(`[data-agent-start-chat="${dispatchAgent.id}"]`);
    await page.click(`[data-agent-start-chat="${dispatchAgent.id}"]`);
    await page.waitForSelector('[data-agent-detail-new]');
    check('chat_entry_does_not_create_room_implicitly', extraConversations.length === 0);
    extraConversations.push({ ...conversation, id: convId, title: 'Existing direct room' });
    dispatchMembers.push({ agent_id: dispatchAgent.id, name: dispatchAgent.name, icon: 'bot', status: 'active', version: 1, agent_status: 'enabled', added_at: stamp, updated_at: stamp });
    await page.goto(directory, { waitUntil: 'networkidle2' });
    await page.waitForSelector(`[data-agent-row="${dispatchAgent.id}"]`);
    await page.click(`[data-agent-row="${dispatchAgent.id}"]`);
    await page.waitForSelector('[data-chat-context=agent]');
    check('existing_agent_chat_resumes_same_room', new URL(page.url()).searchParams.get('conversation_id') === convId && extraConversations.length === 1);
    await page.waitForSelector('[data-chat-context=agent] [data-agent-detail-actions]');
    await page.click('[data-agent-detail-actions]'); await page.waitForSelector('[data-agent-detail-menu]');
    check('agent_chat_keeps_same_action_menu_with_conversation_delete', (await page.$$('[data-agent-detail-menu] [role=menuitem]')).length === 7 && await page.$eval('[data-agent-download-chat]', el => el.getAttribute('aria-disabled') !== 'true'));
    await page.click('[data-agent-status-toggle]'); await page.waitForSelector('[data-agent-detail-confirm]');
    await page.locator('[role=alertdialog] button').filter(el => el.textContent === 'Hủy').click(); await page.waitForSelector('[role=alertdialog]', { hidden: true });
    check('entry_makes_no_model_or_configuration_writes', streamRequests.length === 0 && directoryAgentWrites.length === 0);
    await page.goto(directory, { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-agent-list]');
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: 960 });
      const name = `agent-entry-${width}.png`;
      await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name);
    }
    await page.setViewport({ width: 1440, height: 960 });
    await page.goto(`${origin}/agents?view=personal&new=1`, { waitUntil: 'networkidle2' }); await page.waitForSelector('[data-agent-name]');
    await page.locator('[data-agent-name]').fill('Keep unsaved Agent');
    const allAgents = '.workspace-desktop-navigation [data-agent-sidebar] a[href="/agents?view=personal"]';
    await page.click(allAgents); await page.waitForSelector('[data-agent-confirm]');
    await page.locator('[role=alertdialog] button').filter(el => el.textContent === 'Hủy').click(); await page.waitForSelector('[role=alertdialog]', { hidden: true });
    check('all_agents_cancel_keeps_creation_draft', await page.$eval('[data-agent-name]', el => el.value === 'Keep unsaved Agent'));
    await page.click(allAgents); await page.waitForSelector('[data-agent-confirm]'); await page.click('[data-agent-confirm]'); await page.waitForSelector('[data-agent-form]', { hidden: true });
    check('all_agents_exits_creation_and_shows_directory', (await page.$$('[data-agent-row]')).length === 2);
    await page.goto(`${origin}/agents?view=groups&new=1`, { waitUntil: 'networkidle2' }); await page.waitForSelector('[data-group-name]');
    await page.locator('[data-group-name]').fill('Keep unsaved group');
    const allGroups = '.workspace-desktop-navigation [data-agent-sidebar] a[href="/agents?view=groups"]';
    await page.click(allGroups); await page.waitForSelector('[data-group-discard]');
    await page.locator('[role=alertdialog] button').filter(el => el.textContent === 'Hủy').click(); await page.waitForSelector('[role=alertdialog]', { hidden: true });
    check('all_groups_cancel_keeps_creation_draft', await page.$eval('[data-group-name]', el => el.value === 'Keep unsaved group'));
    await page.click(allGroups); await page.waitForSelector('[data-group-discard]'); await page.click('[data-group-discard]'); await page.waitForSelector('[data-group-create-form]', { hidden: true });
    check('all_groups_exits_creation_without_saving', directoryGroups.length === 0 && directoryAgentWrites.length === 0);
    return;
  }
  if (fileLibraryOnly) {
    result.scope += ' Unified file library, compact Agent/group creation and group profile with explicit API doubles; no model or user-data mutation.';
    const type = async (selector, value) => { await page.click(selector); await page.keyboard.down('Control'); await page.keyboard.press('A'); await page.keyboard.up('Control'); await page.keyboard.type(value); };
    const fits = async selector => page.$eval(selector, el => { const box = el.getBoundingClientRect(); return box.left >= -1 && box.right <= innerWidth + 1 && el.scrollWidth <= el.clientWidth + 1; });
    const shot = async name => { await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name); };
    await page.click('[data-chat-files]'); await page.waitForSelector('[data-chat-panel=files] [data-managed-file]');
    check('files_icon_replaces_image_only_action', await page.$eval('[data-chat-files]', el => el.getAttribute('aria-label').includes('Tệp') && !el.querySelector('.lucide-image')));
    for (const extension of Object.keys(documentFileBytes)) {
      await page.click('[data-file-type]'); await page.waitForSelector(`[data-file-type-option="${extension}"]`); await page.click(`[data-file-type-option="${extension}"]`);
      await page.waitForSelector(`[data-managed-file="file-${extension}"]`);
      check(`file_filter_${extension}_uses_typed_api`, libraryReads.at(-1).format === extension && libraryReads.at(-1).workspace_id === ws && (await page.$$('[data-managed-file]')).length === 1);
    }
    await page.click('[data-agent-file=file-md]');
    for (let i = 0; i < 100 && !(await readdir(downloadFolder)).includes('bao-cao.md'); i++) await new Promise(resolve => setTimeout(resolve, 100));
    check('file_library_downloads_actual_renderer_bytes', Buffer.compare(await readFile(path.join(downloadFolder, 'bao-cao.md')), documentFileBytes.md) === 0);
    check('file_rows_show_source_conversation', await page.$eval('[data-managed-file=file-md] [data-file-origin]', el => el.textContent.includes('Hội thoại xuất báo cáo')));
    await page.click('[data-file-open=file-md]'); await page.waitForSelector('[data-file-preview-content]');
    check('file_name_opens_saved_content_preview', await page.$eval('[data-file-preview-content]', el => el.textContent.includes('Nội dung tệp đã lưu')));
    await page.click('[aria-label="Về danh sách tệp"]'); await page.waitForSelector('[data-chat-panel=files]');
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: 960 }); await new Promise(resolve => setTimeout(resolve, 250));
      check(`file_header_and_list_fit_${width}`, await fits('[data-chat-panel=files]') && await fits('.generated-files-header'));
      await shot(`file-library-${width}.png`);
    }
    await page.click('[data-file-type]'); await page.click('[data-file-type-option=all]');
    await page.waitForSelector('[data-files-more]');
    for (let i = 0; i < 4 && await page.$('[data-files-more]'); i++) {
      const count = (await page.$$('[data-managed-file]')).length;
      await page.click('[data-files-more]');
      await page.waitForFunction(before => document.querySelectorAll('[data-managed-file]').length > before, {}, count);
    }
    check('file_library_pagination_keeps_all_native_files', (await page.$$('[data-managed-file]')).length === documentFileFormats.length);
    await page.click('[data-file-source=file-md]'); await page.waitForSelector('[data-chat-panel=files]', { hidden: true });
    check('file_source_reveals_original_conversation', new URL(page.url()).searchParams.get('conversation_id') === convId);
    await page.click('[data-chat-files]'); await page.waitForSelector('[data-chat-panel=files] [data-managed-file]');
    libraryError = true; await page.click('[data-files-refresh]'); await page.waitForSelector('[data-chat-panel=files] [role=alert]');
    check('file_library_outage_is_not_an_empty_success', await page.$eval('[data-chat-panel=files]', el => el.querySelector('[role=alert]').textContent.includes('unavailable')));
    libraryError = false;
    await page.setViewport({ width: 1440, height: 960 });
    await page.goto(`${origin}/agents/${dispatchAgent.id}?workspace_id=${ws}&tab=files`, { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-agent-profile-panel] [data-agent-files-trigger]');
    check('agent_files_trigger_is_directly_below_bound_documents', await page.$eval('[data-agent-profile-panel] [data-agent-files-section]', el => el.previousElementSibling?.textContent.includes('Học liệu được gắn')));
    await page.locator('[data-agent-profile-panel] [data-agent-files-trigger]').click();
    await page.waitForSelector('[data-agent-file-library] [data-managed-file]');
    check('agent_files_popover_replaces_profile_files_tab', await page.$$eval('[data-agent-profile-tab]', tabs => tabs.map(tab => tab.dataset.agentProfileTab).join(',') === 'configure,memory,history') && !await page.$('[data-chat-files]') && Boolean(await page.$('[data-agent-files-popover]')));
    check('agent_files_request_actual_agent_not_active_room', libraryReads.at(-1).agent_id === dispatchAgent.id && !libraryReads.at(-1).conversation_id);
    await page.click('[data-agent-files-popover] [data-file-type]'); await page.waitForSelector('[data-file-type-option=md]'); await page.click('[data-file-type-option=md]');
    await page.waitForSelector('[data-agent-files-popover] [data-managed-file=file-md]');
    check('nested_file_filter_preserves_popover_and_agent_scope', Boolean(await page.$('[data-agent-files-popover]')) && libraryReads.at(-1).format === 'md' && libraryReads.at(-1).agent_id === dispatchAgent.id);
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: 960 });
      await new Promise(resolve => setTimeout(resolve, 300));
      check(`agent_file_profile_fits_${width}`, await fits('[data-agent-profile-panel]') && await fits('[data-agent-profile-panel] .chat-panel-header') && await fits('[data-agent-files-popover]') && await fits('[data-agent-file-library] .generated-files-header'));
      await shot(`agent-profile-files-${width}.png`);
    }
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-agent-files-popover]', { hidden: true });
    check('file_popover_escape_keeps_agent_profile', Boolean(await page.$('[data-agent-profile-panel]')));
    await page.setViewport({ width: 1440, height: 960 });
    await page.goto(origin + '/agents?new=1', { waitUntil: 'networkidle2' }); await page.waitForSelector('[data-agent-name]');
    await type('[data-agent-name]', 'Compact assistant'); await type('[data-agent-instructions]', 'Keep sources and user scope.');
    check('new_agent_has_one_compact_form_all_fields_visible', await page.$eval('[data-agent-form]', el => !el.querySelector('[data-agent-setup-step]') && [...el.querySelectorAll('.agent-setup-pane')].length === 4 && [...el.querySelectorAll('.agent-setup-pane')].every(pane => !pane.hidden)));
    await shot('new-agent-desktop.png');
    for (const width of [390, 320]) { await page.setViewport({ width, height: 960 }); check(`new_agent_form_fits_${width}`, await fits('[data-agent-form]')); await shot(`new-agent-${width}.png`); }
    await page.click('[data-agent-save]'); await page.waitForSelector('[data-agent-detail-new]');
    check('compact_agent_create_preserves_payload', directoryAgentWrites.at(-1)?.name === 'Compact assistant' && directoryAgentWrites.at(-1)?.config.instructions === 'Keep sources and user scope.');
    check('created_agent_opens_its_page_without_editor_action_row', new URL(page.url()).pathname === `/agents/${directoryAgentWrites.at(-1).id}` && !await page.$('[data-agent-form]'));
    await page.setViewport({ width: 1440, height: 960 });
    await page.goto(origin + '/agents?view=groups&new=1', { waitUntil: 'networkidle2' }); await page.waitForSelector('[data-group-name]');
    await type('[data-group-name]', 'Compact team');
    await page.click('[data-group-create-form] [data-agent-multi-select] button');
    for (const agent of [dispatchAgent, dispatchUnsupported]) {
      await page.waitForSelector(`[data-agent-choice="${agent.id}"]`);
      await page.click(`[data-agent-choice="${agent.id}"]`);
      await page.waitForFunction(id => document.querySelector(`[data-agent-choice="${id}"]`)?.getAttribute('aria-checked') === 'true', {}, agent.id);
      result.memberSelection = [...(result.memberSelection || []), await page.$$eval('[data-agent-choice]', options => options.map(el => ({ id: el.dataset.agentChoice, checked: el.getAttribute('aria-checked') })))];
      await new Promise(resolve => setTimeout(resolve, 200));
    }
    await page.keyboard.press('Escape'); await page.waitForSelector('[role=menu]', { hidden: true });
    await page.waitForFunction(() => document.querySelector('[data-group-preview]')?.children.length === 2);
    await page.click('[data-new-group-coordinator]'); await page.waitForSelector('[role=option]', { visible: true }); await page.click('[role=option]');
    check('new_group_compact_member_menu_and_lead', await page.$eval('[data-group-preview]', el => el.children.length === 2) && !await page.$('[data-group-member]'));
    await shot('new-group-desktop.png');
    for (const width of [390, 320]) { await page.setViewport({ width, height: 960 }); check(`new_group_form_fits_${width}`, await fits('[data-group-create-form]')); await shot(`new-group-${width}.png`); }
    if (groupTasksOnly) {
      const request = { id: 'task-public-1', kind: 'request', author: dispatchAgent, recipient_id: dispatchUnsupported.id, reply_to: null, sequence: 1, actor_run_id: 'lead-run', content: 'Read the assigned document and return only the verified count.', task: { id: 'task-public-1', key: 'read', title: 'Read the assigned source', expected_output: 'Verified count with a source citation', depends_on: [], state: 'completed', assignee: dispatchUnsupported } };
      const reply = { id: 'task-result-1', kind: 'response', author: dispatchUnsupported, recipient_id: dispatchAgent.id, reply_to: request.id, sequence: 2, actor_run_id: 'member-run-1', content: 'Verified count from the assigned source.', cited_content: 'Verified count from the assigned source [1].', citations: [citation] };
      const request2 = { ...request, id: 'task-public-2', sequence: 3, content: 'Check an independent detail without repeating the first answer.', task: { ...request.task, id: 'task-public-2', key: 'check', title: 'Check the contribution', expected_output: 'One supported correction or explicit remaining gap', depends_on: ['task-public-1'], state: 'failed' } };
      const event = (sequence, state, taskId = request.id, actorRunId = 'member-run-1') => ({ event_id: `task-event-${sequence}`, sequence, event_type: 'agent_activity', payload: { group: true, author: dispatchUnsupported, task_id: taskId, actor_run_id: actorRunId, state, ...(state === 'tool' ? { tool: 'read_source_chunks:v1' } : {}) } });
      request.recipient = dispatchUnsupported;
      const note = { ...reply, id: 'task-note-1', kind: 'message', content: 'Please review this contribution, @Trợ lý học tập.', cited_content: undefined, citations: [], sequence: 4 };
      messages.push({ ...messages[0], id: 'team-user', content: 'Compare the two assigned findings without guessing.' }, { ...messages[1], id: 'team-assistant', content: 'Consolidated public result.', message_metadata: { agent_run_id: 'team-root', group_revision: 1, group_coordinator: dispatchAgent, responding_agent: dispatchAgent, agent_status: 'completed', collaboration: [request, reply, request2, note], agent_trace: [event(1, 'claimed'), event(2, 'thinking'), event(3, 'tool'), event(4, 'completed'), event(5, 'thinking', request2.id, 'member-run-2'), event(6, 'failed', request2.id, 'member-run-2')] } });
    }
    await page.click('[data-group-create-submit]'); await page.waitForSelector('[data-chat-context=group]');
    await page.waitForSelector('[data-chat-context=group] [data-chat-group]'); await page.click('[data-chat-group]'); await page.waitForSelector('[data-group-view=profile]:not(:disabled)');
    check('group_files_have_no_duplicate_chat_header_button', !await page.$('[data-chat-files]'));
    check('group_configuration_has_no_permanent_reload', !await page.$('[data-chat-panel=group] .chat-panel-header .lucide-refresh-cw'));
    check('group_profile_has_three_compact_views_and_13px_title', await page.$eval('[data-chat-panel=group] .chat-panel-header', el => [...el.querySelectorAll('[data-group-view]')].map(item => item.dataset.groupView).join(',') === 'profile,memory,tasks' && getComputedStyle(el.querySelector('h3')).fontSize === '13px'));
    check('group_profile_combines_identity_members_configuration_overview', await page.$eval('[data-group-profile-form]', el => !!el.querySelector('[data-group-edit-name]') && !!el.querySelector('[data-group-members]') && !!el.querySelector('[data-group-coordinator]') && !!el.querySelector('[data-group-resources]') && !!el.querySelector('[data-group-whiteboard]') && el.querySelectorAll('[data-group-profile-member]').length === el.querySelectorAll('[data-group-assignment]').length));
    await page.focus('[data-group-view=profile]'); await page.keyboard.press('ArrowRight'); await page.keyboard.press('End'); await page.keyboard.press('Home');
    check('group_profile_keyboard_tabs_return_to_combined_profile', await page.$eval('[data-group-view=profile]', el => el === document.activeElement && el.getAttribute('aria-selected') === 'true'));
    check('group_profile_no_duplicate_agent_files_section', !await page.$('[data-agent-files]'));
    for (const view of ['profile', 'memory', 'tasks']) {
      await selectGroupView(page, view);
      await page.waitForFunction(() => document.querySelector('[data-chat-panel=group]')?.getBoundingClientRect().right <= innerWidth + 1);
      check(`group_profile_${view}_fits_mobile`, await fits('[data-chat-panel=group]'));
    }
    await selectGroupView(page, 'profile');
    check('group_files_trigger_is_below_bound_documents', await page.$eval('[data-group-resources] [data-agent-files-section]', el => el.previousElementSibling?.textContent.includes('Học liệu được gắn')));
    await page.locator('[data-group-resources] [data-agent-files-trigger]').click();
    await page.waitForSelector('[data-group-file-library] [data-managed-file]');
    await shot('group-files-320.png');
    check('group_files_are_server_filtered_to_current_room', libraryReads.at(-1).conversation_id === new URL(page.url()).searchParams.get('conversation_id') && await page.$$eval('[data-group-file-library] [data-managed-file]', rows => rows.every(row => row.dataset.managedFile.startsWith('group-'))));
    await page.click('[data-group-file-library] [data-file-open=group-file-docx]'); await page.waitForSelector('[data-file-preview-content]');
    check('group_file_preview_has_group_origin', await page.$eval('[data-file-origin]', el => el.textContent.includes('Compact team')));
    await shot('group-file-preview-320.png');
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-agent-files-popover]', { hidden: true });
    await type('[data-group-edit-name]', 'Team draft survives tabs');
    if (groupTasksOnly) {
      await selectGroupView(page, 'tasks'); await page.waitForSelector('[data-team-task="task-public-1"]');
      check('tasks_do_not_show_configuration_save_footer', !await page.$('[data-group-config-footer]'));
      check('tasks_show_actual_goal_and_two_distinct_assignments', await page.$eval('[data-team-goal]', el => el.textContent.includes('Compare the two assigned findings')) && (await page.$$('[data-team-task]')).length === 2);
      check('tasks_have_typed_assigner_and_assignee_mentions', await page.$eval('[data-team-task=task-public-1]', el => el.querySelectorAll('[data-agent-mention]').length === 4));
      check('tasks_display_reviewed_result_and_peer_failure_separately', !!await page.$('[data-team-task=task-public-1] [data-task-state=completed]') && !!await page.$('[data-team-task=task-public-2] [data-task-state=failed]') && !await page.$('[data-team-task=task-public-2] [data-task-result]'));
      await page.click('[data-team-task=task-public-1] [data-task-progress] summary');
      check('tasks_show_safe_tool_progress_without_private_arguments', await page.$eval('[data-task-progress]', el => el.querySelector('[title="read_source_chunks:v1"]') && !el.textContent.includes('PRIVATE FIXTURE')));
      check('completed_task_history_has_no_spinners_or_live_steps', !await page.$('[data-team-task=task-public-1] .animate-spin, [data-team-task=task-public-1] [data-task-step-live]'));
      check('tasks_show_title_expected_output_and_dependency', await page.$eval('[data-team-task=task-public-1]', el => el.querySelector('[data-task-title]').textContent === 'Read the assigned source' && el.querySelector('[data-task-expected]').textContent.includes('source citation')) && await page.$eval('[data-team-task=task-public-2] [data-task-dependencies]', el => el.textContent.includes('Read the assigned source')));
      check('chat_response_addresses_the_actual_request_author', await page.$eval('#agent-answer-task-result-1', el => !!el.querySelector('[data-agent-mention]')));
      check('task_result_uses_distinct_dom_anchor', !!await page.$('#task-answer-task-result-1') && (await page.$$('[id=agent-answer-task-result-1]')).length === 1);
      check('task_peer_messages_are_visible_as_discussion_not_an_extra_result', !!await page.$('[data-task-discussion]') && (await page.$$('[data-team-task=task-public-1] [data-task-result]')).length === 1);
      check('chat_assignment_is_natural_inline_address_without_protocol_label', await page.$eval('#agent-answer-task-public-1 [data-agent-addressed-content]', el => {
        const mention = el.querySelector('[data-agent-mention]'), markdown = el.querySelector('.chat-markdown'), paragraph = markdown?.querySelector('p');
        return mention && paragraph && mention.parentElement === el && getComputedStyle(markdown).display === 'inline' && getComputedStyle(paragraph).display === 'inline' && !/Giao việc|Assignment|Trao đổi|Discussion/.test(el.textContent);
      }));
      check('chat_peer_discussion_has_no_protocol_label', await page.$eval('#agent-answer-task-note-1', el => el.textContent.startsWith('@Trợ lý học tập Please review') && !el.textContent.includes('Trao đổi')));
      for (const width of [1440, 390, 320]) {
        await page.setViewport({ width, height: 960 }); await new Promise(resolve => setTimeout(resolve, 200));
        check(`tasks_fit_${width}`, await fits('[data-group-tasks]') && await fits('[data-chat-panel=group] .chat-panel-header'));
        await shot(`group-tasks-${width}.png`);
      }
    }
    await selectGroupView(page, 'memory');
    check('group_configuration_save_is_not_in_memory_tab', !await page.$('[data-group-config-footer], [data-group-save]'));
    await selectGroupView(page, 'profile');
    await page.locator('[data-group-resources] [data-agent-files-trigger]').click();
    check('group_files_popover_has_no_configuration_footer', !await page.$('[data-agent-files-popover] [data-group-save]') && Boolean(await page.$('[data-group-config-footer]')));
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-agent-files-popover]', { hidden: true });
    check('group_draft_survives_tab_changes', await page.$eval('[data-group-edit-name]', el => el.value === 'Team draft survives tabs'));
    await page.click('[data-group-save]'); await page.waitForFunction(() => !document.querySelector('[data-group-save]'));
    if (groupTasksOnly) {
      await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-chat-group]');
      if (!await page.$('[data-group-view=tasks]')) await page.click('[data-chat-group]');
      await selectGroupView(page, 'tasks'); await page.waitForSelector('[data-team-task=task-public-1]');
      check('tasks_survive_history_reload_without_private_run_endpoint', (await page.$$('[data-team-task]')).length === 2 && !!await page.$('[data-task-result]'));
      check('tasks_keep_configuration_draft_after_tab_changes', await page.$eval('[data-chat-panel=group] h3', el => el.textContent === 'Team draft survives tabs'));
    }
    check('group_save_preserves_budget_resources_contract', groupWrites.at(-1)?.name === 'Team draft survives tabs' && groupWrites.at(-1)?.max_rounds === 7 && !('max_input_tokens' in groupWrites.at(-1)));
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: 960 }); await selectGroupView(page, 'overview');
      check(`group_profile_header_fits_${width}`, await fits('[data-chat-panel=group] .chat-panel-header'));
      await shot(`group-profile-${width}.png`);
    }
    if (groupTasksOnly) {
      await page.click('[data-chat-panel=group] .chat-panel-header > button:last-child');
      await page.waitForSelector('[data-chat-panel=group]', { hidden: true });
      for (const width of [1440, 390, 320]) {
        await page.setViewport({ width, height: 960 });
        await page.$eval('#agent-answer-task-public-1', el => el.scrollIntoView({ block: 'center' }));
        check(`natural_team_chat_fits_${width}`, await fits('#agent-answer-task-public-1') && await fits('#agent-answer-task-result-1'));
        await shot(`natural-team-chat-${width}.png`);
      }
    }
    await page.goto(`${origin}/agents?view=groups`, { waitUntil: 'networkidle2' }); await page.waitForSelector('[data-group-directory] [data-group-card]');
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: 960 });
      check(`group_directory_rows_are_compact_${width}`, await page.$eval('[data-group-directory]', el => !el.querySelector('.agent-directory-card') && el.scrollWidth <= el.clientWidth + 1 && [...el.querySelectorAll('[data-group-card]')].every(row => row.getBoundingClientRect().height <= 90 && getComputedStyle(row.querySelector('h3')).fontSize === '13px' && [...row.querySelectorAll('.workspace-icon-button')].every(button => button.getBoundingClientRect().width === 28 && button.getBoundingClientRect().height === 28 && !!button.title))));
      await shot(`group-directory-${width}.png`);
      check(`group_directory_has_balanced_gutters_${width}`, await page.$eval('.agents-page-content > [data-group-directory]', el => { const r = el.getBoundingClientRect(), p = el.parentElement.getBoundingClientRect(); return r.width <= 1040 && r.left - p.left >= 11 && p.right - r.right >= 11 && Math.abs((r.left - p.left) - (p.right - r.right)) <= 18; }));
    }
    await page.click('[data-group-configure]'); await page.waitForSelector('[data-group-profile-form]');
    check('compact_group_configuration_opens_chat_with_combined_profile', new URL(page.url()).pathname === '/chat' && new URL(page.url()).searchParams.get('conversation_id') === directoryGroups[0].conversation_id && !!await page.$('[data-chat-panel=group] [data-group-members]') && !!await page.$('[data-group-edit-name]') && !await page.$('.agent-group-detail'));
    await page.goto(`${origin}/agents?view=groups`, { waitUntil: 'networkidle2' }); await page.waitForSelector('[data-group-chat]'); await page.click('[data-group-chat]'); await page.waitForSelector('[data-chat-context=group]');
    check('compact_group_chat_action_does_not_open_configuration', new URL(page.url()).pathname === '/chat' && !await page.$('[data-chat-panel=group]') && !new URL(page.url()).searchParams.has('agent_group'));
    check('no_chat_model_was_submitted', streamRequests.length === 0);
    return;
  }
  if (documentFilesOnly) {
    result.scope += ' Export controls in actual Chat with API doubles and renderer-produced native bytes; not live model acceptance.';
    await page.waitForSelector('[data-document-export]');
    for (const extension of documentFileFormats) {
      await page.click('[data-document-export]'); await page.waitForSelector(`[data-document-format="${extension}"]`);
      check(`export_menu_fits_${extension}`, await page.$eval('[role=menu]', el => { const r = el.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1; }));
      await page.click(`[data-document-format="${extension}"]`);
      for (let i = 0; i < 100 && !(await readdir(downloadFolder)).includes(`bao-cao.${extension}`); i++) await new Promise(resolve => setTimeout(resolve, 100));
      await page.waitForFunction(() => !document.querySelector('[data-document-export]').disabled);
      await new Promise(resolve => setTimeout(resolve, 250));
      const body = documentFileRequests.at(-1);
      check(`export_${extension}_uses_saved_server_scope_without_content`, body.format === extension && body.workspace_id === ws && body.conversation_id === convId && body.source_id === messages[1].id && body.source_kind === 'chat' && !('content' in body));
    }
    for (let i = 0; i < 100 && (await readdir(downloadFolder)).some(name => name.endsWith('.crdownload')); i++) await new Promise(resolve => setTimeout(resolve, 100));
    for (const extension of Object.keys(documentFileBytes)) check(`download_${extension}_matches_real_renderer_bytes`, Buffer.compare(await readFile(path.join(downloadFolder, `bao-cao.${extension}`)), documentFileBytes[extension]) === 0);
    await page.setViewport({ width: 320, height: 844 });
    await page.click('[data-document-export]'); await page.waitForSelector('[role=menu]');
    check('export_menu_fits_mobile_320', await page.$eval('[role=menu]', el => { const r = el.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1 && el.scrollWidth <= el.clientWidth + 1; }));
    await page.screenshot({ path: path.join(output, 'document-export-mobile.png') }); result.screenshots.push('document-export-mobile.png');
    await page.keyboard.press('Escape'); documentFileError = true;
    await new Promise(resolve => setTimeout(resolve, 250));
    await page.click('[data-document-export]'); await page.waitForSelector('[data-document-format="docx"]'); await page.click('[data-document-format="docx"]');
    await page.waitForFunction(() => [...document.querySelectorAll('[role=alert]')].some(el => el.textContent.includes('Không thể xuất')));
    check('revoked_source_shows_error_without_new_download', (await readdir(downloadFolder)).length === documentFileFormats.length);
    documentFileError = false; documentFileDelay = 800;
    for (const action of ['saved-link', 'export-menu']) {
      await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-document-export]');
      const response = page.waitForResponse(reply => reply.url().endsWith('/study/artifacts/file-docx/download'));
      const request = page.waitForRequest(request => request.url().endsWith('/study/artifacts/file-docx/download'));
      if (action === 'saved-link') await page.click('[data-agent-file="file-docx"]');
      else { await page.click('[data-document-export]'); await page.waitForSelector('[data-document-format="docx"]'); await page.click('[data-document-format="docx"]'); }
      await request;
      await page.evaluate(async () => {
        const url = performance.getEntriesByType('resource').map(entry => entry.name).find(name => new URL(name).pathname === '/src/lib/sessionScope.ts');
        const { advanceSession } = await import(url || '/src/lib/sessionScope.ts'); advanceSession();
      });
      await response; await new Promise(resolve => setTimeout(resolve, 300));
      check(`${action}_late_download_fenced_after_principal_generation_change`, (await readdir(downloadFolder)).length === documentFileFormats.length);
    }
    check('no_browser_errors_or_unhandled_requests', result.errors.length === 0 && result.unhandled.length === 0);
    return;
  }
  const sidebarRoute = async route => {
    await page.waitForFunction(current => document.querySelector('#workspace-main')?.dataset.route === current, {}, new URL(page.url()).pathname);
    if (['/settings', '/ai-config', '/users'].includes(route)) {
      await page.click('.workspace-desktop-navigation [role=combobox]');
      await page.waitForSelector('[data-workspace-settings]');
      await page.click('[data-workspace-settings]');
      if (route !== '/settings') await page.locator(`[data-settings-section="${route === '/ai-config' ? 'models' : 'workspaces'}"]`).click();
    } else {
      if (!await page.$(`.workspace-desktop-navigation a[href="${route}"]`)) await page.locator(route === '/knowledge' ? '[data-sidebar-resources]' : '[data-sidebar-home]').click();
      await page.waitForSelector(`.workspace-desktop-navigation a[href="${route}"]`);
      await page.locator(`.workspace-desktop-navigation a[href="${route}"]`).click();
    }
  };
  const setFixtureProfile = async user => page.evaluate(async user => {
    const suffix = '/src/lib/authStore.ts';
    const url = performance.getEntriesByType('resource').filter(entry => new URL(entry.name).pathname === suffix).at(-1)?.name || suffix;
    const { useAuthStore } = await import(url);
    useAuthStore.setState({ user });
  }, user);
  const originalProfile = await page.evaluate(() => JSON.parse(localStorage.getItem('ocr-ink-auth')).user);
  if (agentProfileOnly) {
    result.scope += ' Focused private Agent launcher/profile/compact grants/Stop with explicit API and native stream doubles; no live provider or real workspace mutation.';
    messages[0].content = 'Cho tôi ví dụ Python.';
    messages[1].message_metadata = { responding_agent: { id: dispatchAgent.id, name: dispatchAgent.name, revision: 3 }, context_usage: { version: 'scoped-context:v1', surface: 'agent', memory_scope: 'agent', memory_items: [{ id: agentMemoryRows[0].id, revision: 1 }], items: [] } };
    await page.goto(`${origin}/agents/${dispatchAgent.id}?workspace_id=${ws}`, { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-agent-detail-new]', { visible: true });
    check('new_agent_has_central_start_without_chat_header_button', await page.$eval('[data-agent-detail]', el => !el.querySelector('header [data-agent-detail-new], [data-agent-detail-tab]') && el.querySelector('[data-agent-detail-new]').textContent.includes('Bắt đầu')));
    const launcherWidth = await page.$eval('[data-agent-detail-main]', el => el.getBoundingClientRect().width);
    agentDefinitionDelayMs = 500; agentCatalogDelayMs = 1500;
    await page.click('[data-agent-profile-open]'); await page.waitForSelector('[data-agent-config-loading]', { visible: true });
    check('focused_configuration_loading_has_no_choose_agent_flash', await page.$eval('[data-agent-profile-panel]', el => !el.textContent.includes('Chọn một Agent') && !el.querySelector('[data-agent-template]')));
    await new Promise(resolve => setTimeout(resolve, 650));
    check('configuration_waits_for_catalog_instead_of_blank_selects', Boolean(await page.$('[data-agent-config-loading]')) && !await page.$('[data-agent-form]'));
    await page.waitForSelector('[data-agent-name]', { visible: true }); agentDefinitionDelayMs = 0; agentCatalogDelayMs = 0;
    await new Promise(resolve => setTimeout(resolve, 250));
    check('launcher_dock_pushes_entire_header_and_body', await page.$eval('[data-agent-detail]', (el, before) => { const main = el.querySelector('[data-agent-detail-main]').getBoundingClientRect(), header = el.querySelector('.agent-detail-header').getBoundingClientRect(), panel = el.querySelector('[data-chat-details]').getBoundingClientRect(); return main.width < before - 300 && Math.abs(header.right - panel.left) < 2 && Math.abs(header.top - panel.top) < 2; }, launcherWidth));
    check('existing_configuration_is_one_continuous_form_without_subtitle_or_inner_tabs', await page.$eval('[data-agent-profile-panel]', el => !el.querySelector('.agent-profile-heading p, [data-agent-setup-step]') && [...el.querySelectorAll('.agent-setup-pane')].length === 4 && [...el.querySelectorAll('.agent-setup-pane')].every(pane => !pane.hidden)));
    await page.screenshot({ path: path.join(output, 'agent-launcher-config-1440.png') }); result.screenshots.push('agent-launcher-config-1440.png');
    await page.click('[data-agent-profile-panel] button[aria-label="Đóng"]'); await page.waitForSelector('[data-agent-profile-panel]', { hidden: true });
    await page.click('[data-agent-detail-new]');
    await page.waitForSelector('[data-selected-agent]');
    await page.waitForSelector('[data-chat-header-right] [data-agent-profile-open]');
    check('central_start_opens_agent_conversation_once', extraConversations.length === 1 && !new URL(page.url()).searchParams.has('agent_id'));
    const roomId = extraConversations[0].id;
    check('agent_header_has_one_profile_and_shared_workspace_tools', await page.$eval('[data-chat-header-right]', el => el.querySelectorAll('[data-agent-profile-open]').length === 1 && !el.querySelector('[data-agent-configure], [data-agent-history-open], [data-chat-memory]') && el.querySelectorAll('button').length === 4));
    await page.click('[data-agent-profile-open]'); await page.waitForSelector('[data-agent-profile-panel]');
    await page.click('[data-agent-profile-tab=configure]'); await page.waitForSelector('[data-agent-name]', { visible: true });
    await page.locator('[data-agent-description]').fill('DRAFT SURVIVES PROFILE TABS');
    await page.click('[data-agent-profile-tab=memory]'); await page.waitForSelector('[data-memory-entry]');
    check('profile_memory_recalls_only_this_agent_scope', await page.$eval('[data-agent-memory=agent]', el => el.textContent.includes('PRIVATE ALPHA') && !el.textContent.includes('PRIVATE BETA') && !el.textContent.includes('GROUP:')));
    await page.waitForSelector('[data-agent-recalled-memory]');
    check('conversation_recall_uses_current_question_and_scoped_private_preview', agentRecallRequests.at(-1)?.query === messages[0].content && agentRecallRequests.at(-1)?.target === dispatchAgent.id && await page.$eval('[data-agent-memory-recall]', el => el.textContent.includes('PRIVATE ALPHA') && !el.textContent.includes('PRIVATE BETA') && Boolean(el.querySelector('[data-context-usage]'))));
    await page.click('[data-agent-memory-auto]'); const recallReads = agentRecallRequests.length;
    await new Promise(resolve => setTimeout(resolve, 250));
    check('recall_toggle_hides_preview_without_changing_grants_or_making_calls', !await page.$('[data-agent-recalled-memory]') && agentRecallRequests.length === recallReads && dispatchAgent.config.tool_ids.length === 0);
    await page.click('[data-agent-memory-auto]'); await page.waitForSelector('[data-agent-recalled-memory]');
    check('memory_has_one_reload_for_list_and_recall', (await page.$$('[data-agent-memory] [data-memory-reload]')).length === 1 && !await page.$('[data-agent-memory-recall] .lucide-refresh-cw'));
    agentRecallStatus = 403;
    await page.click('[data-memory-reload]');
    await page.waitForSelector('[data-agent-memory-recall] [role=alert]');
    check('recall_error_does_not_leave_private_preview_visible', !await page.$('[data-agent-recalled-memory]'));
    agentRecallStatus = 200; agentRecallEmpty = true;
    await page.click('[aria-label="Thử lại gợi nhớ"]');
    await page.waitForFunction(() => document.querySelector('[data-agent-memory-recall]')?.textContent.includes('Chưa có ghi nhớ liên quan.'));
    check('empty_recall_has_no_fabricated_memory_or_score', !await page.$('[data-agent-recalled-memory]') && !await page.$('[data-agent-memory-recall] [role=alert]'));
    agentRecallEmpty = false; await page.click('[data-memory-reload]'); await page.waitForSelector('[data-agent-recalled-memory]');
    await page.click('[data-memory-add]'); await page.locator('[data-memory-content]').fill('UNSAVED MEMORY DRAFT');
    await page.click('[data-agent-profile-tab=history]'); await page.waitForSelector('[data-agent-history]');
    await page.waitForSelector('[data-agent-history-room]');
    check('agent_history_is_in_the_same_right_panel', await page.$eval('.agent-profile-content > [data-agent-history]', el => Boolean(el.closest('[data-agent-profile-panel]')) && el.querySelectorAll('[data-agent-history-room]').length === 1));
    await page.click('[data-agent-profile-tab=memory]');
    check('memory_form_survives_profile_tab_switch', await page.$eval('[data-memory-content]', el => el.value === 'UNSAVED MEMORY DRAFT'));
    await page.click('[data-agent-profile-tab=configure]');
    check('configuration_draft_survives_profile_tab_switch', await page.$eval('[data-agent-description]', el => el.value === 'DRAFT SURVIVES PROFILE TABS'));
    await page.click('[data-agent-profile-panel] button[aria-label="Đóng"]'); await page.waitForSelector('[role=alertdialog]', { visible: true });
    await page.locator('[role=alertdialog] button').filter(button => button.textContent === 'Ở lại').click(); await page.waitForSelector('[role=alertdialog]', { hidden: true });
    check('cancel_closing_keeps_unsaved_configuration', await page.$eval('[data-agent-description]', el => el.value === 'DRAFT SURVIVES PROFILE TABS'));
    check('tools_not_rendered_as_a_long_checkbox_list', await page.$eval('[data-agent-form]', el => el.querySelectorAll('input[type=checkbox]').length === 1));
    await page.locator('[aria-label="Công cụ được cấp"]').click(); await page.waitForSelector('[data-agent-choice="memory_read:v1"]');
    await page.locator('[data-agent-choice="memory_read:v1"]').click(); await page.locator('[data-agent-choice="memory_search:v1"]').click(); await page.keyboard.press('Escape'); await page.waitForSelector('[role=menu]', { hidden: true });
    check('tool_multi_select_retains_two_choices', await page.$eval('[aria-label="Công cụ được cấp"]', el => el.textContent.includes('+1')));
    await page.locator('[aria-label="Kỹ năng"]').click(); await page.waitForSelector('[data-agent-choice=review]', { visible: true }); await page.locator('[data-agent-choice=review]').click(); await page.keyboard.press('Escape'); await page.waitForSelector('[role=menu]', { hidden: true });
    await page.locator('[aria-label="Học liệu được gắn"]').click(); await page.waitForSelector(`[data-agent-choice="${docId}"]`, { visible: true }); await page.locator(`[data-agent-choice="${docId}"]`).click(); await page.keyboard.press('Escape'); await page.waitForSelector('[role=menu]', { hidden: true });
    await page.locator('[data-agent-save]').click(); await page.waitForFunction(() => document.querySelector('[data-agent-save]')?.disabled);
    check('compact_controls_save_existing_grant_skill_and_source_contract', dispatchAgent.current_revision === 4 && dispatchAgent.config.tool_ids.length === 2 && dispatchAgent.config.skill_ids.includes('review') && dispatchAgent.config.document_ids.includes(docId));
    await page.click('[data-agent-profile-tab=memory]');
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: width === 1440 ? 960 : 844 });
      await new Promise(resolve => setTimeout(resolve, 350));
      check(`one_right_profile_fits_${width}`, await page.$eval('[data-agent-profile-panel]', el => { const r = el.getBoundingClientRect(); return r.width > 250 && r.left >= 0 && r.right <= innerWidth + 1 && el.scrollWidth <= el.clientWidth + 1 && document.querySelectorAll('[data-chat-details]').length === 1; }));
      const file = `agent-profile-memory-${width}.png`; await page.screenshot({ path: path.join(output, file) }); result.screenshots.push(file);
      await page.click('[data-agent-profile-tab=configure]');
      await page.$eval('.agent-profile-content', el => { el.scrollTop = 0; });
      check(`continuous_config_fits_${width}`, await page.$eval('[data-agent-form]', el => el.scrollWidth <= el.clientWidth + 1 && !el.querySelector('[data-agent-setup-step]') && [...el.querySelectorAll('.agent-setup-pane')].every(pane => !pane.hidden)));
      const configFile = `agent-profile-config-${width}.png`; await page.screenshot({ path: path.join(output, configFile) }); result.screenshots.push(configFile);
      await page.click('[data-agent-profile-tab=memory]');
    }
    await page.setViewport({ width: 1440, height: 960 });
    await page.click('[data-chat-search]'); await page.waitForSelector('[data-chat-panel=search]');
    check('workspace_tool_replaces_agent_profile_instead_of_stacking', !await page.$('[data-agent-profile-panel]') && (await page.$$('[data-chat-details]')).length === 1);
    await page.goto(`${origin}/agents/${dispatchAgent.id}?workspace_id=${ws}`, { waitUntil: 'networkidle2' }); await page.waitForSelector('[data-selected-agent]');
    check('existing_agent_opens_latest_chat_without_creating_another_room', new URL(page.url()).pathname === '/chat' && new URL(page.url()).searchParams.get('conversation_id') === roomId && extraConversations.length === 1);
    await page.goto(`${origin}/agents/${dispatchAgent.id}?workspace_id=${ws}&tab=memory`, { waitUntil: 'networkidle2' }); await page.waitForSelector('[data-agent-memory=agent] [data-memory-entry]');
    check('legacy_agent_memory_link_opens_right_panel_on_existing_chat', new URL(page.url()).pathname === '/chat' && Boolean(await page.$('[data-agent-profile-panel]')));
    await page.click('[data-agent-profile-panel] button[aria-label="Đóng"]'); await page.waitForSelector('[data-agent-profile-panel]', { hidden: true });
    await page.evaluate(({ roomId, stamp }) => {
      const nativeFetch = window.fetch;
      const runId = 'a9500000-0000-4000-8000-000000000001';
      const base = { schema_version: 'agent-event:v1', run_id: runId, occurred_at: stamp };
      const probe = window.__profileStopProbe = { calls: 0, aborted: false, root: false, terminal: false, status: 200, stops: 0, order: [], restore: () => { window.fetch = nativeFetch; } };
      window.fetch = async (input, options = {}) => {
        const url = new URL(input instanceof Request ? input.url : String(input), location.href);
        if (url.pathname === '/api/v1/agent-runs') return new Response(JSON.stringify(probe.root ? [{ id: runId, conversation_id: roomId, request_message_id: null, response_message_id: probe.terminal ? 'saved-answer' : null, status: probe.terminal ? 'completed' : 'running', created_at: stamp, updated_at: stamp }] : []), { headers: { 'Content-Type': 'application/json' } });
        if (url.pathname === `/api/v1/agent-runs/${runId}/stop`) {
          probe.stops++; probe.order.push('stop-request');
          if (probe.status !== 200) return new Response(JSON.stringify({ detail: 'Explicit Stop failure fixture' }), { status: probe.status, headers: { 'Content-Type': 'application/json' } });
          return new Promise(resolve => { probe.ack = () => { probe.order.push('stop-ack'); resolve(new Response(JSON.stringify({ ...base, event_id: 'stop-ack', sequence: 2, event_type: 'failed', payload: { status: 'cancelled' } }), { headers: { 'Content-Type': 'application/json' } })); }; });
        }
        if (url.pathname === '/api/v1/chat/stream' && options.method === 'POST') {
          probe.calls++; probe.aborted = false; probe.order = []; probe.root = false; probe.terminal = false;
          return new Response(new ReadableStream({ start(controller) {
            probe.emitRoot = () => { probe.root = true; controller.enqueue(new TextEncoder().encode(`event: run_started\ndata: ${JSON.stringify({ ...base, event_id: `root-${probe.calls}`, sequence: 1, event_type: 'run_started', payload: { workflow_version: 'independent-agents:v3' } })}\n\n`)); };
            options.signal.addEventListener('abort', () => { probe.order.push('abort'); probe.aborted = true; controller.error(new DOMException('Explicit Stop fixture', 'AbortError')); }, { once: true });
          } }), { headers: { 'Content-Type': 'text/event-stream' } });
        }
        return nativeFetch(input, options);
      };
    }, { roomId, stamp });
    const send = async text => { await page.locator('[data-chat-input]').fill(text); await page.click('[data-chat-send]'); await page.waitForFunction(() => document.querySelector('[data-chat-send]')?.getAttribute('aria-label') === 'Dừng tạo'); };
    await send('Stop before the independent root exists');
    await page.click('[data-chat-send]'); await page.waitForFunction(() => window.__profileStopProbe.aborted && document.querySelector('[data-chat-send]')?.getAttribute('aria-label') === 'Gửi tin nhắn');
    check('pre_admission_stop_aborts_local_request_without_false_error_or_server_stop', await page.evaluate(() => window.__profileStopProbe.stops === 0 && ![...document.querySelectorAll('[role=alert]')].some(el => el.textContent.includes('Chưa xác nhận'))));
    await send('Stop after confirmed independent root'); await page.evaluate(() => window.__profileStopProbe.emitRoot());
    await page.waitForFunction(() => document.querySelector('[data-chat-send]')?.getAttribute('aria-label') === 'Dừng tạo');
    await page.click('[data-chat-send]'); await page.waitForFunction(() => window.__profileStopProbe.stops === 1 && window.__profileStopProbe.ack);
    check('confirmed_stop_waits_for_server_ack', await page.evaluate(() => !window.__profileStopProbe.aborted));
    await page.evaluate(() => window.__profileStopProbe.ack()); await page.waitForFunction(() => window.__profileStopProbe.aborted);
    check('confirmed_stop_ack_precedes_transport_abort', await page.evaluate(() => window.__profileStopProbe.order.join(',') === 'stop-request,stop-ack,abort'));
    await page.evaluate(() => { window.__profileStopProbe.root = false; });
    await send('Stop server failure preserves retry'); await page.evaluate(() => { window.__profileStopProbe.status = 503; window.__profileStopProbe.emitRoot(); });
    await page.click('[data-chat-send]'); await page.waitForFunction(() => [...document.querySelectorAll('[role=alert]')].some(el => el.textContent.includes('Chưa xác nhận được lệnh dừng')));
    check('server_stop_outage_retains_stream_and_retry', await page.evaluate(() => !window.__profileStopProbe.aborted && document.querySelector('[data-chat-send]')?.getAttribute('aria-label') === 'Dừng tạo'));
    await page.evaluate(() => { window.__profileStopProbe.status = 409; window.__profileStopProbe.terminal = true; });
    await page.click('[data-chat-send]'); await page.waitForFunction(() => window.__profileStopProbe.aborted);
    check('completion_racing_stop_is_reconciled_without_false_error', await page.evaluate(() => ![...document.querySelectorAll('[role=alert]')].some(el => el.textContent.includes('Chưa xác nhận'))));
    await page.evaluate(() => window.__profileStopProbe.restore());
    await page.click('[data-agent-profile-open]'); await page.waitForSelector('[data-agent-profile-panel]');
    await page.click('[data-agent-profile-tab=configure]'); await page.waitForSelector('[data-agent-name]', { visible: true });
    await page.locator('[data-agent-enabled]').click(); await page.locator('[data-agent-save]').click();
    await page.waitForSelector('[data-agent-detail-new]', { visible: true });
    check('disabled_agent_returns_to_its_profile_instead_of_ordinary_chat', new URL(page.url()).pathname.includes(dispatchAgent.id) && dispatchAgent.status === 'disabled' && await page.$eval('[data-agent-detail-new]', el => el.disabled));
    await page.locator('[data-agent-enabled]').click(); await page.locator('[data-agent-save]').click();
    await page.waitForSelector('[data-selected-agent]');
    check('reenabling_agent_returns_to_existing_conversation', dispatchAgent.status === 'enabled' && extraConversations.length === 1 && new URL(page.url()).searchParams.get('conversation_id') === roomId);
    check('profile_and_stop_have_no_unhandled_browser_errors', result.errors.length === 0 && result.unhandled.length === 0, { errors: result.errors, unhandled: result.unhandled });
    return;
  }
  if (agentLifecycleOnly) {
    await page.waitForSelector('[data-agent-run-control]');
    check('f5_discovers_running_agent_without_new_model_call', streamRequests.length === 0);
    await page.reload({ waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-agent-run-control] button[aria-label="Dừng Agent"]');
    check('running_control_survives_reload', await page.$eval('[data-agent-run-control]', element => element.textContent.includes('đang xử lý')));
    await page.click('[data-agent-run-control] [data-agent-trace] button[aria-expanded]');
    await page.waitForFunction(() => document.querySelectorAll('[data-agent-run-control] [data-agent-trace-sequence]').length === 205);
    check('trace_drains_multiple_cursor_pages', lifecycleCursors.includes(100) && lifecycleCursors.includes(200), lifecycleCursors);
    await page.click('[data-agent-run-control] [data-agent-trace] button[aria-expanded]');
    const tailPage = page.waitForResponse(response => response.url().includes('after_sequence=205'));
    await page.click('[data-agent-run-control] [data-agent-trace] button[aria-expanded]');
    await tailPage;
    await page.waitForFunction(() => document.querySelectorAll('[data-agent-run-control] [data-agent-trace-sequence]').length === 205);
    check('reopening_trace_deduplicates_and_keeps_cursor', lifecycleCursors.includes(205));
    await page.setViewport({ width: 320, height: 812 });
    check('lifecycle_control_fits_mobile320', await page.$eval('[data-agent-run-control]', element => { const rect = element.getBoundingClientRect(); return rect.left >= 0 && rect.right <= innerWidth && document.documentElement.scrollWidth <= innerWidth; }));
    await page.screenshot({ path: path.join(output, 'lifecycle-mobile320.png') }); result.screenshots.push('lifecycle-mobile320.png');
    await page.click('[data-agent-run-control] button[aria-label="Dừng Agent"]');
    await page.waitForFunction(() => [...document.querySelectorAll('[role=alert]')].some(element => element.textContent.includes('Chưa xác nhận')));
    check('stop_outage_preserves_running_state_and_retry', lifecycleRun.status === 'running' && lifecycleStops.length === 1);
    lifecycleStopStatus = 200;
    await page.click('[data-agent-run-control] button[aria-label="Dừng Agent"]');
    await page.waitForFunction(() => document.querySelector('[data-agent-run-control]')?.textContent.includes('Đã dừng Agent'));
    check('stop_ui_changes_only_after_server_ack', lifecycleStops.join(',') === '503,200' && lifecycleRun.status === 'cancelled');
    await page.reload({ waitUntil: 'networkidle2' });
    await page.waitForFunction(() => document.querySelector('[data-agent-run-control]')?.textContent.includes('Đã dừng Agent'));
    check('cancelled_state_survives_f5_without_reexecution', streamRequests.length === 0 && !await page.$('[data-agent-run-control] button[aria-label="Dừng Agent"]'));
    const terminalEvent = lifecycleEvents.pop();
    lifecycleEvents.push(...Array.from({ length: 1000 }, (_, index) => ({ ...lifecycleEvents[0],
      event_id: `lifecycle-${index + 206}`, sequence: index + 206, event_type: 'step_started',
    })), { ...terminalEvent, sequence: 1206 });
    lifecycleRun.event_sequence = 1206;
    lifecycleCursors.length = 0;
    await page.reload({ waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-agent-run-control]');
    await page.click('[data-agent-run-control] [data-agent-trace] button[aria-expanded]');
    await page.waitForFunction(() => document.querySelectorAll('[data-agent-run-control] [data-agent-trace-sequence]').length === 1206);
    check('terminal_trace_continues_beyond_bounded_pass', lifecycleCursors.includes(1000) && lifecycleCursors.includes(1200)
      && Boolean(await page.$('[data-agent-run-control] [data-agent-trace-sequence="1206"]')), lifecycleCursors);
    check('large_terminal_trace_does_not_resubmit_model_request', streamRequests.length === 0);
    lifecycleReadStatus = 403;
    await page.reload({ waitUntil: 'networkidle2' });
    check('revoked_run_access_hides_cached_controls', !await page.$('[data-agent-run-control]'));
    await page.setViewport({ width: 1440, height: 960 });
    await page.click('[data-chat-agents]');
    await page.waitForSelector(`[data-agent-option="${dispatchAgent.id}"]`);
    await page.click(`[data-agent-option="${dispatchAgent.id}"]`);
    await page.waitForSelector('[data-selected-agent]');
    // Exercise the interval before independent run_started, with a real picker
    // and an open native stream; neither Stop may reach an actual backend/model.
    await page.evaluate(async ({ conversationId, occurredAt }) => {
      const suffix = '/src/lib/queryClient.ts';
      const moduleUrl = performance.getEntriesByType('resource').filter(entry => new URL(entry.name).pathname === suffix).at(-1)?.name || suffix;
      const { queryClient, QUERY_KEYS } = await import(moduleUrl);
      const originalFetch = window.fetch;
      const runId = 'a9500000-0000-4000-8000-000000000001';
      const envelope = { run_id: runId, schema_version: 'agent-event:v1', occurred_at: occurredAt };
      const probe = window.__earlyAgentStopProbe = { aborted: false, calls: 0, listReads: 0, stopRequests: [], order: [],
        observed: () => queryClient.getQueryData(QUERY_KEYS.messages(conversationId))?.some(message => message.messageMetadata?.agent_trace?.some(event => event.run_id === runId)),
        pending: () => queryClient.getQueryData(QUERY_KEYS.messages(conversationId))?.some(message => message.role === 'assistant' && message.status === 'pending' && message.isLocalStreaming),
        restore: () => { window.fetch = originalFetch; },
      };
      window.fetch = async (input, options = {}) => {
        const url = new URL(input instanceof Request ? input.url : String(input), location.href);
        if (url.pathname === '/api/v1/agent-runs' && (!options.method || options.method === 'GET')) {
          probe.listReads++;
          return new Response('[]', { headers: { 'Content-Type': 'application/json' } });
        }
        if (/\/api\/v1\/agent-runs\/[^/]+\/stop$/.test(url.pathname)) {
          probe.stopRequests.push(url.pathname);
          probe.order.push('stop-request');
          return new Promise(resolve => {
            probe.acknowledge = () => {
              probe.order.push('stop-ack');
              resolve(new Response(JSON.stringify({ ...envelope, event_id: 'early-agent-stop-ack', sequence: 2,
                event_type: 'failed', payload: { status: 'cancelled', error_code: 'CLIENT_CANCELLED' } }),
              { headers: { 'Content-Type': 'application/json' } }));
            };
          });
        }
        if (url.pathname === '/api/v1/chat/stream' && options.method === 'POST') {
          probe.calls++;
          probe.agentId = JSON.parse(options.body).agent_id;
          const stream = new ReadableStream({ start(controller) {
            probe.emitRoot = () => controller.enqueue(new TextEncoder().encode(`event: run_started\ndata: ${JSON.stringify({
              ...envelope, event_id: 'early-agent-root', sequence: 1, event_type: 'run_started',
              payload: { workflow_version: 'independent-agents:v3' },
            })}\n\n`));
            options.signal.addEventListener('abort', () => {
              probe.order.push('abort');
              probe.aborted = true;
              controller.error(new DOMException('Explicit fixture Agent Stop', 'AbortError'));
            }, { once: true });
          } });
          return new Response(stream, { headers: { 'Content-Type': 'text/event-stream' } });
        }
        return originalFetch(input, options);
      };
    }, { conversationId: convId, occurredAt: stamp });
    await page.locator('[data-chat-input]').fill('Selected Agent Stop before root confirmation');
    await page.click('[data-chat-send]');
    await page.waitForFunction(() => window.__earlyAgentStopProbe.calls === 1 && document.querySelector('[data-chat-send]')?.getAttribute('aria-label') === 'Dừng tạo');
    await page.click('[data-chat-send][aria-label="Dừng tạo"]');
    await page.waitForFunction(() => [...document.querySelectorAll('[role=alert]')].some(element => element.textContent.includes('Chưa xác nhận được lượt Agent')));
    const earlyStop = await page.evaluate(() => {
      const probe = window.__earlyAgentStopProbe;
      return { aborted: probe.aborted, listReads: probe.listReads, stopRequests: probe.stopRequests.length,
        pending: probe.pending(), agentId: probe.agentId, stopAvailable: document.querySelector('[data-chat-send]')?.getAttribute('aria-label') === 'Dừng tạo' };
    });
    check('selected_agent_early_stop_checks_empty_roots_once', earlyStop.listReads === 1 && earlyStop.agentId === dispatchAgent.id, earlyStop);
    check('unconfirmed_agent_stop_preserves_stream_and_retry', !earlyStop.aborted && !earlyStop.stopRequests && earlyStop.pending && earlyStop.stopAvailable, earlyStop);
    await page.evaluate(() => window.__earlyAgentStopProbe.emitRoot());
    await page.waitForFunction(() => window.__earlyAgentStopProbe.observed());
    await page.click('[data-chat-send][aria-label="Dừng tạo"]');
    await page.waitForFunction(() => window.__earlyAgentStopProbe.stopRequests.length === 1 && typeof window.__earlyAgentStopProbe.acknowledge === 'function');
    check('confirmed_agent_stop_waits_for_ack_before_abort', await page.evaluate(() => !window.__earlyAgentStopProbe.aborted && window.__earlyAgentStopProbe.pending()));
    await page.evaluate(() => window.__earlyAgentStopProbe.acknowledge());
    await page.waitForFunction(() => window.__earlyAgentStopProbe.aborted && document.querySelector('[data-chat-send]')?.getAttribute('aria-label') === 'Gửi tin nhắn');
    const acknowledgedStop = await page.evaluate(() => {
      const probe = window.__earlyAgentStopProbe;
      probe.restore();
      return { order: probe.order, stopRequests: probe.stopRequests, calls: probe.calls };
    });
    check('independent_root_ack_precedes_transport_abort', acknowledgedStop.order.join(',') === 'stop-request,stop-ack,abort'
      && acknowledgedStop.stopRequests[0].endsWith('/a9500000-0000-4000-8000-000000000001/stop') && acknowledgedStop.calls === 1, acknowledgedStop);
    await page.locator('[aria-label="Bỏ chọn tác tử"]').click();
    await page.waitForFunction(() => !document.querySelector('[data-selected-agent]') && !document.querySelector('[data-chat-model-toggle]')?.disabled);
    // Keep a fixed-research SSE open until the real composer Stop aborts it.
    // This fetch/ReadableStream double must never reach a model or independent Stop.
    await page.evaluate(async ({ conversationId, occurredAt, staleRoot }) => {
      const suffix = '/src/lib/queryClient.ts';
      const moduleUrl = performance.getEntriesByType('resource').filter(entry => new URL(entry.name).pathname === suffix).at(-1)?.name || suffix;
      const { queryClient, QUERY_KEYS } = await import(moduleUrl);
      const originalFetch = window.fetch;
      const runId = 'a9400000-0000-4000-8000-000000000001';
      const probe = window.__ordinaryStopProbe = { aborted: false, calls: 0, stopRequests: [],
        observed: () => queryClient.getQueryData(QUERY_KEYS.messages(conversationId))?.some(message => message.messageMetadata?.agent_trace?.some(event => event.run_id === runId))
          && queryClient.getQueriesData({ queryKey: ['agent-run-control'] }).some(([, rows]) => rows?.some(row => row.id === staleRoot.id && row.status === 'running')),
        restore: () => { window.fetch = originalFetch; },
      };
      window.fetch = async (input, options = {}) => {
        const url = new URL(input instanceof Request ? input.url : String(input), location.href);
        if (url.pathname === '/api/v1/agent-runs' && (!options.method || options.method === 'GET')) {
          return new Response(JSON.stringify([staleRoot]), { headers: { 'Content-Type': 'application/json' } });
        }
        if (/\/api\/v1\/agent-runs\/[^/]+\/stop$/.test(url.pathname)) {
          probe.stopRequests.push(url.pathname);
          return new Response(JSON.stringify({ detail: 'Fixed research is not an independent root' }), { status: 409, headers: { 'Content-Type': 'application/json' } });
        }
        if (url.pathname === '/api/v1/chat/stream' && options.method === 'POST') {
          probe.calls++;
          const event = { event_id: 'ordinary-stop-fixture', run_id: runId, schema_version: 'agent-event:v1',
            sequence: 1, occurred_at: occurredAt, event_type: 'run_started', payload: { workflow_version: 'supervisor-dag-p3:v14' } };
          const stream = new ReadableStream({ start(controller) {
            controller.enqueue(new TextEncoder().encode(`event: run_started\ndata: ${JSON.stringify(event)}\n\n`));
            options.signal.addEventListener('abort', () => {
              probe.aborted = true;
              controller.error(new DOMException('Explicit fixture transport Stop', 'AbortError'));
            }, { once: true });
          } });
          return new Response(stream, { headers: { 'Content-Type': 'text/event-stream' } });
        }
        return originalFetch(input, options);
      };
    }, { conversationId: convId, occurredAt: stamp, staleRoot: { ...lifecycleRun, status: 'running' } });
    await page.locator('[data-chat-input]').fill('Fixed research local Stop regression');
    await page.click('[data-chat-send]');
    await page.waitForFunction(() => window.__ordinaryStopProbe.observed());
    await page.click('[data-chat-send][aria-label="Dừng tạo"]');
    await page.waitForFunction(() => window.__ordinaryStopProbe.aborted && document.querySelector('[data-chat-send]')?.getAttribute('aria-label') === 'Gửi tin nhắn');
    const ordinaryStop = await page.evaluate(() => {
      const probe = window.__ordinaryStopProbe;
      probe.restore();
      return { aborted: probe.aborted, calls: probe.calls, stopRequests: probe.stopRequests };
    });
    check('fixed_research_stop_keeps_local_transport_behavior', ordinaryStop.aborted && ordinaryStop.calls === 1, ordinaryStop);
    check('fixed_research_run_started_never_calls_independent_stop', ordinaryStop.stopRequests.length === 0 && lifecycleStops.join(',') === '503,200', ordinaryStop);
    check('no_uncaught_browser_errors', result.errors.length === 0, result.errors);
    check('no_fixture_requests_escaped_or_were_unhandled', result.unhandled.length === 0, result.unhandled);
    return;
  }
  if (authRefreshOnly) {
    result.scope += ' Same-origin session reload/rotation, expiry, temporary failures and cross-tab serialization; auth endpoints are explicit doubles, not real Google consent.';
    check('expired_access_refreshes_instead_of_forcing_login', authRefreshCalls === 1 && new URL(page.url()).pathname === '/chat');
    const consistent = async target => target.evaluate(() => { const saved = JSON.parse(localStorage.getItem('ocr-ink-auth') || '{}'); return Boolean(saved.accessToken && saved.accessToken === localStorage.getItem('accessToken') && saved.refreshToken === localStorage.getItem('refreshToken')); });
    check('rotated_tokens_persist_consistently_for_reload', await consistent(page));
    for (let round = 1; round <= 3; round++) { await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-chat-main]'); check(`reload_${round}_keeps_session`, new URL(page.url()).pathname === '/chat' && await consistent(page)); }
    authScenario = 'me-offline'; await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-auth-restore-error]');
    check('temporary_bootstrap_failure_retains_credentials_and_private_gate', await consistent(page) && !await page.$('[data-chat-main]') && new URL(page.url()).pathname === '/chat');
    authScenario = 'normal'; await page.click('[data-auth-restore-error] button'); await page.waitForSelector('[data-chat-main]');
    check('bootstrap_retry_restores_without_login', new URL(page.url()).pathname === '/chat');
    authScenario = 'refresh-offline'; authAccess = authJwt(++authTokenVersion);
    await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-auth-restore-error]');
    check('temporary_refresh_failure_does_not_clear_session', await consistent(page) && new URL(page.url()).pathname === '/chat');
    authScenario = 'normal'; await page.click('[data-auth-restore-error] button'); await page.waitForSelector('[data-chat-main]');
    check('refresh_retries_after_outage', await consistent(page));
    const second = await context.newPage(); await second.setRequestInterception(true); second.on('request', interceptRequest);
    second.on('pageerror', error => result.errors.push(error.message));
    await second.goto(origin + '/chat', { waitUntil: 'networkidle2' }); await second.waitForSelector('[data-chat-main]');
    const beforeRotation = authRefreshCalls;
    authAccess = authJwt(++authTokenVersion);
    await Promise.all([page.reload({ waitUntil: 'networkidle2' }), second.reload({ waitUntil: 'networkidle2' })]);
    await page.waitForSelector('[data-chat-main]'); await second.waitForSelector('[data-chat-main]');
    check('two_tabs_share_one_serialized_refresh', authRefreshCalls === beforeRotation + 1 && await consistent(page) && await consistent(second));
    await second.close();
    authScenario = 'revoked'; await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('#email');
    check('revoked_session_still_requires_login', new URL(page.url()).pathname === '/login' && await page.evaluate(() => !localStorage.getItem('ocr-ink-auth') && !localStorage.getItem('accessToken')));
    check('auth_reload_no_browser_exceptions', result.errors.length === 0, result.errors);
    return;
  }
  if (readerCitationOnly) {
    result.scope += ' Source toolbar and inline citation relevance; API doubles, no live model.';
    await page.waitForSelector('[data-chat-main] button[aria-label="Nguồn 1"]');
    await page.click('[data-chat-main] button[aria-label="Nguồn 1"]');
    await page.waitForSelector('[data-reader-pane] [data-viewer-mode]');
    const panel = '[data-reader-pane] [role=tabpanel]:not([hidden])';
    check('source_actions_are_in_upper_row_without_duplicate_header', await page.$eval(panel, el => Boolean(el.querySelector('.reader-source-toolbar [data-viewer-download]')) && !el.querySelector('.document-viewer-toolbar')));
    await page.click(`${panel} [data-viewer-mode=ocr]`);
    await page.waitForFunction(() => document.querySelector('.reader-body')?.textContent.includes('Bằng chứng'));
    check('text_mode_keeps_authenticated_source_content', await page.$eval(`${panel} .reader-body`, el => el.textContent.includes('Bằng chứng')));
    await page.click(`${panel} [data-viewer-mode=original]`);
    for (const width of [1440, 1920, 390, 320]) {
      await page.setViewport({ width, height: 960 });
      await page.waitForNetworkIdle({ idleTime: 150 });
      const mobileReader = await page.$('.workspace-mobile-reader');
      if (mobileReader) await mobileReader.evaluate(async el => { await Promise.all(el.getAnimations({ subtree: true }).filter(animation => animation.effect?.getTiming().iterations !== Infinity).map(animation => animation.finished.catch(() => {}))); });
      const fits = await page.$eval(`${panel} .reader-source-toolbar`, el => {
        const r = el.getBoundingClientRect();
        return { height: r.height, left: r.left, right: r.right, width: innerWidth, fits: [...el.querySelectorAll('button')].every(button => { const b = button.getBoundingClientRect(); return b.left >= r.left && b.right <= r.right && b.top >= r.top && b.bottom <= r.bottom; }) };
      });
      check(`source_controls_fit_${width}`, fits.height === 52 && fits.left >= 0 && fits.right <= width && fits.fits, fits);
      await page.click(`${panel} [data-reader-view=excerpt]`);
      check(`excerpt_has_inline_relevance_not_info_modal_${width}`, await page.$eval(panel, el => Boolean(el.querySelector('.reader-relevance')?.textContent.includes('80%')) && el.querySelector('.reader-excerpt')?.textContent.includes('Bằng chứng') && !el.querySelector('[data-viewer-download]')) && !await page.$('[role=dialog][aria-modal=true]:not(.workspace-mobile-reader)'));
      await page.click(`${panel} .reader-relevance`); await page.waitForSelector('[data-reader-relevance-details]');
      check(`relevance_details_are_nonmodal_and_distinguish_accuracy_${width}`, await page.$eval('[data-reader-relevance-details]', el => el.textContent.includes('không phải độ chính xác') && el.getAttribute('aria-modal') !== 'true'));
      await page.screenshot({ path: path.join(output, `citation-reader-${width}.png`) }); result.screenshots.push(`citation-reader-${width}.png`);
      await page.keyboard.press('Escape');
      await page.waitForSelector('[data-reader-relevance-details]', { hidden: true });
      check(`relevance_escape_closes_details_${width}`, !await page.$(`${panel} .reader-relevance[data-state=open]`) && Boolean(await page.$(panel)));
      await page.click(`${panel} [data-reader-view=source]`);
      await page.waitForSelector(`${panel} [data-viewer-download]`);
    }
    for (const score of [0, undefined]) {
      if (score === undefined) delete citation.relevance_score; else citation.relevance_score = score;
      await page.reload({ waitUntil: 'networkidle2' });
      await page.waitForSelector('[data-chat-main] button[aria-label="Nguồn 1"]');
      await page.click('[data-chat-main] button[aria-label="Nguồn 1"]');
      await page.waitForSelector(`${panel} [data-reader-view=excerpt]`);
      await page.click(`${panel} [data-reader-view=excerpt]`);
      check(`relevance_${score === undefined ? 'missing' : 'zero'}_is_not_fabricated`, await page.$eval(`${panel} .reader-relevance`, (el, expected) => el.textContent.endsWith(expected), score === undefined ? '-' : '0%'));
    }
    check('reader_no_browser_or_fixture_errors', result.errors.length === 0 && result.unhandled.length === 0, { errors: result.errors, unhandled: result.unhandled });
    return;
  }
  if (resourceAccessOnly) {
    result.scope += ' Cached Chat and Reader denial/deletion/recovery, explicit API doubles on the development module runtime; not a live ACL audit.';
    const invalidate = async key => page.evaluate(async key => {
      const suffix = '/src/lib/queryClient.ts';
      const url = performance.getEntriesByType('resource').find(entry => new URL(entry.name).pathname === suffix)?.name || suffix;
      const { queryClient } = await import(url);
      await queryClient.invalidateQueries({ queryKey: [key] });
    }, key);
    await page.waitForSelector('[data-edit-message]');
    check('access_initial_chat_has_cached_content', await page.$eval('[data-chat-messages]', el => el.innerText.includes('kiểm thử')));
    for (const status of [403, 404, 410]) {
      messagesStatus = status; await invalidate('messages');
      await page.waitForSelector('[data-chat-load-error]');
      check(`access_chat_${status}_hides_old_content`, !await page.$('[data-edit-message]') && await page.$eval('[data-chat-messages]', el => !el.innerText.includes('Nội dung kiểm thử')));
      check(`access_chat_${status}_removes_disk_cache`, await page.evaluate(({ uid, convId }) => !localStorage.getItem(`messages_${uid}_${convId}`), { uid, convId }));
      messagesStatus = 200; await page.click('[data-chat-load-error] button'); await page.waitForSelector('[data-edit-message]');
      check(`access_chat_${status}_retry_recovers`, !await page.$('[data-chat-load-error]'));
    }
    await page.click('[data-chat-main] button[aria-label="Nguồn 1"]');
    await page.waitForSelector('[data-reader-pane] .embedded-document-viewer');
    check('access_reader_initially_loaded', true);
    for (const status of [403, 404, 503]) {
      documentStatus = status; await invalidate('reader-document'); await page.waitForSelector('[data-reader-load-error]');
      check(`access_reader_${status}_hides_cached_viewer_and_excerpt`, !await page.$('[data-reader-pane] .embedded-document-viewer') && !await page.$('[data-reader-pane] .reader-tabs'));
      documentStatus = 200; await page.click('[data-reader-load-error] button'); await page.waitForSelector('[data-reader-pane] .embedded-document-viewer');
      check(`access_reader_${status}_retry_recovers`, !await page.$('[data-reader-load-error]'));
    }
    await page.screenshot({ path: path.join(output, 'resource-access-recovery.png') }); result.screenshots.push('resource-access-recovery.png');
    check('access_no_unhandled_errors', result.errors.length === 0 && result.unhandled.length === 0, { errors: result.errors, unhandled: result.unhandled });
    return;
  }
  if (agentMemoryOnly) {
    result.scope += ' Reviewed private Agent/shared group memory UI, API doubles; not live provider or retention acceptance.';
    await page.goto(`${origin}/agents/${dispatchAgent.id}?workspace_id=${ws}&tab=memory`, { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-agent-memory=agent] [data-memory-entry]');
    check('memory_merge_shares_reload_toolbar', await page.$eval('[data-memory-toolbar]', el => {
      const merge = el.querySelector('[data-memory-merge]'), reload = el.querySelector('[data-memory-reload]');
      return merge && reload && Math.abs(merge.getBoundingClientRect().top - reload.getBoundingClientRect().top) < 1;
    }));
    check('agent_memory_hides_other_recipient_content', await page.$eval('[data-agent-memory=agent]', el => el.textContent.includes('PRIVATE ALPHA') && !el.textContent.includes('PRIVATE BETA') && !el.textContent.includes('GROUP:')));
    await page.click('[data-memory-add]');
    agentMemoryDelayMs = 700;
    await page.click('[aria-label="Tải lại ghi nhớ"]'); await page.waitForSelector('[data-agent-memory] [role=status]');
    await page.locator('[data-memory-content]').click(); await page.keyboard.type('New manual preference');
    check('agent_memory_background_load_does_not_disable_or_drop_typed_draft', await page.$eval('[data-memory-content]', el => !el.disabled && el.value === 'New manual preference'));
    agentMemoryDelayMs = 0; await page.waitForSelector('[data-agent-memory] [role=status]', { hidden: true });
    await page.click('[data-agent-profile-tab=history]'); await page.click('[data-agent-profile-tab=memory]');
    check('agent_memory_draft_survives_own_tab_navigation', await page.$eval('[data-memory-content]', el => el.value === 'New manual preference'));
    agentMemoryConflict = true; await page.click('[data-memory-save]'); await page.waitForSelector('[data-agent-memory] [role=alert]');
    check('agent_memory_conflict_retains_unsaved_content', await page.$eval('[data-memory-content]', el => el.value === 'New manual preference'));
    agentMemoryConflict = false; await page.click('[data-memory-save]'); await page.waitForSelector('[data-memory-form]', { hidden: true });
    await page.waitForFunction(() => document.querySelectorAll('[data-memory-entry]').length === 2);
    const created = agentMemoryRows.find(row => row.content === 'New manual preference');
    check('agent_memory_create_sends_scoped_request_no_provenance_authority', agentMemoryWrites.some(row => row.target === dispatchAgent.id && row.content === 'New manual preference' && row.expiry_days === 90 && !row.provenance));
    await page.click(`[data-memory-entry="${created.id}"] [data-memory-edit]`);
    await page.locator('[data-memory-content]').fill('Corrected manual preference');
    agentMemoryConflict = true; await page.click('[data-memory-save]'); await page.waitForSelector('[data-agent-memory] [role=alert]');
    check('memory_edit_conflict_preserves_correction', await page.$eval('[data-memory-content]', el => el.value === 'Corrected manual preference'));
    agentMemoryConflict = false; await page.click('[data-memory-save]'); await page.waitForSelector('[data-memory-form]', { hidden: true });
    check('memory_edit_uses_revision_without_resetting_expiry', created.revision === 2 && created.content === 'Corrected manual preference' && agentMemoryWrites.some(row => row.entryId === created.id && row.expected_revision === 1 && row.content === 'Corrected manual preference' && !('expiry_days' in row)));
    await page.locator(`[data-memory-entry="${created.id}"] [data-memory-history]`).click(); await page.waitForSelector('[data-memory-audit]');
    check('agent_memory_audit_has_actions_not_private_snapshots', await page.$eval('[data-memory-audit]', el => el.textContent.includes('v1') && !el.textContent.includes('New manual preference')));
    await page.click(`[data-memory-entry="${created.id}"] [data-memory-restore]`);
    await page.waitForSelector('[data-memory-confirm-restore]');
    check('memory_restore_previews_original_before_confirmation', await page.$eval('[role=alertdialog]', el => el.textContent.includes('New manual preference')));
    await page.click('[data-memory-confirm-restore]');
    await page.waitForFunction(id => document.querySelector(`[data-memory-entry="${id}"]`)?.textContent.includes('New manual preference'), {}, created.id);
    check('memory_restore_sends_current_CAS_and_target_revision', created.revision === 3 && agentMemoryWrites.some(row => row.operation === 'restore' && row.expected_revision === 2 && row.target_revision === 1));
    async function memoryFilter(text) {
      await page.waitForSelector('[role=alertdialog]', { hidden: true });
      await page.waitForFunction(() => document.body.style.pointerEvents !== 'none' && !document.querySelector('[data-memory-status]')?.disabled);
      await page.locator('[data-memory-status]').click();
      const option = `[data-memory-filter="${{ 'Cần duyệt': 'pending', 'Đã duyệt': 'approved', 'Đã bỏ qua': 'rejected' }[text]}"]`;
      await page.waitForSelector(option); await page.locator(option).click();
    }
    await memoryFilter('Cần duyệt'); await page.waitForSelector('[data-memory-approve]');
    check('agent_memory_pending_proposals_show_explicit_source', await page.$eval('[data-agent-memory]', el => el.textContent.includes('Nguồn đề xuất') && el.textContent.includes('Agent đề xuất')));
    await page.click('[data-memory-approve]'); await page.waitForFunction(() => document.querySelectorAll('[data-memory-entry]').length === 1);
    await page.click('[data-memory-reject]'); await page.waitForSelector('[data-memory-entry]', { hidden: true });
    check('agent_memory_review_updates_only_pending_record_with_cas', agentMemoryWrites.some(row => row.action === 'approve' && row.expected_revision === 1) && agentMemoryWrites.some(row => row.action === 'reject' && row.expected_revision === 1));
    await memoryFilter('Đã duyệt'); await page.waitForSelector('[data-memory-delete]');
    await page.click(`[data-memory-entry="${created.id}"] [data-memory-delete]`); await page.waitForSelector('[data-memory-confirm-delete]'); await page.keyboard.press('Escape'); await page.waitForSelector('[data-memory-confirm-delete]', { hidden: true });
    check('agent_memory_delete_cancel_preserves_record', Boolean(await page.$(`[data-memory-entry="${created.id}"]`)));
    await page.click(`[data-memory-entry="${created.id}"] [data-memory-delete]`); await page.waitForSelector('[data-memory-confirm-delete]'); await page.click('[data-memory-confirm-delete]'); await page.waitForSelector(`[data-memory-entry="${created.id}"]`, { hidden: true });
    check('agent_memory_delete_uses_current_revision_and_erases_content', created.status === 'deleted' && created.content === '' && agentMemoryWrites.at(-1).expected_revision === 3);
    const beforeMerge = agentMemoryRows.filter(row => row.kind === 'agent' && row.target === dispatchAgent.id && row.status === 'approved');
    await page.waitForFunction(() => document.body.style.pointerEvents !== 'none' && !document.querySelector('[data-memory-select]')?.disabled);
    for (const row of beforeMerge) {
      const selector = `[data-memory-entry="${row.id}"] [data-memory-select]`;
      await page.locator(selector).click();
      await page.waitForFunction(selector => document.querySelector(selector)?.checked, {}, selector);
    }
    await page.locator('[data-memory-merge]').click();
    await page.locator('[data-memory-content]').fill('Merged reviewed preferences');
    await page.click('[data-memory-save]'); await page.waitForSelector('[data-memory-form]', { hidden: true });
    const merged = agentMemoryRows.find(row => row.content === 'Merged reviewed preferences');
    await page.waitForSelector(`[data-memory-entry="${merged.id}"]`);
    check('memory_merge_uses_explicit_content_and_source_revisions', agentMemoryWrites.some(row => row.entryId === 'merge' && row.sources.length === 2 && row.content === 'Merged reviewed preferences'));
    await page.click(`[data-memory-entry="${merged.id}"] [data-memory-history]`);
    await page.waitForSelector('[data-memory-restore]'); await page.click('[data-memory-restore]');
    await page.waitForSelector('[data-memory-confirm-restore]'); await page.click('[data-memory-confirm-restore]');
    await page.waitForSelector(`[data-memory-entry="${merged.id}"]`, { hidden: true });
    check('memory_merge_undo_restores_original_entries', beforeMerge.every(row => !row.provenance.superseded_by) && merged.status === 'deleted');
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: 900 });
      const box = await page.$eval('[data-agent-detail]', el => { const r = el.getBoundingClientRect(); const header = el.querySelector('header'); return { left: r.left, right: r.right, scroll: el.scrollWidth, width: el.clientWidth, header: header.getBoundingClientRect().height, headerScroll: header.scrollWidth, headerWidth: header.clientWidth }; });
      check(`agent_memory_header_and_items_fit_${width}`, box.left >= -.5 && box.right <= width + .5 && box.scroll <= box.width + 1 && box.header === 52 && box.headerScroll <= box.headerWidth + 1, box);
      await page.screenshot({ path: path.join(output, `agent-memory-${width}.png`) }); result.screenshots.push(`agent-memory-${width}.png`);
    }
    agentMemoryStatus = 503; await page.click('[aria-label="Tải lại ghi nhớ"]'); await page.waitForSelector('[data-agent-memory] [role=alert]');
    check('agent_memory_outage_keeps_loaded_entries', Boolean(await page.$('[data-memory-entry]')));
    agentMemoryStatus = 403; await page.click('[aria-label="Tải lại ghi nhớ"]'); await page.waitForSelector('[data-memory-entry]', { hidden: true });
    check('agent_memory_access_denial_hides_private_cache', !await page.$('[data-memory-entry]'));
    agentMemoryStatus = 200; await page.click('[aria-label="Tải lại ghi nhớ"]'); await page.waitForSelector('[data-memory-entry]');
    check('agent_memory_retry_revalidates_before_showing_rows', Boolean(await page.$('[data-memory-entry]')));
    groupFixture.revision = 1;
    // The SPA consumes panel intents with replaceState; wait for UI readiness, not the pre-replace lifecycle.
    await page.goto(`${origin}/chat?workspace_id=${ws}&conversation_id=${convId}&agent_group=1&group_memory=1&review_memory=a9200000-0000-4000-8000-000000000006`, { waitUntil: 'domcontentloaded' });
    await page.waitForSelector('[data-agent-memory=group] [data-memory-approve]');
    await page.waitForFunction(() => !new URLSearchParams(location.search).has('agent_group') && !new URLSearchParams(location.search).has('group_memory'));
    check('group_memory_notification_opens_pending_once_preserving_room', await page.$eval('[data-memory-status]', el => el.textContent.includes('Cần duyệt')) && new URL(page.url()).searchParams.get('conversation_id') === convId && !new URL(page.url()).searchParams.has('review_memory'));
    check('group_memory_lists_shared_records_not_private_agent_memory', await page.$eval('[data-agent-memory=group]', el => el.textContent.includes('GROUP:') && !el.textContent.includes('PRIVATE ALPHA') && !el.textContent.includes('PRIVATE BETA')));
    check('group_memory_uses_existing_nonmodal_52px_dock', await page.$eval('[data-chat-panel=group]', el => !!el.closest('[data-chat-details]') && el.querySelector('header').getBoundingClientRect().height === 52) && !await page.$('[data-radix-dialog-overlay]'));
    await page.screenshot({ path: path.join(output, 'group-reviewed-memory-320.png') }); result.screenshots.push('group-reviewed-memory-320.png');
    await page.click('[data-chat-panel=group] [aria-label="Đóng"]');
    await page.waitForSelector('[data-chat-panel=group]', { hidden: true });
    await page.waitForSelector('.chat-details-sheet', { hidden: true });
    await page.locator('[data-chat-group]').click(); await page.waitForSelector('[data-group-overview]');
    check('group_memory_close_does_not_replay_notification_intent', !await page.$('[data-agent-memory=group]'));
    await selectGroupView(page, 'memory'); await page.waitForSelector('[data-agent-memory=group] [data-memory-entry]');
    check('group_memory_manual_open_defaults_to_approved', await page.$eval('[data-memory-status]', el => el.textContent.includes('Đã duyệt')));
    await page.click('[data-memory-add]'); await page.locator('[data-memory-content]').fill('RESPONSIVE UNSAVED DRAFT');
    await page.setViewport({ width: 1440, height: 900 }); await page.waitForSelector('.chat-details-dock');
    check('group_memory_responsive_transition_retains_filter_and_draft', await page.$eval('[data-memory-status]', el => el.textContent.includes('Đã duyệt')) && await page.$eval('[data-memory-content]', el => el.value === 'RESPONSIVE UNSAVED DRAFT'));
    await page.goto(`${origin}/agents/${dispatchAgent.id}?workspace_id=${ws}&tab=memory&review_memory=a9200000-0000-4000-8000-000000000003`, { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(() => document.querySelector('[data-memory-status]')?.textContent.includes('Cần duyệt'));
    check('agent_memory_notification_opens_pending_not_unrelated_approved', await page.$eval('[data-memory-status]', el => el.textContent.includes('Cần duyệt')));
    check('agent_memory_no_unhandled_errors', result.errors.length === 0 && result.unhandled.length === 0, { errors: result.errors, unhandled: result.unhandled });
    return;
  }
  if (agentDirectoryOnly) {
    result.scope += ' Personal/group directory and real Markdown editing interactions; API doubles, not live persistence/provider proof.';
    const typeValue = async (selector, value) => { await page.locator(selector).click(); await page.keyboard.down('Control'); await page.keyboard.press('KeyA'); await page.keyboard.up('Control'); await page.keyboard.press('Backspace'); await page.keyboard.type(value); };
    const openDirectoryView = async view => {
      const mobile = page.viewport().width < 768;
      if (mobile) {
        await page.waitForSelector('.workspace-mobile-navigation', { hidden: true });
        await page.locator('.workspace-mobile-menu').click();
      }
      const sidebar = mobile ? '.workspace-mobile-navigation' : '.workspace-desktop-navigation';
      const link = `${sidebar} [data-agent-sidebar] a[href="/agents?view=${view}"]`;
      await page.waitForSelector(link, { visible: true });
      await page.locator(link).click();
      await page.waitForSelector(view === 'personal' ? '[data-agent-manager]' : view === 'groups' ? '[data-group-directory]' : '[data-skill-directory]');
      if (mobile) await page.waitForSelector('.workspace-mobile-navigation', { hidden: true });
    };
    const checkDirectoryHeader = async (view, width) => {
      const title = { personal: 'Cá nhân', groups: 'Nhóm', skills: 'Skills' }[view];
      const action = { personal: '[data-agent-new]', groups: '[data-create-group]', skills: '[data-skill-new]' }[view];
      await page.waitForSelector(`.agents-page-header ${action}`);
      check(`directory_${view}_header_${width}`, await page.$eval('.agents-page-header', (el, expected) => {
        const title = el.querySelector('[aria-current=page]');
        const actions = el.querySelector('[data-agent-header-actions]');
        const style = getComputedStyle(title), box = title.getBoundingClientRect(), actionBox = actions.getBoundingClientRect();
        return el.offsetHeight === 52 && title.textContent === expected && el.querySelector('[data-agents-breadcrumb] a').textContent === 'Agent' && style.fontSize === '14px' && style.fontWeight === '400' && box.right <= actionBox.left && actionBox.right <= innerWidth && el.scrollWidth <= el.clientWidth;
      }, title));
    };
    await page.click('.workspace-desktop-navigation [data-sidebar-agents]'); await page.waitForSelector('[data-agent-manager]');
    check('directory_sidebar_agent_slot_restored', await page.$eval('[data-sidebar-agents]', el => !!el.closest('[role=group]')));
    check('directory_personal_agents_visible', await page.$$eval('[data-agent-row]', rows => rows.length === 2));
    check('directory_duplicate_view_tabs_removed', !await page.$('.agents-views') && await page.$eval('.agents-page-content', el => el.previousElementSibling?.matches('.agents-page-header')));
    check('directory_sidebar_spacing_is_compact', await page.$eval('[data-agent-sidebar]', el => {
      const style = getComputedStyle(el);
      const timeline = el.querySelector('[data-conversation-timeline]');
      return style.rowGap === '8px' && style.paddingTop === '0px' && getComputedStyle(timeline).paddingTop === '0px';
    }));
    await checkDirectoryHeader('personal', 1440);
    check('directory_personal_has_no_duplicate_toolbar', !await page.$eval('[data-agent-manager]', el => el.querySelector('[data-agent-new]') || el.querySelector('h2')));
    for (const count of [2, 12, 120, 0]) {
      badgeUnreadFixture = count;
      await page.locator('.workspace-desktop-navigation .workspace-notification-trigger').click();
      await page.waitForFunction(expected => document.querySelector('.notification-count')?.textContent === expected || (!expected && !document.querySelector('.notification-count')), {}, count ? (count > 99 ? '99+' : String(count)) : '');
      const badge = !count ? null : await page.$eval('.notification-count', el => {
        const range = document.createRange(); range.selectNodeContents(el);
        const text = range.getBoundingClientRect(), box = el.getBoundingClientRect(), style = getComputedStyle(el);
        return { text: text.toJSON(), box: box.toJSON(), display: style.display, font: style.font, scroll: el.scrollWidth, width: el.clientWidth };
      });
      check(`notification_badge_fits_${count}`, !count ? !await page.$('.notification-count') : ['flex', 'inline-flex'].includes(badge.display) && badge.text.top >= badge.box.top && badge.text.bottom <= badge.box.bottom && badge.text.left >= badge.box.left && badge.text.right <= badge.box.right && badge.scroll <= badge.width, badge);
      await page.keyboard.press('Escape'); await page.waitForSelector('[data-notification-inbox]', { hidden: true });
      if (count) { const file = `notification-badge-${count}.png`; await page.screenshot({ path: path.join(output, file), clip: { x: 0, y: 0, width: 272, height: 72 } }); result.screenshots.push(file); }
    }
    badgeUnreadFixture = 2;
    await page.locator('.workspace-desktop-navigation .workspace-notification-trigger').click();
    await page.waitForFunction(() => document.querySelector('.notification-count')?.textContent === '2');
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-notification-inbox]', { hidden: true });
    await page.screenshot({ path: path.join(output, 'agents-personal-desktop.png') }); result.screenshots.push('agents-personal-desktop.png');
    await page.click('[data-agent-new]'); await page.waitForSelector('[data-agent-name]');
    await typeValue('[data-agent-name]', 'Wizard assistant');
    await page.waitForSelector('[data-agent-instructions]', { visible: true });
    await typeValue('[data-agent-instructions]', 'Explain with evidence and do not invent tool grants.');
    await page.waitForSelector('[data-agent-reply-language]', { visible: true });
    await page.click('[data-agent-reply-language]'); await page.waitForSelector('[data-agent-language-option="en"]', { visible: true }); await page.click('[data-agent-language-option="en"]');
    await page.click('[data-agent-response-style]'); await page.waitForSelector('[data-agent-style-option="step_by_step"]', { visible: true }); await page.click('[data-agent-style-option="step_by_step"]');
    check('wizard_preferences_visible_and_selected', await page.$eval('[data-agent-reply-language]', el => el.textContent.includes('English')) && await page.$eval('[data-agent-response-style]', el => el.textContent.includes('Từng bước')));
    await page.waitForSelector('[data-agent-resources]', { visible: true });
    await page.locator('[data-agent-resources] [aria-label="Kỹ năng"]').click();
    await page.locator('[data-agent-choice=review]').click(); await page.keyboard.press('Escape'); await page.waitForSelector('[role=menu]', { hidden: true });
    check('continuous_form_preserves_identity_preferences_and_resources', await page.$eval('[data-agent-form]', el => !el.querySelector('[data-agent-setup-step]') && el.textContent.includes('English') && el.textContent.includes('Từng bước') && el.querySelector('[data-agent-choice]') === null) && directoryAgentWrites.length === 0);
    check('wizard_back_preserves_name', await page.$eval('[data-agent-name]', el => el.value === 'Wizard assistant'));
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: width === 1440 ? 960 : 844 });
      await new Promise(resolve => setTimeout(resolve, 350));
      check(`wizard_fits_${width}`, await page.$eval('[data-agent-form]', el => el.scrollWidth <= el.clientWidth + 1 && el.getBoundingClientRect().right <= innerWidth));
      const file = `agent-wizard-review-${width}.png`; await page.screenshot({ path: path.join(output, file) }); result.screenshots.push(file);
    }
    await page.setViewport({ width: 1440, height: 960 });
    await page.click('[data-agent-save]'); await page.waitForSelector('[data-agent-detail-new]');
    check('wizard_save_uses_real_agent_payload', directoryAgentWrites.length === 1 && directoryAgentWrites[0].config.reply_language === 'en' && directoryAgentWrites[0].config.response_style === 'step_by_step' && directoryAgentWrites[0].config.skill_ids.includes('review'));
    await page.click('[aria-label="Đóng cấu hình"]'); await page.waitForSelector('[data-agent-form]', { hidden: true });
    await page.click('[data-agent-new]'); await page.waitForSelector('[data-agent-name]', { visible: true }); await typeValue('[data-agent-name]', 'KEEP DRAFT');
    await page.click('[data-agent-new]'); await page.waitForSelector('[role=alertdialog]');
    await page.locator('[role=alertdialog] button').filter(button => button.textContent === 'Hủy').click();
    await page.waitForSelector('[role=alertdialog]', { hidden: true });
    check('wizard_cancel_replace_keeps_draft', await page.$eval('[data-agent-name]', el => el.value === 'KEEP DRAFT'));
    await page.click('[aria-label="Đóng cấu hình"]'); await page.waitForSelector('[data-agent-confirm]'); await page.click('[data-agent-confirm]'); await page.waitForSelector('[role=alertdialog]', { hidden: true }); await page.waitForSelector('[data-agent-form]', { hidden: true });
    await page.click(`[data-agent-start-chat="${dispatchAgent.id}"]`); await page.waitForSelector('[data-selected-agent]');
    check('directory_personal_chat_resolves_typed_target', await page.$eval('[data-selected-agent]', el => el.textContent.includes('Trợ lý học tập')) && !new URL(page.url()).searchParams.has('agent_id'));
    check('chat_agent_controls_live_in_composer_tray', await page.$eval('[data-chat-agents]', el => !!el.closest('.chat-composer-options-host') && !el.closest('[data-chat-header-right]')));
    await page.click('[data-chat-runtime-menu="skills"]'); await page.waitForSelector('[data-chat-runtime-panel="skills"]');
    await page.waitForFunction(() => document.querySelector('[data-chat-runtime-panel="skills"]')?.contains(document.activeElement));
    check('chat_skill_inspector_does_not_imply_unbound_grants', await page.$eval('[data-chat-runtime-panel="skills"]', el => el.textContent.includes('Chưa có mục nào được gắn.')));
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-chat-runtime-panel="skills"]', { hidden: true });
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: width === 1440 ? 960 : 844 }); await new Promise(resolve => setTimeout(resolve, 350));
      check(`composer_tray_fits_${width}`, await page.$eval('.chat-composer-options-host', el => el.scrollWidth <= el.clientWidth + 1 && el.getBoundingClientRect().right <= innerWidth));
      const file = `agent-composer-tray-${width}.png`; await page.screenshot({ path: path.join(output, file) }); result.screenshots.push(file);
    }
    await page.setViewport({ width: 1440, height: 960 });
    await page.click('[data-chat-runtime-menu="tools"]'); await page.waitForSelector('[data-chat-runtime-panel="tools"]');
    await page.click('.workspace-desktop-navigation [data-sidebar-agents]');
    await page.waitForFunction(() => location.pathname === '/agents'); await page.waitForSelector('[data-chat-runtime-panel="tools"]', { hidden: true });
    check('chat_resource_popover_closes_on_route_change', !await page.$('[data-chat-runtime-panel="tools"]'));
    await openDirectoryView('groups');
    await checkDirectoryHeader('groups', 1440);
    await page.click('[data-create-group]'); await page.waitForSelector('[data-group-name]'); await page.locator('[data-group-name]').fill('Nhóm học tập kiểm thử');
    await page.click('[data-group-create-form] [data-agent-multi-select] button');
    for (const agent of [dispatchAgent, dispatchUnsupported]) { await page.click(`[data-agent-choice="${agent.id}"]`); await page.waitForFunction(id => document.querySelector(`[data-agent-choice="${id}"]`)?.getAttribute('aria-checked') === 'true', {}, agent.id); }
    await page.keyboard.press('Escape'); await page.waitForSelector('[role=menu]', { hidden: true });
    await page.click('[data-new-group-coordinator]'); await page.waitForSelector('[role=option]'); await page.locator('[role=option]').filter(option => option.textContent.includes('Trợ lý học tập')).click();
    await page.$eval('[data-group-create-form] input[type=color]', el => { const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set; setter.call(el, '#0369a1'); el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); });
    check('group_preview_shows_actual_selected_members', await page.$$eval('[data-group-preview] [data-agent-avatar]', els => els.length === 2));
    await page.click('[data-create-group]'); await page.waitForSelector('[role=alertdialog]'); await page.locator('[role=alertdialog] button').filter(button => button.textContent === 'Hủy').click(); await page.waitForSelector('[role=alertdialog]', { hidden: true });
    check('group_new_does_not_silently_destroy_draft', await page.$eval('[data-group-name]', el => el.value === 'Nhóm học tập kiểm thử'));
    await page.click('[data-group-create-submit]'); await page.waitForFunction(() => location.pathname === '/chat');
    check('directory_group_create_opens_persisted_conversation', directoryGroups.length === 1 && groupFixture.config.coordinator_id === dispatchAgent.id && dispatchMembers.length === 2);
    check('group_creation_preserves_appearance', groupFixture.config.appearance?.color === '#0369a1');
    await page.click('.workspace-desktop-navigation [data-sidebar-agents]'); await openDirectoryView('groups'); await page.waitForSelector('[data-group-card]');
    await page.screenshot({ path: path.join(output, 'agents-groups-desktop.png') }); result.screenshots.push('agents-groups-desktop.png');
    await page.locator(`.workspace-desktop-navigation a[href^="/agents/${dispatchAgent.id}?"]`).click(); await page.waitForSelector('[data-agent-detail-actions]');
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: width === 1440 ? 960 : 844 }); await new Promise(resolve => setTimeout(resolve, 350));
      check(`agent_detail_header_fits_${width}`, await page.$eval('.agent-detail-header', el => el.offsetHeight === 52 && el.scrollWidth <= el.clientWidth + 1 && el.getBoundingClientRect().right <= innerWidth));
      const file = `agent-detail-actions-${width}.png`; await page.screenshot({ path: path.join(output, file) }); result.screenshots.push(file);
    }
    await page.setViewport({ width: 1440, height: 960 });
    await page.click('[data-agent-detail-actions]'); await page.waitForSelector('[data-agent-detail-menu]');
    await page.click('[data-agent-status-toggle]'); await page.waitForSelector('[data-agent-detail-confirm]', { visible: true });
    check('agent_pause_requires_confirmation', dispatchAgent.status === 'enabled');
    await page.click('[data-agent-detail-confirm]'); await page.waitForSelector('[role=alertdialog]', { hidden: true }); await page.waitForFunction(() => document.querySelector('[data-agent-status-toggle]') === null && document.querySelector('[data-agent-detail-new]')?.disabled && !document.querySelector('[data-agent-detail-actions]')?.disabled);
    check('agent_pause_updates_persisted_revision', dispatchAgent.status === 'disabled' && dispatchAgent.current_revision === 4);
    await page.click('[data-agent-detail-actions]'); await page.waitForSelector('[data-agent-status-toggle]', { visible: true }); await page.click('[data-agent-status-toggle]'); await page.waitForSelector('[data-agent-detail-confirm]', { visible: true }); await page.click('[data-agent-detail-confirm]'); await page.waitForSelector('[role=alertdialog]', { hidden: true }); await page.waitForFunction(() => !document.querySelector('[data-agent-detail-new]')?.disabled);
    check('agent_enable_preserves_identity', dispatchAgent.status === 'enabled' && dispatchAgent.current_revision === 5 && dispatchAgent.name === 'Trợ lý học tập');
    await page.click('[data-agent-profile-open]'); await page.waitForSelector('[data-agent-profile-panel]');
    await page.click('[data-agent-profile-tab=configure]'); await page.waitForSelector('[data-agent-name]', { visible: true });
    check('agent_configuration_rebases_after_lifecycle_revision', await page.$eval('[data-agent-form]', el => el.dataset.agentConfigRevision === '5'));
    await typeValue('[data-agent-description]', 'KEEP CONFIG DRAFT'); await page.click('[data-agent-profile-tab=history]'); await page.waitForSelector('.agent-profile-content > [data-agent-history]');
    check('agent_dirty_configuration_blocks_destructive_menu', await page.$eval('[data-agent-detail-actions]', el => el.disabled));
    await page.click('[data-agent-profile-tab=configure]'); await page.waitForSelector('[data-agent-description]', { visible: true });
    check('agent_config_draft_survives_own_tab_switch', await page.$eval('[data-agent-description]', el => el.value === 'KEEP CONFIG DRAFT'));
    await page.click('[data-agent-save]'); await page.waitForFunction(() => document.querySelector('[data-agent-save]')?.disabled && !document.querySelector('[data-agent-detail-actions]')?.disabled);
    check('agent_header_uses_revision_after_configuration_save', dispatchAgent.current_revision === 6);
    await page.click('.workspace-desktop-navigation [data-sidebar-agents]'); await page.waitForSelector('[data-agent-manager]');
    await openDirectoryView('skills'); await checkDirectoryHeader('skills', 1440); await page.waitForSelector('[data-skill-card]'); await page.click('[data-skill-card="review"] button'); await page.waitForSelector('[data-skill-markdown]');
    check('directory_builtin_is_readonly_markdown', await page.$eval('[data-skill-markdown]', el => el.readOnly && el.value.startsWith('---')));
    await page.click('[aria-label="Đóng skill"]'); await page.click('[data-skill-new]'); await page.waitForSelector('[data-skill-markdown]');
    await typeValue('[data-skill-markdown]', '---\nname: Personal review\ndescription: Personal Markdown instructions\n---\n# Review\nCheck all numbers.'); await page.click('[data-skill-save]'); await page.waitForFunction(() => document.querySelector('[data-skill-editor]')?.textContent.includes('v1') && document.querySelector('[data-skill-save]')?.disabled);
    check('directory_custom_skill_saved_as_markdown', directorySkills.length === 2 && directorySkills[1].markdown.includes('Check all numbers.'));
    skillConflict = true; await typeValue('[data-skill-markdown]', directorySkills[1].markdown + '\nUNSAVED'); await page.click('[data-skill-save]'); await page.waitForSelector('[data-skill-directory] [role=alert]');
    check('directory_skill_conflict_preserves_draft', await page.$eval('[data-skill-markdown]', el => el.value.endsWith('UNSAVED')) && !directorySkills[1].markdown.endsWith('UNSAVED'));
    skillConflict = false; await page.click('[data-skill-save]'); await page.waitForFunction(() => document.querySelector('[data-skill-editor]')?.textContent.includes('v2') && document.querySelector('[data-skill-save]')?.disabled);
    await page.screenshot({ path: path.join(output, 'agents-skill-editor-desktop.png') }); result.screenshots.push('agents-skill-editor-desktop.png');
    await page.evaluate(() => document.documentElement.classList.add('dark'));
    await page.screenshot({ path: path.join(output, 'agents-header-dark-desktop.png') }); result.screenshots.push('agents-header-dark-desktop.png');
    for (const width of [390, 320]) {
      await page.setViewport({ width, height: 844 });
      for (const view of ['personal', 'groups', 'skills']) {
        await openDirectoryView(view); await new Promise(resolve => setTimeout(resolve, 400));
        await checkDirectoryHeader(view, width);
        check(`directory_${view}_fits_${width}`, await page.$eval('[data-agents-workspace]', el => { const rect = el.getBoundingClientRect(); return el.scrollWidth <= el.clientWidth + 1 && rect.right <= innerWidth + 1 && el.querySelector('header').getBoundingClientRect().height === 52; }));
        await page.screenshot({ path: path.join(output, `agents-${view}-${width}.png`) }); result.screenshots.push(`agents-${view}-${width}.png`);
      }
      await page.click('.workspace-mobile-menu'); await page.waitForSelector('.workspace-mobile-navigation [data-agent-sidebar]', { visible: true });
      await page.waitForFunction(() => document.querySelector('.workspace-mobile-navigation')?.getAnimations().every(animation => animation.playState === 'finished'));
      const sidebarBox = await page.$eval('.workspace-mobile-navigation [data-agent-sidebar]', el => { const rect = el.getBoundingClientRect(); return { left: rect.left, right: rect.right, scroll: el.scrollWidth, width: el.clientWidth }; });
      check(`directory_sidebar_fits_${width}`, sidebarBox.scroll <= sidebarBox.width + 1 && sidebarBox.left >= -.5 && sidebarBox.right <= width + .5, sidebarBox);
      await page.screenshot({ path: path.join(output, `agents-sidebar-${width}.png`) }); result.screenshots.push(`agents-sidebar-${width}.png`);
      await page.keyboard.press('Escape'); await page.waitForSelector('.workspace-mobile-navigation', { hidden: true });
    }
    check('directory_no_unhandled_browser_errors', result.errors.length === 0 && result.unhandled.length === 0, { errors: result.errors, unhandled: result.unhandled });
    return;
  }
  if (chatGroupsOnly) {
    result.scope += ' Group membership, shared resources, CAS save, transcript reload and mobile layout; explicit API/SSE doubles, not actual AI generation.';
    await page.locator('[data-chat-group]').click(); await page.waitForSelector('[data-group-overview]');
    await selectGroupView(page, 'settings'); await page.waitForSelector('[data-group-enabled]');
    check('group_is_nonmodal_right_dock', await page.$eval('[data-chat-panel=group]', el => !!el.closest('[data-chat-details]')) && !await page.$('[data-radix-dialog-overlay]'));
    for (const agent of [dispatchAgent, dispatchUnsupported]) { await page.click(`[aria-label="Mời ${agent.name}"]`); await page.waitForSelector(`[aria-label="Gỡ ${agent.name}"]`); }
    await page.click('[data-group-coordinator]'); await page.waitForSelector('[role=option]');
    await page.locator('[role=option]').filter(option => option.textContent.includes('Trợ lý học tập')).click();
    await page.click('[data-group-enabled]');
    await page.click('[aria-label="Thêm bộ nhớ"]'); await page.locator('[aria-label="Bộ nhớ 1"]').fill('Shared goal for a group');
    await page.click('[data-group-assignments] summary');
    await page.locator(`[data-group-assignment="${dispatchUnsupported.id}"]`).fill('Review the evidence for this group only.');
    await page.click('[aria-label="Lưu cấu hình nhóm"]'); await page.waitForFunction(() => document.querySelector('[aria-label="Lưu cấu hình nhóm"]')?.disabled);
    check('group_save_carries_revision_and_coordinator_not_private_prompts', groupWrites[0]?.expected_revision === 1 && groupFixture.config.coordinator_id === dispatchAgent.id && !JSON.stringify(groupWrites).includes('PRIVATE FIXTURE'));
    check('group_shared_memory_persisted_in_explicit_scope', groupFixture.config.memory[0] === 'Shared goal for a group' && groupFixture.config.enabled);
    check('group_assignment_saved_by_recipient_id_not_private_agent_config', groupFixture.config.member_instructions[dispatchUnsupported.id] === 'Review the evidence for this group only.' && !dispatchUnsupported.config.instructions.includes('Review the evidence'));
    check('group_does_not_restore_three_mode_control', !await page.$('[data-chat-source-only]') && !await page.evaluate(() => document.body.innerText.includes('Chỉ học liệu')));
    check('group_header_does_not_offer_personal_memory', !await page.$('[data-chat-memory]'));
    await page.click('[data-chat-notebook]'); await page.waitForSelector('[data-chat-panel=group]', { hidden: true });
    check('group_dock_closes_when_notebook_opens', !await page.$('[data-chat-panel=group]'));
    await page.click('[data-chat-group]'); await page.waitForSelector('[data-group-overview]');
    check('group_profile_opens_combined_profile', await page.$$eval('[data-group-profile-member]', items => items.length > 0) && !!await page.$('[data-group-enabled]') && !!await page.$('[data-group-whiteboard]'));
    await selectGroupView(page, 'settings'); await page.waitForSelector('[aria-label="Bộ nhớ 1"]');
    check('group_reopens_saved_memory', await page.$eval('[aria-label="Bộ nhớ 1"]', el => el.value === 'Shared goal for a group'));
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: width === 1440 ? 960 : 844 });
      await new Promise(resolve => setTimeout(resolve, 600));
      const box = await page.$eval('[data-chat-panel=group]', el => { const r = el.getBoundingClientRect(); return { left: r.left, right: r.right, width: el.clientWidth, scroll: el.scrollWidth, header: el.querySelector('header').getBoundingClientRect().height }; });
      check(`group_dock_fits_${width}`, box.left >= -.5 && box.right <= width + .5 && box.scroll <= box.width + 1 && box.header === 52, box);
      await page.screenshot({ path: path.join(output, `chat-group-${width}.png`) }); result.screenshots.push(`chat-group-${width}.png`);
    }
    await page.setViewport({ width: 1440, height: 960 });
    await page.locator('[data-chat-panel=group] [aria-label="Đóng"]').click();
    await page.click(`[data-answer-pin="${messages[1].id}"]`); await page.waitForSelector('[data-answer-pin-popover]');
    check('group_pin_opens_nonmodal_bounded_popover', !await page.$('[data-radix-dialog-overlay]') && await page.$eval('[data-answer-pin-popover]', el => { const box = el.getBoundingClientRect(); return box.left >= 0 && box.right <= innerWidth; }));
    groupPinConflict = true; await page.click('[data-answer-pin-confirm]'); await page.waitForSelector('[data-answer-pin-popover] [role=alert]');
    check('group_pin_conflict_keeps_exact_passage_for_retry', await page.$eval('[data-answer-pin-quote]', el => el.value === 'Nội dung kiểm thử có nguồn [1].'));
    groupPinConflict = false; await page.click('[data-answer-pin-confirm]'); await page.waitForSelector('[data-answer-pin-popover]', { hidden: true });
    check('group_pin_submits_source_id_revision_and_quote_only', groupPinWrites[1]?.source_message_id === messages[1].id && groupPinWrites[1]?.expected_revision === 2 && !('author_name' in groupPinWrites[1]) && !('source_hash' in groupPinWrites[1]));
    await page.click('[data-chat-group]'); await page.waitForSelector('[data-group-pin]');
    check('group_pin_displays_server_author_and_unverified_context', await page.$eval('[data-group-pin]', el => el.textContent.includes('Assistant') && el.textContent.includes('Chưa kiểm chứng') && el.textContent.includes('Nội dung kiểm thử')));
    await selectGroupView(page, 'settings'); await page.waitForSelector('[data-group-edit-name]');
    await page.locator('[data-group-edit-name]').fill('Group context fixture');
    await page.click('[aria-label="Lưu cấu hình nhóm"]'); await page.waitForFunction(() => document.querySelector('[aria-label="Lưu cấu hình nhóm"]')?.disabled);
    check('group_config_save_preserves_server_pins', groupFixture.config.whiteboard.length === 1);
    await selectGroupView(page, 'overview'); await page.waitForSelector('[data-group-pin]');
    await page.screenshot({ path: path.join(output, 'chat-group-whiteboard.png') }); result.screenshots.push('chat-group-whiteboard.png');
    await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-chat-group]');
    await page.click('[data-chat-group]'); await page.waitForSelector('[data-group-pin]');
    check('group_pinned_answer_survives_reload', Boolean(await page.$('[data-group-pin]')));
    await page.click('[data-group-unpin]'); await page.waitForSelector('[data-group-pin]', { hidden: true });
    check('group_unpin_uses_current_revision', groupPinWrites.at(-1).method === 'DELETE' && groupPinWrites.at(-1).expected_revision === 4 && groupFixture.config.whiteboard.length === 0);
    await page.locator('[data-chat-panel=group] [aria-label="Đóng"]').click();
    groupPinDelay = 1500;
    await page.click(`[data-answer-pin="${messages[1].id}"]`); await page.waitForSelector('[data-answer-pin-confirm]');
    const delayedPin = page.waitForResponse(response => new URL(response.url()).pathname.endsWith('/whiteboard') && response.request().method() === 'POST');
    await page.click('[data-answer-pin-confirm]');
    await page.locator('.workspace-desktop-navigation a[href^="/learning"]').click();
    await page.waitForFunction(() => location.pathname === '/learning');
    const closingPinState = await page.$eval('[data-answer-pin-popover]', el => el.getAttribute('data-state')).catch(() => null);
    await page.waitForSelector('[data-answer-pin-popover]', { hidden: true });
    check('group_pin_pending_popover_closes_on_route_exit', !await page.$('[data-answer-pin-popover]'), { state_at_route_exit: closingPinState });
    check('group_pin_can_commit_after_navigation_without_blocking_page', (await delayedPin).status() === 200);
    groupPinDelay = 0;
    await page.goBack({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-chat-group]');
    await page.waitForFunction(id => document.querySelector(`[data-answer-pin="${id}"]`)?.classList.contains('text-primary'), {}, messages[1].id);
    check('group_pin_return_refreshes_scoped_revision_without_f5', true);
    await page.click('[data-chat-group]'); await page.waitForSelector('[data-group-unpin]');
    await page.click('[data-group-unpin]'); await page.waitForSelector('[data-group-pin]', { hidden: true });
    check('group_return_unpin_uses_latest_committed_revision', groupPinWrites.at(-1).expected_revision === 6 && groupFixture.revision === 7);
    await page.locator('[data-chat-panel=group] [aria-label="Đóng"]').click();
    await page.locator('[data-chat-input]').fill('Plan with this group'); await page.click('[data-chat-send]');
    await page.waitForSelector('[data-agent-reply]');
    check('group_send_has_no_removed_source_mode', !streamRequests[0].source_constraint);
    check('group_exchange_has_real_author_and_work_product', await page.$$eval('[data-agent-reply]', items => items.some(el => el.textContent.includes('Practice two exercises') && el.textContent.includes('Evidence chưa nối'))));
    check('group_replies_have_visible_avatars_not_legacy_step_details', Boolean(await page.$('[data-agent-reply] [data-agent-avatar]')) && !await page.$('[data-agent-collaboration]'));
    await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-agent-reply]');
    check('group_exchange_survives_reload', Boolean(await page.$('[data-agent-reply]')));
    groupStatus = 503;
    const unavailableGroup = page.waitForResponse(response => new URL(response.url()).pathname.endsWith('/group') && response.status() === 503);
    await page.evaluate(() => window.dispatchEvent(new Event('thedocai:agent-directory-changed'))); await unavailableGroup;
    check('group_temporary_outage_preserves_available_profile', Boolean(await page.$('[data-chat-group]')));
    groupStatus = 403;
    await page.evaluate(() => window.dispatchEvent(new Event('thedocai:agent-directory-changed')));
    await page.waitForSelector('[data-chat-group]', { hidden: true });
    check('group_access_denial_hides_cached_private_profile_and_pin_actions', !await page.$('[data-chat-panel=group]') && !await page.$('[data-answer-pin]'));
    groupStatus = 200;
    await page.evaluate(() => window.dispatchEvent(new Event('thedocai:agent-directory-changed')));
    await page.waitForSelector('[data-chat-group]');
    check('group_access_recovery_revalidates_before_restoring_actions', Boolean(await page.$('[data-answer-pin]')));
    await page.screenshot({ path: path.join(output, 'chat-group-transcript.png') }); result.screenshots.push('chat-group-transcript.png');
    check('group_no_browser_or_api_errors', result.errors.length === 0 && result.unhandled.length === 0, { errors: result.errors, unhandled: result.unhandled });
    return;
  }
  if (chatAgentsOnly) {
    result.scope += ' Typed Agent target/mention/member UI with API/SSE doubles, not live-provider proof.';
    await page.waitForSelector('[data-chat-agents]');
    await page.locator('[data-chat-input]').fill('Draft while confirming an Agent');
    await page.click('[data-chat-agents]');
    await page.waitForSelector(`[data-agent-option="${dispatchAgent.id}"]`);
    check('agent_supported_capability_is_selectable', !await page.$eval(`[data-agent-option="${dispatchAgent.id}"]`, el => el.disabled));
    check('agent_picker_auto_loads_without_permanent_reload', !await page.$('[aria-label="Tải lại tác tử"], [aria-label="Thử tải lại tác tử"]'));
    check('agent_unsupported_capability_is_disabled', await page.$eval(`[data-agent-option="${dispatchUnsupported.id}"]`, el => el.disabled));
    check('agent_picker_does_not_expose_private_instructions', !await page.evaluate(() => document.body.innerText.includes('PRIVATE FIXTURE')));
    await page.click(`[data-agent-option="${dispatchAgent.id}"]`);
    await page.waitForFunction(() => document.querySelector('[data-chat-send]')?.disabled);
    check('agent_pending_selection_blocks_send_without_losing_draft', await page.$eval('[data-chat-input]', el => el.value === 'Draft while confirming an Agent') && streamRequests.length === 0);
    await page.waitForSelector('[data-selected-agent]');
    check('agent_selection_invites_actual_id', dispatchMembers[0]?.agent_id === dispatchAgent.id);
    check('agent_model_control_uses_agent_policy', await page.$eval('[data-chat-model-toggle]', el => el.disabled && el.textContent.includes('fixture-model')));
    await page.locator('[data-chat-input]').fill('Explain alpha with the selected agent'); await page.click('[data-chat-send]');
    await page.waitForSelector(`[data-responding-agent="${dispatchAgent.id}"]`);
    await page.waitForFunction(() => !document.querySelector('[data-chat-input]')?.disabled);
    check('agent_stream_sends_uuid_and_expected_revision', streamRequests[0].agent_id === dispatchAgent.id && streamRequests[0].agent_revision === 3);
    check('agent_private_config_not_sent_by_client', !JSON.stringify(streamRequests).includes('PRIVATE FIXTURE') && !('agent_snapshot' in streamRequests[0]));
    await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector(`[data-responding-agent="${dispatchAgent.id}"]`);
    check('agent_author_identity_survives_message_reload', await page.$eval('[data-responding-agent]', el => el.textContent.includes('Trợ lý học tập')));
    await page.locator('[data-chat-input]').fill('@Trợ'); await page.waitForSelector(`[data-agent-option="${dispatchAgent.id}"]`);
    await page.keyboard.press('Enter'); await page.waitForSelector('[data-selected-agent]');
    check('agent_mention_selects_typed_identity_without_sending', streamRequests.length === 1 && await page.$eval('[data-chat-input]', el => el.value === ''));
    await page.locator('[data-chat-input]').fill('@Trợ'); await page.keyboard.press('Escape');
    await page.waitForSelector('[data-agent-option]', { hidden: true });
    check('agent_mention_escape_preserves_draft', await page.$eval('[data-chat-input]', el => el.value === '@Trợ'));
    await page.locator('[data-chat-input]').fill('Draft preserved on admission error'); dispatchInviteError = true; await page.click('[data-chat-send]');
    await page.waitForFunction(() => document.body.innerText.includes('Agent is disabled. Reload members.'));
    check('agent_invite_error_keeps_draft_and_does_not_send', streamRequests.length === 1 && await page.$eval('[data-chat-input]', el => el.value === 'Draft preserved on admission error'));
    dispatchInviteError = false; await page.click('[data-chat-agents]'); await page.waitForSelector(`[data-agent-option="${dispatchAgent.id}"]`);
    for (const width of [1440, 390, 320]) {
      await page.setViewport({ width, height: width === 1440 ? 960 : 844 });
      await page.waitForFunction(() => { const option = document.querySelector('[data-agent-option]'); if (!option) return false; const r = option.closest('[data-radix-popper-content-wrapper]').getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1; });
      const geometry = await page.$eval('[data-agent-option]', el => { const box = el.closest('[data-radix-popper-content-wrapper]').getBoundingClientRect(); return { left: box.left, right: box.right, width: innerWidth }; });
      check(`agent_picker_fits_${width}`, geometry.left >= -.5 && geometry.right <= width + .5, geometry);
      await page.screenshot({ path: path.join(output, `chat-agents-${width}.png`) }); result.screenshots.push(`chat-agents-${width}.png`);
    }
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-agent-option]', { hidden: true }); await page.locator('[aria-label="Bỏ chọn tác tử"]').click();
    await page.waitForFunction(() => !document.querySelector('[data-selected-agent]') && !document.querySelector('[data-chat-model-toggle]')?.disabled);
    check('agent_default_chat_restores_model_selector', !await page.$('[data-selected-agent]') && !await page.$eval('[data-chat-model-toggle]', el => el.disabled));
    await page.setViewport({ width: 1440, height: 960 }); await page.click('[data-chat-agents]');
    await page.waitForSelector('[aria-label="Gỡ Trợ lý học tập"]'); await page.click('[aria-label="Gỡ Trợ lý học tập"]');
    await page.waitForFunction(() => document.body.innerText.includes('Đã gỡ'));
    check('agent_remove_uses_membership_version_and_keeps_identity', dispatchMembers[0].status === 'removed' && dispatchMembers[0].version === 2);
    await page.click(`[data-agent-option="${dispatchAgent.id}"]`); await page.waitForSelector('[data-selected-agent]');
    check('agent_can_be_explicitly_reactivated', dispatchMembers[0].status === 'active' && dispatchMembers[0].version === 3);
    check('agent_ui_no_unhandled_errors', result.errors.length === 0 && result.unhandled.length === 0, { errors: result.errors, unhandled: result.unhandled });
    return;
  }
  if (chatCoreOnly) {
    result.scope += ' Current Chat entry points: SSE/citation/edit-error/sidebar/draft, synthetic SSE; not live model quality or server cancellation.';
    await page.waitForSelector('[data-edit-message]');
    await page.click('[data-chat-main] button[aria-label="Nguồn 1"]');
    await page.waitForSelector('[data-reader-pane] .embedded-document-viewer');
    check('chat_citation_opens_reader_beside_chat', !!await page.$('[data-chat-main]'));
    await page.click('button[aria-label="Đóng trình đọc"]');
    await page.locator('[data-chat-input]').fill('Current Chat SSE regression'); await page.click('[data-chat-send]');
    await page.waitForFunction(() => document.querySelector('[data-chat-messages]')?.innerText.includes('Phản hồi SSE kiểm thử'));
    await page.waitForFunction(() => !document.querySelector('[data-chat-input]')?.disabled);
    check('chat_sse_uses_unified_workspace_contract', streamRequests.length === 1 && streamRequests[0].workspace_id === ws && streamRequests[0].execution_mode === 'auto' && streamRequests[0].agent_variant === 'p3' && !('rag_only' in streamRequests[0]));
    check('chat_sse_answer_is_not_duplicated', await page.$eval('[data-chat-messages]', el => el.innerText.split('Phản hồi SSE kiểm thử').length === 2));
    await page.click('[data-edit-message]'); await page.waitForSelector('[data-chat-edit-save]');
    await page.locator('[data-chat-main] textarea').fill('EDIT_FIXTURE_MUST_NOT_REPLACE_OLD_BRANCH');
    await page.click('[data-chat-edit-save]'); await page.waitForFunction(() => !document.querySelector('[data-chat-input]')?.disabled);
    await new Promise(resolve => setTimeout(resolve, 400));
    check('chat_failed_edit_preserves_original_branch', editRequests === 1 && await page.$eval('[data-chat-messages]', el => el.innerText.includes('Tóm tắt học liệu kiểm thử.') && !el.innerText.includes('EDIT_FIXTURE_MUST_NOT_REPLACE_OLD_BRANCH')));
    await page.click(`[data-conversation-menu="${convId}"]`); await page.waitForSelector('[data-conversation-actions]');
    check('chat_menu_is_on_sidebar_not_legacy_dialog', !await page.$('[data-chat-conversations]'));
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-conversation-actions]', { hidden: true });
    await new Promise(resolve => setTimeout(resolve, 250));
    await page.locator('[data-chat-input]').fill('Retained unsent draft');
    check('chat_draft_is_entered_before_navigation', await page.$eval('[data-chat-input]', el => el.value === 'Retained unsent draft'));
    await sidebarRoute('/notebook'); await page.waitForSelector('[data-notebook]'); await sidebarRoute('/chat');
    await page.waitForFunction(() => document.querySelector('#workspace-main')?.dataset.route === '/chat');
    const retainedDraft = await page.$eval('[data-chat-input]', el => el.value);
    check('chat_draft_survives_route_switch', retainedDraft === 'Retained unsent draft', { retainedDraft });
    await page.screenshot({ path: path.join(output, 'chat-core.png') }); result.screenshots.push('chat-core.png');
    check('chat_core_has_no_unhandled_errors', result.errors.length === 0 && result.unhandled.length === 0, { errors: result.errors, unhandled: result.unhandled });
    return;
  }
  if (stateCacheOnly) {
    result.scope += ' Focused state/cache audit with explicit API doubles, real cross-tab StorageEvents and mounted route transitions. Failed requirements are retained; no product code repaired by this run.';
    const modules = async () => page.evaluate(async () => {
      const get = suffix => performance.getEntriesByType('resource').filter(entry => new URL(entry.name).pathname === suffix).at(-1)?.name || suffix;
      const { queryClient } = await import(get('/src/lib/queryClient.ts'));
      return { cacheCount: queryClient.getQueryCache().getAll().length };
    });
    check('state_cache_query_runtime_active', (await modules()).cacheCount > 0);
    await page.locator('[data-chat-input]').fill('Draft retained across routes');
    await sidebarRoute('/learning'); await page.waitForSelector('[data-learning-record=summary]');
    await page.locator('[data-learning-record=summary] .learning-card-open').click();
    await page.waitForFunction(() => new URL(location.href).searchParams.has('artifact'));
    const artifactParam = new URL(page.url()).searchParams.get('artifact');
    const summary = artifacts.find(item => item.id === artifactParam);
    await sidebarRoute('/chat'); await page.waitForSelector('[data-chat-main]');
    check('state_cache_chat_draft_survives_route_switch', await page.$eval('[data-chat-input]', el => el.value === 'Draft retained across routes'));
    summary.title = 'REMOTE_UPDATE_MUST_REVALIDATE';
    await sidebarRoute('/learning');
    await page.waitForFunction(() => document.querySelector('#workspace-main')?.dataset.route === '/learning');
    await new Promise(resolve => setTimeout(resolve, 1800));
    check('state_cache_learning_result_tab_retained', new URL(page.url()).searchParams.get('artifact') === artifactParam);
    check('state_cache_learning_list_revalidates_on_return', await page.$eval('[data-learning-record=summary]', el => el.textContent.includes('REMOTE_UPDATE_MUST_REVALIDATE')));
    await sidebarRoute('/chat');
    const fenced = await page.evaluate(async () => {
      const get = suffix => performance.getEntriesByType('resource').filter(entry => new URL(entry.name).pathname === suffix).at(-1)?.name || suffix;
      const { apiClient } = await import(get('/src/lib/api.ts'));
      const { useAuthStore } = await import(get('/src/lib/authStore.ts'));
      const { queryClient } = await import(get('/src/lib/queryClient.ts'));
      const { globalAbortControllers, useChatStore } = await import(get('/src/stores/chatStore.ts'));
      const { useBubbleStore } = await import(get('/src/stores/bubbleStore.ts'));
      const { useTransformationsStore } = await import(get('/src/stores/transformationsStore.ts'));
      const key = ['messages', 'private-obsolete-probe'];
      queryClient.setQueryData(key, [{ content: 'PRIVATE_OLD_CACHE' }]);
      localStorage.setItem('messages_old_probe', 'PRIVATE_OLD_DISK');
      const controller = new AbortController(); globalAbortControllers.set('probe', controller);
      useChatStore.getState().setSending('probe', true);
      useChatStore.getState().setStream('probe', 'PRIVATE_OLD_STREAM');
      useChatStore.getState().startElapsed('probe');
      useBubbleStore.getState().openBubble({ conversationId: 'probe', workspaceId: 'probe' });
      useTransformationsStore.getState().saveWorkspaceState('probe', { manualText: 'PRIVATE_OLD_STUDIO' });
      const pending = apiClient.request('/api/v1/fixture/session-read', {}, true).then(() => 'published', error => error.name);
      useAuthStore.getState().clearLocalSession();
      const status = await pending;
      return { status, cacheRemoved: queryClient.getQueryState(key) === undefined, diskRemoved: localStorage.getItem('messages_old_probe') === null,
        aborted: controller.signal.aborted && globalAbortControllers.size === 0,
        chatReset: !Object.keys(useChatStore.getState().streamsMap).length && !Object.keys(useChatStore.getState().elapsedStartedAtMap).length,
        bubbleClosed: !useBubbleStore.getState().isOpen,
        studioReset: !Object.keys(useTransformationsStore.getState().workspaceState).length };
    });
    for (const [key, passed] of Object.entries(fenced)) check(`state_cache_logout_${key}`, key === 'status' ? passed === 'AbortError' : passed, fenced);
    await page.waitForFunction(() => location.pathname === '/login');
    check('state_cache_logout_unmounts_private_runtime', !await page.$('[data-chat-main]') && !await page.$('[data-learning-runtime]'));
    await page.evaluate(({ originalProfile, ws }) => {
      localStorage.setItem('accessToken', 'fixture-only-not-a-credential');
      localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: originalProfile, accessToken: 'fixture-only-not-a-credential' }));
      localStorage.setItem('currentWorkspaceId', ws);
    }, { originalProfile, ws });
    await page.goto(origin + '/chat', { waitUntil: 'networkidle2' }); await page.waitForSelector('[data-chat-main]');
    const otherTab = await context.newPage(); await otherTab.setRequestInterception(true);
    otherTab.on('request', request => request.isNavigationRequest() ? request.respond({ status: 200, contentType: 'text/html', body: '<!doctype html><title>Storage event fixture</title>' }) : request.abort());
    await otherTab.goto(origin + '/__state_cache_fixture');
    const initialPrincipal = await page.evaluate(async () => {
      // Reuse Vite's loaded URLs, including its timestamp query. Importing a
      // second bare URL would create an uninstalled auth/cache singleton.
      const get = suffix => performance.getEntriesByType('resource').filter(entry => new URL(entry.name).pathname === suffix)[0]?.name || suffix;
      window.__stateCacheModuleUrls = { auth: get('/src/lib/authStore.ts'), query: get('/src/lib/queryClient.ts') };
      const { queryClient } = await import(window.__stateCacheModuleUrls.query);
      const { useAuthStore } = await import(window.__stateCacheModuleUrls.auth);
      queryClient.setQueryData(['messages', 'cross-tab-private-probe'], [{ content: 'PRIVATE_PRIOR_TAB' }]);
      return useAuthStore.getState().user?.id;
    });
    check('state_cache_cross_tab_probe_uses_mounted_principal', initialPrincipal === uid, { initialPrincipal });
    await otherTab.evaluate(originalProfile => {
      localStorage.setItem('accessToken', 'second-tab-fixture-not-a-credential');
      localStorage.setItem('ocr-ink-auth', JSON.stringify({ user: { ...originalProfile, id: '10000000-0000-4000-8000-000000000002', name: 'Second tab principal' }, accessToken: 'second-tab-fixture-not-a-credential' }));
    }, originalProfile);
    await new Promise(resolve => setTimeout(resolve, 600));
    const switched = await page.evaluate(async uid => {
      const { useAuthStore } = await import(window.__stateCacheModuleUrls.auth);
      const { queryClient } = await import(window.__stateCacheModuleUrls.query);
      return { oldPrincipalStillActive: useAuthStore.getState().user?.id === uid, oldCacheStillPresent: queryClient.getQueryData(['messages', 'cross-tab-private-probe']) !== undefined };
    }, uid);
    check('state_cache_cross_tab_new_login_invalidates_old_principal', !switched.oldPrincipalStillActive && !switched.oldCacheStillPresent, switched);
    check('state_cache_detached_tab_preserves_new_shared_auth', await otherTab.evaluate(() => localStorage.getItem('accessToken') === 'second-tab-fixture-not-a-credential' && JSON.parse(localStorage.getItem('ocr-ink-auth')).accessToken === 'second-tab-fixture-not-a-credential'));
    await page.bringToFront();
    await page.screenshot({ path: path.join(output, 'state-cache-cross-tab.png') }); result.screenshots.push('state-cache-cross-tab.png');
    await otherTab.evaluate(() => localStorage.removeItem('ocr-ink-auth'));
    await page.waitForFunction(() => location.pathname === '/login');
    check('state_cache_cross_tab_logout_is_propagated', !await page.$('[data-chat-main]'));
    await otherTab.close();
    check('state_cache_no_unhandled_browser_errors', result.errors.length === 0 && result.unhandled.length === 0, { errors: result.errors, unhandled: result.unhandled });
    return;
  }
  if (workspaceMenuOnly) {
    result.scope += ' Focused workspace-menu navigation only, API doubles; no real workspace/account mutations.';
    const openMenu = async () => { await page.locator('.workspace-desktop-navigation [role=combobox], .workspace-mobile-navigation [role=combobox]').click(); await page.waitForSelector('[data-workspace-popover]', { visible: true }); };
    check('external_settings_button_removed_without_fake_agent', !await page.$('[data-workspace-menu]') && !await page.$('.workspace-utilities'));
    await openMenu();
    check('workspace_popup_has_manage_and_settings_rows', !!await page.$('[data-workspace-manage]') && !!await page.$('[data-workspace-settings]'));
    check('workspace_popup_removed_old_footer_buttons', await page.$eval('[data-workspace-popover]', el => !el.querySelector('button') && !el.querySelector('.grid-cols-2') && el.querySelectorAll('[data-workspace-choice]').length === 2));
    check('current_workspace_still_checked', await page.$eval(`[data-workspace-choice="${ws}"] .lucide-check`, el => getComputedStyle(el).opacity === '1'));
    await page.screenshot({ path: path.join(output, 'workspace-menu-desktop.png') }); result.screenshots.push('workspace-menu-desktop.png');
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-workspace-popover]', { hidden: true });
    settingsWorkspaces.push(...Array.from({ length: 24 }, (_, index) => ({ ...workspace, id: `long-workspace-${index}`, name: `Workspace kiểm thử ${index + 1}` })));
    await openMenu(); await page.waitForFunction(() => document.querySelectorAll('[data-workspace-choice]').length === 26);
    const settingsTop = await page.$eval('[data-workspace-settings]', el => el.getBoundingClientRect().top);
    await page.hover('[data-workspace-options]'); await page.mouse.wheel({ deltaY: 900 });
    await page.waitForFunction(() => document.querySelector('[data-workspace-options]').scrollTop > 0);
    check('settings_row_stays_fixed_while_workspace_list_scrolls', await page.$eval('[data-workspace-settings]', (el, top) => Math.abs(el.getBoundingClientRect().top - top) < 1, settingsTop));
    check('workspace_actions_are_outside_the_scrolling_list', await page.$eval('[data-workspace-options]', el => !el.contains(document.querySelector('[data-workspace-settings]')) && !el.contains(document.querySelector('[data-workspace-manage]'))));
    await page.screenshot({ path: path.join(output, 'workspace-menu-long-list.png') }); result.screenshots.push('workspace-menu-long-list.png');
    await page.locator('[data-workspace-popover] input').fill('Cài đặt'); await page.keyboard.press('ArrowDown'); await page.keyboard.press('Enter');
    await page.waitForSelector('[data-settings-workspace]'); await page.waitForSelector('[data-workspace-popover]', { hidden: true });
    check('settings_row_supports_keyboard_and_closes_menu', new URL(page.url()).pathname === '/settings');
    await openMenu(); await page.locator('[data-workspace-manage]').click(); await page.waitForSelector('[data-create-workspace]'); await page.waitForSelector('[data-workspace-popover]', { hidden: true });
    check('manage_workspace_row_opens_personal_settings', new URL(page.url()).searchParams.get('section') === 'workspaces');
    await page.setViewport({ width: 390, height: 844 }); await page.locator('.workspace-mobile-menu').click(); await openMenu();
    check('workspace_menu_mobile_fits_viewport', await page.$eval('[data-workspace-popover]', el => { const box = el.getBoundingClientRect(); return box.left >= 0 && box.right <= innerWidth && box.bottom <= innerHeight; }));
    await page.screenshot({ path: path.join(output, 'workspace-menu-mobile.png') }); result.screenshots.push('workspace-menu-mobile.png');
    await page.locator('[data-workspace-settings]').click(); await page.waitForSelector('.workspace-mobile-navigation', { hidden: true });
    check('settings_action_closes_mobile_drawer', new URL(page.url()).pathname === '/settings' && !new URL(page.url()).searchParams.has('section'));
    await page.locator('.workspace-mobile-menu').click(); await openMenu(); await page.locator('[data-workspace-manage]').click(); await page.waitForSelector('.workspace-mobile-navigation', { hidden: true });
    check('same_page_section_navigation_closes_mobile_drawer', new URL(page.url()).searchParams.get('section') === 'workspaces');
    check('workspace_menu_does_not_mutate_data_or_call_admin', settingsWrites.length === 0 && result.unhandled.length === 0, result.unhandled);
    check('workspace_menu_has_no_browser_errors', result.errors.length === 0, result.errors);
    return;
  }
  if (settingsOnly) {
    result.scope += ' Unified personal Settings UI only; provider, workspace and OTP mutations are explicit synthetic doubles. No real mail/OAuth/key/account changes.';
    const open = async section => { await page.goto(`${origin}/settings?section=${section}`, { waitUntil: 'networkidle2' }); await page.waitForSelector(`[data-settings-section="${section}"][aria-current=page]`); };
    const clickText = async (selector, text) => {
      await page.waitForFunction((selector, text) => [...document.querySelectorAll(selector)].some(el => el.textContent.trim() === text), {}, selector, text);
      for (const button of await page.$$(selector)) if ((await button.evaluate(el => el.textContent)).trim() === text) { await button.click(); return; }
      throw new Error('Missing settings command: ' + text);
    };
    const fill = async (selector, value) => { await page.locator(selector).click(); await page.keyboard.down('Control'); await page.keyboard.press('KeyA'); await page.keyboard.up('Control'); await page.keyboard.press('Backspace'); if (value) await page.keyboard.type(value); };
    const capture = async name => { await page.screenshot({ path: path.join(output, name + '.png') }); result.screenshots.push(name + '.png'); };
    if (!settingsUpgradeFast) {
    await open('profile');
    check('settings_header_matches_chat_52px_regular', await page.$eval('.settings-page-header', el => el.offsetHeight === 52 && getComputedStyle(el.querySelector('h1')).fontSize === '14px' && getComputedStyle(el.querySelector('h1')).fontWeight === '400'));
    check('personal_ui_has_no_admin_or_role_label', !await page.$('[data-account-role]') && !await page.$('a[href="/users"]') && !await page.$('a[href="/ai-config"]') && !await page.$('.settings-detail #settings-profile + [data-role]'));
    for (const section of ['profile', 'appearance', 'notifications', 'security', 'workspaces', 'models', 'accounts', 'keys', 'activity', 'archived', 'system']) {
      await page.locator(`[data-settings-section="${section}"]`).click();
      await page.waitForFunction(value => new URL(location.href).searchParams.get('section') === value, {}, section);
      await new Promise(resolve => setTimeout(resolve, 250));
      check(`settings_${section}_has_single_header_no_overflow`, await page.$eval('[data-settings-workspace]', el => el.querySelectorAll('h1').length === 1 && el.scrollWidth <= el.clientWidth + 1));
      await capture(`settings-${section}-desktop`);
    }
    await open('models');
    await page.waitForSelector('[data-ai-model]');
    await fill('input[aria-label="Tìm model..."]', 'unavailable');
    check('model_search_filters_without_changing_model_status', await page.$$eval('[data-ai-model]', nodes => nodes.length === 1 && nodes[0].textContent.includes('Unavailable')));
    await fill('.settings-ai input', 'not-a-model');
    check('model_search_has_empty_state', await page.$$eval('[data-ai-model]', nodes => nodes.length === 0));
    await fill('.settings-ai input', '');
    await page.locator('button[aria-label="Lọc mô hình"]').click();
    await clickText('[data-radix-popper-content-wrapper] button', 'Suy luận');
    check('model_type_filter_uses_real_catalog', await page.$$eval('[data-ai-model]', nodes => nodes.length === 0));
    await page.locator('button[aria-label="Lọc mô hình"]').click(); await clickText('[data-radix-popper-content-wrapper] button', 'Tất cả');
    await page.locator('[data-settings-section=accounts]').click(); await page.waitForSelector('[data-ai-account]');
    await page.locator('[data-ai-account=own-account]').click(); await page.waitForSelector('[role=dialog]');
    check('account_quota_is_accessible_dialog', await page.$eval('[role=dialog]', el => !!el.getAttribute('aria-labelledby') && el.textContent.includes('64%')));
    await page.keyboard.press('Escape'); await page.waitForSelector('[role=dialog]', { hidden: true });
    check('quota_escape_closes_without_mutation', settingsWrites.length === 0);
    await page.focus('[data-ai-account=shared-account] button[title="Đặt mặc định"]'); await page.keyboard.press('Enter');
    await page.waitForFunction(() => !document.querySelector('[data-ai-account=shared-account] button[title="Đặt mặc định"]'));
    check('account_child_keyboard_command_does_not_open_quota', !await page.$('[role=dialog]') && settingsWrites.some(row => row.endpoint.endsWith('/shared-account/default')));
    await page.locator('[data-settings-section=keys]').click(); await page.waitForSelector('[data-api-provider=groq]');
    await page.locator('[data-api-provider=groq] button[aria-label="Cập nhật"]').click();
    await fill('[data-api-provider=groq] input[type=password]', 'fixture-secret-not-real');
    settingsScenario = 'key-save-error'; await clickText('[data-api-provider=groq] button', 'Lưu');
    await page.waitForFunction(() => !document.querySelector('[data-api-provider=groq] button[disabled]'));
    check('failed_key_save_keeps_password_draft', await page.$eval('[data-api-provider=groq] input[type=password]', el => el.value === 'fixture-secret-not-real'));
    settingsScenario = 'normal'; await clickText('[data-api-provider=groq] button', 'Lưu');
    await page.waitForSelector('[data-api-provider=groq] input[type=password]', { hidden: true });
    check('saved_key_is_cleared_and_not_in_browser_storage', await page.evaluate(() => !JSON.stringify({ ...localStorage, ...sessionStorage }).includes('fixture-secret-not-real')));
    await page.locator('[data-api-provider=groq] button[aria-label="Xoá key"]').click(); await page.waitForSelector('[role=alertdialog]');
    const deletesBefore = settingsWrites.filter(row => row.method === 'DELETE').length;
    await clickText('[role=alertdialog] button', 'Huỷ');
    await page.waitForSelector('[role=alertdialog]', { hidden: true });
    check('key_delete_cancel_does_not_mutate', settingsWrites.filter(row => row.method === 'DELETE').length === deletesBefore && settingsKeys.length === 1);
    await page.locator('.settings-ai-panel:not([hidden]) button[aria-label="Chọn provider cho cấu hình mới"]').click();
    await page.waitForSelector('[data-radix-popper-content-wrapper]');
    for (const button of await page.$$('[data-radix-popper-content-wrapper] button')) if ((await button.evaluate(el => el.textContent)).startsWith('Cloudflare')) { await button.click(); break; }
    await page.waitForSelector('[data-api-provider=cloudflare] input[type=password]');
    await fill('[data-api-provider=cloudflare] input[type=password]', 'fixture-cloudflare-not-real');
    check('cloudflare_save_requires_valid_account_id', await page.$eval('[data-api-provider=cloudflare]', el => [...el.querySelectorAll('button')].find(button => button.textContent.trim() === 'Lưu').disabled));
    await fill('[data-api-provider=cloudflare] input[maxlength="32"]', 'a'.repeat(32));
    await clickText('[data-api-provider=cloudflare] button', 'Thêm một API key khác');
    check('provider_editor_keeps_multi_key_support', await page.$$eval('[data-api-provider=cloudflare] input[type=password]', nodes => nodes.length === 2));
    await clickText('[data-api-provider=cloudflare] button', 'Huỷ');
    check('cancel_new_provider_does_not_persist_key', !settingsKeys.some(row => row.provider === 'cloudflare'));
    await page.locator('[data-settings-section=security]').click();
    await clickText('[aria-labelledby=settings-security] button', 'Gửi mã OTP');
    await page.waitForFunction(() => !document.querySelector('[aria-labelledby=settings-security] button[disabled]'));
    check('security_otp_uses_existing_request_path', settingsWrites.some(row => row.endpoint === '/api/v1/auth/otp/request'));
    await open('workspaces'); await page.waitForSelector('[data-workspace-row]');
    check('foreign_workspace_has_switch_and_details_but_no_write_controls', await page.$eval('[data-workspace-row="20000000-0000-4000-8000-000000000002"]', el => el.querySelectorAll('button').length === 2 && !el.querySelector('button[title="Xóa"]') && !el.querySelector('button[title="Đổi tên"]')));
    await page.locator('[data-create-workspace]').click(); await fill('#workspace-name', 'Workspace kiểm thử tạm'); await page.locator('.settings-workspace-editor button[type=submit]').click();
    await page.waitForSelector('[data-workspace-row="20000000-0000-4000-8000-000000000003"]');
    check('personal_workspace_create_uses_non_admin_api', settingsWrites.some(row => row.endpoint === '/api/v1/workspaces' && row.method === 'POST'));
    await page.locator('[data-workspace-row="20000000-0000-4000-8000-000000000003"] button[title="Đổi tên"]').click(); await fill('#workspace-name', 'Workspace đã đổi tên'); await page.locator('.settings-workspace-editor button[type=submit]').click();
    await page.waitForFunction(() => document.querySelector('[data-workspace-row="20000000-0000-4000-8000-000000000003"]')?.textContent.includes('đã đổi tên'));
    check('workspace_rename_updates_list', settingsWorkspaces.some(row => row.name === 'Workspace đã đổi tên'));
    await page.locator('[data-workspace-row="20000000-0000-4000-8000-000000000003"] button[title="Xóa"]').click(); await page.waitForSelector('[role=alertdialog]');
    await clickText('[role=alertdialog] button', 'Hủy');
    await page.waitForSelector('[role=alertdialog]', { hidden: true });
    await page.waitForFunction(() => getComputedStyle(document.body).pointerEvents !== 'none');
    check('workspace_delete_requires_confirmation', settingsWorkspaces.length === 3);
    await page.locator('[data-workspace-row="20000000-0000-4000-8000-000000000003"] button[title="Xóa"]').click();
    await page.waitForSelector('[role=alertdialog]', { visible: true });
    settingsScenario = 'workspace-error'; await clickText('[role=alertdialog] button', 'Xóa');
    await page.waitForFunction(() => [...document.querySelectorAll('[role=alertdialog] button')].every(el => !el.disabled));
    check('workspace_delete_failure_keeps_dialog_and_record', !!await page.$('[role=alertdialog]') && settingsWorkspaces.length === 3);
    settingsScenario = 'normal'; await clickText('[role=alertdialog] button', 'Xóa'); await page.waitForSelector('[role=alertdialog]', { hidden: true });
    check('confirmed_workspace_delete_removes_only_target', settingsWorkspaces.length === 2 && settingsWorkspaces.some(row => row.id === ws));
    for (const [legacy, expected] of [['ai-config', 'models'], ['users', 'workspaces'], ['workspaces', 'workspaces']]) { await page.goto(`${origin}/${legacy}`, { waitUntil: 'networkidle2' }); check(`legacy_${legacy}_redirects_to_personal_settings`, new URL(page.url()).pathname === '/settings' && new URL(page.url()).searchParams.get('section') === expected); }
    settingsRole = 'user'; await open('keys');
    check('ordinary_user_has_same_personal_settings', !!await page.$('[data-api-provider=groq]') && !await page.$('a[href="/users"]'));
    for (const width of [320, 390]) {
      await page.setViewport({ width, height: 844 });
      for (const section of ['profile', 'appearance', 'notifications', 'security', 'workspaces', 'models', 'accounts', 'keys']) {
        await open(section);
        check(`settings_${section}_fits_${width}px`, await page.$eval('.settings-detail', el => { const box = el.getBoundingClientRect(); return box.width >= 280 && box.right <= innerWidth + 1 && el.scrollWidth <= el.clientWidth + 1 && document.documentElement.scrollWidth <= innerWidth; }));
        if (section === 'profile') check(`settings_mobile_navigation_has_no_vertical_scroll_${width}px`, await page.$eval('.settings-navigation', el => el.scrollHeight <= el.clientHeight + 1));
        if (width === 390) await capture(`settings-${section}-mobile`);
      }
    }
    await page.setViewport({ width: 1440, height: 960 }); await open('appearance');
    await page.locator('[data-theme-choice=dark]').click(); await capture('settings-dark');
    check('theme_setting_still_applies', await page.evaluate(() => document.documentElement.classList.contains('dark')));
    await clickText('[aria-labelledby=appearance-title] button', 'English');
    check('language_setting_still_applies', await page.$eval('[data-settings-section=security]', el => el.textContent === 'Security'));
    } else await open('appearance');
    if (settingsUpgradeOnly) {
      await clickText('[aria-labelledby=appearance-title] button', 'Tiếng Việt');
      const select = async (selector, label) => { await page.locator(selector).click(); await clickText('[role=option]', label); };
      await select('#learning-text-size', '16 px'); await select('#learning-line-spacing', 'Thoáng');
      await page.locator('#code-line-numbers').click(); await page.locator('#code-wrap').click();
      check('appearance_preview_updates_before_save', await page.$eval('[data-display-preview]', el => getComputedStyle(el).fontSize === '16px' && getComputedStyle(el).lineHeight === '30.4px') && preferenceWrites.length === 0);
      await page.locator('[data-save-display]').click(); await page.waitForFunction(() => document.querySelector('[data-save-display]').disabled);
      check('appearance_saves_all_display_fields_with_revision', preferenceFixture.revision === 1 && preferenceFixture.display.text_size === 16 && preferenceFixture.display.code_line_numbers && preferenceFixture.display.code_wrap);
      await page.reload({ waitUntil: 'networkidle2' });
      check('appearance_roundtrip_survives_reload', await page.$eval('#learning-text-size', el => el.textContent === '16 px') && await page.$eval('#code-line-numbers', el => el.getAttribute('aria-checked') === 'true'));
      await select('#learning-text-size', '18 px'); settingsScenario = 'preferences-conflict'; await page.locator('[data-save-display]').click();
      await page.waitForFunction(() => !document.querySelector('[data-save-display]').disabled);
      check('appearance_conflict_keeps_unsaved_draft', await page.$eval('#learning-text-size', el => el.textContent === '18 px') && preferenceFixture.display.text_size === 16);
      settingsScenario = 'normal'; await page.locator('.settings-save-row button[aria-label="Hủy"]').click();
      check('appearance_cancel_restores_saved_value', await page.$eval('#learning-text-size', el => el.textContent === '16 px'));
      await capture('settings-appearance-preview');
      await open('notifications'); await page.waitForSelector('#reminder-enabled');
      check('notification_opt_in_defaults_off_without_localstorage_flag', await page.$eval('#reminder-enabled', el => el.getAttribute('aria-checked') === 'false') && reminderSyncs === 0);
      await page.locator('#reminder-enabled').click(); await select('#reminder-hour', '09:00'); await page.locator('#reminder-goals').click();
      await page.locator('#reminder-timezone').fill('Invalid/Timezone'); await page.locator('[data-save-reminders]').click();
      await page.waitForFunction(() => !document.querySelector('[data-save-reminders]').disabled);
      check('invalid_timezone_rejected_without_false_save', await page.$eval('#reminder-timezone', el => el.value === 'Invalid/Timezone') && preferenceFixture.reminders.enabled === false);
      await page.locator('#reminder-timezone').fill('Asia/Bangkok'); await page.locator('[data-save-reminders]').click();
      await page.waitForFunction(() => document.querySelector('[data-save-reminders]').disabled);
      await page.waitForFunction(() => document.querySelector('#reminder-enabled')?.getAttribute('aria-checked') === 'true');
      check('notification_preferences_saved_per_category_and_hour', preferenceFixture.reminders.enabled && preferenceFixture.reminders.hour === 9 && !preferenceFixture.reminders.goals && preferenceFixture.reminders.calendar);
      await page.reload({ waitUntil: 'networkidle2' });
      check('notification_preferences_roundtrip_and_sync', await page.$eval('#reminder-hour', el => el.textContent === '09:00') && reminderSyncs > 0);
      await capture('settings-reminders-enabled');
      await open('workspaces'); await page.locator(`[data-workspace-details="${ws}"]`).click(); await page.waitForSelector('.settings-overview-grid');
      check('workspace_details_come_from_overview', await page.$eval('.settings-overview-grid', el => el.textContent.includes('Học liệu1') && el.textContent.includes('Hội thoại1')));
      await capture('settings-workspace-overview');
      await open('models'); await fill('input[aria-label="Tìm model..."]', ''); await page.waitForSelector('.settings-ai-panel:not([hidden]) .settings-registry-list button', { visible: true });
      const modelButtons = await page.$$('.settings-ai-panel:not([hidden]) .settings-registry-list button'); await modelButtons.at(-1).click();
      check('model_master_detail_switches_without_fake_catalog_metadata', await page.$eval('.settings-registry-detail > div:not([hidden])', el => !!el.querySelector('.settings-model-details') && el.textContent.includes('Unavailable')));
      await capture('settings-model-details');
      await page.locator('.workspace-desktop-navigation [aria-label="Thông báo"]').click(); await page.waitForSelector('[data-notification-inbox] .notification-item');
      check('inbox_is_bounded_and_paginated', await page.$$eval('[data-notification-inbox] .notification-item', els => els.length === 20) && await page.$eval('.notification-footer', el => el.textContent.includes('20/31')));
      await page.locator('.notification-footer button').click(); await page.waitForFunction(() => document.querySelectorAll('.notification-item').length === 31);
      check('inbox_load_more_appends_without_duplicates', await page.$$eval('.notification-item', els => els.length === 31));
      check('healthy_inbox_has_no_permanent_reload', !await page.$('.notification-header button[aria-label="Thử lại"]'));
      await page.keyboard.press('Escape'); await page.waitForSelector('[data-notification-inbox]', { hidden: true });
      settingsScenario = 'inbox-offline'; await page.locator('.workspace-desktop-navigation [aria-label="Thông báo"]').click(); await page.waitForSelector('[data-notification-inbox] [role=alert]');
      check('inbox_failure_preserves_loaded_rows_and_exposes_retry', await page.$$eval('.notification-item', els => els.length === 31));
      settingsScenario = 'normal'; await page.locator('.notification-header button[aria-label="Thử lại"]').click(); await page.waitForSelector('[data-notification-inbox] [role=alert]', { hidden: true });
      await select('.notification-filters [role=combobox]', 'Học tập'); await page.waitForFunction(() => document.querySelectorAll('.notification-item').length === 16);
      check('inbox_filter_uses_server_category_and_actual_total', notificationReads.at(-1).category === 'learning' && await page.$$eval('.notification-item', els => els.every(el => el.dataset.notificationType === 'learning_task')) && await page.$eval('.notification-footer', el => el.textContent.includes('16/16')));
      await page.locator('.notification-summary').click();
      check('inbox_expansion_shows_full_reason_workspace_and_timestamp', await page.$eval('.notification-item', el => el.textContent.includes('Workspace: Không gian kiểm thử FE') && el.querySelector('p').className === '' && el.querySelector('.notification-summary small').textContent.length > 12) && inboxFixture.every(row => !row.is_read));
      settingsScenario = 'read-offline'; await clickText('.notification-actions button', 'Đánh dấu đã đọc'); await page.waitForSelector('[data-notification-inbox] [role=alert]');
      check('failed_mark_read_does_not_fake_success', inboxFixture.every(row => !row.is_read) && !!await page.$('.notification-item.is-unread'));
      settingsScenario = 'normal'; await clickText('.notification-actions button', 'Đánh dấu đã đọc'); await page.waitForSelector('[data-notification-inbox] [role=alert]', { hidden: true });
      check('mark_read_updates_actual_global_counter', inboxFixture.filter(row => row.is_read).length === 1 && await page.$eval('.notification-header small', el => el.textContent.includes('30')));
      await page.locator('.notification-filters input[type=checkbox]').click(); await page.waitForFunction(() => document.querySelectorAll('.notification-item').length === 15);
      check('unread_filter_requeries_instead_of_hiding_loaded_rows_only', notificationReads.at(-1).unread_only === 'true');
      await capture('notification-filtered-desktop');
      await page.locator('.notification-header button[aria-label="Đọc tất cả"]').click(); await page.waitForFunction(() => document.querySelector('.notification-footer')?.textContent === '0/0');
      check('mark_all_read_clears_unread_filter_and_badge', inboxFixture.every(row => row.is_read) && !await page.$('.notification-count'));
      await page.locator('.notification-header button[aria-label="Cấu hình thông báo"]').click(); await page.waitForSelector('[data-notification-settings]');
      check('inbox_settings_link_opens_same_preference_controls', new URL(page.url()).searchParams.get('section') === 'notifications');
      await page.setViewport({ width: 390, height: 844 }); await page.locator('.workspace-mobile-menu').click(); await page.locator('.workspace-mobile-navigation [aria-label="Thông báo"]').click(); await page.waitForSelector('[data-notification-inbox]');
      check('notification_popover_mobile_fits_and_scrolls_inside', await page.$eval('[data-notification-inbox]', el => { const r = el.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight && el.scrollWidth <= el.clientWidth + 1; }));
      await capture('notification-mobile');
      await page.keyboard.press('Escape');
      await page.waitForSelector('[data-notification-inbox]', { hidden: true });
      check('notification_popover_escape_closes', !await page.$('[data-notification-inbox]'));
    }
    check('settings_no_uncaught_errors', result.errors.length === 0, result.errors);
    check('settings_no_admin_or_unhandled_requests', result.unhandled.length === 0, result.unhandled);
    return;
  }
  if (notebookStudyOnly) {
    await page.goto(origin + '/notebook', { waitUntil: 'networkidle2' }); await page.waitForSelector('[data-open-note="11"]');
    await page.locator('[data-open-note="11"]').click(); await page.waitForSelector('[data-note-editor]');
    await page.locator('[data-note-assistant-toggle]').click(); await page.waitForSelector('[data-note-study-task]');
    const types = await page.$$eval('[data-note-study-task]', nodes => nodes.map(el => el.dataset.noteStudyTask));
    check('notebook_offers_all_16_study_tasks', types.length === 16 && new Set(types).size === 16);
    const original = facts.find(item => item.id === 11).content;
    const chooseSetting = async (selector, text) => {
      await page.locator(selector).click(); await page.waitForSelector('[role=option]');
      for (const option of await page.$$('[role=option]')) if ((await option.evaluate(el => el.textContent)).trim() === text) { await option.click(); return; }
      throw new Error(`Missing setting: ${text}`);
    };
    for (const type of types) {
      await page.locator(`[data-note-study-task="${type}"]`).click(); await page.waitForSelector('[data-note-study-config]');
      check(`notebook_${type}_preloads_full_page`, await page.$eval('[data-note-study-source]', el => el.value.trim()) === original.trim());
      check(`notebook_${type}_has_model_and_output_language_settings`, Boolean(await page.$('[data-note-study-model]')) && Boolean(await page.$('[data-note-study-language]')));
      check(`notebook_${type}_uses_full_studio_prompt_template`, await page.$eval('[data-note-study-instruction]', el => el.value.length > 130));
      if (['quiz', 'flashcards'].includes(type)) check(`notebook_${type}_quantity_uses_full_width`, await page.$eval('[data-note-study-count]', el => Math.abs(el.getBoundingClientRect().width - el.parentElement.getBoundingClientRect().width) < 2));
      if (type === 'mock_exam') {
        const setNumber = async (selector, value) => { await page.locator(selector).click(); await page.keyboard.down('Control'); await page.keyboard.press('KeyA'); await page.keyboard.up('Control'); await page.keyboard.type(String(value)); };
        await setNumber('[data-note-study-mcq]', 29); await setNumber('[data-note-study-essay]', 5);
        check('notebook_mock_exam_rejects_total_above_30', await page.$eval('[data-note-study-create]', el => el.disabled));
        await setNumber('[data-note-study-mcq]', 6); await setNumber('[data-note-study-essay]', 3);
        check('notebook_exam_has_two_full_width_count_inputs', await page.$$eval('[data-note-study-mcq], [data-note-study-essay]', nodes => nodes.length === 2 && nodes.every(el => Math.abs(el.getBoundingClientRect().width - el.parentElement.getBoundingClientRect().width) < 2)));
        await page.screenshot({ path: path.join(output, 'notebook-exam-settings.png') }); result.screenshots.push('notebook-exam-settings.png');
      }
      if (type === 'study_guide') {
        await page.locator('[data-note-study-model]').click(); await page.waitForSelector('[role=option]');
        check('notebook_unavailable_model_cannot_be_selected', await page.$$eval('[role=option]', nodes => nodes.some(el => el.getAttribute('aria-disabled') === 'true' && el.textContent.includes('Unavailable'))));
        await page.keyboard.press('Escape');
        await chooseSetting('[data-note-study-model]', 'Fixture model');
        await chooseSetting('[data-note-study-language]', 'English');
        await page.screenshot({ path: path.join(output, 'notebook-study-model-language.png') }); result.screenshots.push('notebook-study-model-language.png');
      }
      if (type === 'compare_sources') {
        check('notebook_compare_needs_two_explicit_documents', await page.$eval('[data-note-study-create]', el => el.disabled));
        for (const checkbox of await page.$$('[data-note-study-config] input[type=checkbox]')) await checkbox.click();
      }
      if (type === 'summary') {
        await chooseSetting('[data-note-study-summary]', 'Chi tiết');
        check('notebook_summary_detail_changes_template', await page.$eval('[data-note-study-instruction]', el => el.value.includes('7-10')));
        noteTaskScenario = 'error'; await page.locator('[data-note-study-create]').click(); await page.waitForSelector('[data-note-study-config] [role=alert]');
        check('notebook_failed_submission_creates_no_fake_card', !await page.$('[data-study-run-card]'));
        noteTaskScenario = 'normal';
      }
      await page.locator('[data-note-study-create]').click(); await page.waitForSelector('[data-note-study-config]', { hidden: true });
      check(`notebook_${type}_creates_durable_run_not_ai_edit`, studyRequests.at(-1).artifact_type === type && studyRequests.at(-1).source_text.trim() === original.trim() && studyRequests.at(-1).workspace_id === ws);
    }
    check('notebook_retry_uses_same_request_id', studyRequests[0].idempotency_key === studyRequests[1].idempotency_key && runs.length === 16);
    const examRequest = studyRequests.find(item => item.artifact_type === 'mock_exam');
    check('notebook_exam_payload_keeps_both_counts_and_total', examRequest.count === 9 && examRequest.multiple_choice_count === 6 && examRequest.essay_count === 3);
    check('notebook_summary_payload_keeps_selected_detail', studyRequests[1].summary_level === 'detailed');
    check('notebook_auto_and_vietnamese_are_explicit_defaults', studyRequests[1].model === undefined && studyRequests[1].output_language === 'vi');
    check('notebook_manual_model_and_english_are_sent_and_retained', studyRequests.slice(2).every(item => item.model === 'fixture-model' && item.output_language === 'en'));
    check('notebook_only_comparison_sends_extra_sources', studyRequests.filter(item => item.artifact_type !== 'compare_sources').every(item => !item.document_ids) && studyRequests.find(item => item.artifact_type === 'compare_sources').document_ids.length === 2);
    check('notebook_tasks_do_not_edit_or_save_page', facts.find(item => item.id === 11).content === original && notePatches.length === 0 && noteAiRequests.length === 0 && noteRequests.length === 0 && streamRequests.length === 0);
    for (const run of runs) { run.status = 'DONE'; run.stage = 'completed'; run.progress = 100; run.result = { kind: run.artifact_type === 'quiz' ? 'quiz' : run.artifact_type === 'flashcards' ? 'flashcards' : 'artifact', output_id: run.artifact_type === 'quiz' ? quizId : run.artifact_type === 'flashcards' ? deckId : artifactId }; }
    runs[0].status = 'ERROR'; runs[1].status = 'CANCELED';
    await page.waitForFunction(() => document.querySelectorAll('[data-study-run-card][data-run-status=DONE]').length === 14 && document.querySelector('[data-study-run-card][data-run-status=ERROR]') && document.querySelector('[data-study-run-card][data-run-status=CANCELED]'));
    check('notebook_run_cards_follow_server_terminal_states', Boolean(await page.$('[data-study-run-card][data-run-status=ERROR]')) && Boolean(await page.$('[data-study-run-card][data-run-status=CANCELED]')));
    await page.locator('[aria-label="Đóng trợ lý"]').click(); await page.waitForSelector('[data-note-companion]', { hidden: true });
    await page.locator('[data-note-assistant-toggle]').click(); await page.waitForFunction(() => document.querySelectorAll('[data-study-run-card]').length === 16);
    check('reopening_companion_restores_page_run_cards_without_recreation', runs.length === 16 && studyRequests.length === 17);
    await page.evaluate(() => document.documentElement.classList.add('dark')); await page.screenshot({ path: path.join(output, 'notebook-study-cards-dark.png') }); result.screenshots.push('notebook-study-cards-dark.png');
    for (const width of [390, 320]) {
      await page.setViewport({ width, height: 844 }); await page.locator('[data-note-study-task=quiz]').click(); await page.waitForSelector('[data-note-study-config]');
      await page.$eval('[data-note-study-config]', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
      const geometry = await page.$eval('[data-note-study-config]', el => { const box = el.getBoundingClientRect(); return { left: box.left, right: box.right, top: box.top, bottom: box.bottom, scrollWidth: el.scrollWidth, clientWidth: el.clientWidth }; });
      check(`notebook_study_config_fits_${width}`, geometry.left >= 0 && geometry.top >= 0 && geometry.right <= width + .5 && geometry.bottom <= 844 + .5 && geometry.scrollWidth <= geometry.clientWidth, geometry);
      await page.screenshot({ path: path.join(output, `notebook-study-config-${width}.png`) }); result.screenshots.push(`notebook-study-config-${width}.png`);
      await page.keyboard.press('Escape');
      check(`notebook_study_cards_fit_${width}`, await page.$eval('[data-note-companion]', el => el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().right <= innerWidth));
      await page.screenshot({ path: path.join(output, `notebook-study-${width}.png`) }); result.screenshots.push(`notebook-study-${width}.png`);
    }
    await page.setViewport({ width: 1440, height: 960 });
    const completed = runs.find(run => run.artifact_type === 'quiz');
    await page.waitForSelector(`[data-study-run-card="${completed.id}"][data-run-status=DONE]`);
    await page.locator(`[data-study-run-card="${completed.id}"] button`).click();
    await page.waitForFunction(id => location.pathname === '/learning' && new URLSearchParams(location.search).get('quiz') === id, {}, quizId);
    check('completed_notebook_card_opens_correct_learning_result', new URL(page.url()).searchParams.get('workspace_id') === ws);
    check('notebook_study_no_browser_exceptions_or_unhandled_api', result.errors.length === 0 && result.unhandled.length === 0, { errors: result.errors, unhandled: result.unhandled });
    return;
  }
  if (learningOnly) {
    quizzes[0].meta = { attempts: [{ score: 3, total: 4, percentage: 99, completed_at: stamp }] };
    Object.assign(decks[0].cards[0], { status: 'review', last_reviewed_at: stamp, next_review_at: stamp });
    const route = async (search = '', surface = '') => { await page.goto(origin + (surface ? `/learning/${surface}` : '/analytics') + search, { waitUntil: 'networkidle2' }); await page.waitForSelector('.learning-hub:not(:has(.learning-loading))'); };
    const shot = async name => { await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name); };
    const showAll = async () => {
      while (await page.$('[data-learning-show-more]')) await page.locator('[data-learning-show-more]').click();
    };
    if (learningProfileOnly) {
      await route('?view=profile'); await page.waitForSelector('[data-learning-profile-topic]');
      check('profile_read_view_has_no_duplicate_add_goal_control', !await page.$('.learning-about-you button, [data-learning-add-goal]') && Boolean(await page.$('[data-learning-profile-settings]')));
      check('profile_evidence_is_compact_without_stacked_stats', !await page.$('[data-learning-profile-topic] dl') && await page.$eval('[data-learning-profile-topic]', el => el.textContent.includes('3 lượt luyện') && el.getBoundingClientRect().height < 145));
      check('profile_items_have_no_separator_lines_and_smaller_titles', await page.$eval('[data-learning-profile-topic]', el => { const css = getComputedStyle(el); return css.borderTopWidth === '0px' && css.borderBottomWidth === '0px' && parseFloat(getComputedStyle(el.querySelector('h4')).fontSize) < parseFloat(getComputedStyle(document.querySelector('#learning-evidence-title')).fontSize) && css.borderRadius === '6px'; }));
      check('profile_goal_details_use_compact_rows', await page.$eval('[data-profile-goal]', el => { const row = el.querySelector('dl > div'); return el.getBoundingClientRect().height < 115 && getComputedStyle(row).display === 'flex' && getComputedStyle(el).borderTopWidth === '0px'; }));
      check('profile_analysis_uses_recorded_topic_not_invented_preferences', await page.$eval('[data-profile-section=analysis]', el => el.textContent.includes('Phân tích dữ liệu') && el.querySelector('[data-profile-assessment=reviewTopic]') && !el.querySelector('[data-profile-assessment=positiveEvidence]')));
      check('profile_analysis_discloses_activity_sources_and_chat_limit', await page.$eval('[data-profile-analysis-sources]', el => !el.open && el.textContent.includes('12 tin') && el.textContent.includes('30 ngày') && el.textContent.includes('tự khai')));
      check('profile_analysis_shows_chat_requests_and_latest_rejection', await page.$eval('[data-profile-chat-requests]', el => el.textContent.includes('Từng bước') && el.textContent.includes('Không ưu tiên: Ví dụ minh họa')));
      check('profile_analysis_has_safe_scoped_chat_and_work_links', await page.$eval('[data-profile-chat-requests] a', (el, values) => el.getAttribute('href') === `/chat?conversation_id=${values.convId}&workspace_id=${values.ws}`, { convId, ws }) && await page.$eval('[data-profile-recent-activity] a', el => el.getAttribute('href').startsWith('/learning?artifact=')));
      await page.locator('[data-profile-analysis-sources] > summary').click();
      check('profile_analysis_basis_expands_on_demand', await page.$eval('[data-profile-analysis-sources]', el => el.open));
      await page.locator('[data-profile-analysis-sources] > summary').click();
      check('profile_analysis_shows_comparable_quiz_trend_not_global_mastery', await page.$eval('[data-profile-quiz-trend]', el => el.textContent.includes('Hai lượt gần nhất cùng Quiz') && el.textContent.includes('40% → 80%')));
      check('profile_analysis_next_step_has_topic_and_time', await page.$eval('[data-profile-next-step]', el => el.textContent.includes('Ôn lại kiến thức') && el.textContent.includes('Phân tích dữ liệu') && el.textContent.includes('20 phút')));
      await page.locator('[data-profile-section=analysis] > summary').click();
      check('profile_analysis_collapses_by_heading', await page.$eval('[data-profile-section=analysis]', el => !el.open && !el.querySelector('.learning-profile-section-body').checkVisibility()));
      await page.focus('[data-profile-section=analysis] > summary'); await page.keyboard.press('Enter');
      check('profile_analysis_reopens_with_keyboard', await page.$eval('[data-profile-section=analysis]', el => el.open && el.querySelector('.learning-profile-section-body').checkVisibility()));
      check('profile_topic_title_comes_from_recorded_concept', await page.$eval('[data-learning-profile-topic] summary', el => el.textContent === 'Phân tích dữ liệu'));
      await page.locator('[data-profile-section=about] > summary').click();
      check('profile_about_heading_collapses_content', await page.$eval('[data-profile-section=about]', el => !el.open && !el.querySelector('.learning-profile-name').checkVisibility()));
      await page.focus('[data-profile-section=about] > summary'); await page.keyboard.press('Enter');
      check('profile_about_heading_expands_with_keyboard', await page.$eval('[data-profile-section=about]', el => el.open && el.querySelector('.learning-profile-name').checkVisibility()));
      await page.locator('[data-learning-profile-topic] > summary').click();
      check('profile_each_topic_collapses_without_hiding_its_title', await page.$eval('[data-learning-profile-topic]', el => !el.open && el.querySelector('summary').checkVisibility() && !el.querySelector('.learning-profile-topic-body').checkVisibility()));
      await page.focus('[data-learning-profile-topic] > summary'); await page.keyboard.press('Space');
      check('profile_each_topic_expands_with_keyboard', await page.$eval('[data-learning-profile-topic]', el => el.open && el.querySelector('.learning-profile-topic-body').checkVisibility()));
      await page.locator('[data-profile-section=evidence] > summary').click();
      check('profile_evidence_group_collapses_all_topics', await page.$eval('[data-profile-section=evidence]', el => !el.open && !el.querySelector('[data-learning-profile-topic]').checkVisibility()));
      await shot('learning-profile-sections-collapsed.png');
      await page.locator('[data-profile-section=evidence] > summary').click();
      check('profile_evidence_group_reopens_recorded_details', await page.$eval('[data-learning-profile-topic]', el => el.open && el.querySelector('.learning-profile-topic-body').checkVisibility()));
      await page.locator('[data-learning-profile-settings]').click(); await page.waitForFunction(() => document.querySelector('[data-goal-title]')?.value === 'Hiểu phân tích dữ liệu');
      check('profile_settings_load_authorized_goal_not_editable_scores', !await page.$('[data-learning-goal-settings] input[name=mastery]') && plannerRequests.some(item => item.method === 'GET' && item.endpoint.includes('/goals/')));
      const fill = async (selector, value) => { await page.locator(selector).click(); await page.keyboard.down('Control'); await page.keyboard.press('KeyA'); await page.keyboard.up('Control'); await page.keyboard.type(value); };
      await fill('[data-goal-title]', 'Mục tiêu đã điều chỉnh'); await fill('[data-goal-minutes]', '45');
      plannerScenario = 'conflict'; await page.locator('[data-goal-save]').click(); await page.waitForSelector('[data-learning-goal-settings] [role=alert]');
      check('profile_conflict_keeps_draft_and_server_value', await page.$eval('[data-goal-title]', el => el.value === 'Mục tiêu đã điều chỉnh') && plannerGoals[0].title === 'Hiểu phân tích dữ liệu');
      plannerScenario = 'normal'; await page.locator('[data-goal-save]').click(); await page.waitForSelector('[data-learning-goal-settings]', { hidden: true });
      await page.waitForFunction(() => document.querySelector('.learning-about-you')?.textContent.includes('Mục tiêu đã điều chỉnh'));
      check('profile_save_uses_versioned_scoped_api', plannerGoals[0].available_minutes_per_day === 45 && plannerRequests.some(item => item.method === 'PUT' && item.payload.revision === stamp && item.workspace === ws));
      await page.locator('[data-learning-profile-settings]').click(); await page.waitForFunction(() => document.querySelector('[data-goal-title]')?.value === 'Mục tiêu đã điều chỉnh');
      await fill('[data-goal-title]', 'Bản sửa chưa lưu');
      page.once('dialog', dialog => dialog.dismiss()); await page.locator('[data-learning-add-goal]').click();
      check('profile_add_goal_preserves_dirty_edit_when_discard_canceled', await page.$eval('[data-goal-title]', el => el.value === 'Bản sửa chưa lưu'));
      page.once('dialog', dialog => dialog.accept()); await page.locator('[data-learning-add-goal]').click();
      await page.waitForFunction(() => document.querySelector('[data-goal-title]')?.value === '');
      check('profile_add_goal_lives_only_in_settings_and_opens_empty_form', !await page.$('[data-learning-add-goal]') && await page.$eval('[data-learning-goal-settings] h3', el => el.textContent === 'Mục tiêu mới'));
      await fill('[data-goal-title]', 'Mục tiêu mới từ cấu hình'); await page.locator('[data-goal-save]').click(); await page.waitForSelector('[data-learning-goal-settings]', { hidden: true });
      await page.waitForFunction(() => document.querySelector('.learning-about-you')?.textContent.includes('Mục tiêu mới từ cấu hình'));
      check('profile_settings_create_goal_without_replacing_previous_goal', plannerGoals.length === 2 && plannerGoals[0].title === 'Mục tiêu đã điều chỉnh' && plannerGoals[1].title === 'Mục tiêu mới từ cấu hình' && !await page.$('[data-learning-add-goal]'));
      check('profile_about_lists_every_goal_not_just_selected_one', await page.$$eval('[data-profile-goal] > summary', nodes => nodes.length === 2 && nodes.some(el => el.textContent.includes('Mục tiêu đã điều chỉnh')) && nodes.some(el => el.textContent.includes('Mục tiêu mới từ cấu hình'))));
      await page.locator('[data-learning-profile-settings]').click(); await page.waitForFunction(() => document.querySelector('[data-goal-title]')?.value === 'Mục tiêu mới từ cấu hình');
      const chooseGoal = async text => { await page.locator('[data-learning-goal-picker]').click(); await page.waitForSelector('[role=option]'); for (const option of await page.$$('[role=option]')) if ((await option.evaluate(el => el.textContent)).trim() === text) { await option.click(); return; } throw new Error('Missing goal option'); };
      await fill('[data-goal-title]', 'Bản nháp mục tiêu thứ hai'); page.once('dialog', dialog => dialog.dismiss()); await chooseGoal('Mục tiêu đã điều chỉnh');
      check('profile_switch_goal_respects_unsaved_draft_cancel', await page.$eval('[data-goal-title]', el => el.value === 'Bản nháp mục tiêu thứ hai'));
      page.once('dialog', dialog => dialog.accept()); await chooseGoal('Mục tiêu đã điều chỉnh'); await page.waitForFunction(() => document.querySelector('[data-goal-title]')?.value === 'Mục tiêu đã điều chỉnh');
      check('profile_settings_can_select_and_load_first_goal', await page.$eval('[data-goal-minutes]', el => el.value === '45'));
      await fill('[data-goal-minutes]', '50'); await page.locator('[data-goal-save]').click(); await page.waitForSelector('[data-learning-goal-settings]', { hidden: true });
      check('profile_editing_first_goal_keeps_second_unchanged', plannerGoals[0].available_minutes_per_day === 50 && plannerGoals[1].title === 'Mục tiêu mới từ cấu hình' && plannerGoals.length === 2);
      await route('?view=profile'); await page.waitForSelector('[data-profile-goal]');
      check('profile_multiple_goals_survive_full_reload', (await page.$$('[data-profile-goal]')).length === 2);
      await page.evaluate(() => document.documentElement.classList.add('dark')); await shot('learning-profile-compact.png');
      for (const width of [390, 320]) {
        await page.setViewport({ width, height: 844 }); await page.locator('[data-learning-profile-settings]').click(); await page.waitForSelector('[data-goal-title]');
        check(`profile_settings_fit_${width}`, await page.$eval('[data-learning-profile]', el => el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().right <= innerWidth));
        await shot(`learning-profile-settings-${width}.png`); await page.locator('[data-learning-profile-settings]').click();
        check(`profile_analysis_fits_${width}`, await page.$eval('[data-profile-section=analysis]', el => el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().right <= innerWidth));
        await page.$eval('[data-profile-section=analysis]', el => el.scrollIntoView({ block: 'start' })); await shot(`learning-profile-analysis-${width}.png`);
      }
      learningScenario = 'analysis-empty'; await route('?view=profile'); await page.waitForSelector('[data-profile-analysis-empty]');
      check('profile_analysis_cold_start_keeps_goal_separate_from_evidence', !await page.$('[data-profile-assessment]') && await page.$eval('[data-profile-analysis-empty]', el => el.textContent.includes('Chưa đủ kết quả')) && Boolean(await page.$('.learning-about-you dl')));
      await shot('learning-profile-analysis-empty.png');
      check('profile_has_no_browser_exceptions_or_unhandled_api', !result.errors.length && !result.unhandled.length, { errors: result.errors, unhandled: result.unhandled });
      return;
    }
    if (learningTabsOnly) {
      await page.goto(origin + '/chat', { waitUntil: 'networkidle2' });
      check('chat_header_has_no_studio_launcher', !await page.$('.chat-session-toolbar [data-open-study]'));
      check('chat_keeps_notebook_memory_search_images', (await page.$$('[data-chat-header-right] button')).length === 5);
      await route(''); await showAll();
      const activePanel = '.learning-detail-scroll:not([hidden])';
      const activeReview = `${activePanel} [data-learning-review]`;
      const waitActive = async key => { await page.waitForFunction(key => document.querySelector(`[data-learning-tab-panel="${key}"]:not([hidden])`) && new URLSearchParams(location.search).get(key.startsWith('artifact-') ? 'artifact' : key.startsWith('deck-') ? 'deck' : 'quiz') === key.slice(key.indexOf('-') + 1), {}, key); };
      const open = async kind => {
        const item = kind === 'quiz' ? quizzes[0] : kind === 'flashcards' ? decks[0] : artifacts.find(item => item.artifact_type === kind);
        const key = `${kind === 'quiz' ? 'quiz' : kind === 'flashcards' ? 'deck' : 'artifact'}-${item.id}`;
        await page.locator(`[data-learning-record="${kind}"] .learning-card-open`).click(); await waitActive(key);
        await page.waitForSelector(`${activePanel} ${['quiz', 'flashcards'].includes(kind) ? '[data-learning-review]' : '.artifact-viewer'}`);
      };
      const select = async key => {
        if (await page.$(`[id="learning-tab-${key}"]`)) await page.locator(`[id="learning-tab-${key}"]`).click();
        else { await page.locator('[data-study-tabs-overflow]').click(); await page.waitForSelector('[data-study-tabs-menu]'); const title = [...artifacts, ...quizzes, ...decks].find(item => key.endsWith(item.id)).title; for (const button of await page.$$('[data-study-tabs-menu] [role=menuitem]')) if ((await button.evaluate(el => el.textContent)).includes(title)) { await button.click(); break; } }
        await waitActive(key);
      };
      check('list_actions_are_sibling_buttons_not_nested', await page.$eval('[data-learning-record=summary]', el => el.querySelector('[data-learning-item-mark]') && el.querySelector('[data-learning-item-download]') && el.querySelector('[data-learning-item-delete]') && !el.querySelector('button button')));
      check('quiz_and_cards_have_no_fake_mark_studied', !await page.$('[data-learning-record=quiz] [data-learning-item-mark], [data-learning-record=flashcards] [data-learning-item-mark]'));
      await open('quiz');
      await page.waitForFunction(() => document.querySelector('.learning-detail-scroll:not([hidden]) [data-learning-review]')?.textContent.includes('Đáp án A'));
      for (const button of await page.$$(`${activeReview} button`)) if ((await button.evaluate(el => el.textContent)).includes('Đáp án A')) { await button.click(); break; }
      await open('flashcards');
      check('two_activities_open_in_one_header_tab_bar', (await page.$$('[data-learning-tab-panel]')).length === 2 && (await page.$$('[data-learning-detail-header] [role=tablist]')).length === 1);
      await select(`quiz-${quizId}`);
      check('switching_tabs_keeps_quiz_answers', await page.$eval(activeReview, el => el.textContent.includes('1/1 đã trả lời')));
      for (const artifact of artifacts) {
        await open(artifact.artifact_type);
        check(`tabs_open_${artifact.artifact_type}_in_shared_pane`, await page.$eval(`${activePanel} [data-learning-artifact]`, (el, id) => el.dataset.learningArtifact === id, artifact.id));
      }
      check('all_sixteen_open_without_duplicate_ids', await page.evaluate(() => { const ids = [...document.querySelectorAll('[id]')].map(el => el.id); return document.querySelectorAll('[data-learning-tab-panel]').length === 16 && new Set(ids).size === ids.length; }));
      check('tabs_header_has_no_duplicate_title_or_actions', !await page.$('[data-learning-detail-header] h2, [data-learning-detail-header] [data-learning-mark-complete], [data-learning-artifact] > header, [data-learning-detail-header] .study-show-studio'));
      check('overflow_menu_prevents_horizontal_header_scroll', await page.$eval('[data-learning-detail-header]', el => el.getBoundingClientRect().height === 52 && el.scrollWidth <= el.clientWidth) && Boolean(await page.$('[data-study-tabs-overflow]')));
      await select(`quiz-${quizId}`);
      check('quiz_draft_survives_opening_all_artifact_types', await page.$eval(activeReview, el => el.textContent.includes('1/1 đã trả lời')));
      const caseItem = artifacts.find(item => item.artifact_type === 'case_study');
      await select(`artifact-${caseItem.id}`);
      await new Promise(resolve => setTimeout(resolve, 250));
      await page.locator(`${activePanel} textarea`).fill('Unsent case analysis retained per tab.');
      check('case_draft_entered_before_switch', await page.$eval(`${activePanel} textarea`, el => el.value.includes('Unsent case analysis')));
      await select(`quiz-${quizId}`); await select(`artifact-${caseItem.id}`);
      check('artifact_draft_survives_tab_switch', await page.$eval(`${activePanel} textarea`, el => el.value.includes('Unsent case analysis')));
      await page.locator('.workspace-desktop-navigation a[href="/notebook"]').click(); await page.waitForFunction(() => location.pathname === '/notebook');
      await page.waitForFunction(() => document.querySelector('[data-learning-runtime]')?.hidden);
      check('learning_runtime_is_hidden_not_destroyed_on_other_route', await page.$eval('[data-learning-runtime]', el => el.hidden && el.querySelectorAll('[data-learning-tab-panel]').length === 16));
      await page.locator('.workspace-desktop-navigation a[href="/learning"]').click(); await waitActive(`artifact-${caseItem.id}`);
      check('returning_to_learning_keeps_tabs_and_unsaved_work', (await page.$$('[data-learning-tab-panel]')).length === 16 && await page.$eval(`${activePanel} textarea`, el => el.value.includes('Unsent case analysis')));
      await select(`quiz-${quizId}`); check('returning_to_learning_keeps_quiz_answer', await page.$eval(activeReview, el => el.textContent.includes('1/1 đã trả lời')));
      const podcast = artifacts.find(item => item.artifact_type === 'audio_script'); await select(`artifact-${podcast.id}`);
      check('podcast_dialogue_heading_matches_player_caption_12px', await page.$$eval(`${activePanel} .artifact-podcast-caption`, nodes => nodes.length === 2 && nodes.every(el => getComputedStyle(el).fontSize === '12px')));
      await select(`artifact-${caseItem.id}`);
      const before = await page.$$eval('[data-learning-tab-panel]', nodes => nodes.length);
      await page.locator('[data-learning-record=case_study] .learning-card-open').click();
      check('reopening_same_item_does_not_duplicate_tab', (await page.$$('[data-learning-tab-panel]')).length === before);
      await page.locator(`[data-close-result="artifact-${caseItem.id}"]`).click();
      await page.waitForFunction(() => document.querySelectorAll('[data-learning-tab-panel]').length === 15);
      check('closing_active_tab_selects_neighbor_without_deleting', (await page.$$('[data-learning-tab-panel]')).length === 15 && artifacts.includes(caseItem) && practiceRequests.every(item => item.method !== 'DELETE'));
      await select(`quiz-${quizId}`);
      await page.locator('[data-learning-record=summary] [data-learning-item-mark]').click();
      await page.waitForFunction(() => document.querySelector('[data-learning-record=summary] [data-learning-item-mark]')?.getAttribute('aria-pressed') === 'true');
      check('list_mark_studied_persists_without_changing_active_tab', artifacts[0].meta.study_status.status === 'completed' && new URL(page.url()).searchParams.get('quiz') === quizId);
      learningScenario = 'save-error'; await page.locator('[data-learning-record=summary] [data-learning-item-mark]').click(); await page.waitForSelector('[data-learning-record=summary] [role=alert]');
      check('list_failed_mark_keeps_server_status', artifacts[0].meta.study_status.status === 'completed'); learningScenario = 'normal';
      const downloaded = page.waitForResponse(response => new URL(response.url()).pathname.endsWith('/download'));
      await page.locator('[data-learning-record=summary] [data-learning-item-download]').click(); await downloaded;
      check('list_download_uses_real_export_api_contract', downloadRequests.some(url => url.includes(artifacts[0].id)) && exportRequests.some(url => url.includes(artifacts[0].id)));
      await page.locator('[data-learning-record=summary] [data-learning-item-notebook]').click();
      await page.waitForFunction(() => document.querySelector('[data-learning-record=summary] [data-learning-item-notebook]')?.getAttribute('aria-label') === 'Đã lưu vào Sổ tay');
      check('list_notebook_save_preserves_output_identity_and_workspace', noteRequests.some(item => item.output_id === artifacts[0].id && item.workspace_id === ws && item.output_kind === 'artifact'));
      await page.locator('[data-learning-record=flashcards] [data-learning-item-download]').click();
      await page.waitForFunction(() => !document.querySelector('[data-learning-record=flashcards] [data-learning-item-download]')?.disabled);
      check('flashcard_json_export_does_not_mark_or_switch_tab', new URL(page.url()).searchParams.get('quiz') === quizId && !await page.$('[data-learning-record=flashcards] [role=alert]'));
      await page.locator('[data-learning-record=flashcards] [data-learning-item-delete]').click(); await page.waitForSelector('[data-learning-delete-confirm]');
      check('delete_waits_for_confirmation', decks.length === 1 && !practiceRequests.some(item => item.method === 'DELETE'));
      await page.keyboard.press('Escape'); check('cancel_delete_keeps_item', decks.length === 1);
      learningScenario = 'delete-error'; await page.locator('[data-learning-record=flashcards] [data-learning-item-delete]').click(); await page.locator('[data-learning-confirm-delete]').click(); await page.waitForSelector('[data-learning-record=flashcards] [role=alert]');
      check('failed_delete_keeps_item_and_tab', decks.length === 1 && Boolean(await page.$(`[data-learning-tab-panel="deck-${deckId}"]`)));
      learningScenario = 'normal'; await page.locator('[data-learning-confirm-delete]').click();
      await page.waitForFunction(() => !document.querySelector('[data-learning-record=flashcards]'));
      check('delete_removes_only_target_item_and_tab', decks.length === 0 && !await page.$(`[data-learning-tab-panel="deck-${deckId}"]`) && Boolean(await page.$(`[data-learning-tab-panel="quiz-${quizId}"]`)));
      await page.evaluate(() => document.documentElement.classList.add('dark')); await shot('learning-multitabs-dark.png');
      await page.locator('[data-learning-create]').click(); await page.waitForSelector('[data-study-result]');
      const firstOutput = await page.$eval('[data-study-result] .min-w-0', el => el.textContent);
      await page.locator('[data-study-result] button.min-w-0').click();
      await page.waitForFunction(() => document.querySelector('[data-learning-detail-header] [role=tab][aria-selected=true]')?.textContent.includes('Quiz'));
      check('studio_output_opens_existing_learning_tabs_not_second_viewer', !await page.$('.learning-workspace [data-study-viewer], .learning-workspace .study-center-host') && (await page.$$('[data-learning-detail-header] [role=tablist]')).length === 1, firstOutput);
      await page.locator('[data-study-dock] button[aria-label="Đóng tác vụ"]').click();
      await page.locator('[data-learning-notebook]').click(); await page.waitForSelector('[data-learning-notebook-panel] [data-notebook-side-editor] .bn-editor');
      check('learning_header_opens_new_notebook_page_inline', Boolean(await page.$('[data-learning-notebook-panel] [data-notebook-side-editor]')) && !await page.$('[data-study-dock], [data-learning-profile], [data-learning-planner]'));
      await page.locator('[data-learning-notebook-panel] button[aria-label="Đóng sổ tay"]').click();
      check('result_header_has_close_all_without_notebook_export', Boolean(await page.$('[data-learning-close-all]')) && !await page.$('[data-learning-save-selection], [data-learning-detail-header] button[aria-label="Chuyển vào Sổ tay"]'));
      await page.locator('[data-learning-notebook]').click(); await page.waitForSelector('[data-learning-notebook-panel] [data-notebook-side-editor] .bn-editor');
      await page.locator('[data-learning-notebook-panel] button[aria-label="Về danh sách, giữ bản nháp"]').click();
      await page.waitForSelector('[data-learning-notebook-panel] .notebook-side-body');
      check('learning_notebook_list_has_no_conversation_recall_control', !await page.$('[data-learning-notebook-panel] .notebook-side-auto') && !await page.$eval('[data-learning-notebook-panel]', el => el.textContent.includes('Gợi nhớ theo hội thoại')));
      await page.locator('[data-learning-notebook-panel] button[aria-label="Đóng sổ tay"]').click();
      check('notebook_header_action_does_not_auto_save_to_database', noteRequests.filter(item => item.output_kind).length === 1 && noteRequests.every(item => !Array.isArray(item)));
      for (const width of [390, 320]) {
        await page.setViewport({ width, height: 844 });
        check(`tabs_fit_mobile_${width}`, await page.$eval('[data-learning-detail-header]', el => el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().right <= innerWidth && el.getBoundingClientRect().height === 52));
        check(`only_active_content_visible_mobile_${width}`, await page.$$eval('[data-learning-tab-panel]', nodes => nodes.filter(el => getComputedStyle(el).display !== 'none').length === 1));
        await shot(`learning-multitabs-${width}.png`);
      }
      await page.setViewport({ width: 1440, height: 960 }); await select(`quiz-${quizId}`);
      await page.focus('[data-learning-detail-header] [role=tab][aria-selected=true]'); await page.keyboard.press('End');
      await page.waitForFunction(() => document.activeElement === document.querySelector('[data-learning-detail-header] [role=tab][aria-selected=true]'));
      check('tab_keyboard_selects_last_and_moves_focus', await page.$eval('[data-learning-detail-header] [role=tab][aria-selected=true]', el => document.activeElement === el));
      const deleteCount = practiceRequests.filter(item => item.method === 'DELETE').length;
      await page.locator('[data-learning-close-all]').click(); await page.waitForFunction(() => !document.querySelector('[data-learning-tab-panel]'));
      check('close_all_restores_empty_work_area_without_deleting_outputs', !['quiz', 'artifact', 'deck'].some(key => new URL(page.url()).searchParams.has(key)) && Boolean(await page.$('.learning-work-empty')) && deleteCount === practiceRequests.filter(item => item.method === 'DELETE').length);
      await page.locator('.workspace-desktop-navigation a[href="/notebook"]').click(); await page.waitForFunction(() => location.pathname === '/notebook');
      await page.locator('.workspace-desktop-navigation a[href="/learning"]').click(); await page.waitForFunction(() => location.pathname === '/learning');
      check('closed_tabs_do_not_reappear_on_return', !await page.$('[data-learning-tab-panel]'));
      await page.evaluate(() => document.documentElement.classList.remove('dark')); await shot('learning-item-actions-light.png');
      check('tabs_no_browser_exceptions_or_unhandled_api', result.errors.length === 0 && result.unhandled.length === 0, { errors: result.errors, unhandled: result.unhandled });
      return;
    }
    if (learningDetailOnly) {
      artifacts.forEach(item => { item.source_chunks = [{ chunk_id: citation.chunk_id, document_id: docId, document_title: 'VISIBLE_SOURCE_SECTION_MUST_BE_HIDDEN', content: 'Source evidence retained in the API fixture.', page: 1 }]; });
      for (const artifact of artifacts) {
        await route(`?artifact=${artifact.id}`); await page.waitForSelector('[data-learning-artifact] .artifact-viewer');
        check(`detail_${artifact.artifact_type}_has_one_header_and_top_action`, await page.$eval('[data-learning-detail-header]', (el, title) => el.querySelector('h2').textContent === title && el.getBoundingClientRect().height === 52 && Boolean(el.querySelector('[data-learning-mark-complete]')), artifact.title) && !await page.$('[data-learning-artifact] > header'));
        check(`detail_${artifact.artifact_type}_hides_source_section_not_source_data`, await page.$eval('[data-learning-artifact]', el => !el.textContent.includes('VISIBLE_SOURCE_SECTION_MUST_BE_HIDDEN')) && artifact.source_chunks.length === 1);
      }
      await route(`?quiz=${quizId}`); await page.waitForSelector('.learning-practice:not([hidden]) #learning-review');
      check('detail_quiz_has_52px_regular_header_without_list_button', await page.$eval('[data-learning-detail-header]', el => el.getBoundingClientRect().height === 52 && getComputedStyle(el.querySelector('h2')).fontSize === '14px' && getComputedStyle(el.querySelector('h2')).fontWeight === '400') && !await page.$eval('[data-learning-back]', el => el.textContent.trim().length > 0));
      check('detail_quiz_is_centered_in_rounded_frame', await page.$eval('#learning-review', el => { const box = el.getBoundingClientRect(), parent = el.closest('.learning-detail-scroll').getBoundingClientRect(); return getComputedStyle(el).borderRadius === '8px' && getComputedStyle(el).borderTopWidth === '1px' && Math.abs((box.left + box.right) / 2 - (parent.left + parent.right) / 2) <= 2 && box.right <= parent.right; }));
      check('detail_quiz_generic_heading_is_not_visible', await page.$eval('#learning-review > div:first-child', el => getComputedStyle(el).display === 'none'));
      await shot('learning-detail-quiz-light.png');
      await page.evaluate(() => document.documentElement.classList.add('dark')); await shot('learning-detail-quiz-dark.png');
      const mindMap = artifacts.find(item => item.artifact_type === 'mind_map');
      await route(`?artifact=${mindMap.id}`); await page.waitForSelector('[data-learning-mark-complete]'); await page.locator('[data-learning-mark-complete]').click(); await page.waitForFunction(() => document.querySelector('[data-learning-mark-complete]')?.getAttribute('aria-pressed') === 'true');
      check('detail_header_action_still_persists_completion', mindMap.meta.study_status.status === 'completed');
      await shot('learning-detail-mindmap-header.png');
      for (const width of [390, 320]) {
        await page.setViewport({ width, height: 844 }); await route(`?artifact=${mindMap.id}`); await page.waitForSelector('[data-learning-mark-complete]');
        check(`detail_artifact_header_and_action_fit_mobile_${width}`, await page.$eval('[data-learning-detail-header]', el => { const button = el.querySelector('[data-learning-mark-complete]').getBoundingClientRect(); return el.getBoundingClientRect().height === 52 && el.scrollWidth <= el.clientWidth && button.right <= innerWidth; })); await shot(`learning-detail-artifact-${width}.png`);
        await page.locator('[data-learning-back]').click(); await page.waitForSelector('[data-learning-exercise-list]', { visible: true }); await page.locator('[data-learning-record=quiz]').click();
        await page.waitForSelector('.learning-practice:not([hidden]) #learning-review');
        check(`detail_quiz_fit_mobile_${width}`, await page.$eval('[data-learning-exercise-detail]', el => el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().right <= innerWidth)); await shot(`learning-detail-quiz-${width}.png`);
      }
      check('detail_no_browser_exceptions_or_unhandled_api', result.errors.length === 0 && result.unhandled.length === 0, { errors: result.errors, unhandled: result.unhandled });
      return;
    }
    await route(''); await showAll();
    check('legacy_analytics_redirects_to_learning', new URL(page.url()).pathname === '/learning');
    check('learning_home_has_calendar_work_controls_not_books_reading', Boolean(await page.$('[data-learning-calendar]')) && Boolean(await page.$('[data-learning-tasks]')) && !await page.$('[data-learning-surface], [data-learning-navigation]'));
    check('learning_home_unifies_activity_list_and_work_area', Boolean(await page.$('[data-learning-exercise-list] .learning-search')) && Boolean(await page.$('[data-learning-exercise-detail]')));
    check('learning_search_and_type_filter_share_one_row', await page.$eval('.learning-record-toolbar', el => { const a = el.querySelector('.learning-search').getBoundingClientRect(), b = el.querySelector('.learning-type-select').getBoundingClientRect(); return Math.abs(a.top - b.top) < 1 && a.right < b.left && el.scrollWidth <= el.clientWidth; }));
    check('learning_split_columns_are_side_by_side', await page.$eval('.learning-exercise-layout', el => { const a = el.children[0].getBoundingClientRect(), b = el.children[1].getBoundingClientRect(); return Math.abs(a.top - b.top) < 1 && a.right <= b.left + 1; }));
    check('learning_hub_replaces_old_dashboard_tabs_and_charts', await page.$eval('.learning-hub', el => !el.querySelector('.learning-tabs, .learning-metrics, .learning-chart') && el.querySelector('h1').textContent === 'Học tập'));
    check('personal_learning_only_actual_quiz_marks_are_scores', await page.$eval('[data-learning-record=quiz]', el => el.textContent.includes('75%') && !el.textContent.includes('99%')));
    check('learning_cards_port_horizontal_identity_layout', await page.$eval('.learning-card', el => getComputedStyle(el).borderRadius === '8px' && getComputedStyle(el).flexDirection === 'row' && getComputedStyle(el.querySelector('.learning-card-title')).fontWeight === '400'));
    await page.evaluate(() => document.querySelector('.learning-body').scrollTop = 0); await shot('learning-hub-light.png');
    await page.evaluate(() => document.documentElement.classList.add('dark')); await shot('learning-all-types-dark.png');
    await route('', 'practice'); await showAll();
    const practiceTypes = await page.$$eval('[data-learning-record]', nodes => nodes.map(node => node.dataset.learningRecord));
    check('personal_learning_preserves_all_16_types', new Set(practiceTypes).size === 16);
    check('generated_artifacts_are_not_claimed_as_mastered', await page.$eval('[data-learning-record=summary]', el => el.textContent.includes('Chưa làm bài') && !el.textContent.includes('100%')));
    await page.locator('.learning-practice-filters button:nth-child(2)').click();
    check('practice_due_filter_shows_only_due_deck', (await page.$$('[data-learning-record]')).length === 1 && Boolean(await page.$('[data-learning-record=flashcards]')));
    await page.locator('.learning-practice-filters button:first-child').click();
    await page.locator('.learning-type-select').click(); await page.waitForSelector('[role=option]');
    const typeOptions = await page.$$eval('[role=listbox] [role=option]', nodes => nodes.map(node => node.textContent));
    check('practice_type_filter_covers_all_sixteen_saved_activity_types', typeOptions.length === 17, typeOptions);
    await page.keyboard.press('Escape');
    await shot('learning-practice-library.png');
    for (const artifact of artifacts) {
      await route(`?view=practice&type=${artifact.artifact_type}&artifact=${artifact.id}`);
      await page.waitForSelector(`[data-learning-artifact="${artifact.id}"] .artifact-viewer`);
      check(`learning_opens_exact_${artifact.artifact_type}_viewer`, await page.$eval('[data-learning-detail-header] h2', (el, title) => el.textContent === title, artifact.title));
    }
    const caseItem = artifacts.find(item => item.artifact_type === 'case_study');
    await route(`?view=practice&type=case_study&artifact=${caseItem.id}`); await page.waitForSelector('[data-learning-artifact] textarea');
    await page.type('[data-learning-artifact] textarea', 'My independent analysis with source evidence.');
    const saveCase = async () => {
      const buttons = await page.$$('[data-learning-artifact] button');
      for (const button of buttons) if ((await button.evaluate(el => el.textContent)).includes('Lưu bài làm')) { await button.click(); return; }
      throw new Error('Case save missing');
    };
    learningScenario = 'save-error'; await saveCase(); await page.waitForSelector('[data-learning-artifact] [role=alert]');
    check('learning_save_error_keeps_the_typed_case_response', await page.$eval('[data-learning-artifact] textarea', el => el.value.includes('independent analysis')) && !caseItem.meta.learning_progress);
    learningScenario = 'normal'; await saveCase();
    await page.waitForFunction(() => !document.querySelector('[data-learning-artifact] [role=alert]'));
    check('learning_case_saves_to_existing_artifact_progress', caseItem.meta.learning_progress.response.includes('independent analysis'));
    await page.locator('[data-learning-mark-complete]').click(); await page.waitForFunction(() => document.querySelector('[data-learning-mark-complete]')?.getAttribute('aria-pressed') === 'true');
    check('learning_manual_confirmation_preserves_saved_response', caseItem.meta.study_status.status === 'completed' && caseItem.meta.learning_progress.response.includes('independent analysis'));
    await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-learning-artifact] textarea');
    check('learning_case_response_and_completion_survive_reload', await page.$eval('[data-learning-artifact] textarea', el => el.value.includes('independent analysis')) && await page.$eval('[data-learning-mark-complete]', el => el.getAttribute('aria-pressed') === 'true'));
    await shot('learning-case-practice.png');
    await route('?view=profile'); await page.waitForSelector('[data-learning-profile]');
    check('learning_profile_contains_personal_goal_and_weak_topic', await page.$eval('[data-learning-profile]', el => el.textContent.includes('Hiểu phân tích dữ liệu') && el.textContent.includes('Nên ôn lại') && !el.textContent.includes('100%')));
    await shot('learning-personal-profile.png');
    learningScenario = 'foreign-profile'; await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('.learning-data-alert');
    check('learning_profile_rejects_foreign_principal_data', !await page.$eval('[data-learning-profile]', el => el.textContent.includes('Hiểu phân tích dữ liệu')));
    learningScenario = 'partial'; await route('', 'practice'); await showAll();
    check('learning_partial_failure_keeps_other_activity_types', Boolean(await page.$('.learning-data-alert')) && Boolean(await page.$('[data-learning-record=summary]')));
    check('learning_failed_quiz_data_never_becomes_a_zero_score', !await page.$('[data-learning-record=quiz]') && !await page.$('.learning-metrics'));
    learningScenario = 'normal';
    for (const width of [390, 320]) { await page.setViewport({ width, height: 844 }); for (const surface of ['', 'practice']) { await route('', surface); check(`learning_${surface || 'home'}_fits_mobile_${width}`, await page.$eval('.learning-hub', el => document.documentElement.scrollWidth <= innerWidth && el.scrollWidth <= el.clientWidth && el.querySelector('header').getBoundingClientRect().height === 52)); } }
    await route('');
    await shot('learning-mobile.png');
    await route('?view=practice'); await showAll();
    check('legacy_activity_link_opens_library_without_generic_chat', await page.$eval('[data-learning-exercise-list]', el => el.textContent.includes('case_study') && !el.textContent.includes('Hội thoại kiểm thử')));
    await route(`?view=practice&type=quiz&quiz=${quizId}`); await page.waitForSelector('#learning-review');
    const clickReview = async text => { for (const button of await page.$$('#learning-review button')) if ((await button.evaluate(el => el.textContent)).includes(text)) { await button.click(); return; } throw new Error(`Missing review control: ${text}`); };
    await clickReview('Đáp án A');
    await page.locator('[data-learning-back]').click();
    await page.locator('[data-learning-record=quiz]').click();
    check('learning_back_to_library_preserves_unsent_answer', await page.$eval('#learning-review', el => el.textContent.includes('1/1 đã trả lời')));
    await clickReview('Chấm điểm');
    await page.waitForFunction(() => document.querySelector('#learning-review')?.textContent.includes('Kết quả lần làm này'));
    check('learning_quiz_submits_answers_not_client_scores', practiceRequests.some(item => item.endpoint.endsWith('/attempt') && item.payload.answers[0] === 0 && item.payload.idempotency_key && !('score' in item.payload)));
    await route(`?view=practice&type=flashcards&deck=${deckId}`); await page.waitForFunction(() => document.querySelector('#learning-review')?.textContent.includes('Mặt trước kiểm thử'));
    await clickReview('Đã thuộc');
    await page.waitForFunction(() => document.querySelector('#learning-review')?.textContent.includes('0 cần ôn ngay'));
    check('learning_cards_still_save_review_schedule', practiceRequests.some(item => item.payload.status === 'known' && item.payload.idempotency_key));
    await page.setViewport({ width: 1440, height: 960 });
    const firstArtifacts = artifacts.slice();
    for (let index = 0; index < 100; index++) artifacts.push({ ...firstArtifacts[0], id: `89000000-0000-4000-8000-${String(index).padStart(12, '0')}`, title: `Older lesson ${index}` });
    await route('', 'practice');
    check('learning_large_library_exposes_paging_not_truncated_totals', await page.$eval('.learning-data-note', el => el.textContent.includes('100/114')));
    check('learning_loaded_count_and_show_more_share_one_row', await page.$eval('.learning-list-footer', el => { const a = el.querySelector('.learning-data-note').getBoundingClientRect(), b = el.querySelector('button').getBoundingClientRect(); return Math.abs((a.top + a.bottom) / 2 - (b.top + b.bottom) / 2) < 1 && el.scrollWidth <= el.clientWidth; }));
    await showAll();
    for (const button of await page.$$('button')) if ((await button.evaluate(el => el.textContent)) === 'Tải bài học cũ hơn') { await button.click(); break; }
    await page.waitForFunction(() => document.querySelector('.learning-data-note')?.textContent.includes('114/114'));
    check('learning_loads_next_artifact_page_with_real_offset', true);
    artifacts.splice(0, artifacts.length, ...firstArtifacts);
    check('learning_does_not_generate_new_ai_tasks_when_practicing', studyRequests.length === 0 && noteAiRequests.length === 0);
    learningScenario = 'empty'; await route('');
    check('learning_empty_home_keeps_planner_controls_without_fake_activity', !await page.$('[data-learning-record]:not([data-learning-record=goal])') && Boolean(await page.$('[data-learning-calendar]')));
    learningScenario = 'normal'; await page.evaluate(() => localStorage.setItem('ocr_ink_language', 'en')); await route('');
    check('learning_hub_english_title_and_navigation_match', await page.$eval('.learning-hub h1', el => el.textContent === 'Learning') && Boolean(await page.$('.workspace-desktop-navigation a[href="/learning"]')));
    await route('', 'practice'); await page.type('.learning-search input', 'no such fixture title');
    check('learning_search_filters_without_new_generation', !await page.$('[data-learning-record]') && await page.$eval('.learning-empty-inline', el => el.textContent.includes('No matching')));
    await page.evaluate(() => localStorage.setItem('ocr_ink_language', 'vi')); await route('');
    await page.locator('.workspace-desktop-navigation .workspace-notification-trigger').click(); await page.waitForSelector('[data-notification-type=learning_goal]');
    check('learning_notifications_have_distinct_review_goal_continue_icons', Boolean(await page.$('[data-notification-type=study_review] .lucide-clock3')) && Boolean(await page.$('[data-notification-type=learning_goal] .lucide-target')) && Boolean(await page.$('[data-notification-type=learning_continue] .lucide-circle-play')));
    check('learning_reminders_are_off_until_user_opts_in', reminderRequests.length === 0);
    await page.evaluate(() => { Date.prototype.getHours = () => 19; });
    const reminderResponse = page.waitForResponse(response => new URL(response.url()).pathname === '/api/v1/notifications/review-reminder' && response.status() === 200);
    await page.locator('[role=switch][aria-label="Nhắc học cá nhân"]').click();
    await page.waitForFunction(() => localStorage.getItem('thedocai:study-reminders:10000000-0000-4000-8000-000000000001') === '1');
    await reminderResponse;
    check('learning_reminders_send_timezone_after_opt_in', reminderRequests.length === 1 && Boolean(reminderRequests[0]));
    await page.locator('[data-notification-type=learning_goal]').click(); await page.waitForSelector('[data-learning-profile]');
    check('learning_goal_notification_opens_personal_profile_and_marks_read', new URL(page.url()).searchParams.get('view') === 'profile' && inboxFixture[1].is_read);
    await page.locator('.workspace-desktop-navigation .workspace-notification-trigger').click(); await page.waitForSelector('[data-notification-type=learning_continue]');
    await page.locator('[data-notification-type=learning_continue]').click(); await page.waitForSelector('[data-learning-artifact] textarea');
    check('learning_continue_notification_opens_exact_saved_activity', new URL(page.url()).searchParams.get('artifact') === caseItem.id);
    await page.locator('.workspace-desktop-navigation .workspace-notification-trigger').click(); await page.waitForSelector('[role=switch]');
    await page.locator('[role=switch][aria-label="Nhắc học cá nhân"]').click();
    check('learning_reminder_opt_out_is_preserved', await page.evaluate(() => localStorage.getItem('thedocai:study-reminders:10000000-0000-4000-8000-000000000001') === '0'));
    await shot('learning-notification-inbox.png');
    await page.keyboard.press('Escape'); await page.evaluate(() => localStorage.setItem('theme', 'dark')); await route('');
    const openPlanner = async mode => { await page.locator(`[data-learning-${mode === 'calendar' ? 'calendar' : 'tasks'}]`).click(); await page.waitForSelector(`[data-learning-planner=${mode}]`); };
    const select = async (label, text) => { await page.locator(`.planner-editor [role=combobox][aria-label="${label}"]`).click(); await page.waitForSelector('[role=option]'); for (const option of await page.$$('[role=option]')) if ((await option.evaluate(el => el.textContent)) === text) { await option.click(); return; } throw new Error('Missing option ' + text); };
    await openPlanner('tasks'); await page.locator('[data-planner-create]').click(); await page.waitForSelector('[data-planner-title]');
    await page.type('[data-planner-title]', 'Ôn dữ liệu cá nhân');
    await page.$eval('.planner-editor input[type=date]', el => { Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(el, '2026-11-04'); el.dispatchEvent(new Event('input', { bubbles: true })); el.dispatchEvent(new Event('change', { bubbles: true })); });
    await page.locator('[data-planner-save]').click(); await page.waitForSelector('[data-learning-task]');
    check('planner_work_is_saved_via_scoped_real_contract', plannerWork[0]?.title === 'Ôn dữ liệu cá nhân' && plannerWork[0]?.due_date === '2026-11-04' && plannerRequests.filter(row => row.method === 'POST' && row.endpoint.endsWith('/tasks')).every(row => row.workspace === ws && row.payload.id));
    await page.locator('.planner-task-title').click(); await page.waitForSelector('[data-planner-title]');
    await page.type('[data-planner-title]', ' sửa');
    plannerScenario = 'conflict'; await page.locator('[data-planner-save]').click(); await page.waitForSelector('.planner-editor [role=alert]');
    check('planner_conflict_preserves_unsaved_input', await page.$eval('[data-planner-title]', el => el.value.endsWith(' sửa')) && plannerWork[0].version === 1);
    plannerScenario = 'normal'; await page.locator('[data-planner-save]').click(); await page.waitForSelector('.planner-editor', { hidden: true });
    await page.locator('.planner-task-title').click(); await select('Trạng thái', 'Đang học'); await page.locator('[data-planner-save]').click(); await page.waitForSelector('.planner-editor', { hidden: true });
    check('planner_status_uses_versioned_persistence', plannerWork[0].status === 'doing' && plannerWork[0].version === 3);
    await page.locator('.planner-status-tabs button:nth-child(2)').click();
    check('planner_header_has_close_only_without_expand_or_mode_switch', await page.$$eval('[data-learning-planner] .planner-header button', nodes => nodes.length === 1));
    await shot('learning-work-board-dark.png');
    await page.locator('[data-learning-calendar]').click(); await page.waitForSelector('[data-learning-planner=calendar]');
    check('planner_panels_are_mutually_exclusive_and_push_chat_style_main', !await page.$('[data-learning-planner=tasks]') && await page.$eval('.learning-workspace', el => el.querySelector('.learning-hub').getBoundingClientRect().right <= el.querySelector('.learning-planner').getBoundingClientRect().left + 1));
    check('planner_panel_fills_content_height', await page.$eval('[data-learning-planner]', el => Math.abs(el.getBoundingClientRect().bottom - document.querySelector('#workspace-main').getBoundingClientRect().bottom) < 2));
    await page.locator('[data-planner-create]').click(); await page.type('[data-planner-title]', 'Buổi ôn tập');
    await select('Lặp lại', 'Mỗi tuần'); await select('Nhắc trong ứng dụng', 'Trước 10 phút');
    await page.locator('[data-planner-save]').click(); await page.waitForSelector('.planner-editor', { hidden: true });
    check('planner_event_recurrence_and_explicit_reminder_are_saved', plannerEvents[0]?.rrule === 'FREQ=WEEKLY' && plannerEvents[0]?.reminders[0] === 10);
    await shot('learning-calendar-dark.png');
    await page.evaluate(() => document.documentElement.classList.remove('dark')); await shot('learning-calendar-light.png');
    await page.locator('[data-study-event]').click(); await page.waitForSelector('[data-planner-title]');
    check('planner_recurring_event_exposes_scope_editor', Boolean(await page.$('.planner-editor [aria-label="Phạm vi thay đổi"]')));
    await page.locator('.planner-editor button[aria-label="Đóng biểu mẫu"]').click(); await page.waitForSelector('.planner-editor', { hidden: true });
    const download = page.waitForResponse(res => new URL(res.url()).pathname.endsWith('/planner/export'));
    await page.locator('[aria-label="Xuất buổi học (.ics)"]').click(); await download;
    check('planner_exports_current_visible_calendar_range', plannerRequests.some(row => row.endpoint.endsWith('/export')));
    await page.locator('[data-planner-create]').click(); await page.type('[data-planner-title]', 'Unsaved session');
    await page.keyboard.press('Escape'); await page.waitForSelector('.planner-confirm');
    check('planner_escape_requires_confirmation_for_unsaved_form', Boolean(await page.$('[data-planner-title]')));
    await page.locator('.planner-confirm button:last-child').click();
    await page.locator('[data-planner-save]').click(); await page.waitForSelector('.planner-editor', { hidden: true });
    plannerScenario = 'offline'; await page.locator('[data-learning-planner] button[aria-label="Làm mới"]').click(); await page.waitForSelector('.planner-error');
    check('planner_network_error_is_visible_not_fake_empty', Boolean(await page.$('.planner-error')));
    plannerScenario = 'normal'; await page.locator('[data-learning-planner] button[aria-label="Làm mới"]').click();
    for (const width of [390, 320]) { await page.setViewport({ width, height: 844 }); await route('?panel=calendar'); check(`planner_calendar_fits_mobile_${width}`, await page.$eval('[data-learning-planner]', el => el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().right <= innerWidth && el.querySelector('header').getBoundingClientRect().height === 52)); await shot(`learning-calendar-mobile-${width}.png`); await route('?panel=tasks'); check(`planner_work_fits_mobile_${width}`, await page.$eval('[data-learning-planner]', el => el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().right <= innerWidth)); }
    await page.setViewport({ width: 1440, height: 960 }); await route('?panel=tasks');
    await page.locator('.planner-status-tabs button:nth-child(2)').click(); await page.locator('.planner-task-title').click(); await page.waitForSelector('[data-planner-title]');
    await page.locator('.planner-editor button[aria-label="Xóa"]').click(); await page.waitForSelector('.planner-confirm');
    check('planner_delete_requires_explicit_confirmation', plannerWork.length === 1);
    await page.locator('.planner-confirm button:first-of-type').click(); await page.waitForSelector('.planner-editor', { hidden: true });
    check('planner_work_delete_is_persisted', plannerWork.length === 0);
    await route('?view=profile');
    check('learning_profile_is_a_docked_about_you_panel_not_popover', await page.$eval('[data-learning-profile]', el => el.tagName === 'ASIDE' && !el.closest('[data-radix-popper-content-wrapper]') && el.textContent.includes('Về bạn') && el.textContent.includes('Thời gian có thể học')));
    check('learning_profile_separates_goal_from_observed_evidence', Boolean(await page.$('.learning-about-you dl')) && Boolean(await page.$('.learning-profile-evidence dl')));
    check('learning_profile_header_matches_chat', await page.$eval('[data-learning-profile] header', el => el.getBoundingClientRect().height === 52 && getComputedStyle(el.querySelector('h2')).fontSize === '14px' && getComputedStyle(el.querySelector('h2')).fontWeight === '400'));
    await shot('learning-profile-docked-dark.png');
    await page.locator('[data-learning-create]').click(); await page.waitForSelector('[data-study-dock] [data-study-action=quiz]');
    check('learning_create_opens_studio_without_navigation_or_profile_overlap', new URL(page.url()).pathname === '/learning' && !await page.$('[data-learning-profile], [data-learning-planner]') && (await page.$$('[data-study-dock] [data-study-action]')).length === 16);
    check('learning_studio_header_and_width_match_chat', await page.$eval('.learning-studio-dock', el => el.getBoundingClientRect().width === 350 && el.querySelector('header').getBoundingClientRect().height === 52));
    await shot('learning-studio-inline.png');
    await page.locator('[data-study-action=quiz]').click(); await page.waitForSelector('[data-study-config]');
    check('learning_create_uses_existing_study_configuration', Boolean(await page.$('[data-study-model]')) && new URL(page.url()).pathname === '/learning');
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-study-config]', { hidden: true });
    await page.waitForSelector('[data-study-result] button.min-w-0');
    await page.locator('[data-study-result] button.min-w-0').click(); await page.waitForSelector('[data-study-viewer]');
    check('learning_studio_result_opens_in_page_with_learning_return_tab', new URL(page.url()).pathname === '/learning' && await page.$eval('#learning-study-tab', el => el.textContent === 'Học tập' && el.getAttribute('aria-controls') === 'learning-study-panel'));
    await page.locator('#learning-study-tab').click(); await page.waitForSelector('.learning-content:not([hidden])');
    check('learning_studio_returns_to_learning_without_losing_tabs', Boolean(await page.$('.study-result-tabs [data-close-result]')));
    await page.locator('[data-learning-calendar]').click(); await page.waitForSelector('[data-learning-planner=calendar]');
    check('learning_calendar_closes_studio_without_leaving_page', !await page.$('.learning-studio-dock') && new URL(page.url()).pathname === '/learning');
    for (const width of [390, 320]) {
      await page.setViewport({ width, height: 844 }); await route('?view=profile');
      check(`learning_profile_fits_mobile_${width}`, await page.$eval('[data-learning-profile]', el => el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().right <= innerWidth && el.querySelector('header').getBoundingClientRect().height === 52));
      await shot(`learning-profile-mobile-${width}.png`);
      await route('?study=1'); await page.waitForSelector('[data-study-action=quiz]');
      check(`learning_studio_fits_mobile_${width}_without_dim_overlay`, await page.$eval('.learning-studio-dock', el => el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().right <= innerWidth && !document.querySelector('[data-radix-dialog-overlay]')));
      await shot(`learning-studio-mobile-${width}.png`);
      await page.locator('[data-study-dock] button[aria-label="Đóng tác vụ"]').click(); await page.waitForSelector('[data-study-dock]', { hidden: true });
      check(`learning_studio_close_stays_on_learning_${width}`, new URL(page.url()).pathname === '/learning');
    }
    check('learning_no_unhandled_browser_errors', result.errors.length === 0, result.errors);
    check('learning_no_unhandled_api_requests', result.unhandled.length === 0, result.unhandled);
    return;
  }
  if (notebookPanelOnly) {
    const wait = () => new Promise(resolve => setTimeout(resolve, 450));
    const shot = async name => { await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name); };
    const fill = async (selector, value) => { await page.locator(selector).click(); await page.keyboard.down('Control'); await page.keyboard.press('a'); await page.keyboard.up('Control'); await page.keyboard.press('Backspace'); await page.keyboard.type(value); };
    const editorLayout = async label => {
      const geometry = await page.$eval('[data-notebook-side-editor]', el => {
        const title = el.querySelector('[data-note-title]').getBoundingClientRect();
        const body = el.querySelector('.bn-editor').getBoundingClientRect();
        const note = el.querySelector('[data-tutor-note]').getBoundingClientRect();
        return { titleLeft: title.left, bodyLeft: body.left, titleRight: title.right, bodyRight: body.right, left: body.left - note.left, right: note.right - body.right, width: el.clientWidth, scroll: el.scrollWidth };
      });
      check(`notebook_${label}_writing_column_is_centered`, Math.abs(geometry.left - geometry.right) <= 1 && Math.abs(geometry.titleLeft - geometry.bodyLeft) <= 1 && Math.abs(geometry.titleRight - geometry.bodyRight) <= 1, geometry);
      check(`notebook_${label}_long_words_do_not_widen_editor`, geometry.scroll <= geometry.width + 1, geometry);
      await page.hover('[data-notebook-side-editor] .bn-block-content');
      await page.waitForSelector('[data-notebook-side-editor] [data-note-add-block]', { visible: true });
      const handles = await page.$eval('[data-note-block-handles]', el => {
        const panel = el.closest('[data-notebook-side-editor]').getBoundingClientRect();
        return [...el.querySelectorAll('button')].every(button => { const r = button.getBoundingClientRect(); return r.left >= panel.left && r.right <= panel.right && r.width >= 24 && document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)?.closest('button') === button; });
      });
      check(`notebook_${label}_plus_and_grip_are_visible_and_clickable`, handles);
      await page.locator('[data-note-add-block]').click();
      await page.waitForSelector('[data-note-insert-menu] [role=option]');
      check(`notebook_${label}_plus_opens_insert_menu`, Boolean(await page.$('[data-note-insert-menu]')));
      await page.keyboard.press('Escape'); await page.waitForSelector('[data-note-insert-menu]', { hidden: true });
    };
    await page.locator('[data-chat-notebook]').click();
    await page.waitForSelector('[data-notebook-side-note="652"]');
    check('notebook_header_button_opens_panel_without_leaving_chat', new URL(page.url()).pathname === '/chat' && Boolean(await page.$('[data-chat-panel=notebook]')));
    check('notebook_recall_tracks_latest_user_message', notebookPanelRequests.some(r => r.endpoint.endsWith('/recall') && r.payload.query === messages[0].content && r.type === 'study'));
    check('notebook_panel_never_displays_long_term_facts', !await page.$eval('[data-chat-panel=notebook]', el => el.textContent.includes('LONG_TERM_PRIVATE_NOT_A_NOTE')));
    check('notebook_panel_compact_chrome', await page.$eval('[data-chat-panel=notebook]', el => el.closest('[data-chat-details]').getBoundingClientRect().width === 350 && el.querySelector('header').getBoundingClientRect().height === 52 && getComputedStyle(el.querySelector('h3')).fontSize === '14px'));
    await page.evaluate(() => document.documentElement.classList.add('dark')); await shot('notebook-panel-recalled-dark.png');
    await page.evaluate(() => document.documentElement.classList.remove('dark')); await shot('notebook-panel-recalled-light.png');
    await page.locator('[data-notebook-side-note="652"]').click(); await page.waitForSelector('[data-notebook-side-preview]');
    check('notebook_read_only_preview_does_not_write', !notebookPanelRequests.some(r => r.method !== 'GET' && !r.endpoint.endsWith('/recall')) && await page.$eval('[data-notebook-side-preview]', el => el.textContent.includes('Python 52')));
    await page.locator('[aria-label="Về danh sách ghi chú"]').click();
    await fill('.notebook-side-search input', 'không tồn tại'); await wait();
    check('notebook_empty_recall_is_explicit', await page.$eval('.notebook-side-empty', el => el.textContent.includes('Không có ghi chú liên quan')));
    notebookPanelScenario = 'error'; await fill('.notebook-side-search input', 'lỗi truy vấn');
    await page.waitForSelector('.notebook-side-status[role=alert]');
    check('notebook_recall_error_not_fake_empty', !await page.$('.notebook-side-empty'));
    notebookPanelScenario = 'normal'; await page.locator('.notebook-side-status button').click(); await page.waitForSelector('[data-notebook-side-note="652"]');
    check('notebook_retry_recovers', !await page.$('.notebook-side-status[role=alert]'));
    await fill('.notebook-side-search input', ''); await page.locator('.notebook-side-auto input').click();
    await page.waitForFunction(() => document.querySelectorAll('[data-notebook-side-note]').length === 50);
    check('notebook_no_query_lists_saved_not_recalled', await page.$eval('.notebook-side-list-heading', el => el.textContent.includes('Ghi chú đã lưu')));
    await page.locator('.notebook-side-load').click();
    await page.waitForFunction(() => document.querySelectorAll('[data-notebook-side-note]').length === 55);
    check('notebook_load_more_paginates_with_offset', notebookPanelRequests.some(r => r.offset === '50'));
    await page.locator('[data-answer-to-notebook]').click();
    await page.waitForSelector('[data-notebook-side-editor] [contenteditable=true]');
    const answerDraftKey = `thedocai:notebook-chat-draft:v1:${uid}:${ws}`;
    check('notebook_answer_pencil_opens_exact_unsaved_answer', await page.evaluate(key => sessionStorage.getItem(key), answerDraftKey) === messages[1].content && new URL(page.url()).pathname === '/chat' && !notebookPanelRequests.some(r => r.method === 'POST' && !r.endpoint.endsWith('/recall')));
    await page.locator('[data-answer-to-notebook]').click(); await page.waitForSelector('[data-notebook-replace-confirm]');
    check('notebook_answer_never_silently_overwrites_existing_draft', await page.evaluate(key => sessionStorage.getItem(key), answerDraftKey) === messages[1].content);
    await page.locator('[data-notebook-replace-confirm] button').click();
    await page.waitForSelector('[data-notebook-replace-confirm]', { hidden: true });
    check('notebook_keep_draft_cancels_answer_transfer', await page.evaluate(key => sessionStorage.getItem(key), answerDraftKey) === messages[1].content);
    await fill('[data-notebook-side-editor] [data-note-title]', 'Existing draft');
    await page.locator('[data-answer-to-notebook]').click(); await page.waitForSelector('[data-notebook-replace-confirm]');
    await page.locator('[data-notebook-replace-answer]').click(); await page.waitForSelector('[data-notebook-replace-confirm]', { hidden: true });
    await page.waitForFunction((key, expected) => sessionStorage.getItem(key) === expected, {}, answerDraftKey, messages[1].content);
    check('notebook_confirmed_transfer_replaces_not_appends_answer', await page.$eval('[data-notebook-side-editor]', el => !el.textContent.includes('Existing draft')));
    await page.locator('[aria-label="Bỏ bản nháp"]').click(); await page.waitForSelector('.notebook-side-discard');
    await page.locator('.notebook-side-discard button').click(); await page.waitForFunction(() => !document.querySelector('[data-notebook-side-editor]'));
    await page.locator('[data-notebook-side-new]').click(); await page.waitForSelector('[data-notebook-side-editor] [contenteditable=true]');
    check('notebook_new_is_inline_and_unsaved', new URL(page.url()).pathname === '/chat' && await page.$eval('[data-notebook-side-save]', el => el.disabled));
    await page.type('[data-notebook-side-editor] [data-note-title]', 'Ghi chú ngay trong Chat');
    await page.locator('[data-notebook-side-editor] [contenteditable=true]').click(); await page.keyboard.type('Nội dung tự viết và lưu khi cần.');
    await page.keyboard.type(' ' + 'f'.repeat(240));
    await editorLayout('desktop');
    await page.locator('[data-notebook-side-editor] .bn-inline-content').click(); await page.keyboard.press('End');
    await page.keyboard.press('End'); await page.keyboard.press('Enter'); await page.keyboard.type('/');
    await page.waitForSelector('[data-note-insert-menu] [role=option]');
    check('notebook_compact_insert_menu_is_portalled_not_clipped', await page.$eval('[data-note-insert-menu]', el => { const r = el.getBoundingClientRect(); return el.dataset.compact === 'true' && !el.closest('[data-notebook-side-editor]') && !el.querySelector('.note-insert-preview') && r.width <= 304 && r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight; }));
    await page.hover('#bn-suggestion-menu-item-2');
    check('notebook_compact_hover_never_opens_right_preview', !await page.$('.note-insert-preview') && await page.$eval('#bn-suggestion-menu-item-2', el => el.getAttribute('aria-selected') === 'true'));
    await shot('notebook-panel-insert-menu.png');
    await page.locator('[data-note-insert-menu] [role=option]').click();
    await page.waitForSelector('[data-note-insert-menu]', { hidden: true });
    check('notebook_compact_menu_applies_real_block', Boolean(await page.$('[data-notebook-side-editor] [data-content-type=heading]')));
    await page.waitForFunction(() => !document.querySelector('[data-notebook-side-save]').disabled);
    await shot('notebook-panel-inline-editor.png');
    await page.locator('[data-chat-memory]').click(); await page.waitForSelector('[data-chat-panel=memory]');
    check('notebook_memory_panels_are_exclusive', !await page.$('[data-chat-panel=notebook]'));
    await page.locator('[data-chat-notebook]').click(); await page.waitForSelector('[data-notebook-side-editor] [contenteditable=true]');
    check('notebook_draft_survives_panel_switch', await page.$eval('[data-notebook-side-editor]', el => el.textContent.includes('Nội dung tự viết')) && await page.$eval('[data-note-title]', el => el.value.includes('Ghi chú ngay trong Chat')));
    notebookPanelScenario = 'duplicate'; await page.locator('[data-notebook-side-save]').click(); await page.waitForSelector('.notebook-side-save-error');
    check('notebook_empty_id_response_keeps_draft', Boolean(await page.$('[data-notebook-side-editor]')) && !await page.$('[data-notebook-side-preview]'));
    notebookPanelScenario = 'normal'; await page.locator('[data-notebook-side-save]').click(); await page.waitForSelector('[data-notebook-side-preview]');
    const added = facts.find(f => f.content.includes('Ghi chú ngay trong Chat'));
    check('notebook_inline_save_uses_study_note_contract', added?.memory_type === 'study' && added.source_type === 'study_note' && added.importance_score === 1 && added.content.includes('Nội dung tự viết'));
    const draftKey = `thedocai:notebook-chat-draft:v1:${uid}:${ws}`;
    check('notebook_success_clears_only_submitted_draft', await page.evaluate(key => !sessionStorage.getItem(key), draftKey));
    await page.locator('[aria-label="Về danh sách ghi chú"]').click();
    await page.locator('[data-notebook-side-note="652"]').click(); await page.waitForSelector('[data-notebook-side-preview]');
    facts[51].content = '# Trang được cập nhật mới\n\nNội dung mới trên máy chủ.';
    await page.locator('[data-notebook-open-page]').click(); await page.waitForSelector('[data-note-page] [data-note-title]');
    check('notebook_open_page_resolves_exact_fresh_id_beyond_first_page', await page.$eval('[data-note-title]', el => el.value === 'Trang được cập nhật mới'));
    check('notebook_navigation_and_open_do_not_write_content', !notebookPanelRequests.some(r => r.endpoint.endsWith('/content')));
    await page.goto(origin + '/chat', { waitUntil: 'networkidle2' }); await page.locator('[data-chat-notebook]').click(); await page.waitForSelector('[data-notebook-side-note="652"]');
    await page.locator('[data-chat-images]').click(); await page.waitForFunction(() => !document.querySelector('[data-chat-panel=notebook]'));
    check('notebook_files_panels_are_exclusive', Boolean(await page.$('[data-chat-panel=files]')));
    await page.locator('[data-chat-notebook]').click(); await page.waitForSelector('[data-chat-panel=notebook]');
    await page.locator('[data-chat-search]').click(); await page.waitForFunction(() => !document.querySelector('[data-chat-panel=notebook]'));
    check('notebook_search_panels_are_exclusive', Boolean(await page.$('[data-chat-panel=search]')));
    await page.locator('[data-chat-notebook]').click(); await page.waitForSelector('[data-chat-panel=notebook]');
    await page.locator('.chat-session-toolbar [data-open-study]').click(); await page.waitForFunction(() => !document.querySelector('[data-chat-panel=notebook]'));
    check('notebook_studio_panels_are_exclusive', new URL(page.url()).searchParams.get('study') === '1');
    await page.locator('[data-chat-notebook]').click(); await page.waitForSelector('[data-chat-panel=notebook]');
    check('notebook_opening_from_studio_keeps_chat_route_and_closes_studio', new URL(page.url()).searchParams.get('study') !== '1');
    await page.setViewport({ width: 390, height: 844 }); await wait();
    if (!await page.$('[data-chat-panel=notebook]')) await page.locator('[data-chat-notebook]').click();
    await page.$eval('[data-chat-details]', async el => { await Promise.all(el.getAnimations({ subtree: true }).filter(a => a.effect?.getTiming().iterations !== Infinity).map(a => a.finished.catch(() => {}))); });
    check('notebook_mobile_panel_fits_without_dimming', await page.$eval('[data-chat-panel=notebook]', el => { const r = el.getBoundingClientRect(); return r.left >= -1 && r.right <= innerWidth + 1 && document.documentElement.scrollWidth <= innerWidth && !document.querySelector('[data-radix-dialog-overlay]'); }));
    await shot('notebook-panel-mobile.png');
    await page.locator('[data-notebook-side-new]').click(); await page.waitForSelector('[data-notebook-side-editor] [contenteditable=true]');
    await page.type('[data-notebook-side-editor] [data-note-title]', 'Bản nháp mobile');
    await page.locator('[data-notebook-side-editor] [contenteditable=true]').click(); await page.keyboard.type('Ghi chú mobile.');
    await page.keyboard.type(' ' + 'f'.repeat(240));
    await editorLayout('mobile');
    await page.locator('[data-notebook-side-editor] .bn-inline-content').click(); await page.keyboard.press('End');
    await page.keyboard.press('End'); await page.keyboard.press('Enter'); await page.keyboard.type('/');
    await page.waitForSelector('[data-note-insert-menu] [role=option]');
    check('notebook_mobile_compact_insert_menu_fits', await page.$eval('[data-note-insert-menu]', el => { const r = el.getBoundingClientRect(); return r.width <= 304 && r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight && r.top >= 0; }));
    check('notebook_mobile_compact_has_no_right_preview', !await page.$('.note-insert-preview'));
    await shot('notebook-panel-mobile-insert-menu.png');
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-note-insert-menu]', { hidden: true });
    check('notebook_escape_closes_insert_menu_not_mobile_panel', Boolean(await page.$('[data-notebook-side-editor]')));
    check('notebook_mobile_editor_and_save_fit', await page.$eval('[data-notebook-side-editor]', el => el.scrollWidth <= el.clientWidth + 1) && await page.$eval('[data-notebook-side-save]', el => el.getBoundingClientRect().bottom <= innerHeight));
    await shot('notebook-panel-mobile-editor.png');
    await page.locator('[aria-label="Bỏ bản nháp"]').click(); await page.waitForSelector('.notebook-side-discard');
    check('notebook_discard_requires_confirmation', Boolean(await page.$('[data-notebook-side-editor]')));
    await page.locator('.notebook-side-discard button').click(); await page.waitForFunction(() => !document.querySelector('[data-notebook-side-editor]'));
    check('notebook_discard_does_not_persist_note', !facts.some(f => f.content.includes('Bản nháp mobile')));
    await page.locator('[aria-label="Đóng sổ tay"]').click(); await page.waitForFunction(() => !document.querySelector('[data-chat-panel=notebook]'));
    check('notebook_close_works', !await page.$('[data-chat-panel=notebook]'));
    check('notebook_all_requests_have_current_workspace', notebookPanelRequests.every(r => r.workspace === ws));
    check('notebook_reads_only_study_type_outside_other_panel', notebookPanelRequests.filter(r => r.endpoint.endsWith(`/facts/${uid}`) || r.endpoint.endsWith('/recall')).every(r => r.method === 'POST' && !r.endpoint.endsWith('/recall') || r.type === 'study' || r.type === 'memory'));
    check('notebook_no_uncaught_browser_errors', result.errors.length === 0, result.errors);
    check('notebook_no_unhandled_fixture_requests', result.unhandled.length === 0, result.unhandled);
    return;
  }
  if (memoryOnly) {
    const shot = async name => { await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name); };
    const wait = () => new Promise(resolve => setTimeout(resolve, 450));
    const fill = async (selector, value) => { await page.locator(selector).click(); await page.keyboard.down('Control'); await page.keyboard.press('a'); await page.keyboard.up('Control'); await page.keyboard.type(value); };
    await page.locator('[data-chat-memory]').click();
    await page.waitForSelector('.memory-recalled');
    await page.waitForFunction(() => document.querySelector('[data-memory-pending-button]')?.textContent === '2');
    check('memory_defaults_to_recall_without_tab_bar', !await page.$('[data-chat-panel="memory"] [role=tab]') && !await page.$('[data-memory-graph]') && !await page.$('[data-memory-saved]') && await page.$eval('[data-memory-config]', el => el.getAttribute('aria-pressed') === 'false'));
    check('memory_pending_is_a_badged_popover_button', !await page.$('[data-memory-pending]') && await page.$eval('[data-memory-pending-button]', el => el.textContent === '2'));
    await page.locator('.memory-auto input').click(); await page.waitForSelector('[data-memory-recent] [data-memory-fact]');
    check('memory_without_query_shows_recent_not_fake_recall', (await page.$$('[data-memory-recent] [data-memory-fact]')).length === 3 && !await page.$('[data-memory-recent] .memory-match') && !await page.$('[data-memory-recent] .memory-fact-more'));
    await page.locator('.memory-auto input').click();
    await fill('.memory-search input', 'Python'); await page.waitForSelector('.memory-recalled [data-memory-fact]');
    check('memory_recalled_facts_are_primary_and_uncluttered', !await page.$('.memory-recalled .memory-fact-more') && !await page.$('[data-memory-candidate]'));
    await page.waitForSelector('[data-memory-query]');
    check('memory_recall_shows_current_query_without_notebook', await page.$eval('[data-memory-query]', el => el.textContent.includes('Python')) && !await page.$('[data-memory-notebook-recalled]'));
    check('memory_recall_has_no_interior_horizontal_dividers', await page.$eval('[data-chat-panel=memory]', el => ['.memory-view-heading', '.memory-toolbar', '.memory-query-context', '.memory-recalled'].every(selector => { const style = getComputedStyle(el.querySelector(selector)); return style.borderTopWidth === '0px' && style.borderBottomWidth === '0px'; })));
    const geometry = await page.$eval('[data-chat-panel="memory"]', el => { const h = el.querySelector('header'), title = h.querySelector('h3'); return { width: el.closest('[data-chat-details]').getBoundingClientRect().width, height: h.getBoundingClientRect().height, font: getComputedStyle(title).fontSize, weight: getComputedStyle(title).fontWeight }; });
    check('memory_header_52_regular_and_panel_350', geometry.width === 350 && geometry.height === 52 && geometry.font === '14px' && geometry.weight === '400', geometry);
    await page.evaluate(() => document.documentElement.classList.add('dark')); await shot('memory-recalled-desktop.png');
    await page.locator('[data-memory-config]').click();
    await page.waitForSelector('[data-memory-saved] [data-memory-fact="101"]');
    check('memory_saved_heading_owns_add_and_bulk_delete_without_extra_toolbar', await page.$eval('.memory-saved-heading', el => Boolean(el.querySelector('[aria-label="Thêm sự kiện"]')) && Boolean(el.querySelector('[aria-label="Xóa hàng loạt"]'))) && !await page.$('.memory-config-toolbar'));
    check('memory_configuration_starts_below_header_without_redundant_title', !await page.$('.memory-view-heading') && await page.$eval('[data-memory-graph]', el => Math.abs(el.getBoundingClientRect().top - document.querySelector('[data-chat-panel=memory] > header').getBoundingClientRect().bottom) < 1));
    check('memory_stats_live_inside_graph_only', await page.$eval('[data-chat-panel="memory"]', el => el.querySelectorAll('.memory-graph-stats').length === 1 && el.querySelector('[data-memory-graph] .memory-graph-stats').textContent.includes('3 sự kiện')));
    check('memory_pending_not_in_saved_or_recalled', !await page.$eval('[data-memory-saved]', el => el.textContent.includes('đề xuất')) && !await page.$('[data-memory-pending]'));
    check('memory_graph_uses_actual_triples', (await page.$$('.memory-node')).length === 4 && (await page.$$('.memory-edge')).length === 3);
    await page.locator('.memory-node circle').click(); await page.waitForSelector('[data-memory-node-detail]');
    check('memory_graph_pointer_selects_neighbours', await page.$eval('[data-memory-node-detail]', el => el.textContent.includes('prefers')));
    await page.locator('[aria-label="Căn lại đồ thị"]').click();
    await page.focus('.memory-graph-search'); await page.keyboard.press('Tab'); await page.keyboard.press('Enter'); await page.waitForSelector('[data-memory-node-detail]');
    check('memory_graph_keyboard_inspection', Boolean(await page.$('.memory-node[aria-pressed=true]')));
    await page.locator('[aria-label="Phóng to"]').click();
    check('memory_graph_zoom_changes_view', await page.$eval('.memory-graph-canvas > g', el => !el.getAttribute('transform').includes('scale(1)')));
    await page.locator('[aria-label="Căn lại đồ thị"]').click();
    await page.evaluate(() => document.documentElement.classList.add('dark')); await shot('memory-dark-desktop.png');
    await page.evaluate(() => document.documentElement.classList.remove('dark')); await shot('memory-light-desktop.png');
    await page.locator('[aria-label="Mở rộng đồ thị"]').click();
    check('memory_graph_expand_stays_inline', await page.$eval('.memory-graph', el => el.classList.contains('is-expanded') && getComputedStyle(el).position !== 'fixed'));
    await page.locator('[aria-label="Mở rộng đồ thị"]').click();
    if (memoryLayoutOnly) {
      await shot('memory-config-compact.png');
      await page.click('[data-memory-config]'); await page.waitForSelector('.memory-recalled');
      check('memory_recall_spacing_compact_after_divider_removal', await page.$eval('[data-memory-view=recall]', el => getComputedStyle(el.querySelector('.memory-toolbar')).minHeight === '44px' && getComputedStyle(el.querySelector('.memory-recalled')).paddingTop === '0px'));
      await shot('memory-recall-compact.png');
      await page.setViewport({ width: 390, height: 844 });
      await page.waitForSelector('[data-chat-panel=memory]');
      await page.$eval('[data-chat-details]', async el => { await Promise.all(el.getAnimations({ subtree: true }).filter(a => a.effect?.getTiming().iterations !== Infinity).map(a => a.finished.catch(() => {}))); });
      check('memory_compact_mobile_fits', await page.$eval('[data-chat-panel=memory]', el => { const r = el.getBoundingClientRect(); return r.left >= -1 && r.right <= innerWidth + 1 && document.documentElement.scrollWidth <= innerWidth; }));
      await shot('memory-recall-compact-mobile.png');
      check('memory_layout_no_browser_errors', result.errors.length === 0 && result.unhandled.length === 0);
      return;
    }
    await page.locator('[aria-label="Thêm sự kiện"]').click(); await page.waitForSelector('[data-memory-add]');
    await page.type('[data-memory-add] textarea', 'Tôi học Python vào thứ bảy.');
    await page.locator('[data-memory-add] button[type=submit]').click();
    await page.waitForFunction(() => !document.querySelector('[data-memory-add]'));
    check('memory_manual_add_persists_memory_not_study', facts.some(f => f.content.includes('thứ bảy') && f.memory_type === 'memory' && f.source_type === 'manual'));
    const more = '[data-memory-saved] [data-memory-fact="101"] .memory-fact-more';
    await page.locator(more).click(); await page.locator('.memory-popover button').click(); await wait();
    check('memory_pin_refreshes_actual_saved_row', facts.find(f => f.id === 101).is_pinned && Boolean(await page.$('[data-memory-saved] [data-memory-fact="101"] [aria-label="Đã ghim"]')));
    await page.locator(more).click();
    check('memory_pinned_importance_is_disabled', await page.$eval('.memory-popover input[type=range]', el => el.disabled));
    await page.locator('.memory-popover button').click(); await wait();
    await page.locator(more).click();
    await page.focus('.memory-popover input[type=range]'); await page.keyboard.press('ArrowRight');
    await page.locator('.memory-popover button:nth-of-type(2)').click(); await wait();
    check('memory_importance_uses_existing_endpoint', facts.find(f => f.id === 101).importance_score === 2.5);
    await page.locator('[data-memory-pending-button]').click(); await page.waitForSelector('[data-memory-candidate="201"]');
    await shot('memory-pending-popover.png');
    await page.locator('[data-memory-candidate="201"] .memory-review-actions button').click();
    await page.waitForFunction(() => !document.querySelector('[data-memory-candidate="201"]'));
    check('memory_approve_candidate_becomes_saved', facts.some(f => f.id === 501 && f.source_type === 'conversation'));
    await page.locator('[data-memory-candidate="202"] .memory-review-actions button:nth-child(2)').click();
    check('memory_rejection_requires_confirmation', pendingFacts.some(f => f.id === 202));
    await page.locator('[data-memory-candidate="202"] .memory-review-actions button').click();
    await page.waitForFunction(() => !document.querySelector('[data-memory-candidate="202"]'));
    check('memory_rejection_does_not_add_fact', !facts.some(f => f.id === 502));
    await page.keyboard.press('Escape');
    await page.waitForFunction(() => !document.querySelector('.memory-popover'));
    console.log('STEP memory review popover closed');
    await page.click('[data-memory-config]');
    await page.waitForSelector('.memory-recalled');
    console.log('STEP memory recall tab reopened');
    await fill('.memory-search input', 'Python');
    await page.waitForSelector('.memory-recalled [data-memory-fact]');
    check('memory_search_recalls_scoped_memory', memoryRequests.some(r => r.endpoint.endsWith('/recall') && r.payload.query === 'Python' && r.type === 'memory'));
    await fill('.memory-search input', 'không tồn tại');
    await wait();
    check('memory_recall_empty_is_distinct_from_saved', await page.$eval('.memory-recalled', el => el.textContent.includes('Không có sự kiện liên quan')) && facts.length > 0);
    await fill('.memory-search input', ''); await wait();
    await page.locator('[data-memory-config]').click();
    await page.locator('[aria-label="Xóa hàng loạt"]').click();
    await page.locator('[data-memory-saved] [data-memory-fact="102"] input[type=checkbox]').click();
    await page.locator('[data-memory-saved] [data-memory-fact="103"] input[type=checkbox]').click();
    await page.locator('[aria-label="Xóa đã chọn"]').click();
    check('memory_bulk_delete_lists_only_selected_facts', await page.$eval('.memory-delete-list', el => el.children.length === 2) && facts.some(f => f.id === 102));
    memoryScenario = 'partial';
    await page.locator('.memory-popover .memory-command').click(); await wait();
    check('memory_partial_delete_keeps_failed_selection', !facts.some(f => f.id === 102) && facts.some(f => f.id === 103) && await page.$eval('[data-memory-saved] [data-memory-fact="103"] input', el => el.checked));
    check('memory_partial_delete_reports_failure', await page.$eval('[data-memory-view=config]', el => el.textContent.includes('1 sự kiện chưa xóa được')));
    memoryScenario = 'normal'; await page.keyboard.press('Escape');
    await page.locator('[aria-label="Hủy chọn"]').click();
    await page.locator('[data-memory-saved] [data-memory-fact="103"] .memory-fact-more').click();
    await page.locator('.memory-popover button:last-child').click();
    check('memory_single_delete_is_confirmed', facts.some(f => f.id === 103) && await page.$eval('.memory-popover', el => el.textContent.includes('Xóa sự kiện này?')));
    await page.locator('.memory-popover button').click(); await wait();
    check('memory_single_delete_removes_only_requested_fact', !facts.some(f => f.id === 103) && facts.some(f => f.id === 101));
    await page.locator('[aria-label="Đóng bộ nhớ"]').click();
    check('memory_close_unmounts_panel', !await page.$('[data-chat-panel="memory"]'));
    await page.goto(origin + '/settings?section=memory', { waitUntil: 'networkidle2' });
    await page.waitForSelector('[data-chat-panel="memory"]');
    check('memory_legacy_settings_redirects_to_chat_panel', new URL(page.url()).pathname === '/chat');
    await sidebarRoute('/settings'); await page.waitForSelector('[data-route="/settings"]');
    check('memory_settings_tab_removed_and_navigation_not_replayed', !await page.$('[role=tab][data-state][value=memory]') && !await page.$('[data-chat-panel="memory"]'));
    await page.goto(origin + '/memory', { waitUntil: 'networkidle2' }); await page.waitForSelector('[data-chat-panel="memory"]');
    check('memory_legacy_page_redirects_to_chat_panel', new URL(page.url()).pathname === '/chat');
    await page.locator('[data-chat-images]').click();
    await page.waitForFunction(() => !document.querySelector('[data-chat-panel="memory"]'));
    check('memory_and_image_panels_mutually_exclusive', !await page.$('[data-chat-panel="memory"]'));
    await page.locator('[data-chat-memory]').click(); await page.waitForSelector('.memory-recalled');
    await page.locator('[data-memory-config]').click(); await page.waitForSelector('[data-memory-saved]');
    memoryScenario = 'error'; await page.locator('[aria-label="Làm mới bộ nhớ"]').click();
    await page.waitForFunction(() => document.querySelector('.memory-empty[role=alert]'));
    check('memory_graph_error_explicit_not_fake_empty', await page.$eval('.memory-graph', el => el.textContent.includes('Không tải được')));
    memoryScenario = 'normal'; await page.locator('[aria-label="Làm mới bộ nhớ"]').click(); await wait();
    check('memory_error_refresh_recovers', !await page.$('.memory-graph [role=alert]'));
    check('memory_reads_and_writes_always_have_workspace', memoryRequests.every(r => r.workspace === ws));
    check('memory_no_notebook_reads_or_content_writes', memoryRequests.every(r => r.type !== 'study' && !r.endpoint.endsWith('/content')));
    await page.setViewport({ width: 390, height: 844 }); await wait();
    if (!await page.$('[data-chat-panel="memory"]')) { await page.locator('[data-chat-memory]').click(); await page.waitForSelector('[data-chat-panel="memory"]'); }
    await page.$eval('[data-chat-details]', async el => { await Promise.all(el.getAnimations({ subtree: true }).filter(a => a.effect?.getTiming().iterations !== Infinity).map(a => a.finished.catch(() => {}))); });
    check('memory_mobile_no_overflow_or_dimming', await page.$eval('[data-chat-panel="memory"]', el => { const r = el.getBoundingClientRect(); return r.left >= -1 && r.right <= innerWidth + 1 && document.documentElement.scrollWidth <= innerWidth + 1 && !document.querySelector('[data-radix-dialog-overlay]'); }));
    await shot('memory-mobile.png');
    if (!await page.$('[data-memory-view=config]')) await page.locator('[data-memory-config]').click();
    await page.locator('[aria-label="Thêm sự kiện"]').click();
    check('memory_mobile_add_popover_fits_viewport', await page.$eval('[data-memory-add]', el => { const r = el.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight; }));
    await page.keyboard.press('Escape');
    check('memory_no_uncaught_browser_errors', result.errors.length === 0, result.errors);
    check('memory_no_unhandled_fixture_requests', result.unhandled.length === 0, result.unhandled);
    return;
  }
  if (notebookOnly) {
    await page.evaluate(({ uid, ws }) => {
      localStorage.setItem('theme', 'dark');
      localStorage.setItem(`thedocai:note-appearance:v1:${uid}:${ws}`, JSON.stringify({ 11: { icon: '☕', cover: '#dce9df' } }));
    }, { uid, ws });
    await sidebarRoute('/notebook'); await page.waitForSelector('[data-open-note="11"]');
    const shot = async name => { await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name); };
    const fits = () => page.evaluate(() => ({ fits: document.documentElement.scrollWidth <= innerWidth + 1, header: document.querySelector('.note-page-topbar, .notebook-shelf-header').getBoundingClientRect().height }));
    check('notebook_three_cards_with_cover_and_icon', (await page.$$('.notebook-card')).length === 3 && await page.$eval('[data-note-id="11"]', el => el.querySelector('.note-card-icon').textContent === '☕' && Boolean(el.querySelector('.notebook-card-cover'))));
    check('notebook_shelf_header_is_52px', (await fits()).header === 52);
    check('notebook_selection_is_hidden_until_delete_clicked', !await page.$('.notebook-card input[type=checkbox]') && await page.$eval('[data-note-bulk-delete]', el => !el.disabled && el.getAttribute('aria-pressed') === 'false'));
    for (const dark of [true, false]) {
      await page.evaluate(dark => document.documentElement.classList.toggle('dark', dark), dark);
      await page.locator('.notebook-search input').click();
      const searchFocus = () => page.$eval('.notebook-search input', el => {
        const style = getComputedStyle(el); const field = getComputedStyle(el.parentElement);
        return { focused: document.activeElement === el, outline: style.outlineStyle, shadow: style.boxShadow, border: field.borderTopWidth, color: field.borderTopColor, restingColor: field.backgroundColor };
      });
      const pointer = await searchFocus();
      check(`notebook_search_single_pointer_focus_${dark ? 'dark' : 'light'}`, pointer.focused && pointer.outline === 'none' && pointer.shadow === 'none' && pointer.border === '1px', pointer);
      await page.locator('.notebook-toolbar button').click();
      await page.keyboard.down('Shift'); await page.keyboard.press('Tab'); await page.keyboard.up('Shift');
      const keyboard = await searchFocus();
      check(`notebook_search_single_keyboard_focus_${dark ? 'dark' : 'light'}`, keyboard.focused && keyboard.outline === 'none' && keyboard.shadow === 'none' && keyboard.border === '1px' && keyboard.color !== 'rgba(0, 0, 0, 0)', keyboard);
      await shot(`notebook-search-focus-${dark ? 'dark' : 'light'}.png`);
    }
    await page.evaluate(() => document.documentElement.classList.add('dark')); await shot('notebook-shelf-dark.png');
    await page.type('.notebook-search input', 'nghiên cứu');
    check('notebook_search_filters_card_content', (await page.$$('.notebook-card')).length === 1);
    await page.locator('.notebook-search input').click(); await page.keyboard.down('Control'); await page.keyboard.press('a'); await page.keyboard.up('Control'); await page.keyboard.press('Backspace');
    await page.waitForSelector('[data-open-note="11"]');
    const original = facts.find(f => f.id === 11).content;
    await page.locator('[data-open-note="11"]').click(); await page.waitForSelector('[data-note-editor] [contenteditable=true]');
    check('notebook_opening_page_does_not_write_content', notePatches.length === 0 && !await page.$('[data-save-note]:not(:disabled)'));
    check('notebook_child_breadcrumb_matches_parent_header', await page.$eval('.note-page-breadcrumb', el => {
      const title = el.querySelector('[aria-current=page]');
      return el.textContent.includes('Sổ tay/Kế hoạch học tập') && getComputedStyle(title).fontSize === '14px' && getComputedStyle(title).fontWeight === '400' && el.closest('header').getBoundingClientRect().height === 52;
    }));
    check('notebook_child_uses_chat_muted_title_and_visible_header_divider', await page.$eval('.note-page-topbar', el => {
      const style = getComputedStyle(el); const crumb = el.querySelector('[aria-current=page]');
      const chat = document.querySelector('.chat-session-title');
      return style.borderBottomWidth === '1px' && style.borderBottomStyle === 'solid' && style.borderBottomColor !== 'rgba(0, 0, 0, 0)' && chat && getComputedStyle(crumb).color === getComputedStyle(chat).color;
    }));
    check('notebook_has_visual_editor_without_properties_or_source_view', !await page.$('.note-page-properties') && !await page.$('[data-note-source]') && !await page.$eval('.note-page-topbar', el => el.textContent.includes('Markdown')));
    await page.locator('[data-note-page-menu]').click(); await page.waitForSelector('[data-note-export-page]');
    check('notebook_page_menu_has_download_pin_delete', Boolean(await page.$('[data-note-export-page]')) && Boolean(await page.$('[data-note-pin-page]')) && Boolean(await page.$('[data-note-delete-page]')));
    await page.$eval('[role=menu]', async el => { await Promise.all(el.getAnimations({ subtree: true }).map(animation => animation.finished.catch(() => {}))); });
    await shot('notebook-page-menu.png');
    await page.locator('[data-note-export-page]').click();
    let downloaded = '';
    for (let attempt = 0; attempt < 30; attempt++) {
      try { downloaded = await readFile(path.join(downloadFolder, 'Kế hoạch học tập.md'), 'utf8'); break; } catch { await new Promise(resolve => setTimeout(resolve, 100)); }
    }
    check('page_menu_download_preserves_exact_content_without_saving', downloaded === original && notePatches.length === 0);
    await page.locator('[data-note-page-menu]').click(); await page.waitForSelector('[data-note-pin-page]');
    await page.locator('[data-note-pin-page]').click(); await page.waitForSelector('[data-note-pin-page]', { hidden: true });
    await page.waitForFunction(() => !document.querySelector('[data-note-page-menu]')?.disabled);
    check('page_menu_pin_keeps_original_content', facts.find(f => f.id === 11).is_pinned === true && facts.find(f => f.id === 11).content === original && notePatches.length === 0);
    await page.locator('[data-note-icon-picker]').click(); await page.locator('[data-note-icon-option="🧠"]').click(); await page.keyboard.press('Escape');
    await page.locator('[data-note-cover-picker]').click(); await page.locator('[data-note-cover-option="1"]').click(); await page.keyboard.press('Escape');
    await page.locator('[data-save-note]').click(); await page.waitForSelector('[data-open-note="11"]');
    check('appearance_save_keeps_markdown_unchanged', facts.find(f => f.id === 11).content === original && notePatches.length === 0);
    check('appearance_persists_to_scoped_browser_storage', await page.evaluate(({ uid, ws }) => { const look = JSON.parse(localStorage.getItem(`thedocai:note-appearance:v1:${uid}:${ws}`))['11']; return look.icon === '🧠' && look.cover === '#dbe6f1'; }, { uid, ws }));
    await page.reload({ waitUntil: 'networkidle2' }); await page.waitForSelector('[data-open-note="11"]');
    await page.locator('[data-open-note="11"]').click(); await page.waitForSelector('[data-note-title]');
    check('appearance_restored_on_reopen', await page.$eval('[data-note-icon-picker]', el => el.textContent === '🧠') && await page.$eval('[data-note-cover]', el => getComputedStyle(el).backgroundColor === 'rgb(219, 230, 241)'));
    await page.locator('[data-note-assistant-toggle]').click(); await page.waitForSelector('[data-note-companion]');
    check('notebook_assistant_has_square_full_height_dock', await page.$eval('[data-note-companion]', el => { const r = el.getBoundingClientRect(), page = document.querySelector('[data-note-page]').getBoundingClientRect(), style = getComputedStyle(el); return style.borderRadius === '0px' && style.borderTopWidth === '0px' && style.borderLeftWidth === '1px' && r.width === 350 && Math.abs(r.top - page.top) < 1 && Math.abs(r.bottom - page.bottom) < 1; }));
    check('notebook_assistant_pushes_page_header_and_matches_height', await page.$eval('[data-note-companion]', el => { const h = document.querySelector('.note-page-topbar').getBoundingClientRect(), side = el.getBoundingClientRect(), toolbar = el.querySelector('header').getBoundingClientRect(); return h.right <= side.left + 1 && h.top === toolbar.top && h.height === toolbar.height && h.height === 52; }));
    await shot('notebook-editor-assistant-dark.png');
    await page.locator('[data-note-editor] [contenteditable=true]').click();
    await page.keyboard.press('Home'); await page.keyboard.down('Shift'); await page.keyboard.press('End'); await page.keyboard.up('Shift');
    await page.waitForSelector('[data-note-selection]');
    const assistantButton = async text => {
      await page.waitForSelector('.note-companion-composer textarea:not(:disabled)');
      await page.waitForFunction(() => document.querySelector('.note-companion-scroll')?.getAttribute('aria-busy') === 'false');
      const els = await page.$$('.note-companion-actions > button:not(:disabled)');
      for (const el of els) if ((await el.evaluate(el => el.textContent)).includes(text)) { await el.click(); return; }
      await page.$eval('.note-companion-composer textarea', (el, value) => { Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, 'value').set.call(el, value); el.dispatchEvent(new Event('input', { bubbles: true })); }, text);
      await page.locator('.note-companion-composer button[type=submit]:not(:disabled)').click();
    };
    await assistantButton('Giải thích'); await page.waitForSelector('.note-companion-reply-actions');
    check('assistant_uses_scoped_notebook_stream_with_workspace_and_selection', noteAiRequests.length === 1 && noteAiRequests[0].workspace_id === ws && noteAiRequests[0].selection.includes('Đọc bài giảng') && noteAiRequests[0].expected_revision === 0 && !('messages' in noteAiRequests[0]));
    check('assistant_does_not_save_note_or_create_chat_study_job', facts.find(f => f.id === 11).content === original && notePatches.length === 0 && streamRequests.length === 0 && studyRequests.length === 0);
    check('assistant_does_not_modify_editor_until_acceptance', !await page.$eval('[data-note-editor]', el => el.textContent.includes('Đối chiếu kết quả')));
    await page.locator('.note-companion-reply-actions button:first-child').click();
    await page.waitForFunction(() => document.querySelector('[data-note-editor]')?.textContent.includes('Đối chiếu kết quả'));
    check('accept_inserts_into_real_editor_once', await page.$eval('.note-companion-reply-actions button:first-child', el => el.disabled) && await page.$eval('[data-note-editor]', el => el.textContent.split('Đối chiếu kết quả').length === 2));
    await page.locator('[data-note-assistant-toggle]').click(); await page.waitForSelector('[data-note-companion]', { hidden: true });
    await page.locator('[data-note-assistant-toggle]').click(); await page.waitForSelector('[data-note-companion]');
    check('assistant_reopen_does_not_replay_accepted_insertion', await page.$eval('[data-note-editor]', el => el.textContent.split('Đối chiếu kết quả').length === 2));
    await shot('notebook-editor-suggestion-dark.png');
    await page.locator('[data-save-note]').click(); await page.waitForSelector('[data-open-note="11"]');
    check('accepted_proposal_requires_explicit_save', notePatches.length === 1 && facts.find(f => f.id === 11).content.includes('Đối chiếu kết quả'));
    await page.locator('[data-open-note="11"]').click(); await page.waitForSelector('[data-note-title]');
    await page.locator('[data-note-assistant-toggle]').click(); await page.waitForSelector('[data-note-companion]');
    await page.waitForSelector('.note-companion-reply-actions');
    const previousReplies = await page.$$eval('.note-companion-reply-actions', nodes => nodes.length);
    noteAiScenario = 'error'; await assistantButton('Tóm tắt'); await page.waitForSelector('.note-companion [role=alert]');
    check('assistant_provider_error_never_becomes_insertable', !await page.$('[data-note-pending]') && await page.$$eval('.note-companion-reply-actions', nodes => nodes.length) === previousReplies);
    await page.locator('[aria-label="Xóa lịch sử luồng này"]').click();
    await page.locator('.note-assistant-confirm-actions button:last-child').click();
    await page.waitForFunction(() => document.querySelectorAll('[data-note-message]').length === 0 && document.querySelector('.note-companion-scroll')?.getAttribute('aria-busy') === 'false');
    await page.waitForSelector('.note-assistant-popover', { hidden: true });
    noteAiScenario = 'delay'; await assistantButton('Viết tiếp');
    await page.waitForSelector('.note-companion [role=status]');
    await page.locator('[aria-label="Đóng trợ lý"]').click();
    releaseNotebookDelay?.();
    await new Promise(resolve => setTimeout(resolve, 2100));
    check('closing_companion_discards_late_results', !await page.$('[data-note-companion]') && !await page.$eval('[data-note-editor]', el => el.textContent.includes('Kết quả muộn')));
    noteAiScenario = 'success';
    const beforeReviewedPage = facts.find(item => item.id === 11).content;
    const beforeReviewedPatches = notePatches.length;
    await page.locator('[data-note-assistant-toggle]').click(); await page.waitForSelector('[data-note-companion]');
    await assistantButton('Viết tiếp');
    await page.waitForFunction(() => document.querySelector('.note-companion-scroll')?.getAttribute('aria-busy') === 'false');
    await (await page.$$('[data-note-suggest]')).at(-1).click();
    await page.locator('[data-note-proposal-compose] [role=combobox]').click();
    await page.waitForSelector('[role=option]'); await (await page.$$('[role=option]'))[0].click();
    await page.waitForSelector('[role=option]', { hidden: true });
    await page.locator('[data-note-proposal-create]').click();
    await page.waitForSelector('[data-note-proposal-accept]:not(:disabled)');
    check('reviewed_proposal_preview_preserves_page_and_pending_draft', facts.find(item => item.id === 11).content === beforeReviewedPage && notebookAppliedEdits.length === 0);
    await page.locator('[data-note-proposal-accept]').click();
    await page.waitForFunction(() => [...document.querySelectorAll('[data-note-proposal] summary')].some(el => el.textContent.includes('Đã duyệt')));
    await page.waitForFunction(() => document.querySelector('[data-save-note]')?.disabled === true);
    check('reviewed_accept_updates_actual_notebooknotes_and_blocknote_without_second_save', notebookAppliedEdits.length === 1 && notePatches.length === beforeReviewedPatches
      && facts.find(item => item.id === 11).content === notebookAppliedEdits[0].content
      && await page.$eval('[data-note-editor]', el => el.textContent.split('Đối chiếu kết quả').length === 3));
    await page.locator('[data-note-assistant-toggle]').click(); await page.waitForSelector('[data-note-companion]', { hidden: true });
    await page.locator('[data-note-back]').click(); await page.waitForSelector('[data-new-note]');
    await page.setViewport({ width: 390, height: 844 });
    check('mobile_shelf_fits_without_horizontal_scroll', (await fits()).fits); await shot('notebook-shelf-mobile.png');
    await page.locator('[data-open-note="11"]').click(); await page.waitForSelector('[data-note-title]');
    check('mobile_editor_has_compact_header_and_fits', (await fits()).fits && (await fits()).header === 52);
    await page.locator('[data-note-assistant-toggle]').click(); await page.waitForSelector('[data-note-companion]');
    check('mobile_assistant_fits_without_overlay_dimming', await page.$eval('[data-note-companion]', el => { const r = el.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.bottom <= innerHeight && getComputedStyle(document.body).pointerEvents !== 'none'; }));
    await shot('notebook-assistant-mobile.png');
    await page.locator('[aria-label="Đóng trợ lý"]').click(); await page.locator('[data-note-back]').click(); await page.waitForSelector('[data-new-note]');
    await page.setViewport({ width: 1440, height: 960 }); await page.evaluate(() => { localStorage.setItem('theme', 'light'); document.documentElement.classList.remove('dark'); }); await shot('notebook-shelf-light.png');
    await page.locator('[data-new-note]').click(); await page.waitForSelector('[data-note-title]');
    await page.locator('[data-note-title]').fill('Trang mới kiểm thử');
    await page.type('[data-note-editor] [contenteditable=true]', 'Nội dung mới từ trình soạn thảo.');
    await page.keyboard.down('Control'); await page.keyboard.press('End'); await page.keyboard.up('Control');
    await page.keyboard.press('Enter'); await page.keyboard.type('/');
    await page.waitForSelector('[data-note-insert-menu] [role=option]');
    const beforeInsertWrites = noteRequests.length + notePatches.length;
    await page.hover('#bn-suggestion-menu-item-2');
    await page.waitForFunction(() => document.querySelector('.note-insert-preview strong')?.textContent === 'Tiêu đề 3');
    check('notebook_insert_preview_follows_pointer_without_click', await page.$eval('#bn-suggestion-menu-item-2', el => el.getAttribute('aria-selected') === 'true'));
    await shot('notebook-insert-hover-preview.png');
    await page.keyboard.press('ArrowDown');
    await page.waitForFunction(() => document.querySelector('.note-insert-preview strong')?.textContent === 'Tiêu đề 2');
    check('notebook_insert_keyboard_takes_over_after_hover', await page.$eval('#bn-suggestion-menu-item-1', el => el.getAttribute('aria-selected') === 'true'));
    await page.hover('#bn-suggestion-menu-item-3');
    await page.keyboard.type('tieu de 2');
    await page.waitForFunction(() => document.querySelectorAll('[data-note-insert-menu] [role=option]').length === 1);
    check('notebook_insert_filter_clears_stale_hover_preview', await page.$eval('.note-insert-preview strong', el => el.textContent === 'Tiêu đề 2'));
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-note-insert-menu]', { hidden: true });
    // Escape retains the typed filter in the draft; remove it before reopening.
    await page.keyboard.press('Home'); await page.keyboard.down('Shift'); await page.keyboard.press('End'); await page.keyboard.up('Shift'); await page.keyboard.press('Backspace');
    await page.keyboard.type('/'); await page.waitForSelector('#bn-suggestion-menu-item-3');
    await page.hover('#bn-suggestion-menu-item-3');
    await page.waitForFunction(() => document.querySelector('.note-insert-preview strong')?.textContent === 'Trích dẫn');
    await page.keyboard.press('Enter'); await page.waitForSelector('[data-note-insert-menu]', { hidden: true });
    await page.keyboard.type('HOVER_INSERT_MARKER');
    check('notebook_insert_enter_inserts_hovered_quote_not_keyboard_default', await page.$eval('[data-note-editor]', el => [...el.querySelectorAll('[data-content-type=quote]')].some(block => block.textContent.includes('HOVER_INSERT_MARKER'))));
    check('notebook_insert_hover_and_selection_never_auto_save', noteRequests.length + notePatches.length === beforeInsertWrites);
    await page.locator('[data-note-back]').click(); await page.waitForSelector('[role=alertdialog]');
    check('unsaved_page_keeps_discard_confirmation', Boolean(await page.$('[role=alertdialog]')));
    await page.locator('[role=alertdialog] button:first-child').click();
    await page.waitForSelector('[role=alertdialog]', { hidden: true });
    await page.locator('[data-save-note]').click(); await page.waitForSelector('[data-new-note]');
    check('new_page_uses_existing_study_fact_contract', noteRequests.length === 1 && noteRequests[0][0].memory_type === 'study' && noteRequests[0][0].source_type === 'study_note' && noteRequests[0][0].content.includes('# Trang mới kiểm thử'));
    const fresh = facts.at(-1);
    await page.locator('[data-note-bulk-delete]').click();
    check('delete_trigger_enables_checkboxes_without_deleting', (await page.$$('.notebook-card input[type=checkbox]')).length === facts.length && !await page.$('[role=alertdialog]') && await page.$eval('[data-note-bulk-delete]', el => el.disabled));
    await page.locator(`[data-open-note="${fresh.id}"]`).click();
    check('selection_mode_card_click_selects_instead_of_opening_editor', !await page.$('[data-note-page]') && Boolean(await page.$(`[data-note-id="${fresh.id}"] input:checked`)));
    await page.locator('[data-note-cancel-selection]').click();
    check('cancel_selection_hides_checkboxes_and_clears_selection', !await page.$('.notebook-card input[type=checkbox]') && await page.$eval('[data-note-bulk-delete]', el => el.getAttribute('aria-pressed') === 'false'));
    await page.locator('[data-note-bulk-delete]').click();
    check('reenter_selection_has_no_stale_checked_notes', !await page.$('.notebook-card input:checked') && await page.$eval('[data-note-bulk-delete]', el => el.disabled));
    await page.setViewport({ width: 360, height: 800 });
    check('mobile_selection_toolbar_stays_on_one_row', await page.$eval('.notebook-toolbar', el => {
      const controls = [...el.querySelectorAll('button')].map(button => button.getBoundingClientRect());
      return document.documentElement.scrollWidth <= innerWidth && controls.every(box => Math.abs(box.top - controls[0].top) < 1 && box.right <= innerWidth);
    }));
    await page.setViewport({ width: 1440, height: 960 });
    await page.locator(`[data-note-id="${fresh.id}"] input[type=checkbox]`).click();
    await shot('notebook-bulk-selection-toolbar.png');
    const deleteButton = await page.$('[data-note-bulk-delete]');
    check('bulk_delete_checkbox_still_available', Boolean(await page.$(`[data-note-id="${fresh.id}"] input:checked`)));
    if (!deleteButton) throw new Error('Bulk delete trigger missing');
    await deleteButton.click(); await page.waitForSelector('[role=alertdialog]');
    await page.locator('[role=alertdialog] button:first-child').click(); await page.waitForSelector('[role=alertdialog]', { hidden: true });
    check('cancel_delete_keeps_selected_note_and_no_mutation', Boolean(await page.$(`[data-note-id="${fresh.id}"] input:checked`)) && facts.length === 4);
    await page.locator('[data-note-bulk-delete]').click(); await page.waitForSelector('[role=alertdialog]');
    await page.locator('[role=alertdialog] button:last-child').click(); await page.waitForSelector(`[data-note-id="${fresh.id}"]`, { hidden: true });
    check('bulk_delete_only_removes_selected_note', facts.length === 3 && facts.every(note => [11, 12, 13].includes(note.id)));
    check('successful_delete_exits_selection_mode', !await page.$('.notebook-card input[type=checkbox]') && !await page.$('[data-note-cancel-selection]'));
    const toolbar = await page.$eval('.notebook-toolbar', el => { const box = el.getBoundingClientRect(); const del = el.querySelector('[data-note-bulk-delete]').getBoundingClientRect(); const download = el.querySelector('button[aria-label*="Xuất"]').getBoundingClientRect(); return { aligned: Math.abs(del.top - download.top) < 1, after: del.left > download.left, noSelectionRow: !el.parentElement.textContent.includes('1 đã chọn') }; });
    check('bulk_delete_beside_export_without_extra_selection_row', toolbar.aligned && toolbar.after && toolbar.noSelectionRow, toolbar);
    const fileInput = await page.$('.notebook-shelf-header input[type=file]');
    await fileInput.uploadFile(path.join(root, 'scripts/fixtures/notebook-import.md'));
    await page.waitForSelector('[data-note-title]');
    check('markdown_import_opens_unsaved_editor', await page.$eval('[data-note-title]', el => el.value === 'Trang nhập') && facts.length === 3);
    await page.waitForSelector('[data-note-editor] [contenteditable=true]');
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    await page.$eval('[data-save-note]', el => { window.__noteSaveProbe = []; el.addEventListener('click', () => window.__noteSaveProbe.push({ disabled: el.disabled, text: el.textContent, time: Date.now() })); });
    await page.locator('[data-save-note]').click(); await page.waitForSelector('[data-new-note]');
    check('markdown_import_saves_through_existing_api', noteRequests.at(-1)[0].content.includes('Nội dung từ Markdown.'));
    const wordPath = path.join(output, 'Bài học Word.docx');
    await writeFile(wordPath, zipSync({
      '[Content_Types].xml': strToU8('<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>'),
      '_rels/.rels': strToU8('<?xml version="1.0"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/></Relationships>'),
      'word/document.xml': strToU8('<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Văn bản Word và số 42.</w:t></w:r></w:p><w:p><w:r><w:t>Dòng thứ hai.</w:t></w:r></w:p></w:body></w:document>'),
    }));
    const beforeWord = facts.length;
    await (await page.$('.notebook-shelf-header input[type=file]')).uploadFile(wordPath);
    await page.waitForSelector('[data-note-editor] [contenteditable=true]');
    check('word_import_uses_real_worker_and_opens_unsaved_visual_draft', facts.length === beforeWord && await page.$eval('[data-note-title]', el => el.value === 'Bài học Word') && await page.$eval('[data-note-editor]', el => el.textContent.includes('Văn bản Word và số 42.') && el.textContent.includes('Dòng thứ hai.')));
    await shot('notebook-word-import.png');
    await page.locator('[data-save-note]').click(); await page.waitForSelector('[data-new-note]');
    check('word_import_persists_only_after_save', facts.length === beforeWord + 1 && noteRequests.at(-1)[0].content.includes('Văn bản Word và số 42'));
    const badWord = path.join(output, 'invalid.docx'); await writeFile(badWord, 'not a Word document');
    await (await page.$('.notebook-shelf-header input[type=file]')).uploadFile(badWord);
    await page.waitForFunction(() => !document.querySelector('[data-import-note]')?.disabled);
    check('invalid_word_keeps_shelf_and_does_not_write', !await page.$('[data-note-page]') && facts.length === beforeWord + 1 && await page.evaluate(() => document.body.textContent.includes('Không thể nhập tệp')));
    const wordNote = facts.at(-1);
    await page.locator(`[data-open-note="${wordNote.id}"]`).click(); await page.waitForSelector('[data-note-title]');
    await page.locator('[data-note-page-menu]').click(); await page.locator('[data-note-delete-page]').click(); await page.waitForSelector('[role=alertdialog]');
    check('page_menu_delete_asks_before_mutation', facts.some(note => note.id === wordNote.id));
    await page.locator('[role=alertdialog] button:first-child').click(); await page.waitForSelector('[role=alertdialog]', { hidden: true });
    check('cancel_page_delete_keeps_visual_editor', Boolean(await page.$('[data-note-editor]')) && facts.some(note => note.id === wordNote.id));
    await page.locator('[data-note-page-menu]').click(); await page.locator('[data-note-delete-page]').click(); await page.waitForSelector('[role=alertdialog]');
    await page.locator('[role=alertdialog] button:last-child').click(); await page.waitForSelector('[data-new-note]');
    check('confirmed_page_delete_closes_editor_and_only_deletes_target', facts.length === beforeWord && !facts.some(note => note.id === wordNote.id));
    check('no_uncaught_notebook_errors', result.errors.length === 0, result.errors);
    check('no_unhandled_notebook_requests', result.unhandled.length === 0, result.unhandled);
    return;
  }
  if (studyViewersOnly) {
    await page.setViewport({ width: 1920, height: 1080 });
    await page.evaluate(() => document.documentElement.classList.add('dark'));
    await page.locator('[data-open-study]').click(); await page.waitForSelector('[data-study-result]');
    const items = [...artifacts.map(a => ({ id: `artifact-${a.id}`, type: a.artifact_type, title: a.title })), { id: `quiz-${quizId}`, type: 'quiz', title: quizzes[0].title }, { id: `flashcards-${deckId}`, type: 'flashcards', title: decks[0].title }];
    const measure = () => page.$eval('[data-study-viewer]', el => {
      const header = el.querySelector('.study-result-header');
      const title = header.querySelector('h2');
      const content = el.querySelector('.study-result-content');
      const body = content.firstElementChild;
      const rect = content.getBoundingClientRect();
      const grid = el.querySelector('.artifact-player-grid, .artifact-reading-grid');
      const panel = el.querySelector('.artifact-dialogue-panel, .artifact-scene-panel, .artifact-reading-index');
      return { header: header.getBoundingClientRect().height, size: getComputedStyle(title).fontSize, weight: getComputedStyle(title).fontWeight,
        pageFits: document.documentElement.scrollWidth <= innerWidth + 1, contentFits: content.scrollWidth <= content.clientWidth + 1,
        bottomGap: el.getBoundingClientRect().bottom - rect.bottom, bodyGap: rect.bottom - parseFloat(getComputedStyle(content).paddingBottom) - body.getBoundingClientRect().bottom,
        columns: grid && getComputedStyle(grid).gridTemplateColumns,
        panelGap: grid && panel ? grid.getBoundingClientRect().bottom - panel.getBoundingClientRect().bottom : null };
    });
    const open = async item => {
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
      const tab = await page.$(`[role=tab][id="tab-${item.id}"]`);
      if (tab) await page.locator(`[role=tab][id="tab-${item.id}"]`).click(); else {
        await page.locator('[data-study-tabs-overflow]').click(); await page.waitForSelector('[data-study-tabs-menu]');
        await page.locator(`[data-study-tabs-menu] [role=menuitem][title="${item.title}"]`).click();
        await page.waitForSelector('[data-study-tabs-menu]', { hidden: true });
      }
      await page.waitForSelector(`.study-result-content[data-result-type="${item.type}"]`);
      await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    };
    for (const item of items) {
      await page.locator(`[data-study-result="${item.id}"] > button:not([aria-label])`).click();
      await page.waitForSelector(`.study-result-content[data-result-type="${item.type}"]`);
      const g = await measure();
      check(`desktop_${item.type}_header_compact_and_content_fills_tab`, g.header === 52 && g.size === '14px' && g.weight === '400' && Math.abs(g.bottomGap) <= 1 && g.bodyGap <= 1, g);
      check(`desktop_${item.type}_no_outer_horizontal_overflow`, g.pageFits && g.contentFits, g);
      if (['audio_script', 'five_min_lesson'].includes(item.type)) {
        const toggle = item.type === 'audio_script' ? '[aria-controls="podcast-dialogue-panel"]' : '[aria-controls="lesson-scene-panel"]';
        check(`${item.type}_right_panel_defaults_closed`, await page.$eval(toggle, el => el.getAttribute('aria-expanded') === 'false'));
        await page.locator(toggle).click(); const expanded = await measure();
        check(`desktop_${item.type}_side_list_reaches_bottom`, Math.abs(expanded.panelGap) <= 1, expanded);
        await page.locator(toggle).click();
      }
      if (item.type === 'annotated_reading') check('desktop_annotated_reading_side_list_reaches_bottom', Math.abs(g.panelGap) <= 1, g);
      await page.screenshot({ path: path.join(output, `viewer-desktop-${item.type}.png`) }); result.screenshots.push(`viewer-desktop-${item.type}.png`);
    }
    await open(items.find(i => i.type === 'audio_script'));
    await page.locator('[aria-controls="podcast-dialogue-panel"]').click();
    await page.locator('#podcast-dialogue-panel button:nth-child(2)').click();
    check('podcast_turn_selection_updates_caption', await page.$eval('.artifact-player-stage', el => el.textContent.includes('Nội dung lượt thoại 2.')));
    await page.locator('[aria-controls="podcast-dialogue-panel"]').click();
    check('podcast_panel_toggle_removes_panel_without_empty_column', await page.$eval('#podcast-dialogue-panel', el => getComputedStyle(el).display === 'none'));
    await page.locator('[aria-controls="podcast-dialogue-panel"]').click();
    await open(items.find(i => i.type === 'five_min_lesson'));
    await page.waitForFunction(() => [...document.querySelectorAll('.artifact-video-surface img')].some(img => img.complete && img.naturalWidth > 0));
    check('video_illustration_loaded_without_crop', await page.$eval('.artifact-video-surface img', el => getComputedStyle(el).objectFit === 'contain' && el.naturalWidth > 0));
    await page.locator('[aria-label="Cảnh tiếp theo"]').click();
    check('video_next_scene_updates_seek_position', await page.$eval('[aria-label="Tua bài giảng video"]', el => Number(el.value) === 20));
    await open(items.find(i => i.type === 'annotated_reading'));
    await page.locator('.artifact-reading-index button:nth-child(2)').click();
    check('annotation_selection_updates_passage', await page.$eval('.artifact-reading-passage h2', el => el.textContent.includes('Đoạn 2')));
    await page.setViewport({ width: 1440, height: 800 });
    for (const type of ['audio_script', 'five_min_lesson', 'annotated_reading']) {
      await open(items.find(i => i.type === type)); const g = await measure();
      check(`medium_${type}_fits_available_pane`, g.contentFits && g.pageFits && g.bodyGap <= 1, g);
    }
    await page.setViewport({ width: 390, height: 844 });
    await page.waitForSelector('.study-mobile-dock', { hidden: true });
    for (const item of items) {
      await open(item); const g = await measure();
      check(`mobile_${item.type}_compact_header_and_no_outer_overflow`, g.header === 52 && g.size === '14px' && g.weight === '400' && g.pageFits && g.contentFits && Math.abs(g.bottomGap) <= 1, g);
      if (['audio_script', 'five_min_lesson', 'annotated_reading', 'flashcards', 'quiz'].includes(item.type)) { await page.screenshot({ path: path.join(output, `viewer-mobile-${item.type}.png`) }); result.screenshots.push(`viewer-mobile-${item.type}.png`); }
    }
    check('all_sixteen_result_types_checked', items.length === 16);
    check('no_uncaught_viewer_errors', result.errors.length === 0, result.errors);
    check('no_unhandled_viewer_requests', result.unhandled.length === 0, result.unhandled);
    return;
  }
  if (sourceSelectionOnly) {
    const geometry = async selector => page.$eval(selector, el => ({ width: el.clientWidth, scrollWidth: el.scrollWidth, pageWidth: document.documentElement.clientWidth, pageScrollWidth: document.documentElement.scrollWidth }));
    const fits = (g) => g.scrollWidth <= g.width + 1 && g.pageScrollWidth <= g.pageWidth + 1;
    await page.locator('[data-chat-sources]').click(); await page.waitForSelector('.chat-source-popover');
    await page.locator('.chat-source-popover .source-all').click(); await page.locator('.chat-source-popover .source-all').click();
    let layout = await geometry('.chat-source-popover .source-list'); check('composer_select_all_sources_has_no_horizontal_overflow', fits(layout), layout);
    await page.keyboard.press('Escape'); await page.waitForSelector('.chat-source-popover', { hidden: true });
    await page.locator('[data-sidebar-resources]').click(); await page.waitForSelector('[data-source-library]');
    await page.locator('.source-select-all input').click(); await page.locator('.source-select-all input').click();
    layout = await geometry('.library-list'); check('sidebar_select_all_sources_has_no_horizontal_overflow', fits(layout), layout);
    await page.locator('[data-open-study]').click(); await page.waitForSelector('[data-study-action="summary"]');
    await page.locator('[data-study-action="summary"]').click(); await page.waitForSelector('[data-study-config]');
    await page.locator('[data-study-select-all]').click(); await page.locator('[data-study-select-all]').click();
    layout = await geometry('[data-study-config]'); check('study_select_all_sources_has_no_horizontal_overflow', fits(layout), layout);
    check('study_select_all_keeps_all_ready_document_ids', (await page.$$('[data-study-source]:checked')).length === sourceDocuments.length);
    for (const dark of [false, true]) {
      await page.evaluate(dark => document.documentElement.classList.toggle('dark', dark), dark);
      await page.$eval('[data-study-model]', el => el.focus());
      const ring = await page.$eval('[data-study-model]', el => {
        const style = getComputedStyle(el);
        return { focused: el === document.activeElement, shadow: style.getPropertyValue('--tw-ring-shadow'), offset: style.getPropertyValue('--tw-ring-offset-width'), width: el.getBoundingClientRect().width };
      });
      check(`combobox_focus_is_one_pixel_without_offset_${dark ? 'dark' : 'light'}`, ring.focused && ring.shadow.includes('1px') && ring.offset.trim() === '0px', ring);
      await page.screenshot({ path: path.join(output, `focus-${dark ? 'dark' : 'light'}.png`) }); result.screenshots.push(`focus-${dark ? 'dark' : 'light'}.png`);
    }
    await page.screenshot({ path: path.join(output, 'study-select-all-desktop.png') }); result.screenshots.push('study-select-all-desktop.png');
    await page.setViewport({ width: 390, height: 844 });
    layout = await geometry('[data-study-config]'); check('mobile_study_select_all_sources_has_no_horizontal_overflow', fits(layout), layout);
    await page.screenshot({ path: path.join(output, 'study-select-all-mobile.png') }); result.screenshots.push('study-select-all-mobile.png');
    check('no_uncaught_selection_errors', result.errors.length === 0, result.errors);
    check('no_unhandled_selection_requests', result.unhandled.length === 0, result.unhandled);
    return;
  }
  if (studyTabsOnly) {
    const settled = async selector => page.$eval(selector, async el => { await Promise.all(el.getAnimations({ subtree: true }).filter(animation => animation.effect?.getTiming().iterations !== Infinity).map(animation => animation.finished.catch(() => {}))); });
    const option = async (trigger, text) => {
      await page.locator(trigger).click(); await page.waitForSelector('[role=listbox]'); await settled('[role=listbox]');
      for (const el of await page.$$('[role=option]')) if ((await el.evaluate(el => el.textContent)).includes(text)) { await el.click(); await page.waitForSelector('[role=listbox]', { hidden: true }); return; }
      throw new Error(`Missing option ${text}`);
    };
    const fit = () => page.$eval('.study-result-tabs', el => ({ fits: el.scrollWidth <= el.clientWidth + 1, left: el.scrollLeft, height: el.parentElement.getBoundingClientRect().height, activeVisible: Boolean(el.querySelector('[aria-selected=true]')) }));
    await page.locator('[data-open-study]').click(); await page.waitForSelector('[data-study-action="summary"]');
    await page.locator('[data-study-action="summary"]').click(); await page.waitForSelector('[data-study-config]'); await settled('[data-study-config]');
    check('study_configuration_has_custom_comboboxes_not_native_selects', !await page.$('[data-study-config] select') && (await page.$$('[data-study-config] [role=combobox]')).length === 4);
    await page.locator('[data-study-model]').click(); await page.waitForSelector('[role=listbox]');
    check('unavailable_model_option_stays_disabled', await page.$$eval('[role=option]', els => els.some(el => el.textContent.includes('Unavailable fixture') && el.getAttribute('aria-disabled') === 'true')));
    await page.keyboard.press('Escape'); await page.waitForSelector('[role=listbox]', { hidden: true });
    await option('[data-study-model]', 'Fixture model'); await option('[data-study-language]', 'English');
    await option('[data-study-summary-level]', 'Chi tiết'); await option('[data-study-category]', 'Chưa có chủ đề');
    check('custom_selects_update_displayed_values', await page.$eval('[data-study-model]', el => el.textContent.includes('Fixture model')) && await page.$eval('[data-study-language]', el => el.textContent.includes('English')));
    await page.locator('[data-study-submit]').click(); await page.waitForSelector('[data-study-config]', { hidden: true });
    check('custom_select_values_reach_actual_run_payload', studyRequests.length === 1 && studyRequests[0].model === 'fixture-model' && studyRequests[0].output_language === 'en' && studyRequests[0].summary_level === 'detailed' && studyRequests[0].document_ids?.[0] === docId, studyRequests[0]);
    for (const item of artifacts) {
      await page.locator(`[data-study-result="artifact-${item.id}"] > button`).click();
      await page.waitForFunction(id => document.querySelector('[data-study-viewer]')?.id === `panel-artifact-${id}`, {}, item.id);
      const layout = await fit(); check(`opening_result_${item.id.slice(-2)}_does_not_scroll_tabs_horizontally`, layout.fits && layout.left === 0 && layout.height === 52 && layout.activeVisible, layout);
    }
    await page.locator('[data-study-tabs-overflow]').click(); await page.waitForSelector('[data-study-tabs-menu]');
    check('overflow_menu_keeps_every_open_result_accessible', (await page.$$('[data-study-tabs-menu] [role=menuitem]')).length === artifacts.length);
    await page.locator('[data-study-tabs-menu] [role=menuitem]').click(); await page.waitForSelector('[data-study-tabs-menu]', { hidden: true });
    await page.waitForSelector(`#tab-artifact-${artifactId}[aria-selected=true]`);
    check('menu_selection_moves_result_to_visible_tabs', (await fit()).fits);
    await page.focus(`#tab-artifact-${artifactId}`); await page.keyboard.press('End');
    check('keyboard_end_reaches_last_result_even_when_overflowed', await page.$eval('.study-result-tabs [aria-selected=true]', el => el.id.endsWith('000000000011')));
    await page.keyboard.press('Home'); await page.waitForSelector('#study-chat-tab[aria-selected=true]');
    check('keyboard_home_returns_to_chat', await page.$eval('.study-chat-host', el => !el.hidden));
    await page.locator('.study-result-tabs .study-result-tab [role=tab]').click();
    const closingId = await page.$eval('.study-result-tabs [aria-selected=true]', el => el.id.slice(4));
    await page.locator(`[data-close-result="${closingId}"]`).click();
    check('closing_selected_result_keeps_other_tabs_and_fitting_layout', !await page.$(`[data-close-result="${closingId}"]`) && (await fit()).fits && Boolean(await page.$('[data-study-viewer]')));
    await page.screenshot({ path: path.join(output, 'study-tabs-overflow-desktop.png') }); result.screenshots.push('study-tabs-overflow-desktop.png');
    await page.setViewport({ width: 390, height: 844 });
    check('mobile_tabs_fit_without_horizontal_scroll', (await fit()).fits && (await fit()).height === 52);
    await page.locator('[data-study-tabs-overflow]').click(); await page.waitForSelector('[data-study-tabs-menu]'); await settled('[data-study-tabs-menu]');
    check('mobile_tab_menu_fits_viewport', await page.$eval('[data-study-tabs-menu]', el => { const r = el.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1; }));
    await page.screenshot({ path: path.join(output, 'study-tabs-overflow-mobile.png') }); result.screenshots.push('study-tabs-overflow-mobile.png');
    await page.keyboard.press('Escape');
    await page.locator('.study-show-studio').click(); await page.waitForSelector('.study-mobile-dock[data-state=open]');
    await page.locator('[data-study-action="summary"]').click(); await page.waitForSelector('[data-study-config]'); await settled('[data-study-config]');
    await page.locator('[data-study-language]').click(); await page.waitForSelector('[role=listbox]'); await settled('[role=listbox]');
    check('mobile_combobox_popup_fits_viewport', await page.$eval('[role=listbox]', el => { const r = el.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth + 1 && r.top >= 0 && r.bottom <= innerHeight + 1; }));
    await page.screenshot({ path: path.join(output, 'study-select-mobile.png') }); result.screenshots.push('study-select-mobile.png');
    await page.keyboard.press('Escape'); await page.waitForSelector('[role=listbox]', { hidden: true });
    check('escape_closes_option_list_without_closing_task_config', Boolean(await page.$('[data-study-config]')));
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-study-config]', { hidden: true });
    await page.locator('.study-mobile-dock [aria-label="Đóng tác vụ"]').click(); await page.waitForSelector('.study-mobile-dock', { hidden: true });
    await page.setViewport({ width: 1440, height: 960 });
    await page.locator('[data-study-dock] [aria-label="Đóng tác vụ"]').click(); await page.waitForSelector('[data-study-dock]', { hidden: true });
    await sidebarRoute('/notebook'); await page.locator('[data-new-note]').click(); await page.waitForSelector('[data-note-editor] [contenteditable=true]');
    await page.type('[data-note-editor] [contenteditable=true]', 'Block selector fixture');
    await page.locator('[data-note-format-toggle]').click(); await page.waitForSelector('.note-format-toolbar');
    check('notebook_block_selector_is_custom_not_native', !await page.$('.note-format-toolbar select') && Boolean(await page.$('.note-block-select[role=combobox]')));
    await option('.note-block-select', 'Tiêu đề 2');
    await page.waitForSelector('[data-note-editor] [data-content-type=heading][data-level="2"]');
    check('notebook_custom_block_selector_updates_real_editor', await page.$eval('[data-note-editor] [data-content-type=heading][data-level="2"]', el => el.textContent.includes('Block selector fixture')));
    check('no_uncaught_study_errors', result.errors.length === 0, result.errors);
    check('no_unhandled_study_requests', result.unhandled.length === 0, result.unhandled);
    return;
  }
  if (headerPanelsOnly) {
    const checkHeaderGroups = async label => {
      const layout = await page.$eval('.chat-session-toolbar', el => {
        const right = el.querySelector('[data-chat-header-right]');
        const breadcrumb = el.querySelector('.chat-location-pill').getBoundingClientRect();
        const buttons = [...el.querySelectorAll('button')].map(button => button.getBoundingClientRect());
        return {
          actionOrder: [...right.querySelectorAll('button')].map(button => button.hasAttribute('data-open-study') ? 'study' : ['images', 'memory', 'search', 'notebook', 'group-info'].find(kind => button.hasAttribute(`data-chat-${kind}`))).join(','),
          rightCount: right.querySelectorAll('button').length,
          afterTitle: el.querySelector('.chat-session-title').getBoundingClientRect().right <= right.getBoundingClientRect().left,
          separated: breadcrumb.right <= right.getBoundingClientRect().left,
          fits: el.scrollWidth <= el.clientWidth && buttons.every(box => box.left >= 0 && box.right <= innerWidth),
          height: el.getBoundingClientRect().height,
        };
      });
      check(`${label}_images_memory_search_notebook_are_grouped_after_title`, layout.actionOrder === 'images,memory,search,notebook' && layout.afterTitle && !await page.$('[data-open-study]'), layout);
      check(`${label}_header_groups_fit_one_52px_row`, layout.rightCount === 4 && layout.separated && layout.fits && layout.height === 52, layout);
    };
    await checkHeaderGroups('desktop');
    for (const width of [320, 390]) {
      await page.setViewport({ width, height: 844 });
      await checkHeaderGroups(`mobile_${width}`);
    }
    await page.screenshot({ path: path.join(output, 'chat-header-actions-mobile.png') }); result.screenshots.push('chat-header-actions-mobile.png');
    await page.setViewport({ width: 1440, height: 960 });
    await page.screenshot({ path: path.join(output, 'chat-header-actions-desktop.png') }); result.screenshots.push('chat-header-actions-desktop.png');
    await page.setViewport({ width: 1440, height: 960 });
    const settledPanel = async () => {
      await page.waitForSelector('[data-chat-details]');
      await page.$eval('[data-chat-details]', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
    };
    const nonmodal = () => page.$eval('[data-chat-details]', el => el.getAttribute('aria-modal') !== 'true' && getComputedStyle(document.body).pointerEvents !== 'none' && !document.querySelector('[data-state=open][class*="bg-black/35"]'));
    const initialChatWidth = await page.$eval('[data-chat-main]', el => el.getBoundingClientRect().width);
    const startSwitchTrace = async () => page.evaluate(() => {
      window.__rightPanelTrace = { samples: [], running: true };
      const sample = () => {
        const trace = window.__rightPanelTrace;
        if (!trace.running) return;
        trace.samples.push({ panels: document.querySelectorAll('[data-study-dock], .chat-details-dock').length, chatWidth: document.querySelector('[data-chat-main]').getBoundingClientRect().width });
        requestAnimationFrame(sample);
      };
      sample();
    });
    const stopSwitchTrace = async name => {
      const trace = await page.evaluate(async () => {
        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        window.__rightPanelTrace.running = false;
        const samples = window.__rightPanelTrace.samples;
        return { samples: samples.length, counts: [...new Set(samples.map(row => row.panels))], widthRange: Math.max(...samples.map(row => row.chatWidth)) - Math.min(...samples.map(row => row.chatWidth)) };
      });
      check(name, trace.counts.length === 1 && trace.counts[0] === 1 && trace.widthRange <= 1, trace);
    };
    for (const control of ['images', 'memory', 'search']) {
      await page.locator(`[data-chat-${control}]`).click(); await settledPanel();
      check(`desktop_${control}_opens_without_dim_or_pointer_lock`, await nonmodal());
      check(`desktop_${control}_keeps_compact_panel_geometry`, await page.$eval('[data-chat-details]', el => el.getBoundingClientRect().width === 350 && el.querySelector('.chat-panel-header').getBoundingClientRect().height === 52));
      check(`desktop_${control}_pushes_chat_instead_of_covering_it`, await page.$eval('[data-chat-main]', (el, width) => { const chat = el.getBoundingClientRect(), panel = document.querySelector('[data-chat-details]').getBoundingClientRect(); return chat.width < width && chat.right <= panel.left; }, initialChatWidth));
      await page.locator('[data-chat-input]').click(); await page.type('[data-chat-input]', ` ${control}`);
      check(`desktop_chat_remains_editable_with_${control}_panel_open`, Boolean(await page.$('[data-chat-details]')) && await page.$eval('[data-chat-input]', (el, control) => el.value.endsWith(control), control));
      await page.locator(`[data-chat-${control}]`).click(); await page.waitForSelector('[data-chat-details]', { hidden: true });
      check(`desktop_${control}_header_button_toggles_closed`, await page.$eval(`[data-chat-${control}]`, el => el.getAttribute('aria-pressed') === 'false'));
    }
    await page.locator('[data-chat-memory]').click(); await settledPanel();
    await page.locator('[data-chat-search]').click(); await settledPanel();
    check('header_controls_switch_panels_without_outside_dismiss_race', await page.$eval('[data-chat-search]', el => el.getAttribute('aria-pressed') === 'true') && await page.$eval('[data-chat-memory]', el => el.getAttribute('aria-pressed') === 'false'));
    await page.screenshot({ path: path.join(output, 'chat-header-panel-nonmodal-desktop.png') }); result.screenshots.push('chat-header-panel-nonmodal-desktop.png');
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-chat-details]', { hidden: true });
    await page.locator('[data-chat-images]').click(); await settledPanel();
    for (const control of ['memory', 'search', 'notebook', 'images']) {
      await startSwitchTrace();
      await page.locator(`[data-chat-${control}]`).click(); await settledPanel();
      check(`opening_${control}_replaces_other_chat_panels`, await page.$$eval('[data-chat-details]', els => els.length === 1) && await page.$eval(`[data-chat-${control}]`, el => el.getAttribute('aria-pressed') === 'true'));
      await stopSwitchTrace(`switch_to_${control}_has_no_blank_double_panel_or_width_jump`);
    }
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-chat-details]', { hidden: true });
    await page.setViewport({ width: 390, height: 844 });
    for (const control of ['images', 'memory', 'search']) {
      await page.locator(`[data-chat-${control}]`).click(); await settledPanel();
      check(`mobile_${control}_panel_has_no_dim_or_pointer_lock`, await nonmodal());
      check(`mobile_${control}_panel_remains_full_width`, await page.$eval('[data-chat-details]', el => Math.abs(el.getBoundingClientRect().width - innerWidth) <= 1 && el.querySelector('.chat-panel-header').getBoundingClientRect().height === 52));
      if (control === 'search') { await page.screenshot({ path: path.join(output, 'chat-header-panel-nonmodal-mobile.png') }); result.screenshots.push('chat-header-panel-nonmodal-mobile.png'); }
      await page.keyboard.press('Escape'); await page.waitForSelector('[data-chat-details]', { hidden: true });
    }
    check('no_uncaught_panel_errors', result.errors.length === 0, result.errors);
    check('no_unhandled_panel_requests', result.unhandled.length === 0, result.unhandled);
    return;
  }
  if (navigationOnly) {
    const settledRoute = async (pathname, study) => {
      await page.waitForNetworkIdle({ idleTime: 300 });
      const url = new URL(page.url());
      check(`navigation_stays_${pathname}_${study ? 'studio' : 'plain'}`, url.pathname === pathname && (url.searchParams.get('study') === '1') === study, url.pathname + url.search);
      assert.equal(url.pathname, pathname);
    };
    result.navigation = [];
    page.on('framenavigated', frame => { if (frame === page.mainFrame()) result.navigation.push(new URL(frame.url()).pathname + new URL(frame.url()).search); });
    await page.locator('[data-open-study]').click(); await page.waitForSelector('[data-study-dock]');
    await settledRoute('/chat', true);
    check('studio_launch_consumes_request_and_keeps_source_snapshot', await page.evaluate(({ ws, docId }) => history.state.usr?.studyLaunchRequested === undefined && history.state.usr?.studyLaunch?.workspaceId === ws && history.state.usr?.studyLaunch?.documentIds?.includes(docId), { ws, docId }));
    await page.locator('[data-study-action="summary"]').click(); await page.waitForSelector('[data-study-submit]');
    await page.keyboard.press('Escape'); await page.waitForSelector('[data-study-submit]', { hidden: true });
    await page.locator('[data-chat-notebook]').click(); await page.waitForSelector('[data-chat-panel=notebook]');
    check('studio_notebook_header_opens_panel_not_page', new URL(page.url()).pathname === '/chat' && !new URL(page.url()).searchParams.has('study'));
    await page.locator('[aria-label="Mở toàn bộ Sổ tay"]').click(); await page.waitForSelector('[data-notebook]');
    await settledRoute('/notebook', false);
    await sidebarRoute('/analytics'); await settledRoute('/analytics', false);
    check('studio_removed_from_sidebar_on_other_pages', !await page.$('.workspace-navigation [data-open-study]'));
    await sidebarRoute('/chat'); await settledRoute('/chat', false);
    await page.locator('[data-open-study]').click(); await page.waitForSelector('[data-study-dock]');
    await settledRoute('/chat', true);
    await page.locator('[data-open-study]').click(); await page.waitForSelector('[data-study-dock]', { hidden: true });
    await settledRoute('/chat', false);
    await page.locator('[data-open-study]').click(); await page.waitForSelector('[data-study-dock]');
    await sidebarRoute('/settings'); await settledRoute('/settings', false);
    await page.goBack({ waitUntil: 'networkidle2' }); await settledRoute('/chat', true);
    await page.goForward({ waitUntil: 'networkidle2' }); await settledRoute('/settings', false);
    await page.goto(origin + '/chat?materials=1', { waitUntil: 'networkidle2' });
    await page.locator('[data-open-study]').click(); await page.waitForSelector('[data-study-dock]');
    check('opening_studio_preserves_existing_materials_query', new URL(page.url()).searchParams.get('materials') === '1');
    await page.locator('[data-study-dock] [aria-label="Đóng tác vụ"]').click(); await page.waitForSelector('[data-study-dock]', { hidden: true });
    check('closing_studio_preserves_materials_query', new URL(page.url()).searchParams.get('materials') === '1');
    await page.goto(origin + '/chat?study=1', { waitUntil: 'networkidle2' }); await page.waitForSelector('[data-study-dock]');
    await settledRoute('/chat', true);
    await page.locator('[data-study-dock] [aria-label="Đóng tác vụ"]').click(); await page.waitForSelector('[data-study-dock]', { hidden: true });
    await settledRoute('/chat', false);
    await page.setViewport({ width: 390, height: 844 });
    check('mobile_chat_header_controls_fit', await page.$eval('.chat-session-toolbar', el => el.scrollWidth <= el.clientWidth && el.getBoundingClientRect().right <= innerWidth));
    await page.locator('.chat-session-toolbar [data-open-study]').click(); await page.waitForSelector('.study-mobile-dock[data-state=open]');
    await settledRoute('/chat', true);
    await page.locator('.study-mobile-dock [aria-label="Đóng tác vụ"]').click(); await page.waitForSelector('.study-mobile-dock', { hidden: true });
    await settledRoute('/chat', false);
    check('studio_navigation_does_not_repeat_indefinitely', result.navigation.length < 40, { count: result.navigation.length });
    await page.screenshot({ path: path.join(output, 'studio-navigation-mobile.png') }); result.screenshots.push('studio-navigation-mobile.png');
    check('no_uncaught_navigation_errors', result.errors.length === 0, result.errors);
    check('no_unhandled_navigation_requests', result.unhandled.length === 0, result.unhandled);
    return;
  }
  await page.waitForSelector('[data-sidebar-account] [data-account-name]');
  check('sidebar_account_shows_identity_without_global_role', await page.$eval('[data-sidebar-account]', el => el.innerText.includes('FE Fixture') && el.innerText.includes('fe-fixture@example.invalid') && !el.querySelector('[data-account-role]')));
  const workspaceBrand = await page.$eval('.workspace-desktop-navigation [role=combobox]', el => {
    const logo = el.querySelector('[data-project-logo]');
    return { label: logo?.getAttribute('aria-label'), width: logo?.getBoundingClientRect().width, font: getComputedStyle(el.querySelector('[data-workspace-name]')).fontSize };
  });
  const homeFont = await page.$eval('[data-sidebar-home]', el => getComputedStyle(el).fontSize);
  check('workspace_picker_logo_and_name_match_home_type_size', workspaceBrand.label === 'TheDocAI' && workspaceBrand.width === 22 && workspaceBrand.font === homeFont && homeFont === '13px', workspaceBrand);
  check('account_and_compact_new_chat_share_bottom_row', await page.evaluate(() => {
    const account = document.querySelector('[data-sidebar-account]').getBoundingClientRect();
    const button = document.querySelector('[data-new-conversation]').getBoundingClientRect();
    const footer = document.querySelector('[data-sidebar-account]').parentElement.getBoundingClientRect();
    return account.right <= button.left && Math.abs((account.top + account.bottom) / 2 - (button.top + button.bottom) / 2) <= 1 && button.width === 30 && button.height === 30 && footer.bottom <= innerHeight;
  }));
  check('account_footer_matches_chat_header_height', await page.$eval('[data-sidebar-account]', el => el.parentElement.getBoundingClientRect().height === document.querySelector('.chat-session-toolbar').getBoundingClientRect().height && el.parentElement.getBoundingClientRect().height === 52));
  await setFixtureProfile({ ...originalProfile, avatarUrl: 'data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7' });
  await page.waitForFunction(() => document.querySelector('[data-sidebar-account] img')?.naturalWidth > 0);
  check('sidebar_avatar_renders_supplied_image', await page.$eval('[data-sidebar-account] img', el => el.naturalWidth > 0 && getComputedStyle(el).objectFit === 'cover'));
  await setFixtureProfile({ ...originalProfile, name: 'Thành viên kiểm thử có tên rất dài để xác nhận sidebar không tràn khung', avatarUrl: 'data:image/png;base64,broken-fixture' });
  await page.waitForFunction(() => !document.querySelector('[data-sidebar-account] img') && document.querySelector('[data-sidebar-account]')?.textContent.includes('TV'));
  check('broken_avatar_has_initials_and_long_account_name_is_contained', await page.$eval('[data-sidebar-account]', el => getComputedStyle(el.querySelector('[data-account-name]')).textOverflow === 'ellipsis' && el.querySelector('[data-account-name]').getBoundingClientRect().right <= el.getBoundingClientRect().right));
  await setFixtureProfile({ ...originalProfile, role: 'user' });
  check('sidebar_account_has_no_role_for_normal_user', !await page.$('[data-account-role]'));
  await setFixtureProfile(originalProfile);
  await page.click('[data-sidebar-account]');
  await page.waitForFunction(() => location.pathname === '/settings');
  check('sidebar_account_opens_existing_settings', true);
  await sidebarRoute('/chat');
  check('chat_and_original_saved_answer_render', await page.$eval('[data-chat-main]', el => el.innerText.includes('Nội dung kiểm thử có nguồn')));
  check('studio_book_is_on_chat_header_not_sidebar', Boolean(await page.$('[data-sidebar-home]')) && Boolean(await page.$('.chat-session-toolbar [data-open-study]')) && !await page.$('.workspace-navigation [data-open-study]') && Boolean(await page.$('[data-sidebar-resources]')));
  check('studio_is_not_a_page_in_primary_navigation', await page.$$eval('.workspace-desktop-navigation .workspace-nav a', nodes => nodes.map(node => node.getAttribute('href')).join(',') === '/chat,/analytics,/notebook'));
  check('header_group_control_is_reserved_disabled_and_not_studio', await page.$eval('[data-chat-group-info]', el => el.disabled && !el.hasAttribute('data-open-study')));
  const homeInset = await page.$eval('.workspace-desktop-navigation .workspace-nav', el => el.getBoundingClientRect().top - document.querySelector('[data-sidebar-home]').parentElement.getBoundingClientRect().bottom);
  await page.click('[data-sidebar-resources]');
  await page.waitForSelector('.workspace-desktop-navigation .source-document');
  check('folder_shelf_shows_sources_and_real_manage_link', new URL(page.url()).pathname === '/chat' && Boolean(await page.$('.workspace-desktop-navigation .source-manage[href="/knowledge"]')) && !await page.$('[data-learning-navigation]'));
  const sourceInset = await page.$eval('.workspace-desktop-navigation .source-section-heading', el => el.getBoundingClientRect().top - document.querySelector('[data-sidebar-home]').parentElement.getBoundingClientRect().bottom);
  check('resource_shelf_top_gap_matches_home_shelf', Math.abs(sourceInset - homeInset) <= 1, { homeInset, sourceInset });
  await page.screenshot({ path: path.join(output, 'sidebar-resources-desktop.png') }); result.screenshots.push('sidebar-resources-desktop.png');
  await page.click('[data-sidebar-home]');
  await page.waitForSelector('[data-conversation-timeline]');
  await page.click('.workspace-desktop-navigation [role=combobox]');
  await page.waitForSelector('[data-workspace-settings]');
  check('personal_settings_and_workspace_management_in_workspace_menu', !!await page.$('[data-workspace-settings]') && !!await page.$('[data-workspace-manage]'));
  await page.keyboard.press('Escape');
  await page.waitForSelector('[data-workspace-popover]', { hidden: true });
  await page.click('[data-sidebar-search]');
  await page.waitForSelector('[data-jump-to] input', { visible: true });
  check('sidebar_magnifier_opens_jump_to_not_timeline_filter', !await page.$('[data-conversation-search]') && Boolean(await page.$(`[data-jump-conversation="${convId}"]`)) && Boolean(await page.$(`[data-jump-document="${docId}"]`)));
  await page.$eval('[data-jump-to]', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
  check('jump_to_is_compact_top_centered_not_legacy_padded_dialog', await page.$eval('[data-jump-to]', el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el); return r.width === 560 && r.top <= 141 && s.paddingTop === '0px' && s.borderRadius === '8px' && r.left > 0 && r.right < innerWidth; }));
  await page.type('[data-jump-to] input', 'khong tim thay');
  check('jump_to_empty_search_is_explicit', await page.$eval('[data-jump-to]', el => el.innerText.includes('Không có kết quả.')));
  await page.keyboard.press('Escape');
  await page.waitForSelector('[data-jump-to]', { hidden: true });
  await page.waitForFunction(() => document.activeElement?.hasAttribute('data-sidebar-search'));
  check('jump_to_escape_restores_magnifier_focus', true);
  await page.keyboard.down('Control'); await page.keyboard.press('k'); await page.keyboard.up('Control');
  await page.waitForSelector('[data-jump-to] input');
  await page.type('[data-jump-to] input', 'tien do hoc tap');
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => location.pathname === '/analytics');
  await page.waitForSelector('[data-jump-to]', { hidden: true });
  check('jump_to_keyboard_and_unaccented_navigation_work', true);
  await sidebarRoute('/chat');
  await page.click('[data-sidebar-search]');
  await page.waitForSelector('[data-jump-to] input');
  await page.type('[data-jump-to] input', 'hoi thoai kiem thu');
  await page.screenshot({ path: path.join(output, 'jump-to-desktop.png') }); result.screenshots.push('jump-to-desktop.png');
  await page.click(`[data-jump-conversation="${convId}"]`);
  await page.waitForSelector('[data-jump-to]', { hidden: true });
  check('jump_to_opens_original_conversation_id', new URL(page.url()).searchParams.get('conversation_id') === convId);
  await page.click('[data-sidebar-search]');
  await page.waitForSelector('[data-jump-to] input');
  await page.type('[data-jump-to] input', 'Hoc-lieu');
  await page.click(`[data-jump-document="${docId}"]`);
  await page.waitForSelector('[data-reader-pane]');
  check('jump_to_source_uses_existing_reader', !await page.$('[data-jump-to]'));
  await page.click('[data-reader-pane] button[aria-label="Đóng trình đọc"]');
  await page.waitForSelector('[data-reader-pane]', { hidden: true });
  await page.click('[data-conversation-search-toggle]');
  await page.waitForSelector('[data-conversation-search]');
  await page.type('[data-conversation-search]', 'khong tim thay');
  check('sidebar_search_filters_real_conversation_index', (await page.$$('[data-conversation-id]')).length === 0);
  await page.keyboard.press('Escape');
  await page.waitForSelector('[data-conversation-search]', { hidden: true });
  await page.click('[data-conversation-sort]');
  await page.waitForSelector('[data-conversation-sort-menu]');
  check('sidebar_sort_opens_explicit_checked_options', await page.$eval('[data-sort-by="updatedAt"]', el => el.getAttribute('aria-checked') === 'true'));
  await page.click('[data-sort-by="createdAt"]');
  await page.waitForSelector('[data-conversation-sort-menu]', { hidden: true });
  check('sidebar_sort_switches_to_created_time', await page.$eval('[data-conversation-sort]', el => el.title === 'Thời gian tạo'));
  const sortFixture = await page.evaluate(async workspaceId => {
    const suffix = '/src/lib/queryClient.ts';
    const url = performance.getEntriesByType('resource').find(entry => new URL(entry.name).pathname === suffix)?.name || suffix;
    const { queryClient, QUERY_KEYS } = await import(url);
    const key = QUERY_KEYS.conversations(workspaceId, false);
    const original = queryClient.getQueryData(key);
    const now = Date.now();
    const a = { id: 'sort-fixture-a', workspaceId, title: 'Sort fixture A', createdAt: new Date(now - 172800000).toISOString(), updatedAt: new Date(now - 1000).toISOString(), messageCount: 0 };
    const b = { ...a, id: 'sort-fixture-b', title: 'Sort fixture B', createdAt: new Date(now - 3600000).toISOString(), updatedAt: new Date(now - 3600000).toISOString() };
    queryClient.setQueryData(key, [...original, a, b]);
    return original;
  }, ws);
  await page.waitForSelector('[data-conversation-id="sort-fixture-b"]');
  const sortOrder = () => page.$$eval('[data-conversation-id]', nodes => nodes.map(el => el.getAttribute('data-conversation-id')));
  const createdOrder = await sortOrder();
  await page.click('[data-conversation-sort]');
  await page.waitForSelector('[data-sort-by="updatedAt"]');
  await page.click('[data-sort-by="updatedAt"]');
  await page.waitForSelector('[data-conversation-sort-menu]', { hidden: true });
  const updatedOrder = await sortOrder();
  check('sort_changes_actual_row_order_not_just_tooltip', createdOrder.indexOf('sort-fixture-b') < createdOrder.indexOf('sort-fixture-a') && updatedOrder.indexOf('sort-fixture-a') < updatedOrder.indexOf('sort-fixture-b'), { createdOrder, updatedOrder });
  await page.evaluate(async ({ workspaceId, rows }) => {
    const suffix = '/src/lib/queryClient.ts';
    const url = performance.getEntriesByType('resource').find(entry => new URL(entry.name).pathname === suffix)?.name || suffix;
    const { queryClient, QUERY_KEYS } = await import(url);
    queryClient.setQueryData(QUERY_KEYS.conversations(workspaceId, false), rows);
  }, { workspaceId: ws, rows: sortFixture });
  await page.click('[data-new-conversation]');
  await page.waitForSelector('[data-chat-main][data-empty=true] [data-chat-starters]');
  const emptyGeometry = await page.evaluate(() => {
    const composer = document.querySelector('[data-chat-composer]').getBoundingClientRect();
    const greeting = document.querySelector('.chat-welcome').getBoundingClientRect();
    return { top: composer.top, bottom: composer.bottom, greetingBottom: greeting.bottom, width: document.querySelector('.chat-composer-shell').getBoundingClientRect().width, height: innerHeight };
  });
  check('empty_chat_greeting_and_composer_centered_like_reference', emptyGeometry.top > 150 && emptyGeometry.top < emptyGeometry.height * .6 && emptyGeometry.bottom < emptyGeometry.height - 100 && emptyGeometry.greetingBottom < emptyGeometry.top && emptyGeometry.width === 768, emptyGeometry);
  await page.screenshot({ path: path.join(output, 'chat-empty-desktop.png') }); result.screenshots.push('chat-empty-desktop.png');
  await page.click('[data-chat-starters] button');
  check('starter_uses_real_chat_draft_without_api_call', streamRequests.length === 0 && await page.$eval('[data-chat-input]', el => el.value.includes('Giải thích')));
  await page.click('[data-chat-sources]');
  await page.waitForSelector('.chat-source-popover .source-document');
  check('composer_has_scoped_source_picker', Boolean(await page.$('.chat-source-popover .source-row input[type=checkbox]')));
  check('chat_has_one_source_picker_without_legacy_category_filter', !await page.$('[data-chat-files]') && await page.$$eval('.chat-composer-options > button, .chat-composer-options > div > button', nodes => nodes.length === 2) && categoryReads.length === 0);
  await page.keyboard.press('Escape');
  await page.waitForSelector('.chat-source-popover', { hidden: true });
  await page.click('[data-open-study]');
  await page.waitForSelector('[data-study-dock] [data-study-action]');
  check('book_opens_right_studio_not_learning_shelf_or_knowledge', new URL(page.url()).pathname === '/chat' && !await page.$('[data-learning-navigation]') && !await page.$('.workspace-desktop-navigation .source-explorer'));
  check('header_studio_book_has_active_state_and_tooltip', await page.$eval('[data-open-study]', el => el.getAttribute('aria-expanded') === 'true' && el.getAttribute('aria-label') === 'Tác vụ và kết quả'));
  await page.screenshot({ path: path.join(output, 'sidebar-studio-desktop.png') }); result.screenshots.push('sidebar-studio-desktop.png');
  await page.click('[data-chat-model-toggle]');
  await page.waitForSelector('[data-chat-model-popover]');
  const desktopModel = await modelPopoverGeometry(page);
  check('model_popover_is_portalled_fits_and_not_clipped_by_studio', desktopModel.portalled && desktopModel.fits && desktopModel.uncovered, desktopModel);
  check('model_quota_is_compact_and_unavailable_option_disabled', await page.$eval('[data-chat-model-option="fixture-model"]', el => el.textContent.includes('98,7%') && el.scrollWidth <= el.clientWidth) && await page.$eval('[data-chat-model-option="disabled-fixture-model"]', el => el.disabled && el.scrollWidth <= el.clientWidth));
  await page.screenshot({ path: path.join(output, 'model-popover-studio-desktop.png') }); result.screenshots.push('model-popover-studio-desktop.png');
  await page.setViewport({ width: 1180, height: 960 });
  const narrowModel = await modelPopoverGeometry(page);
  check('model_popover_stays_inside_narrow_chat_with_studio', narrowModel.fits && narrowModel.uncovered, narrowModel);
  await page.click('[data-chat-model-option="fixture-model"]');
  await page.waitForSelector('[data-chat-model-popover]', { hidden: true });
  check('portalled_model_option_selects_without_outside_click_race', await page.$eval('[data-chat-model-toggle]', el => el.textContent.includes('Fixture model')));
  await page.setViewport({ width: 1440, height: 960 });
  await page.click('[data-open-study]');
  await page.waitForSelector('[data-study-dock]', { hidden: true });
  await page.click(`[data-conversation-id="${convId}"]`);
  await page.waitForFunction(() => document.querySelector('[data-chat-main]')?.innerText.includes('Nội dung kiểm thử có nguồn'));
  check('sidebar_opens_saved_conversation_without_duplicate', await page.$$eval('[data-chat-main] .group', nodes => nodes.length === 2));
  await page.focus('[data-chat-input]'); await page.keyboard.down('Control'); await page.keyboard.press('KeyA'); await page.keyboard.up('Control'); await page.keyboard.press('Backspace');
  check('desktop_global_header_removed', !await page.$('.workspace-topbar') && !await page.$('.workspace-mobile-bar') && await page.$eval('[data-chat-main]', el => el.getBoundingClientRect().top < 24));
  check('workspace_and_notifications_live_in_sidebar', Boolean(await page.$('.workspace-desktop-navigation [data-workspace-controls] [role=combobox]')) && Boolean(await page.$('.workspace-desktop-navigation [aria-label="Thông báo"]')));
  await page.click('.workspace-desktop-navigation [role=combobox]');
  await page.waitForSelector('[cmdk-list]');
  check('workspace_picker_preserved_after_header_removal', await page.$eval('[cmdk-list]', el => el.innerText.includes('Không gian kiểm thử')));
  await page.keyboard.press('Escape');
  await page.waitForSelector('[cmdk-list]', { hidden: true });
  await page.click('button[aria-label="Thu gọn điều hướng"]');
  await page.waitForSelector('.workspace-navigation-rail');
  check('collapsed_sidebar_remains_keyboard_reachable', (await page.$$('.workspace-navigation-rail a')).length === 5);
  check('collapsed_sidebar_uses_chat_header_studio_book', !await page.$('.workspace-navigation-rail [data-open-study]') && Boolean(await page.$('.chat-session-toolbar [data-open-study]')));
  check('collapsed_sidebar_keeps_account_identity_at_bottom', Boolean(await page.$('.workspace-navigation-rail [data-sidebar-account][aria-label*="FE Fixture"]')));
  await page.click('button[aria-label="Mở điều hướng"]');
  await page.waitForSelector('.workspace-desktop-navigation');
  check('chat_model_and_source_controls_moved_to_composer', Boolean(await page.$('.chat-composer-shell [data-chat-model-toggle]')) && !await page.$('.chat-session-toolbar [data-chat-model-toggle]'));
  await page.evaluate(() => document.fonts.ready);
  const chatTypography = await page.evaluate(() => ({
    font: getComputedStyle(document.querySelector('[data-workspace-shell]')).fontFamily,
    title: getComputedStyle(document.querySelector('.chat-session-title')).fontFamily,
    titleSize: getComputedStyle(document.querySelector('.chat-session-title')).fontSize,
    sidebar: document.querySelector('.workspace-desktop-navigation').getBoundingClientRect().width,
    composerWidth: document.querySelector('.chat-composer-shell').getBoundingClientRect().width,
    radius: getComputedStyle(document.querySelector('[data-chat-composer]')).borderRadius,
    fonts: document.fonts.check('14px "Geist Variable"') && document.fonts.check('17px "Lora Variable"'),
  }));
  check('workspace_chat_font_and_layout_contract', chatTypography.font.includes('Geist Variable') && chatTypography.title.includes('Geist Variable') && chatTypography.titleSize === '14px' && chatTypography.sidebar === 272 && chatTypography.composerWidth <= 960 && chatTypography.radius === '16px' && chatTypography.fonts, chatTypography);
  check('composer_has_one_surface_and_context_inside', await page.$eval('[data-chat-composer]', el => Boolean(el.querySelector('.chat-composer-options-host')) && !el.parentElement.querySelector('[class*=composerLowerBar]')));
  check('workspace_selector_text_is_not_primary_button_white', await page.$eval('.workspace-desktop-navigation [role=combobox]', el => getComputedStyle(el).color !== 'rgb(255, 255, 255)'));
  check('notification_and_workspace_do_not_overlap', await page.evaluate(() => {
    const workspace = document.querySelector('.workspace-desktop-navigation [role=combobox]').getBoundingClientRect();
    const bell = document.querySelector('.workspace-desktop-navigation .workspace-notification-trigger').getBoundingClientRect();
    return workspace.right <= bell.left + 1 && bell.bottom <= 52;
  }));
  await page.type('[data-chat-input]', 'Dòng một');
  await page.keyboard.down('Shift'); await page.keyboard.press('Enter'); await page.keyboard.up('Shift');
  await page.keyboard.type('Dòng hai');
  check('chat_composer_supports_multiline_without_sending', streamRequests.length === 0 && await page.$eval('[data-chat-input]', el => el.value.includes('\n')));
  await page.focus('[data-chat-input]'); await page.keyboard.down('Control'); await page.keyboard.press('KeyA'); await page.keyboard.up('Control'); await page.keyboard.press('Backspace');
  await page.screenshot({ path: path.join(output, 'chat-desktop.png') }); result.screenshots.push('chat-desktop.png');
  await page.click('[data-sidebar-sources]');
  await page.waitForSelector('.workspace-desktop-navigation .source-document');
  await page.click('.workspace-desktop-navigation .source-document');
  await page.waitForSelector('[data-reader-pane] .embedded-document-viewer');
  check('document_opens_beside_chat', Boolean(await page.$('[data-chat-main]')) && Boolean(await page.$('[data-reader-pane]')));
  await page.screenshot({ path: path.join(output, 'reader-desktop.png') }); result.screenshots.push('reader-desktop.png');
  await page.click('button[aria-label="Đóng trình đọc"]');
  await page.waitForSelector('[data-reader-pane]', { hidden: true });
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  await page.click('[data-chat-main] button[aria-label="Nguồn 1"]');
  await page.waitForFunction(title => document.querySelector('[data-reader-pane]')?.innerText.includes(title), {}, document.title);
  check('citation_opens_workspace_reader', true);
  await page.click('button[aria-label="Đóng trình đọc"]');
  await page.$eval('[data-chat-input]', (el) => { el.value = ''; el.focus(); });
  await page.type('[data-chat-input]', 'Câu hỏi kiểm thử mới');
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => document.querySelector('[data-chat-main]')?.innerText.includes('Phản hồi SSE kiểm thử'));
  check('send_uses_p3_auto_and_keeps_unified_contract', streamRequests.length === 1 && streamRequests[0].execution_mode === 'auto' && streamRequests[0].agent_variant === 'p3' && !('rag_only' in streamRequests[0]));
  check('chat_sends_exact_model_selected_from_portal', streamRequests[0]?.model === 'fixture-model');
  await page.waitForFunction(() => !document.querySelector('[data-chat-input]')?.disabled);
  await page.click('.workspace-desktop-navigation .source-all');
  await page.type('[data-chat-input]', 'Không được tự mở rộng nguồn');
  await page.keyboard.press('Enter');
  await new Promise(resolve => setTimeout(resolve, 400));
  check('empty_source_selection_never_sends_or_widens_scope', streamRequests.length === 1);
  await page.click('.workspace-desktop-navigation .source-row input[type=checkbox]');
  await page.keyboard.press('Escape');
  await page.focus('[data-chat-input]');
  await page.keyboard.press('Enter');
  await page.waitForFunction(() => document.querySelectorAll('[data-chat-main] .group').length >= 6);
  check('selected_source_id_reaches_stream_payload', streamRequests.length === 2 && streamRequests[1].document_ids?.length === 1 && streamRequests[1].document_ids[0] === docId);
  await page.click('[data-sidebar-home]');
  await page.waitForSelector(`[data-conversation-menu="${convId}"]`);
  await page.click(`[data-conversation-menu="${convId}"]`);
  await page.waitForSelector('[data-conversation-actions]');
  check('conversation_actions_live_on_sidebar_item_not_old_dialog', !await page.$('[data-chat-conversations]') && await page.$eval('[data-conversation-actions]', el => el.innerText.includes('Ghim') && el.innerText.includes('Lưu trữ') && el.innerText.includes('ghi chú')));
  await page.screenshot({ path: path.join(output, 'conversation-menu-desktop.png') }); result.screenshots.push('conversation-menu-desktop.png');
  await page.keyboard.press('Escape');
  await page.waitForSelector('[data-conversation-actions]', { hidden: true });
  for (const control of ['images', 'memory', 'search']) {
    await page.click(`[data-chat-${control}]`);
    await page.waitForSelector('[role=dialog]');
    check(`header_${control}_opens_existing_tool_without_old_history`, !await page.$('.conversation-scrollbar') && await page.$eval('[role=dialog]', el => el.innerText.trim().length > 10));
    await page.$eval('[data-chat-details]', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
    check(`header_${control}_panel_matches_studio_chrome`, await page.$eval('[data-chat-details]', el => {
      const header = el.querySelector('.chat-panel-header'); const title = header.querySelector('h2, h3'); const s = getComputedStyle(el);
      return el.getBoundingClientRect().width === 350 && header.getBoundingClientRect().height === 52 && getComputedStyle(title).fontSize === '14px' && getComputedStyle(title).fontWeight === '400' && s.borderRadius === '0px' && s.boxShadow === 'none' && s.borderLeftWidth === '1px';
    }));
    if (control === 'search') {
      check('search_toolbar_matches_52px_panel_header', await page.$eval('[data-search-toolbar]', el => el.getBoundingClientRect().height === 52 && el.getBoundingClientRect().height === el.parentElement.querySelector('.chat-panel-header').getBoundingClientRect().height));
      check('search_modes_and_input_share_one_compact_row', await page.$eval('[data-search-controls]', el => {
        const mode = el.querySelector('[role=group]').getBoundingClientRect(); const input = el.querySelector('input').getBoundingClientRect();
        return Math.abs(mode.top - input.top) <= 1 && mode.height === 32 && input.height === 32 && input.right <= mode.left && mode.right <= el.getBoundingClientRect().right + 1 && input.width > 150;
      }));
      await page.type('[data-chat-details] input[type=text]', 'kiem thu');
      await page.waitForSelector('[data-search-result]');
      await page.click('[data-search-result] > button');
      check('progressive_search_has_read_without_redundant_context', await page.$eval('[data-search-result]', el => el.querySelectorAll('button').length === 2 && !el.textContent.includes('Ngữ cảnh')));
      await page.hover('[data-search-result]');
      await new Promise(resolve => setTimeout(resolve, 180));
      check('search_result_has_studio_border_hover_without_shadow', await page.$eval('[data-search-result]', el => getComputedStyle(el).borderRadius === '8px' && getComputedStyle(el).borderTopWidth === '1px' && getComputedStyle(el).boxShadow === 'none' && getComputedStyle(el).transitionProperty.includes('border-color')));
      await page.click('[data-search-result] > div > button');
      await page.waitForFunction(() => document.querySelector('[data-search-result]')?.textContent.includes('Nội dung chunk đầy đủ'));
      check('search_read_still_loads_chunk_in_current_workspace', searchReads.some(row => row.workspaceId === ws) && searchReads.some(row => row.endpoint.endsWith('/details')));
    }
    await page.screenshot({ path: path.join(output, `chat-panel-${control}-desktop.png`) }); result.screenshots.push(`chat-panel-${control}-desktop.png`);
    await page.keyboard.press('Escape');
    await page.waitForSelector('[role=dialog]', { hidden: true });
  }
  if (panelsOnly) {
    await page.setViewport({ width: 390, height: 844 });
    for (const control of ['memory', 'images', 'search']) {
      await page.click(`[data-chat-${control}]`);
      await page.waitForSelector('[data-chat-details]');
      await page.$eval('[data-chat-details]', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
      check(`focused_mobile_${control}_matches_studio_width_and_header`, await page.$eval('[data-chat-details]', el => { const r = el.getBoundingClientRect(); return Math.abs(r.width - innerWidth) <= 1 && r.left >= -1 && r.right <= innerWidth + 1 && el.querySelector('.chat-panel-header').getBoundingClientRect().height === 52; }));
      if (control === 'search') {
        check('mobile_search_modes_and_input_stay_on_same_row', await page.$eval('[data-search-controls]', el => { const mode = el.querySelector('[role=group]').getBoundingClientRect(); const input = el.querySelector('input').getBoundingClientRect(); return Math.abs(mode.top - input.top) <= 1 && mode.right <= innerWidth && input.right <= mode.left; }));
        check('mobile_search_toolbar_matches_52px_header', await page.$eval('[data-search-toolbar]', el => el.getBoundingClientRect().height === 52 && el.getBoundingClientRect().height === el.parentElement.querySelector('.chat-panel-header').getBoundingClientRect().height));
      }
      await page.screenshot({ path: path.join(output, `chat-panel-${control}-mobile.png`) }); result.screenshots.push(`chat-panel-${control}-mobile.png`);
      await page.keyboard.press('Escape');
      await page.waitForSelector('[data-chat-details]', { hidden: true });
    }
    check('no_uncaught_browser_errors', result.errors.length === 0, result.errors);
    check('no_fixture_requests_escaped_or_were_unhandled', result.unhandled.length === 0, result.unhandled);
    return;
  }
  await page.type('[data-chat-input]', 'SOURCE_NAVIGATION_DRAFT');
  await page.click('[data-chat-sources]');
  await page.waitForSelector('.chat-source-popover .source-document');
  await page.$eval('.chat-source-popover', async el => { await Promise.all(el.getAnimations({ subtree: true }).filter(animation => animation.effect?.getTiming().iterations !== Infinity).map(animation => animation.finished.catch(() => {}))); });
  await page.screenshot({ path: path.join(output, 'chat-source-desktop.png') }); result.screenshots.push('chat-source-desktop.png');
  check('single_source_picker_opens_authorized_workspace_sources', Boolean(await page.$('.chat-source-popover .source-document')));
  await page.click('.chat-source-popover a[aria-label="Thêm học liệu"]');
  await page.waitForFunction(() => location.pathname === '/knowledge');
  await page.waitForSelector('.chat-source-popover', { hidden: true });
  await page.waitForSelector('.knowledge-categories');
  check('source_plus_closes_popover_and_keeps_categories_in_knowledge', Boolean(await page.$('.knowledge-categories')));
  await sidebarRoute('/chat');
  check('return_to_chat_does_not_reopen_source_popover', !await page.$('.chat-source-popover'));
  check('source_navigation_preserves_chat_draft', await page.$eval('[data-chat-input]', el => el.value === 'SOURCE_NAVIGATION_DRAFT'));
  await page.focus('[data-chat-input]'); await page.keyboard.down('Control'); await page.keyboard.press('KeyA'); await page.keyboard.up('Control'); await page.keyboard.press('Backspace');
  await page.click('[data-chat-sources]');
  await page.waitForSelector('.chat-source-popover .source-manage');
  await page.click('.chat-source-popover .source-manage');
  await page.waitForFunction(() => location.pathname === '/knowledge');
  await page.waitForSelector('.chat-source-popover', { hidden: true });
  check('manage_sources_link_closes_popover', true);
  await sidebarRoute('/chat');
  await page.click('[data-chat-sources]');
  await page.waitForSelector('.chat-source-popover .source-search input');
  await page.type('.chat-source-popover .source-search input', 'NO_SOURCE_FIXTURE_MATCH');
  await page.waitForSelector('.chat-source-popover .source-empty a');
  await page.click('.chat-source-popover .source-empty a');
  await page.waitForFunction(() => location.pathname === '/knowledge');
  await page.waitForSelector('.chat-source-popover', { hidden: true });
  check('empty_source_link_closes_popover_on_knowledge', true);
  await sidebarRoute('/chat');
  await page.click('[data-chat-sources]');
  await page.waitForSelector('.chat-source-popover');
  await sidebarRoute('/analytics');
  await page.waitForFunction(() => location.pathname === '/analytics');
  await page.waitForSelector('.chat-source-popover', { hidden: true });
  check('unrelated_navigation_closes_persistent_chat_portal', true);
  await sidebarRoute('/chat');
  await page.click('.chat-composer-add > button');
  await page.waitForFunction(() => [...document.querySelectorAll('.chat-composer-add button')].some(el => el.textContent.includes('Học liệu')));
  await page.evaluate(() => [...document.querySelectorAll('.chat-composer-add button')].find(el => el.textContent.includes('Học liệu')).click());
  await page.waitForFunction(() => location.pathname === '/knowledge');
  check('composer_plus_materials_closes_its_menu_on_navigation', !await page.$('.chat-composer-add .absolute') && !await page.$('.chat-source-popover'));
  await sidebarRoute('/chat');
  await page.setViewport({ width: 390, height: 844 });
  await page.click('[data-chat-sources]');
  await page.waitForSelector('.chat-source-popover a[aria-label="Thêm học liệu"]');
  await page.$eval('.chat-source-popover', async el => { await Promise.all(el.getAnimations({ subtree: true }).filter(animation => animation.effect?.getTiming().iterations !== Infinity).map(animation => animation.finished.catch(() => {}))); });
  await page.screenshot({ path: path.join(output, 'chat-source-mobile.png') }); result.screenshots.push('chat-source-mobile.png');
  await page.click('.chat-source-popover a[aria-label="Thêm học liệu"]');
  await page.waitForFunction(() => location.pathname === '/knowledge');
  await page.waitForSelector('.chat-source-popover', { hidden: true });
  check('mobile_source_plus_closes_popover_on_knowledge', true);
  await page.evaluate(() => { history.pushState({}, '', '/chat'); dispatchEvent(new PopStateEvent('popstate')); });
  await page.waitForSelector('[data-chat-main]');
  check('mobile_return_to_chat_keeps_source_popover_closed', !await page.$('.chat-source-popover'));
  await page.setViewport({ width: 1440, height: 960 });
  await page.waitForSelector('.workspace-desktop-navigation [data-sidebar-home]');
  await page.click('.workspace-desktop-navigation [data-sidebar-home]');
  await page.waitForSelector(`[data-conversation-menu="${convId}"]`);
  const conversationAction = async label => {
    await page.click(`[data-conversation-menu="${convId}"]`);
    await page.waitForSelector('[data-conversation-actions] [role=menuitem]');
    await page.evaluate(label => [...document.querySelectorAll('[data-conversation-actions] [role=menuitem]')].find(el => el.textContent.includes(label)).click(), label);
  };
  await conversationAction('Ghim');
  await page.waitForFunction(id => document.querySelector(`[data-conversation-row="${id}"] svg.lucide-pin`), {}, convId);
  check('sidebar_pin_is_persisted_and_grouped', conversation.is_pinned === true);
  await conversationAction('Bỏ ghim');
  await page.waitForFunction(id => !document.querySelector(`[data-conversation-row="${id}"] svg.lucide-pin`), {}, convId);
  await conversationAction('ghi chú');
  await page.waitForSelector('[role=dialog] textarea');
  await page.type('[role=dialog] textarea', 'SIDEBAR_NOTE_FIXTURE');
  failConversationNote = true;
  await page.click('[data-confirm-conversation-action]');
  await page.waitForSelector('[role=dialog] [role=alert]');
  check('sidebar_note_error_keeps_editor_and_original_data', !conversation.note && await page.$eval('[role=dialog] textarea', el => el.value === 'SIDEBAR_NOTE_FIXTURE'));
  failConversationNote = false;
  await page.click('[data-confirm-conversation-action]');
  await page.waitForSelector('[role=dialog]', { hidden: true });
  check('sidebar_note_saves_through_existing_api', conversation.note === 'SIDEBAR_NOTE_FIXTURE');
  await page.screenshot({ path: path.join(output, 'sidebar-conversation-actions.png') }); result.screenshots.push('sidebar-conversation-actions.png');
  await conversationAction('Lưu trữ');
  await page.waitForFunction(id => !document.querySelector(`[data-conversation-id="${id}"]`), {}, convId);
  check('sidebar_archive_removes_active_chat_without_deleting_history', conversation.is_archived === true && messages.length >= 6 && !await page.$('[data-conversation-timeline] [aria-current=page]'));
  await page.evaluate(() => { history.pushState({}, '', '/settings?section=archived'); dispatchEvent(new PopStateEvent('popstate')); });
  await page.waitForSelector(`[data-archived=true] [data-conversation-menu="${convId}"]`);
  await page.click(`[data-archived=true] [data-conversation-menu="${convId}"]`);
  await page.waitForSelector('[data-conversation-actions]');
  await page.evaluate(() => [...document.querySelectorAll('[data-conversation-actions] [role=menuitem]')].find(el => el.textContent.includes('Hủy lưu trữ')).click());
  await page.waitForFunction(id => document.querySelector(`.workspace-desktop-navigation [data-conversation-id="${id}"]`), {}, convId);
  check('settings_archived_view_can_restore_existing_chat', conversation.is_archived === false);
  await page.click(`.workspace-desktop-navigation [data-conversation-id="${convId}"]`);
  await page.waitForSelector('[data-chat-main] [data-edit-message]');
  await conversationAction('bong bóng');
  await page.waitForSelector('[data-floating-chat]');
  check('sidebar_bubble_action_opens_widget_on_chat_page', await page.$eval('[data-floating-chat]', el => el.innerText.includes('Hội thoại kiểm thử')));
  await page.setViewport({ width: 390, height: 844 });
  check('floating_chat_fits_mobile_viewport', await page.$eval('[data-floating-chat]', el => { const b = el.getBoundingClientRect(); return b.left >= 0 && b.right <= innerWidth && b.bottom <= innerHeight; }));
  await page.click('[data-floating-chat] button[title="Đóng"]');
  await page.setViewport({ width: 1440, height: 960 });
  const disposableIds = [2, 3, 4].map(index => `40000000-0000-4000-8000-${String(index).padStart(12, '0')}`);
  for (const [index, id] of disposableIds.entries()) extraConversations.push({ ...conversation, id, title: `Disposable sidebar fixture ${index + 1}`, note: null, is_archived: false });
  await page.evaluate(async ws => {
    const suffix = '/src/lib/queryClient.ts';
    const url = performance.getEntriesByType('resource').filter(entry => new URL(entry.name).pathname === suffix).at(-1)?.name || suffix;
    const { queryClient } = await import(url);
    await queryClient.invalidateQueries({ queryKey: ['conversations', ws] });
  }, ws);
  const deleteDisposable = async id => {
    await page.click(`[data-conversation-menu="${id}"]`);
    await page.waitForSelector('[data-conversation-actions]');
    await page.evaluate(() => [...document.querySelectorAll('[data-conversation-actions] [role=menuitem]')].find(el => el.textContent.includes('Xóa')).click());
    await page.waitForSelector('[data-confirm-conversation-action]');
  };
  await page.waitForSelector(`[data-conversation-menu="${disposableIds[0]}"]`);
  await deleteDisposable(disposableIds[0]);
  await page.keyboard.press('Escape');
  await page.waitForSelector('[data-confirm-conversation-action]', { hidden: true });
  check('sidebar_delete_cancel_performs_no_delete', !extraConversations[0].deleted && !conversationMutations.some(item => item.method === 'DELETE'));
  await deleteDisposable(disposableIds[0]);
  await page.click('[data-confirm-conversation-action]');
  await page.waitForSelector(`[data-conversation-menu="${disposableIds[0]}"]`, { hidden: true });
  await page.waitForSelector('[data-confirm-conversation-action]', { hidden: true });
  check('sidebar_single_delete_removes_only_confirmed_chat', extraConversations[0].deleted === true && !conversation.deleted && !extraConversations[1].deleted);
  await page.click('.workspace-desktop-navigation [data-conversation-select]');
  for (const id of disposableIds.slice(1)) await page.click(`[data-conversation-row="${id}"] input[type=checkbox]`);
  await page.click('.workspace-desktop-navigation [data-conversation-bulk-delete]');
  await page.waitForSelector('[data-confirm-conversation-action]');
  await page.click('[data-confirm-conversation-action]');
  await page.waitForSelector('[data-confirm-conversation-action]', { hidden: true });
  check('sidebar_bulk_delete_keeps_unselected_chat', extraConversations.every(row => row.deleted) && !conversation.deleted && conversationMutations.some(item => item.endpoint.endsWith('/bulk-delete') && item.payload.conversation_ids.length === 2));
  await page.waitForFunction(() => !document.querySelector('[data-chat-input]')?.disabled);
  await page.click('[data-edit-message]');
  await page.waitForSelector('[data-chat-edit-save]');
  check('original_inline_edit_controls_reachable', Boolean(await page.$('[data-chat-main] textarea')));
  await page.$eval('[data-chat-main] textarea', el => el.focus());
  await page.keyboard.down('Control'); await page.keyboard.press('KeyA'); await page.keyboard.up('Control');
  await page.keyboard.type('EDIT_FIXTURE_MUST_NOT_REPLACE_OLD_BRANCH');
  await page.click('[data-chat-edit-save]');
  await page.waitForFunction(() => !document.querySelector('[data-chat-input]')?.disabled);
  await new Promise(resolve => setTimeout(resolve, 400));
  check('edit_error_keeps_original_messages_without_duplicate_answer', editRequests === 1 && await page.$eval('[data-chat-main]', el => el.innerText.includes('Tóm tắt học liệu kiểm thử.') && !el.innerText.includes('EDIT_FIXTURE_MUST_NOT_REPLACE_OLD_BRANCH')));
  await sidebarRoute('/knowledge');
  await page.waitForFunction(() => location.pathname === '/knowledge');
  await page.click('[data-open-study]');
  await page.waitForSelector('[data-study-dock] [data-study-action]');
  check('sidebar_book_opens_studio_from_another_page', new URL(page.url()).pathname === '/chat');
  await page.click('[data-open-study]');
  await page.waitForFunction(() => new URLSearchParams(location.search).get('study') !== '1');
  check('sidebar_book_toggles_panel_without_a_task_page', !await page.$('.workspace-nav a[href="/chat?study=1"]'));
  await page.click('[data-open-study]');
  await page.waitForSelector('[data-study-dock] [data-study-action]');
  check('studio_beside_chat_not_separate_page', new URL(page.url()).pathname === '/chat' && Boolean(await page.$('[data-chat-main]')));
  const actions = await page.$$eval('[data-study-actions]', nodes => [...new Set(nodes.flatMap(node => node.dataset.studyActions.split(',')))]);
  check('all_16_study_actions_have_visible_launchers', actions.length === 16, actions);
  check('studio_is_compact', await page.$eval('[data-study-dock]', el => el.getBoundingClientRect().width <= 360));
  check('chat_and_studio_headers_share_52px_height', await page.evaluate(() => ['.chat-session-toolbar', '[data-study-dock] > header'].every(selector => document.querySelector(selector).getBoundingClientRect().height === 52)));
  await page.click('[data-study-action="summary"]');
  await page.waitForSelector('[data-study-submit]');
  await page.$eval('[data-study-config]', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
  check('task_config_portalled_centered_and_with_overlay', await page.$eval('[data-study-config]', el => {
    const b = el.getBoundingClientRect();
    return !el.closest('.study-chat') && getComputedStyle(el).position === 'fixed' && Math.abs((b.left + b.right) / 2 - innerWidth / 2) < 2 && b.top >= 0 && b.bottom <= innerHeight;
  }));
  await page.screenshot({ path: path.join(output, 'studio-config-desktop.png') }); result.screenshots.push('studio-config-desktop.png');
  check('task_config_in_dialog_not_old_three_column_page', Boolean(await page.$('[role=dialog] [data-study-submit]')) && !await page.$('.study-configuration'));
  check('study_inherits_chat_source_selection', await page.$eval('[data-study-source]', el => el.checked));
  await page.locator('[data-study-model]').click(); await page.waitForSelector('[role=listbox]');
  await page.$$eval('[role=option]', els => els.find(el => el.textContent.includes('Fixture model')).click());
  await page.click('[data-study-source]');
  await page.waitForFunction(() => !document.querySelector('[data-study-source]').checked);
  await page.click('[data-study-submit]');
  await new Promise(resolve => setTimeout(resolve, 250));
  check('empty_study_selection_never_broadens_or_creates', studyRequests.length === 0);
  check('toast_does_not_intercept_task_submit', await page.$eval('[data-study-submit]', el => {
    const box = el.getBoundingClientRect();
    return el.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));
  }));
  await page.click('[data-study-source]');
  await page.waitForFunction(() => document.querySelector('[data-study-source]').checked);
  const studyCreated = page.waitForRequest(request => request.url().endsWith('/study/runs') && request.method() === 'POST');
  await page.click('[data-study-submit]');
  await studyCreated;
  await page.waitForFunction(() => !document.querySelector('[data-study-submit]'));
  await page.waitForSelector('[data-study-result^="run-"]');
  check('study_create_keeps_scoped_sources_and_idempotency', studyRequests.length === 1 && studyRequests[0].document_ids?.[0] === docId && Boolean(studyRequests[0].idempotency_key));
  check('studio_keeps_manual_model_selection', studyRequests[0].model === 'fixture-model');
  check('results_below_task_tiles', await page.evaluate(() => document.querySelector('.studio-result-section').getBoundingClientRect().top >= document.querySelector('.studio-actions').getBoundingClientRect().bottom));
  check('studio_split_into_equal_height_halves', await page.evaluate(() => {
    const top = document.querySelector('.studio-actions').getBoundingClientRect();
    const bottom = document.querySelector('.studio-result-section').getBoundingClientRect();
    return Math.abs(top.height - bottom.height) <= 2 && bottom.top >= top.bottom - 1;
  }));
  for (let index = 0; index < 24; index++) runs.push({ ...runs[0], id: `71000000-0000-4000-8000-${String(index).padStart(12, '0')}`, title: `Tác vụ fixture ${index + 1}` });
  await page.click('.studio-result-section button[aria-label="Làm mới"]');
  await page.waitForFunction(() => document.querySelectorAll('[data-study-result]').length >= 20);
  check('studio_halves_scroll_independently', await page.evaluate(() => {
    const top = document.querySelector('.studio-actions');
    const bottom = document.querySelector('.studio-results-scroll');
    top.scrollTop = 150;
    const actualTop = top.scrollTop;
    const isolatedTop = top.scrollTop > 0 && bottom.scrollTop === 0;
    bottom.scrollTop = 200;
    const isolatedBottom = bottom.scrollTop > 0 && top.scrollTop === actualTop;
    top.scrollTop = 0; bottom.scrollTop = 0;
    return isolatedTop && isolatedBottom;
  }));
  check('studio_task_and_result_items_have_8px_borders', await page.$$eval('.studio-action, .studio-result', items => items.length >= 16 && items.every(el => getComputedStyle(el).borderRadius === '8px' && getComputedStyle(el).borderTopWidth === '1px')));
  const lightScroll = await scrollTheme(page);
  check('all_scroll_regions_and_code_share_light_theme', lightScroll.scheme === 'light' && lightScroll.matching && lightScroll.codeScrolls, lightScroll);
  const configs = [];
  for (const action of actions) {
    await page.click(`[data-study-action="${action}"]`);
    await page.waitForSelector('[data-study-submit]');
    const geometry = await page.$eval('[data-study-config]', async el => {
      await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {})));
      const b = el.getBoundingClientRect();
      return b.left >= 0 && b.right <= innerWidth && b.top >= 0 && b.bottom <= innerHeight;
    });
    configs.push({ action, geometry, model: Boolean(await page.$('[data-study-model]')), sources: Boolean(await page.$('[data-study-source]')) });
    await page.keyboard.press('Escape');
    await page.waitForSelector('[role=dialog]', { hidden: true });
  }
  check('every_study_action_opens_its_working_config', configs.length === 16 && configs.every(config => config.geometry && config.model && config.sources), configs);
  check('studio_is_full_height_band_not_floating_card', await page.$eval('[data-study-dock]', el => parseFloat(getComputedStyle(el).borderRadius) === 0 && parseFloat(getComputedStyle(el).borderLeftWidth) === 1 && parseFloat(getComputedStyle(el).borderTopWidth) === 0));
  check('pending_results_never_offer_download', !await page.$('[data-study-result^="run-"] [data-study-download]'));
  for (const id of [`artifact-${artifactId}`, `quiz-${quizId}`, `flashcards-${deckId}`]) {
    await page.$eval(`[data-study-download="${id}"]`, el => el.scrollIntoView({ block: 'center' }));
    await page.click(`[data-study-download="${id}"]`);
    await page.waitForFunction(() => !document.querySelector('[data-study-download]:disabled'));
  }
  // Chrome writes asynchronously after the UI enables the download button.
  // Keep the exact three-file/content checks, but wait for completed OS writes.
  const downloadDeadline = Date.now() + 15000;
  while (Date.now() < downloadDeadline) {
    const pendingFiles = await readdir(downloadFolder);
    if (pendingFiles.length === 3 && pendingFiles.every(file => !file.endsWith('.crdownload'))) break;
    await new Promise(resolve => setTimeout(resolve, 100));
  }
  const files = await readdir(downloadFolder);
  check('row_downloads_deliver_artifact_quiz_and_flashcards', exportRequests.length === 1 && downloadRequests.length === 1 && files.length === 3 && files.filter(file => file.endsWith('.json')).length === 2 && (await readFile(path.join(downloadFolder, 'fixture-summary.md'), 'utf8')).includes('Nội dung tóm tắt'), { files, exports: exportRequests.length, downloads: downloadRequests.length });
  check('row_download_does_not_open_result_tab', !await page.$('[data-study-viewer]'));
  await page.type('[data-chat-input]', 'DRAFT_PRESERVED_BY_RESULT_TABS');
  await page.$eval(`[data-study-result="artifact-${artifactId}"] > button`, el => el.scrollIntoView({ block: 'center' }));
  await page.click(`[data-study-result="artifact-${artifactId}"] > button`);
  await page.waitForSelector('[data-study-center] [data-study-viewer]');
  check('result_opens_in_center_not_right_dock_or_dialog', !await page.$('[data-study-dock] [data-study-viewer]') && !await page.$('[role=dialog]') && await page.$eval('.study-chat-host', el => el.hidden));
  await page.$eval(`[data-study-result="quiz-${quizId}"] > button`, el => el.scrollIntoView({ block: 'center' }));
  await page.click(`[data-study-result="quiz-${quizId}"] > button`);
  await page.waitForFunction(() => document.querySelectorAll('.study-result-tabs [role=tab]').length === 3);
  check('multiple_result_tabs_keep_quiz_controls', await page.$eval('[data-study-viewer]', el => el.innerText.includes('Chọn đáp án kiểm thử?') && [...el.querySelectorAll('button')].some(button => button.textContent.includes('Đáp án A'))));
  check('result_viewer_header_is_52px_and_title_contained', await page.$eval('.study-result-header', el => el.getBoundingClientRect().height === 52 && el.querySelector('h2').getBoundingClientRect().right <= el.getBoundingClientRect().right && getComputedStyle(el.querySelector('h2')).textOverflow === 'ellipsis'));
  await page.evaluate(() => [...document.querySelectorAll('[data-study-viewer] button')].find(button => button.textContent.includes('Đáp án A')).click());
  await page.click('#study-chat-tab');
  await page.waitForFunction(() => !document.querySelector('.study-chat-host').hidden);
  check('chat_tab_preserves_chat_and_result_tabs', await page.$eval('.study-chat-host', el => !el.hidden) && (await page.$$('.study-result-tabs [role=tab]')).length === 3);
  const headerSizes = await page.evaluate(() => ['.chat-session-toolbar', '.study-tabs-toolbar', '[data-study-dock] > header', '.studio-result-section > header'].map(selector => ({ selector, height: document.querySelector(selector).getBoundingClientRect().height })));
  check('chat_studio_and_result_tab_headers_have_equal_height', headerSizes.every(item => item.height === 52), headerSizes);
  check('result_tabs_have_rounded_grouped_frames', await page.$$eval('.study-result-tab, #study-chat-tab', items => items.length === 3 && items.every(el => getComputedStyle(el).borderRadius === '8px' && el.getBoundingClientRect().height === 34)));
  await page.$eval('.studio-actions', el => { el.scrollTop = 0; });
  await page.screenshot({ path: path.join(output, 'studio-headers-light.png') }); result.screenshots.push('studio-headers-light.png');
  await page.evaluate(() => document.documentElement.classList.add('dark'));
  const darkScroll = await scrollTheme(page);
  check('all_scroll_regions_follow_dark_theme_without_white_tracks', darkScroll.scheme === 'dark' && darkScroll.matching && darkScroll.codeScrolls && darkScroll.expected !== lightScroll.expected && !darkScroll.expected.endsWith('rgb(255, 255, 255)'), darkScroll);
  await page.evaluate(async () => { await Promise.all(document.getAnimations().filter(animation => animation.effect?.getTiming().iterations !== Infinity).map(animation => animation.finished.catch(() => {}))); });
  await page.screenshot({ path: path.join(output, 'studio-headers-dark.png') }); result.screenshots.push('studio-headers-dark.png');
  await page.evaluate(() => document.documentElement.classList.remove('dark'));
  await page.focus('#study-chat-tab'); await page.keyboard.press('ArrowRight');
  await page.waitForSelector('[data-study-viewer]');
  check('result_tabs_support_keyboard_navigation', await page.$eval('[data-study-viewer]', el => el.innerText.includes('Nội dung tóm tắt')));
  await page.screenshot({ path: path.join(output, 'studio-result-desktop.png') }); result.screenshots.push('studio-result-desktop.png');
  await page.setViewport({ width: 1024, height: 960 });
  await page.waitForSelector('[data-study-dock]', { hidden: true });
  check('tablet_result_not_covered_by_studio', !await page.$('[role=dialog]') && await page.$eval('[data-study-viewer]', el => { const b = el.getBoundingClientRect(); return b.width > 400 && b.right <= innerWidth; }));
  await page.click('.study-show-studio');
  await page.waitForSelector('[role=dialog] [data-study-action]');
  await page.keyboard.press('Escape');
  await page.waitForSelector('[role=dialog]', { hidden: true });
  await page.setViewport({ width: 1440, height: 960 });
  await page.waitForSelector('[data-study-dock]');
  check('resizing_keeps_selected_result', Boolean(await page.$('[data-study-viewer]')) && (await page.$$('.study-result-tabs [role=tab]')).length === 3);
  await page.click(`[data-close-result="artifact-${artifactId}"]`);
  await page.click(`[data-close-result="quiz-${quizId}"]`);
  await page.waitForSelector('[data-study-viewer]', { hidden: true });
  check('closing_last_result_tab_returns_to_existing_chat', await page.$eval('.study-chat-host', el => !el.hidden) && !await page.$('.study-result-tabs'));
  check('chat_draft_survives_result_tabs_and_resize', await page.$eval('[data-chat-input]', el => el.value === 'DRAFT_PRESERVED_BY_RESULT_TABS'));
  await page.focus('[data-chat-input]');
  await page.keyboard.down('Control'); await page.keyboard.press('KeyA'); await page.keyboard.up('Control'); await page.keyboard.press('Backspace');
  await page.screenshot({ path: path.join(output, 'studio-desktop.png') }); result.screenshots.push('studio-desktop.png');
  await page.click('button[aria-label="Đóng tác vụ"]');
  for (const route of ['/knowledge', '/notebook', '/analytics', '/ai-config', '/settings', '/users']) {
    await sidebarRoute(route);
    await page.waitForFunction(route => location.pathname === route && (document.querySelector('#workspace-main')?.innerText.trim().length || 0) > 20, {}, ['/ai-config', '/users'].includes(route) ? '/settings' : route);
    await new Promise(resolve => setTimeout(resolve, 350));
    check(`route_${route}_renders`, await page.$eval('#workspace-main', el => el.innerText.trim().length > 20));
    await page.screenshot({ path: path.join(output, `${route.slice(1)}-desktop.png`) }); result.screenshots.push(`${route.slice(1)}-desktop.png`);
  }
  const originalQuiz = structuredClone(quizzes[0]);
  const originalDeck = structuredClone(decks[0]);
  const today = new Date().toISOString();
  quizzes[0].meta = { attempts: [{ score: 3, total: 4, percentage: 99, completed_at: today }] };
  decks[0].cards[0].status = 'review';
  const progressRoute = async suffix => {
    await page.goto(origin + '/analytics' + suffix, { waitUntil: 'networkidle2' });
    await page.waitForSelector('.learning-progress');
    await page.waitForSelector('.learning-loading', { hidden: true });
  };
  const progressShot = async name => { await page.screenshot({ path: path.join(output, name) }); result.screenshots.push(name); };
  const progressTab = async (index, view) => {
    await page.click(`.learning-tabs > button:nth-child(${index})`);
    await page.waitForSelector(`.learning-progress[data-learning-view=${view}]`);
  };
  await progressRoute('');
  check('learning_has_single_compact_title_and_four_unified_tabs', await page.$eval('.learning-progress', el => el.querySelectorAll('h1').length === 1 && el.querySelectorAll('.learning-tabs > button').length === 4));
  check('learning_toolbar_matches_chat_height_and_type', await page.$eval('.learning-header', el => {
    const title = el.querySelector('h1');
    return el.getBoundingClientRect().height === 52 && getComputedStyle(title).fontSize === '14px'
      && [...el.querySelectorAll('.learning-icon-button')].every(button => button.getBoundingClientRect().height === 30);
  }));
  check('learning_records_are_flat_rows_without_rounded_cards', await page.$eval('.learning-record', el => getComputedStyle(el).borderRadius === '0px' && getComputedStyle(el).borderTopWidth === '0px' && el.getBoundingClientRect().height < 110));
  check('learning_header_stays_fixed_when_content_scrolls', await page.evaluate(() => {
    const body = document.querySelector('.learning-body');
    const top = document.querySelector('.learning-header').getBoundingClientRect().top;
    body.scrollTop = 100;
    const stable = document.querySelector('.learning-header').getBoundingClientRect().top === top && getComputedStyle(body).overflowY === 'auto';
    body.scrollTop = 0;
    return stable;
  }));
  check('learning_no_synthetic_overall_mastery_score', await page.$eval('.learning-progress', el => !el.textContent.includes('/100') && el.querySelectorAll('.learning-metrics > div').length === 4));
  check('learning_uses_recorded_quiz_marks_not_cached_percentage', await page.$eval('.learning-metrics', el => el.innerText.includes('75%') && !el.innerText.includes('99%')));
  check('learning_due_deck_and_continue_records_visible', Boolean(await page.$('#learning-due-title')) && (await page.$$('[data-learning-record]')).length >= 3);
  check('learning_reports_bounded_history_coverage', await page.$eval('.learning-data-note', el => el.innerText.includes('1/1')));
  await progressShot('learning-overview-desktop.png');
  await progressTab(4, 'profile');
  check('learning_profile_replaces_operational_statistics', Boolean(await page.$('[data-learning-profile]')) && !await page.$('.learning-statistics') && !await page.$('.learning-task-list'));
  await progressShot('learning-profile-desktop.png');
  await progressTab(1, 'overview');
  await page.locator('.learning-type-select').click(); await page.waitForSelector('[role=option]');
  await (await page.$$('[role=option]'))[1].click();
  check('learning_kind_filter_selects_only_quizzes', (await page.$$('[data-learning-record=quiz]')).length === 1 && (await page.$$('.learning-section[aria-labelledby=learning-continue-title] [data-learning-record=flashcards]')).length === 0);
  await page.type('.learning-search input', 'NO_MATCH_FIXTURE');
  check('learning_search_has_empty_result_state', await page.$eval('.learning-section[aria-labelledby=learning-continue-title]', el => el.innerText.includes('Không tìm thấy bài học phù hợp')));
  await page.$eval('.learning-search input', el => { const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set; setter.call(el, ''); el.dispatchEvent(new Event('input', { bubbles: true })); });
  await page.waitForSelector('[data-learning-record=quiz]');
  await page.click('[data-learning-record=quiz]');
  await page.waitForSelector('.learning-progress[data-learning-view=practice]');
  await page.waitForFunction(() => document.querySelector('#learning-review')?.innerText.includes('Chọn đáp án kiểm thử?'));
  check('learning_record_opens_correct_quiz_with_deep_link', new URL(page.url()).searchParams.get('quiz') === quizId && await page.$eval('#learning-review', el => el.getBoundingClientRect().width > 600));
  await page.evaluate(() => [...document.querySelectorAll('#learning-review button')].find(el => el.textContent.includes('Đáp án A')).click());
  await progressTab(1, 'overview');
  await progressTab(2, 'practice');
  check('learning_tab_switch_preserves_unsent_quiz_answer', await page.$eval('#learning-review', el => el.innerText.includes('1/1 đã trả lời')));
  await progressShot('learning-practice-desktop.png');
  await page.evaluate(() => [...document.querySelectorAll('#learning-review button')].find(el => el.textContent.includes('Chấm điểm')).click());
  await page.waitForFunction(() => document.querySelector('#learning-review')?.innerText.includes('Kết quả lần làm này'));
  check('learning_quiz_still_submits_answers_with_idempotency', practiceRequests.some(item => item.endpoint.includes('/attempt') && item.payload.answers[0] === 0 && item.payload.idempotency_key && !('score' in item.payload)));
  await progressTab(1, 'overview');
  check('learning_overview_updates_from_server_quiz_response', await page.$eval('[data-learning-record=quiz]', el => el.innerText.includes('100%')));
  await page.click('[data-learning-record=flashcards]');
  await page.waitForFunction(() => document.querySelector('#learning-review')?.innerText.includes('Mặt trước kiểm thử'));
  await page.evaluate(() => [...document.querySelectorAll('#learning-review button')].find(el => el.textContent.includes('Đã thuộc')).click());
  await page.waitForFunction(() => document.querySelector('#learning-review')?.innerText.includes('0 cần ôn ngay'));
  await progressTab(1, 'overview');
  check('learning_card_review_updates_due_counts', !await page.$('#learning-due-title') && practiceRequests.some(item => item.payload.status === 'known' && item.payload.idempotency_key));
  await progressTab(3, 'activity');
  await page.waitForSelector('.learning-chart .recharts-surface');
  await page.click('.learning-header-actions button[aria-label="Hoạt động theo thời gian"]');
  await page.waitForSelector('[data-radix-popper-content-wrapper]');
  await page.evaluate(() => [...document.querySelectorAll('[data-radix-popper-content-wrapper] button')].find(el => el.textContent.includes('90')).click());
  check('learning_range_popover_selects_ninety_days', await page.$eval('.learning-header-actions', el => el.innerText.includes('90 ngày')));
  await progressShot('learning-activity-desktop.png');
  check('learning_history_excludes_generic_conversation_updates', !await page.$('.learning-activity-list .lucide-message-square-text'));
  for (const width of [390, 768, 1440]) {
    await page.setViewport({ width, height: 960 });
    await progressRoute('');
    check(`learning_overview_no_horizontal_overflow_${width}`, await page.$eval('.learning-progress', el => el.scrollWidth <= el.clientWidth + 1 && document.documentElement.scrollWidth <= innerWidth));
    if (width === 390) await progressShot('learning-overview-mobile.png');
    if (width === 390) {
      await progressTab(4, 'profile');
      check('learning_profile_and_compact_header_fit_mobile', await page.$eval('.learning-progress', el => el.scrollWidth <= el.clientWidth + 1 && el.querySelector('.learning-header').getBoundingClientRect().height === 52));
      await progressShot('learning-profile-mobile.png');
      await progressTab(1, 'overview');
    }
    await page.click('[data-learning-record=quiz]');
    await page.waitForSelector('.learning-progress[data-learning-view=practice]');
    check(`learning_practice_fits_and_can_scroll_${width}`, await page.$eval('.learning-practice', el => el.scrollWidth <= el.clientWidth + 1 && el.getBoundingClientRect().height >= 580));
    if (width === 390) await progressShot('learning-practice-mobile.png');
  }
  learningScenario = 'partial';
  await progressRoute('');
  check('learning_partial_failure_keeps_available_decks', Boolean(await page.$('.learning-data-alert')) && Boolean(await page.$('[data-learning-record=flashcards]')) && !await page.$('[data-learning-record=quiz]'));
  check('learning_failed_quiz_metric_is_unknown_not_zero', await page.$eval('.learning-metrics > div:nth-child(2) dd', el => el.innerText === '—'));
  await progressShot('learning-partial-desktop.png');
  learningScenario = 'empty';
  await progressRoute('');
  check('learning_empty_state_links_to_real_studio', Boolean(await page.$('.learning-header a[href="/chat?study=1"]')) && !await page.$('[data-learning-record]'));
  check('learning_no_attempts_do_not_show_zero_score', await page.$eval('.learning-metrics > div:nth-child(2) dd', el => el.innerText === '—'));
  await progressShot('learning-empty-desktop.png');
  learningScenario = 'normal';
  quizzes[0] = originalQuiz;
  decks[0] = originalDeck;
  await page.evaluate(() => localStorage.setItem('ocr_ink_language', 'en'));
  await progressRoute('');
  check('learning_english_copy_and_missing_score_are_correct', await page.$eval('.learning-progress', el => el.querySelector('h1').textContent === 'Learning progress' && el.querySelector('.learning-metrics > div:nth-child(2) dd').textContent === '—' && el.innerText.includes('Not attempted')));
  await page.evaluate(() => document.documentElement.classList.add('dark'));
  await page.$eval('.learning-record', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
  check('learning_dark_cards_use_shared_tokens', await page.$eval('.learning-record', el => getComputedStyle(el).backgroundColor !== 'rgb(255, 255, 255)' && getComputedStyle(el).color !== getComputedStyle(el).backgroundColor));
  await progressShot('learning-dark-english.png');
  await page.evaluate(() => { localStorage.setItem('ocr_ink_language', 'vi'); document.documentElement.classList.remove('dark'); });
  await page.goto(origin + '/settings', { waitUntil: 'networkidle2' });
  await sidebarRoute('/settings');
  await page.locator('[data-settings-section=appearance]').click();
  await page.waitForSelector('[aria-labelledby="settings-appearance"]');
  await page.evaluate(() => [...document.querySelectorAll('[aria-labelledby="settings-appearance"] button')].find(el => el.textContent === 'English').click());
  await page.waitForFunction(() => document.querySelector('.workspace-desktop-navigation a[href="/notebook"]')?.textContent.includes('Notebook'));
  check('settings_language_replaces_removed_header_control', await page.$eval('[aria-labelledby="settings-appearance"]', el => el.innerText.includes('English')));
  await page.evaluate(() => [...document.querySelectorAll('[aria-labelledby="settings-appearance"] button')].find(el => el.textContent === 'Tiếng Việt').click());
  await page.waitForFunction(() => document.querySelector('.workspace-desktop-navigation a[href="/notebook"]')?.textContent.includes('Sổ tay'));
  await page.evaluate(() => document.querySelector('[aria-labelledby="settings-appearance"] button:has(svg.lucide-moon)').click());
  await page.waitForFunction(() => document.documentElement.classList.contains('dark'));
  await page.click('.workspace-desktop-navigation a[href="/chat"]');
  await page.waitForSelector('[data-chat-composer]');
  check('dark_chat_keeps_readable_composer', await page.$eval('[data-chat-input]', el => getComputedStyle(el).color !== getComputedStyle(document.querySelector('[data-chat-composer]')).backgroundColor));
  await page.screenshot({ path: path.join(output, 'chat-dark-desktop.png') }); result.screenshots.push('chat-dark-desktop.png');
  await page.keyboard.down('Control'); await page.keyboard.press('k'); await page.keyboard.up('Control');
  await page.waitForSelector('[data-jump-to] input');
  await page.$eval('[data-jump-to]', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
  check('jump_to_dark_dialog_uses_shared_popover_tokens', await page.$eval('[data-jump-to]', el => { const probe = document.createElement('span'); probe.style.backgroundColor = 'hsl(var(--popover))'; el.append(probe); const match = getComputedStyle(probe).backgroundColor === getComputedStyle(el).backgroundColor; probe.remove(); return document.documentElement.classList.contains('dark') && match && getComputedStyle(el).backgroundColor !== 'rgb(255, 255, 255)'; }));
  await page.screenshot({ path: path.join(output, 'jump-to-dark.png') }); result.screenshots.push('jump-to-dark.png');
  await page.keyboard.press('Escape');
  await page.waitForSelector('[data-jump-to]', { hidden: true });
  await sidebarRoute('/settings');
  await page.locator('[data-settings-section=appearance]').click();
  await page.waitForSelector('[aria-labelledby="settings-appearance"]');
  await page.evaluate(() => document.querySelector('[aria-labelledby="settings-appearance"] button:has(svg.lucide-sun)').click());
  await page.waitForFunction(() => !document.documentElement.classList.contains('dark'));
  check('settings_theme_replaces_removed_header_control', true);
  await page.click('.workspace-desktop-navigation a[href="/notebook"]');
  await page.waitForSelector('[data-new-note]');
  check('notebook_no_long_term_memory_or_legacy_editor', Boolean(await page.$('[data-notebook-notes]')) && !await page.$('[data-memory-type]'));
  check('notebook_contains_no_study_product_tab_or_panel', !await page.$('[data-study-surface]') && !await page.$('[role=tab]'));
  await page.click('[data-new-note]');
  await page.waitForSelector('[data-note-editor] [contenteditable=true]');
  check('notes_open_as_white_page_not_dialog', Boolean(await page.$('[data-note-page] .note-paper')) && !await page.$('[role=dialog]'));
  await page.type('[data-note-title]', 'Ghi chú kiểm thử');
  await page.type('[data-note-editor] [contenteditable=true]', 'Nội dung do người dùng lưu.');
  const noteTypography = await page.evaluate(() => ({
    family: getComputedStyle(document.querySelector('[data-note-title]')).fontFamily,
    size: getComputedStyle(document.querySelector('[data-note-title]')).fontSize,
    weight: getComputedStyle(document.querySelector('[data-note-title]')).fontWeight,
    measure: document.querySelector('.note-paper').getBoundingClientRect().width,
    gutter: getComputedStyle(document.querySelector('.note-paper')).paddingLeft,
  }));
  check('deeptutor_note_title_and_document_measure', noteTypography.family.includes('Lora Variable') && noteTypography.size === '38px' && noteTypography.weight === '600' && noteTypography.measure === 820 && noteTypography.gutter === '54px', noteTypography);
  check('notebook_editor_has_no_permanent_formatting_strip', !await page.$('[data-note-editor] [role=toolbar]') && Boolean(await page.$('[data-note-format-toggle]')));
  await page.click('[data-note-format-toggle]');
  await page.click('button[aria-label="Đậm"]');
  await page.type('[data-note-editor] [contenteditable=true]', 'Điểm cần nhớ.');
  if (!await page.$('button[aria-label="Đậm"]')) await page.click('[data-note-format-toggle]');
  await page.click('button[aria-label="Đậm"]');
  await page.keyboard.press('Escape');
  await page.waitForSelector('[role=toolbar]', { hidden: true });
  await page.screenshot({ path: path.join(output, 'note-editor-desktop.png') }); result.screenshots.push('note-editor-desktop.png');
  await page.click('[data-save-note]');
  await page.waitForSelector('[data-note-page]', { hidden: true });
  await page.waitForSelector('[data-note-id]');
  check('note_persists_as_study_not_approved_memory', noteRequests.length === 1 && noteRequests[0][0].memory_type === 'study' && noteRequests[0][0].source_type === 'study_note');
  check('white_page_formatting_saves_as_markdown', facts[0].content.includes('**Điểm cần nhớ.**'));
  await page.locator(`[data-open-note="${facts[0].id}"]`).click();
  await page.waitForSelector('[data-note-editor] [contenteditable=true]');
  check('saved_note_title_and_body_reopen_separately', await page.$eval('[data-note-title]', el => el.value === 'Ghi chú kiểm thử') && await page.$eval('[data-note-editor] [contenteditable=true]', el => el.innerText.includes('Nội dung do người dùng lưu.') && !el.innerText.includes('Ghi chú kiểm thử')));
  check('opening_note_preserves_exact_markdown', await page.$eval('[data-save-note]', el => el.disabled));
  check('notebook_uses_visual_editing_without_source_or_properties', !await page.$('[data-note-source], .note-page-properties'));
  await page.locator('[data-note-title]').fill('Ghi chú đã sửa');
  await page.click('[data-note-editor] [contenteditable=true]');
  await page.keyboard.down('Control'); await page.keyboard.press('KeyA'); await page.keyboard.up('Control');
  await page.keyboard.type('Nội dung cập nhật.');
  await page.click('[data-save-note]');
  await page.waitForFunction(() => !document.querySelector('[data-note-editor]') && document.querySelector('.notebook-record-title')?.innerText.includes('Ghi chú đã sửa'));
  check('copied_notebook_menu_edits_persisted_content', facts[0].content.includes('Nội dung cập nhật.'));
  await page.click('button[aria-label="Ghim / bỏ ghim"]');
  await page.waitForFunction(() => document.querySelector('button[aria-label="Ghim / bỏ ghim"]')?.getAttribute('aria-pressed') === 'true');
  check('notebook_pin_remains_available', facts[0].is_pinned === true);
  await page.click('[data-new-note]');
  await page.waitForSelector('[data-note-editor] [contenteditable=true]');
  await page.type('[data-note-editor] [contenteditable=true]', 'UNSAVED_NOTE_MARKER');
  await page.click('[data-note-back]');
  await page.waitForSelector('[role=alertdialog]');
  check('note_editor_confirms_discard', noteRequests.length === 1);
  await page.evaluate(() => [...document.querySelectorAll('[role=alertdialog] button')].find(el => el.textContent === 'Bỏ thay đổi').click());
  await page.waitForSelector('[data-note-editor]', { hidden: true });
  await page.waitForSelector('[role=alertdialog]', { hidden: true });
  await page.waitForFunction(() => getComputedStyle(document.body).pointerEvents !== 'none');
  await page.screenshot({ path: path.join(output, 'notebook-desktop.png') }); result.screenshots.push('notebook-desktop.png');
  await page.click('button[aria-label="Thao tác ghi chú"]');
  await page.waitForSelector('[role=menuitem]');
  await page.evaluate(() => [...document.querySelectorAll('[role=menuitem]')].find(el => el.textContent === 'Xóa').click());
  await page.waitForSelector('[role=alertdialog]');
  await page.evaluate(() => [...document.querySelectorAll('[role=alertdialog] button')].find(el => el.textContent === 'Xóa').click());
  await page.waitForSelector('[data-note-id]', { hidden: true });
  check('notebook_delete_uses_scoped_existing_api', facts.length === 0);
  await page.waitForSelector('[role=alertdialog]', { hidden: true });
  await page.click('[data-new-note]');
  await page.waitForSelector('[data-note-editor] [contenteditable=true]');
  await page.type('[data-note-title]', 'Ôn tập');
  await page.type('[data-note-editor] [contenteditable=true]', 'Ghi chú kiểm thử sau khi xóa.');
  const hoverBlock = async (text, last = false) => {
    await page.waitForSelector('.note-block-menu', { hidden: true });
    const blocks = await page.$$('[data-note-editor] .bn-block-content');
    const matches = [];
    for (const block of blocks) if ((await block.evaluate(el => el.textContent)).includes(text)) matches.push(block);
    const target = last ? matches.at(-1) : matches[0];
    assert(target, `Missing block ${text}`);
    await target.evaluate(el => el.scrollIntoView({ block: 'center' }));
    const box = await target.boundingBox();
    await page.mouse.move(box.x + 100, box.y + box.height + 12);
    await page.mouse.move(box.x + 15, box.y + box.height / 2);
    await page.waitForSelector('[data-note-block-menu]', { visible: true });
  };
  await hoverBlock('Ghi chú kiểm thử sau khi xóa.');
  check('notebook_plus_and_six_dot_handles_visible', Boolean(await page.$('[data-note-add-block]')) && await page.$eval('[data-note-block-menu]', el => el.draggable));
  await page.click('[data-note-add-block]');
  await page.waitForSelector('[data-note-insert-menu] [role=option]');
  check('plus_opens_real_block_insert_menu', (await page.$$('[data-note-insert-menu] [role=option]')).length === 9);
  await page.evaluate(async () => { await Promise.all(document.getAnimations().filter(animation => animation.effect?.getTiming().iterations !== Infinity).map(animation => animation.finished.catch(() => {}))); });
  await page.screenshot({ path: path.join(output, 'note-insert-desktop.png') }); result.screenshots.push('note-insert-desktop.png');
  await page.keyboard.type('tieu de 2');
  await page.waitForFunction(() => document.querySelectorAll('[data-note-insert-menu] [role=option]').length === 1);
  check('insert_menu_filters_vietnamese_without_accents', await page.$eval('[data-note-insert-menu] [role=option]', el => el.textContent.includes('Tiêu đề 2')));
  await page.keyboard.press('Enter');
  await page.waitForSelector('[data-note-insert-menu]', { hidden: true });
  await page.keyboard.type('BLOCK_HEADING_MARKER');
  check('plus_inserts_heading_at_current_block', await page.$eval('[data-note-editor]', el => [...el.querySelectorAll('[data-content-type=heading]')].some(block => block.dataset.level === '2' && block.textContent.includes('BLOCK_HEADING_MARKER'))));
  await hoverBlock('BLOCK_HEADING_MARKER');
  await page.click('[data-note-block-menu]');
  await page.waitForSelector('.note-block-menu [role=menuitem]');
  check('six_dot_menu_exposes_real_block_actions', (await page.$$('.note-block-menu [role=menuitem]')).length === 4);
  await page.$eval('.note-block-menu', async el => { await Promise.all(el.getAnimations({ subtree: true }).map(animation => animation.finished.catch(() => {}))); });
  await page.screenshot({ path: path.join(output, 'note-block-menu-desktop.png') }); result.screenshots.push('note-block-menu-desktop.png');
  await page.evaluate(() => [...document.querySelectorAll('.note-block-menu [role=menuitem]')].find(el => el.textContent.includes('Nhân bản')).click());
  await page.waitForFunction(() => [...document.querySelectorAll('[data-note-editor] .bn-block-content')].filter(el => el.textContent.includes('BLOCK_HEADING_MARKER')).length === 2);
  check('block_duplicate_has_distinct_ids', await page.$$eval('[data-note-editor] .bn-block-outer', blocks => new Set(blocks.map(el => el.dataset.id)).size === blocks.length));
  await hoverBlock('BLOCK_HEADING_MARKER', true);
  await page.click('[data-note-block-menu]');
  await page.evaluate(() => [...document.querySelectorAll('.note-block-menu [role=menuitem]')].find(el => el.textContent.includes('Xóa khối')).click());
  await page.waitForFunction(() => [...document.querySelectorAll('[data-note-editor] .bn-block-content')].filter(el => el.textContent.includes('BLOCK_HEADING_MARKER')).length === 1);
  check('block_delete_removes_only_target', true);
  await hoverBlock('BLOCK_HEADING_MARKER');
  await page.click('[data-note-block-menu]');
  await page.evaluate(() => [...document.querySelectorAll('.note-block-menu [role=menuitem]')].find(el => el.textContent.includes('Di chuyển lên')).click());
  check('block_move_up_reorders_content', await page.$$eval('[data-note-editor] .bn-block-content', nodes => nodes.findIndex(el => el.textContent.includes('BLOCK_HEADING_MARKER')) < nodes.findIndex(el => el.textContent.includes('Ghi chú kiểm thử sau khi xóa.'))));
  await page.focus('[data-note-editor] [contenteditable=true]');
  await page.keyboard.down('Control'); await page.keyboard.press('End'); await page.keyboard.up('Control');
  await page.keyboard.press('Enter'); await page.keyboard.type('/');
  await page.waitForSelector('[data-note-insert-menu]');
  check('slash_opens_same_insert_menu', true);
  await page.keyboard.press('Escape');
  await page.waitForSelector('[data-note-insert-menu]', { hidden: true });
  check('escape_closes_insert_menu', true);
  await page.click('[data-save-note]');
  await page.waitForSelector('[data-note-page]', { hidden: true });
  check('block_changes_persist_as_markdown', facts[0].content.includes('## BLOCK_HEADING_MARKER') && !facts[0].content.includes('"type":'));
  await page.evaluate(() => { history.pushState({}, '', '/settings?section=memory'); dispatchEvent(new PopStateEvent('popstate')); });
  await page.waitForSelector('[data-memory-type="memory"]');
  check('long_term_memory_is_in_settings_only', new URL(page.url()).pathname === '/settings' && !await page.$('[data-notebook-notes]'));
  for (const [old, destination, query] of [['/dashboard', '/analytics', 'section=overview'], ['/memory', '/settings', 'section=memory'], ['/transformations?tab=quiz&run=legacy-fixture', '/chat', 'run=legacy-fixture'], ['/notebook?section=products&run=legacy-product', '/chat', 'run=legacy-product']]) {
    await page.evaluate(url => { history.pushState({}, '', url); dispatchEvent(new PopStateEvent('popstate')); }, old);
    await page.waitForFunction(({ destination, query }) => location.pathname === destination && location.search.includes(query), {}, { destination, query });
    check(`legacy_${old}_redirect_preserves_destination`, true);
    if (old === '/dashboard') {
      await page.waitForSelector('.learning-progress[data-learning-view=statistics] .learning-stat-list');
      check('legacy_dashboard_opens_new_flat_statistics_only', !await page.$('.learning-workspace-link') && (await page.$$('.learning-header')).length === 1);
    }
  }
  await sidebarRoute('/chat');
  await page.waitForSelector('[data-chat-input]');
  await page.type('[data-chat-input]', 'Bản nháp cần giữ');
  await sidebarRoute('/knowledge');
  await page.waitForFunction(() => location.pathname === '/knowledge');
  check('knowledge_route_selects_resource_shelf_automatically', await page.$eval('.workspace-desktop-navigation [data-sidebar-resources]', el => el.getAttribute('aria-pressed') === 'true'));
  await sidebarRoute('/chat');
  check('chat_draft_survives_route_switch', await page.$eval('[data-chat-input]', el => el.value === 'Bản nháp cần giữ'));
  await page.evaluate(async () => {
    const suffix = '/src/lib/queryClient.ts';
    const url = performance.getEntriesByType('resource').filter(entry => new URL(entry.name).pathname === suffix).at(-1)?.name || suffix;
    const { queryClient, QUERY_KEYS } = await import(url);
    queryClient.setQueryData(QUERY_KEYS.models(), [{ id: 'refreshed-fixture-model', upstreamId: 'refreshed-fixture-model', displayId: 'refreshed-fixture-model', name: 'Refreshed fixture model', provider: 'cloudcode', type: 'text', available: true }]);
  });
  await page.click('[data-chat-model-toggle]');
  await page.waitForFunction(() => document.querySelector('[data-chat-model-popover]')?.innerText.includes('Refreshed fixture model'));
  check('mounted_chat_receives_model_cache_refresh_without_reload', true);
  await page.click('[data-chat-model-toggle]');
  for (const width of [390, 1024]) {
    await page.setViewport({ width, height: 960 });
    for (const route of ['/knowledge', '/notebook', '/analytics', '/ai-config', '/settings', '/users']) {
      await page.evaluate(route => { history.pushState({}, '', route); dispatchEvent(new PopStateEvent('popstate')); }, route);
      await page.waitForFunction(route => location.pathname === route && (document.querySelector('#workspace-main')?.innerText.trim().length || 0) > 20, {}, ['/ai-config', '/users'].includes(route) ? '/settings' : route);
      await new Promise(resolve => setTimeout(resolve, 150));
      check(`layout_${route}_${width}`, await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth && document.querySelector('#workspace-main')?.getBoundingClientRect().width > 200));
      if (route === '/notebook' && width === 390) {
        await page.screenshot({ path: path.join(output, 'notebook-mobile.png') }); result.screenshots.push('notebook-mobile.png');
        await page.click('button[aria-label="Thao tác ghi chú"]');
        await page.waitForSelector('[role=menuitem]');
        await page.evaluate(() => [...document.querySelectorAll('[role=menuitem]')].find(el => el.textContent.includes('Sửa ghi chú')).click());
        await page.waitForSelector('[data-note-editor] [contenteditable=true]');
        check('mobile_white_page_editor_fits_viewport', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth && document.querySelector('.note-paper').getBoundingClientRect().width <= innerWidth));
        check('mobile_note_uses_upstream_title_scale', await page.$eval('[data-note-title]', el => getComputedStyle(el).fontSize === '30px' && el.getBoundingClientRect().right <= innerWidth));
        await page.setViewport({ width: 1440, height: 960 });
        await page.focus('[data-note-title]');
        await page.keyboard.down('Control'); await page.keyboard.press('KeyA'); await page.keyboard.up('Control');
        await page.keyboard.type('Ghi chú nghiên cứu hệ thống phân tích học liệu đa phương thức và lộ trình ôn tập cá nhân');
        await page.setViewport({ width: 390, height: 960 });
        await page.waitForFunction(() => { const el = document.querySelector('[data-note-title]'); return el.scrollHeight <= el.clientHeight + 1; });
        check('long_note_title_resizes_without_clipping', await page.$eval('[data-note-title]', el => el.clientHeight > 70 && el.scrollHeight <= el.clientHeight + 1));
        await page.focus('[data-note-title]');
        await page.keyboard.down('Control'); await page.keyboard.press('KeyA'); await page.keyboard.up('Control');
        await page.keyboard.type('Ôn tập');
        await page.screenshot({ path: path.join(output, 'note-editor-mobile.png') }); result.screenshots.push('note-editor-mobile.png');
        await hoverBlock('BLOCK_HEADING_MARKER');
        const handles = await page.$eval('[data-note-block-handles]', el => { const b = el.getBoundingClientRect(); return { left: b.left, right: b.right, viewport: innerWidth }; });
        check('mobile_block_handles_inside_viewport', handles.left >= 0 && handles.right <= handles.viewport, handles);
        await page.click('[data-note-add-block]');
        await page.waitForSelector('[data-note-insert-menu]');
        check('mobile_insert_menu_inside_viewport', await page.$eval('[data-note-insert-menu]', el => { const b = el.getBoundingClientRect(); return b.left >= 0 && b.right <= innerWidth && b.top >= 0 && b.bottom <= innerHeight; }));
        await page.evaluate(async () => { await Promise.all(document.getAnimations().filter(animation => animation.effect?.getTiming().iterations !== Infinity).map(animation => animation.finished.catch(() => {}))); });
        await page.screenshot({ path: path.join(output, 'note-insert-mobile.png') }); result.screenshots.push('note-insert-mobile.png');
        await page.keyboard.press('Escape');
        await page.waitForSelector('[data-note-insert-menu]', { hidden: true });
        await page.click('[data-note-back]');
        if (await page.$('[role=alertdialog]')) {
          await page.evaluate(() => [...document.querySelectorAll('[role=alertdialog] button')].find(el => el.textContent === 'Bỏ thay đổi').click());
        }
        await page.waitForSelector('[data-note-page]', { hidden: true });
      }
    }
  }
  await page.evaluate(() => { history.pushState({}, '', '/chat'); dispatchEvent(new PopStateEvent('popstate')); });
  await page.reload({ waitUntil: 'networkidle2' });
  check('refresh_keeps_direct_chat_route', new URL(page.url()).pathname === '/chat' && Boolean(await page.$('[data-chat-main]')));
  await page.setViewport({ width: 390, height: 844 });
  await new Promise(resolve => setTimeout(resolve, 500));
  check('mobile_has_no_page_horizontal_overflow', await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.click('.chat-session-toolbar [data-open-study]');
  await page.waitForSelector('[role=dialog] [data-study-action]');
  await page.waitForSelector('.workspace-mobile-navigation', { hidden: true });
  check('mobile_header_book_opens_studio_without_navigation_drawer', !await page.$('.workspace-mobile-navigation') && !await page.$('[data-learning-navigation]'));
  await page.$eval('[data-state=open][role=dialog]', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
  check('mobile_studio_is_focus_trapped_and_contains_16_tasks', (await page.$$('[role=dialog] [data-study-action]')).length === 16);
  check('mobile_studio_inside_viewport', await page.$eval('[data-state=open][role=dialog]', el => { const b = el.getBoundingClientRect(); return b.left >= -1 && b.right <= innerWidth + 1; }));
  check('mobile_studio_header_is_52px_and_results_remain_rounded', await page.$eval('.study-mobile-dock', el => el.querySelector('header').getBoundingClientRect().height === 52 && getComputedStyle(el.querySelector('.studio-result')).borderRadius === '8px'));
  await page.click('[data-study-action="summary"]');
  await page.waitForSelector('[data-study-config]');
  await page.$eval('[data-study-config]', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
  check('mobile_task_config_within_viewport', await page.$eval('[data-study-config]', el => { const b = el.getBoundingClientRect(); return b.left >= 0 && b.right <= innerWidth && b.top >= 0 && b.bottom <= innerHeight; }));
  await page.screenshot({ path: path.join(output, 'studio-config-mobile.png') }); result.screenshots.push('studio-config-mobile.png');
  await page.keyboard.press('Escape');
  await page.waitForSelector('[data-study-config]', { hidden: true });
  await page.$eval(`[data-study-result="artifact-${artifactId}"] > button`, el => el.scrollIntoView({ block: 'center' }));
  await page.click(`[data-study-result="artifact-${artifactId}"] > button`);
  await page.waitForSelector('[data-study-viewer]');
  await page.waitForSelector('[role=dialog]', { hidden: true });
  check('mobile_result_opens_center_and_closes_drawer', await page.$eval('[data-study-viewer]', el => { const b = el.getBoundingClientRect(); return b.left >= 0 && b.right <= innerWidth && b.bottom <= innerHeight; }));
  check('mobile_tabs_and_result_header_share_52px_height', await page.evaluate(() => ['.study-tabs-toolbar', '.study-result-header'].every(selector => document.querySelector(selector).getBoundingClientRect().height === 52)));
  await page.screenshot({ path: path.join(output, 'studio-result-mobile.png') }); result.screenshots.push('studio-result-mobile.png');
  await page.click('.study-show-studio');
  await page.waitForSelector('[role=dialog] [data-study-action]');
  check('mobile_studio_reopens_without_losing_result_tab', Boolean(await page.$('.study-result-tabs [aria-selected=true]')));
  await page.$eval('[data-state=open][role=dialog]', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
  check('reopened_studio_settles_full_width_on_mobile', await page.$eval('[data-state=open][role=dialog]', el => { const box = el.getBoundingClientRect(); return Math.abs(box.left) <= 1 && Math.abs(box.width - innerWidth) <= 1 && box.bottom <= innerHeight + 1; }));
  await page.screenshot({ path: path.join(output, 'studio-mobile.png') }); result.screenshots.push('studio-mobile.png');
  await page.keyboard.press('Escape');
  await page.waitForSelector('[role=dialog]', { hidden: true });
  await page.click(`[data-close-result="artifact-${artifactId}"]`);
  await page.waitForFunction(() => !document.querySelector('.study-chat-host').hidden);
  await page.click('[data-chat-model-toggle]');
  await page.waitForSelector('[data-chat-model-popover]');
  const mobileModel = await modelPopoverGeometry(page);
  check('model_popover_fits_mobile_without_clipping', mobileModel.fits && mobileModel.uncovered, mobileModel);
  await page.screenshot({ path: path.join(output, 'model-popover-mobile.png') }); result.screenshots.push('model-popover-mobile.png');
  await page.keyboard.press('Escape');
  await page.waitForSelector('[data-chat-model-popover]', { hidden: true });
  await page.waitForFunction(() => document.activeElement?.hasAttribute('data-chat-model-toggle'));
  check('model_popover_escape_restores_trigger_focus', true);
  await page.click('button[aria-label="Mở điều hướng"]');
  await page.waitForSelector('[role=dialog] .workspace-nav');
  check('mobile_sidebar_contains_workspace_picker', Boolean(await page.$('[role=dialog] [data-workspace-controls] [role=combobox]')));
  check('mobile_workspace_picker_keeps_logo_and_name_inside_header', await page.$eval('[role=dialog] [role=combobox]', el => {
    const name = el.querySelector('[data-workspace-name]'); const logo = el.querySelector('[data-project-logo]');
    return getComputedStyle(name).fontSize === getComputedStyle(document.querySelector('[role=dialog] [data-sidebar-home]')).fontSize && Boolean(logo) && logo.getBoundingClientRect().right <= name.getBoundingClientRect().left && el.getBoundingClientRect().right <= innerWidth;
  }));
  check('mobile_account_and_new_chat_share_footer_without_overlap', await page.$eval('[role=dialog] [data-sidebar-account]', el => {
    const a = el.getBoundingClientRect(); const b = el.parentElement.querySelector('[data-new-conversation]').getBoundingClientRect();
    return a.right <= b.left && Math.abs((a.top + a.bottom) / 2 - (b.top + b.bottom) / 2) <= 1 && b.right <= innerWidth;
  }));
  await page.$eval('[role=dialog]', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
  check('mobile_drawer_exposes_routes_without_studio_page', (await page.$$('[role=dialog] .workspace-nav-link')).length === 3 && Boolean(await page.$('.workspace-mobile-navigation [role=combobox]')) && !await page.$('[data-workspace-menu]'));
  check('mobile_sidebar_has_no_duplicate_studio_book', !await page.$('[role=dialog] [data-open-study]') && !await page.$('[data-learning-navigation]'));
  await page.screenshot({ path: path.join(output, 'navigation-mobile.png') }); result.screenshots.push('navigation-mobile.png');
  check('mobile_account_footer_is_52px', await page.$eval('[role=dialog] [data-sidebar-account]', el => el.parentElement.getBoundingClientRect().height === 52));
  await page.click('[role=dialog] [data-sidebar-search]');
  await page.waitForSelector('[data-jump-to] input', { visible: true });
  await page.$eval('[data-jump-to]', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
  check('mobile_jump_to_closes_navigation_and_fits_viewport', await page.$eval('[data-jump-to]', el => { const r = el.getBoundingClientRect(); return r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight && !document.querySelector('.workspace-mobile-navigation[data-state=open]'); }));
  await page.screenshot({ path: path.join(output, 'jump-to-mobile.png') }); result.screenshots.push('jump-to-mobile.png');
  await page.keyboard.press('Escape');
  await page.waitForSelector('[role=dialog]', { hidden: true });
  await page.click('.workspace-mobile-menu');
  await page.waitForSelector('[role=dialog] [data-conversation-menu]', { visible: true });
  await page.$eval('.workspace-mobile-navigation', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
  await page.click(`[role=dialog] [data-conversation-menu="${convId}"]`);
  await page.waitForSelector('[data-conversation-actions]');
  check('mobile_sidebar_conversation_menu_is_inside_viewport', await page.$eval('[data-conversation-actions]', el => { const box = el.getBoundingClientRect(); return box.left >= 0 && box.right <= innerWidth + 1 && box.top >= 0 && box.bottom <= innerHeight; }));
  await page.screenshot({ path: path.join(output, 'conversation-menu-mobile.png') }); result.screenshots.push('conversation-menu-mobile.png');
  await page.keyboard.press('Escape');
  await page.waitForSelector('[data-conversation-actions]', { hidden: true });
  await page.keyboard.press('Escape');
  await page.waitForSelector('[role=dialog]', { hidden: true });
  await new Promise(resolve => setTimeout(resolve, 300));
  await page.screenshot({ path: path.join(output, 'chat-mobile.png') }); result.screenshots.push('chat-mobile.png');
  for (const control of ['memory', 'images', 'search']) {
    await page.click(`[data-chat-${control}]`);
    await page.waitForSelector('[data-chat-details]');
    await page.$eval('[data-chat-details]', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
    check(`mobile_${control}_details_match_full_width_studio`, await page.$eval('[data-chat-details]', el => { const r = el.getBoundingClientRect(); return Math.abs(r.width - innerWidth) <= 1 && r.left >= -1 && r.right <= innerWidth + 1 && el.querySelector('.chat-panel-header').getBoundingClientRect().height === 52; }));
    await page.screenshot({ path: path.join(output, `chat-panel-${control}-mobile.png`) }); result.screenshots.push(`chat-panel-${control}-mobile.png`);
    await page.keyboard.press('Escape');
    await page.waitForSelector('[data-chat-details]', { hidden: true });
  }
  await page.waitForSelector('.workspace-mobile-bar button[aria-label="Mở điều hướng"]', { visible: true });
  await page.click('.workspace-mobile-bar button[aria-label="Mở điều hướng"]');
  await page.waitForSelector('[role=dialog] [data-sidebar-sources]', { visible: true });
  await page.$eval('[data-state=open][role=dialog]', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
  await page.click('[role=dialog] [data-sidebar-sources]');
  await page.waitForSelector('[role=dialog] [data-sidebar-sources][aria-pressed=true]');
  await page.waitForSelector('[role=dialog] .source-document');
  await page.$eval('[role=dialog]', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
  check('mobile_navigation_is_fully_inside_viewport', await page.$eval('[role=dialog]', el => { const box = el.getBoundingClientRect(); return box.left >= 0 && box.right <= innerWidth + 1; }));
  await page.click('[role=dialog] .source-document');
  await page.waitForSelector('[data-reader-pane] .embedded-document-viewer');
  check('mobile_source_opens_focus_trapped_reader', Boolean(await page.$('[role=dialog] [data-reader-pane]')));
  await page.$eval('[data-state=open][role=dialog]', async el => { await Promise.all(el.getAnimations().map(animation => animation.finished.catch(() => {}))); });
  check('mobile_reader_is_fully_inside_viewport', await page.$eval('[data-reader-pane]', el => { const box = el.getBoundingClientRect(); return box.left >= -1 && box.right <= innerWidth + 1; }));
  await page.screenshot({ path: path.join(output, 'reader-mobile.png') }); result.screenshots.push('reader-mobile.png');
  await page.keyboard.press('Escape');
  await page.waitForSelector('[role=dialog]', { hidden: true });
  for (const width of [360, 768, 1024, 1920]) {
    await page.setViewport({ width, height: 960 });
    await new Promise(resolve => setTimeout(resolve, 200));
    check(`chat_geometry_${width}`, await page.evaluate(() => {
      const input = document.querySelector('[data-chat-input]')?.getBoundingClientRect();
      return document.documentElement.scrollWidth <= innerWidth && input?.width > 80 && input.bottom <= innerHeight;
    }));
  }
  await page.evaluate(() => {
    const auth = JSON.parse(localStorage.getItem('ocr-ink-auth'));
    auth.user.role = 'user';
    localStorage.setItem('ocr-ink-auth', JSON.stringify(auth));
  });
  await page.goto(origin + '/users', { waitUntil: 'networkidle2' });
  check('retired_users_route_opens_personal_workspace_settings', new URL(page.url()).pathname === '/settings' && new URL(page.url()).searchParams.get('section') === 'workspaces' && !await page.$('.workspace-desktop-navigation a[href="/users"]'));
  const fenced = await page.evaluate(async () => {
    const urlFor = suffix => performance.getEntriesByType('resource').filter(entry => new URL(entry.name).pathname === suffix).at(-1)?.name || suffix;
    const { apiClient } = await import(urlFor('/src/lib/api.ts'));
    const { useAuthStore } = await import(urlFor('/src/lib/authStore.ts'));
    const { queryClient } = await import(urlFor('/src/lib/queryClient.ts'));
    const oldMessageKey = ['messages', 'obsolete-principal-fixture'];
    queryClient.setQueryData(oldMessageKey, [{ content: 'OLD_PRINCIPAL_PRIVATE_MARKER' }]);
    const pending = apiClient.request('/api/v1/fixture/session-read', {}, true).then(() => 'published', error => error.name);
    setTimeout(() => useAuthStore.setState({ user: { ...useAuthStore.getState().user, id: '10000000-0000-4000-8000-000000000002', name: 'Second FE fixture' } }), 50);
    const status = await pending;
    const privateCache = queryClient.getQueryCache().getAll().filter(query => query.queryKey[0] === 'messages');
    return { status, obsoleteEntryRemoved: queryClient.getQueryState(oldMessageKey) === undefined,
      messageEntries: privateCache.map(query => ({ key: query.queryKey, hasData: query.state.data !== undefined })),
      privateDataCount: privateCache.filter(query => query.state.data !== undefined).length,
      diskMessageCount: Object.keys(localStorage).filter(key => key.startsWith('messages_')).length };
  });
  check('late_private_response_is_fenced_after_principal_change', fenced.status === 'AbortError' && fenced.obsoleteEntryRemoved && fenced.privateDataCount === 0 && fenced.diskMessageCount === 0, fenced);
  check('no_uncaught_browser_errors', result.errors.length === 0, result.errors);
  check('no_fixture_requests_escaped_or_were_unhandled', result.unhandled.length === 0, result.unhandled);
  })();
} catch (error) {
  if (agentDirectoryOnly && page) result.directoryDebug = await page.evaluate(() => ({ text: document.querySelector('[data-agent-form]')?.innerText, options: [...document.querySelectorAll('[role=option]')].map(el => { const box = el.getBoundingClientRect(); return { text: el.textContent, rect: box.toJSON(), pointer: getComputedStyle(el).pointerEvents, hit: document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2)?.outerHTML }; }) })).catch(() => null);
  if (memoryOnly && page) result.memoryDebug = await page.evaluate(() => ({ active: document.activeElement?.outerHTML, bodyPointerEvents: getComputedStyle(document.body).pointerEvents, panel: document.querySelector('[data-chat-panel="memory"]')?.outerHTML, popovers: [...document.querySelectorAll('.memory-popover')].map(el => el.outerHTML), tabs: [...document.querySelectorAll('[data-memory-tab]')].map(el => { const r = el.getBoundingClientRect(); return { rect: { x:r.x,y:r.y,width:r.width,height:r.height }, hit: document.elementFromPoint(r.x+r.width/2,r.y+r.height/2)?.outerHTML, pointer: getComputedStyle(el).pointerEvents }; }) })).catch(() => null);
  if (notebookOnly) result.fixtureNotebookDebug = { writes: noteRequests, patches: notePatches, assistant: noteAiRequests, scenario: noteAiScenario, histories: [...notebookHistories.values()] };
  if (notebookOnly && page) result.fixtureSaveProbe = await page.evaluate(() => window.__noteSaveProbe).catch(() => null);
  result.errors.push(error.stack);
  check('harness_completed', false, error.message);
  if (page) await page.screenshot({ path: path.join(output, 'failure.png') }).catch(() => {});
} finally {
  await browser.close();
  result.source_after = await fingerprint();
  check('verified_source_unchanged_during_browser_run', JSON.stringify(result.source_before) === JSON.stringify(result.source_after));
  await writeFile(path.join(output, 'result.json'), JSON.stringify(result, null, 2));
  console.log(`Receipt: ${output}`);
  if (result.errors.length || result.checks.some(item => !item.passed)) process.exitCode = 1;
}
