# DeepTutor Workspace UI Attribution

Source: local DeepTutor checkout, commit `f7aed0744c36c5afef16a4261c31ebee1208cac2`.
License: Apache-2.0, reproduced in [LICENSE](LICENSE). No root NOTICE file was
present in the inspected checkout.

- `src/components/deeptutor/AppFrame.tsx` adapts
  `web/components/layout/AppShell.tsx`: desktop sidebar/rail, mobile navigation
  and content slots, replacing Next.js navigation with React Router/Radix.
- `src/components/deeptutor/ChatComposer.tsx` adapts
  `web/components/chat/home/ChatComposer.tsx` and its CSS module: textarea,
  wrapping context/actions toolbar, send/stop and rounded composer surface.
  TheDocAI injects attachment/model/source actions and its existing SSE transport.
- `src/components/deeptutor/NoteDocument.tsx` adapts
  `web/features/notes/components/NoteWorkspace.tsx` and `NotePageHead.tsx`:
  separate auto-sizing page title, document measure and body layout. TheDocAI
  maps this title to the leading H1 in its existing Markdown, not a new API.
- `src/components/deeptutor/workspace.module.css` adapts AppShell, the modern
  `SidebarShell.tsx`, `ChatWorkspace.tsx`, `ChatComposer.module.css`, `notes.css`
  and `note-workspace.css`. Important values: 272px sidebar, 960px Chat measure,
  820px note measure, 54px desktop note gutter, 38px desktop/30px mobile title.
  HSL theme adapters, zero letter spacing and a 60px mobile gutter accommodate
  TheDocAI's two block handles. No upstream branded content is copied.
- `src/components/common/Toast.tsx` adapts
  `web/components/common/ToastViewport.tsx`: small bottom-right messages with
  non-blocking bodies. TheDocAI retains its own queue and dismissal behavior.
- `src/components/deeptutor/LearningCard.tsx` adapts the horizontal identity,
  subtitle and trailing state slots from `web/components/learning/LearningCard.tsx`.
  Next.js Link is replaced with React Router/callbacks, colors with HSL tokens,
  and the 8px/13px scale follows the user's workspace design. ProgressRing is
  intentionally omitted: there is no equivalent cross-surface mastery evidence.
- `src/routes/Learning.tsx` / `learning.css` adapt the composition of
  `LearningDashboard.tsx`, `NewLearningPage.tsx`, `LearningWays.tsx` and
  `surfaces.ts`: four distinct learning destinations, a new-learning screen,
  due work and continued activity. `WorkspaceShell` includes their library
  navigation. Existing Study practice/source reader are the only live domains;
  Books and Mastery Path creation remain explicitly unavailable pending backend.
  No generated Study output is relabelled as a book or mastery path. No Next.js
  transport, data store, teaching runtime or upstream app branding is copied.
  `Analytics.tsx` now only redirects legacy deep links.
- `src/components/workspace/WorkspaceShell.tsx` follows the shelf separation in
  `web/components/sidebar/CategoryNavigation.tsx`, `LearningNavigation.tsx` and
  `ResourcesNavigation.tsx`: active shelf name and route-aware selection.
  The user later overrides the book to toggle TheDocAI's right-side Studio;
  it is no longer DeepTutor's Learning shelf. Folder remains Resources.
  It maps only existing TheDocAI pages/sources;
  no upstream learning-record index, account shelves or Next.js navigation is
  copied. Home keeps TheDocAI conversation shortcuts.

- `src/components/notebook/NotebookRecordActions.tsx` is copied and adapted from
  `web/components/notebook/NotebookRecordActions.tsx`: TheDocAI i18n/tooltip
  adapters, HSL color tokens and always-visible action trigger.
- `NotebookNotes.tsx` adapts the list/expanded-record/editor organization from
  `web/components/notebook/NotebookConsole.tsx` and `NotebookRecordRow.tsx` to
  the existing TheDocAI study-note API. It is not a copy of their persistence.
- `NotePageEditor.tsx` adapts the BlockNote initialization and `BlockNoteViewRaw`
  integration from `web/features/notes/components/NoteEditor.tsx`. It pins the
  same `@blocknote/core` and `@blocknote/react` 0.56.0 versions. TheDocAI uses a
  restricted Markdown-compatible schema and a compact toolbar; it does not port
  AI suggestions, media assets, threads, custom learning blocks or autosave.
