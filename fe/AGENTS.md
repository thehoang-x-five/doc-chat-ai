# TheDocAI Learning Workspace

24/11 plan3.41: main/bubble share beginChatTurn/executeChatTurn admission,
nonce/transport and Send/Edit callback fences, besides Stop ACK. Acquire once
before optimistic writes; refused admission keeps the draft. Per-request text
buffers cannot cross rooms. Session/Stop/replacement fences cover every callback
and post-stream history confirmation; old cleanup must not remove new work.
useChatRunControl shares snapshot and bounded GET event cursor replay, deduped
by root/event/sequence, reconnect never submits POST/model. Same authorized
query is reused by both surfaces, idle/hidden polling is disabled. Preserve
Edit rollback and server authority. Browser main-Chat Edit/fault and full plan
acceptance are not implied by helper units or floating Stop tests.

24/11 plan3.40: ActorWaitReply reviews only frozen, owner-visible Study
arguments/model/sources and sends decision/hash/revision/nonce, never replacement
arguments. Pending approval has Approve/Reject, not a text-reply form. Keep
model=null valid as Auto; do not hide approvals for default-model Agents.
compact controls, source wrapping, VN/EN and session-scoped manual retries.
Main/bubble share chatTurnControl Stop: server ACK before abort, one in-flight
Stop per ownership, terminal409 verified against the exact root, no cleanup of
a replacement request. Failed ACK preserves transport and explicit retry.
Bubble renders eligible actor waits and fences late Stop UI by room/session.
This is shared Stop, not completed Send/Edit/reconnect or arbitrary recovery.

24/11 plan3.39 continues BUILD-31: retire only pending/unclaimed queued actor
waits when the latest branch anchor changes. Root -> room lock and fresh recheck
keep a just-accepted reply valid; never modify or replay the new turn. Cancel/
fail/expiry remove the wait checkpoint and atomically sync question metadata,
public contract and root/child/outbox. Public errors are finite, not raw failure
text. Query candidates before limit and redispatch only remaining queued roots.
280 shared regressions/123 Notebook passed on isolated DB/provider doubles;
keep two raw fixture failures. No model/grant/32k change, migration, FE rebuild
or backfill. Approval/unfinished tool-peer recovery and whole-plan gates remain
open. Source/API/PUML and acceptance AWAIT26 document this bounded lifecycle.
API + only Agentic worker loaded after0 active/pending-wait/job guard; FE stays
3.38. Serving49/smoke15 passed, QA sessions revoked/protected unchanged. Helper
stopped; final actor-wait-terminal-final-20261124-v1 guard0 run/job/6 idle workers.

24/11 plan3.38: actor-wait:v1 resumes only committed quiescent clarification
checkpoints on the same root/actor. Owner/member/room, revision/nonce/TTL,
runtime/checkpoint/source/branch hashes and generation/lease fence every reply.
One exclusive Celery claim; retry delivery only before claim, never replay a
claimed actor/tool. Restore usage and remaining32k/steps/tools/cost/active time;
human wait is excluded from active time, fixed24h TTL is not renewed. Max3
continuations/256KiB. Edit/media/web/Study/files/unfinished peers remain fallback.
No new migration, no full crash/approval recovery or all-plan acceptance.
264 regression/123 Notebook/FE208/browser69+15+16 passed with doubles.
Notebook header keeps one New action, More and Close; files/reset live in menu,
confirmed reset and error-only retry. Chat uses ChatTurnNotice for one stopped/
unfinished notice+Retry, not stacked warning bars. Stop ACK errors stay separate.
Notebook history/catalog/proposals share advisory read locks; writers remain
exclusive with bounded brief acquisition waits, no POST/model retry. Reply
actions are28px icon-only with accessible labels/tooltips and inserted state.

23/11 plan3.36: Settings AI Diagnostics is admin-only. Query keys bind principal,
session generation, filters and trace; failed refresh/session change hide cached
rows. Unknown duration/quality/billing is not zero. Preserve compact controls,
VI/EN and320/390 layout; internal tables may scroll, not the document. Trace
content is finite execution metadata, never private conversation/tool state.


23/11 plan3.35 Notebook: one page can select/create independent saved-page
threads; missing ID retains legacy default. Scope history/proposals/query keys
by principal/session/workspace/page/thread; switching confirms unsent question
and keeps manual model. Preview never applies edits. Only explicit accept with
current saved draft and server hash receipt updates NotebookNotes/BlockNote
and saved state. Dirty/error/conflict/late responses never replace another draft.
Reject/comment do not silently edit. Keep exact codepoint anchors for emoji;
these are not stable BlockNote IDs. Reset purges only its thread and proposals.
Keep compact controls, sixteen Study actions and explicit image/source behavior.

23/11 native formats add JSON document export/filter. DocumentExportMenu uses
generatedFileFormats as the single FE list. Payload remains saved source IDs,
not client text; keep session/branch/download fencing. JSON is a versioned
document envelope, not an inferred arbitrary data schema. No new grant/UI mode.

23/11 shared task board: task metadata arrives only through authorized public
agent_message/agent_activity and saved collaboration. Show open/claimed task,
expected output, dependency status and blockers; no private run-state endpoint.
Only the current live activity may spin. Completed/failed/paused turns freeze
historical steps and tool labels mean invocation, not proven tool success.
Missing old expected-output/timing metadata stays unknown. Keep @prose in Chat.

Latest23/11: AgentReplies shows @recipient inline with prose, without separate
Assignment/Discussion labels. Keep typed identity and Markdown/citation renderer,
task classification/progress in Tasks, and actions only on response/question.

23/11 assignment limits: max_rounds is total assignments per turn (1..12),
not simultaneous workers. New group forms default7; never overwrite an existing
group's2 or any other saved value on open/save. Runtime admits available members
against the same shared32k and all other budgets. Keep current compact layout.

