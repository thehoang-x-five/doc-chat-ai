# Repository Guidelines for TheDocAI

24/11 plan3.42: the user explicitly removed item6 (extensions) from completion
scope. Do not reintroduce ZIP skill packages, HTTP/MCP connectors, Agent cron,
channels or browser sync as unfinished mandatory work. CLOSE26-13 is retired
from current scope, not implemented/PASS. Preserve existing Skills/SKILL.md
and grants; no connector enablement or deletion. Research remains internal.
This is a documentation-only scope change; FE source stays3.41/backend3.40.
Older snapshots mentioning open extensions are historical, not current gates.

24/11 plan3.41 records remaining scope and shared Send/Edit/Stop + read-only
event-cursor reconciliation. Backend stays3.40; do not infer a serving rollout.
Web-search UI was removed. Do not restore web CTA/consent/search as a missing
product feature; Research backlog now means authorized internal learning
sources only. Legacy optional web backend code is not a request to enable or
delete it. Read the final remaining-work section at the top of the plan:
items1/2 remain partial,3/4/5 need implementation. Item6 was explicitly removed
by the user in3.42, not completed; it no longer blocks whole-plan closure.
Existing Skills UI is not ZIP/MCP/cron/channel implementation. Preserve all
historical receipts and never change verdicts to fit the new scope.

24/11 plan3.40: actor-action-approval:v1 pauses only an explicitly requested,
already granted Study action on a quiescent root/lead. Bind owner/room/root/
actor/model/arguments/source versions and configured approval TTL. Decision
requires hash/revision/nonce; text reply cannot approve. One claimed worker
executes the frozen call before another model action, preserving remaining32k.
Rejection fences the tool across the root, including changed payloads/peers.
Approval never enables another connector/tool. Offer its schema only where
eligible, not in unrelated actor prompts. No migration, grants/model/budget
change or replay of an interrupted worker/tool. Main/bubble share Stop ACK/
ownership/completion-race handling; full Send/Edit/reconnect remains open.
Deployment guard now refuses pending actor waits as well as active runs/jobs.
Use current3.40 receipts in the plan; earlier3.39 and below are historical.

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

24/11 plan3.37: new independent team roots persist AgentTeamTask/Attempt in
PostgreSQL under team-task-store:v1. Root-first locks, unique active claims,
actor-bound immutable tokens and root deadline +30s; never renew32k/time.
Dependencies require correlated committed public outbox, not completed activity.
Result/outbox commit together; append live transcript only after commit.
Stop/fail/expired reconciliation closes open tasks/children, preserves results
and never replays actors/tools. Scheduler control may outlive the requester
lease, but deferred delivery must bind an existing public sender/recipient
message; it must never authorize renewed model/tool work. Keep legacy JSON/UI,
no historical backfill. Owner-only task API is metadata/no-store, no private
prose/history/tool args/lease token. Head team_task_store_v1 is applied;
71 old business tables unchanged.195 regression/119 Notebook/serving43/smoke15
passed, raw harness/fixture fails stay. API + Agentic worker loaded; FE unchanged.
Helper stopped, final guard0 run/job/6 idle workers. This is SQL task audit/
fencing, not durable actor wait/resume or full-plan/research acceptance.

23/11 plan3.36: execution-store:v1 adds central PostgreSQL diagnostics,
per-process bounded nonblocking export, finite content-free spans, heartbeat,
windowed error/p95 alerts, admin-only no-store explorer/ack and Settings UI.
Terminal replay/collision cannot overwrite a committed finish. Telemetry retries
never retry AI. Prefork owns its exporter; queue/drop/failure/stale signals mean
best-effort, not lossless audit or durable Agent recovery. Retention affects
telemetry only, never user notes/files/history/memory. Migration head is
execution_store_v1;71 business tables preserved.34 store/91 shared/FE206/
browser14/serving36/smoke15 passed; raw harness/migration fails stay.
API,FE and6 workers loaded,11 live exporter instances. Keep model/grants/32k
and all remaining durable/governance/research/learning/live gates open.

23/11 plan3.35: Notebook threads/proposals source + additive migration are
applied, not pending temp patches. Legacy missing-thread-ID stays default;
explicit ID must match owner/workspace/page. Keep per-thread history/summary/
image/receipt/reset/file boundaries. Proposal text comes from saved answers,
not client replacement; full-page hash/codepoint anchors, locked source/ACL
recheck and atomic accept/status. Comments/reject never edit content. Replays
do not queue enrichment again. Manual Notebook save uses expected-content hash;
accept updates actual NotebookNotes/BlockNote without losing unsaved draft.
Export source binds the actual thread before checking image-context receipts.
No persistent block IDs, draft promotion, new tool grant or durable loop is
implied.119 Notebook/shared134/FE204/browser65+64 passed; keep raw failures.
Migration backup is affected Notebook tables/revision only, not full DB restore.
Keep model/grants/32k/data and open NOTE/durable/governance/live/research gates.

23/11 plan3.34: public-run:v1 is a public projection, not a new durable actor
engine. Root wait is server-recorded from its action, not inferred from peer
questions. Terminal/handoff/new-turn differs from task completion; respect
staged versus committed and recompute authorized history without mutating rows.
Study action-approval:v1 binds scope/model/payload/source versions + immutable
expiry. Never auto-rebind legacy pending approvals or extend TTL on replay.
Keep root/member/room/payload locks and commit-before-dispatch; one Job is not
proof of exactly-once provider execution. Unknown non-read-only tools fail
closed before handlers; no generic exec/MCP/HTTP/delete permission is added.
surface_regression is offline, hash-frozen and needs attributed rubric labels;
missing/quota/partial/unknown cost must never become pass/zero or learning gain.
Focused158, Notebook93, adapters45, serving23/smoke15 passed; raw fails stay.
API and only Agentic recovery worker reloaded, FE5173 unchanged. Preserve
grants/model/32k, user data and all remaining CLOSE26/OBS26 durable/ops/live gates.

23/11 plan3.33 adds turn-execution:v1 at shared runtime and ToolRegistry
boundaries. Keep finite execution errors/outcomes distinct from published
answer quality/task completion/billing. ContextVar spans are per coroutine;
stream spans never bind a token across yield and close deterministically.
Agent/team model+tool use root UUID; Notebook persists the execution trace
with its receipt, replay emits no model execution. Production JSON logs use
JsonLogFormatter; never add raw errors/prompts/tool args or client text as
trace labels. Admin metrics are no-store/process-local, not global worker
aggregation or a quality dashboard. Keep approval/durable/governance/eval
gates open. Focused135, Notebook93, serving14/smoke15 passed; raw failures stay.
API is loaded, FE5173 unchanged; do not auto retry models/change grants/32k.

23/11 plan3.32 adds native JSON to the same renderer/schema/catalog/filter/export
and create_document_file:v1 grant. JSON is a document-json:v1 envelope with exact
Markdown and typed blocks, not a guessed dataset or executable model code. Keep
the seven previous formats, lineage/ACL/nonce/reset/Stop behavior and old grants
unchanged. Do not rewrite historical samples/receipts. CLOSE26 in the existing
acceptance file separates runnable tests from missing implementation/external
gates; all-plan completion is NOT achieved by preparing a test catalogue.

23/11 shared-task-team:v2 supersedes fixed batches: team_scheduler.py owns a
request-local dependency queue with exclusive per-member claims, FIRST_COMPLETED
dispatch and incremental results. Advertise create_tasks/wait_for_tasks, not
legacy assign_tasks/call_agent; preserve legacy parser/tests. Public task DTOs
contain goal/title/expected output/dependency UUIDs/owner/status, no private tool
args or reasoning. Worker sessions keep their own context across task deliveries;
one bounded idle-member wakeup via send_message consumes configured quota and
the SAME32k/cost/time budget. Input topups use only unreserved root capacity.
Claim rechecks dependency results under the root lock. Stop/revoke/disconnect
cancel and await all workers; human-input/budget pause marks unfinished tasks
deferred. No automatic process recovery or cross-user-turn background Agents.
Tasks UI freezes historical progress (no spinners on completed tasks), shows
expected output/dependencies/tool labels/timestamps, and never invents old details.
No new endpoint/migration/grant/model or rewrite of old acceptance receipts.

Latest23/11 Chat presentation: typed @recipient is inline with the first prose
paragraph. No Assignment/Discussion protocol label in chat; task/progress detail
stays in the Tasks pane. Do not change message kinds, stored text, citations,
permission checks or completed-answer actions to achieve this presentation.

23/11 follow-up: assign_tasks is NOT capped at two. Admit distinct idle members
up to group capacity (seven workers plus lead), configured total assignments
and shared step/tool/token/cost/deadline limits. Preflight recipients' own
prompt/history before dispatch; reject the whole unaffordable batch, never
silently drop tasks or give every worker32k. max_rounds is total assignments,
1..12, new groups default7; preserve existing persisted/missing-field default2.
Real model receipt group-live-20261123-fdada479.json sent3 turns and did NOT
pass quality: wrong synthesis, budget handoff, then actor failure/session401.
Transport/nonempty checks are not acceptance. Do not retry/switch models or
claim full team/Chat parity. Team remains request-local: no open queue claiming,
durable teammates, dependency scheduler or worker reactivation after finish.
Standalone Agent is independent; subagent describes a delegated caller-child role.

23/11 bounded-team:v1: lead assign_tasks (distinct teammates/batch),
separate AsyncSessions and disjoint budget leases within original32k/time/cost.
Serialize public journal/global evidence indices; never gather deliveries on
one AsyncSession or give each worker a full turn budget. Root-lock task claims
bind one actor run; Stop/revoke fence all workers. send_message is bounded
public mailbox context read between actions, not evidence or a spawned Agent.
Workers cannot create nested teams. Legacy call_agent is compatibility-only
in group parsing. Group profile adds Tasks beside Profile/Memory, projecting
authorized room messages/events, never raw state/arguments/reasoning. Typed
recipient @mentions and task-answer anchors preserve existing agent-answer
pin navigation. Keep config drafts/footer scoped to Profile. File/discussion
alone is not task completion, nor publication user acceptance. Model-quality
and equal-budget research gates remain separate from deterministic tests.

23/11 latest clarification supersedes profile Files tabs: use AgentFilesPopover
directly below bound documents inside Agent/group configuration. Keep scoped
API filters, draft/readonly behavior and nested Select/Escape handling. Notebook
composer has textarea first, one bottom row for image/sources/model/send.
No permanent reload in Agent picker, nested recall, group configuration header
or healthy notifications; retain error retry. Main memory reload also invalidates
its scoped recall. Keep useful single refresh controls for files/resources and
lists without full auto-sync. Do not add polling or remove reset/undo/regenerate.

23/11 follow-up: only ordinary Chat keeps the workspace Files header action.
Group Files lives in its profile; Agent Files is a profile subview beside Memory,
filtered by actual author/creator agent_id at API before pagination, including
public answer exports. Never derive authorship from group membership/leader.
Reader embeds viewer actions in the upper source toolbar via toolbarHost;
standalone DocumentViewer retains its header. Excerpt relevance uses a nonmodal
Popover, not the centered CitationModal or answer accuracy. Keep denial/cache
fencing and the closed directory-files-ui evidence pack unchanged.

23/11 directory/file follow-up: header breadcrumb must override the workspace
h1 rule (14px regular). Directory cards use the existing Agent launcher and
profile drawer, not the legacy split editor or implicit room creation. All
after Create exits with a draft confirmation; Cancel preserves the form.
Group profile has its own Files view, filtered at API by conversation_id.
Shared file rows show origin, name opens source-content preview, download is
separate. Preview revalidates lineage just like download. Never delete QA
artifacts or change existing grants/model/32k. Read AGENT_DIRECTORY_FILES_UI_2026_11_23.md.
Latest23/11 clarification: overview, members and configuration are ONE continuous
Profile tab, with separate Memory/Files icons; no five-view dropdown. Group title
is13px regular. AgentActionsMenu is shared by launcher/Chat/group; conversation
soft-delete is separate from deleting an Agent, confirmed and blocked while
running. Existing Agent save/revisions are28px-high outlined icon+label buttons
(Luu/Phien ban), on one row, not bare icons or large text actions. Creating
an Agent opens its launcher only after save succeeds. Memory merge stays on the
reload/add row. Keep scope/CAS/confirmation guards.
Personal and Group directories use compact unframed rows, not tall cards:
28px avatar/actions,13px names, optional one-line descriptions; preserve entry,
profile, permissions and pagination. No empty description spacer or text Chat button.
Keep directories centered within1040px, with existing24px desktop/12px mobile
gutters. Compact rows must not make the page edge-to-edge.
The group's dirty/save footer belongs only to its Profile/config view; hide it
in Memory/Files without discarding configuration drafts.
Group directory Configure navigates to its Chat with agent_group=1 to open the
right profile; name/Chat open only the conversation. No standalone group editor.

22/11 file-library UI supersedes creation wizard notes below: one continuous
Agent/group form, desktop two-column/mobile single-column. Shared Files dock
replaces image header action; Notebook lists only its page, group removes
its separate file list. GET /study/files is owner/no-store and revalidates
publication/source/session lineage, including legacy Markdown. Failed saved
answers never expose/export/download files; preserve old receipts unchanged.
Do not claim UI work fixed provider quota. Read FILE_LIBRARY_UI_2026_11_22.md.

22/11 Chat file live follow-up: read CHAT_FILE_LIVE_2026_11_22.md. Partial
source review preserves complete verified table rows and their scaffolding,
never unverified values. One file-draft repair uses the same model/evidence
and existing32k/review budget; publish only after an independent supported
review. No repair on verification outage or source-only. Never auto-package
generation/verification error messages as files (FILE_ANSWER_UNAVAILABLE).
Office grant stays opt-in in new templates, keeping the16-grant schema and
old definitions unchanged. Preserve quota failures; no automatic live retries.

