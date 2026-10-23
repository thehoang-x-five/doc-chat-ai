# Scoped Live Auth and Login Browser Probe

Only new evaluation artifacts are owned. AGENTS.md and the inventory were read;
repo-wide documentation and existing evaluation/app files are intentionally not
modified under the requested ownership boundary.

## Reproduce

Run from the repository root in PowerShell. The browser module is the Puppeteer
export bundled in the cached chrome-devtools CLI, used directly without its
daemon, telemetry, updates, npm installs, or an existing user's browser profile.
Adjust the cached module path if the local cache moves. No package files change.

```powershell
node server/evaluation/live_auth_browser_probe_20261019.mjs --automation-module "$env:LOCALAPPDATA/npm-cache/_npx/15c61037b1978c83/node_modules/chrome-devtools-mcp/build/src/third_party/index.js"
docker exec -w /app thedocai-celery-index python -B -m evaluation.live_auth_browser_probe_20261019 --self-test
docker exec -w /app thedocai-celery-index python -B -m evaluation.live_auth_browser_probe_20261019 --browser-evidence evaluation/results/full_flow_55/20261019_live_auth_browser.browser.json
```

The live API runner exits nonzero for failures and writes the combined JSON even
when a check fails. Skips produce a partial outcome, not a pass. Each invocation
creates one new disposable test-labeled account at a unique example.com address.
Registration/login are real API operations, not minted tokens or DB fixtures.
The generated password and all tokens stay in process memory. No body/header/
exception-message logging. Response evidence is allowlisted to status and facts;
an additional guard rejects serialized output containing any known secret.
The account remains; only its own issued sessions receive cleanup logout calls.

## Scope

- Local running backend and frontend only; no service lifecycle changes.
- Read-only SQL verifies the known huhuhu workspace, document ID, agent run and
  study transformation exist and verifies the disposable account is a non-member.
  No existing account credentials, identities, or resource contents are exported.
- GET ACL checks: documents list/detail/versions/chunks/text/download, workspace
  documents list, study list/detail, agent detail/events/steps/decisions/
  recommendations/approvals. Anonymous must return 401; foreign must return
  403/404. Redirects, validation errors and server errors do not count as denial.
- Real login, /auth/me positive identity, sequential refresh/token replacement,
  refresh replay rejection, pre-rotation access rejection, rotated access positive
  control, logout then access/refresh rejection. No refresh race/expiry claim.
- Browser: separate isolated desktop 1440x1000 and touch/mobile 390x844 contexts,
  real logged-out /login, empty-form validation, password visibility roundtrip,
  control bounds, page errors, screenshots and hashes; worker checks pixel variance.
  Screenshots are viewport captures. All non-frontend requests are blocked.
- No credentialed browser login, authenticated navigation, OAuth/OTP/email,
  owner-positive API control, generation, provider/model calls, mutation ACLs,
  data uploads/deletes, public-credential changes, or changes to existing accounts.

This is a bounded runtime probe, not a full end-to-end product/security audit.
See the combined JSON for actual passes, failures, skips and timestamps.

## Execution History

The first API attempt used direct script invocation, which did not include /app
on Python's import path. Registration/login succeeded, but metadata/non-membership
imports failed before refresh/foreign ACL assertions. Its session was logged out.
The failed JSON is preserved as 20261019_live_auth_browser.attempt1.json. Use the
module invocation above. The corrected run includes that history with:

```powershell
docker exec -w /app thedocai-celery-index python -B -m evaluation.live_auth_browser_probe_20261019 --browser-evidence evaluation/results/full_flow_55/20261019_live_auth_browser.browser.json --prior-attempt evaluation/results/full_flow_55/20261019_live_auth_browser.attempt1.json
```

Corrected run on 2026-10-19: 80 checks passed, no failed or skipped checks within
the declared scope. Four runner self-tests passed using the module invocation.
All 15 anonymous GETs returned 401. All 15 foreign GETs returned 403/404 after
existence and non-membership verification. Refresh replay, pre-rotation access,
post-logout access and post-logout refresh returned 401; positive access controls
and logout returned 200. Both attempts' issued sessions were logged out; two
test-labeled accounts remain. The first attempt's failed checks remain preserved,
not counted as passing in the corrected run.

Desktop/mobile screenshots were visually inspected: login controls are readable
and within the viewport with no horizontal overflow. Both screenshot hashes and
worker-side pixel-variance checks passed; zero browser page errors. The two
blocked requests were Google Fonts CSS (one per viewport), so this browser scope
uses fallback fonts and does not verify externally hosted typography. The JSON
and PNG results are persisted locally but ignored by existing repository rules;
they were not force-added to git. No app code, service, existing account, or
public credential was changed by this evaluation.