23/11 Profile/Memory/Tasks use compact group header icons. Tasks projects the
authorized current Chat branch's public metadata/SSE only; no new polling or
private run/step fetch. Bind progress/results to task UUID/actor run, not just
author. @mentions use typed recipients, not parsed text or delegation. Public
requests/discussion have no completed-answer actions. task-answer anchors
remain separate from existing agent-answer pin/navigation anchors. Preserve
config drafts/Profile-only save footer and Files below bound documents.

Files section has a separate Generated files heading and View files trigger.
Only AgentFilesPopover is borderless, square and unpadded (rounded-none,
border-0, p-0); do not change the shared Popover or file-type combobox styling.

23/11 newest: Agent/group Files is a popover below bound documents, not a profile
header tab. Read-only file access must not inherit the config fieldset disabled
state. Notebook composer controls share one bottom row below textarea. Remove
healthy reload buttons from Agent picker, recall subpanel, group config header
and notifications; keep retry errors. One main memory reload refreshes list and
scoped recall. Keep file/resource/manual-list refresh; no new polling/model calls.

23/11 latest: workspace Files header action is ordinary-Chat-only. Agent profile
adds files beside memory (agentId in API/query key); group uses its own Files
view. Keep dirty configuration across these view changes. ReaderPane portals
DocumentViewer actions into its upper toolbar, without a duplicate name header.
Standalone viewer behavior stays unchanged. Excerpt shows retrieval relevance
and a nonmodal Popover; no centered details modal or fabricated missing scores.

23/11: prefer the Agent launcher on directory name/Chat clicks, and the
right profile for explicit configuration. All navigation must close Create
with draft confirmation, never silently discard or leave the form stuck.
Breadcrumb h1 is14px regular despite the workspace heading rule. Group Files
uses the shared panel with conversationId in both API filters and query keys.
File name opens validated source-content preview, a separate icon downloads,
and origin identifies the real conversation/page. Close the dock on source
navigation. Do not relabel test files as user outputs or delete old evidence.
Latest23/11: combine overview/members/config in one continuous Profile tab;
Memory and Files remain separate, title13px regular. Not a five-view dropdown.
Existing config save/revisions are28px-high outlined icon+short-label buttons
on one row (not bare icons), creation opens
the saved Agent launcher. Shared AgentActionsMenu also serves ordinary/group
Chat without Agent-only actions; confirm conversation soft-delete separately
from Agent deletion and block running/dirty actions. Reuse useConversationActions.
Memory merge belongs beside reload/add; keep its two-selection requirement.
Personal/Group directories share compact rows:28px avatars/actions,13px names,
optional single-line descriptions, no tall cards or large Chat text buttons.
Keep existing room/launcher entry and explicit profile behavior unchanged.
Keep the1040px centered content bound and24px desktop/12px mobile side gutters.
Group dirty/save footer is Profile-only; Memory/Files have no group-config
footer. Keep unsaved config on view changes and show the footer again on return.
Group directory Configure uses existing Chat profile deep-link (agent_group=1),
not a second configuration page. Name/Chat do not open the pane automatically.

22/11 shared GeneratedFilesPanel replaces image-only header; combobox filters
seven formats/images, refresh, page-more, safe download and source navigation.
Notebook passes page_key, never workspace images. Group profile uses compact
overview/member/config/memory icons and no separate AgentFiles list. Creation
is a continuous form, not a wizard; preserve payload/CAS/dirty protections.
fileAnswerAvailable hides links/export on failed historical answers, matching
server denial; never delete old receipts or claim successful AI generation.

Latest22/11 DocumentExportMenu is shared by completed answers and Notebook;
never send client answer text as export authority. DocumentFileLinks uses saved
server receipts; hide Notebook links on source_unavailable. No extra Agent
bubble for a file. Keep principal/scope fencing on asynchronous downloads and
seven native formats separate from durable MP3/MP4 Study jobs.

Latest22/11: ChatSidePanel is shared by Chat and AgentDetail, desktop pushes
the complete header/body, mobile stays nonmodal. Existing configuration has
all four sections in one form; only creation uses step navigation. Remove the
profile subtitle and never flash choose-Agent/template UI while focused config
loads. AgentMemoryRecall previews related approved memory for the current
room's latest USER text, owner/workspace/Agent-or-group scoped, no personal
Memori. Its toggle controls display only, not runtime grants or recall policy.
Do not label preview as used; context_usage is ID/revision counts, not proof
of attention or truth. Errors hide old preview and CRUD invalidates it.

Latest21/11 Agent profile UI: one header profile control, one right panel
with configure/memory/history. AgentDetail opens the latest direct active
room or a central Start button; groups/archives are not direct-room resumes.
Compact configuration sections and multi-select menus use existing schemas,
never auto-select grants. Keep both configuration and memory drafts on tab
changes. Supersedes the pre-root Stop retry rule below: no visible independent
root means cancel the local request; a known root still awaits server ACK.
503 keeps retry, confirmed terminal409 reconciles history, and ordinary
research Chat keeps its local Stop. No remote-provider-kill claim.

Latest21/11: AgentMemoryPanel supports owner-approved explicit multi-entry
merge, revision preview/restore and undo merge using current CAS. Preserve
drafts on conflict; don't optimistically display or recall superseded entries.
Deleted memory snapshots cannot be restored. Notebook accepts only explicit
bounded raster uploads; show/remove preview, preserve on error/Stop and fence
file-reader callbacks by page/session. Reload authoritative history after
saved/done. Image citations are not Document links. No auto web/Agent calls,
personal memory transfer or page writes. See completion report for receipts.

21/11 actor Vision adapter is connected in the existing readiness catalog. The
composer may enable image input for Agent/group; server still requires the actual
recipient's analyze_attached_image grant and its own compatible model. Existing
Agent configs are not upgraded implicitly. Actor image generation is connected
but requires explicit mode and generate_image:v1 on the actual recipient. Fetch
the configured coordinator definition only when media/menu needs its grants;
never union peers. Unknown/loading/denied keeps media disabled. Text model stays
actor-owned; the image model picker does not edit its text config. Text edits
retain the bounded stored raster attachment unless explicitly removed. SourcePolicy origin=image distinguishes an attachment
observation from Document evidence. No source-info icon or new source mode.

