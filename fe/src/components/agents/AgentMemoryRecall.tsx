import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Loader2, RefreshCw } from 'lucide-react';
import { agentsApi, type AgentMemoryScope } from '@/lib/agentsApi';
import { useAuth } from '@/lib/auth';
import type { ContextUsage } from '@/lib/api';
import { ContextUsageSummary } from './ContextUsageSummary';

export function AgentMemoryRecall({ workspaceId, scope, targetId, conversationId, currentQuery = '', usage, active, vi }: {
  workspaceId: string; scope: AgentMemoryScope; targetId: string; conversationId?: string | null;
  currentQuery?: string; usage?: ContextUsage; active: boolean; vi: boolean;
}) {
  const { user } = useAuth();
  const [autoRecall, setAutoRecall] = useState(true);
  const query = currentQuery.trim().slice(0, 1000);
  const enabled = Boolean(active && autoRecall && conversationId && query && user);
  const recall = useQuery({
    queryKey: ['agent-memory-recall', user?.id, workspaceId, scope, targetId, conversationId, query],
    queryFn: () => agentsApi.recallMemories(workspaceId, scope, targetId, query),
    enabled, gcTime: 0, staleTime: 0, retry: false,
  });
  return <div data-agent-memory-recall className="min-w-0 space-y-3 border-b border-border pb-3">
    <label className="flex items-center gap-2 text-xs"><input data-agent-memory-auto type="checkbox" checked={autoRecall} onChange={event => setAutoRecall(event.target.checked)} title={vi ? 'Hiển thị gợi nhớ, không thay đổi quyền của Agent' : 'Show recall without changing Agent permissions'} />{vi ? 'Gợi nhớ theo hội thoại' : 'Recall from conversation'}</label>
    {autoRecall && <>
      {query && conversationId ? <>
        <div className="min-w-0 text-xs text-muted-foreground"><span>{vi ? 'Theo câu hỏi gần nhất' : 'Latest question'}</span><p data-agent-recall-query className="mt-1 line-clamp-2 break-words [overflow-wrap:anywhere]" title={query}>{query}</p></div>
        <div className="flex items-center gap-2 text-xs"><h3 className="mr-auto font-medium">{vi ? 'Ghi nhớ liên quan' : 'Related memories'}</h3>{enabled && !recall.isPending && !recall.isError && <span className="text-muted-foreground">{recall.data?.items.length || 0}</span>}</div>
        {enabled && recall.isFetching ? <Loader2 size={15} role="status" aria-label={vi ? 'Đang gợi nhớ' : 'Recalling memories'} className="animate-spin text-muted-foreground" /> : enabled && recall.isError ? <div role="alert" className="flex items-center gap-2 text-xs text-destructive"><p className="min-w-0 flex-1">{vi ? 'Không tải được gợi nhớ.' : 'Could not load recall.'}</p><button type="button" className="workspace-icon-button" onClick={() => void recall.refetch()} title={vi ? 'Thử lại gợi nhớ' : 'Retry recall'} aria-label={vi ? 'Thử lại gợi nhớ' : 'Retry recall'}><RefreshCw size={14} /></button></div> : enabled && <>
          {recall.data?.items.map(item => <p key={`${item.id}:${item.revision}`} data-agent-recalled-memory={item.id} className="whitespace-pre-wrap break-words border-l-2 border-border pl-3 text-xs leading-relaxed [overflow-wrap:anywhere]">{item.content}</p>)}
          {!recall.data?.items.length && <p className="text-xs text-muted-foreground">{vi ? 'Chưa có ghi nhớ liên quan.' : 'No related memories.'}</p>}
        </>}
      </> : <p className="text-xs text-muted-foreground">{vi ? 'Chưa có câu hỏi trong hội thoại này.' : 'No question in this conversation yet.'}</p>}
    </>}
    {usage?.memory_scope === scope && <ContextUsageSummary usage={usage} vi={vi} />}
  </div>;
}
