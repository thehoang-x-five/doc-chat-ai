import { apiClient } from './api';
import type { AgentAppearance } from './agentIdentity';

export type AgentIcon = 'bot' | 'book' | 'search' | 'graduation-cap' | 'shield';
export interface AgentConfig {
  capability: string;
  instructions: string;
  reply_language?: 'auto' | 'vi' | 'en' | 'zh' | 'ja' | 'ko';
  response_style?: 'default' | 'concise' | 'step_by_step' | 'socratic';
  model: string | null;
  temperature: number;
  max_output_tokens: number;
  tool_ids: string[];
  skill_ids?: string[];
  document_ids?: string[];
  memory?: string[];
}
export interface AgentWrite {
  name: string;
  description: string;
  icon: AgentIcon;
  appearance?: AgentAppearance;
  status: 'enabled' | 'disabled';
  config: AgentConfig;
}
export interface AgentDefinition extends AgentWrite {
  id: string;
  workspace_id: string;
  owner_id: string;
  current_revision: number;
  created_at: string;
  updated_at: string;
}
export interface AgentRevision {
  id: string;
  revision: number;
  snapshot: AgentWrite;
  created_by: string;
  created_at: string;
}
export interface AgentCatalog {
  schema_version: string;
  dispatch_capabilities?: string[];
  features: { management: boolean; direct_dispatch: boolean; conversation_membership: boolean; collaboration?: boolean };
  skills?: { id: string; name: string; description?: string; version: string }[];
  icons: AgentIcon[];
  capabilities: { id: string; version: string; tool_ids: string[] }[];
  models: { id: string; name: string; available?: boolean; availability_status?: string }[];
  templates: { id: string; name: string; description: string; icon: AgentIcon; config: AgentConfig }[];
}
export interface AgentMember {
  agent_id: string;
  name: string;
  description: string;
  icon: AgentIcon;
  appearance?: AgentAppearance;
  status: 'active' | 'removed';
  version: number;
  agent_status: 'enabled' | 'disabled' | 'deleted';
  added_at: string;
  updated_at: string;
}
export type AgentPage<T> = { items: T[]; total: number };
export interface AgentFile { id: string; filename: string; creator_agent_id: string; actor_run_id: string; size_bytes: number; created_at: string; draft: boolean }
export interface AgentConversation { id: string; title: string; updated_at: string; archived: boolean }
export interface GroupWhiteboardEntry {
  id: string;
  source_message_id?: string | null;
  source_run_id?: string | null;
  source_exchange_id?: string | null;
  source_hash: string;
  author_id: string | null;
  author_name: string;
  quote: string;
  pinned_at: string;
}
export interface AgentGroupConfig {
  name?: string;
  description?: string;
  appearance?: AgentAppearance;
  enabled: boolean;
  coordinator_id: string | null;
  skill_ids: string[];
  document_ids: string[];
  memory: string[];
  member_instructions?: Record<string, string>;
  whiteboard?: GroupWhiteboardEntry[];
  max_rounds: number;
}
export interface AgentGroup { revision: number; config: AgentGroupConfig }
export type AgentMemoryScope = 'agent' | 'group';
export type AgentMemoryStatus = 'approved' | 'pending' | 'rejected' | 'deleted';
export interface AgentMemoryEntry {
  id: string; revision: number; status: AgentMemoryStatus; content: string; content_hash: string;
  expires_at: string | null; created_at: string; updated_at: string;
  provenance: { source: 'manual' | 'agent_proposal' | 'deleted'; actor_id?: string; actor_run_id?: string; conversation_id?: string; source_quote?: string };
}
export interface AgentMemoryAudit { revision: number; action: string; content_hash: string; occurred_at: string; restorable?: boolean; is_merge?: boolean; preview?: string | null }
export interface AgentGroupEntry extends AgentGroup { conversation_id: string; name: string; updated_at: string }
export interface AgentSkill { id: string; name: string; description: string; tags: string[]; version: string; revision: number; builtin: boolean; markdown?: string }
const scope = (workspaceId: string) => new URLSearchParams({ workspace_id: workspaceId });
const base = '/api/v1/agents';
export const AGENT_DIRECTORY_CHANGED = 'thedocai:agent-directory-changed';
async function directoryMutation<T>(request: Promise<T>): Promise<T> {
  const result = await request;
  window.dispatchEvent(new Event(AGENT_DIRECTORY_CHANGED));
  return result;
}