Latest22/11 document-file:v1 adds bounded native MD/TXT/CSV/DOCX/XLSX/PDF/PPTX.
Read DOCUMENT_FILES_2026_11_22.md. Never execute model scripts, fetch embedded
URLs or grant Office file tools implicitly. create_text_file remains Markdown;
create_document_file:v1 is an explicit actor grant. Export accepts saved source
IDs, not client content; downloads revalidate branch/page/session/source hashes.
Native files bypass media queues. Preserve flush-only Edit and Notebook reset
purge, one spoken response plus its file, and the group's existing32k limit.

Latest22/11 supersedes four inner configuration tabs: existing Agent config is
one continuous form, creation keeps its wizard. AgentDetail and Chat share
ChatSidePanel; the desktop dock pushes both header and body. No profile subtitle
or choose-Agent flash during loading. Agent/group memory has owner-only recall
preview using the same bounded selector as runtime, not a grant or consumption
receipt. POST /memory/{agent|group}/{id}/recall rolls back temporary index work;
never persist preview as memory/config or expose private text in public events.
Keep actual context_usage ID/revision counts distinct from related current text.
See AGENT_PANEL_RECALL_2026_11_22.md; no migration, model or32k changes.

Latest21/11 Agent profile UI supersedes separate header tabs and the old
unconfirmed-Stop retry rule below. AgentDetail resumes the newest authorized
non-archived direct room, skipping group rooms, or offers a central Start.
Chat has one Agent profile control and one right-hand pane for configuration,
reviewed Agent memory and history. Keep configuration/memory drafts across
its tabs; compact grant/resource menus preserve existing payloads and ACL.
Before an independent root is discoverable, cancel the active local stream;
disconnect cancels the server stream task, not remote provider compute.
Confirmed roots still require server Stop ACK; outages preserve retry.
409 plus a confirmed terminal root reconciles saved history. Never cancel a
newer transport or change grants/model/32k limits. See AGENT_PROFILE_UI_2026_11_21.md.

Latest21/11: scoped_context_v2 adds owner-only memory revision snapshots,
restore/explicit merge/undo and persistent local vector recall. Read
AGENT_NOTEBOOK_COMPLETION_2026_11_21.md before reusing old receipts. Metadata
audit remains immutable; deletion purges snapshots/vectors and hidden merged
originals, never recover deleted text. Index binds scope/revision/hash/model,
uses only already-warm local embeddings, no download/egress. Entity links are
context hints, not factual triples. Group delta repair is bounded within32k.
Notebook has page-summary:v1 original-paragraph extracts and explicit raster
Vision. Revalidate original turns/sources/reset; never replay raw image pixels
or personal memory next turn. History/reset retain existing page/session ACL.
No old Agent grants/model changes, no extra room cleanup or hidden same-run
resume. Technical/source/serving/model acceptance remain distinct.

Start any handoff with docs/READ_FIRST_CURRENT_WORK.md. It records the user's
independent-Agent intent, reading order, current in-flight work, verified receipts
and deployment gaps. Update its current-session and next-step sections after
continuing; it is an orientation index, not a second implementation plan.

21/11 actor-actions:v1 adds explicit Study preparation, pending USER-quote
memory suggestions and opt-in generate_image:v1. Read AGENT_ACTIONS_2026_11_21.md
for receipts/limits. Study Jobs are staged with Message and dispatched only
after commit/Edit CAS; failed peer preparations never queue. Image generation
uses only the current user prompt/optional reference, never private context,
requires mode + actual recipient grant, and has a durable operation receipt.
Started/uncertain image operations never auto-retry; image billing is unreported,
not a zero-cost guarantee. No old Agent grants/model or32k limits are changed.
FE media admission checks readiness AND the actual recipient, never peer union.
Optional memory capacity must not discard an answer; scope denial still fails.
These adapters do not close full memory lifecycle or scientific quality gates.

21/11 actor Vision supersedes the old blanket media rejection below. Agent/group
request images use analyze_attached_image:v1 under the actual recipient's grant,
model, shared32k budget and TurnRuntime checks. Raw image stays request-local to
the actor adapter, never in its checkpoint/tool input/outbox; ordinary Chat USER
attachment persistence is unchanged. Observation Evidence is hash-bound and
Critic-reviewed, origin=image, not a Document/Chunk/consented web source. Finalizer
matches the persisted request hash and recorded tool observation. Never silently
reroute to Chat, share raw pixels with an ungranted peer or enable generation.
Full generation/Study acceptance, memory lifecycle and quality gates remain open. Read the
Vision report for exact source/test/serving receipts; prior packs stay immutable.

21/11 actor-workspace:v1 adds five read-only tools on AssistantAgent: source
listing/exact canonical chunks and public room draft list/read/search. Existing
definitions receive no new grants; new templates use the existing grant picker.
None/[] source semantics remain distinct. No filesystem, arbitrary code, URL
fetch or web grant is added. Source metadata is navigation, not a citation;
exact reads still pass EvidencePolicy/Critic. Draft files never become Evidence.
File reads require a genuine public file outbox receipt in the current root or
a surviving published past branch; exclude failed, staged and future Edit work.
workspace_reads holds hash-only server dependencies shared with the root and
rechecked at model/tool/publication, including uncited reads and peer work.
Raw workspace action results are not replayed into next-turn private history.
Tool count is not quality acceptance; see AGENT_TOOLS_2026_11_21.md. DeepTutor
was reviewed, not installed or vendored; preserve its pinned source/license map.

20/11 follow-up: user-turn continuation resolves the original USER goal only
from the same committed branch; goal_message_id requires a selected kind=goal
hash receipt. "Continue" is navigation, not a new grant or same-run resume.
Actor Critic receives the same bounded visible excerpts as drafting, retaining
global indices and full persisted Evidence. Accepted reviewed assistance does
not force another source repair; factual drafts still require evidence. Peer
assistance serves its assigned task without weakening original-goal identity.
Critic provider refusal with no provider/model identity is verification outage,
not proof of a model mismatch; real mismatched model identities still fail.
Notebook shares bounded context selection: up to256 same-page candidate pairs,
eight recent plus four ranked older pairs, whole-pair byte budgets, local-only
ranking. UI history stays20 pairs. Flatten and revalidate recalled source
dependencies before calls/publication/history/replay, never as fresh citations.
Notebook read locks allow overlapping source readers without waiving revoke,
content hashes, reset, session or page ACL. No page rolling summary, personal
Memori, cross-page recall or full CAP26-04/05 acceptance is implied.

20/11 answer-quality:v1 shares the answer standard, not permissions, across
Chat/RAG/research/actors/Notebook. action_policy applies execution ceilings over
existing actor grants; never union group grants. Notebook may invoke only the
explicit read-only source adapter, never autonomous tools, personal memory,
page writes or web. Empty Notebook document_ids stays page-only, never all-docs.
notebook_evidence reuses retrieval_tools + EvidencePolicy/Critic, validates
selection/Chunk ownership and content again before publication/history/replay.
notebook_evidence_v1 adds one JSONB receipt column; reset erases it with text.
Keep page provenance distinct from verified document evidence. Read the20/11
quality report for tests/deployment limits; this does not close CAP26-03..08.
Assistance v4 may regenerate one source-boundary-rejected proposal only when
caller reserves permit, then independently review the new text (max3 calls).
No repaired source claim is published directly; unsafe/citation failures do
not trigger this path. Actor total budgets stay unchanged; local Chat/Notebook
review step ceilings add one slot, not input/output/time/cost or tool grants.
20/11 team follow-up compacts duplicate source instructions. Text-only empty-
document peers may reserve one initial call; every later call still fences
the caller reserve. Capacity is a turn budget limit, never "Agent busy".
Inline-code field/value echoes only trigger at most one budgeted fresh draft;
never delete quantities/citations/code mechanically or bypass source review.
User chose to retain32k input and continue over new USER turns, not64k. A
preflight MAX_INPUT_TOKENS in a group may publish a typed operational handoff
only with already public completed peer work. No model call after the limit,
no interrupted draft, automatic retry, same-run resume or new grants. Observed
overspend, Stop, scope/source errors, other budgets and web/source-only keep
their existing failures. Finalizer binds exact notice and public outbox IDs,
rechecks sources/ACL, and stores continuation separately from task completion.
After a saved handoff, only selected/hash-fenced public work can populate the
next turn's team_reply, once. No previous private session union or reuse of
old citation indices. Review budget/verification outage must not masquerade
as retrieval outage; policy:v26 invalidates older Chat cache presentation.

19/11 team-continuation:v1: chat_context.team_reply_context supplies bounded
member public responses after actor history, never private stores. Evidence
review may suggest one visible-citation alignment rewrite within the existing
repair quota; actor must generate and independently verify a fresh draft.
Recheck input reserve after Critic before optional rewrite. Never publish
Critic prose or a blind marker replacement. Assistance v3 requires explicit
verified/team repetition flags; an incomplete review does not admit content.
test_team_continuation.py covers three-actor continuation and repair/reserve
boundaries using provider doubles, not research-quality acceptance. Keep raw
live failures and separate source/ASGI/serving tests in the19/11 evidence pack.
No new runtime engine or directory replaces TurnRuntime/actor_execution.

16/11 product target: read UNIFIED_AI_CAPABILITIES_2026_11_16.md and plan3.13.
Equal quality is the goal, not current acceptance. surface-capabilities:v1 is
authenticated adapter-readiness discovery only; never use it as permission,
provider health or evidence. Keep existing tool/config registries and ACL/grant/
consent/publication authorities. No automatic web, group-wide union of grants,
personal memory in Notebook, or silent actor-to-Chat fallback for media.

16/11 scoped-context:v1 supersedes task-only/literal-recall limitations below:
ContextService shares scoped recent/verified-summary/old-episode selection across
standard text Chat and actors, not private stores. Group is room-bound; exclude
agent.config.memory and deny private memory tools in group prompts. Automatic
approved recall requires existing memory-read/search grants. Only a loaded local
embedder can assist ranking; no memory egress/model download from recall. Actor
context receipts and memory revisions are revalidated before publication. Owner
memory edits are CAS/idempotent, omitted expiry preserves retention. Group state
is a projection of the public ledger, not proof of task completion. No implicit
personal extraction, new grants, cross-room group identity or full semantic/index/
graph parity. Read SCOPED_CONTEXT_2026_11_16.md for verification/remaining gates.

16/11 latest UI: remove source-info notices below answers, not source_policy
metadata, evidence gates or inline citations. Header memory follows context:
personal Memori for ordinary Chat, reviewed Agent memory for a direct Agent,
shared memory inside group profile for groups. Never carry/render the personal
memory pane into Agent/group rooms or unresolved room context. This does not
implement automatic semantic recall parity; read CHAT_HEADER_CONTEXT_2026_11_16.md.

16/11 supersedes labelled-background/auto-web UX below: one default Chat,
no visible old mode names (including FloatingChatBubble), no hardcoded AI
label or mandatory lead-in. Keep factual source gates; model-written assistance
may add uncited concepts/methods/hypothetical examples after an independent
bounded review, never new private/document/live facts or forged citations.
Provider/review/budget failure retains safe limits; review is heuristic, not
proof of accuracy. Web API is retained optional, not offered by main Chat UI.
Public peers carry their own validated cited_content/citations; legacy plain
content remains the feedback/pin/public-context identity. Group files and
speech by actor_run_id, not merely author ID; root files join its final answer.

16/11 source follow-up: Critic v12 carries optional bounded source_quote for
source-wide negative/exclusive claims. Quote presence alone is not a semantic
exemption: v7 found a real negative about another field used for an unrelated
absence. The bounded VI/EN guard now requires the original negative assertion
itself in currently cited evidence; paraphrased/translated absence is conservative.
This is a heuristic, not a complete-source audit. Assistance cannot restore
unverified corpus audits. Out-of-visible citations get at most one budgeted
actor rewrite, never more grants; repeated invalid citations fail closed.
Strip prose citations from delegated tasks (preserve literal code); recipient
tasks never grant caller evidence indices. A repeated citation failure is
local only for a peer delivery: publish no invalid response, report failure to
the caller and let it use valid completed work. Root invalid citations still
fail closed. Model/scope/Stop/budget failures are never swallowed by this path.
Mixed-draft refusals may retain only independently supported original factual
claims, never a rejected rewrite or unsupported sibling. Contract issues,
conflicts, invalid citations and retrieval/review outages still veto that path.
Parenthetical calculation sentences keep their final citation as one claim;
do not split comma clauses into orphaned fragments. Assistance v2 strips
markers only from its copied verified context, never the published source text,
and asks the model to name the unanswered field without prescribed prose.
Explicit VI/EN invoice/contract/document identifiers use a bounded source-ID
gate: a true fact about another identifier is not an answer. Original user
identifiers take precedence over delegated task identifiers. This is not full
entity resolution; require the ID in currently cited title/excerpt and keep
general help separate. Cache policy v20-requested-source-identity; historical
messages stay unchanged.

15/11 shared-evidence:v1 gates standard RAG text Chat and every independent
actor response before public publication. Preserve original goal source intent
on delegation. Critic/catalog support is not accuracy or proof of completeness;
never accept a Critic rewrite as new evidence. Missing private document facts
cannot become model guesses; general uncited knowledge must be labelled. Tool
outage is not an empty corpus. Revalidate cited documents/chunks at peer publish.
Web requires explicit approved query plus current owner/workspace/room and every
participating Agent's web_research:v1 grant. No default template web grant,
auto-egress/history query, source-only/image/Edit bypass or snippet-as-evidence.
One-turn Redis pack expires/revokes with a publication lock; fixed provider,
pinned public DNS, HTTPS443/no redirects/decompression, MIME/body/time/page caps.
No .env/key/auth/port changes. This MVP is not durable workspace web policy,
pre-fetch cancel, full fixed-P3 migration, deep-research reports or parity.
Read SOURCE_POLICY_IMPLEMENTATION_2026_11_15.md for receipts/serving limits.

