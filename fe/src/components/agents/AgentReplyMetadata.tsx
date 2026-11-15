import type { AgentReplyMetrics } from '@/lib/api';
import { agentReplyMetadata } from '@/lib/answerActions';

export function AgentReplyMetadata({ metrics, vi }: { metrics?: AgentReplyMetrics; vi: boolean }) {
  const text = agentReplyMetadata(metrics, vi);
  return text ? <div data-agent-reply-metadata className="mt-1 px-1 text-xs leading-5 text-muted-foreground [overflow-wrap:anywhere]">{text}</div> : null;
}