export const agentsApi = {
  mergeMemories: (workspaceId: string, kind: AgentMemoryScope, target: string, id: string, entries: AgentMemoryEntry[], content: string, expiry_days: number | null) => apiClient.request<AgentMemoryEntry>(`${base}/memory/${kind}/${encodeURIComponent(target)}/merge?${scope(workspaceId)}`, { method: 'POST', body: JSON.stringify({ id, content, expiry_days, sources: entries.map(entry => ({ id: entry.id, expected_revision: entry.revision })) }) }, true),
  restoreMemory: (workspaceId: string, kind: AgentMemoryScope, target: string, entry: AgentMemoryEntry, revision: number) => apiClient.request<AgentMemoryEntry>(`${base}/memory/${kind}/${encodeURIComponent(target)}/${encodeURIComponent(entry.id)}/restore?${scope(workspaceId)}`, { method: 'POST', body: JSON.stringify({ expected_revision: entry.revision, target_revision: revision }) }, true),
  undoMemoryMerge: (workspaceId: string, kind: AgentMemoryScope, target: string, entry: AgentMemoryEntry) => apiClient.request<AgentMemoryEntry>(`${base}/memory/${kind}/${encodeURIComponent(target)}/${encodeURIComponent(entry.id)}/undo-merge?${scope(workspaceId)}`, { method: 'POST', body: JSON.stringify({ expected_revision: entry.revision }) }, true),
  recallMemories: (workspaceId: string, kind: AgentMemoryScope, target: string, query: string) => apiClient.request<{ items: Array<{ id: string; revision: number; content: string }>; method: string }>(`${base}/memory/${kind}/${encodeURIComponent(target)}/recall?${scope(workspaceId)}`, { method: 'POST', body: JSON.stringify({ query }) }, true),
  memories: (workspaceId: string, kind: AgentMemoryScope, target: string, status: Exclude<AgentMemoryStatus, 'deleted'>, query = '', offset = 0) => apiClient.request<AgentPage<AgentMemoryEntry>>(`${base}/memory/${kind}/${encodeURIComponent(target)}?${scope(workspaceId)}&status=${status}&query=${encodeURIComponent(query)}&limit=25&offset=${offset}`, {}, true),
  addMemory: (workspaceId: string, kind: AgentMemoryScope, target: string, id: string, content: string, expiry_days: number | null) => apiClient.request<AgentMemoryEntry>(`${base}/memory/${kind}/${encodeURIComponent(target)}?${scope(workspaceId)}`, { method: 'POST', body: JSON.stringify({ id, content, expiry_days }) }, true),
  updateMemory: (workspaceId: string, kind: AgentMemoryScope, target: string, entry: AgentMemoryEntry, content: string, expiry_days: number | null | undefined) => apiClient.request<AgentMemoryEntry>(`${base}/memory/${kind}/${encodeURIComponent(target)}/${encodeURIComponent(entry.id)}?${scope(workspaceId)}`, { method: 'PUT', body: JSON.stringify({ expected_revision: entry.revision, content, expiry_days }) }, true),
  reviewMemory: (workspaceId: string, kind: AgentMemoryScope, target: string, entry: AgentMemoryEntry, action: 'approve' | 'reject' | 'delete') => apiClient.request<AgentMemoryEntry>(`${base}/memory/${kind}/${encodeURIComponent(target)}/${encodeURIComponent(entry.id)}/review?${scope(workspaceId)}`, { method: 'POST', body: JSON.stringify({ expected_revision: entry.revision, action }) }, true),
  memoryHistory: (workspaceId: string, kind: AgentMemoryScope, target: string, id: string) => apiClient.request<{ items: AgentMemoryAudit[] }>(`${base}/memory/${kind}/${encodeURIComponent(target)}/${encodeURIComponent(id)}/history?${scope(workspaceId)}`, {}, true),
  conversations: (workspaceId: string, agentId: string, offset = 0) => apiClient.request<AgentPage<AgentConversation>>(`${base}/${encodeURIComponent(agentId)}/conversations?${scope(workspaceId)}&limit=50&offset=${offset}`, {}, true),
  files: (workspaceId: string, conversationId: string, offset = 0) => apiClient.request<AgentPage<AgentFile>>(`${base}/conversations/${encodeURIComponent(conversationId)}/files?${scope(workspaceId)}&limit=50&offset=${offset}`, {}, true),
  get: (workspaceId: string, id: string) => apiClient.request<AgentDefinition>(`${base}/${encodeURIComponent(id)}?${scope(workspaceId)}`, {}, true),
  startChat: (workspaceId: string, agent: AgentDefinition, id: string) => apiClient.request<{ conversation_id: string; agent_id: string; agent_revision: number }>(`${base}/${encodeURIComponent(agent.id)}/conversations?${scope(workspaceId)}`, { method: 'POST', body: JSON.stringify({ id, expected_revision: agent.current_revision }) }, true),
  groups: (workspaceId: string, offset = 0) => apiClient.request<AgentPage<AgentGroupEntry>>(`${base}/groups?${scope(workspaceId)}&limit=50&offset=${offset}`, {}, true),
  createGroup: (workspaceId: string, id: string, config: AgentGroupConfig, member_ids: string[]) => directoryMutation(apiClient.request<AgentGroupEntry>(`${base}/groups?${scope(workspaceId)}`, { method: 'POST', body: JSON.stringify({ id, ...config, member_ids }) }, true)),
  skills: (workspaceId: string, offset = 0) => apiClient.request<AgentPage<AgentSkill>>(`${base}/skills?${scope(workspaceId)}&limit=100&offset=${offset}`, {}, true),
  skill: (workspaceId: string, id: string) => apiClient.request<AgentSkill>(`${base}/skills/${encodeURIComponent(id)}?${scope(workspaceId)}`, {}, true),
  saveSkill: (workspaceId: string, id: string, markdown: string, revision?: number) => apiClient.request<AgentSkill>(`${base}/skills${revision ? `/${encodeURIComponent(id)}` : ''}?${scope(workspaceId)}`, { method: revision ? 'PUT' : 'POST', body: JSON.stringify({ id, markdown, ...(revision ? { expected_revision: revision } : {}) }) }, true),
  removeSkill: (workspaceId: string, skill: AgentSkill) => apiClient.request<void>(`${base}/skills/${encodeURIComponent(skill.id)}?${scope(workspaceId)}&expected_revision=${skill.revision}`, { method: 'DELETE' }, true),
  group: (workspaceId: string, conversationId: string) => apiClient.request<AgentGroup>(`${base}/conversations/${encodeURIComponent(conversationId)}/group?${scope(workspaceId)}`, {}, true),
  saveGroup: (workspaceId: string, conversationId: string, group: AgentGroup) => directoryMutation(apiClient.request<AgentGroup>(`${base}/conversations/${encodeURIComponent(conversationId)}/group?${scope(workspaceId)}`, { method: 'PUT', body: JSON.stringify({ ...group.config, expected_revision: group.revision }) }, true)),
  pinAnswer: (workspaceId: string, conversationId: string, revision: number, messageId: string, quote?: string, exchangeId?: string, sourceRunId?: string) => directoryMutation(apiClient.request<AgentGroup>(`${base}/conversations/${encodeURIComponent(conversationId)}/whiteboard?${scope(workspaceId)}`, { method: 'POST', body: JSON.stringify({ expected_revision: revision, ...(sourceRunId ? { source_run_id: sourceRunId } : { source_message_id: messageId }), ...(exchangeId ? { source_exchange_id: exchangeId } : {}), ...(quote === undefined ? {} : { quote }) }) }, true)),
  unpinAnswer: (workspaceId: string, conversationId: string, revision: number, entryId: string) => directoryMutation(apiClient.request<AgentGroup>(`${base}/conversations/${encodeURIComponent(conversationId)}/whiteboard/${encodeURIComponent(entryId)}?${scope(workspaceId)}&expected_revision=${revision}`, { method: 'DELETE' }, true)),
  catalog: (workspaceId: string) => apiClient.request<AgentCatalog>(`${base}/catalog?${scope(workspaceId)}`, {}, true),
  list: (workspaceId: string, offset = 0) => apiClient.request<AgentPage<AgentDefinition>>(`${base}?${scope(workspaceId)}&limit=50&offset=${offset}`, {}, true),
  create: (workspaceId: string, id: string, value: AgentWrite) => directoryMutation(apiClient.request<AgentDefinition>(`${base}?${scope(workspaceId)}`, { method: 'POST', body: JSON.stringify({ id, ...value }) }, true)),
  update: (workspaceId: string, id: string, expected_revision: number, value: AgentWrite) => directoryMutation(apiClient.request<AgentDefinition>(`${base}/${encodeURIComponent(id)}?${scope(workspaceId)}`, { method: 'PUT', body: JSON.stringify({ expected_revision, ...value }) }, true)),
  clone: (workspaceId: string, agent: AgentDefinition, id: string, name: string) => directoryMutation(apiClient.request<AgentDefinition>(`${base}/${encodeURIComponent(agent.id)}/clone?${scope(workspaceId)}`, { method: 'POST', body: JSON.stringify({ id, name, expected_revision: agent.current_revision }) }, true)),
  remove: (workspaceId: string, agent: AgentDefinition) => directoryMutation(apiClient.request<void>(`${base}/${encodeURIComponent(agent.id)}?${scope(workspaceId)}&expected_revision=${agent.current_revision}`, { method: 'DELETE' }, true)),
  revisions: (workspaceId: string, id: string, offset = 0) => apiClient.request<AgentPage<AgentRevision>>(`${base}/${encodeURIComponent(id)}/revisions?${scope(workspaceId)}&limit=20&offset=${offset}`, {}, true),
  members: (workspaceId: string, conversationId: string, offset = 0, includeRemoved = false) => apiClient.request<AgentPage<AgentMember>>(`${base}/conversations/${encodeURIComponent(conversationId)}/members?${scope(workspaceId)}&limit=50&offset=${offset}&include_removed=${includeRemoved}`, {}, true),
  invite: (workspaceId: string, conversationId: string, agent_id: string) => apiClient.request<AgentMember>(`${base}/conversations/${encodeURIComponent(conversationId)}/members?${scope(workspaceId)}`, { method: 'POST', body: JSON.stringify({ agent_id }) }, true),
  setMembership: (workspaceId: string, conversationId: string, member: AgentMember, status: AgentMember['status']) => apiClient.request<AgentMember>(`${base}/conversations/${encodeURIComponent(conversationId)}/members/${encodeURIComponent(member.agent_id)}?${scope(workspaceId)}`, { method: 'PUT', body: JSON.stringify({ status, expected_version: member.version }) }, true),
};
