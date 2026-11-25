import { useCallback, useEffect, useRef, useState } from 'react';
import { Brain, LayoutList, Loader2, Pin, RefreshCw, Save, Settings2, Trash2, Users, X } from 'lucide-react';
import { AgentAvatar } from './AgentAvatar';
import { AgentAppearanceEditor } from './AgentAppearanceEditor';
import { agentsApi, type AgentCatalog, type AgentDefinition, type AgentGroup, type AgentMember } from '@/lib/agentsApi';
import { useI18n } from '@/lib/i18n';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { AgentResources } from './AgentResources';
import { AgentMultiSelect } from './AgentMultiSelect';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import { isResourceUnavailable } from '@/lib/resourceAccess';
import { AgentMemoryPanel } from './AgentMemoryPanel';
import { useQuery } from '@tanstack/react-query';
import { useAuth } from '@/lib/auth';
import { apiClient } from '@/lib/api';
import type { ContextUsage } from '@/lib/api';
import { ContextUsageSummary } from './ContextUsageSummary';

export function AgentGroupPanel({ workspaceId, conversationId, onClose, disabled, onSaved, savedGroup, memoryRequest, contextUsage, currentQuery }: {
  workspaceId: string; conversationId: string | null; onClose: () => void; disabled: boolean;
  onSaved?: (group: AgentGroup) => void;
  savedGroup?: AgentGroup;
  memoryRequest?: string | null;
  contextUsage?: ContextUsage;
  currentQuery?: string;
}) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const { documents } = useWorkspace();
  const { user } = useAuth();
  const access = useQuery({ queryKey: ['agent-write-access', user?.id, workspaceId], queryFn: () => apiClient.getWorkspaceMembers(workspaceId), enabled: Boolean(user) });
  const role = access.data?.find(member => member.userId === user?.id)?.role;
  const canWrite = role === 'OWNER' || role === 'EDITOR';
  const [group, setGroup] = useState<AgentGroup | null>(null);
  const [catalog, setCatalog] = useState<AgentCatalog | null>(null);
  const [agents, setAgents] = useState<AgentDefinition[]>([]);
  const [members, setMembers] = useState<AgentMember[]>([]);
  const [busy, setBusy] = useState(false);
  const [dirty, setDirty] = useState(false);
  const [error, setError] = useState('');
  const [editing, setEditing] = useState(false);
  const [overviewTab, setOverviewTab] = useState<'overview' | 'members'>('overview');
  const [memoryOpen, setMemoryOpen] = useState(Boolean(memoryRequest));
  const [memoryVisited, setMemoryVisited] = useState(Boolean(memoryRequest));
  useEffect(() => { if (memoryOpen) setMemoryVisited(true); }, [memoryOpen]);
  useEffect(() => { if (memoryRequest) { setMemoryOpen(true); setEditing(false); } }, [memoryRequest]);
  const generation = useRef(0);
  useEffect(() => () => { generation.current++; }, []);
  const handleError = useCallback((cause: unknown) => {
    setError(cause instanceof Error ? cause.message : String(cause));
    if (isResourceUnavailable(cause)) { setGroup(null); setCatalog(null); setAgents([]); setMembers([]); setDirty(false); }
  }, []);
  const load = useCallback(async () => {
    if (!conversationId) return;
    const ticket = ++generation.current;
    setBusy(true); setError('');
    try {
      const saved = await agentsApi.group(workspaceId, conversationId);
      const definitions = await agentsApi.catalog(workspaceId);
      const all: AgentDefinition[] = [];
      for (let offset = 0; ; offset += 50) {
        const page = await agentsApi.list(workspaceId, offset);
        all.push(...page.items);
        if (all.length >= page.total || page.items.length === 0) break;
      }
      const joined = await agentsApi.members(workspaceId, conversationId, 0, true);
      if (ticket !== generation.current) return;
      setGroup(saved); setCatalog(definitions); setAgents(all); setMembers(joined.items); setDirty(false);
      setEditing(saved.revision === 0);
    } catch (cause) { if (ticket === generation.current) handleError(cause); }
    finally { if (ticket === generation.current) setBusy(false); }
  }, [workspaceId, conversationId, handleError]);
  useEffect(() => { void load(); }, [load]);
  useEffect(() => {
    if (savedGroup && group && savedGroup.revision > group.revision && !dirty && !busy) setGroup(savedGroup);
  }, [savedGroup, group, dirty, busy]);
  async function membership(agent: AgentDefinition) {
    if (!conversationId) return;
    const ticket = ++generation.current;
    setBusy(true); setError('');
    try {
      const old = members.find(item => item.agent_id === agent.id);
      const saved = old ? await agentsApi.setMembership(workspaceId, conversationId, old, old.status === 'active' ? 'removed' : 'active') : await agentsApi.invite(workspaceId, conversationId, agent.id);
      if (ticket === generation.current) {
        setMembers(previous => [...previous.filter(item => item.agent_id !== saved.agent_id), saved]);
        if (saved.status === 'removed') {
          const assignments = { ...group?.config.member_instructions };
          if (saved.agent_id in assignments) { delete assignments[saved.agent_id]; change({ member_instructions: assignments }); }
        }
      }
    } catch (cause) { if (ticket === generation.current) handleError(cause); }
    finally { if (ticket === generation.current) setBusy(false); }
  }
  const change = (patch: Partial<AgentGroup['config']>) => { setGroup(old => old ? { ...old, config: { ...old.config, ...patch } } : old); setDirty(true); };
  async function unpin(entryId: string) {
    if (!group || !conversationId || dirty || busy || disabled) return;
    const ticket = ++generation.current;
    setBusy(true); setError('');
    try {
      const saved = await agentsApi.unpinAnswer(workspaceId, conversationId, group.revision, entryId);
      if (ticket === generation.current) { setGroup(saved); onSaved?.(saved); }
    } catch (cause) { if (ticket === generation.current) handleError(cause); }
    finally { if (ticket === generation.current) setBusy(false); }
  }
  async function save() {
    if (!group || !conversationId) return;
    const ticket = ++generation.current;
    setBusy(true); setError('');
    try {
      const saved = await agentsApi.saveGroup(workspaceId, conversationId, group);
      if (ticket === generation.current) { setGroup(saved); setDirty(false); onSaved?.(saved); }
    } catch (cause) { if (ticket === generation.current) handleError(cause); }
    finally { if (ticket === generation.current) setBusy(false); }
  }
  const activeAgents = agents.filter(agent => members.some(member => member.agent_id === agent.id && member.status === 'active'));
  const locked = disabled || busy || !canWrite;
  const views = [
    { id: 'overview', label: vi ? 'Tổng quan' : 'Overview', icon: LayoutList },
    { id: 'members', label: vi ? 'Thành viên' : 'Members', icon: Users },
    { id: 'settings', label: vi ? 'Cấu hình' : 'Configuration', icon: Settings2 },
    { id: 'memory', label: vi ? 'Bộ nhớ' : 'Memory', icon: Brain },
  ] as const;
  const currentView = memoryOpen ? 'memory' : editing ? 'settings' : overviewTab;
  const selectView = (view: typeof views[number]['id']) => {
    setMemoryOpen(view === 'memory'); setEditing(view === 'settings');
    if (view === 'overview' || view === 'members') setOverviewTab(view);
  };
  return <div className="chat-details-surface agent-group-profile" data-chat-panel="group">
    <header className="reader-toolbar chat-panel-header">
      <Users size={16} className="shrink-0" /><h3 title={group?.config.name}>{group?.config.name || (vi ? 'Hồ sơ nhóm' : 'Group profile')}</h3>
      <nav className="agent-profile-tools" role="tablist" aria-label={vi ? 'Hồ sơ nhóm' : 'Group profile'}>{views.map(view => <button key={view.id} type="button" role="tab" aria-selected={currentView === view.id} aria-controls="group-profile-content" className="workspace-icon-button" data-group-view={view.id} data-group-settings={view.id === 'settings' ? true : undefined} data-group-reviewed-memory={view.id === 'memory' ? true : undefined} disabled={!group} onClick={() => selectView(view.id)} title={view.label} aria-label={view.label}><view.icon size={15} /></button>)}</nav>
      <button type="button" className="workspace-icon-button" disabled={busy || dirty} onClick={() => void load()} title={vi ? 'Tải lại nhóm' : 'Reload group'} aria-label={vi ? 'Tải lại nhóm' : 'Reload group'}><RefreshCw size={14} /></button>
      <button type="button" className="workspace-icon-button" onClick={onClose} title={vi ? 'Đóng' : 'Close'} aria-label={vi ? 'Đóng' : 'Close'}><X size={16} /></button>
    </header>
    <div id="group-profile-content" role="tabpanel" aria-label={views.find(view => view.id === currentView)?.label} className="agent-group-content">
      {error && <p role="alert" className="break-words text-xs text-destructive">{error}</p>}
      {busy && !group && <div role="status" className="flex justify-center py-8"><Loader2 size={16} className="animate-spin" /></div>}
      {!conversationId && <p className="text-xs text-muted-foreground">{vi ? 'Chưa có hội thoại nhóm.' : 'No group conversation yet.'}</p>}
      {group && memoryVisited && conversationId && <div hidden={currentView !== 'memory'}><AgentMemoryPanel key={workspaceId + ':' + conversationId} workspaceId={workspaceId} targetId={conversationId} scope="group" reviewRequest={memoryRequest} canWrite={canWrite && !disabled} conversationId={conversationId} currentQuery={currentQuery} contextUsage={contextUsage} /></div>}
      {group && currentView === 'overview' && <div data-group-overview className="space-y-5">
        <section className="flex min-w-0 items-start gap-3"><AgentAvatar agent={{ id: conversationId || 'group', name: group.config.name, appearance: group.config.appearance }} size={36} /><div className="min-w-0 flex-1"><h4 className="break-words text-sm font-medium">{group.config.name || (vi ? 'Nhóm Agent' : 'Agent group')}</h4>{group.config.description && <p className="mt-1 break-words text-xs leading-relaxed text-muted-foreground">{group.config.description}</p>}<p className="mt-2 flex items-center gap-1.5 text-[11px] text-muted-foreground"><span className={group.config.enabled ? 'h-1.5 w-1.5 rounded-full bg-emerald-500' : 'h-1.5 w-1.5 rounded-full bg-muted-foreground'} />{group.config.enabled ? (vi ? 'Đang bật' : 'Enabled') : (vi ? 'Đã tắt' : 'Disabled')} · {activeAgents.length} {vi ? 'thành viên' : 'members'}</p></div></section>
        <section><h4 className="agent-config-section-title">{vi ? 'Thành viên' : 'Members'}</h4><div className="mt-2 divide-y divide-border">{activeAgents.map(agent => <div key={agent.id} data-group-profile-member className="flex min-w-0 items-center gap-2 py-2"><AgentAvatar agent={agent} size={26} /><span className="min-w-0 flex-1 truncate text-xs" title={agent.name}>{agent.name}</span>{agent.id === group.config.coordinator_id && <span className="shrink-0 text-[11px] text-primary">{vi ? 'Trưởng nhóm' : 'Lead'}</span>}</div>)}</div></section>
        <section className="space-y-2" data-group-whiteboard><h4 className="flex items-center gap-2 text-xs text-muted-foreground"><Pin size={13} />{vi ? 'Đã ghim' : 'Pinned'} · {group.config.whiteboard?.length || 0}</h4>
          {group.config.whiteboard?.map(entry => <article key={entry.id} data-group-pin={entry.id} className="border-b border-border py-2"><div className="flex min-w-0 items-center gap-2"><span className="min-w-0 flex-1 truncate text-xs">{entry.author_name}</span><button type="button" className="workspace-icon-button shrink-0" disabled={locked || dirty} onClick={() => void unpin(entry.id)} data-group-unpin={entry.id} title={vi ? 'Bỏ ghim' : 'Unpin'} aria-label={vi ? 'Bỏ ghim' : 'Unpin'}><Trash2 size={13} /></button></div><p className="max-h-40 overflow-y-auto whitespace-pre-wrap break-words text-xs leading-relaxed [overflow-wrap:anywhere]">{entry.quote}</p><span className="mt-1 block text-[11px] text-muted-foreground">{vi ? 'Ngữ cảnh nhóm · Chưa kiểm chứng' : 'Group context · Unverified'}</span></article>)}
          {!group.config.whiteboard?.length && <p className="text-xs text-muted-foreground">{vi ? 'Chưa có nội dung ghim.' : 'No pinned content.'}</p>}
        </section>
        <section className="space-y-2"><h4 className="agent-config-section-title">{vi ? 'Tài nguyên chung' : 'Shared resources'}</h4><dl className="agent-setup-review"><dt>{vi ? 'Học liệu' : 'Sources'}</dt><dd>{group.config.document_ids.length}</dd><dt>{vi ? 'Kỹ năng' : 'Skills'}</dt><dd>{group.config.skill_ids.length}</dd></dl>{group.config.document_ids.map(id => <p key={id} className="truncate text-xs text-muted-foreground" title={documents.find(doc => doc.id === id)?.title}>{documents.find(doc => doc.id === id)?.title || id}</p>)}</section>
        <ContextUsageSummary usage={contextUsage} vi={vi} />
      </div>}
      {group && currentView === 'members' && <div className="space-y-4">
        <AgentMultiSelect label={(vi ? 'Thành viên' : 'Members') + ' · ' + activeAgents.length + '/8'} max={8} disabled={locked} value={activeAgents.map(agent => agent.id)} emptyLabel={vi ? 'Chọn Agent' : 'Select Agents'} options={agents.filter(agent => agent.status === 'enabled').map(agent => ({ id: agent.id, label: agent.name, description: agent.description }))} onChange={next => { const id = [...next, ...activeAgents.map(agent => agent.id)].find(id => next.includes(id) !== activeAgents.some(agent => agent.id === id)); const agent = agents.find(item => item.id === id); if (agent) void membership(agent); }} />
        <div className="space-y-1"><label id="group-leader-label" className="text-xs">{vi ? 'Trưởng nhóm' : 'Team lead'}</label><Select disabled={locked} value={group.config.coordinator_id ?? ''} onValueChange={value => change({ coordinator_id: value })}><SelectTrigger data-group-coordinator aria-labelledby="group-leader-label"><SelectValue placeholder={vi ? 'Chọn trưởng nhóm' : 'Select lead'} /></SelectTrigger><SelectContent>{activeAgents.filter(agent => ['CoordinatorAgent', 'AssistantAgent'].includes(agent.config.capability)).map(agent => <SelectItem key={agent.id} value={agent.id}>{agent.name}</SelectItem>)}</SelectContent></Select></div>
        <section data-group-assignments className="divide-y divide-border">{activeAgents.map(agent => <div key={agent.id} className="py-3"><div className="mb-2 flex items-center gap-2"><AgentAvatar agent={agent} size={26} /><span className="min-w-0 truncate text-xs">{agent.name}</span></div><textarea aria-label={(vi ? 'Phân công cho ' : 'Assignment for ') + agent.name} data-group-assignment={agent.id} rows={2} maxLength={3000} disabled={locked} value={group.config.member_instructions?.[agent.id] || ''} onChange={event => { const instructions = { ...group.config.member_instructions }; if (event.target.value.trim()) instructions[agent.id] = event.target.value; else delete instructions[agent.id]; change({ member_instructions: instructions }); }} className="agent-field w-full" /></div>)}
          {Object.keys(group.config.member_instructions || {}).filter(id => !activeAgents.some(agent => agent.id === id)).map(id => <div key={id} className="flex min-w-0 items-center gap-2 py-2 text-xs text-muted-foreground"><span className="min-w-0 flex-1 truncate">{vi ? 'Phân công cũ' : 'Stale assignment'}</span><button type="button" className="workspace-icon-button" disabled={locked} title={vi ? 'Xóa phân công cũ' : 'Remove stale assignment'} aria-label={vi ? 'Xóa phân công cũ' : 'Remove stale assignment'} onClick={() => { const instructions = { ...group.config.member_instructions }; delete instructions[id]; change({ member_instructions: instructions }); }}><Trash2 size={13} /></button></div>)}
        </section>
      </div>}
      {group && currentView === 'settings' && <fieldset disabled={locked} className="min-w-0 space-y-4">
        <AgentAppearanceEditor agent={{ id: conversationId || 'group', name: group.config.name, appearance: group.config.appearance }} vi={vi} disabled={locked} onChange={appearance => change({ appearance })} />
        <label className="block space-y-1 text-xs">{vi ? 'Tên nhóm' : 'Group name'}<input data-group-edit-name maxLength={100} value={group.config.name || ''} onChange={event => change({ name: event.target.value })} className="agent-field w-full" /></label>
        <label className="block space-y-1 text-xs">{vi ? 'Mục đích' : 'Purpose'}<textarea maxLength={1000} rows={3} value={group.config.description || ''} onChange={event => change({ description: event.target.value })} className="agent-field w-full" /></label>
        <label className="flex items-center justify-between gap-2 text-xs">{vi ? 'Cộng tác nhóm' : 'Collaboration'}<input data-group-enabled type="checkbox" checked={group.config.enabled} onChange={event => change({ enabled: event.target.checked })} /></label>
        <label className="block space-y-1 text-xs">{vi ? 'Số lần gọi Agent tối đa / lượt' : 'Maximum peer calls / turn'}<input type="number" min={1} max={4} value={group.config.max_rounds} onChange={event => change({ max_rounds: Number(event.target.value) })} className="agent-field w-full" /></label>
        <section className="border-t border-border pt-4"><AgentResources catalog={catalog} value={group.config} onChange={change} disabled={locked} /></section>
      </fieldset>}
    </div>
    {group && dirty && <footer className="agent-group-footer"><span className="min-w-0 flex-1 text-xs text-muted-foreground">{vi ? 'Chưa lưu' : 'Unsaved'}</span><button type="button" className="inline-flex items-center gap-2 rounded-md bg-primary px-3 py-1.5 text-xs text-primary-foreground disabled:opacity-50" disabled={locked} data-group-save onClick={() => void save()}>{busy ? <Loader2 size={14} className="animate-spin" /> : <Save size={14} />}{vi ? 'Lưu thay đổi' : 'Save changes'}</button></footer>}
  </div>;
}