20/11 Notebook references: explicit page-session selection, max20 READY sources;
empty selection never means all workspace documents. Send document_ids through
the existing Notebook request, then reload authoritative history after saved/done
to render its persisted citations. Keep scope/unmount/Stop/CAS/insertion fences.
Do not copy Chat personal memory, auto-enable web, or fabricate page citations.

16/11 capability readiness: GET /chat/capabilities on composer + or media draft.
It is adapter readiness, not effective grants or provider health. Unknown room,
request failure or incompatible contract must not enable media. Keep 13px/11px
menu typography; disable unsupported actor/group images with tooltip, but allow
turning off a persisted image mode/removing attachments. Never silently reroute
an Agent/group request to ordinary Chat. Product target is not deployed parity.

16/11 scoped context: approved Agent/group memory has owner-only revisioned edit
with a keep-current-expiry option; a CAS error must retain the correction draft.
ContextUsageSummary in group profile uses the saved answer's context_usage,
not approved-store counts or invented confidence. It reports context supplied,
not model attention/factual proof. No new footer source-info icon or old modes.

16/11 latest: remove the source-info icon/popover from Chat and all Agent
answers, including historical replies. Keep source_policy metadata, evidence
verification and each answer's inline citations; no automatic web/capability
calls or stock AI label. This supersedes the source-notice UI notes below.
Header memory is contextual: ordinary Chat opens personal Memori; direct Agent
opens its own reviewed memory in AgentDetail; group memory lives in group
profile, not a personal Brain button. Never render/carry personal Memori into
Agent/group rooms or while the room kind is unresolved. This is UI scoping,
not automatic semantic recall or new grants. Workspace images/search and
personal notebook keep their existing scopes, named in the tooltips.
Do not restore web CTA or old mode names in FloatingChatBubble. Normal Chat
keeps scoped Stop/error controls but not AgentTracePanel in the composer.
AgentReplies uses each delivery's cited_content/citations, not a root source
list. Root files join its spoken response using actor_run_id; preserve separate
deliveries by the same Agent. Never attach fake citations to file creation.

15/11 source policy: SourcePolicyNotice renders typed state/basis, never a
fabricated percentage. Open consent does GET only; POST sends the exact manual
query, not history/page/memory. Checkbox starts unchecked and resets on query
edit/success. Capability false disables search truthfully. Session/scope/route
fences ignore late replies; a new pack starts one new Chat turn, not resume.
Revoke clears UI only after authenticated server success. Settings WebResearchStatus
is read-only capability, never an API-key editor. Keep fe/5173/Login unchanged.

15/11 response follow-up: direct/lead/member answers share MessageContent and
CompletedAnswerActions. Suppress Markdown hr (not literal code), omit assignment
handoff blocks, and keep the saved coordinator's lead badge. Hide all action
rows on unfinished answers, not on the entire group. A public response/question
committed to the root outbox immediately gets its own model/tokens/time and
toolbar while the next actor is thinking. Root/ordinary replies still wait for
save; staged Edit waits for atomic branch publication. All group authors get the same
copy/speech/notebook/like/dislike/report/pin controls. Peer feedback and pins
must carry source_exchange_id plus source_run_id (or legacy saved Message ID);
the server resolves public response/question content and author, never client provenance.
Feedback uses authenticated apiClient, not a bare localhost fetch. Never bind
a peer's rating/pin or metrics to the leader/group aggregate. Existing root-only
pins remain valid. Missing historical metrics stay unknown, never reconstructed
from the whole group's token/time totals. Model estimates are marked as estimates.
GroupThinking consumes root agent_activity sequences, counts distinct active
thinking/tool identities, excludes waiting_peer and clears on root terminal.
Dedup/order replay, fence by root/principal/workspace/room, and poll only while
visible after return; failed reads clear stale activity and 403/404 stops poll.
No client-generated typing events or fake parallel workers. team-chat-browser
is synthetic component/API evidence, not live dialogue-quality acceptance.

Latest14/11 Notebook assistant supersedes the old AI-edit companion below:
NoteCompanion uses /study/notebook-assistant/{page_key}, not /study/ai-edit.
GET loads server history (latest20 completed pairs); POST /stream sends exact
page_content/selection, question<=900, optional manual model, output_language,
expected_revision and a fresh idempotency_key. DELETE resets with revision CAS.
Reuse fetchWithAuthRetry/consumeChatStream; preserve existing Chat callbacks.
Require saved receipt plus done before accepting a streamed answer as complete.
Interrupted/error/Stop turns retain input and reload history, never auto-resubmit.
Stop cancels local waiting/fetch, not a claimed provider remote kill. Abort on
unmount and fence principal/session/workspace/page; no private browser history.
Insertion is explicit only. Compare exact source snapshot or SHA-256 of raw
UTF-8 page_content; changed/unknown provenance asks confirmation, and recheck
the page before confirming. Never auto-overwrite. Keep all16 NoteStudyTasks.
Model/language controls are compact popovers, 52px/14px pane header, bounded
Select menus at320. scripts/notebook-assistant-browser.mjs reuses Vite5174 with
explicit API/SSE doubles; its isolated component harness is not BlockNote/live
auth/DB/provider acceptance. Old --notebook-only AI-edit fixtures are unchanged
and do not verify this contract. Source checks do not imply serving deployment.

Latest14/11 audit: map only independent-agents:v2/v3 run_started IDs to server
Stop. Ordinary fixed P3 Stop must remain local, including stale actor cache.
Before a selected Agent's root is confirmed, report retry without abort/success.
Terminal traces over1,000 events continue bounded cursor passes until drained.