15/11 per-Agent completion supersedes the parent-save UI gate: a completed public
response/question carries actor-only metrics and can be feedback/pin targeted
immediately via source_exchange_id + source_run_id, or a legacy saved parent
Message ID. Read only the root public outbox, never private run checkpoints.
Resolve author/text/hash on the server; reject requests/files/private
or foreign items. Pin IDs include exchange identity, and admission/publication
revalidates peer source content just like root pins. Append-only whiteboard pins
apply next turn without cancelling an in-flight actor; consumed pin removal,
config/resource changes and branch/Edit fences remain enforced. No new Message rows or DB
migration. Feedback keeps its existing process-local collector, not durable
user ratings. FE hides each unfinished answer's actions and removes visual handoff/hr,
not the public collaboration ledger used for team context.

15/11 team-context supersedes the old task-only peer note: group recipients
receive bounded public branch history and attributed public work products, not
another actor's private model/tool history. The saved coordinator stays the
team lead when another member is addressed. Actor rolling summaries require
matching public source lineage; skip legacy/stale/foreign/future/Edit summaries.
New summary generation must not inherit an unverifiable previous summary.
Root agent_activity events persist identity/run/session/state without prompts;
count actual thinking/tool actors, never waiting peers or fabricated concurrency.
Independent Chat must not enqueue personal Memori extraction from the generic
post-save hook; existing explicitly granted reviewed memory tools remain.
This is not full Chat/Agent tool parity, semantic Agent memory or durable wait.
Read TEAM_CONTEXT_2026_11_15.md under docs/agent-build-2026-11-13 for receipts.

14/11 shared-turn integration: conversation/turn_runtime.py owns per-delivery
provider execution, deadlines/cancellation and immutable scope, not global
history or grants. Chat standard/research, independent actor deliveries and
Notebook assistant use this core with separate domain publication adapters.
Notebook assistant history is isolated in notebook_assistant_threads/turns;
never create hidden Chat conversations or extract page content into Memori.
Saved pages require current study-fact ownership, sessions/membership are
rechecked under publication locks. Reset uses revision and erases text while
retaining idempotency tombstones. Shared execution does not imply tool parity
or durable actor wait/resume. See docs/agent-build-2026-11-13/
SHARED_TURN_RUNTIME_2026_11_14.md for source/test/deployment limits.

Reference-only Chat/Agent/group activity flows live in docs/uml/reference_repos/.
Read their source-map README and pinned source hashes; they describe upstream
DeepTutor/xiajiao/OpenAgents, not implemented TheDocAI runtime or closed UAG work.
Never copy their depicted grants/storage/lifecycle guarantees into product docs
unless the matching integration actually exists and has separate verification.

Latest14/11 audit: terminal checkpoints are frozen, including raw CAS. Public
peer events revalidate actor/group/resources/memory under publication locks,
not only the root status. FE routes only independent workflow IDs to Stop;
ordinary research Chat keeps local abort even with stale actor metadata. A
selected Agent without a confirmed root reports unconfirmed Stop and retains
retry/stream; this is not pre-admission cancellation or durable continuation.
Current receipts and exact limits: docs/agent-build-2026-11-13/VERIFICATION_2026_11_14.md.

THINKPAD14/11 pull audit at bbd6809 additionally rechecks Stop authorization
after the refreshed root lock: authenticated run owner, workspace membership
and non-deleted owned conversation. Hold root -> membership -> room -> children
locks through the ACK commit; initial API authorization alone is not sufficient.
Revocation before those locks returns404 without changing state/outbox, including
cancelled retries. See docs/agent-build-2026-11-13/PULL_REVIEW_THINKPAD_2026_11_14.md;
other-machine receipts do not certify local deployment or durable continuation.

Latest13/11 Stop/reconnect: /agent-runs/{id}/stop atomically cancels independent
root/children/outbox. Actor parent_run_id shares its root cancellation fence,
including admission, calls, Markdown writes and publication. Refresh locked ORM
rows; late fail/cancel cannot overwrite terminal states. Dynamic stale runs
cannot enter fixed-DAG recovery. FE discovers root after F5 and drains trace
cursors. Durable wait/reply/resume remains open. Preserve obsolete drafts in
server/drafts/agent-build-2026-11-13; never register those models/migration.
Read docs/agent-build-2026-11-13/README.md for receipts and deployment status.

Latest full-flow12–13/11: independent-agents:v3 uses bounded public Chat history
strictly before the current/edit target; peers receive only their addressed task.
Replay private actor history only when its completed parent has a surviving,
published response in the current branch. personal_memori_search:v1 is opt-in
AssistantAgent access to existing personal Memori semantic facts, direct-only,
not Edit/group, never a default template grant. Recheck owner/workspace/content
hash before calls/publication and do not replay raw recall. output_safety.py is
shared by Chat and public actor messages/Markdown persistence. This is not all
Chat/Study/image/Dito parity or durable continuation. Read handoff before release.

Latest 12/11 reviewed memory: AgentMemoryEntry is owner/workspace scoped and has
exactly one private Agent or group conversation target. memory_read/search:v1
read approved unexpired entries only; memory_propose:v1 requires explicit grant
and an exact quote of the original user request, pending owner review. Never
enable these tools implicitly on old definitions/templates or treat skills as
grants. Metadata-only audit, CAS review, expiry/deletion and current read revision
checks before tool/model/publication are required. Recall results marked
memory_context are not replayed as next-turn history. Delete erases memory text/
quote, not historical public messages/private run traces. Notification contains
no quote and resolves with review. Migration reviewed_agent_memory_v1 is additive;
test downgrade only on isolated agent_review_* DB. Consolidation, semantic/vector
recall, undo, durable continuation and all UAG packages remain unclosed.
Reference preservation uses scripts/archive_agent_reference_repos.mjs: private
archives and verified restores outside GitHub retain .git/local/ignored data;
only reinstallable deps/caches excluded after checking no tracked files match.
No reference deletion or full-plan acceptance is implied by a verified archive.

Latest 11/11 group context: member_instructions is conversation-local and keyed
by active Agent UUID; only that actor receives its assignment, never extra grants
or a changed private config. Group whiteboard pins only persisted public assistant
Messages in the same room. Server owns author/hash/time; POST/DELETE use group CAS,
PUT cannot rewrite pins. Max 16 pins, 4000 chars each, 16000 total. Revalidate source
hash/author/content at admission and before tools/publication; stale/deleted source
blocks until unpinned. Strip old citation markers; pinned text is untrusted context,
not factual evidence or extracted memory. Old group JSON defaults to empty fields.
See canonical plan revision 3.3 and integration review section 12; UAG-00..08 are
not all complete. Keep both reference repos until recoverable dirty-source archives
and acceptance; provenance hash/license manifest alone is not a backup.

Latest 10/11 independent-Agent correction supersedes the bounded role-loop notes
below. Production Agent/direct/group Chat uses actor_execution.py, not the legacy
GroupExecution. Each addressed delivery creates agent-actor:v1 with its own
inbox/history/session/model/tool loop; independent-agents:v2 owns the shared
budget and atomic publication. A peer call invokes the actual recipient runtime,
not a supervisor-authored peer response. Histories are owner/workspace/conversation/
Agent scoped; private configuration is never public event data. Group documents
remain explicitly shared/selected; only that Agent receives its private memory.
AssistantAgent is an optional grant preset, not a forced role stage. Markdown
draft files require create_text_file:v1, persist as agent_file with creator/run
provenance and real export/download. Skills never grant tools. No generic file,
automatic memory extraction, parallel/distributed background-worker or durable
resume claim. Recovery must not replay root or child actors as the fixed DAG.
See integration review section 9 and docs/IMPLEMENTATION_PLAN.md revision 3.

Earlier 10/11 source-gap/profile follow-up (historical): group execution v5 always reviews
answer quality before retained citations reach Critic/finalizer. Scoped research
has at most three distinct queries and reserves synthesis/review/verification
plus pending peer work within the original budget. Retrieval errors are not
empty-source fallbacks. No Internet tool/grant is implied by the research skill.
Group profile uses saved revision > 0, not enabled: hide it in ordinary/direct
Chat, retain it for paused configured groups. General Agent file authoring and
independent background sessions remain unimplemented; do not equate Study or
Markdown instructions with those tools. See integration review section 8.

Latest 10/11 directory/auth follow-up: /agents owns Personal/Groups/Skills;
sidebar Bot occupies the former external Settings slot. Settings stays in the
workspace picker; old Settings/agents links redirect. Built-in skills are real
skill_packages/*/SKILL.md; owner-private custom Markdown persists in agent_skills
with CAS, import/export and bounded YAML metadata. Binding explicitly activates
instructions, not executable grants; this is not DeepTutor read_skill-on-demand.
Admission snapshots skill content/hash and rechecks before publication. Named
group creation is atomic with members; private/shared resources remain separate.
FE boot verifies /auth/me before private content, refreshes expired access tokens,
persists rotated pairs in all auth keys, serializes same-origin tab refreshes and
retains credentials on transient failures. Never turn outages into logout or
adopt another account from storage. Auth restore retry is explicit. See the
integration review sections 6-7 for current receipts and scope limits.

Latest 10/11 group correction supersedes the earlier Coordinator/source-only
slice: Chat remains unified; do not force source_only from Agent selection or
restore the removed mode control. ConversationAgentGroup has owner-scoped CAS
configuration. GroupExecution runs bounded real coordinator/peer exchanges with
correlation IDs, shared budget, durable run/outbox, scoped retrieval and one
atomic finalizer. All four roles retain their saved identity/config/model.
Private Agent memory/files are not implicitly shared into group context. Group
skills are versioned instruction skills, not arbitrary executable plugins.
Agent/group/member/document scope is rechecked before calls and publication.
Interrupted dynamic runs fail visibly with retry required; never resume them
as the fixed research DAG. No claims of automatic memory extraction, background
continuation, general artifact authoring or live model quality from test doubles.
See docs/agent-build-2026-11-09/INTEGRATION_REVIEW_2026_11_10.md.

Earlier 10/11 direct-only snapshot (historical, superseded): Settings rail includes AgentManager; API registers
both agents and preferences. Single Alembic head agents_preferences_merge_v1
merges independent Agent/preferences branches without rewriting their history.
Direct Chat currently supports CoordinatorAgent only, repository text/source_only
through P3/Critic/finalizer; reject other capabilities and images, no silent fallback.
agent_id and agent_revision are an inseparable typed pair on Send/Edit/SSE.
Snapshot config is private run state, not an event; public responding_agent has
ID/revision/name/icon only. Recheck current owner/workspace/member/config before
tools, draft and publication; recovery cannot substitute or lose the snapshot.
Chat picker/mention resolves IDs and explicit reactivation uses membership CAS.
No auto routing or addressed peer collaboration claim. See docs/agent-build-2026-11-09/
INTEGRATION_REVIEW_2026_11_10.md and the source refresh linked from the main plan.

Latest 09/11 FE migration supersedes parallel/default-deployment notes below:
the default Compose frontend builds fe/Dockerfile.production and serves static
Vite assets through Nginx on host 5173 (container 80). Dev fe/ remains 5174.
Do not run npm in the serving Nginx container; use fe/ gates or the isolated
lockfile audit. The API still has development source mounts: this switch is
not whole-stack production acceptance. Never restart active API/workers for
an FE rebuild. At the owner's explicit request, the legacy frontend/ runtime
has been removed: 143 tracked files plus node_modules/dist/build metadata.
The owner then explicitly requested moving the remaining configuration into
fe/ and removing the folder entirely. frontend/ no longer exists. Its .env and
example moved byte-for-byte to fe/; existing fe/.gitignore already covers all
old rules, and the notice is fe/LEGACY_FRONTEND_RETIREMENT.md. Never overwrite
fe/README.md or server/.env, recreate frontend/, or add environment ignore rules.
Preserve the moved configuration contents and intentional tracking policy.
Parity reads the SHA-256 checked Git baseline at commit
743fa4628e33438ed18732fcde14347d9901092e, not a mutable live legacy tree;
CI needs that history. npm test discovers every fe/src/**/*.test.ts file.
Run npm run test:retirement to verify no legacy runtime/source mount returns.
Fifteen historical browser probes now import legacy_frontend_guard.mjs and
refuse this checkout before test side effects. Historical 644 closeout/batch
generation also refuses without legacy source; replay in a dated checkout.
Do not silently substitute fe/ paths in old receipts. The removal is a code
maintenance decision, not closure of the outstanding product/research gates.
Cross-tab identity changes detach the old tab without adopting storage users
or erasing the new tab's auth. Late auth responses are generation-fenced.
Learning revalidates lists/details on return without resetting mounted drafts.
Chat removes cached messages on 401/403/404/410; Reader hides old viewers and
excerpts after load errors. Keep retry and visible failures. These fixes are
FE state behavior, not changes to RAG, scoring or authorization on the server.
Current receipts and unfinished gates live in docs/reports/acceptance/
FE_STATE_CACHE_RETIREMENT_REVIEW_2026_11_09.md. Historical receipts do not
certify this UI; Google doubles do not establish real consent/mail delivery.

Latest 09/11 personal settings: /preferences stores explicit display/reminder
settings by authenticated user, with revision-checked PUT and a dedicated
personal_preferences_v1 migration. Never mix preferences with inferred mastery.
fe/ NotificationBell uses /notifications/sync with the saved opt-in, timezone,
hour and category flags. Calendar alerts use their session times independently
of the digest hour. Generate per-object/revision, not one unread item per type;
never include answers or infer mastery from opening/generating work. Sync is
one transaction. Poll only while visible; no off-app push/email claim. Keep
legacy reminder endpoints compatible but do not restore their FE polling.
Inbox supports category/unread filters and pagination; failures retain rows
and read mutations must succeed before showing success. Theme/language remain
browser-local; text/code and reminder settings persist per account. Browser
--settings-upgrade-only is API doubles, not live provider acceptance.

