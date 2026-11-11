export interface AgentAppearance { color?: string | null; image?: string | null }
export interface AgentIdentity { id: string; name: string; icon?: string; appearance?: AgentAppearance; revision?: number }

const colors = ['#0f766e', '#0369a1', '#be123c', '#4d7c0f', '#a16207', '#7e22ce'];
export function agentColor(identity: AgentIdentity) {
  if (/^#[\da-f]{6}$/i.test(identity.appearance?.color || '')) return identity.appearance!.color!;
  const hash = Array.from(identity.id || identity.name).reduce((value, char) => (value * 31 + char.charCodeAt(0)) >>> 0, 0);
  return colors[hash % colors.length];
}
export function agentInitials(name: string) {
  return name.trim().split(/\s+/).slice(0, 2).map(part => Array.from(part)[0]).join('').toLocaleUpperCase() || 'A';
}