Latest13/11 Stop/reconnect: only load public root metadata for the active
principal/workspace/conversation. Await server Stop acknowledgement before
aborting Agent SSE; outages retain retry and active state. F5 never resubmits
the model request. Trace drains cursor pages and polls only open/visible runs
until terminal; bound the composer card trace scroll on mobile. Keep async
scope fences. This is not durable human wait/reply/resume.

Latest 12/11: Agent detail has a Brain memory view; group profile Brain opens
reviewed shared memory, separate from whiteboard/config memory. AgentMemoryPanel
is owner/workspace/target scoped, has literal search/status/retention, pending
review, delete confirmation and metadata audit. Preserve form on CAS errors and
own-tab changes, clear private state on definitive access denial. Keep 52px
headers/compact icon controls/mobile320; no restoration of legacy Memory page.
Notification deep-links group via one-shot agent_group intent and group_memory;
consume the opener only after current scoped group loads, no redirect loop.
Review links open pending, not approved; consume group_memory/review_memory with
agent_group in one transition, preserving the sidebar Agent selection afterward.
Keep a memory draft mounted across its own Agent tabs, never across principals.
ChatSidePanel now uses one inline Radix nonmodal Content tree across desktop/
mobile (no Portal or overlay). Do not reintroduce responsive remounts that lose
filters/drafts. Keep desktop pushing Chat, mobile fixed/full width and Escape.

Latest 11/11 group context: GroupAnswerPin opens a nonmodal bounded popover below
persisted final assistant answers only in a saved group. Submit source Message ID,
group revision and exact quote; server supplies provenance, never client author/hash.
AgentGroupPanel has recipient-local assignments and pinned answers with Unverified
label and CAS unpin. Preserve whiteboard on config PUT; show removable stale member
assignments. Keep 52px dock, 14px regular header, compact 6px items and scoped async
fences. Route exit closes pin popover; directory mutations/return to Chat revalidate
the scoped group query. No notebook/private memory/old source modes are merged into
this feature. Browser doubles and --whiteboard live follow-up have separate receipts.

Latest 10/11 independent-Agent correction: AssistantAgent is available as a
personal Agent and group lead; all direct/group targets use the same actor
runtime. Public collaboration entries carry actual actor_run_id/session_id.
Render server-confirmed file refs with AgentFileDownload, never model-supplied
storage paths. Group profile lists paginated owner-scoped files; downloads use
the existing authenticated Study export path. Keep ordinary Chat free of group
profile. independent-agents-live.mjs verifies actual recipient runs, Markdown
download and same-recipient history with a disposable service session; it is
not Google consent or independent background/parallel worker proof. Do not
restore a fixed role chain or the removed three Chat modes.

Latest 10/11 profile follow-up: show the Chat header group profile only for a
saved group revision, including paused groups, never ordinary/direct Chat.
Overview shows actual members/coordinator/shared resources; gear opens config.
Keep the nonmodal 52px dock and workspace/principal/conversation scoping.
group-research-live observes cloned native fetch SSE (no response doubles),
uses a service-issued disposable session in an approved-owner synthetic space,
and only resumes verified turns from the same runtime version. Google consent,
Internet Deep Research and generic Agent file authoring are not proved by it.

Latest 10/11 directory/session follow-up: /agents has Personal/Groups/Skills,
52px headers and the sidebar Bot in the former external gear slot. Settings
remains in the workspace picker. Named groups persist atomically with selected
members/coordinator; Agent cards open typed direct Chat targets. SKILL.md import,
editing, export and CAS use real private APIs, not executable plugins. Keep
missing/deleted resource bindings removable and do not restore old Chat modes.
Auth bootstrap now verifies /auth/me before private UI. authSessionStorage owns
consistent rotated token persistence. Expired access is refreshable; 429/5xx or
network failures retain credentials behind the retry gate. navigator.locks
serializes same-origin refreshes; other-account storage still detaches the tab.
--auth-refresh-only covers reload/outage/rotation with labelled doubles; the
auth-reload-live probe uses actual service sessions, Google exchange double only.

Latest 10/11 group correction: Chat header opens AgentGroupPanel in the same
nonmodal right dock, mutually exclusive with memory/notebook/images/search.
Group settings/members/coordinator/shared skills/files/memory persist through
the owner-scoped revision API. AgentManager edits private resources separately.
The current group query is principal/workspace/conversation keyed. Group model
control says Per Agent; @ selects a typed member target, not a Chat mode.
Remove source-only chip/control and legacy Hybrid/RAG mode labels. Render only
actual public work exchanges from agent_message/collaboration, never prompts
or invented dialogue. Browser --chat-groups-only is explicit API/SSE doubles;
do not claim live provider quality or all build milestones complete.

Earlier direct-only snapshot (superseded): AgentManager lives in the existing Settings rail. Chat header
picker and @ query use server catalog dispatch_capabilities, UUID plus revision,
not display-name parsing as authority. Only CoordinatorAgent document-text dispatch
is connected; other definitions remain configurable but disabled as direct targets.
Guard async picker results by principal/workspace/conversation and preserve drafts
on invite failure. Removed members require explicit CAS reactivation, not POST retry.
Only public responding_agent identity appears above answers after SSE/reload.
No private prompts in message events; no auto/collaboration claim. Browser fixture
--chat-agents-only tests interaction/mobile, not live provider generation.