Latest 09/11 Settings supersedes the old admin/three-column configuration UI:
fe/ uses /settings?section=... for account, appearance, security, personal
workspaces, models, Cloud Code, API keys, activity, archive and system health.
Header is 52px/14px regular with a compact navigation rail/detail layout.
Do not mount Users or expose global role labels/admin navigation; legacy
/users and /workspaces redirect to personal workspaces, /ai-config to models.
Self-service workspace CRUD keeps owner checks and delete confirmation.
Do not drop backend role/schema or weaken ACL: personal use is not permission
to manage other accounts. AI controller/OAuth/cache logic remains preserved.
Use --settings-only for explicit browser API doubles, not live provider proof.
Settings and Manage workspaces live in the workspace picker, not an external
gear/utility popover. Only the workspace list scrolls; both action rows stay
outside it. Creation lives in Settings/workspaces. No fake Agent placeholder.

Latest 04/11 follow-up: remove the result-header Notebook/export button beside
Close all and its selection-copy handler. Keep the page-header new Notebook
draft button, list-item save actions and Chat answer-to-Notebook unchanged.
Notebook and Studio share studyTaskCatalog prompts; counts fill the form width,
mock exams have separate MCQ/essay counts, summary has detail selection.
Profile has compact observed evidence and inline goal settings persisted through
scoped /learning/planner/goals with revision conflicts; observed scores are not
editable. This is goal configuration, not full DeepTutor learner preferences.

Latest 04/11 correction supersedes header Studio/completion-action guidance:
Chat has no Studio launcher. Learning owns creation and a single 52px result
tab header (overflow menu, close-one/close-all). Keep its mounted runtime across
route changes, fenced by principal/workspace; do not discard quiz/case drafts
on tab switches. Download/delete/manual studied and notebook export live on
list items; quiz/deck completion remains assessed/reviewed, not manual mastery.
Learning's Notebook dock has no conversation recall. Its header opens a draft;
result-header FilePenLine copies eligible prose/selected test text, rejects
video, and confirms draft replacement before explicit save. Notebook assistant
has all 16 real Study-run launchers, scoped page snapshots, model/output-language
settings and shared run cards. This is not durable multi-turn Dito/NOTE-01..08.

Latest Learning detail correction (04/11): use one 52px/14px regular pane
header; portal the explicit artifact completion action into its right side.
Do not repeat artifact title/separator in the body. Hide source sections only
in Learning practice, retaining source data and other viewers. Center practice
with an 8px framed tool; mobile list return is an icon, not a text toolbar.

Latest 04/11 Learning follow-up supersedes separate home/practice and profile
popover: /learning opens an activity list on the left and work area on the
right. Legacy practice URLs still work. Search/type filter share a row; real
loaded counts and Show more share one footer. Profile is a nonmodal About-you
panel, with goals separate from observed evidence. Create opens the existing
Studio/controller/results on Learning, not a Chat redirect. Planner panel
headers keep Close only (no expand or cross-panel toggle). Demo workspace
"Demo học tập" is explicitly synthetic, not learning-gain/benchmark evidence.

Latest 04/11 planner correction supersedes Books/Reading/four-destination UI:
Learning home has saved goals, due practice and observed recent work. All 16
saved activity types remain in Practice. Calendar and Work open mutually
exclusive Chat-style 350px/52px panels with expansion that preserves sidebar.
Personal tasks/sessions persist through /learning/planner in PostgreSQL with
user/workspace ACL, retry IDs and optimistic versions. Recurrence is an
attributed DeepTutor port, not its SQLite/auth stack. Configured session
reminders poll while the app is visible; no off-app push/email claim. Books
and source reading are removed from Learning, not from the Sources shelf.
Journey/mastery research remains separate; task completion is not mastery.

04/11 Learning correction supersedes the flat-library hub below: use distinct
DeepTutor-style Books/Mastery/Practice/Reading destinations and `/learning/new`.
Home has navigation, due work and actual observed activity only, not all Study
outputs/type filters. LearningCard ports upstream horizontal identity slots.
Practice and source reading reuse real APIs; book/path creation stays disabled.
Existing LearningGoal records are not Mastery Paths; generated Study Guides are
not Books. Backend work is LEARN-BE-01..11; do not invent progress or sessions.

04/11 Chat header correction: "left" means immediately before Studio within
the RIGHT action cluster: images / memory / search / Studio / Notebook / group
info. Keep the Chat breadcrumb/title at the left edge. Handlers are unchanged.

Latest 04/11 Learning hub supersedes the Learning Progress dashboard below:
`fe/` uses `/learning` with a DeepTutor-inspired activity library, group/type
filters, due reviews and existing practice viewers. No four-tab dashboard,
aggregate charts or invented Mastery Paths. `/analytics` redirects while retaining
its query/hash so existing reminder/quiz/artifact links work. Personal goals and
existing concept observations are read-only in a header profile popover.
New journey/session/mastery backend work is deferred to LEARN-BE-01..10 in
docs/IMPLEMENTATION_PLAN.md; this UI does not implement or validate that work.

Learning Progress (04/11) supersedes the older operational-statistics contract:
fe/ Analytics shows personal practice across all 16 Study types, saved learning
history and the existing agent learner profile. No workspace counts, Memori,
generic conversation updates or job-generation states as learning outcomes.
Artifact completion is explicit/self-reported, separate from scored mastery.
Use /study/artifact-summaries limit/offset and selected progress metadata, not
N+1 body downloads. /study/learner-profile uses authenticated user + membership.
Opt-in evening notifications also cover due cards, near-deadline goals and
unfinished saved work, daily/unread deduplicated; no off-app scheduler/email.

Latest UI correction (03/11) supersedes sidebar-book launch guidance below:
Studio's book toggle now lives in the Chat header only, not the sidebar/rail.
Keep the existing scoped source/model launch snapshot and mutually exclusive
right panels. Answer-to-notebook uses FilePenLine (distinct from message edit)
and opens an unsaved inline draft; confirm before replacing another draft.
Compact Notebook title/body share symmetric gutters. Keep both add/grip handles
visible, wrap long prose and scroll code locally rather than widening the panel.

Sources redesign (03/11) supersedes older notes saying categories live on a
separate Knowledge page in `fe/`. `KnowledgeBase.tsx` is now a compatibility
redirect to Chat's `materials=1` shelf; `SourceLibrary` owns grouped labels,
manual/AI categorization, source menus, uploads/imports, archive/restore,
downloads and distinct bulk-delete selection. Reuse existing category IDs and
content_summary, never regenerate summaries just by opening the menu. Category
checkboxes produce explicit document IDs for Chat, not hidden category filters.
Do not restore the old card/category page or remove the compatibility URL.
SourceExplorer remains the compact composer picker. ReaderPane supports multiple
document tabs with retained viewer instances, closes only the requested tab and
clears on workspace/principal changes; closing the reader shell closes all tabs.
Source write controls require current workspace OWNER/EDITOR (not global admin).
Backend PATCH /documents/{id}/title only edits a validated display title with
read/write ACL and a document row lock; no migration/blob rename/reindex. New
backend source needs reload after active jobs/streams are idle; do not restart
workers or a busy backend to make UI tests pass. Browser API doubles are not
evidence that the currently serving process has loaded this endpoint.
Sources follow-up: labels are collapsed initially (search can reveal matches).
Select-all and batch-delete entry are icon-only toolbar controls; size sorting
is largest-first. Imports/summaries/rename/confirmation use anchored popovers,
not centered dialogs. Keep drop handling on the portalled full-width upload
zone itself. Processing opens per-file backend progress; poll active documents
every 2s, use indeterminate progress when no finite value is reported, never
animate invented completion. Reader has no duplicate outer title toolbar or
embedded MIME subtitle; regular-weight filename and expand beside download.
Reader file-tab and embedded viewer toolbars both use the 52px header token,
without wrapping. Expanded reader fills the content row, NOT the viewport:
leave sidebar/rail visible. Remove the legacy 1100px max-width only from the
embedded viewer root; do not stretch document pages or change standalone viewers.
Source-menu overlays use an explicit handoff: queue the target in onSelect,
open it from onCloseAutoFocus and prevent the menu restoring trigger focus.
Keep these action menus nonmodal so they do not trap focus away from a new
portalled popover. Test actual pointer/keyboard interactions, not el.click().

Notebook follow-up (03/11) supersedes the expanded-row shelf below: fe/ lists
study notes as page cards with optional cover/icon. Child headers are 52px,
14px regular breadcrumbs (Notebook / current title); parent navigation keeps
the unsaved-change guard. Bulk-delete stays beside export on the search toolbar:
first click reveals selection checkboxes; selected notes require confirmation.
An inline cancel icon clears/exits selection; never add a separate selection row.
Search focus belongs to the outer 1px field, not a second inner input outline. Cover/icon are
allowlisted browser-local preferences keyed by user/workspace/note, NOT database
metadata or cross-device sync, and must never alter Markdown. Child pages use
visual editing only: no source-view toggle or page-properties/importance UI.
Keep stored importance unchanged. Page overflow menu has real download/pin/delete;
confirmation opens after the menu closes. DOCX import extracts plain text using
Mammoth in a bounded/time-limited worker, never injects Word HTML, images or layout.
Reject macros/embedded objects/unsafe ZIP metadata and keep the draft unsaved.
Legacy .doc is unsupported. Markdown/text import stays capped at 120 KB.
NoteCompanion is a rounded scoped writing tool
using existing /study/ai-edit: proposal only, no tools/RAG or automatic writes.
Accept inserts once into the real editor; saving remains explicit. Consume the
insertion request so remounts cannot replay it. Pending results are
discarded on close/principal/workspace change; dismiss does not cancel remote
provider compute. No DeepTutor persistent per-line threads/media blocks claimed.

Conversation UI follow-up (02/11): Studio is a toggled Chat panel, never a
primary sidebar page. ConversationTimeline owns per-row menus, notes, pinned
groups and selection; useConversationActions owns scoped server mutations and
active/archive cache invalidation. Do not restore Chat's old conversation-list
dialog or menu/header tools inside it. Images/memory/progressive search are Chat
header controls; archived conversations use Settings' archived section. Chat has
one Sources picker in the composer, not a duplicate header folder or category
filter. Categories remain in Knowledge. Send/Edit/Studio use the shared source
selection only; never restore a hidden legacy category intersection. Close source
and composer popovers on navigation/workspace changes because Chat stays mounted.
The user overrides DeepTutor's book shelf: book = toggle Chat Studio on the
right (including mobile/rail), folder = Resources/source list/Knowledge. Home
keeps conversations/Progress/Notebook shortcuts. Opening Studio from another
page hands a workspace-scoped intent to Chat, which snapshots current sources,
restored model and conversation before mounting Study. The Studio launch
request must be consumed once per Router entry/workspace BEFORE local
state writes: closeReader can rerender before the navigation transition commits,
otherwise the effect loops back to /chat?study=1. Wait for Chat UI restoration,
preserve existing search parameters, and never replay the intent on unrelated renders.
The former header Studio
control is disabled/reserved for future group information/settings; do not fake
group functionality or restore a second Studio launcher there.
Chat/Studio/result-tab/result-view headers share --workspace-header-height
(52px). Studio task tiles, result items and center tabs use 8px corner frames;
keep the panel itself a full-height band and preserve independent scrolling.
Study result tabs do not scroll horizontally. StudyResultTabs measures the
available toolbar width, keeps the active result visible and puts additional
open results in a keyboard-accessible overflow menu without closing them.
Keep Chat reachable and header height 52px. Study configuration (model/language/
summary/category) and Notebook block type use the existing Radix Select popup,
not native selects. Preserve disabled models, persisted choices, source IDs,
summary instruction updates and editor selection/Markdown behavior.
Result viewers use artifactViewer.css and the available pane height, not fixed
580px/620px transcript/navigation limits. Header is 52px/14px/regular. UI text
is compact/regular; preserve semantic Markdown emphasis. Podcast and Video
right lists default closed, open by their own toggle. Wide-pane lists scroll
independently to the bottom; narrow panes stack and scroll without clipping
controls. Video imagery uses contain, never crops source illustrations. Keep
quiz/card grading, saved progress, speech lifecycle, seek and exports unchanged.
The 16-viewer browser harness uses explicit synthetic payloads/media doubles;
screenshots are not live MP4/TTS or research-quality evidence.
FE-owned focus rings/outlines are 1px, not 2px. Shared controls have no 2px
ring offset; retain visible keyboard focus and existing colors. The focusStyles
regression scans FE source. Studio configuration uses a minmax(0, 1fr) grid
with shrinkable children so long source names cannot widen select-all forms.
Native scrollbars use the single light/dark token set and color-scheme in
fe/src/index.css, including portals/code. Do not restore global scrollbar hiding
or competing legacy thumb colors; explicit scrollbar-none opt-outs remain.
The sidebar footer has real user avatar/name/global role on the left and a
30px new-conversation icon on the right in one row. Keep fallback initials and
long-name truncation; account opens existing Settings. Its height is the shared
52px header token, with a 32px avatar. The sidebar magnifier opens a scoped
Jump to dialog (also Ctrl/Cmd+K), not the timeline-only filter. Search existing
places, active workspace conversation titles/notes and document names; keep
pagination/error states and do not pretend this is global content retrieval or
unimplemented Agent/group search. Close on route/workspace/principal changes.
Model selector uses a
controlled portalled popover, top/end collision-aware placement, viewport bounds
and wrapped labels/compact quota. Do not restore clipped absolute menus or
outside-click handlers that race selection inside portals. The compact workspace
picker uses the existing TheDocAI book mark and 13px name matching Home, no login redesign.
Chat header tools use 350px inline desktop side panels, full viewport below 1100px,
52px headers and 14px regular titles matching Studio. Keep one outer divider,
8px item borders and restrained border-color hover, without nested panel frames
or shadow effects. No dimming overlay/pointer lock; desktop panels push Chat,
mobile Sheets are nonmodal. Studio and header tools are mutually exclusive:
opening a header tool clears only study/tab/run query keys; opening Studio
closes the header panel. Batch local state and Router navigation in one React
transition and keep zero layout gap so switching never paints double/blank
panels or changes Chat width. Do not remove the one-shot Studio intent guard.
Progressive Search no longer offers the adjacent-chunk
Context/timeline button; retain Read/details and leave the backend API intact.
Conversation sort is an explicit checked radio menu, not a silent toggle.
Resources shelf has the same top inset as Home; do not re-add source padding.
Archive/deselect must not clear message history. Manage workspaces / full
DeepTutor Settings redesign is a later target in Implementation Plan section 4,
not completed by these changes. Existing workspace dialogs/permissions remain.

