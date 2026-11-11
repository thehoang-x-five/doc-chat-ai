import { existsSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

// These dated probes describe the retired UI, not current fe/ acceptance.
if (process.env.THEDOCAI_LEGACY_FRONTEND !== '1' || !existsSync(fileURLToPath(new URL('../../frontend/src/App.tsx', import.meta.url)))) {
  throw new Error('Retired frontend/ probe. Use fe/scripts/workspace-browser.mjs or source-library-browser.mjs for the current UI. Historical replay requires a separate legacy checkout and THEDOCAI_LEGACY_FRONTEND=1; do not run this against current fe/.');
}