Latest 09/11 migration overrides instructions below to preserve the old default
deployment: Compose frontend now builds fe/Dockerfile.production, static Nginx
on 5173, /healthz, no-store entry points and immutable hashed /assets. Dev
remains 5174. API proxy disables response/request buffering for SSE/uploads.
Do not run npm in Nginx; build/test this tree. All old frontend/ runtime has
been removed at the owner's request, including the frontend/ directory itself.
The owner explicitly requested moving .env/example here, byte-for-byte; the
notice is LEGACY_FRONTEND_RETIREMENT.md, not an overwrite of README.md. The
existing .gitignore already contains every old rule and remains unchanged.
Vite local builds may load .env; Docker excludes it and keeps same-origin API.
Never put provider secrets in VITE_ values or change environment tracking.
Git baseline helpers pin 144 old files;
test:parity needs commit 743fa4628e33438ed18732fcde14347d9901092e available.
Default npm test discovers all test files, not a hand-maintained subset.
test:retirement verifies removal/config/tooling boundaries; audit-legacy-retirement
maps 144 pinned files to their existing fe/ replacement locations. These are
structural checks, not proof of full semantic parity or production readiness.
Never recapture/overwrite the pinned baseline. Legacy browser campaign scripts
are guarded and must be replayed only in a separate dated legacy checkout.
Session boundary detaches old cross-tab auth without deleting the other tab's
new tokens; never adopt a user object from storage as verified identity.
Learning revalidates on active return. Chat clears disk/cache after access
denial/deletion; Reader must not render cached originals/excerpts on query
failure. --resource-access-only verifies denial and retry using API doubles.
--chat-core-only covers current Chat entry points. --study-viewers-only now
uses Learning result tabs, not the removed Chat Studio header launcher.
See the 09/11 retirement review for exact evidence and open gates; no blanket
FE/644-item/production acceptance follows from unit/build/browser doubles.

Latest 09/11 settings follow-up: use AppearanceSettings/NotificationSettings
and the user-scoped /preferences query, not legacy localStorage reminder flags.
Display text/code and reminders are server persisted with optimistic revisions;
theme/language keep existing local behavior. PersonalDisplay applies content
tokens without resizing navigation/header UI. Settings groups are Personal,
AI/model and Data/system. Models/keys use a compact registry/detail; workspace
details load real overview data on demand. Keep provider controller/ACL intact.
NotificationBell owns filtered/paginated inbox, safe links, retry/error details,
mark-read handling and visible-only sync. Do not silently suppress reminders
because another unread object has the same type; do not call activity mastery.
Run --settings-upgrade-only for the complete Settings regression; its doubles
do not replace the live personal_settings_smoke API/DB check.

Latest 09/11 Settings supersedes admin navigation and the old AI three-column
page. One /settings?section=... rail/detail shell, 52px/14px regular header;
account/appearance/security, personal workspaces, models/accounts/keys,
activity/archive/system. Sidebar identity shows name/email, no global role.
/users and /workspaces redirect to Settings/workspaces; /ai-config to models.
Workspace create/rename/delete use self-service APIs and ownership checks,
not admin endpoints or a cross-user list. Backend roles/schema/membership ACL
stay intact; no permission bypass or data migration. Member/group UI is separate.
AI mutations/OAuth/cache behavior and explicit delete confirmations remain.
Quota uses the accessible Dialog; child account commands must not bubble Enter
into opening quota. --settings-only exercises synthetic API doubles only.
Settings/Manage workspaces are rows in the workspace picker, outside its
scrolling workspace list. Remove the old two-button footer and external gear;
creation lives in Settings/workspaces. Reserve Agent placement without a fake
control. --workspace-menu-only covers keyboard, mobile and a long list.

Latest 05/11 profile: goal/topic items use a light 6px frame, no separators,
12px item titles below 13px section headings. Analysis is concise: explicit
recent chat requests with provenance, traceable practice, comparable quiz
attempts, existing-policy next step and saved activity. Basis is collapsed.
Never call chat/activity mastery or claim full-text LLM inference: context is
bounded to 100 user messages/30 days, read-only and user/workspace scoped.

Latest 04/11: no result-header Notebook export beside Close all. Keep the
page-header Notebook draft button and item save actions. Studio/NoteStudyTasks
share studyTaskCatalog templates. Full-width quantity, separate exam MCQ/essay
counts, summary detail and prompt restore belong in notebook config. Profile
evidence is compact/read-only; its settings edit personal goals via the scoped,
revision-checked planner goals API, never mastery or recorded attempts.

Latest 04/11 correction overrides Studio/completion-in-header rules below:
remove the Chat Studio launcher; Learning has one result tab header (52px,
overflow menu, close-all). Retain Learning and tab viewers across routes and
tab switches, reset on user/workspace changes. Row actions use the existing
download/delete/mark/notebook APIs with confirmation and failure retention;
never manually mark quiz/deck mastery. Studio results open those same Learning
tabs. Learning's Notebook dock opens an unsaved draft, no conversation-recall
toggle; header export sends prose/selected test text only and rejects video.
NoteCompanion offers all 16 real Study jobs with page snapshots, model/output
language settings, idempotent submission and server-polled cards. Its existing
text-edit replies are still not a durable multi-turn Chat/Agent runtime.

Learning detail (04/11): one 52px header with regular 14px title and artifact
completion action on the right; no duplicate artifact heading in the body.
Use the shared action through a portal, preserving save/error handling.
Learning hides source sections only, never source data. Practice is centered
with an 8px frame. Mobile return-to-list is an accessible icon-only control.

Latest 04/11 follow-up: Learning is master/detail (activities left, practice
right), not a separate library/home. Search and type select share one row;
loaded-count and Show more share one footer. On mobile open the chosen work
area and return to the list without clearing the current answer. Keep profile
as an About-you/evidence dock, no profile popover. Create opens StudyDock on
Learning with in-page result tabs; no redirect to Chat. Planner headers have
Close only. All header heights remain 52px. Only seed the dedicated synthetic
Demo workspace, never manufacture learning outcomes in a real workspace.

Latest 04/11: compact Learning replaces the four destinations below. Keep
home goals/due/observed activity, Practice with all 16 saved viewers, header
Calendar/Work controls and mutually exclusive nonmodal right panels. Use real
/learning/planner PostgreSQL APIs; no local fake task persistence. Expanded
panels leave sidebar visible. Preserve dirty forms, saved answers, session
fencing, real totals, conflicts and explicit confirmations. Do not restore
Books/Reading navigation or pretend personal planning implements mastery paths.