Learning Progress UI (02/11): `fe/src/routes/Analytics.tsx` follows the DeepTutor
learning-record layout with overview/practice/activity/statistics views. Keep actual quiz
marks, scheduled reviews, user-marked card counts and bounded-history coverage
distinct; do not restore a synthetic mastery score combining ingestion readiness
with learning outcomes. Empty results are unknown, not zero performance. Preserve
the existing LearningReviewPanel grading/idempotency and workspace/user-scoped
cache. The legacy Dashboard component in `fe/` is removed: old dashboard URLs
open the unified flat Statistics view. The 52px/14px toolbar matches Chat, and
learning records are border-separated rows, not rounded cards. This UI change
does not implement the target Learning Agent or a new learner model.

FE visual consolidation (02/11): `fe/src/index.css` owns the light/dark color
tokens for both normal views and Radix portals. Do not restore the conflicting
workspace.css root/brown-dark token overrides or global bold-muted-text rule.
ChatComposer has one surface containing its source/model controls; Studio is a
full-height side band, not a floating card. Compact Header uses explicit layout
classes, never absolute-positioning notifications over another navigation row.
Settings sections, AI provider columns and Knowledge categories use restrained
bands. Login/register/reset use the same tokens instead of the old marketing
split/gradient layout. This is FE presentation work, not dynamic Agent CRUD,
collaboration, backend deployment, Google consent or live model acceptance.

Implementation priority (02/11, revision 2.0): `docs/IMPLEMENTATION_PLAN.md` is
the active build sequence for dynamic configurable Agents and collaborative Chat
on `fe/`. Pause the historical 644-case acceptance campaign while implementing
vertical slices. Agent definitions/config revisions, skills/grants and room
membership precede addressed task/message collaboration; memory/knowledge,
multimodal navigation, learning and bounded Research follow. Formal acceptance,
load and research comparison come after integration, not before coding; retain
focused safety/migration/regression checks within each slice. All new BUILD and
VERIFY boxes remain TARGET until corresponding implementation/evidence exists.
The user supplied a broad master prompt; do not restore removed source modes,
copy unlicensed Video-RAG code, enable video/web prematurely or treat the current
four role registry as database-backed customizable Agents. `auto/direct/collaborative`
are proposed collaboration strategies, not old source policies or existing API
enum values. Keep `frontend/` and its default deployment until a separate rollout.
Preserve old receipts; 210/644 predates unified Chat and is not target acceptance.

Plan discoverability (02/11): the pinned planning table in `docs/README.md`
links the active implementation plan, integrated target, 644-case legacy plan,
findings and FE change record. Keep one canonical copy and reciprocal links;
do not move/copy evidence-sensitive files simply to group them visually. New
plans must be indexed there. User-supplied group-chat UI screenshots are target
UX references in Implementation Plan section 3.1, not implemented capabilities.
Conversation context trees must filter private resource metadata as well as
content; they are authorized read models, not raw storage/filesystem access.

DeepTutor UI port follow-up (02/11): the parallel `fe/` app now uses adapted
AppFrame, ChatComposer and NoteDocument presentation primitives with scoped CSS
and self-hosted Geist/Lora fonts. Preserve Apache-2.0/OFL attribution. Desktop
has no global account header; workspace/notifications remain in navigation and
language/theme/logout in Settings. The first leading H1 is the Notebook page
title within the existing Markdown field; opening it must not rewrite source.
Retain mobile space for plus/grip controls and non-blocking bottom-right toasts.
The final 125-check browser receipt uses explicit API doubles, not live provider or
Google consent acceptance. No DeepTutor Next.js transport/store was copied and
the original `frontend/`/default deployment was not replaced by this UI port.

Workspace UX follow-up (02/11): `fe/` now has four primary destinations:
Chat, Knowledge, Notebook and Learning Progress. Notebook edits on a full white
page via BlockNote 0.56.0, not a modal, and has no task-results tab. Its
editor includes plus/grip/slash controls adapted from DeepTutor, restricted
to the persisted Markdown schema. Keep the side-menu renderer stable across
selection updates; remounting it closes an open grip menu. Do not advertise
DeepTutor AI/media/reference features without implementing their contracts. Its old
products URL redirects to Chat Studio. Studio has two equal-height independently
scrolling halves for sixteen task launchers/results; `/transformations` redirects
there while preserving tab/run. Result viewers open as center tabs alongside Chat. Configuration uses a
portalled, styled Dialog and exports are available on completed result rows.
Below 1100px Studio is a Sheet; its controller remains mounted when a result
closes the drawer, preserving tabs and practice state. Notebook notes use a new DeepTutor-derived UI with
Apache-2.0 attribution in `fe/third-party/DeepTutor`; no Next.js/persistence is
copied. Memori management is under Settings, not mixed with study notes.
Statistics now share the compact Progress UI; do not restore the retired
Dashboard component or its card layout. Preserve source/model snapshots,
empty selection rejection, manual model strictness and existing business APIs.
The changelog in `docs/research/reference-repo-reviews/FE_WORKSPACE_CHANGELOG_2026_11_02.md`
separates this UI verification from live generation, folders and backend targets.

## Project Overview

Parallel workspace FE (02/11): `fe/` is an independently runnable React/Vite
application seeded from the current `frontend/` business views. It introduces a
learning shell, ready-source picker, inline reader/citation handoff and persistent
Chat view. The original frontend and default Compose deployment are unchanged.
Do not claim every phase of the workspace/Agent target is implemented. Shared
business changes need explicit parity/impact review across both trees; run
`npm run test:parity` in `fe`. Browser doubles are not live provider/worker or
Google-consent acceptance. Never copy real `.env` files into the new app.

Unified Chat (02/11): remove the two selectable source modes from serving UI,
request schemas, pipeline, finalizer and recovery context. Only hybrid remains;
obsolete request flags must fail validation, not silently change policy. Preserve
stored historical message metadata/citations and dated receipts. Cache policy
v12-unified-chat and ComplexityRouter v3 fence the change. Image opt-in, source
selection/ACL, Study outbox, Send/Edit locking and P0-P3 verification remain.
This removal does not implement web consent, Research Agent or neutral native
discovery. Research LLM-only baselines are not serving Chat modes.
Documentation follow-up: midterm V6 replaces old mode policy in manuscript and
four dedicated figures; V5 and its manifest remain historical. Acceptance plan
1.3 preserves 644 IDs but resets changed CHAT-08/MEM-16 assertions; old campaign
totals are historical, not acceptance for the new contract. Keep snapshots and
research baselines distinct from current serving documentation.

Source cleanup (26/10): five unreachable custom FE files and three unused
`app/utils` modules (files/text/rag_logger) were removed after checking imports,
lazy registries, scripts and tests. Keep shared UI primitives and intentional
legacy/task entrypoints; absolute-import counts alone do not prove dead code.
The isolated `20261026_source_cleanup_v1` full suite passes 1735 tests with two
explicit skips and stable source hashes; frontend 43 tests/lint/typecheck/build
pass. This does not add acceptance criteria or certify new live provider/media
results. The immutable deployed image was not rebuilt by source cleanup.

Study acceptance follow-up (26/10): comparison generation requires two distinct,
readable selected documents; duplicate IDs do not qualify. The evaluation runner
must provide a separate comparison source, not compare concepts inside one file.
Flashcards use complete original-source review v8 per front/back pair when lexical
checks fail; numeric and unsupported-claim gates remain mandatory. Normalize
Unicode and equivalent Markdown labels without rewriting content. Podcast turns
must come from explicit speakers, never arbitrarily alternating prose sections.
Storyboard v14 validates at most five shots per call (5000 output tokens, one
correction per batch), rejects duplicates across batches and publishes only after
complete global coverage. Bounded non-lite Gemini requests through 8192 output
tokens explicitly cap otherwise dynamic thinking. Preserve the earlier clipped
draft and 11/16 generation receipt; script success never certifies MP3/MP4 export.
V11 retains server-owned label_choices and requires label_ids instead of having
the planner rewrite source phrases. Legacy exact quote parsing remains strict.
Description/composition reject requests for labeled surfaces, equations/formulas
and annotated sheets before image generation. Correction feedback identifies the
shot, field and matched phrase. The single correction receives only rejected
drafts for requested IDs as untrusted data, not the validated prefix; do not
relax OCR, increase retries or rewrite source claims.
V14 also rejects verbal symbolic expressions in image descriptions/composition
(for example y equals zero), leaving unchanged math to the slide renderer.
The planner's positive examples use unmarked cards instead of data sheets;
this reduces conflicting directions but does not guarantee provider compliance.
The prompt example must itself use one valid layout/count pair. Layout errors
name the shot, layout, required label count and actual count; do not silently
downgrade a process/comparison into a focus layout to bypass validation.
Lesson translation retains the exact original numerical literals and multiplicity.
If a translated passage changes numbers, is too short or uses the wrong language,
retry that passage once with unique literal-number markers. This is one shared
correction budget per passage, not another retry per failing condition.
Every marker must appear exactly once and restored output
must pass the same numeric/language/length and original-source review gates.
Record actual repair provider/model and nonnumeric failure reasons in
passage-contract:v1; this is not independent semantic verification.
Fallback narration excludes numeric plot OCR, raw tables and short diagram labels
using the documented narrative-prose:v2 heuristic. Preserve the complete original
evidence for source verification and record exclusions; never delete source facts
or pad short evidence into invented speech. Fallback packs seven passages from
complete source sentences, at least 80 words each, within the existing 22000-char
source bound; never slice every 80 words across a formula or sentence. Record
incomplete_sentence_tail exclusions and complete-sentences:v1 metadata.
Sentence detection is a punctuation heuristic, not semantic verification.
Shot segmentation sentence-boundaries:v1 prefers sentence/then clause boundaries
when enough exist, otherwise preserves balanced splitting for unpunctuated legacy
text. Preserve exact words/count and include its version in storyboard revision.
Explicit outline topic ranges in the
saved prompt are deterministic quality constraints, not optional score warnings.
Offline cl100k/o200k tokenizer assets match upstream SHA-256; never allow implicit
HTTP downloads in token estimates or LightRAG construction. Missing/corrupt
assets fail explicitly. The tokenization algorithm and quality gates are unchanged.
Review v8 groups a complete study day as a unit without dropping factual lines or
numbers or increasing the character budget. Study prompt v13 renders comparison
tables from validated JSON with database-owned source columns; incomplete cells,
duplicate criteria and missing synthesis reject. Internal verifier/storyboard
requests use the Study text envelope before routing, so quoted words such as
render/draw cannot select an image model. Keep the actual failed image-model
storyboard receipt; do not relabel its failure as quota or a successful export.
Native image correction: when Auto image output fails the raw-art OCR gate and
the caller owns a Cloudflare key, one bounded correction edits that actual image
through the reference-image model. Preserve the failed image hash/provider/OCR
verdict in quality_repair, enforce the same OCR gate on the edit and publish no
invalid image. Image policy lesson-image-text:v3 also requires lesson-reference-fidelity:v1
on native edits: normalized mean RGB error <=0.08 and layout hash distance <=0.12.
These conservative appearance proxies reject major repainting, not certify
scientific semantics. Reuse, readiness counts and export share the current-policy
predicate; preserve old assets but never count their stale attestations as ready.
MP4 cache policy lesson-mp4:v3 invalidates previously exported v2 files for new
download readiness; do not erase historical objects or receipts.
Explicit model choices never silently switch providers. A passing
diagnostic image is not evidence that a complete lesson or MP4 export succeeded.

Acceptance continuation (25/10): `run_remaining_verification.py` uses a disposable
test container and the isolated acceptance DB/Redis14; do not overlap suites on
that DB or install pytest in serving services. Criterion review must distinguish
full assertions from partial/live gaps. The latest user request explicitly
authorizes fixing the observed defects and retesting a large criterion batch.
Preserve the original failing receipts and record new post-fix receipts; never
erase historical failures or edit environment files as part of cleanup. Do not convert harness
mistakes, synthetic run fixtures or test totals into product/research claims.
Study lifecycle acceptance found an S1: manual artifact client meta could forge
export_assets keys and cross the object read/delete owner boundary. The fix rejects
server-managed metadata on create and checks canonical owner/artifact namespaces
again at object read/delete boundaries, including legacy persisted metadata.
Direct artifact-row ACL passing does not certify object authorization. Preserve
the two-disposable-account marker evidence; do not probe real-user keys. The
post-fix Study probe passes 98 checks, including legacy metadata read/delete
isolation. The 235-criterion batch has 3 full PASS and 232 PARTIAL; the overall
ledger at that snapshot had 100 PASS, 2 FAIL, 7 BLOCKED and 535 not fully accepted. Never describe
the backend's 1,653 passing tests as 1,653 acceptance criteria. Password probes
use service-issued undelivered OTPs, never personal inbox access. UI manual
fixtures and scorer unit passes are not new AI generations or research outcomes.

Notebook save (27/10): lock and refresh the owned artifact/quiz/deck row before
checking notebook_saved; commit the note and marker together. Progress writes
also lock/refresh before metadata merges. Independent-session regressions first
reproduced all three output races; the fixed Study suite passes 357 tests, and a
disposable live probe passes 12 checks, including four concurrent saves creating
one note. Queuing enrichment after commit is not a completed-enrichment guarantee.
Current ledger is 210 PASS, 3 FAIL, 7 BLOCKED and 424 NOT_RUN; the
new video run and full backend regression have separate receipts. Do not promise
200 new ticks or full product acceptance by counting test functions instead.

