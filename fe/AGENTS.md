# TheDocAI Frontend Instructions

Applies to `fe/` in addition to [repository instructions](../AGENTS.md).
Read the affected components, hooks and API contracts before editing.

## Structure

```text
fe/
|-- AGENTS.md
|-- README.md
|-- package.json
|-- package-lock.json
|-- Dockerfile.production             # Build stage and static Nginx runtime
|-- nginx.conf                        # SPA routing, API/SSE proxy, cache
|-- vite.config.ts                    # Host dev server and build configuration
|-- tsconfig.app.json
|-- tsconfig.node.json
|-- eslint.config.js
|-- tailwind.config.ts
|-- postcss.config.js
|-- public/
`-- src/
    |-- App.tsx                       # Application routing and shell
    |-- main.tsx
    |-- index.css                     # Theme tokens and base styles
    |-- workspace.css                 # Workspace layout
    |-- components/
    |   |-- agents/                   # Profiles, approval/wait and team tasks
    |   |-- auth/
    |   |-- chat/                     # Messages, controls, panels and files
    |   |-- common/
    |   |-- deeptutor/                # Existing presentation primitives
    |   |-- layout/
    |   |-- learning/                 # Practice, progress and saved journey
    |   |-- memori/
    |   |-- notebook/                 # Pages, editor and scoped assistant
    |   |-- search/
    |   |-- settings/
    |   |-- study/                    # Study configuration and artifact viewers
    |   |-- ui/                       # Shared UI primitives
    |   `-- workspace/                # Shell, sources and inline reader
    |-- hooks/
    |-- lib/
    |   |-- api.ts
    |   |-- agentsApi.ts
    |   |-- chatTurnControl.ts
    |   |-- sessionScope.ts
    |   |-- installSessionBoundary.ts
    |   |-- queryClient.ts
    |   |-- groupTasks.ts
    |   |-- notebookAssistant.ts
    |   |-- notebookMarkdown.ts
    |   |-- sourcePolicy.ts
    |   |-- hooks/
    |   |   |-- useConversations.ts
    |   |   |-- useConversationActions.ts
    |   |   `-- useMessages.ts
    |   `-- i18n/
    |-- pages/
    |-- routes/
    |   |-- Chat.tsx
    |   |-- Agents.tsx
    |   |-- AgentDetail.tsx
    |   |-- Notebook.tsx
    |   |-- Learning.tsx
    |   |-- Transformations.tsx
    |   |-- KnowledgeBase.tsx
    |   |-- Settings.tsx
    |   |-- Analytics.tsx
    |   |-- AIConfig.tsx
    |   |-- Users.tsx
    |   |-- Login.tsx
    |   `-- AuthCallback.tsx
    |-- stores/
    |   |-- chatStore.ts
    |   |-- bubbleStore.ts
    |   `-- transformationsStore.ts
    |-- types/
    |-- utils/
    |-- types.ts
    `-- vite-env.d.ts
```

The tree maps source ownership; it is not a list of every component. Use
[CODEBASE_INVENTORY](../docs/CODEBASE_INVENTORY.md) and actual imports to locate
the full implementation. Do not create another frontend tree or mock business
behavior inside presentation components.

## Commands

Run in `fe/`, using Node 22.12+ in the Node 22 release line and npm:

```powershell
npm ci
npm run typecheck
npm run lint
npm run build
```

`npm run dev` starts Vite at `http://127.0.0.1:5174`. The dev proxy uses
`THEDOCAI_API_TARGET`, defaulting to `http://127.0.0.1:8000`.
`npm run preview` serves a built bundle; it does not start the API.

Default Docker deployment serves Nginx at `http://127.0.0.1:5173`. UI changes
require a frontend build, not an API/worker restart:

```powershell
docker compose up -d --build --no-deps frontend
```

Run that command from the repository root only when a deployment is requested.
Do not run npm in the serving Nginx container. Host `node_modules` and `dist`
are not required for the Docker application.

CI uses typecheck, lint and build. Test/browser harnesses are not included in
the submission checkout; inspect available tooling rather than invoking
removed `npm test` or `test:parity` scripts.

## Code And State

- Use TypeScript, functional React components, `PascalCase` component names
  and `camelCase` helpers. Preserve existing `@/` aliases and local patterns.
- Reuse `components/ui`, API clients, domain hooks and artifact renderers.
  Do not add a second API client or duplicate business controllers for a panel.
- Keep TanStack Query keys, private caches, Zustand state and asynchronous work
  scoped to the authenticated session and workspace.