Read the repository-root AGENTS.md first. `fe` is a separate app, not a rename
of `frontend`. Preserve the original tree and default Docker service.

Latest 04/11 correction: Learning home is NOT the 16-output transformation list.
`/learning/*` separates home/new/books/mastery/practice/reading. Ported horizontal
LearningCard and four learning destinations follow DeepTutor's actual components
with Apache attribution. Home only has due/observed activity; generated outputs
remain in child libraries. Books and Mastery creation are visibly unavailable;
saved goals are read-only, not fake paths. Existing practice and authorized
source multi-tab reader work. Backend LEARN-BE-01..11 stays deferred. Preserve
legacy deep links, manual saves and mounted quiz drafts across child navigation.

Latest 04/11: replace the Analytics dashboard with Learning.tsx at `/learning`.
Analytics.tsx is a query/hash-preserving compatibility redirect. The hub follows
DeepTutor's library/filter/review composition with only real existing Study data.
Keep all sixteen types, saved answers and profile ACL; goals/observations live
in a compact header popover, not old overview/practice/history/profile tabs.
Do not invent paths, mastery scores or session journals. Backend journey work
is LEARN-BE-01..10 in docs/IMPLEMENTATION_PLAN.md and is intentionally deferred.

04/11 Learning Progress overrides the older statistics guidance below: only
personal study/practice/history/profile, covering all 16 Study types. No member,
document-readiness, generic conversation, memory or generation-job metrics.
Use paged artifact summaries and existing ArtifactViewer practice/persistence.
Explicit study_status is self-reported and must never overwrite learning_progress
answers or become a mastery observation. Profile comes from the existing agent
service through the authenticated /study/learner-profile endpoint. Failed data
is unknown; retain other sections and fence user/workspace async responses.
Bell reminders are opt-in, after 18:00 while open: reviews, goals and unfinished
work. Reuse server deduplication; never fake email/push delivery. Notification
links can switch only to a currently authorized workspace before navigation.

Latest 03/11 correction overrides sidebar Studio guidance below: the book icon
opens Studio from the Chat header only. No duplicate sidebar/rail/mobile-nav
launcher. Keep the existing source/model snapshot and panel exclusivity.
Answer actions use FilePenLine to create an unsaved Notebook draft from exact
answer Markdown; do not confuse it with message edit or silently replace an
existing draft. Confirm replacement, preserve manual save and scoped drafts.
Compact Notebook has centered title/body columns with equal gutters, visible
add/grip controls, wrapping prose and local code scrolling.
Chat header correction (04/11): keep breadcrumb left. Images, memory and
progressive search sit immediately LEFT OF STUDIO in the right action group,
followed by Notebook and reserved group-info; not at the header's left edge.

Memory (03/11): long-term memory management lives in Chat's brain panel, not
Settings. Legacy /memory and /settings?section=memory open /chat?memory=1;
consume that intent once after workspace/UI restoration. Recalled is default;
there is no tab bar. A plain view heading replaces it, and the configuration
icon beside pending review toggles the real triple graph/statistics and saved
facts. Pending conversation candidates use a header badge + popover, never
automatic approval or recall before approval. No Notebook recall inside this
panel. Without a recall query, show explicitly labelled recent saved facts;
never label those as relevant matches. Search/last-question context stays visible.
Remove the extra management toolbar: add and bulk-delete icons belong beside
the Saved facts heading. Keep manual add, importance, pin, confirmed individual
and <=100-ID bulk delete, pagination and partial-failure selection. Backend
does not allow editing long-term fact content. Graph uses real TheDocAI triples,
not DeepTutor's L1/L2/L3 file layers. No fake relations or missing stats as zero.
Keep 350px/52px nonmodal panel chrome and workspace/principal fencing.

Chat Notebook (03/11): the header Notebook icon opens a mutually exclusive
right panel, not a direct page link. Recall/search is study-only, with saved
notes/pagination when no query; no personal long-term facts here. Preview is
read-only Markdown without raw HTML/remote images. New page writes inline via
the existing visual NotePageEditor; Save explicitly uses addFacts(study,
study_note), never auto-saves to the server. Empty IDs/errors keep the draft.
Browser-session drafts are keyed by principal/workspace; preserve on panel
switch, confirm discard, clear only the submitted version after success.
Full Notebook remains in the sidebar/header link. Open-page handoffs contain
an ID and scope, consumed once and resolved from the authorized paged list;
never edit a stale translated recall preview. Cancel any pending handoff when
the user opens a different note/new page. Keep provider quality separate from
the focused --notebook-panel-only browser fixtures.

Notebook (03/11): page-card shelf replaces expandable rows. Keep personal
study-note APIs, pin, export, search/pagination and confirmed bulk delete. The
delete icon is beside export on the same toolbar; first click reveals checkboxes,
then confirm selected IDs. Inline cancel clears selection; no extra selection row.
Search has one outer 1px focus border, no inner input outline. Child header is Notebook / current title at the
same 52px/14px regular scale, with the parent button honoring unsaved changes.
Allowlisted covers/icons are browser-local scoped user/workspace/note preferences,
not synchronized DB fields; don't put decoration into Markdown. No source-view
toggle or page-properties UI; saving content preserves stored importance.
Page overflow has download/pin/delete with confirmation after menu dismissal.
DOCX imports text only via Mammoth in a 10s worker, max 5 MB input/120 KB text,
with bounded ZIP metadata and macro/embedded object rejection. No Word HTML,
images or layout insertion; no legacy .doc. Markdown/text import stays supported.
NoteCompanion is a square full-height 350px right dock beside the whole writing
column, pushing the page header too. Header matches Chat at 52px. Narrow/mobile
uses a non-dimming right panel, no floating rounded outer frame. It uses existing /study/ai-edit,
not Chat tools: drafts only, accepted text inserts once, Save persists it. Clear
consumed insertions before editor remount. Ignore late responses after close,
workspace/principal changes. Dismiss only ignores the result; it does not abort
provider computation. No persistent per-line Dito threads, interactive learning
blocks or image generation are implemented by this UI. Keep fixture browser
evidence distinct from live provider/model quality.
Compact Chat editors use a <=304px insert menu without the example pane. The
BlockNote suggestion menu portals through its registered/themed body target
with fixed Floating UI positioning so scroll containers do not clip it. Keep
real block insertion, keyboard filtering/selection, focus and viewport fitting.
Full-page insert previews follow pointer hover immediately. Arrow keys resume
BlockNote navigation; Enter inserts the hovered item, not a stale keyboard
default. Invalidate hover when filtered items change. Compact Chat editors
never render the right preview, even on hover.

