# Natural Source Evidence: 16/11/2026

Portable receipts for the [implementation report](../../../../../agent-build-2026-11-13/NATURAL_SOURCE_RESPONSES_2026_11_16.md).
These files are scoped test evidence, not certification of all Agent features,
Google OAuth, factual accuracy, or the original 644-case campaign.

## Reading Order

1. Read the implementation report for the current source, rollout and limits.
2. Read the newest completed actual-model receipt, including failed checks,
   original answer text, actual per-delivery model and cleanup status.
3. Read backend JUnit, FE verification and serving-browser receipts separately.
4. Use `manifest.json` to compare source/artifact SHA-256; a hash establishes
   identity, not correctness, completeness or an independent security audit.

## Actual Models

`agent-workspace-acceptance-*.json` contains actual calls and saved responses in
the user-authorized synthetic workspace, not model/API doubles. Owner:
`52300065@student.tdtu.edu.vn`; workspace
`552f9b76-b120-47d1-8daf-ca8c87a7b0e3`. The workspace and QA data remain visible
for inspection. Evaluation sessions are revoked in each completed receipt.

Keep all historical receipts, including failures. v1/v2/v3/v4/v5 measure
different source revisions or subsets and must not be added together. v6
stopped after a stale Agent revision was rejected; it is not a completed
quality run. The user's model change to Auto was preserved. The top-level
fixture model is not proof that every delivery used that model; inspect
`metadata.model_used` and each peer's metrics. Auto makes this an acceptance
matrix under current configuration, not a controlled same-model benchmark.
v7 completed 21/23, v8 completed 19/23, and v9 completed 22/23. These are
historical failures retained for comparison, not receipts to overwrite when a
later subset passes. v9's remaining group failure was an unseen citation in a
delegated task. Read the report for the subsequent caller/recipient fix.
v10 completed20/23 before the explicit source-ID gate. Final v11 is a
14-case targeted rerun on policy v20,13 pass/1 fail, not a new full23 run:
Chat3/4, direct6/6, group4/4. The remaining Chat mixed-claim partial loses the
verified total; retain it as a product completeness bug. Do not infer better
Agent intelligence from these counts when actual models differ.

The checks are bounded rubrics, not independent human grading of all claims,
naturalness, helpfulness or semantic correctness. A safe fallback may pass a
no-guessing check while remaining less useful than the desired product UX.

## Browser Scopes

- `source-library-final`: real Source Library component, API doubles; 49 checks.
- `source-details-final`: source-detail component with synthetic policy/API;
  12 checks, not retrieval quality.
- `team-browser-final`: actual team components with synthetic API/activity;
  34 checks, not a new actual-model group run.
- `serving-browser-final`: serving5173 with retained actual model messages;
  28 checks, no API/model doubles or new AI turns. Includes file plus speech,
  peer citations, archive/restore, floating Chat, filters and responsive views.
  A short service-issued session is used, not a new Google consent flow.
- `serving-browser-v9`: rerun with actual v9 messages, 28 passing checks.
- `serving-browser-wait-fixture-failure`: an expanded browser run stopped at
  10 checks because it clicked before the conversation menu appeared. Cleanup
  still restored archive state and revoked the session. Do not count it as pass.
- `serving-browser-directory-wait-failure`: no quick-group links had loaded
  when the font assertion ran. Preserve the failure, wait for actual data.
- `serving-browser-expanded-v9`:31 pass, including the actual Chat answer at
  1440/390/320 after closing the profile, not merely a narrow profile screenshot.
- `serving-browser-verified-v11`: final31 pass on actual v11 file/group answers;
  archive states restored and QA session revoked. No new AI turns.
- Earlier browser folders are historical; failures and fixes are described
  in the report. Do not treat a screenshot alone as a behavior assertion.

The serving script restores original archive states in `finally` and revokes
its evaluation session. Confirm both fields in its `result.json`.

## Other Receipts

- `natural-source-regression-*.xml`: isolated provider/DB fixtures according to
  each test; v9 preserves a failed English absence-guard regression, v10 has
  374 passing tests before the mixed-draft partial-publication fix. v13 has380,
  v14 has382, v15 has456 including lifecycle/whiteboard/direct dispatch, and
  final v16 has465 including explicit source-ID cases. Counts are not additive and
  are not actual model turns or original campaign case IDs.
- `fe-final`: 163 passing FE unit tests, successful TypeScript/lint logs; build
  identity is separate in the deployed v4 package receipt.
- `local-fe-package-*.json`: local source/bundle/image identity. v2 preserves
  the memory-allocation build failure; v4 is the deployed FE package.
- `deployment*.json`: static assets, SPA reloads, HTTP/cache/proxy/container
  health only; no AI quality, throughput, email or Google consent assertion.
- `backend-source-identity-v20.json`:445 app/test/evaluator files match in
  backend and Agent worker after restart. Earlier identity snapshots are
  historical. `serving-source-identity.json` is deployed FE v4 source/bundle/
  index/image identity; neither receipt proves all model answers are correct.
- `natural-source-idle-*.json`: a point-in-time safety check before restarting
  backend workers, not a production uptime/SLO measurement.

Synthetic QA invoice/account examples are not real financial data. Receipts
contain authorized email, UUIDs and synthetic transcript text, but must not
contain bearer/refresh tokens, cookies, provider keys or passwords. Keep these
receipts with the source; do not rely on ignored `test-results` paths alone.
