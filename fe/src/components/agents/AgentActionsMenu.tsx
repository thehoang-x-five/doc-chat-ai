import { useEffect, useRef, useState } from 'react';
import { Copy, Download, Link2, MoreHorizontal, Play, Square, Trash2 } from 'lucide-react';
import { useNavigate, useOutletContext } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { agentsApi, type AgentDefinition } from '@/lib/agentsApi';
import { apiClient } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import { downloadBlob } from '@/utils/file';
import type { AppOutletContext } from '@/App';
import { useConversationActions } from '@/lib/hooks/useConversationActions';
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from '@/components/ui/dropdown-menu';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog';

export function AgentActionsMenu({ workspaceId, agent, conversationId, conversationTitle, blocked = false, running = false, onAgentSaved }: {
  workspaceId: string; agent?: AgentDefinition; conversationId?: string | null; conversationTitle?: string; blocked?: boolean; running?: boolean;
  onAgentSaved?: (agent: AgentDefinition) => void;
}) {
  const { user } = useAuth();
  const { language } = useI18n();
  const vi = language === 'vi';
  const navigate = useNavigate();
  const { pushToast } = useOutletContext<AppOutletContext>();
  const client = useQueryClient();
  const conversationActions = useConversationActions(workspaceId);
  const access = useQuery({ queryKey: ['agent-write-access', user?.id, workspaceId], queryFn: () => apiClient.getWorkspaceMembers(workspaceId), enabled: Boolean(user) });
  const role = access.data?.find(member => member.userId === user?.id)?.role;
  const canWrite = role === 'OWNER' || role === 'EDITOR';
  const [busy, setBusy] = useState(false);
  const [confirmation, setConfirmation] = useState<{ description: string; run: () => Promise<void> } | null>(null);
  const alive = useRef(true);
  const pending = useRef(false);
  const generation = useRef(sessionGeneration()).current;
  const active = () => alive.current && isCurrentSession(generation);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  const perform = async (action: () => Promise<void>) => {
    if (pending.current || blocked || !active()) return;
    pending.current = true; setBusy(true);
    try { await action(); }
    catch (error) { if (active()) pushToast({ type: 'error', message: error instanceof Error ? error.message : String(error) }); }
    finally { pending.current = false; if (active()) setBusy(false); }
  };
  const deleteConversation = async () => {
    if (!conversationId || !canWrite) return;
    const removed = await conversationActions.remove([conversationId]);
    if (!removed) throw new Error(vi ? 'Chưa xóa được hội thoại. Hãy thử lại.' : 'Could not delete the conversation. Please try again.');
    // The shared removal event may unmount this menu before the request settles.
    if (!isCurrentSession(generation)) return;
    await client.invalidateQueries({ queryKey: ['agent-group-directory', user?.id, workspaceId] });
    if (active() && agent) navigate(`/agents/${agent.id}?workspace_id=${encodeURIComponent(workspaceId)}`, { replace: true });
  };
  return <>
    <DropdownMenu modal={false}><DropdownMenuTrigger asChild><button type="button" className="workspace-icon-button" data-agent-detail-actions={agent ? true : undefined} data-chat-actions disabled={busy || blocked} title={agent ? (vi ? 'Thao tác Agent' : 'Agent actions') : (vi ? 'Thao tác hội thoại' : 'Conversation actions')} aria-label={agent ? (vi ? 'Thao tác Agent' : 'Agent actions') : (vi ? 'Thao tác hội thoại' : 'Conversation actions')}><MoreHorizontal size={16} /></button></DropdownMenuTrigger><DropdownMenuContent align="end" data-agent-detail-menu={agent ? true : undefined} data-chat-actions-menu>
      <DropdownMenuItem disabled={busy || (!agent && !conversationId)} onSelect={() => void perform(async () => { const url = new URL(agent ? `/agents/${agent.id}` : '/chat', location.origin); url.searchParams.set('workspace_id', workspaceId); if (!agent && conversationId) url.searchParams.set('conversation_id', conversationId); await navigator.clipboard.writeText(url.href); if (active()) pushToast({ type: 'info', message: vi ? 'Đã sao chép liên kết riêng.' : 'Private link copied.' }); })}><Link2 size={15} className="mr-2" />{vi ? 'Sao chép liên kết' : 'Copy private link'}</DropdownMenuItem>
      {agent && <DropdownMenuItem disabled={busy} onSelect={() => setConfirmation({ description: vi ? 'Tệp chứa hướng dẫn và bộ nhớ riêng của Agent. Chỉ chia sẻ với người bạn tin cậy.' : 'This file includes private instructions and memory. Share only with trusted people.', run: async () => { const current = await agentsApi.get(workspaceId, agent.id); if (!active()) return; const { name, description, icon, appearance, status, config } = current; downloadBlob(new Blob([JSON.stringify({ schema_version: 'agent-export:v1', name, description, icon, appearance, status, config }, null, 2)], { type: 'application/json' }), 'agent-config.json'); } })}><Download size={15} className="mr-2" />{vi ? 'Xuất cấu hình riêng' : 'Export private configuration'}</DropdownMenuItem>}
      <DropdownMenuItem data-agent-download-chat disabled={busy || !conversationId} onSelect={() => void perform(async () => { const messages = await apiClient.getMessages(conversationId!); if (!active()) return; const content = [`# ${conversationTitle || agent?.name || (vi ? 'Hội thoại' : 'Conversation')}`, ...messages.filter(message => message.role === 'user' || message.role === 'assistant').map(message => { const author = message.messageMetadata?.responding_agent?.name; const name = typeof author === 'string' && author.trim() ? author.replace(/\s+/g, ' ').trim() : (vi ? 'Trợ lý' : 'Assistant'); return `## ${message.role === 'user' ? (vi ? 'Bạn' : 'You') : name}\n\n${message.content}`; })].join('\n\n'); downloadBlob(new Blob([content], { type: 'text/markdown;charset=utf-8' }), 'conversation.md'); })}><Download size={15} className="mr-2" />{vi ? 'Tải hội thoại' : 'Download conversation'}</DropdownMenuItem>
      {agent && <><DropdownMenuSeparator />
      <DropdownMenuItem data-agent-action-clone disabled={!canWrite || busy || running} onSelect={() => void perform(async () => { const saved = await agentsApi.clone(workspaceId, agent, crypto.randomUUID(), `${agent.name.slice(0, 85)} (${vi ? 'bản sao' : 'copy'})`); if (active()) navigate(`/agents/${saved.id}?workspace_id=${workspaceId}&tab=configure`); })}><Copy size={15} className="mr-2" />{vi ? 'Nhân bản' : 'Clone'}</DropdownMenuItem>
      <DropdownMenuItem data-agent-status-toggle disabled={!canWrite || busy || running} onSelect={() => setConfirmation({ description: agent.status === 'enabled' ? (vi ? 'Tạm dừng Agent này? Các phiên đã lưu vẫn được giữ.' : 'Pause this Agent? Saved sessions are retained.') : (vi ? 'Bật lại Agent này?' : 'Enable this Agent again?'), run: async () => { const { name, description, icon, appearance, config } = agent; const saved = await agentsApi.update(workspaceId, agent.id, agent.current_revision, { name, description, icon, appearance, config, status: agent.status === 'enabled' ? 'disabled' : 'enabled' }); if (active()) onAgentSaved?.(saved); } })}>{agent.status === 'enabled' ? <Square size={15} className="mr-2" /> : <Play size={15} className="mr-2" />}{agent.status === 'enabled' ? (vi ? 'Tạm dừng Agent' : 'Pause Agent') : (vi ? 'Bật Agent' : 'Enable Agent')}</DropdownMenuItem>
      </>}
      <DropdownMenuSeparator /><DropdownMenuItem data-chat-delete-conversation className="text-destructive" disabled={!conversationId || !canWrite || busy || running} onSelect={() => setConfirmation({ description: vi ? 'Xóa hội thoại này? Tài liệu trong kho và Agent không bị xóa.' : 'Delete this conversation? Workspace documents and Agents are not deleted.', run: deleteConversation })}><Trash2 size={15} className="mr-2" />{vi ? 'Xóa hội thoại' : 'Delete conversation'}</DropdownMenuItem>
      {agent && <DropdownMenuItem data-agent-action-delete className="text-destructive" disabled={!canWrite || busy || running} onSelect={() => setConfirmation({ description: vi ? `Xóa Agent “${agent.name}”? Lịch sử cấu hình vẫn được giữ.` : `Delete “${agent.name}”? Configuration history is retained.`, run: async () => { await agentsApi.remove(workspaceId, agent); if (active()) navigate('/agents'); } })}><Trash2 size={15} className="mr-2" />{vi ? 'Xóa Agent' : 'Delete Agent'}</DropdownMenuItem>}
    </DropdownMenuContent></DropdownMenu>
    <AlertDialog open={Boolean(confirmation)} onOpenChange={open => { if (!open && !busy) setConfirmation(null); }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>{vi ? 'Xác nhận' : 'Confirm'}</AlertDialogTitle><AlertDialogDescription>{confirmation?.description}</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel disabled={busy}>{vi ? 'Hủy' : 'Cancel'}</AlertDialogCancel><AlertDialogAction data-agent-detail-confirm data-chat-action-confirm disabled={busy || blocked || running} onClick={() => { const action = confirmation?.run; setConfirmation(null); if (action && !running) void perform(action); }}>{vi ? 'Xác nhận' : 'Confirm'}</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
  </>;
}