03/11 Sources change supersedes earlier separate Knowledge-page guidance below:
SourceLibrary replaces that page with a sidebar label/file tree. `/knowledge`
redirects to `/chat?materials=1` preserving docId and add-source intent. Keep
manual/AI labels, category summaries, source menus and all original management
actions. Composer SourceExplorer is selection-only; category checkboxes map to
explicit document IDs, never a hidden Chat category filter. Bulk-delete checkboxes
are separate from Chat source selection, list exact confirmed IDs, preserve
failed deletes and never touch unselected files. Scope all async publication to
session/workspace; deny writes until current membership grants OWNER/EDITOR.
ReaderPane has multiple file tabs, deduplicates by document ID, keeps inactive
viewers mounted and closes one tab at a time. Cross-workspace tabs cannot survive.
Historical workspace-browser receipts predate this Sources contract; use the
dedicated sources browser harness for its current focused acceptance.
Source labels default to collapsed; source search may expand matches. Keep
icon-only select-all and batch-delete entry outside menus, plus largest-first
size sorting. Source forms/summaries/confirmations are anchored popovers with
viewport limits. The portalled full-width upload zone must receive drop events
itself. Processing popover shows per-file backend values with 2s polling while
active; unknown progress is indeterminate, not zero or a fake animated percent.
Reader file tabs replace the outer title toolbar. Embedded document title is
regular weight without MIME subtitle; expand belongs next to authenticated download.
Both reader header rows are fixed to --workspace-header-height (52px), with
compact controls staying on one row. Expansion fills .workspace-content-row
while preserving sidebar/rail, not a fixed full-viewport overlay. Embedded
viewer root has no legacy 1100px cap; standalone viewer sizing is unchanged.
Menu-to-popover transitions queue the requested form/summary/confirmation and
mount it from menu onCloseAutoFocus, suppressing trigger focus restoration.
Source action menus are nonmodal; do not open a competing focus scope directly
from onSelect. Browser regression must click menu items with real pointer events.
Consume studyLaunchRequested once per location.key/workspace before writing local
UI state or navigating. Re-renders can precede Router's transition commit; never
let them replay the request and lock all navigation onto /chat?study=1. Opening
Studio preserves existing query parameters and waits for restored Chat UI scope.
StudyResultTabs owns the 52px result-tab strip: no horizontal scrollbar, active
result always visible, remaining open results accessible through overflow menu.
Retain close buttons and Arrow/Home/End navigation across all results, including
hidden ones. Use ResizeObserver for responsive capacity, not viewport guessing.
Study config and Notebook block-type comboboxes use Radix Select popups; retain
disabled models, exact request values, summary prompt changes and editor focus.
Result content fills the available tab; ArtifactViewer uses artifactViewer.css
with container-responsive player/reading layouts, not fixed transcript/index
heights. Podcast/Video lists default closed and remain toggleable. Preserve
speech lifecycle, seek, quizzes, card review, saved progress and downloads.
UI headings are 14px regular, body 13px; semantic Markdown emphasis stays.
Do not crop lesson illustrations: object-fit contain. Use --study-viewers-only
for all 16 types, desktop/mobile layout and representative interactions; its
synthetic image does not prove provider media generation or audio playback.
Keep FE-owned focus rings/outlines 1px, without the former 2px ring offset;
never remove keyboard focus to make it thinner. focusStyles.test.ts guards
against restoring 2px focus utilities/CSS. Studio options use a zero-minimum
grid track and shrinkable children; long filenames truncate with title text
without expanding source-selection forms or changing selected document IDs.

- Current business views, API contracts, quality gates and ACL come from TheDocAI.
- New layout code is in `src/components/workspace`; reuse existing view/renderer
  components instead of rebuilding mock versions of their business behavior.
- Keep color tokens in `src/index.css`, including all foreground/popover/input
  pairs. `workspace.css` is layout only; no competing root or dark palette.
  Chat composer is one surface, Studio a side band and management sections are
  unframed. Do not bring back the legacy auth split/gradients or CSS rules that
  force every muted label bold. Preserve handler/API checks when changing UI.
- DeepTutor-derived presentation primitives live in `src/components/deeptutor`:
  AppFrame, ChatComposer, NoteDocument and scoped CSS. Keep their source/license
  attribution, but inject only TheDocAI business actions. No Next.js API/store.
  Desktop has no global account header; workspace/notifications stay in sidebar,
  language/theme/logout in Settings. Mobile has only the 44px navigation bar.
  Geist/Lora are self-hosted Fontsource 5.3.0 fonts (SIL OFL), not remote imports.
- Notebook title is the first leading H1 of the same stored Markdown field, not
  a new database field. Preserve original source on open and title/body edits
  through notebookMarkdown helpers. Mobile gutter reserves both block handles.
- Toast bodies must not intercept form clicks. Keep the bottom-right viewport
  non-interactive except for its close buttons; test dialog submission under it.
- Scope all async work to its starting session/workspace. Preserve Send/Edit
  transaction semantics, original source identity and manual model selection.
- Keep all sixteen Study actions and protected/admin route behavior. Structural
  parity is necessary, not sufficient to prove runtime correctness.
