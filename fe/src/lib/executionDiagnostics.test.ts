import assert from 'node:assert/strict';
import test from 'node:test';
import { executionCounts, executionDuration, type ExecutionSummary } from './executionDiagnostics.ts';

test('execution diagnostics never convert unknown duration to zero', () => {
  assert.equal(executionDuration(null), '--');
  assert.equal(executionDuration(NaN), '--');
  assert.equal(executionDuration(0), '0 ms');
  assert.equal(executionDuration(1500), '1.5 s');
});
test('execution counters keep cancellation and unclosed distinct from success', () => {
  const summary = { groups: [
    { status: 'succeeded', count: 2 }, { status: 'failed', count: 3 },
    { status: 'cancelled', count: 4 }, { status: 'running', count: 5 },
    { status: 'succeeded', count: 7 },
  ] } as ExecutionSummary;
  assert.deepEqual(executionCounts(summary), { succeeded: 9, failed: 3, cancelled: 4, running: 5 });
});
