# Upstream References

The new shell is implemented for TheDocAI's React Router/Vite application.
It is not a copied or renamed DeepTutor application.

Architectural reference: the local `DeepTutor/web/app/(workspace)/layout.tsx`
and `DeepTutor/web/components/layout/AppShell.tsx`, reviewed 2 November 2026:
shared workspace/utility chrome, reading/runtime above route bodies and mobile
drawer navigation. DeepTutor's local LICENSE states Apache License 2.0.

The initial shell copied no DeepTutor source. The subsequent notebook redesign
ports `NotebookRecordActions.tsx` and adapts its console/record/editor layout.
Exact upstream commit, changed imports, backend differences and Apache-2.0
license are recorded in [the attribution](third-party/DeepTutor/README.md).
The white-page follow-up adapts `NoteEditor.tsx` Handles and `NoteInsertMenu.tsx`
for plus/grip/slash controls. Only the existing Markdown blocks are offered;
DeepTutor AI/favorite/reference/media persistence is not copied or advertised.
No logo, trademark asset or Next.js dependency is copied. Other business
components were seeded from this repository's `frontend/` working tree.

The subsequent full presentation-cluster port adds `components/deeptutor/`:
AppFrame, ChatComposer, NoteDocument and a scoped stylesheet, plus the adapted
bottom-right ToastViewport. These are real components used by WorkspaceShell,
Chat and NotePageEditor, not unused examples. TheDocAI keeps its sidebar source
picker, business controllers, authenticated transport and Markdown persistence.
Desktop drops the global account header; Settings retains its account controls.
Font families are locally bundled Geist/Lora 5.3.0 with
[separate OFL notices](third-party/fonts/README.md). Exact source paths, upstream
commit and intentional compatibility differences are listed in the attribution.
