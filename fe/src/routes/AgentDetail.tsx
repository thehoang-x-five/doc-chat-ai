import { useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { Loader2, MessageSquare, RefreshCw, Settings2 } from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { agentsApi, type AgentConversation, type AgentDefinition } from '@/lib/agentsApi';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import { AgentAvatar } from '@/components/agents/AgentAvatar';
import { AgentActionsMenu } from '@/components/agents/AgentActionsMenu';
import { AgentProfilePanel, type AgentProfileView } from '@/components/agents/AgentProfilePanel';
import { ChatSidePanel } from '@/components/chat/ChatSidePanel';
import { useIsMobile } from '@/hooks/use-mobile';
import { apiClient } from '@/lib/api';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import { useChatStore } from '@/stores/chatStore';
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
  const mobile = useIsMobile(1100);
  const navigate = useNavigate();
  const [params] = useSearchParams();
  const requested = params.get('tab');
  const requestedView: AgentProfileView = requested === 'history' || requested === 'memory' ? requested : 'configure';
  const [profileOpen, setProfileOpen] = useState(Boolean(requested));
  const [agent, setAgent] = useState<AgentDefinition | null>(null);
  const [rooms, setRooms] = useState<AgentConversation[]>([]);
  const [resumeRoom, setResumeRoom] = useState<string | null>(null);
  const [historyReady, setHistoryReady] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [revision, setRevision] = useState(0);
  const [confirmation, setConfirmation] = useState<{ description: string; run: () => Promise<void> } | null>(null);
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
    setError(''); setHistoryReady(false);
    void (async () => {
      const definition = await agentsApi.get(workspaceId, agentId);
      let offset = 0;
      let latest: string | null = null;
      const all: AgentConversation[] = [];
      do {
        const page = await agentsApi.conversations(workspaceId, agentId, offset);
        if (!current || !isCurrentSession(generation)) return;
        all.push(...page.items);
        for (const room of page.items.filter(item => !item.archived)) {
          const group = await agentsApi.group(workspaceId, room.id);
          if (!current || !isCurrentSession(generation)) return;
          if (!group.revision) { latest = room.id; break; }
        }
        offset += page.items.length;
        if (latest || !page.items.length || offset >= page.total) break;
      } while (current);
      if (!current || !isCurrentSession(generation)) return;
      setAgent(definition); setRooms(all); setResumeRoom(latest); setHistoryReady(true);
    })().catch(cause => { if (current && isCurrentSession(generation)) { setAgent(null); setRooms([]); setError(cause instanceof Error ? cause.message : 'Could not load Agent'); } });
    return () => { current = false; };
  }, [workspaceId, agentId, revision, generation]);
  useEffect(() => {
    if (!agent || !resumeRoom || !historyReady || agent.status !== 'enabled') return;
    const panel = requested === 'configure' || requested === 'history' || requested === 'memory' || requested === 'files' ? `&agent_panel=${requested}` : '';
    const review = params.get('review_memory');
    navigate(`/chat?workspace_id=${encodeURIComponent(workspaceId)}&conversation_id=${encodeURIComponent(resumeRoom)}&agent_id=${encodeURIComponent(agent.id)}&agent_revision=${agent.current_revision}${panel}${review ? `&review_memory=${encodeURIComponent(review)}` : ''}`, { replace: true });
  }, [agent, resumeRoom, historyReady, requested, params, navigate, workspaceId]);
  const closeProfile = () => {
    if (configDirty) setConfirmation({ description: vi ? 'Bỏ thay đổi cấu hình chưa lưu?' : 'Discard unsaved configuration changes?', run: async () => { setConfigDirty(false); setProfileOpen(false); } });
    else setProfileOpen(false);
  };
  const perform = async (action: () => Promise<void>) => {
    if (loading.current) return;
    const generation = sessionGeneration();
    loading.current = true; setBusy(true); setError('');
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
  return <div className="agents-workspace agent-detail-layout" data-agent-detail={agentId}>
    <div className="agent-detail-main" data-agent-detail-main>
    <header className="agents-page-header agent-detail-header min-w-0 gap-2">
      <Link to="/agents" className="shrink-0 text-muted-foreground">Agent</Link><span className="text-muted-foreground">/</span>
      {agent && <><AgentAvatar agent={agent} size={24} /><span className="min-w-0 flex-1 truncate text-sm" title={agent.name}>{agent.name}</span></>}
      <button type="button" className={`workspace-icon-button ml-auto ${profileOpen ? 'text-primary' : ''}`} data-agent-profile-open disabled={!agent || busy} aria-pressed={profileOpen} onClick={() => profileOpen ? closeProfile() : setProfileOpen(true)} title={vi ? 'Hồ sơ Agent' : 'Agent profile'} aria-label={vi ? 'Hồ sơ Agent' : 'Agent profile'}><Settings2 size={16} /></button>
      {agent && <AgentActionsMenu workspaceId={workspaceId} agent={agent} conversationId={resumeRoom} blocked={busy || configDirty} running={running} onAgentSaved={setAgent} />}
    </header>
    <main className="agents-page-content">
      {error && <div role="alert" className="flex items-center gap-2 text-sm text-destructive"><span className="min-w-0 flex-1 break-words">{error}</span><button type="button" className="workspace-icon-button" aria-label={vi ? 'Thử lại' : 'Retry'} onClick={() => setRevision(old => old + 1)}><RefreshCw size={16} /></button></div>}
      {!agent && !error && <Loader2 role="status" className="animate-spin" size={18} />}
      {agent && <div className="flex min-h-[50dvh] flex-col items-center justify-center gap-4">
        <AgentAvatar agent={agent} size={56} /><h1 className="max-w-full break-words text-lg font-normal">{agent.name}</h1>
        <p className="max-w-lg break-words text-center text-sm text-muted-foreground">{agent.description}</p>
        <div className="flex flex-wrap justify-center gap-2">
          <button type="button" data-agent-detail-new disabled={busy || configDirty || !canWrite || agent.status !== 'enabled'} className="inline-flex items-center gap-2 rounded-md bg-primary px-3 py-2 text-sm text-primary-foreground disabled:opacity-50" onClick={() => void newChat()}><MessageSquare size={15} />{vi ? 'Bắt đầu trò chuyện' : 'Start chat'}</button>
        </div>
      </div>}
    </main>
    </div>
    <ChatSidePanel mobile={mobile} open={Boolean(agent && profileOpen)} onOpenChange={open => { if (!open) closeProfile(); }} title={vi ? 'Cấu hình Agent' : 'Agent configuration'}>
      {agent && <AgentProfilePanel workspaceId={workspaceId} agent={agent} initialView={requestedView} reviewRequest={params.get('review_memory')} onAgentSaved={setAgent} onDirtyChange={setConfigDirty} onClose={closeProfile} />}
    </ChatSidePanel>
    <AlertDialog open={Boolean(confirmation)} onOpenChange={open => { if (!open && !busy) setConfirmation(null); }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>{vi ? 'Xác nhận' : 'Confirm'}</AlertDialogTitle><AlertDialogDescription>{confirmation?.description}</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel disabled={busy}>{vi ? 'Hủy' : 'Cancel'}</AlertDialogCancel><AlertDialogAction data-agent-detail-confirm disabled={busy} onClick={() => { const action = confirmation?.run; setConfirmation(null); if (action) void perform(action); }}>{vi ? 'Xác nhận' : 'Confirm'}</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
  </div>;
}
