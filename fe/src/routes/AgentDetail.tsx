import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { Archive, Brain, Copy, Download, History, Link2, Loader2, MessageSquare, MoreHorizontal, Play, Plus, RefreshCw, Settings2, Square, Trash2 } from 'lucide-react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { agentsApi, type AgentConversation, type AgentDefinition } from '@/lib/agentsApi';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import { AgentAvatar } from '@/components/agents/AgentAvatar';
import { AgentManager } from '@/components/agents/AgentManager';
import { AgentMemoryPanel } from '@/components/agents/AgentMemoryPanel';
import { apiClient } from '@/lib/api';
import { downloadBlob } from '@/utils/file';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import { useChatStore } from '@/stores/chatStore';
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from '@/components/ui/dropdown-menu';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog';
import './agents.css';

export default function AgentDetail() {
  const { workspaceId } = useWorkspace();
  const { user } = useAuth();
  const { agentId } = useParams();
  return workspaceId && user && agentId ? <ScopedAgentDetail key={`${user.id}:${workspaceId}:${agentId}`} workspaceId={workspaceId} agentId={agentId} userId={user.id} /> : null;
}

function ScopedAgentDetail({ workspaceId, agentId, userId }: { workspaceId: string; agentId: string; userId: string }) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [params] = useSearchParams();
  const requested = params.get('tab');
  const tab = requested === 'configure' || requested === 'history' || requested === 'memory' ? requested : 'chat';
  const [agent, setAgent] = useState<AgentDefinition | null>(null);
  const [rooms, setRooms] = useState<AgentConversation[]>([]);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState(0);
  const [confirmation, setConfirmation] = useState<{ description: string; run: () => Promise<void> } | null>(null);
  const [notice, setNotice] = useState('');
  const [configDirty, setConfigDirty] = useState(false);
  const sending = useChatStore(state => state.sendingMap);
  const roleQuery = useQuery({ queryKey: ['agent-write-access', userId, workspaceId], queryFn: () => apiClient.getWorkspaceMembers(workspaceId) });
  const role = roleQuery.data?.find(member => member.userId === userId)?.role;
  const canWrite = role === 'OWNER' || role === 'EDITOR';
  const running = rooms.some(room => sending[room.id]);
  const alive = useRef(true);
  const generation = useRef(sessionGeneration()).current;
  const isActive = () => alive.current && isCurrentSession(generation);
  const loading = useRef(false);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  const openRoom = (definition: AgentDefinition, id: string) => navigate(`/chat?workspace_id=${workspaceId}&conversation_id=${id}&agent_id=${definition.id}&agent_revision=${definition.current_revision}`);
  useEffect(() => {
    let current = true;
    setError('');
    void Promise.all([agentsApi.get(workspaceId, agentId), agentsApi.conversations(workspaceId, agentId)]).then(([definition, history]) => {
      if (!current || !isCurrentSession(generation)) return;
      setAgent(definition); setRooms(history.items); setTotal(history.total);
    }).catch(cause => { if (current && isCurrentSession(generation)) { setAgent(null); setRooms([]); setError(cause instanceof Error ? cause.message : 'Could not load Agent'); } });
    return () => { current = false; };
  }, [workspaceId, agentId, revision, generation]);
  const perform = async (action: () => Promise<void>) => {
    if (loading.current) return;
    const generation = sessionGeneration();
    loading.current = true; setBusy(true); setError(''); setNotice('');
    try { await action(); }
    catch (cause) { if (alive.current && isCurrentSession(generation)) setError(cause instanceof Error ? cause.message : String(cause)); }
    finally { loading.current = false; if (alive.current && isCurrentSession(generation)) setBusy(false); }
  };
  const newChat = async () => {
    if (!agent || loading.current || configDirty || !canWrite || agent.status !== 'enabled') return;
    loading.current = true; setBusy(true); setError('');
    try {
      const room = await agentsApi.startChat(workspaceId, agent, crypto.randomUUID());
      if (isActive()) openRoom(agent, room.conversation_id);
    } catch (cause) { if (isActive()) setError(cause instanceof Error ? cause.message : 'Could not start chat'); }
    finally { loading.current = false; if (isActive()) setBusy(false); }
  };
  const more = async () => {
    if (busy) return;
    setBusy(true);
    try {
      const history = await agentsApi.conversations(workspaceId, agentId, rooms.length);
      if (isActive()) { setRooms(old => [...old, ...history.items.filter(room => !old.some(item => item.id === room.id))]); setTotal(history.total); }
    } catch (cause) { if (isActive()) setError(cause instanceof Error ? cause.message : 'Could not load history'); }
    finally { if (isActive()) setBusy(false); }
  };
  return <div className="agents-workspace" data-agent-detail={agentId}>
    <header className="agents-page-header agent-detail-header min-w-0 gap-2">
      <Link to="/agents" className="shrink-0 text-muted-foreground">Agent</Link><span className="text-muted-foreground">/</span>
      {agent && <><AgentAvatar agent={agent} size={24} /><span className="min-w-0 flex-1 truncate text-sm" title={agent.name}>{agent.name}</span></>}
      <nav className="ml-auto flex shrink-0 items-center gap-1" aria-label={vi ? 'Trang Agent' : 'Agent views'}>{([['chat', MessageSquare, 'Chat'], ['configure', Settings2, vi ? 'Cấu hình' : 'Configure'], ['memory', Brain, vi ? 'Bộ nhớ Agent' : 'Agent memory'], ['history', History, vi ? 'Lịch sử' : 'History']] as const).map(([key, Icon, title]) => <Link key={key} data-agent-detail-tab={key} to={`/agents/${agentId}?workspace_id=${workspaceId}&tab=${key}`} className={`workspace-icon-button ${tab === key ? 'text-primary' : ''}`} aria-current={tab === key ? 'page' : undefined} title={title} aria-label={title}><Icon size={16} /></Link>)}</nav>
      <button type="button" className="workspace-icon-button" data-agent-detail-new disabled={!agent || busy || configDirty || !canWrite || agent.status !== 'enabled'} onClick={() => void newChat()} title={vi ? 'Hội thoại mới' : 'New chat'} aria-label={vi ? 'Hội thoại mới' : 'New chat'}><Plus size={16} /></button>
      <DropdownMenu modal={false}><DropdownMenuTrigger asChild><button type="button" className="workspace-icon-button" data-agent-detail-actions disabled={!agent || busy || configDirty} aria-label={vi ? 'Thao tác Agent' : 'Agent actions'} title={vi ? 'Thao tác Agent' : 'Agent actions'}><MoreHorizontal size={16} /></button></DropdownMenuTrigger><DropdownMenuContent align="end" data-agent-detail-menu>
        <DropdownMenuItem disabled={!agent || busy} onSelect={() => void perform(async () => { await navigator.clipboard.writeText(`${location.origin}/agents/${agentId}?workspace_id=${encodeURIComponent(workspaceId)}`); if (isActive()) setNotice(vi ? 'Đã sao chép liên kết riêng.' : 'Private link copied.'); })}><Link2 size={15} className="mr-2" />{vi ? 'Sao chép liên kết' : 'Copy private link'}</DropdownMenuItem>
        <DropdownMenuItem disabled={!agent || busy} onSelect={() => setConfirmation({ description: vi ? 'Tệp chứa hướng dẫn và bộ nhớ riêng của Agent. Chỉ chia sẻ với người bạn tin cậy.' : 'This file includes private instructions and memory. Share only with trusted people.', run: async () => { const current = await agentsApi.get(workspaceId, agentId); if (!isActive()) return; const { name, description, icon, appearance, status, config } = current; downloadBlob(new Blob([JSON.stringify({ schema_version: 'agent-export:v1', name, description, icon, appearance, status, config }, null, 2)], { type: 'application/json' }), 'agent-config.json'); } })}><Download size={15} className="mr-2" />{vi ? 'Xuất cấu hình riêng' : 'Export private configuration'}</DropdownMenuItem>
        <DropdownMenuItem disabled={!agent || !rooms.length || busy} onSelect={() => void perform(async () => { const room = rooms[0]; const messages = await apiClient.getMessages(room.id); if (!isActive()) return; const content = [`# ${room.title}`, ...messages.filter(message => message.role === 'user' || message.role === 'assistant').map(message => { const author = message.messageMetadata?.responding_agent?.name; const name = typeof author === 'string' && author.trim() ? author.replace(/\s+/g, ' ').trim() : (vi ? 'Trợ lý' : 'Assistant'); return `## ${message.role === 'user' ? (vi ? 'Bạn' : 'You') : name}\n\n${message.content}`; })].join('\n\n'); downloadBlob(new Blob([content], { type: 'text/markdown;charset=utf-8' }), 'agent-conversation.md'); })}><Download size={15} className="mr-2" />{vi ? 'Tải hội thoại gần nhất' : 'Download latest conversation'}</DropdownMenuItem>
        <DropdownMenuSeparator />
        <DropdownMenuItem disabled={!agent || !canWrite || busy || running} onSelect={() => void perform(async () => { const saved = await agentsApi.clone(workspaceId, agent!, crypto.randomUUID(), `${agent!.name.slice(0, 85)} (${vi ? 'bản sao' : 'copy'})`); if (isActive()) navigate(`/agents/${saved.id}?workspace_id=${workspaceId}&tab=configure`); })}><Copy size={15} className="mr-2" />{vi ? 'Nhân bản' : 'Clone'}</DropdownMenuItem>
        <DropdownMenuItem data-agent-status-toggle disabled={!agent || !canWrite || busy || running} onSelect={() => setConfirmation({ description: agent?.status === 'enabled' ? (vi ? 'Tạm dừng Agent này? Các phiên đã lưu vẫn được giữ.' : 'Pause this Agent? Saved sessions are retained.') : (vi ? 'Bật lại Agent này?' : 'Enable this Agent again?'), run: async () => { const { name, description, icon, appearance, config } = agent!; const saved = await agentsApi.update(workspaceId, agentId, agent!.current_revision, { name, description, icon, appearance, config, status: agent!.status === 'enabled' ? 'disabled' : 'enabled' }); if (isActive()) setAgent(saved); } })}>{agent?.status === 'enabled' ? <Square size={15} className="mr-2" /> : <Play size={15} className="mr-2" />}{agent?.status === 'enabled' ? (vi ? 'Tạm dừng Agent' : 'Pause Agent') : (vi ? 'Bật Agent' : 'Enable Agent')}</DropdownMenuItem>
        <DropdownMenuSeparator /><DropdownMenuItem className="text-destructive" disabled={!agent || !canWrite || busy || running} onSelect={() => setConfirmation({ description: vi ? `Xóa Agent “${agent?.name}”? Lịch sử cấu hình vẫn được giữ.` : `Delete “${agent?.name}”? Configuration history is retained.`, run: async () => { await agentsApi.remove(workspaceId, agent!); if (isActive()) navigate('/agents'); } })}><Trash2 size={15} className="mr-2" />{vi ? 'Xóa Agent' : 'Delete Agent'}</DropdownMenuItem>
      </DropdownMenuContent></DropdownMenu>
    </header>
    <main className="agents-page-content">
      {notice && <p role="status" className="py-2 text-xs text-muted-foreground">{notice}</p>}
      {error && <div role="alert" className="flex items-center gap-2 text-sm text-destructive"><span className="min-w-0 flex-1 break-words">{error}</span><button type="button" className="workspace-icon-button" aria-label={vi ? 'Thử lại' : 'Retry'} onClick={() => setRevision(old => old + 1)}><RefreshCw size={16} /></button></div>}
      {!agent && !error && <Loader2 role="status" className="animate-spin" size={18} />}
      <div hidden={tab !== 'configure'}>{agent && <AgentManager key={agent.current_revision} focusedAgentId={agentId} onSaved={setAgent} onDirtyChange={setConfigDirty} />}</div>
      {agent && <div hidden={tab !== 'memory'}><AgentMemoryPanel workspaceId={workspaceId} targetId={agentId} scope="agent" reviewRequest={params.get('review_memory')} canWrite={canWrite && !running} active={tab === 'memory'} /></div>}
      {agent && tab === 'chat' && <div className="flex min-h-[50dvh] flex-col items-center justify-center gap-4">
        <AgentAvatar agent={agent} size={56} /><h1 className="max-w-full break-words text-lg font-normal">{agent.name}</h1>
        <p className="max-w-lg break-words text-center text-sm text-muted-foreground">{agent.description}</p>
        <div className="flex flex-wrap justify-center gap-2">
          {rooms.find(room => !room.archived) && <button type="button" className="inline-flex items-center gap-2 rounded-md border border-border px-3 py-2 text-sm" onClick={() => openRoom(agent, rooms.find(room => !room.archived)!.id)}><MessageSquare size={15} />{vi ? 'Tiếp tục hội thoại' : 'Continue chat'}</button>}
        </div>
      </div>}
      {agent && tab === 'history' && <section data-agent-history className="mx-auto max-w-3xl space-y-2">
        <div className="flex items-center justify-between py-2 text-sm"><h2 className="font-normal">{vi ? 'Lịch sử hội thoại' : 'Conversation history'} · {total}</h2></div>
        {rooms.map(room => <div key={room.id} className="flex min-w-0 items-center gap-1 rounded-md hover:bg-muted/50"><button type="button" data-agent-history-room={room.id} disabled={configDirty} onClick={() => openRoom(agent, room.id)} className="flex min-w-0 flex-1 items-center gap-3 rounded-md p-3 text-left"><MessageSquare size={16} className="shrink-0 text-muted-foreground" /><span className="min-w-0 flex-1"><span className="block truncate text-sm">{room.title}</span><span className="text-xs text-muted-foreground">{new Date(room.updated_at).toLocaleString(vi ? 'vi-VN' : 'en-US')}{room.archived ? (vi ? ' · Lưu trữ' : ' · Archived') : ''}</span></span></button><button type="button" data-agent-history-archive={room.id} className="workspace-icon-button" disabled={busy || configDirty || !canWrite || sending[room.id]} title={room.archived ? (vi ? 'Khôi phục hội thoại' : 'Restore conversation') : (vi ? 'Lưu trữ hội thoại' : 'Archive conversation')} aria-label={room.archived ? (vi ? 'Khôi phục hội thoại' : 'Restore conversation') : (vi ? 'Lưu trữ hội thoại' : 'Archive conversation')} onClick={() => void perform(async () => { await apiClient.toggleArchiveConversation(room.id, !room.archived); if (alive.current) { setRevision(value => value + 1); await queryClient.invalidateQueries({ queryKey: ['conversations', workspaceId] }); } })}><Archive size={15} /></button></div>)}
        {!rooms.length && <p className="py-6 text-sm text-muted-foreground">{vi ? 'Chưa có hội thoại.' : 'No conversations yet.'}</p>}
        {rooms.length < total && <button type="button" disabled={busy} onClick={() => void more()} className="px-3 py-2 text-sm text-muted-foreground">{vi ? 'Xem thêm' : 'Show more'}</button>}
      </section>}
    </main>
    <AlertDialog open={Boolean(confirmation)} onOpenChange={open => { if (!open && !busy) setConfirmation(null); }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>{vi ? 'Xác nhận' : 'Confirm'}</AlertDialogTitle><AlertDialogDescription>{confirmation?.description}</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel disabled={busy}>{vi ? 'Hủy' : 'Cancel'}</AlertDialogCancel><AlertDialogAction data-agent-detail-confirm disabled={busy} onClick={() => { const action = confirmation?.run; setConfirmation(null); if (action) void perform(action); }}>{vi ? 'Xác nhận' : 'Confirm'}</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
  </div>;
}
