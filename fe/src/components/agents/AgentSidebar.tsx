import { useEffect, useRef, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { Plus, RefreshCw, Sparkles } from 'lucide-react';
import { AGENT_DIRECTORY_CHANGED, agentsApi, type AgentDefinition, type AgentGroupEntry } from '@/lib/agentsApi';
import { useAuth } from '@/lib/auth';
import { useI18n } from '@/lib/i18n';
import { WORKSPACE_DATA_CHANGED_EVENT } from '@/lib/queryClient';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import { ConversationTimeline } from '@/components/deeptutor/ConversationTimeline';
import { AgentAvatar } from './AgentAvatar';
import styles from '@/components/deeptutor/workspace.module.css';

export function AgentSidebar({ onNavigate }: { onNavigate?: () => void }) {
  const { workspaceId } = useWorkspace();
  const { user } = useAuth();
  return workspaceId && user ? <ScopedAgentSidebar key={`${user.id}:${workspaceId}`} workspaceId={workspaceId} onNavigate={onNavigate} /> : null;
}

function ScopedAgentSidebar({ workspaceId, onNavigate }: { workspaceId: string; onNavigate?: () => void }) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const navigationKey = useLocation().key;
  const [agents, setAgents] = useState<AgentDefinition[]>([]);
  const [groups, setGroups] = useState<AgentGroupEntry[]>([]);
  const [counts, setCounts] = useState([0, 0]);
  const [error, setError] = useState('');
  const [revision, setRevision] = useState(0);
  const sequence = useRef(0);
  useEffect(() => {
    const refresh = () => setRevision(old => old + 1);
    const changed = (event: Event) => {
      const detail = (event as CustomEvent<{ workspaceId?: string; domains?: string[] }>).detail;
      if (detail?.workspaceId === workspaceId && detail.domains?.includes('conversations')) refresh();
    };
    window.addEventListener(AGENT_DIRECTORY_CHANGED, refresh);
    window.addEventListener(WORKSPACE_DATA_CHANGED_EVENT, changed);
    return () => { window.removeEventListener(AGENT_DIRECTORY_CHANGED, refresh); window.removeEventListener(WORKSPACE_DATA_CHANGED_EVENT, changed); };
  }, [workspaceId]);
  useEffect(() => {
    const current = ++sequence.current;
    setError('');
    void Promise.all([agentsApi.list(workspaceId), agentsApi.groups(workspaceId)]).then(([personal, rooms]) => {
      if (sequence.current !== current) return;
      setAgents(personal.items.filter(agent => agent.status === 'enabled'));
      setGroups(rooms.items);
      setCounts([personal.total, rooms.total]);
    }).catch(cause => { if (sequence.current === current) setError(cause instanceof Error ? cause.message : 'Could not load Agents'); });
    return () => { sequence.current += 1; };
  }, [workspaceId, revision, navigationKey]);
  return <div data-agent-sidebar className={styles.agentSidebar}>
    {error && <div role="alert" className="flex items-center gap-1 text-xs text-destructive"><span className="min-w-0 flex-1 break-words">{error}</span><button type="button" className="workspace-icon-button" onClick={() => setRevision(old => old + 1)} aria-label={vi ? 'Thử lại' : 'Retry'}><RefreshCw size={14} /></button></div>}
    <section><div className="mb-1 flex items-center gap-2 text-xs text-muted-foreground"><span className="mr-auto">Agent <span>{counts[0]}</span></span><Link to="/agents?view=personal" onClick={onNavigate}>{vi ? 'Tất cả' : 'All'}</Link><Link className="workspace-icon-button" to="/agents?view=personal&new=1" onClick={onNavigate} title={vi ? 'Tạo Agent' : 'Create Agent'} aria-label={vi ? 'Tạo Agent' : 'Create Agent'}><Plus size={14} /></Link></div>
      <div className="grid grid-cols-3 gap-1">{agents.slice(0, 6).map(agent => <Link key={agent.id} to={`/agents/${agent.id}?workspace_id=${workspaceId}`} onClick={onNavigate} title={agent.name} className="flex min-w-0 flex-col items-start gap-1 rounded-md px-2 py-1 hover:bg-muted/50"><AgentAvatar agent={agent} size={30} /><span className="w-full truncate text-xs text-muted-foreground">{agent.name}</span></Link>)}</div>
    </section>
    <section><div className="mb-1 flex items-center gap-2 text-xs text-muted-foreground"><span className="mr-auto">{vi ? 'Nhóm' : 'Groups'} {counts[1]}</span><Link to="/agents?view=groups" onClick={onNavigate}>{vi ? 'Tất cả' : 'All'}</Link><Link to="/agents?view=groups&new=1" className="workspace-icon-button" title={vi ? 'Tạo nhóm' : 'Create group'} aria-label={vi ? 'Tạo nhóm' : 'Create group'} onClick={onNavigate}><Plus size={14} /></Link></div>
      {groups.slice(0, 6).map(group => <Link key={group.conversation_id} to={`/chat?workspace_id=${workspaceId}&conversation_id=${group.conversation_id}&agent_group=1`} onClick={onNavigate} title={group.name} className="flex min-h-8 min-w-0 items-center gap-2 rounded-md px-2 py-1 text-xs text-muted-foreground hover:bg-muted/50"><AgentAvatar agent={{ id: group.conversation_id, name: group.name, appearance: group.config.appearance }} size={20} /><span className="min-w-0 truncate">{group.name}</span></Link>)}
    </section>
    <Link to="/agents?view=skills" onClick={onNavigate} className="flex min-h-8 items-center gap-2 rounded-md px-2 text-xs text-muted-foreground hover:bg-muted/50"><Sparkles size={14} />Skills</Link>
    <ConversationTimeline onSelect={onNavigate} />
  </div>;
}
