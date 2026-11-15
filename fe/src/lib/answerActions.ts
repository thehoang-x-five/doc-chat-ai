import type { AgentReplyMetrics } from './api';

export function answerActionsReady(message: { content: string; status?: string; isLocalStreaming?: boolean; id: string }): boolean {
  return Boolean(message.content.trim()) && !message.isLocalStreaming
    && (!message.status || message.status === 'saved') && !message.id.startsWith('streaming-');
}

export function peerAnswerActionsReady(exchange: { kind: string; content: string }, sourceRunId: string | undefined, parentReady: boolean): boolean {
  return ['response', 'question'].includes(exchange.kind) && Boolean(exchange.content.trim()) && Boolean(sourceRunId || parentReady);
}

export function agentReplyMetadata(metrics: AgentReplyMetrics | undefined, vi: boolean): string {
  if (!metrics) return '';
  const values: string[] = [];
  if (metrics.model_used) values.push(`${vi ? 'Mô hình' : 'Model'}: ${metrics.model_used}`);
  if (typeof metrics.total_tokens === 'number' && Number.isFinite(metrics.total_tokens) && metrics.total_tokens >= 0) values.push(`Tokens: ${metrics.usage_source === 'estimated' ? '≈ ' : ''}${metrics.total_tokens}`);
  if (typeof metrics.latency_ms === 'number' && Number.isFinite(metrics.latency_ms) && metrics.latency_ms >= 0) values.push(`${vi ? 'Thời gian' : 'Time'}: ${metrics.latency_ms >= 1000 ? `${(metrics.latency_ms / 1000).toFixed(1)}s` : `${metrics.latency_ms}ms`}`);
  return values.join(' · ');
}
