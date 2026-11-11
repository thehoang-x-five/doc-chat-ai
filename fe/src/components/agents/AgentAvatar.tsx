import { agentColor, agentInitials, type AgentIdentity } from '@/lib/agentIdentity';

export function AgentAvatar({ agent, size = 28 }: { agent: AgentIdentity; size?: number }) {
  const color = agentColor(agent);
  const rgb = [1, 3, 5].map(index => parseInt(color.slice(index, index + 2), 16));
  const foreground = rgb[0] * 0.299 + rgb[1] * 0.587 + rgb[2] * 0.114 > 165 ? '#111827' : '#ffffff';
  const image = /^data:image\/(png|jpeg|webp);base64,/.test(agent.appearance?.image || '') ? agent.appearance?.image : null;
  return <span data-agent-avatar={agent.id} role="img" aria-label={agent.name} className="inline-flex shrink-0 items-center justify-center overflow-hidden rounded-full font-medium" style={{ width: size, height: size, backgroundColor: color, color: foreground, fontSize: size < 24 ? 9 : 11 }}>
    {image ? <img src={image} alt="" className="h-full w-full object-cover" /> : agentInitials(agent.name)}
  </span>;
}
