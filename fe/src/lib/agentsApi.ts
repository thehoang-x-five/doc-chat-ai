import { apiClient } from './api';

export type AgentIcon = 'bot' | 'book' | 'search' | 'graduation-cap' | 'shield';
export interface AgentConfig {
  capability: string;
  instructions: string;
  model: string | null;
  temperature: number;
  max_output_tokens: number;
  tool_ids: string[];
}
export interface AgentWrite {
  name: string;
  description: string;
  icon: AgentIcon;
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
  features: { management: boolean; direct_dispatch: boolean; conversation_membership: boolean };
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
  status: 'active' | 'removed';
  version: number;
  agent_status: 'enabled' | 'disabled' | 'deleted';
  added_at: string;
  updated_at: string;
}
export type AgentPage<T> = { items: T[]; total: number };
const scope = (workspaceId: string) => new URLSearchParams({ workspace_id: workspaceId });
const base = '/api/v1/agents';

export const agentsApi = {
  catalog: (workspaceId: string) => apiClient.request<AgentCatalog>(`${base}/catalog?${scope(workspaceId)}`, {}, true),
  list: (workspaceId: string, offset = 0) => apiClient.request<AgentPage<AgentDefinition>>(`${base}?${scope(workspaceId)}&limit=50&offset=${offset}`, {}, true),
  create: (workspaceId: string, id: string, value: AgentWrite) => apiClient.request<AgentDefinition>(`${base}?${scope(workspaceId)}`, { method: 'POST', body: JSON.stringify({ id, ...value }) }, true),
  update: (workspaceId: string, id: string, expected_revision: number, value: AgentWrite) => apiClient.request<AgentDefinition>(`${base}/${encodeURIComponent(id)}?${scope(workspaceId)}`, { method: 'PUT', body: JSON.stringify({ expected_revision, ...value }) }, true),
  clone: (workspaceId: string, agent: AgentDefinition, id: string, name: string) => apiClient.request<AgentDefinition>(`${base}/${encodeURIComponent(agent.id)}/clone?${scope(workspaceId)}`, { method: 'POST', body: JSON.stringify({ id, name, expected_revision: agent.current_revision }) }, true),
  remove: (workspaceId: string, agent: AgentDefinition) => apiClient.request<void>(`${base}/${encodeURIComponent(agent.id)}?${scope(workspaceId)}&expected_revision=${agent.current_revision}`, { method: 'DELETE' }, true),
  revisions: (workspaceId: string, id: string, offset = 0) => apiClient.request<AgentPage<AgentRevision>>(`${base}/${encodeURIComponent(id)}/revisions?${scope(workspaceId)}&limit=20&offset=${offset}`, {}, true),
  members: (workspaceId: string, conversationId: string) => apiClient.request<AgentPage<AgentMember>>(`${base}/conversations/${encodeURIComponent(conversationId)}/members?${scope(workspaceId)}`, {}, true),
  invite: (workspaceId: string, conversationId: string, agent_id: string) => apiClient.request<AgentMember>(`${base}/conversations/${encodeURIComponent(conversationId)}/members?${scope(workspaceId)}`, { method: 'POST', body: JSON.stringify({ agent_id }) }, true),
  setMembership: (workspaceId: string, conversationId: string, member: AgentMember, status: AgentMember['status']) => apiClient.request<AgentMember>(`${base}/conversations/${encodeURIComponent(conversationId)}/members/${encodeURIComponent(member.agent_id)}?${scope(workspaceId)}`, { method: 'PUT', body: JSON.stringify({ status, expected_version: member.version }) }, true),
};
