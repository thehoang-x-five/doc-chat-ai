import { useCallback, useEffect, useRef, useState } from 'react';
import { Archive, Brain, History, Loader2, MessageSquare, Plus, RefreshCw, Settings2, X } from 'lucide-react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { AgentManager } from './AgentManager';
import { AgentMemoryPanel } from './AgentMemoryPanel';
import { AgentAvatar } from './AgentAvatar';
import { agentsApi, type AgentConversation, type AgentDefinition } from '@/lib/agentsApi';
import { apiClient, type ContextUsage } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { QUERY_KEYS } from '@/lib/queryClient';
import { useChatStore } from '@/stores/chatStore';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog';
import '@/routes/agents.css';

export type AgentProfileView = 'configure' | 'memory' | 'history';

export function AgentProfilePanel({ workspaceId, agent, initialView = 'configure', reviewRequest, onClose, onAgentSaved, onDirtyChange, disabled = false, conversationId, currentQuery, contextUsage }: {
  workspaceId: string;
  agent: AgentDefinition;
  initialView?: AgentProfileView;
  reviewRequest?: string | null;
  onClose: () => void;
  onAgentSaved?: (agent: AgentDefinition) => void;
  onDirtyChange?: (dirty: boolean) => void;
  disabled?: boolean;
  conversationId?: string | null;
  currentQuery?: string;
  contextUsage?: ContextUsage;
}) {
  const { user } = useAuth();
  const { language } = useI18n();
  const vi = language === 'vi';
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [view, setView] = useState<AgentProfileView>(initialView);
  const [rooms, setRooms] = useState<AgentConversation[]>([]);
  const [total, setTotal] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [visited, setVisited] = useState(() => new Set<AgentProfileView>([initialView]));
  const [dirty, setDirty] = useState(false);
  const [configEpoch, setConfigEpoch] = useState(0);
  const [nextRoom, setNextRoom] = useState<AgentConversation | null>(null);
  const alive = useRef(true);
  const generation = useRef(sessionGeneration()).current;
  const requestSequence = useRef(0);
  const mutation = useRef(false);
  const sending = useChatStore(state => state.sendingMap);
  const running = rooms.some(room => sending[room.id]);
  const roleQuery = useQuery({
    queryKey: ['agent-write-access', user?.id, workspaceId],
    queryFn: () => apiClient.getWorkspaceMembers(workspaceId),
    enabled: Boolean(user),
  });
  const role = roleQuery.data?.find(member => member.userId === user?.id)?.role;
  const canWrite = !disabled && (role === 'OWNER' || role === 'EDITOR');

  useEffect(() => { setView(initialView); }, [initialView]);
  useEffect(() => { setVisited(old => old.has(view) ? old : new Set([...old, view])); }, [view]);
  useEffect(() => { onDirtyChange?.(dirty); }, [dirty, onDirtyChange]);
  useEffect(() => () => onDirtyChange?.(false), [onDirtyChange]);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  const loadRooms = useCallback(async (offset = 0) => {
    if (mutation.current) return;
    const ticket = ++requestSequence.current;
    setBusy(true); setError('');
    try {
      const page = await agentsApi.conversations(workspaceId, agent.id, offset);
      if (!alive.current || !isCurrentSession(generation) || ticket !== requestSequence.current) return;
      setRooms(old => offset ? [...old, ...page.items.filter(room => !old.some(item => item.id === room.id))] : page.items);
      setTotal(page.total);
    } catch (cause) { if (alive.current && isCurrentSession(generation) && ticket === requestSequence.current) setError(cause instanceof Error ? cause.message : String(cause)); }
    finally { if (alive.current && isCurrentSession(generation) && ticket === requestSequence.current) setBusy(false); }
  }, [workspaceId, agent.id, generation]);
  useEffect(() => { void loadRooms(); }, [loadRooms]);

  const openRoom = (room: AgentConversation) => navigate(`/chat?workspace_id=${encodeURIComponent(workspaceId)}&conversation_id=${encodeURIComponent(room.id)}&agent_id=${encodeURIComponent(agent.id)}&agent_revision=${agent.current_revision}`);
  const startChat = async () => {
    if (!canWrite || busy || dirty || agent.status !== 'enabled') return;
    setBusy(true); setError('');
    try {
      const room = await agentsApi.startChat(workspaceId, agent, crypto.randomUUID());
      if (alive.current && isCurrentSession(generation)) navigate(`/chat?workspace_id=${encodeURIComponent(workspaceId)}&conversation_id=${encodeURIComponent(room.conversation_id)}&agent_id=${encodeURIComponent(agent.id)}&agent_revision=${agent.current_revision}`);
    } catch (cause) { if (alive.current && isCurrentSession(generation)) setError(cause instanceof Error ? cause.message : String(cause)); }
    finally { if (alive.current && isCurrentSession(generation)) setBusy(false); }
  };
  const archive = async (room: AgentConversation) => {
    if (!canWrite || busy || sending[room.id]) return;
    mutation.current = true;
    requestSequence.current++;
    setBusy(true); setError('');
    try {
      await apiClient.toggleArchiveConversation(room.id, !room.archived);
      if (!alive.current || !isCurrentSession(generation)) return;
      setRooms(items => items.map(item => item.id === room.id ? { ...item, archived: !room.archived } : item));
      await queryClient.invalidateQueries({ queryKey: QUERY_KEYS.conversations(workspaceId) });
    } catch (cause) { if (alive.current && isCurrentSession(generation)) setError(cause instanceof Error ? cause.message : String(cause)); }
    finally { mutation.current = false; if (alive.current && isCurrentSession(generation)) setBusy(false); }
  };
  const views = [
    ['configure', Settings2, vi ? 'Cấu hình' : 'Configure'],
    ['memory', Brain, vi ? 'Bộ nhớ' : 'Memory'],
    ['history', History, vi ? 'Lịch sử' : 'History'],
  ] as const;

  return <section className="chat-details-surface agent-profile-panel" data-agent-profile-panel data-agent-profile-view={view}>
    <header className="reader-toolbar chat-panel-header">
      <AgentAvatar agent={agent} size={26} />
      <div className="agent-profile-heading min-w-0 flex-1"><h2 className="truncate text-sm font-normal" title={agent.name}>{agent.name}</h2></div>
      <nav className="agent-profile-tools" aria-label={vi ? 'Hồ sơ Agent' : 'Agent profile'}>
        {views.map(([key, Icon, label]) => <button type="button" className="workspace-icon-button" key={key} data-agent-profile-tab={key} aria-pressed={view === key} onClick={() => setView(key)} title={label} aria-label={label}><Icon size={14} strokeWidth={1.6} /></button>)}
      </nav>
      <button type="button" className="workspace-icon-button" onClick={onClose} title={vi ? 'Đóng' : 'Close'} aria-label={vi ? 'Đóng' : 'Close'}><X size={15} /></button>
    </header>
    {error && <div role="alert" className="mx-3 mt-2 flex items-center gap-2 text-xs text-destructive"><span className="min-w-0 flex-1 break-words">{error}</span><button type="button" className="workspace-icon-button" onClick={() => void loadRooms()} title={vi ? 'Thử lại' : 'Retry'} aria-label={vi ? 'Thử lại' : 'Retry'}><RefreshCw size={14} /></button></div>}
    <div className="agent-profile-content chat-scrollbar">
      <div hidden={view !== 'configure'}>{visited.has('configure') && <AgentManager key={configEpoch} focusedAgentId={agent.id} compact disabled={disabled || running} onSaved={onAgentSaved} onDirtyChange={setDirty} />}</div>
      <div hidden={view !== 'memory'}>{visited.has('memory') && <AgentMemoryPanel workspaceId={workspaceId} targetId={agent.id} scope="agent" active={view === 'memory'} reviewRequest={reviewRequest} canWrite={canWrite && !running} conversationId={conversationId} currentQuery={currentQuery} contextUsage={contextUsage} />}</div>
      {view === 'history' && <div data-agent-history className="space-y-1 p-2">
        <div className="flex items-center gap-2 px-2 py-1 text-xs text-muted-foreground"><span className="mr-auto">{vi ? 'Hội thoại' : 'Conversations'} · {total}</span>{busy && <Loader2 size={14} className="animate-spin" />}<button type="button" data-agent-history-new className="workspace-icon-button" disabled={!canWrite || busy || dirty || agent.status !== 'enabled'} onClick={() => void startChat()} title={vi ? 'Hội thoại mới' : 'New conversation'} aria-label={vi ? 'Hội thoại mới' : 'New conversation'}><Plus size={15} /></button></div>
        {rooms.map(room => <div key={room.id} className="flex min-w-0 items-center gap-1 rounded-md hover:bg-muted/50"><button type="button" data-agent-history-room={room.id} onClick={() => dirty ? setNextRoom(room) : openRoom(room)} className="flex min-w-0 flex-1 items-center gap-2 rounded-md p-2 text-left"><MessageSquare size={15} className="shrink-0 text-muted-foreground" /><span className="min-w-0 flex-1"><span className="block truncate text-xs">{room.title}</span><span className="block truncate text-[11px] text-muted-foreground">{new Date(room.updated_at).toLocaleString(vi ? 'vi-VN' : 'en-US')}{room.archived ? (vi ? ' · Lưu trữ' : ' · Archived') : ''}</span></span></button><button type="button" data-agent-history-archive={room.id} className="workspace-icon-button" disabled={busy || !canWrite || sending[room.id]} title={room.archived ? (vi ? 'Khôi phục' : 'Restore') : (vi ? 'Lưu trữ' : 'Archive')} aria-label={room.archived ? (vi ? 'Khôi phục hội thoại' : 'Restore conversation') : (vi ? 'Lưu trữ hội thoại' : 'Archive conversation')} onClick={() => void archive(room)}><Archive size={14} /></button></div>)}
        {!busy && !rooms.length && <p className="py-8 text-center text-xs text-muted-foreground">{vi ? 'Chưa có hội thoại.' : 'No conversations yet.'}</p>}
        {rooms.length < total && <button type="button" className="mx-auto block p-2 text-xs text-muted-foreground" disabled={busy} onClick={() => void loadRooms(rooms.length)}>{vi ? 'Xem thêm' : 'Show more'}</button>}
      </div>}
    </div>
    <AlertDialog open={Boolean(nextRoom)} onOpenChange={open => { if (!open) setNextRoom(null); }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>{vi ? 'Bỏ thay đổi chưa lưu?' : 'Discard unsaved changes?'}</AlertDialogTitle><AlertDialogDescription>{vi ? 'Cấu hình Agent chưa được lưu.' : 'The Agent configuration has not been saved.'}</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel>{vi ? 'Ở lại' : 'Stay'}</AlertDialogCancel><AlertDialogAction onClick={() => { const room = nextRoom; setNextRoom(null); setDirty(false); setConfigEpoch(value => value + 1); if (room) openRoom(room); }}>{vi ? 'Tiếp tục' : 'Continue'}</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
  </section>;
}
