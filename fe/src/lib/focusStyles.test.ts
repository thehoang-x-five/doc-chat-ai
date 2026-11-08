import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import { join, relative } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../', import.meta.url));

function sourceFiles(dir: string): string[] {
  return readdirSync(dir, { withFileTypes: true }).flatMap(entry => {
    const path = join(dir, entry.name);
    return entry.isDirectory() ? sourceFiles(path) : /\.(tsx|css)$/.test(entry.name) ? [path] : [];
  });
}

test('FE focus styles do not restore two-pixel rings or offsets', () => {
  const violations: string[] = [];
  for (const path of sourceFiles(root)) {
    const source = readFileSync(path, 'utf8');
    const classes = source.match(/focus(?:-visible|-within)?:(?:ring|ring-offset|outline|border)-(?:2|\[2px\])(?![\w-])/g) || [];
    for (const style of classes) violations.push(`${relative(root, path)}: ${style}`);
    if (path.endsWith('.css')) {
      const rules = source.match(/[^{}]*:focus(?:-visible|-within)?[^{}]*\{[^{}]*\}/g) || [];
      for (const rule of rules) {
        if (/(?:outline(?:-width|-offset)?|border(?:-width)?)\s*:\s*-?2px\b/.test(rule)) {
          violations.push(`${relative(root, path)}: ${rule.trim()}`);
        }
      }
    }
  }
  assert.deepEqual(violations, []);
  assert.ok(!readFileSync(join(root, 'components/ui/input-otp.tsx'), 'utf8').includes('ring-2'), 'Active OTP slot is a focus indicator too');
});
