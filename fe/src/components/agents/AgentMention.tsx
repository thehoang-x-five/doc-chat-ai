import type { AgentIdentity } from '@/lib/agentIdentity';

export function AgentMention({ agent }: { agent: AgentIdentity }) {
  return <span data-agent-mention={agent.id} title={agent.name} className="break-words text-primary [overflow-wrap:anywhere]">@{agent.name}</span>;
}