Settings follow-up (31/10): profile reloads fence the starting user/token and
latest request sequence before any auth persistence; obsolete errors also cannot
restore a logged-out/replaced session. Settings clears private drafts and its
profile panels on user changes. checkHealth bounds fetch/body to eight seconds;
its UI reports API liveness only. Browser network/race doubles must include CORS
headers and import the actual Vite module instance, not a duplicate canonical URL.
Keep harness failures separate from product defects; no email/provider generation
or whole-app cross-user cache acceptance is inferred from Settings-only checks.
Settings/route/disabled-video receipts close exactly six criteria, not 115 new
tests-as-criteria. The finalizer rejects failed/missing checks, stale source hashes,
incomplete route inventories, failed disposable-admin cleanup and upload orphans.
Keep per-file validation errors without a duplicate generic skipped-file toast;
empty-file notices use the existing locale string. Do not infer all upload formats
or all page states are accepted from the disabled-video boundary.

Midterm findings follow-up (31/10): the acceptance plan maps all 49 E/P/R/D/A
areas to W00-W10 and existing criterion IDs. Work-package checkboxes are not
extra accepted criteria. Source-reviewed current docs must not claim neutral
native discovery: Evidence Agent's semantic/lexical/temporal aliases force
vector/FTS; explicit visual/table/multimodal intent selects native channels.
Keep W03/A02 TARGET until a tested runtime implementation changes this.
Frontend sourceUrls uses HTTP(S) plus exact/subdomain YouTube hostname boundaries,
not suffix lookalikes. Backend admission/redirect checks remain authoritative.
Browser URL controls may intercept an explicit 503 to inspect outgoing intent;
never label them transcript generation or upstream/SSRF proof. Canonical Chat
rerank uses bounded candidates/requested_top_k and tool/native bypass, while its
corrective step revises the same evidence. Agent bootstrap has seven v2 retrieval
tools and three v1 learner tools. Narrow diagram contract tests do not certify
all ten canonical flows or current report exports.

Fixture/upload/citation follow-up (31/10): ten scoped criteria bring the ledger
from 115 to 125, including six setup criteria, not ten complete learner journeys.
Fresh roles and isolated browser contexts must be distinguished from browser
form login. Temporarily seeded fixture admins are restored; retained disposable
sessions are explicit and revoked after browser checks. Workspace setup uses at
most ten readbacks within one second after one POST, retaining visibility flags;
it does not certify commit-before-response or recovery after commit failure.
Archive controls contain safe markers, never malware; no rejected upload may
leave documents, versions, jobs or objects. Fixture-only gold is not benchmark
or expert gold. Explicit legacy filenames must match their full NFC/casefold
title including extension; ambiguous extensionless labels must not guess a file.
Citation parser tests and saved-output browser regression do not certify entailment.

Decision/routing contract follow-up (31/10): 20 additional explicit criteria
bring the ledger from 125 to 145 (254 remaining criteria have partial coverage).
The isolated Agent/Tool/Chat suite passes 437 tests, including 56 new learner,
time-zone, risk, source-data and metric-counterexample boundary cases. Six
metadata tools use real owned PostgreSQL fixtures; 27 checks include five HTTP
routes as owner/outsider/anonymous. DB-seeded metadata is not ingestion evidence.
Contract publication requires exact passing selectors and current source hashes;
13 negative-control tests reject missing/stale/failed evidence. No new cloud
generation, browser journey or independent semantic/educational claim follows.
The ledger resolves moved email-confirmation evidence only through the hashed
documentation manifest and supplies the missing OAUTH-05 evidence-kind label
from its existing unit/integration selectors; original receipts stay unchanged.
No application runtime/API/schema/Agent policy changed in this contract batch.

Personal-scope continuation (01/11): 25 additional criteria bring the ledger
from 145 to 170; ten are readiness/inventory, not ten completed product journeys.
Real disposable-principal API/DB checks pass 55/55, Memory browser checks 11/11,
and isolated Agent/ACL/Memory contracts 320/320. Pending recall checks inspect
returned facts, not the echoed query; study notes intentionally use source_type
study_note. Browser pin checks wait for the actual request and enabled controls.
Keep earlier harness failures; manual Memory writes may enqueue enrichment, so
do not claim measured zero downstream provider cost. Canonical PostgreSQL graph
deletion is not Neo4j extraction quality. Revoke disposable sessions after use.
An acceptance-only DB dump was restored into a new isolated DB and compared by
schema version/selected counts; no serving DB/volume was reset. Keep the dump
private, outside shared/submission bundles. This does not certify serving-stack
disaster recovery, production load, human review or research effectiveness.
The finalizer checks receipts, exact assertions, hashes and negative controls;
SETUP-03 was already accepted and must not count again. No application runtime,
environment/ignore/requirements files, backend restart or historical job changed.

Context/transcript source correction (01/11): optional chunk allocation cannot
spend query/prompt reservation or the budget already used by Memory. This helper
still estimates tokens by character count; it is not a complete Chat prompt
window guarantee. Do not close RAG-13 without verifying every final context layer
and actual application of empty allocations. Transcript timestamp components
must be valid and nondecreasing; reject invalid input before publication rather
than sorting/rewording source or inventing segment times. Equal starts remain
allowed; the final end can be unknown. Preserve the pre-fix 10 failing boundary
tests and golden input receipts. A full isolated regression and exact file-level
impact gate are required to retain older scoped evidence after these source
changes. No old live flow is retrospectively a new run, and source edits do not
prove the immutable serving images were rebuilt/deployed.

Model/preprocessing follow-up (01/11): the to200 target closes only 29 criteria,
bringing the ledger to 199, not 200. Closeout rejected v1's OAUTH-08 promotion;
v2 retains its real-consent blocker with partial labelled browser controls.
Never override a live FAIL/BLOCKED with contract tests. The full isolated suite
has 1,882 passes and two explicit skips; test counts are not acceptance counts.
RESEARCH-01/02 close definitions/wording only, not effectiveness or novelty.
Retain all failed receipts and the prospective-manifest distinction: functional
scope additions are not research preregistration. The Study partial-batch probe
retains a real Job only in the acceptance DB, with broker/model doubles; it is
not a completed generation. No deployment, benchmark or human review is inferred.

Study request correction (01/11, to255 continuation): a durable key also binds
the requested work. Seven real isolated-DB negative controls first reproduced
silent reuse after changing model/count/source/instruction/type/language. Keep
the pre-fix receipt. Compare the pre-snapshot request fingerprint, excluding
only parent_trace_id correlation; differing work fails with ValueError/HTTP422,
not overwrite/re-enqueue. An all-ready retry keeps its original source snapshot
and revalidates source readiness. Legacy rows require stored-config equality.
Exact source-impact extension plus full regression is required before retaining
older acceptance; do not silently waive stale hashes. Browser OTP fixtures are
explicitly undelivered. Bind their helper to the running API container's actual
environment, not potentially changed Compose env_file values; never print that
environment, credential or proof. No shared environment edit/restart is implied.

Acceptance continuation (26/10): equal-text explicit graph sources use the SDK's
journaled custom-chunk API, its configured chunker and document-scoped chunk IDs.
Persist and validate canonical provenance before publication; do not alter the
source text to evade content deduplication. Live duplicate-PPTX/delete isolation
and ten fresh uploads all reach Enriched. ToolRegistry validates input and
successful data schemas, scopes cache keys to run/user/workspace/mode/documents,
serializes identical local calls, caches successes only and hides raw exception
payloads. Evidence-only tools may omit data when the object schema requires no
fields. Local locks never replace durable step leases or adapter authorization.
The compatible CPU image updates FastAPI/Starlette/Docling without editing the
frozen requirements layer. Python scan still reports 72 advisory records across
five packages; do not call the image audit clean. Real independent human/expert
reviews, long-running load/fault evidence and the official paper comparison
remain separate acceptance requirements, not repairable by ticking unchecked boxes.
The full post-registry backend snapshot has 1,683 passing tests and two explicit
skips. A subsequent learner-confidence fix passes 283 focused Agent tests:
ranker v11 requires both overall profile and relevant concept confidence >= 0.4,
plus two sourced observations, before personalization. Otherwise diagnose; do
not inflate confidence or weaken Critic. Keep the earlier live refusal receipt.
The 32 reused AI-authored constraints are development replay, not expert utility
or learning gain. Public quiz attempts contained client-calculated score
summaries at that snapshot; those historical rows are not retroactively graded.
The follow-up API now requires ordered answers and grades the refreshed stored
key, persisting answers and server-quiz-grading:v1. Missing answers, invalid
indices and changed answers under a reused key fail 422. Both frontend callers
send answers and use the server result; self-study answer visibility still means
this is not proctoring. Deploy the matching frontend and backend together.
The grading release passes 344 focused backend tests, 15 real HTTP/DB checks,
20 generated-output browser checks, seven read-only observation reconciliations
and eight Analytics practice-panel checks. Invalid summaries cannot create new
public observations. Preserve the old learner/profile snapshot; subsequent
synthetic attempts legitimately change it and must not be rewritten to match it.
The patch image removes obsolete code directories before COPY so retired Python
modules cannot survive from its base layer. Audit immutable image hashes against
the tested source; matching a bind mount alone does not certify image contents.
Post-v11 live learner-only Chat passes nine protocol/persistence assertions;
its real saved decision reloads in four browser viewport/locale/theme combinations
(20 assertions). Mobile AI bubbles use full available width, user bubbles retain
85%; desktop remains unchanged. Keep the pre-fix narrow-width receipt and the
scope separate from cross-user profile-cache isolation or full trace acceptance.

Chat responsive layout: below the existing 768px mobile breakpoint or when the
available Chat container is narrower than 840px, conversation
and auxiliary panels use the shared Sheet primitive instead of consuming the
answer pane's width. Keep desktop panel preferences separate from mobile drawer
visibility. Check the answer/composer geometry and real panel/citation interaction,
not only document scrollWidth; overflow-hidden can hide a completely clipped pane.
TheDocAI (formerly doc-chat-ai/RAG-Anything) is a full-stack AI knowledge assistant system leveraging RAG (Retrieval-Augmented Generation), language-aware **Tesseract Best** OCR with **PaddleOCR PP-OCRv5 mobile** fallback for images/sub-OCR and the default scanned-PDF page path, optional **PPStructureV3** via `SCANNED_PDF_OCR_MODE=structure`, and **Docling** for digital documents (Surya legacy retained; PDF routing via `server/app/core/engines/pdf_routing.py`). Structure-aware chunking uses LlamaIndex SentenceSplitter, configurable local text embeddings, GIN-backed PostgreSQL full-text lexical retrieval, native CLIP image/table asset indexes merged through weighted RRF, and a specialized Memory Graph (Memori) with optional strict Neo4j enforcement. The current Evidence Agent defaults neutral queries to semantic vector/FTS; visual/table/multimodal routes require matching intent. Capability-aware neutral native discovery is W03/A02 TARGET, not the current default. Native audio/waveform and continuous-video embeddings are not implemented; new video uploads are disabled and legacy media retrieval uses timestamped ASR text and sampled video keyframes.

The runtime is centered on the conversation-aware `ChatPipeline` and includes the bounded P0-P3 four-Agent path with typed plans, persistent evidence/trace, Critic verification, atomic finalization and non-edit recovery. Product state is documented in `docs/AGENTIC_RUNTIME_AUDIT.md` and `docs/uml/07_agent_full_flow.puml`; scientific claims still require the locked experiments defined in `docs/RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md`.

## Target Audience for this Document
**AI Coding Agents**: When performing tasks in this repository, you MUST follow these directory structures, dependency rules, and architectural guidelines to maintain consistency.

---

## 🏗️ Directory Structure & Module Organization

