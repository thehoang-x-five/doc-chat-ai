# Per-Agent Completion Evidence

Evidence for independent response metadata/actions when a peer has finished
but the lead/root has not. This is not a live model quality or full parity claim.

Receipts include targeted isolated PostgreSQL/API tests, FE unit, component
browser and full Chat group/ordinary Chat API doubles, serving HTTP and static
deployment checks. The manifest records exact copied artifact/source SHA-256.
Screenshots cover pending/peer-completed/final states and light/dark mobile/desktop.

See [implementation report](../../../../../agent-build-2026-11-13/PER_AGENT_COMPLETION_2026_11_15.md)
for rollout, historical failed test run, scope and limits. The source-policy plan
is only a proposal in canonical plan3.9; it was not implemented by this UI change.

## Receipts

- Backend: targeted59/50, broad regression636, final-source targeted21 passed.
  The earlier overlapping regression failure is retained and explained in the report.
- FE:158 unit tests; component34, full group34 and ordinary Chat/Edit12 browser
  checks with explicit API/provider doubles. Typecheck/lint/build passed.
- Serving HTTP32 and deployment14 passed against localhost5173/8000. Synthetic
  database fixtures were removed; no live model call or Google consent test.
- `manifest.json` records copied artifacts and scoped implementation source hashes.
  `verification.json` derives receipt totals, not an overall product completion score.

## Screenshots

- [Peer finished, lead thinking](peer-done-lead-thinking.png)
- [No answer yet, no actions](thinking-no-actions.png)
- [Dark desktop](dark-1440.png), [390px](dark-390.png), [320px](dark-320.png)
- [Light desktop](light-1440.png), [390px](light-390.png), [320px](light-320.png)

Screenshots exercise real shared UI components with synthetic conversations;
they are not photos of a live AI group or evidence of model intelligence parity.
