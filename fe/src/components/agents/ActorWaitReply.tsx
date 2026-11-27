import { useEffect, useRef, useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Check, Loader2, RefreshCw, Send, Square, X } from 'lucide-react';
import { apiClient } from '@/lib/api';
import { useAuth } from '@/lib/auth';
import { sessionGeneration } from '@/lib/sessionScope';
import { parseActorWait } from '@/lib/actorWait';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';

export function ActorWaitReply({ value, messageId, vi, onComplete }: {
  value: unknown; messageId: string; vi: boolean; onComplete: () => unknown;
}) {
  const seed = parseActorWait(value);
  const { user } = useAuth();
  const scope = [user?.id, sessionGeneration(), seed?.id].join(':');
  return seed && seed.question_message_id === messageId
    ? <WaitReply key={scope} runId={seed.run_id} waitId={seed.id} messageId={messageId} vi={vi} onComplete={onComplete} /> : null;
}

function WaitReply({ runId, waitId, messageId, vi, onComplete }: {
  runId: string; waitId: string; messageId: string; vi: boolean; onComplete: () => unknown;
}) {
  const { user } = useAuth();
  const generation = sessionGeneration();
  const scope = [user?.id, generation, runId, waitId].join(':');
  const key = ['actor-wait', scope];
  const client = useQueryClient();
  const [text, setText] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(false);
  const retry = useRef<{ content: string; key: string } | null>(null);
  const active = useRef(scope);
  const notified = useRef(false);
  useEffect(() => { active.current = scope; return () => { active.current = ''; }; }, [scope]);
  const query = useQuery({
    queryKey: key, enabled: Boolean(user), retry: false, refetchOnWindowFocus: true,
    queryFn: async ({ signal }) => {
      const data = parseActorWait(await apiClient.request(
        `/api/v1/agent-runs/${runId}/wait/${waitId}`, { signal, cache: 'no-store' }, true));
      if (!data || data.run_id !== runId || data.id !== waitId || data.question_message_id !== messageId) throw new Error('Wait scope changed');
      return data;
    },
    refetchInterval: query => ['queued', 'running'].includes(query.state.data?.status || '') ? 1500 : false,
  });
  const data = query.isError ? undefined : query.data;
  useEffect(() => {
    if (data?.status === 'answered' && !notified.current) { notified.current = true; void onComplete(); }
  }, [data?.status, onComplete]);
  const current = () => active.current === scope && sessionGeneration() === generation;
  async function submit() {
    if (!data || busy || data.status !== 'pending' || data.kind !== 'recovery' && !text.trim()) return;
    const content = data.kind === 'recovery' ? 'Continue from the saved checkpoint without repeating uncertain side effects.' : text.trim();
    if (retry.current?.content !== content) retry.current = { content, key: crypto.randomUUID() };
    setBusy(true); setError(false);
    try {
      const next = parseActorWait(await apiClient.request(
        `/api/v1/agent-runs/${runId}/wait/${waitId}/reply`, {
          method: 'POST', body: JSON.stringify({ content, expected_revision: data.revision, idempotency_key: retry.current.key }),
        }, true));
      if (!next || next.run_id !== runId || next.id !== waitId) throw new Error('Wait scope changed');
      if (current()) { client.setQueryData(key, next); setText(''); }
    } catch { if (current()) { setError(true); void query.refetch(); } }
    finally { if (current()) setBusy(false); }
  }
  async function stop() {
    if (busy) return;
    setBusy(true); setError(false);
    try { await apiClient.stopAgentRun(runId); if (current()) await query.refetch(); }
    catch { if (current()) setError(true); }
    finally { if (current()) setBusy(false); }
  }
  async function decide(decision: 'approve' | 'reject') {
    if (!data?.proposed_action || data.kind !== 'approval' || data.status !== 'pending' || busy) return;
    const content = decision + ':' + data.proposed_action.payload_hash;
    if (retry.current?.content !== content) retry.current = { content, key: crypto.randomUUID() };
    setBusy(true); setError(false);
    try {
      const next = parseActorWait(await apiClient.request(
        `/api/v1/agent-runs/${runId}/wait/${waitId}/decision`, {
          method: 'POST', body: JSON.stringify({ decision, expected_revision: data.revision,
            expected_action_hash: data.proposed_action.payload_hash, idempotency_key: retry.current.key }),
        }, true));
      if (!next || next.run_id !== runId || next.id !== waitId || next.kind !== 'approval') throw new Error('Wait scope changed');
      if (current()) client.setQueryData(key, next);
    } catch { if (current()) { setError(true); void query.refetch(); } }
    finally { if (current()) setBusy(false); }
  }
  if (!user) return null;
  const label = vi ? 'Trả lời làm rõ' : 'Reply to clarification';
  const expired = data && Date.parse(data.expires_at) <= Date.now();
  return <section data-actor-wait className="mt-3 min-w-0 max-w-xl space-y-2 border-t border-border pt-3 text-sm">
    {query.isPending && <Loader2 size={16} className="animate-spin text-muted-foreground" aria-label={vi ? 'Đang tải' : 'Loading'} />}
    {(query.isError || error) && <div className="flex items-center gap-2 text-muted-foreground" role="alert">
      <span className="min-w-0 break-words">{vi ? 'Chưa xác nhận được trạng thái.' : 'Status could not be confirmed.'}</span>
      <Button size="icon" variant="outline" className="h-7 w-7 shrink-0" onClick={() => void query.refetch()} title={vi ? 'Kiểm tra lại' : 'Check status'} aria-label={vi ? 'Kiểm tra lại' : 'Check status'}><RefreshCw size={14} /></Button>
    </div>}
    {data?.kind === 'approval' && data.proposed_action && <div className="min-w-0 space-y-1 break-words text-xs">
      <p className="font-medium text-sm">{data.proposed_action.arguments.title || data.proposed_action.arguments.filename}</p>
      <p className="text-muted-foreground">{data.proposed_action.tool === 'create_study_artifact:v1' ? `${data.proposed_action.arguments.artifact_type?.replace(/_/g, ' ')} · ${data.proposed_action.arguments.count ?? 8} · ` : ''}{data.proposed_action.model || 'Auto'}</p>
      {data.proposed_action.arguments.instruction && <p className="whitespace-pre-wrap">{data.proposed_action.arguments.instruction}</p>}
      {data.proposed_action.arguments.content && <details><summary className="cursor-pointer text-muted-foreground">{vi ? 'Nội dung' : 'Content'}</summary><pre className="mt-1 max-h-48 overflow-auto whitespace-pre-wrap break-words font-sans">{data.proposed_action.arguments.content}</pre></details>}
      <details><summary className="cursor-pointer text-muted-foreground">{vi ? 'Học liệu' : 'Sources'} · {data.proposed_action.sources.length}</summary>
        <ul className="mt-1 list-inside list-disc">{data.proposed_action.sources.map(source => <li key={source.id}>{source.title}</li>)}</ul>
      </details>
      {data.status === 'pending' && !expired && <div className="flex flex-wrap items-center gap-2 pt-1">
        <Button data-action-approve variant="outline" size="sm" className="h-7 gap-1.5 px-2 text-xs" disabled={busy} onClick={() => void decide('approve')}><Check size={13} />{vi ? 'Duyệt' : 'Approve'}</Button>
        <Button data-action-reject variant="outline" size="sm" className="h-7 gap-1.5 px-2 text-xs" disabled={busy} onClick={() => void decide('reject')}><X size={13} />{vi ? 'Từ chối' : 'Reject'}</Button>
        <Button size="icon" variant="outline" className="h-7 w-7" disabled={busy} onClick={() => void stop()} title={vi ? 'Dừng' : 'Stop'} aria-label={vi ? 'Dừng' : 'Stop'}><Square size={12} /></Button>
      </div>}
      {data.decision && <p className="text-muted-foreground">{data.decision === 'approve' ? vi ? 'Đã duyệt' : 'Approved' : vi ? 'Đã từ chối' : 'Rejected'}</p>}
    </div>}
    {data?.kind === 'recovery' && data.status === 'pending' && !expired && <div data-actor-recovery className="space-y-2 text-xs">
      {data.recovery?.unknown_actions.map((action, index) => <p key={index} className="break-words text-muted-foreground">{action.tool} · {vi ? 'Chưa xác nhận kết quả' : 'Outcome unknown'}</p>)}
      <div className="flex gap-2"><Button size="sm" variant="outline" className="h-7 px-2 text-xs" disabled={busy} onClick={() => void submit()}>{vi ? 'Tiếp tục' : 'Continue'}</Button><Button size="icon" variant="outline" className="h-7 w-7" disabled={busy} onClick={() => void stop()} title={vi ? 'Dừng' : 'Stop'} aria-label={vi ? 'Dừng' : 'Stop'}><Square size={12} /></Button></div>
    </div>}
    {data?.status === 'pending' && data.kind !== 'approval' && data.kind !== 'recovery' && !expired && <form className="flex items-end gap-2" onSubmit={event => { event.preventDefault(); void submit(); }}>
      <Textarea value={text} onChange={event => setText(event.target.value)} maxLength={2000} rows={2}
        className="min-h-16 min-w-0 resize-y text-sm" aria-label={label} placeholder={label} disabled={busy} />
      <Button type="submit" size="icon" variant="outline" className="h-8 w-8 shrink-0" disabled={busy || !text.trim()} title={label} aria-label={label}>
        {busy ? <Loader2 size={14} className="animate-spin" /> : <Send size={14} />}
      </Button>
      <Button type="button" size="icon" variant="outline" className="h-8 w-8 shrink-0" onClick={() => void stop()} disabled={busy} title={vi ? 'Dừng' : 'Stop'} aria-label={vi ? 'Dừng' : 'Stop'}><Square size={13} /></Button>
    </form>}
    {data && ['queued', 'running'].includes(data.status) && <div className="flex items-center gap-2 text-muted-foreground" role="status">
      <Loader2 size={14} className="animate-spin" /><span>{vi ? 'Đang tiếp tục' : 'Continuing'}</span>
      <Button size="icon" variant="outline" className="h-7 w-7" disabled={busy} onClick={() => void stop()} title={vi ? 'Dừng' : 'Stop'} aria-label={vi ? 'Dừng' : 'Stop'}><Square size={12} /></Button>
    </div>}
    {data && (expired && data.status === 'pending' || ['cancelled', 'failed', 'expired', 'superseded'].includes(data.status)) &&
      <p className="text-xs text-muted-foreground">{vi ? 'Điểm chờ này đã đóng.' : 'This checkpoint is closed.'}</p>}
  </section>;
}