- A late callback must not update another account, room, source selection or
  turn. Preserve session-generation fences, request ownership and cleanup.
- Keep explicit empty source selection and manual model selection. Do not
  silently fall back to all documents, another model or an unavailable tool.
- Preserve loading, empty, failure and partial-data states. Missing metrics
  are unknown, not zero; nonempty model text is not automatically success.
- Update Vietnamese/English UI strings through existing localization patterns.
  Do not hard-code error text or raw provider exceptions into presentation.

## Layout And Interaction

- Use theme tokens in `index.css`; keep `workspace.css` focused on layout.
  Do not introduce a competing light/dark palette.
- Preserve `--workspace-header-height` (52px), compact 14px headings and 13px
  body text on tool surfaces. Use existing responsive breakpoints and tokens.
- Toolbars/panels are flat layouts. Use framed items only where appropriate;
  do not put cards inside cards or add decorative page frames.
- Prefer existing icon buttons with accessible names and tooltips. Preserve
  visible keyboard focus, disabled states and reachable controls on mobile.
- Reuse portal-aware Popover, Select, Dialog and Sheet primitives. Clamp
  popups to the viewport and preserve menu-to-popover focus transitions.
- Long filenames, model IDs and titles must not expand grid tracks or hide
  controls. Use shrinkable tracks, wrapping/truncation and accessible full labels.
- Keep active result tabs visible and overflow tabs keyboard-accessible.
  Use observed container capacity, not fixed viewport guesses.
- Reader expansion preserves workspace navigation. Lesson images use
  `object-fit: contain`; do not crop content needed for inspection.
- Keep toast containers from intercepting clicks on forms underneath them.
- Scope portals and panels to the current route/workspace. Do not reopen a
  source menu or replay a Studio launch intent on unrelated renders.

## Chat, Agents And Teams

- Main Chat and floating Chat share turn admission and Send/Edit/Stop controls.
  Acquire ownership before optimistic writes; rejected admission preserves drafts.
- Stop waits for server acknowledgement before local abort. Errors cannot clear
  another request; reconnect only reads authorized run/event state.
- Keep Chat mounted where required to preserve drafts and active controllers.
  Route changes must not replay POSTs or restart a model.
- Preserve stored message kinds, source numbers, citations, responding Agent
  identity and per-answer actions. Presentation changes must not rewrite history.
- Render addressed messages naturally with inline `@recipient`. Detailed
  assignments and progress belong in the team Tasks panel.
- Render task state from committed server data. Completed/deferred historical
  work must not keep spinning; task completion is not whole-goal completion.
- Group configuration opens in its Chat profile. Keep unsaved changes and the
  save footer inside the configuration tab, not across memory/tasks.
- Keep Agent/group files scoped to the correct owner and actor/group. Use the
  file popover in configuration rather than a global cross-scope file list.
- Do not expose private tool arguments, chain-of-thought, lease tokens or
  unapproved memory through activity/task UI.

## Notebook And Learning

- Persist notebook Markdown through existing helpers. Opening a page must not
  rewrite its raw content; title/body edits must round-trip correctly.
- Keep draft/page/thread/selection identity, revision and source scope intact.
  Preserve unsaved-back confirmation and stale-page insertion checks.
- Assistant actions are explicit Insert, Copy and Export. Do not restore the
  edit-proposal UI or infer permission to modify the page from an AI response.
- Assistant thread/file operations must preserve page and session fencing.
  Do not automatically retry a failed POST/model call after a history read.
- Keep Study controllers mounted outside transient drawers so closing a panel
  does not erase tabs, practice answers or result state.
- Retain all supported Study viewers, explicit source selection, authenticated
  exports and saved-progress behavior. Failed/pending runs are not downloads.
- Quiz submission sends answers; backend grading owns scores. Do not invent
  mastery from document processing or generated study artifacts.
- LearningJourney is a read-only view of saved paths/progress/sessions.
  Do not add setup or execution controls, restore internal-research UI, or
  activate web-search UI without a new explicit requirement.

## Verification And Documentation

- Run the checks appropriate to the change; report unavailable tools honestly.
  Docs-only changes need link/path/format checks, not npm installation or rebuild.
- For UI behavior, inspect desktop/mobile, keyboard focus, loading/error states,
  scrolling and long text. Browser doubles do not replace live backend/model checks.
- Browser fixtures must be isolated from real accounts and unexpected provider
  calls. Do not place credentials or personal content in fixtures or screenshots.
- Preserve source identity and API authorization even for visual-only changes.
- Document affected contracts and update the root source inventory when relevant.
  Do not append a release diary or test totals to this file.
