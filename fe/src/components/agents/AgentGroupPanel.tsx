import { useCallback, useEffect, useRef, useState } from 'react';
import { Brain, Check, ChevronLeft, Loader2, Pin, Plus, RefreshCw, Save, Settings2, Trash2, Users, X } from 'lucide-react';
import { AgentAvatar } from './AgentAvatar';
import { AgentAppearanceEditor } from './AgentAppearanceEditor';
import { Link } from 'react-router-dom';
import { agentsApi, type AgentCatalog, type AgentDefinition, type AgentGroup, type AgentMember } from '@/lib/agentsApi';
import { useI18n } from '@/lib/i18n';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { AgentResources } from './AgentResources';
import { AgentFiles } from './AgentFileDownload';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import { isResourceUnavailable } from '@/lib/resourceAccess';
import { AgentMemoryPanel } from './AgentMemoryPanel';
import { useQuery } from '@tanstack/react-query';
import { useAuth } from '@/lib/auth';
import { apiClient } from '@/lib/api';

export function AgentGroupPanel({ workspaceId, conversationId, onClose, disabled, onSaved, savedGroup, memoryRequest }: {
  workspaceId: string; conversationId: string | null; onClose: () => void; disabled: boolean;
  onSaved?: (group: AgentGroup) => void;
  savedGroup?: AgentGroup;
  memoryRequest?: string | null;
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
  const [memoryOpen, setMemoryOpen] = useState(Boolean(memoryRequest));
  useEffect(() => { if (memoryRequest) { setMemoryOpen(true); setEditing(false); } }, [memoryRequest]);
  const [filesRevision, setFilesRevision] = useState(0);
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
      setFilesRevision(value => value + 1);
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
  const roles: Record<string, string> = vi ? { AssistantAgent: 'Trợ lý độc lập', CoordinatorAgent: 'Điều phối', MultimodalEvidenceAgent: 'Phân tích học liệu', LearningDecisionAgent: 'Kế hoạch học tập', CriticVerificationAgent: 'Kiểm chứng' } : { AssistantAgent: 'Independent assistant', CoordinatorAgent: 'Coordinator', MultimodalEvidenceAgent: 'Evidence', LearningDecisionAgent: 'Learning decisions', CriticVerificationAgent: 'Verification' };
  return <div className="chat-details-surface" data-chat-panel="group">
    <header className="reader-toolbar chat-panel-header"><Users size={16} /><h3>{vi ? 'Hồ sơ nhóm' : 'Group profile'}</h3>
      {group && <><button type="button" className={`workspace-icon-button ${memoryOpen ? 'text-primary' : ''}`} data-group-reviewed-memory aria-pressed={memoryOpen} aria-label={vi ? 'Bộ nhớ đã duyệt của nhóm' : 'Reviewed group memory'} title={vi ? 'Bộ nhớ đã duyệt của nhóm' : 'Reviewed group memory'} onClick={() => { setMemoryOpen(value => !value); setEditing(false); }}><Brain size={15} /></button><button className="workspace-icon-button" data-group-settings aria-pressed={editing} aria-label={vi ? 'Cấu hình nhóm' : 'Group settings'} title={vi ? 'Cấu hình nhóm' : 'Group settings'} onClick={() => { setEditing(value => !value); setMemoryOpen(false); }}>{editing ? <ChevronLeft size={15} /> : <Settings2 size={15} />}</button></>}
      <button className="workspace-icon-button" disabled={busy || dirty} aria-label={vi ? 'Tải lại nhóm' : 'Reload group'} title={vi ? 'Tải lại nhóm' : 'Reload group'} onClick={() => void load()}><RefreshCw size={15} /></button>
      <button className="workspace-icon-button" disabled={disabled || busy || !dirty} aria-label={vi ? 'Lưu cấu hình nhóm' : 'Save group'} title={vi ? 'Lưu cấu hình nhóm' : 'Save group'} onClick={() => void save()}><Save size={15} /></button>
      <button className="workspace-icon-button" onClick={onClose} aria-label={vi ? 'Đóng' : 'Close'} title={vi ? 'Đóng' : 'Close'}><X size={16} /></button>
    </header>
    <div className="flex-1 min-h-0 overflow-y-auto p-4 space-y-4">
      {!conversationId && <p className="text-sm text-muted-foreground">{vi ? 'Tạo hội thoại trước khi cấu hình nhóm.' : 'Create a conversation before configuring its group.'}</p>}
      {error && <p role="alert" className="break-words text-xs text-destructive">{error}</p>}
      {busy && <Loader2 size={16} className="animate-spin" />}
      {group && memoryOpen && conversationId && <AgentMemoryPanel key={`${workspaceId}:${conversationId}`} workspaceId={workspaceId} targetId={conversationId} scope="group" reviewRequest={memoryRequest} canWrite={canWrite && !disabled} />}
      {group && !editing && !memoryOpen && <div data-group-overview className="space-y-5">
        <AgentAvatar agent={{ id: conversationId || 'group', name: group.config.name || (vi ? 'Nhóm Agent' : 'Agent group'), appearance: group.config.appearance }} size={40} />
        {conversationId && <AgentFiles key={`${conversationId}:${filesRevision}`} workspaceId={workspaceId} conversationId={conversationId} />}
        <section className="space-y-2">
          <h4 className="break-words text-sm font-normal">{group.config.name || (vi ? 'Nhóm Agent' : 'Agent group')}</h4>
          {group.config.description && <p className="break-words text-xs leading-relaxed text-muted-foreground">{group.config.description}</p>}
          <span className={`inline-flex items-center gap-1.5 text-xs ${group.config.enabled ? 'text-primary' : 'text-muted-foreground'}`}><span className="h-1.5 w-1.5 rounded-full bg-current" />{group.config.enabled ? (vi ? 'Cộng tác đang bật' : 'Collaboration enabled') : (vi ? 'Cộng tác đang tắt' : 'Collaboration disabled')}</span>
        </section>
        <section className="space-y-2"><h4 className="text-xs font-normal text-muted-foreground">{vi ? 'Thành viên' : 'Members'} · {activeAgents.length}</h4>
          {activeAgents.map(agent => <div key={agent.id} data-group-profile-member className="flex min-w-0 items-center gap-3 rounded-md border border-border p-3">
            <AgentAvatar agent={agent} /><div className="min-w-0 flex-1"><p className="break-words text-sm">{agent.name}</p><p className="text-xs text-muted-foreground">{roles[agent.config.capability]}{agent.id === group.config.coordinator_id ? (vi ? ' · Trưởng nhóm' : ' · Lead') : ''}</p></div>
          </div>)}
        </section>
        <section className="space-y-2" data-group-whiteboard>
          <h4 className="flex items-center gap-2 text-xs font-normal text-muted-foreground"><Pin size={13} />{vi ? 'Câu trả lời đã ghim' : 'Pinned answers'} · {group.config.whiteboard?.length || 0}</h4>
          {group.config.whiteboard?.map(entry => <article key={entry.id} data-group-pin={entry.id} className="min-w-0 space-y-2 rounded-md border border-border p-3">
            <div className="flex min-w-0 items-center gap-2"><span className="min-w-0 flex-1 truncate text-xs" title={entry.author_name}>{entry.author_name}</span><time className="shrink-0 text-[11px] text-muted-foreground" dateTime={entry.pinned_at}>{new Date(entry.pinned_at).toLocaleDateString(vi ? 'vi-VN' : 'en-US')}</time><button type="button" className="workspace-icon-button shrink-0" disabled={disabled || busy || dirty} onClick={() => void unpin(entry.id)} data-group-unpin={entry.id} title={vi ? 'Bỏ ghim' : 'Unpin'} aria-label={vi ? 'Bỏ ghim' : 'Unpin'}><Trash2 size={13} /></button></div>
            <p className="max-h-48 overflow-y-auto whitespace-pre-wrap break-words text-xs leading-relaxed [overflow-wrap:anywhere]">{entry.quote}</p>
            <span className="block text-[11px] text-muted-foreground">{vi ? 'Ngữ cảnh nhóm · Chưa kiểm chứng' : 'Group context · Unverified'}</span>
          </article>)}
          {!group.config.whiteboard?.length && <p className="py-1 text-xs text-muted-foreground">{vi ? 'Chưa có câu trả lời được ghim.' : 'No pinned answers.'}</p>}
        </section>
        <section className="space-y-3"><h4 className="text-xs font-normal text-muted-foreground">{vi ? 'Tài nguyên chung' : 'Shared resources'}</h4>
          <details className="text-xs"><summary className="cursor-pointer py-1">{vi ? 'Kỹ năng' : 'Skills'} · {group.config.skill_ids.length}</summary><ul className="mt-2 space-y-2 pl-3 text-muted-foreground">{group.config.skill_ids.map(id => <li key={id} className="break-words">{catalog?.skills.find(skill => skill.id === id)?.name || id}</li>)}</ul></details>
          <details className="text-xs"><summary className="cursor-pointer py-1">{vi ? 'Học liệu nhóm' : 'Group documents'} · {group.config.document_ids.length}</summary><ul className="mt-2 space-y-2 pl-3 text-muted-foreground">{group.config.document_ids.map(id => <li key={id} className="break-words">{documents.find(doc => doc.id === id)?.title || id}</li>)}</ul></details>
          <details className="text-xs"><summary className="cursor-pointer py-1">{vi ? 'Bộ nhớ nhóm' : 'Group memory'} · {group.config.memory.length}</summary><ul className="mt-2 space-y-2 pl-3 text-muted-foreground">{group.config.memory.map((text, index) => <li key={index} className="break-words whitespace-pre-wrap">{text}</li>)}</ul></details>
        </section>
      </div>}
      {group && editing && <>
        <AgentAppearanceEditor agent={{ id: conversationId || 'group', name: group.config.name || (vi ? 'Nhóm Agent' : 'Agent group'), appearance: group.config.appearance }} vi={vi} disabled={disabled || busy} onChange={appearance => change({ appearance })} />
        <label className="block space-y-1 text-xs text-muted-foreground">{vi ? 'Tên nhóm' : 'Group name'}<input data-group-edit-name maxLength={100} value={group.config.name || ''} disabled={disabled || busy} onChange={event => change({ name: event.target.value })} className="w-full rounded-md border border-border bg-background p-2 text-sm text-foreground" /></label>
        <label className="block space-y-1 text-xs text-muted-foreground">{vi ? 'Mục đích nhóm' : 'Group purpose'}<textarea maxLength={1000} rows={2} value={group.config.description || ''} disabled={disabled || busy} onChange={event => change({ description: event.target.value })} className="w-full rounded-md border border-border bg-background p-2 text-sm text-foreground" /></label>
        <label className="flex items-center justify-between gap-2 text-sm">{vi ? 'Cộng tác nhóm' : 'Group collaboration'}<input data-group-enabled type="checkbox" checked={group.config.enabled} disabled={disabled || busy} onChange={event => change({ enabled: event.target.checked })} /></label>
        <div className="space-y-2"><h4 className="text-xs font-normal text-muted-foreground">{vi ? 'Thành viên' : 'Members'} · {members.filter(m => m.status === 'active').length}/8</h4>
          {agents.map(agent => { const active = members.some(m => m.agent_id === agent.id && m.status === 'active'); return <div key={agent.id} className="flex items-center gap-2 rounded-md border border-border p-2 text-sm"><span className="min-w-0 flex-1 break-words">{agent.name}</span>{active && <Check size={13} className="text-primary" />}<button className="workspace-icon-button" disabled={disabled || busy || agent.status !== 'enabled'} title={`${active ? (vi ? 'Gỡ' : 'Remove') : (vi ? 'Mời' : 'Invite')} ${agent.name}`} aria-label={`${active ? (vi ? 'Gỡ' : 'Remove') : (vi ? 'Mời' : 'Invite')} ${agent.name}`} onClick={() => void membership(agent)}>{active ? <X size={14} /> : <Plus size={14} />}</button></div>; })}
          <details data-group-assignments className="text-xs"><summary className="cursor-pointer py-2 text-muted-foreground">{vi ? 'Phân công trong nhóm' : 'Group assignments'}</summary><div className="mt-2 space-y-3">
            {activeAgents.map(agent => <label key={agent.id} className="block space-y-1 text-xs text-muted-foreground">{agent.name}<textarea data-group-assignment={agent.id} rows={3} maxLength={3000} disabled={disabled || busy} value={group.config.member_instructions?.[agent.id] || ''} onChange={event => { const instructions = { ...group.config.member_instructions }; if (event.target.value.trim()) instructions[agent.id] = event.target.value; else delete instructions[agent.id]; change({ member_instructions: instructions }); }} className="w-full resize-y rounded-md border border-border bg-background p-2 text-sm text-foreground" /></label>)}
            {Object.keys(group.config.member_instructions || {}).filter(id => !activeAgents.some(agent => agent.id === id)).map(id => <div key={id} className="flex min-w-0 items-center gap-2 text-xs text-muted-foreground"><span className="min-w-0 flex-1 break-all">{vi ? 'Thành viên không còn hoạt động' : 'Inactive member'} · {id}</span><button type="button" className="workspace-icon-button" disabled={disabled || busy} aria-label={vi ? 'Xóa phân công cũ' : 'Remove stale assignment'} title={vi ? 'Xóa phân công cũ' : 'Remove stale assignment'} onClick={() => { const instructions = { ...group.config.member_instructions }; delete instructions[id]; change({ member_instructions: instructions }); }}><Trash2 size={13} /></button></div>)}
          </div></details>
          <Link className="inline-block text-xs text-muted-foreground" to="/agents">{vi ? 'Quản lý Agent riêng' : 'Manage personal Agents'}</Link>
        </div>
        <div className="space-y-1"><label id="group-leader-label" className="text-xs text-muted-foreground">{vi ? 'Agent điều phối' : 'Coordinator'}</label><Select disabled={disabled || busy} value={group.config.coordinator_id ?? ''} onValueChange={value => change({ coordinator_id: value })}><SelectTrigger data-group-coordinator aria-labelledby="group-leader-label"><SelectValue placeholder={vi ? 'Chọn điều phối' : 'Select coordinator'} /></SelectTrigger><SelectContent>{agents.filter(a => ['CoordinatorAgent', 'AssistantAgent'].includes(a.config.capability) && members.some(m => m.agent_id === a.id && m.status === 'active')).map(a => <SelectItem key={a.id} value={a.id}>{a.name}</SelectItem>)}</SelectContent></Select></div>
        <details className="text-xs text-muted-foreground"><summary className="cursor-pointer py-2">{vi ? 'Nâng cao' : 'Advanced'}</summary><label className="block space-y-1" title={vi ? 'Giới hạn tổng số lần gọi Agent khác trong một yêu cầu để chống lặp; không phải số Agent bắt buộc tham gia.' : 'Caps total peer calls per request to prevent loops; not a required number of participants.'}>{vi ? 'Số lần gọi Agent tối đa / yêu cầu' : 'Maximum peer calls / request'}<input type="number" min={1} max={4} disabled={disabled || busy} value={group.config.max_rounds} onChange={event => change({ max_rounds: Number(event.target.value) })} className="w-full rounded-md border border-border bg-background p-2 text-sm text-foreground" /></label></details>
        <AgentResources catalog={catalog} value={group.config} onChange={change} disabled={disabled || busy} />
        <p className="text-xs text-muted-foreground">{vi ? 'Chỉ bộ nhớ và học liệu được chia sẻ tại đây thuộc ngữ cảnh nhóm. Bộ nhớ riêng của Agent không tự chia sẻ.' : 'Only memory and documents shared here belong to the group context. Private Agent memory is not shared automatically.'}</p>
      </>}
    </div>
  </div>;
}
