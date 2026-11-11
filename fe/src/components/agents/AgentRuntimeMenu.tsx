// Resource inspection adapted from DeepTutor ComposerTray (Apache-2.0).
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Loader2, RefreshCw, Sparkles, Wrench } from 'lucide-react';
import { agentsApi, type AgentCatalog, type AgentDefinition, type AgentGroupConfig } from '@/lib/agentsApi';
import { useI18n } from '@/lib/i18n';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';

export function AgentRuntimeMenu({ workspaceId, agent, group, disabled, active = true }: {
  workspaceId: string; agent: AgentDefinition | null; group?: AgentGroupConfig; disabled: boolean; active?: boolean;
}) {
  const { language } = useI18n();
  const vi = language === 'vi';
  const [open, setOpen] = useState<'skills' | 'tools' | null>(null);
  const [catalog, setCatalog] = useState<AgentCatalog | null>(null);
  const [coordinator, setCoordinator] = useState<AgentDefinition | null>(null);
  const [error, setError] = useState('');
  const [revision, setRevision] = useState(0);
  const recipient = agent || (coordinator?.id === group?.coordinator_id ? coordinator : null);
  const skillIds = [...new Set([...(recipient?.config.skill_ids || []), ...(group?.skill_ids || [])])];
  const toolIds = recipient?.config.tool_ids || [];
  useEffect(() => {
    if (!open || !active) return;
    let current = true;
    setCatalog(null); setError('');
    void Promise.all([agentsApi.catalog(workspaceId), !agent && group?.coordinator_id ? agentsApi.get(workspaceId, group.coordinator_id) : Promise.resolve(null)]).then(([value, lead]) => { if (current) { setCatalog(value); setCoordinator(lead); } })
      .catch(cause => { if (current) setError(cause instanceof Error ? cause.message : String(cause)); });
    return () => { current = false; };
  }, [open, active, workspaceId, revision, agent, group?.coordinator_id]);
  useEffect(() => { if (!active) setOpen(null); }, [active]);
  return <>{(['skills', 'tools'] as const).map(kind => <Popover key={kind} modal={false} open={active && open === kind} onOpenChange={value => setOpen(value ? kind : null)}>
    <PopoverTrigger asChild><button type="button" className="workspace-icon-button" data-chat-runtime-menu={kind} disabled={disabled} aria-label={kind === 'skills' ? (vi ? 'Kỹ năng đang gắn' : 'Bound skills') : (vi ? 'Công cụ của Agent' : 'Agent tools')} title={kind === 'skills' ? (vi ? 'Kỹ năng đang gắn' : 'Bound skills') : (vi ? 'Công cụ của Agent' : 'Agent tools')}>{kind === 'skills' ? <Sparkles size={15} /> : <Wrench size={15} />}</button></PopoverTrigger>
    <PopoverContent side="top" align="start" collisionPadding={12} className="w-[min(320px,calc(100vw-24px))] p-3" data-chat-runtime-panel={kind}>
      <div className="mb-3 flex min-w-0 items-center gap-2 text-sm"><span className="min-w-0 flex-1 truncate">{kind === 'skills' ? (vi ? 'Kỹ năng đang gắn' : 'Bound skills') : (vi ? 'Công cụ của Agent' : 'Agent tools')}</span><span className="text-xs text-muted-foreground">{kind === 'skills' ? skillIds.length : toolIds.length}</span></div>
      {!catalog && !error && <Loader2 size={16} className="animate-spin" role="status" />}
      {error && <div role="alert" className="flex items-center gap-2 text-xs text-destructive"><span className="min-w-0 flex-1 break-words">{error}</span><button type="button" className="workspace-icon-button" onClick={() => setRevision(value => value + 1)} aria-label={vi ? 'Thử lại' : 'Retry'}><RefreshCw size={14} /></button></div>}
      <ul className="max-h-64 space-y-2 overflow-y-auto text-xs">{(kind === 'skills' ? skillIds : toolIds).map(id => <li key={id} className="break-words rounded-md bg-muted/40 px-2 py-2">{kind === 'skills' ? catalog?.skills?.find(skill => skill.id === id)?.name || id : id}</li>)}</ul>
      {!(kind === 'skills' ? skillIds : toolIds).length && <p className="py-2 text-xs text-muted-foreground">{agent || group ? (vi ? 'Chưa có mục nào được gắn.' : 'No resources bound.') : (vi ? 'Chat mặc định · Chưa chọn Agent.' : 'Default chat · No Agent selected.')}</p>}
      <Link to={kind === 'skills' ? '/agents?view=skills' : recipient ? `/agents/${recipient.id}?workspace_id=${workspaceId}&tab=configure` : '/agents'} onClick={() => setOpen(null)} className="mt-3 block text-xs text-primary">{kind === 'skills' ? (vi ? 'Quản lý Skills' : 'Manage skills') : (vi ? 'Cấu hình Agent' : 'Configure Agent')}</Link>
    </PopoverContent>
  </Popover>)}</>;
}
