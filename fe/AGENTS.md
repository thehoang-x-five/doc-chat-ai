# Parallel Learning Workspace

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
