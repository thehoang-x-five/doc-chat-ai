export const agentTargetKey = (scope: string, conversationId: string) => `agent-target:v1:${scope}:${conversationId}`;
type StoragePort = Pick<Storage, 'getItem' | 'setItem' | 'removeItem'>;
export function readAgentTarget(storage: StoragePort, scope: string, conversationId: string) {
  try {
    const raw = storage.getItem(agentTargetKey(scope, conversationId));
    if (!raw || raw.length > 200) return null;
    const value = JSON.parse(raw);
    return value && typeof value.id === 'string' && /^[\da-f]{8}-(?:[\da-f]{4}-){3}[\da-f]{12}$/i.test(value.id) && Number.isSafeInteger(value.revision) && value.revision >= 1
      ? { id: value.id as string, revision: value.revision as number } : null;
  } catch { return null; }
}
export function writeAgentTarget(storage: StoragePort, scope: string, conversationId: string, agent: { id: string; current_revision: number } | null) {
  try {
    const key = agentTargetKey(scope, conversationId);
    if (agent) storage.setItem(key, JSON.stringify({ id: agent.id, revision: agent.current_revision }));
    else storage.removeItem(key);
  } catch { /* Session caching is optional; server admission is authoritative. */ }
}