- `NotePageEditor.tsx` also adapts `Handles` from that editor: plus insertion,
  grip menu, move, duplicate with recursive fresh IDs and delete. TheDocAI uses
  BlockNote's native drag lifecycle, not DeepTutor's custom pointer-drag hook.
- `NoteInsertMenu.tsx` adapts the list/preview/keyboard selection organization of
  `web/features/notes/components/NoteInsertMenu.tsx`. Search aliases and commands
  come from the installed BlockNote schema. It exposes only Markdown-compatible
  blocks; no fake Ask Dito, favorites, file upload or reference-source action.

03/11 notebook follow-up: `NotebookNotes.tsx`/`notebook.css` now follow the
card shelf in `web/app/(workspace)/co-writer/page.tsx`; `NoteAppearancePicker`
follows `NotePageHead`'s icon/cover organization. It uses a restricted solid-color
palette and browser-local scoped preferences, not DeepTutor's metadata store.
`NoteCompanion.tsx` follows the adjacent writing-assistant layout/actions in
`NoteCompanion.tsx`, but uses TheDocAI's existing authorized `/study/ai-edit`.
It drafts Markdown and inserts only when accepted; it is not a port of Dito's
session runtime, per-line threads, custom learning blocks or image generation.
No upstream transport/persistence or branded avatar was copied. The earlier
statement that this editor had no AI suggestions describes the prior snapshot.
The page overflow follows the compact action grouping in `NoteTopBar.tsx`;
only existing TheDocAI download/pin/delete actions are exposed. Source view and
page-properties UI are removed. DOCX text import uses Mammoth (BSD-2-Clause)
and fflate (MIT), not DeepTutor's upload transport or Word metadata model.

TheDocAI uses React Router, its scoped API client, approved-memory policy and
existing Markdown renderer. No Next.js dependency, DeepTutor account state,
private data or asset is copied. DeepTutor notebook folders, move/copy across
folders and original-favorite metadata are not advertised as supported because
the corresponding TheDocAI backend contracts do not exist. The action menu
receives no relocation targets, so those controls are not shown.

03/11 memory follow-up: `src/components/memori/MemoryGraph.tsx` takes visual
inspiration from `web/components/memory/MemoryGraph.tsx` (concentric rings,
pan/zoom and neighbour inspection). Node/edge layout and data mapping are
TheDocAI-owned and use only existing typed subject/predicate/object triples.
No Next.js imports, memory-file parser, transport or L1/L2/L3 model is ported.
The management UI is a Chat panel with explicit review of pending facts.

03/11 Chat Notebook: `NotebookSidebar.tsx` combines TheDocAI's study-note recall
and existing `NotePageEditor` in a compact nonmodal panel. It reuses the already
attributed DeepTutor-derived editor, not upstream notebook storage, session
threads or Dito actions. Drafts are browser-session-only and account/workspace
scoped; saved pages use the existing TheDocAI study-note API.

04/11 insert-menu follow-up adapts the upstream signature-scoped hover state
and pointer/keyboard handoff in `web/features/notes/components/NoteInsertMenu.tsx`.
TheDocAI keeps its restricted Markdown block schema and omits the preview in
compact Chat editors; no upstream storage or AI behavior is introduced.

04/11 personal planner adapts the interaction concepts from
`web/features/calendar/components/CalendarPage.tsx` and
`web/features/tasks/components/KanbanBoard.tsx` into the compact React/Vite
`LearningPlanner.tsx`; it does not copy their transport or SQLite stores.
Recurrence implementation port and license are also recorded at
`server/third-party/DeepTutor`. TheDocAI owns scoped PostgreSQL CRUD, version
checks, linked Study work and its in-app notifications. This is a selected
subset, not every Calendar/Task Board feature from upstream.

04/11 `LearningProfile.tsx` adapts the label/value About-you composition from
`web/components/space/learning/LearnerProfileCard.tsx`, using TheDocAI's existing
personal goals and observed-topic contract. It does not port age/grade/profile
editing or claim missing fields are available. Profile is a compact dock,
not the previous header popover. Master/detail activity practice and embedded
StudyDock reuse TheDocAI's existing Study controllers.

Geist/Lora match the font families selected in DeepTutor's `web/app/layout.tsx`,
but are delivered locally by pinned Fontsource packages, not copied from its
Next.js font cache. Their separate SIL OFL notices are under
[`../fonts`](../fonts/README.md). Adapted files retain source comments; these
changes do not claim that every DeepTutor feature is implemented in TheDocAI.