```text
TheDocAI/
├── AGENTS.md                 # 🤖 AI Guidelines & Rules (This file)
├── docker-compose.yml        # 🐳 Main deployment config (Bind mounts enabled)
├── docs/                     # 📚 System Architecture & Documentation
│   ├── README.md             # Short canonical documentation entry point
│   ├── IMPLEMENTATION_PLAN.md # Active build-first multi-Agent/fe roadmap; target, not acceptance
│   ├── DOCUMENTATION_STATUS.md # Source-reviewed contracts, audit scope and remaining gaps
│   ├── DOCUMENTATION_CATALOG.md # Generated complete file index, including binaries
│   ├── documentation_manifest.json # Relocation map and original/relocated SHA-256
│   ├── ERD_DIAGRAM.md        # Database schema diagrams
│   ├── MANUAL_CHAT_TEST_PLAN.md # Current manual chat regression plan
│   ├── AGENTIC_RUNTIME_AUDIT.md # Current P0-P3 implementation and remaining gates
│   ├── FOUR_AGENT_PRODUCT_ARCHITECTURE_REPORT.md # Agent product architecture
│   ├── RESEARCH_PROBLEM_AND_EXPERIMENT_PROTOCOL.md # Thesis problem, datasets, baselines, metrics and experiment protocol
│   ├── SYSTEM_ARCHITECTURE_DIAGRAM.md
│   ├── reports/              # Dated evidence; do not rewrite old results as current successes
│   │   ├── acceptance/       # Verification plan, rounds, campaign and Study follow-up
│   │   ├── weekly/           # Week 4-9 snapshots
│   │   ├── history/          # Earlier audits/fixes and preserved old documentation indexes
│   │   ├── submission/       # Frozen DOCX/ZIP/workbook/figures and handoff reports
│   │   ├── midterm/          # Two-member midterm DOCX/PDF, manuscript, figure_sources/assets, template analysis and checks
│   │   └── archive/          # Historical faculty template
│   ├── research/             # Active protocols/review guides
│   │   └── reference/        # Theory/toolkit/CV references, not runtime contracts
│   ├── specifications/       # Source/OpenAPI-checked API Word tables and detailed use cases
│   │   └── diagrams/         # Vietnamese use-case PUML/SVG/PNG/PDF by business domain
│   └── uml/                  # Ten canonical detailed runtime flows
│       ├── report_sources/   # 28 Vietnamese diagrams + source coverage; not a second runtime contract
│       ├── report/           # Generated SVG/PDF/300-dpi PNG/Word and ORM-derived ERD plates
│       └── targets/          # Proposed telemetry ERD only; never current ORM/runtime claims
├── scripts/                  # Repository maintenance scripts
│   ├── generate_codebase_inventory.py
│   ├── maintain_documentation.py # Local links, literal contract drift and no-loss relocation checks
│   ├── test_documentation_maintenance.py # Isolated maintenance regression (no product/AI calls)
│   ├── render_report_diagrams.py # Offline vector/report export and schema-derived ERD
│   ├── test_report_diagrams.py # Schema, FK/cardinality, tiling and text-preservation checks
│   ├── render_target_erd.py  # Applies design delta to an offline schema copy, separate target renders
│   ├── test_target_erd.py    # Proposed FK/type/unique/tenant constraints and no base mutation
│   ├── generate_api_usecase_docs.py # API/UC Word, route coverage, schema appendix and diagrams
│   ├── test_api_usecase_docs.py # Offline route/auth/coverage/DOCX/render regression, not E2E
│   ├── build_midterm_report.py # Source/evidence-grounded midterm DOCX, template layout and isolated Word PDF export
│   ├── test_midterm_report.py # Report identity/layout/coverage/evidence/Word/PDF artifact checks
│   └── generate_paper_review_workbook.py # Regenerates the thesis paper-review workbook
├── fe/                       # Current UI; static default on 5173, Vite dev on 5174
│   ├── src/components/workspace/ # Shell, source explorer, scope and inline reader
│   ├── src/lib/              # Preserved API plus session fencing and source-selection helpers
│   ├── src/routes/           # Original business views, adapted Chat
│   ├── scripts/              # Structural feature parity and isolated browser fixtures
│   ├── Dockerfile.production # Static bundle + Nginx, default Compose on 5173
│   ├── .env                  # Owner-requested move from frontend/.env; public FE config
│   ├── .env.example          # Byte-preserved configuration example
│   ├── LEGACY_FRONTEND_RETIREMENT.md # Moved legacy README; no frontend/ directory remains
│   └── README.md             # Run/verification/limitations and upstream-reference policy
└── server/                   # 🧠 Backend (FastAPI + Python)
    ├── Dockerfile            # Multi-layer build configuration
    ├── requirements.txt      # 📦 FROZEN – DO NOT EDIT (see §2 below)
    ├── requirements-extra.txt# 🪶 ALL new packages go HERE (see §2 below)
    ├── alembic/              # Database migration scripts
    ├── config/               # YAML configurations (Guardrails, Orchestration)
    ├── scripts/              # Admin scripts (DB reset, memory debug)
    ├── tests/                # Unit, integration and product contract tests
    ├── evaluation/           # Locked B0-B3/P0-P3 runner, model_comparison CLI and metrics; P2 scientific evaluation remains separate
    └── app/                  # Application Code
        ├── main.py           # Application entrypoint
        ├── api/              # 🔌 API Route Controllers
        │   ├── deps.py       # FastAPI Dependencies (auth, db get)
        │   └── v1/           # Endpoints (chat, memori, documents, auth)
        ├── core/             # Application configs and core processors
        │   ├── config.py             # Env Settings
        │   ├── security.py           # JWT & Auth
        │   ├── engines/              # OCR/document parsing engines
        │   │   ├── surya_engine.py   # (Legacy – retained, not active by default)
        │   │   ├── paddleocr_engine.py # ✅ Active – PaddleOCR PP-OCRv5 + PPStructureV3
        │   │   └── docling (inline)  # Used via DocumentConverter in ocr.py
        │   └── processors/           # Data normalizers (e.g., Vietnamese text)
        ├── db/               # PostgreSQL & SQLAlchemy Models
        │   ├── session.py            # DB Session/Connection
        │   ├── models.py             # ORM Definitions
        │   └── repos/                # Repository Pattern wrappers
        ├── middleware/       # FastAPI Middleware (Rate Limit, Error Handling, Logging)
        ├── models/           # Logic Enums & Legacy schemas
        ├── schemas/          # Pydantic Request/Response DTOs (auth, chat, etc.)
        ├── queue/            # ⚡ Celery Background Task Definitions
        │   ├── celery_app.py
        │   └── tasks/        # Queue-isolated workers (ocr, index, enrichment, study)
        ├── storage/          # 🗄️ MinIO/S3 integrations
        ├── utils/            # Helper functions
        └── services/         # 🏢 Core Business Logic Domains
            ├── agentic/              # P0-P3 contracts, typed DAG validation, budgets, persistence, finalization and recovery
            ├── agents/               # Coordinator, Multimodal Evidence, Learning Decision and Critic agents
            ├── analytics/            # System metrics and dashboard data
            ├── auth/                 # API Key, JWT, admin workspace and avatar management logic
            ├── conversation/         # Chat admission/capabilities, Intent detectors, Semantic Routers
            │   └── turn_runtime.py   # Shared scoped execution for Chat/research/actors/Notebook, not shared private state
            ├── core/                 # Retrieval, Embeddings, Context Budget
            │   └── rag/              # RAG wrappers, factory, service and persisted Graph status validation
            ├── documents/            # File processing, shared media ASR policy and structure-aware chunking
            ├── generation/           # Prompt builders, response formatters, image generation and native Cloudflare FLUX JSON/multipart adapter
            ├── infrastructure/       # Telemetry, Cache
            │   └── ai_providers/     # CloudCode, Cloudflare, OpenRouter Free, Gemini/Groq wrappers; shared credential/model/balance probes
            ├── memori/               # Graph memory, entity extraction and approval-gated conversation facts
            ├── notifications/        # Idempotent in-app job, approval and review notifications
            ├── learner/              # Learner profile aggregation, decision policy and deterministic action ranking
            ├── quality/              # NeMo Guardrails, Verification
            ├── rag_patterns/         # Advanced Orchestration
             │   ├── contracts.py       # Typed execution plan, evidence bundle, pattern result
             │   ├── orchestration/     # Smart routing + evidence-first pattern execution
             │   │   └── evidence_first.py
            │   ├── pipeline/
            │   └── patterns/         # Specialized RAG (accuracy, optimization)
            ├── search/               # Hybrid search
            ├── study/                # Durable study runs, hybrid retrieval, quality/evidence, export, visuals and source-extractive explainer slides
            └── tools/                # Agentic function calling integrations
```

> **📌 For an EXHAUSTIVE, file-by-file list including all exported functions, classes, and methods, refer to [`docs/CODEBASE_INVENTORY.md`](./docs/CODEBASE_INVENTORY.md).**

---

## 🛠️ Development & Workflow Guidelines

### 0. Context Gathering (MANDATORY)
Before writing any code or modifying existing features, you MUST:
1. Review the Directory Structure in this file (`AGENTS.md`) to locate the relevant domain (e.g., `services/conversation/`).
2. Search through `docs/CODEBASE_INVENTORY.md` to identify all exported functions and classes related to the task.
3. Use your tools to read the actual contents of every relevant file identified in step 2 to fully understand the existing architecture, dependencies, and execution flow. 
**Never modify a file without comprehensively understanding its surrounding context.**

### 1. Zero-Rebuild Code Changes (Bind Mounts)
Both Frontend and Backend use Docker **bind mounts** for development. DO NOT rebuild the entire container just for code changes.
- **Frontend Changes**: Vite dev server is running. Just save the file, and changes reflect instantly via Hot Module Replacement (HMR).
- **Backend/Celery Changes**: Save the file, then restart the specific container:
  ```bash
  docker-compose restart backend
  docker-compose restart celery-worker-ocr
  # (or index/enrichment/study/memori workers depending on what was edited)
  ```

### 2. Dependency Management (⚠️ CRITICAL — READ CAREFULLY)
To avoid massive 15-minute rebuild times caused by heavy ML libraries, the Python backend uses a **two-layer dependency system**.

**🔒 `server/requirements.txt` — FROZEN. DO NOT EDIT.**
> This file is the Docker-cached heavy layer (Docling, Surya, SQLAlchemy, FastAPI, sentence-transformers, etc.). Modifying it triggers a full Docker rebuild (~15 min). It must NEVER be touched for routine work.

**✅ `server/requirements-extra.txt` — ALL new packages go here. NO EXCEPTIONS.**
> Whether the package is large or small, if it is **new**, it goes into `requirements-extra.txt`. This includes PaddleOCR, LlamaIndex, and any future additions. After adding, run:
> ```bash
> docker-compose up -d --build
> ```
> Docker will reuse the cached heavy layer and only install the new packages (~30 seconds).

**Summary rule**: _If the package is not already in `requirements.txt`, it goes into `requirements-extra.txt`. Period._

### 3. File Addition and Modification Rules
- **Additions**: When adding a new feature, mirror the existing structure. If adding an API, add the route in `app/api/`, logic in `app/services/`, and schemas in `app/models/`.
- **Modifications**: Keep changes localized. Do not alter the core execution flow unless explicitly asked.
- **Naming**: Use `snake_case` for Python files/variables/functions and `PascalCase` for Python classes. Use `PascalCase` for React components (`.tsx`) and `camelCase` for TypeScript utilities (`.ts`).
- **Imports**: Ensure absolute imports map correctly (Backend uses `app.module`, Frontend uses `@/module`).

### 4. Code & Documentation Sync (⛔ ABSOLUTE RULE — ZERO TOLERANCE)
Whenever you create a new file, add a new class, or create/delete a significant function, you **MUST IMMEDIATELY** update **BOTH** of the following documents before finishing the task:

1. **`docs/CODEBASE_INVENTORY.md`** — Add/remove the file path, class names, and exported functions so the inventory is always 100% accurate.
2. **`AGENTS.md`** (this file) — If a new module folder or engine is created, update the directory structure tree above.

_Failure to update **BOTH** files after modifying the codebase is considered a **severe violation** of instructions. No exceptions._

#### Documentation Reality Gate (MANDATORY AFTER CODE CHANGES AND COMMITS)

Documentation must describe the code and architecture that actually exist. A plan, target diagram, or research proposal must never be presented as implemented runtime behavior.

1. **Before editing code**, identify every affected current-state document, including `docs/CODEBASE_INVENTORY.md`, API references, ERD, UML/workflow diagrams, mode matrices, test plans, deployment docs, and research protocols.
2. **After finishing a code change and before committing**, audit and update every impacted document in the same change. If no document is affected, record that conclusion in the task/commit summary instead of silently skipping the audit.
3. **Current-state documents** must match executable code, migrations, API contracts, UI behavior, and verified tests. **Target-state documents** must be clearly labeled `Target`, `Proposed`, or `Not implemented` wherever the described behavior is not yet present.
4. Any commit that changes behavior, architecture, public API/SSE contracts, database schema, supported file types, mode policy, Agent/Tool boundaries, or user workflow must include the corresponding documentation updates in that commit.
5. **After every commit**, inspect the committed diff (`git show --stat` and the relevant `git show` content) and verify that documentation still matches the code. If it does not, create the corrective documentation change immediately before continuing feature work.
6. Research reports and experiment documents must distinguish planned, running, and completed work. Do not mark a model, baseline, dataset, metric, or result as verified without a reproducible run and saved evidence.
7. A code task is not complete until tests/builds appropriate to its scope have run and the documentation audit has passed.