- Studio is a Chat panel toggled by the sidebar book, not a primary navigation page.
  Sidebar conversation rows own pin/note/archive/delete/bubble and bulk selection.
  Mutations live in useConversationActions and reconcile both list caches only
  within their starting session/workspace. Never clear archived message history.
  Images/memory/progressive search are header controls; archive recovery is in
  Settings. Sources has one picker in the composer, no duplicate header folder
  or category filter. Keep categories in Knowledge and use shared selection for
  Send/Edit/Studio. Close popovers on route/workspace changes and Knowledge links;
  persistent Chat must not leave portals open on other pages. Do not restore the
  legacy in-Chat conversation-list dialog or hidden legacy category intersection.
  The full Manage workspaces / Settings redesign is intentionally deferred.
- Sidebar book toggles right-side Studio, also from other pages/mobile/rail;
  folder opens Resources (SourceExplorer/Knowledge management). Home keeps
  conversations/Progress/Notebook shortcuts. Book uses a workspace-scoped launch
  intent consumed by Chat after UI/model restoration and document loading, not
  a second source/model snapshot in the sidebar. Keep empty-selection rejection.
  The old header Studio icon is disabled/reserved for future group information
  and settings, not a working group manager. Do not copy unsupported learning APIs.
- Sidebar bottom is one row: avatar/name/global account role left, 30px new-chat
  icon right. It is 52px high like the header, with a 32px avatar. Use real auth
  identity, fallback initials and ellipsis; compact rail
  keeps an account link. Workspace picker uses TheDocAI book mark and 13px text
  matching Home, per the user's latest size correction.
  Model menu is a controlled top/end portalled Popover with collision limits,
  wrapped names/upstream IDs and compact quota. No clipped absolute placement or
  document outside-click handler that closes before a model option is selected.
- Sidebar magnifier opens JumpToDialog, also Ctrl/Cmd+K in the shell/rail.
  Search authorized current-workspace conversations (title/note), document names
  and supported page destinations, not other workspaces or fictional Agent/group
  APIs. Keep loading/retry/load-more states; close across route/workspace/session
  changes. The timeline retains its own local title filter. Mobile close/search
  controls occupy separate header slots, never overlay one another.
- Chat's memory/image/search inline panels match Studio chrome: 350px desktop,
  full viewport below 1100px, header 52px/title 14px regular, single divider,
  8px item frames with border-color hover and no shadows/nested panel frame.
  No dimming overlay or pointer lock; mobile Sheet is nonmodal, desktop pushes
  Chat rather than covering header controls. Studio/header panels are mutually
  exclusive. Commit local flags plus route updates in one startTransition with
  no layout gap; retain the one-shot Studio request guard and other URL keys.
  Search retains Read/details but no longer has Context/adjacent-chunk timeline;
  do not remove its backend API. Sort uses a checked radio menu. Resource shelf
  top inset matches Home, with no extra source-explorer top padding.
  Search input is left, the two scope icons right: controls are 32px high,
  centered in a 52px toolbar matching the header. Short-query hints sit outside
  that toolbar so they never change its height.
- DeepTutor is an architectural reference. Do not copy Next.js modules or assets
  without inspecting dependencies and retaining applicable license/attribution.
- No real `.env`, credentials, user messages, media artifacts or test sessions in
  tracked fixtures. Browser fixtures must block unexpected backend requests.
- Run tests, parity, lint, typecheck, build and browser checks. Keep failed receipts;
  report fixture tests separately from real provider/worker acceptance.
- Notebook is no longer the old Memori page. Keep `study` note writes separate
  from long-term memory; preserve the Apache-2.0 notice for the ported DeepTutor
  action menu. No folder/move/copy controls without real supporting APIs.
- Studio uses compact task tiles and results below in Chat. Preserve all sixteen
  configuration paths, strict manual models and explicit empty source selection.
- Studio halves have independent bounded scrolling. Notebook has no Study
  products; keep the old products bookmark redirect. Its full-page BlockNote
  editor persists Markdown, not arbitrary custom blocks. Preserve raw source on
  initialization, manual save, scope fencing and unsaved-back confirmation.
- Notebook plus/grip/slash controls use BlockNote SideMenu/SuggestionMenu.
  Restrict insert actions to the persisted Markdown schema; duplicate nested
  blocks with fresh IDs and preserve native drag cleanup. Do not advertise AI,
  file or source-reference actions without real supporting contracts.
- Results open as center tabs alongside Chat, not in the Studio results list.
  Chat, Studio, tabs and result headers share --workspace-header-height (52px).
  Studio tasks/result items and center tabs have 8px frames, not rounded page
  sections. Keep title ellipsis/tooltips, close buttons and keyboard tab behavior.
  Scrollbar tokens/color-scheme in index.css cover native scrollers and portals;
  retain explicit scrollbar-none exceptions, not global hiding/legacy colors.
  Keep the Study controller mounted outside the compact Sheet (<1100px), or
  closing the drawer will erase open tabs and practice state. Configuration uses
  the styled DialogContent with Portal/Overlay, not raw Radix Content. Row exports
  reuse downloadOutput; pending/failed runs are not downloadable artifacts.
- Update root inventory and impacted docs, and document changes in both FE trees
  when a shared business contract changes.
- Learning Progress has overview/practice/activity/statistics views, searchable practice
  records and due reviews. Keep the practice controller mounted across tabs;
  reset its identity on workspace/principal changes. Display recorded marks and
  self-reported card counts, not an overall mastery estimate from document status.
  Show failed metrics as unknown and preserve loaded sections on partial failure.
  Activity is bounded/latest-record data, not a complete learning session log.
  Match Chat's 52px toolbar, 14px regular title and small icon actions. Records
  and statistics use border-separated rows, not rounded cards. The legacy FE
  Dashboard is removed; its API capabilities are covered in Analytics and the
  parity script maps the retired route there. Old URLs must not restore old UI.
