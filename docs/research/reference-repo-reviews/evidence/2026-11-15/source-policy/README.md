# Source Policy15/11

Portable evidence for standard text Chat + independent actor/peer source gates
and one-turn consented web packs. Model/search/fetch doubles are distinguished
from real serving HTTP checks. This does not certify live AI quality or full parity.

- Backend regression: `backend-regression-v2.xml`,749 passed. Earlier failures
  are retained, not silently overwritten. Final scoped rerun:
  `backend-final-target-v2.xml`,146 passed, including new ordinary Chat E2E.
- FE: `fe-typecheck.log`, `fe-lint.log`, `fe-unit.log` (160 passed).
- Browser: `source-browser/result.json` (20 checks) and
  `team-browser/result.json` (34 checks); real components with explicit API doubles.
- Package/serving receipts and SHA-256 manifest distinguish source from deployment.
- `manifest.json` covers copied artifacts and scoped implementation hashes;
  older per-agent-completion manifests remain historical snapshots.

## Screenshots

[Consent](source-browser/consent.png) ·
[Light desktop](source-browser/light-1440.png) ·
[Dark desktop](source-browser/dark-1440.png) ·
[Light mobile320](source-browser/light-320.png) ·
[Dark mobile320](source-browser/dark-320.png).

No Google consent, real search/model, source completeness, calibration or
all-adapter parity claim. Read the implementation report for remaining work.