## 📊 Infrastructure
- **URL admission (25/10)**: `upload_from_url` validates a public HTTP(S) target with a bounded DNS preflight before object/DB/job creation, uses exact YouTube hostname boundaries, and leaves extraction to the worker. The worker must still revalidate the target and every redirect; an API preflight is not a DNS-rebinding or redirect defense by itself.
- **RAG cleanup deadlines (25/10)**: Each LightRAG priority-function shutdown and storage finalization is awaited with a 5-second cooperative asyncio deadline. A worker-stop failure is logged before other cleanup is attempted; storage failure propagates to the lifecycle caller. Caller cancellation is not swallowed. These per-phase deadlines do not certify a hard process-kill bound for third-party code that suppresses cancellation, nor that a timed-out persistent store finished flushing.
- **Legacy RAG stream registry (25/10)**: `RAGService.query_stream` defaults to the registered `hybrid` key from `initialize_patterns`, not the service display name `hybrid_rag`. Do not send a supported default stream into full orchestration merely because the display name is absent from the registry. This legacy service route is distinct from Standard Chat's evidence-first pipeline.
- **Offline sentence splitting (25/10)**: Semantic Highlight's `SentenceSplitter` probes the installed NLTK tokenizer using local resources only. Missing resources use the existing sentence-splitting fallback; never run `nltk.download` in request/component initialization. The fallback recognizes Unicode uppercase sentence starts and preserves abbreviations, decimals and source offsets. Provision optional NLP resources outside requests; fallback is not a claim of identical segmentation accuracy.
- **Grounded dialogue follow-up (25/10)**: Chat cache policy v11 resolves natural follow-up connectors and topic references before retrieval/reranking. Bounded history is explicitly unverified reference data, never current evidence. RAG-only permits source-derived explanation/practice/plans; technical content needs current citations, while proposed schedule/order is labelled adjustable, not source fact or inferred mastery. Do not fix false refusals by broadly lowering citation thresholds or silently enabling outside knowledge. `campaign_rag_dialogue_probe` compares retrieval on the reported question without generation; `campaign_three_modes_probe` is a separate bounded real-provider functional dialogue, not a research benchmark.
- **Personal-scope campaign (25/10)**: Recall without an entity defaults to the authenticated user, not a workspace/conversation-owner fallback; conversation IDs must match the workspace. Practice score totals must match the stored quiz and cannot exceed it. Quiz/deck mutations refresh the locked ORM row to preserve concurrent updates. Notebook editing uses the shared modal/focus primitives and bounded text scrolling; saved content is distinct from queued index enrichment. Owned personal/browser probes retain failures separately and do not count fixture observations as real learner research.
- **Main DB**: PostgreSQL + pgvector (port 5432).
- **Cache**: bounded, non-durable Redis cache (`redis`, container port 6379).
- **Queue Broker/Results**: durable Redis (`redis-broker`) on separate logical databases.
- **Blob Storage**: MinIO (port 9000).
- **Background Workers**: dedicated Celery workers for `ocr,convert`, `index,default`, `enrichment`, `study`, and `memori` queues.
- **Conversation memory extraction**: `has_memory_signal()` gates costly extraction; `memori` tasks use a trigger-message marker and a PostgreSQL advisory lock to avoid duplicate LLM work.
- **Lesson media**: `StudyVisualService.prepare_lesson_visuals()` caches storyboard v14 by script/art revision. Each request handles at most five shots with 5000 output tokens and one correction. Description/composition reject instructions to draw written surfaces, including verbal symbolic expressions, before image generation; validation feedback names the shot/field/matched phrase. Correction receives rejected drafts only for requested missing/invalid shots as untrusted data; retained validated entries remain in RAM and the merged batch must pass complete coverage/deduplication before publication. Headline/takeaway and label_ids select server-owned source spans. Legacy label quotes still restore original case/operators and reject unsupported paraphrases. Layout is process/comparison/focus with strict label cardinality; use a valid focus/one-label prompt example and report layout/count failures without changing the selected layout. `study_lesson_slide.py` composes Unicode typography and a flat AI illustration into one 1280x720 PNG shared by preview/export. OCR v3 checks only raw AI art, not legitimate composed text; native edits also require the reference-fidelity attestation. Source matches do not prove semantic correctness. Preserve raw/composed hashes, scoped native-edit repair history and no-store on mutable visuals. Timing/sync checks, concurrency locks and legacy compatibility remain; an isolated planner/image probe is not a full video or scientific accuracy verdict.
- **Research audits**: `evaluation.public_dataset_pilot` snapshots development selection before inference and supports an explicit scoped Critic model. `evaluation.research_audit` computes exploratory paired intervals and exports unlabelled human-review forms separately from gold/prediction keys. `evaluation.multimodalqa_scoring` calls the local upstream list scorer; it requires explicit answer lists and exact case coverage. None of these commands certifies held-out end-to-end superiority, paper reproduction or independent human labels. Evaluation-only scorer dependencies belong in `requirements-evaluation.txt`, not the product image layers.
- **Study acceptance prompts**: `evaluation/export_study_prompts.mjs` parses the static Vietnamese task defaults with the TypeScript AST. `study_all_types_e2e --instructions-file` uses that snapshot per task, records its checksum and rejects changed resume configurations. Generic instructions and UI-default retries remain separate evidence.
- **Citation alignment**: A checklist heading may exclude only its actual consecutive list length from numerical source checking. Citation-bearing headings follow the same rule; other quantities, incorrect counts and duplicate ordinals remain checked. The alignment score is a proxy, not an entailment certificate.
- **Citation alignment v2 (25/10)**: Parse Markdown table structure before excluding a verified 1..N ordinal column (Buoi/Session/Step/STT). Only an explicitly proposed/suggested adjacent heading may exclude the matching session count; source requirements, other data columns, quantities and malformed sequences remain checked. Resolve source identity by explicit `display_index`, never the array position when an index is present. Missing/ambiguous IDs cannot borrow another source's numeric support. Quality metadata records `citation-alignment:v2`; replaying stored answers is not a new provider run or an independent semantic assessment.
- **Study prompt contract**: `study-artifact-v13` retains FAQ/excerpt-coverage guidance and adds validated comparison JSON rendered with database-owned source columns and mandatory synthesis. Generation guidance is not a substitute for unchanged factual and structural quality gates.
- **Lesson timing**: `_lesson_timing_target` prefers authored totals but can choose a measured-speech target in 241-359 seconds when forcing the estimate would exceed 20% pacing. Missing/extreme narration is still rejected; no silence padding, and final A/V/container validation remains mandatory. Export success must be checked separately from script/image completion.
- **Study source review**: `original-source-review:v8` retains the integer-reference adapter, complete outline topics and per-pair flashcards, and groups study plans by complete day without dropping factual lines/numbers or increasing character budgets. Strings/bools/null are not coerced into references and verdicts are never changed. Server-owned quotes, complete coverage and legacy supplied-quote validation remain mandatory; malformed/unavailable verification stays fail-closed.
- **Evaluation budgets**: `_agentic_budget()` uses the same settings-backed limits as Chat, not bare `RunBudget()` defaults. Record the complete agentic budget in hashed run config/provenance; a changed budget requires a new output directory/run. This parity check does not make cross-method compute budgets equal or certify scientific fairness.
- **Short cited answers**: Critic v6 preserves nonempty cited labels, column names and numeric answers even below three words. Each still requires individual supported verification and valid evidence; a summary-only verdict cannot authorize publication.
- **Review attribution and coverage**: `research_audit --reviewer-kind ai --review-labels` writes separate AI-labelled forms/manifests without reading gold keys during label application; it never completes the human-review gate. Critic v8 retains v7 document-wide factual absence checks but recognises a refusal to assert that absence as a limitation, not the asserted negative itself. Scoped gaps remain limitations. Draft/Critic prompts v8 and Chat cache policy v7 record the coverage policy; historical pilot scores must keep their original versions.
- **Submission citation release (23/10)**: Critic v9 recognises Vietnamese excerpt-scoped gaps without exempting negative scientific claims. Workflows P0/P1 v5, P2 v4 and P3 v12 require every factual inline citation to belong to that claim's verified evidence; repair removes extra citations rather than accepting any overlap. Partial tables redact insufficient/unverifiable factual rows and omit contradicted rows. Draft context labels use Evidence numbers, not a second Source numbering scheme; Chat cache policy v8 invalidates old answers. These structural checks do not prove a provider's entailment verdict is correct.
- **Locked Critic test subset**: `evaluation.ragtruth_locked_check` selects one response per official test QA source without consulting hallucination labels, validates dataset checksums and writes the selection before inference. It reports provider/model failures, full-source limits and separate constant controls; this is response-level module evaluation, not five paper reproductions or a complete multimodal benchmark. Do not tune on its test outputs.
- **Final structural release (23/10)**: P0/P1 v6, P2 v5, P3 v13 and cache policy v9 reject incomplete Markdown table rows, including when a provider incorrectly marks the fragment supported. Do not flatten a truncated draft into a publishable partial answer. This changes release structure, not Critic v9 or its held-out labels. The MultiModalQA evaluation resolves known candidate filenames directly in the two supported extraction layouts instead of recursively statting the entire Windows-mounted image tree; missing images remain explicit failures. `scripts/export_submission_report.py` exports Markdown using a parser and Word table primitives; it does not invent report results.
- **Submission figures**: `scripts/plot_submission_evidence.py` plots saved Critic, three-question configuration smoke and optional MultiModalQA retrieval summaries. Figures must retain sample size and component/development scope; token overlap is not factual accuracy, and runtime completion is not answer correctness.
- **Image fixture question provenance**: the local `08_china_example.jpg` is a multi-storey building by a lake, not a verified Great Wall view. The corrected E2E question describes visible details without forcing a landmark; keep older failures unchanged. New Chat probe rows store the actual question. Review export uses the saved question and preserves the legacy image question for older rows, rather than silently substituting the current prompt. This harness-only follow-up has separate regression evidence from the preceding full backend run.
- **Learning decision follow-up (23/10)**: ranker v10/diagnostic v9 honor the tightest request/profile minute limit, including short sessions, and distinguish explicit topics from general progress requests. Canonical and legacy learner-profile reads use Beta(1,1) smoothing; stored raw observation means are not migrated. Recommendation/evidence scores are heuristic, not calibrated probabilities or measured learning gain. P2 v6/P3 v14 and Chat cache policy v10 supersede earlier versions. `evaluation.learning_decision_benchmark` pins the public Cognitive Tutor example, splits disjoint students, predicts each answer before updating history, and evaluates actual Agent/tool decisions separately on 32 AI-authored development constraints; optional fixed-model LLM comparisons retain errors. Neither part supplies expert labels for optimal actions or causal educational effectiveness. The real CSV remains evaluation-only, not a production learner profile.
- **Source attribution follow-up (23/10)**: Standard RAG publishes/persists only explicit citations while preserving original source numbers. The frontend never inserts attribution by word overlap or falls back to all retrieved sources; sparse indices and exact legacy filenames must resolve to the same source. Code and numbered Markdown links are not attribution. A bounded coverage release guard scopes unverified document-wide absence statements to a limitation, preserving useful blocks/table columns. These are structural safeguards, not proof of every cited claim's entailment.
- **Acceptance round harness (24/10)**: `evaluation.product_acceptance_round` performs local API preflight and disposable account/workspace checks. Credentials remain in memory, no live AI generation or product fixes are performed, and retained failures are subchecks rather than automatic full-plan passes. Test database and browser evidence remain separate from product research claims.
- **Acceptance safety fixes (24/10)**: Category API reads require current membership; mutations require owner/editor, same-workspace assignment and scoped summary/count queries. SMTP has bounded sockets, TLS transport selection, sanitized logs and mailbox-scoped Redis delivery ownership across threaded sends/cancellation. `--only categories` performs a focused real API regression with explicit metadata-only document fixtures, never ingestion evidence. `test_category_authorization.py` and `test_email_transport.py` cover the affected boundaries. Frontend no longer declares unused Zod; audit status remains tied to each saved run, not a perpetual guarantee.
- **OTP consumption safety (24/10)**: Redis Lua atomically checks code-bound email/intent hashes, attempts, original TTL and verify/consume transition. Unbound legacy verified markers cannot reset a password; a final request must present the same OTP and consume it once. `test_otp_atomicity.py` uses isolated Redis and the actual auth router for scope/race/replay/expiry/incorrect-reset regressions, not real inbox delivery or human confirmation. Patched frontend development transitive dependencies include a `postcss-selector-parser` 7.1.6 override; build/browser checks must accompany this override.
- **Knowledge layout regression (24/10)**: `KnowledgeBase.tsx` stacks categories above a full-width main pane on mobile and wraps the filter row. `product_account_browser_probe.mjs --only knowledge` checks main-pane geometry rather than just document scroll width; overflow-hidden can otherwise hide unusable content. Current safety evidence belongs to the round-two report; preserved round-one results are explicitly impact-reviewed, not claimed as a new full-suite run. An npm-clean result does not waive the separate installed Python advisory scan.
- **Environment tracking policy (25/10 user correction)**: The user intentionally tracks `server/.env` and `frontend/.env`. The agent-added ignore rules and staged untracking from 24/10 were reversed at the user's request. Do not ignore, untrack, delete or alter these files without an explicit request. Never print secrets or automatically commit/push them. Warn about real credentials before publication; tracking does not satisfy the secret-management acceptance gate.
- **Identity acceptance follow-up (24/10)**: Auth schemas and service queries canonicalize emails; invalid signed JWT claim types return rejection. Password routes use fixed-window atomic Redis action/IP guards, fail closed on missing Redis and preserve HTTP protocol headers through the global error handler. Native form selection replaces forced cursor-to-end behavior; login/register have synchronous in-flight submission guards. `test_auth_identity_acceptance.py` covers owned DB/Redis fixtures, rotation races and password-flow revocation; `product_identity_browser_probe.mjs` exercises real forms/reload/non-admin/logout-failure behavior without OAuth or mail claims. Candidate dependency tests run in disposable containers; a passing test suite never overrides a failed `pip check` or certifies a dependency upgrade was deployed.
- **CPU-image patch release (24/10)**: `Dockerfile.security-patch` installs the canonical extra requirements over an explicitly selected verified CPU base, runs `pip check` and asserts no CUDA, without rebuilding lost OS/model layers. It is not the fresh-install Dockerfile. Record base/new digests, test a separate tag, then switch the shared backend/worker image only after owned jobs are idle. Keep the previous image for rollback; never change installed packages in a serving container. Forwarded IP trust defaults to empty; session audit reads the ASGI peer. Unknown-user password attempts still verify a dummy hash, without claiming perfect network timing equivalence.
- **Workspace membership acceptance follow-up (24/10 run)**: Add-member emails normalize whitespace/case in schemas and service lookup. PostgreSQL `ON CONFLICT DO NOTHING` on the membership primary key maps concurrent duplicate adds to a controlled conflict; changing a nonexistent membership returns typed 404, not `scalar_one()`/500. `product_acceptance_round --only workspaces` checks disposable workspace/member operations and DB non-mutation after denied calls. `test_workspace_membership_acceptance.py` uses owned PostgreSQL rows and independent sessions for the race. These checks do not certify streaming/job revocation or all resource ACLs. Explicit logout warnings use both one-time session storage and an in-page event to cover redirect/network timing races.
- **Ownership concurrency campaign (25/10)**: Admin transfers and ordinary workspace/member mutations acquire the same PostgreSQL workspace-row lock before refreshed permission reads. Independent-session regression and owned live API races cover duplicate owners and stale-owner writes. Campaign probes inventory anonymous boundaries, provision only disposable admin principals and upload labelled synthetic fixtures. The optional-auth model catalog is checked separately; an empty anonymous catalog is not an ACL bypass. Browser readiness across viewport/language/theme is not full loading/error-state coverage. Preserve earlier failed harness runs, never convert unit totals or the 644-row schedule into acceptance passes, and keep `.env` tracking unchanged.
- **Admin and responsive follow-up (25/10)**: Role/activation writes serialize globally, recheck the waiting caller and count only active admins. `test_admin_role_invariants.py` requires an isolated acceptance DB with no preexisting admins; it must never demote production principals to test the invariant. Transformations stacks panels naturally below `lg`, bounds source/result lists and enforces task-row minimums; browser probes check card overlap as well as viewport width. Keep the earlier DOM-only 128-view evidence distinct from this visual/geometry correction.
- **Google return follow-up (25/10)**: OAuth state binds an exactly allowlisted frontend origin to the tab nonce; keep the backend Google callback URI unchanged. Known-state cancel/error returns preserve this origin. Never waive the nonce or put app tokens in redirects for loopback aliases. A failed login return must not auto-enter the dashboard with an old token; missing nonce/exchange failure clears API and store-local auth. Redact request query values and log only rejection stage. `google_return_browser_probe.mjs` uses owned local password sessions but explicit Google doubles; it cannot close the real-consent gate. The user subsequently confirmed real Google login succeeds separately on `http://localhost:5173` and `http://127.0.0.1:5173`; record these as user-reported evidence for OAUTH-01 only. Other OAuth security criteria remain separately unverified.
