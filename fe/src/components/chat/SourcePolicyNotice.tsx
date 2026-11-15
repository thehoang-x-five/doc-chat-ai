import { useEffect, useRef, useState } from 'react';
import { ExternalLink, Globe, Loader2, ShieldX } from 'lucide-react';
import { apiClient, type SourcePolicy } from '@/lib/api';
import { publicSourceUrl, sourcePolicyLabel } from '@/lib/sourcePolicy';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';

type ResearchTarget = { workspaceId: string; conversationId: string; agentId?: string; agentRevision?: number; onReady: (id: string) => void };

export function SourcePolicyNotice({ policy, vi, research, active = true, canSearch = true }: {
  policy?: SourcePolicy; vi: boolean; research?: ResearchTarget; active?: boolean; canSearch?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [consent, setConsent] = useState(false);
  const [available, setAvailable] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [pack, setPack] = useState<string>();
  const generation = useRef(0);
  const scope = `${research?.workspaceId}:${research?.conversationId}:${research?.agentId}:${research?.agentRevision}`;
  useEffect(() => {
    const fence = generation;
    setOpen(false); setQuery(''); setConsent(false); setError(''); setBusy(false); setPack(undefined);
    return () => { fence.current++; };
  }, [scope]);
  useEffect(() => { if (!active) { generation.current++; setOpen(false); setBusy(false); } }, [active]);
  useEffect(() => {
    if (!open || !active) return;
    const ticket = generation.current, session = sessionGeneration();
    let alive = true;
    setAvailable(null);
    void apiClient.request<{ available: boolean }>('/api/v1/chat/research/capabilities', {}, true).then(value => {
      if (alive && ticket === generation.current && isCurrentSession(session)) setAvailable(value.available);
    }).catch(cause => { if (alive && ticket === generation.current && isCurrentSession(session)) setError(String(cause)); });
    return () => { alive = false; };
  }, [open, active]);
  if (!policy) return null;
  async function search() {
    if (!research || !active || !canSearch || busy || !consent || !available || query.trim().length < 3) return;
    const ticket = ++generation.current, session = sessionGeneration();
    setBusy(true); setError('');
    try {
      const value = await apiClient.request<{ id: string }>('/api/v1/chat/research', { method: 'POST', body: JSON.stringify({
        workspace_id: research.workspaceId, conversation_id: research.conversationId,
        agent_id: research.agentId, agent_revision: research.agentRevision, consent: true, queries: [query.trim()],
      }) }, true, 35000);
      if (ticket === generation.current && isCurrentSession(session)) { setPack(value.id); setConsent(false); setOpen(false); research.onReady(value.id); }
    } catch (cause) { if (ticket === generation.current && isCurrentSession(session)) setError(cause instanceof Error ? cause.message : String(cause)); }
    finally { if (ticket === generation.current && isCurrentSession(session)) setBusy(false); }
  }
  async function revoke() {
    if (!pack || !research || busy || !active) return;
    const ticket = ++generation.current, session = sessionGeneration();
    setBusy(true); setError('');
    try {
      await apiClient.request(`/api/v1/chat/research/${pack}?workspace_id=${research.workspaceId}&conversation_id=${research.conversationId}`, { method: 'DELETE' }, true);
      if (ticket === generation.current && isCurrentSession(session)) setPack(undefined);
    } catch (cause) { if (ticket === generation.current && isCurrentSession(session)) setError(String(cause)); }
    finally { if (ticket === generation.current && isCurrentSession(session)) setBusy(false); }
  }
  return <div data-source-policy={policy.state} className="my-2 min-w-0 space-y-1 text-xs text-muted-foreground [overflow-wrap:anywhere]">
    <div className="flex flex-wrap items-center gap-2"><span>{sourcePolicyLabel(policy, vi)}</span>
      {research && !policy.source_only && policy.next_action === 'offer_web' && <Popover modal={false} open={active && open} onOpenChange={value => { if (!busy) setOpen(value); }}>
        <PopoverTrigger asChild><button type="button" disabled={!active || !canSearch || busy} className="workspace-icon-button" title={vi ? 'Tìm nguồn trên web' : 'Find web sources'} aria-label={vi ? 'Tìm nguồn trên web' : 'Find web sources'}><Globe size={14} /></button></PopoverTrigger>
        <PopoverContent side="top" align="start" collisionPadding={12} className="w-[min(360px,calc(100vw-24px))] space-y-3 p-3" data-web-consent>
          <h4 className="text-sm font-normal">{vi ? 'Tìm nguồn công khai' : 'Find public sources'}</h4>
          <label className="block space-y-1 text-xs">{vi ? 'Truy vấn sẽ gửi đến Brave Search' : 'Query sent to Brave Search'}<textarea rows={3} maxLength={200} value={query} disabled={busy} onChange={event => { setQuery(event.target.value); setConsent(false); }} className="w-full resize-y rounded-md border border-border bg-background p-2 text-sm text-foreground" /></label>
          <label className="flex items-start gap-2 text-xs"><input type="checkbox" checked={consent} disabled={busy} onChange={event => setConsent(event.target.checked)} className="mt-0.5 accent-primary" /><span>{vi ? 'Cho phép gửi truy vấn trên và đọc tối đa 4 trang công khai trong lượt này.' : 'Allow this query to be sent and up to 4 public pages read for this turn.'}</span></label>
          {available === false && <p className="text-xs">{vi ? 'Dịch vụ tìm kiếm web chưa được cấu hình.' : 'Web search is not configured.'}</p>}
          {error && <p role="alert" className="text-xs text-destructive">{error}</p>}
          <button type="button" disabled={!available || !consent || query.trim().length < 3 || busy} onClick={() => void search()} className="flex w-full items-center justify-center gap-2 rounded-md bg-primary p-2 text-xs text-primary-foreground disabled:opacity-50">{busy ? <Loader2 size={14} className="animate-spin" /> : <Globe size={14} />}{vi ? 'Tìm nguồn' : 'Search'}</button>
        </PopoverContent>
      </Popover>}
      {pack && research && <button type="button" disabled={busy || !active} onClick={() => void revoke()} className="workspace-icon-button" title={vi ? 'Thu hồi quyền dùng nguồn web' : 'Revoke web sources'} aria-label={vi ? 'Thu hồi quyền dùng nguồn web' : 'Revoke web sources'}><ShieldX size={14} /></button>}
    </div>
    {policy.sources?.filter(source => source.origin === 'web' && publicSourceUrl(source.url)).map(source => <a key={source.id} href={publicSourceUrl(source.url)} target="_blank" rel="noopener noreferrer" className="flex max-w-full items-center gap-1 hover:text-foreground"><ExternalLink size={12} className="shrink-0" /><span className="truncate">{source.title || source.url}</span></a>)}
    {!open && error && <p role="alert" className="text-xs text-destructive">{error}</p>}
  </div>;
}
