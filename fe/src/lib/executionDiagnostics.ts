export type ExecutionSurface = 'chat' | 'agent' | 'group' | 'notebook' | 'study';
export type ExecutionStatus = 'running' | 'succeeded' | 'failed' | 'cancelled';
export interface ExecutionSpanRow {
  span_id: string; trace_id: string; parent_span_id: string | null; instance_id: string;
  surface: ExecutionSurface; operation: string; status: ExecutionStatus; error_code: string;
  started_at: string; finished_at: string | null; duration_ms: number | null;
}
export interface ExecutionAlert {
  alert_key: string; window_start: string; surface: ExecutionSurface; operation: string;
  kind: 'error_rate' | 'latency_p95'; observed: number; threshold: number; sample_count: number;
  acknowledged_at: string | null;
}
export interface ExecutionSummary {
  schema_version: 'execution-store:v1'; scope: 'central'; since: string; generated_at: string;
  enabled: boolean; retention_days: number; unclosed_spans: number; delivery: string;
  quality_score: null; billing_cost: null;
  groups: { surface: ExecutionSurface; operation: string; status: ExecutionStatus; error_code: string; count: number; p95_ms: number | null }[];
  instances: { instance_id: string; last_seen_at: string; queued: number; dropped: number; write_failures: number; stale: boolean }[];
  alerts: ExecutionAlert[];
  thresholds: { window_seconds: number; minimum_samples: number; error_rate: number; p95_ms: number };
  retention: { updated_at: string; spans_deleted: number; alerts_deleted: number; instances_deleted: number } | null;
}
export interface ExecutionPage { items: ExecutionSpanRow[]; next_offset: number | null }

export function executionCounts(summary: ExecutionSummary) {
  const counts: Record<ExecutionStatus, number> = { running: 0, succeeded: 0, failed: 0, cancelled: 0 };
  for (const row of summary.groups) counts[row.status] += row.count;
  return counts;
}

export function executionDuration(value: number | null) {
  return value === null || !Number.isFinite(value) ? '--' : value < 1000 ? `${Math.round(value)} ms` : `${(value / 1000).toFixed(1)} s`;
}
