import { useEffect, useRef, useState } from 'react';
import { Bot, Check, ChevronDown, Loader2, Plus, RefreshCw, Search, UserRound, X } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { agentsApi, type AgentCatalog, type AgentDefinition, type AgentGroupEntry, type AgentMember } from '@/lib/agentsApi';
import { useI18n } from '@/lib/i18n';
import { AgentAvatar } from './AgentAvatar';

export function ChatAgentPicker({ workspaceId, conversationId, selected, onSelect, disabled, mention, onMentionClose, groupEnabled = false, onPendingChange, placement = 'header', active = true }: {
  workspaceId: string; conversationId: string | null; selected: AgentDefinition | null;
  onSelect: (agent: AgentDefinition | null) => void; disabled: boolean;
  mention: string | null; onMentionClose: () => void;
  groupEnabled?: boolean;
  onPendingChange?: (pending: boolean) => void;
  placement?: 'header' | 'tray';
  active?: boolean;
}) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const [open, setOpen] = useState(false);
  const [catalog, setCatalog] = useState<AgentCatalog | null>(null);
  const [agents, setAgents] = useState<AgentDefinition[]>([]);
  const [members, setMembers] = useState<AgentMember[]>([]);
  const [groups, setGroups] = useState<AgentGroupEntry[]>([]);
  const [total, setTotal] = useState(0);
  const [memberTotal, setMemberTotal] = useState(0);
  const [query, setQuery] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const generation = useRef(0);
  const shown = active && (open || mention !== null);
  useEffect(() => { if (!active) setOpen(false); }, [active]);

  useEffect(() => () => { generation.current++; }, []);
  async function load(more = false) {
    const ticket = ++generation.current;
    setBusy(true); setError('');
    try {
      const config = await agentsApi.catalog(workspaceId);
      const result = await agentsApi.list(workspaceId, more ? agents.length : 0);
      const rooms = await agentsApi.groups(workspaceId);
      const joined = conversationId ? await agentsApi.members(workspaceId, conversationId, 0, true) : { items: [], total: 0 };
      if (ticket !== generation.current) return;
      setCatalog(config); setAgents(old => more ? [...old, ...result.items] : result.items);
      setTotal(result.total); setMembers(joined.items); setMemberTotal(joined.total); setGroups(rooms.items);
    } catch (cause) {
      if (ticket === generation.current) setError(cause instanceof Error ? cause.message : String(cause));
    } finally { if (ticket === generation.current) setBusy(false); }
  }
  useEffect(() => {
    if (shown) void load();
    else generation.current++;
    // Fetch only when opened; a workspace/conversation change remounts this picker.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [shown]);

  async function choose(agent: AgentDefinition | null) {
    const ticket = ++generation.current;
    onPendingChange?.(true);
    setBusy(true); setError('');
    try {
      if (agent && conversationId) {
        const member = members.find(item => item.agent_id === agent.id);
        if (member?.status === 'removed') await agentsApi.setMembership(workspaceId, conversationId, member, 'active');
        else if (!member) await agentsApi.invite(workspaceId, conversationId, agent.id);
      }
      if (ticket !== generation.current) return;
      onSelect(agent); onMentionClose(); setOpen(false);
    } catch (cause) {
      if (ticket === generation.current) setError(cause instanceof Error ? cause.message : String(cause));
    } finally { onPendingChange?.(false); if (ticket === generation.current) setBusy(false); }
  }
  async function remove(member: AgentMember) {
    const ticket = ++generation.current;
    setBusy(true); setError('');
    try {
      await agentsApi.setMembership(workspaceId, conversationId!, member, 'removed');
      if (ticket !== generation.current) return;
      if (selected?.id === member.agent_id) onSelect(null);
      await load();
    } catch (cause) {
      if (ticket === generation.current) setError(cause instanceof Error ? cause.message : String(cause));
    } finally { if (ticket === generation.current) setBusy(false); }
  }
  const search = (mention ?? query).toLocaleLowerCase();
  return <Popover open={shown} modal={false} onOpenChange={value => { setOpen(value); if (!value) onMentionClose(); }}>
    <PopoverTrigger asChild><button type="button" data-chat-agents className={placement === 'tray' ? 'chat-answerer-trigger' : 'workspace-icon-button'} disabled={disabled}
      aria-label={vi ? 'Chọn tác tử' : 'Select agent'} title={selected?.name || (vi ? 'Tác tử hội thoại' : 'Conversation agents')}>
      {selected ? <AgentAvatar agent={selected} size={placement === 'tray' ? 18 : 22} /> : placement === 'tray' ? <UserRound size={15} /> : <Bot size={16} strokeWidth={1.6} />}{placement === 'tray' ? <><span className="truncate">{selected?.name || (groupEnabled ? (vi ? 'Điều phối' : 'Coordinator') : (vi ? 'Mặc định' : 'Default'))}</span><ChevronDown size={12} /></> : <span className="sr-only">{selected?.name}</span>}
    </button></PopoverTrigger>
    <PopoverContent align="end" side={placement === 'tray' ? 'top' : 'bottom'} collisionPadding={12} className="w-[min(340px,calc(100vw-24px))] p-2" onOpenAutoFocus={event => { if (mention !== null) event.preventDefault(); }}>
      <div className="flex items-center justify-between px-2 py-1 text-sm"><span>{vi ? 'Tác tử' : 'Agents'}</span>
        {error && <button type="button" className="workspace-icon-button" disabled={busy} onClick={() => void load()} title={vi ? 'Thử lại' : 'Retry'} aria-label={vi ? 'Thử tải lại tác tử' : 'Retry agents'}><RefreshCw size={14} /></button>}</div>
      {error && <p role="alert" className="px-2 py-2 text-xs text-destructive break-words">{error}</p>}
      {busy && <Loader2 className="m-2 animate-spin" size={16} aria-label={vi ? 'Đang tải' : 'Loading'} />}
      {mention === null && <label className="my-2 flex items-center gap-2 rounded-md border border-border px-2"><Search size={14} /><input className="h-8 min-w-0 flex-1 bg-transparent text-sm outline-none" value={query} onChange={event => setQuery(event.target.value)} aria-label={vi ? 'Tìm tác tử' : 'Search agents'} /></label>}
      <div className="max-h-[45dvh] overflow-y-auto">
        <button data-agent-default className="flex w-full items-center gap-2 rounded-md px-2 py-2 text-left text-sm hover:bg-accent" disabled={busy} onClick={() => void choose(null)}>
          <Bot size={14} /><span className="flex-1">{groupEnabled ? (vi ? 'Để điều phối phân công' : 'Let the coordinator assign') : (vi ? 'Chat mặc định' : 'Default chat')}</span>{!selected && <Check size={14} />}
        </button>
        {agents.filter(agent => agent.name.toLocaleLowerCase().includes(search)).map(agent => {
          const eligible = Boolean(!error && catalog?.features.direct_dispatch && catalog.dispatch_capabilities?.includes(agent.config.capability) && agent.status === 'enabled');
          return <button key={agent.id} data-agent-option={agent.id} className="flex w-full items-center gap-2 rounded-md px-2 py-2 text-left text-sm hover:bg-accent disabled:opacity-40" disabled={busy || !eligible} onClick={() => void choose(agent)} title={eligible ? agent.description : (vi ? 'Chưa hỗ trợ giao việc trực tiếp hoặc đã tắt' : 'Direct dispatch unsupported or disabled')}>
            <AgentAvatar agent={agent} size={22} /><span className="min-w-0 flex-1 break-words">{agent.name}</span>{selected?.id === agent.id && <Check size={14} />}
          </button>;
        })}
        {agents.length < total && <button className="w-full px-2 py-2 text-xs text-muted-foreground" disabled={busy} onClick={() => void load(true)}>{vi ? 'Xem thêm tác tử' : 'More agents'}</button>}
        {!busy && catalog && agents.length === 0 && <p className="px-2 py-2 text-xs text-muted-foreground">{vi ? 'Chưa có tác tử riêng.' : 'No personal agents yet.'}</p>}
        {groups.length > 0 && <><p className="px-2 pb-1 pt-3 text-xs text-muted-foreground">{vi ? 'Hội thoại nhóm' : 'Group conversations'}</p>{groups.filter(group => group.name.toLocaleLowerCase().includes(search)).map(group => <Link key={group.conversation_id} data-agent-group-option={group.conversation_id} to={`/chat?workspace_id=${workspaceId}&conversation_id=${group.conversation_id}&agent_group=1`} onClick={event => { if (busy) { event.preventDefault(); return; } setOpen(false); onMentionClose(); }} className="flex min-w-0 items-center gap-2 rounded-md px-2 py-2 text-sm hover:bg-accent"><AgentAvatar agent={{ id: group.conversation_id, name: group.name, appearance: group.config.appearance }} size={22} /><span className="min-w-0 truncate">{group.name}</span></Link>)}</>}
        {members.length > 0 && <><p className="px-2 pt-3 pb-1 text-xs text-muted-foreground">{vi ? 'Trong hội thoại' : 'In this conversation'} · {memberTotal}</p>{members.map(member => <div key={member.agent_id} className="flex items-center gap-2 px-2 py-1 text-xs">
          <span className="min-w-0 flex-1 break-words">{member.name}</span><span className="text-muted-foreground">{member.status === 'removed' ? (vi ? 'Đã gỡ' : 'Removed') : member.agent_status !== 'enabled' ? (vi ? 'Đã tắt' : 'Disabled') : ''}</span>
          {member.status === 'active' && agents.some(agent => agent.id === member.agent_id) && <button type="button" className="workspace-icon-button" disabled={busy} onClick={() => void remove(member)} title={vi ? 'Gỡ khỏi hội thoại' : 'Remove from conversation'} aria-label={`${vi ? 'Gỡ' : 'Remove'} ${member.name}`}><X size={13} /></button>}
        </div>)}</>}
        {members.length < memberTotal && <button className="w-full px-2 py-2 text-xs text-muted-foreground" disabled={busy} onClick={async () => {
          const ticket = ++generation.current; setBusy(true); setError('');
          try { const page = await agentsApi.members(workspaceId, conversationId!, members.length, true); if (ticket === generation.current) { setMembers(old => [...old, ...page.items]); setMemberTotal(page.total); } }
          catch (cause) { if (ticket === generation.current) setError(String(cause)); }
          finally { if (ticket === generation.current) setBusy(false); }
        }}>{vi ? 'Xem thêm thành viên' : 'More members'}</button>}
      </div>
      <div className="mt-2 flex flex-wrap gap-1 border-t border-border pt-2"><Link onClick={() => { setOpen(false); onMentionClose(); }} to="/agents?view=personal&new=1" className="inline-flex items-center gap-1 rounded-md px-2 py-2 text-xs text-muted-foreground hover:bg-accent"><Plus size={13} />Agent</Link><Link onClick={() => { setOpen(false); onMentionClose(); }} to="/agents?view=groups&new=1" className="inline-flex items-center gap-1 rounded-md px-2 py-2 text-xs text-muted-foreground hover:bg-accent"><Plus size={13} />{vi ? 'Nhóm' : 'Group'}</Link><Link onClick={() => { setOpen(false); onMentionClose(); }} to="/agents" className="ml-auto rounded-md px-2 py-2 text-xs text-muted-foreground hover:bg-accent">{vi ? 'Quản lý' : 'Manage'}</Link></div>
    </PopoverContent>
  </Popover>;
}
