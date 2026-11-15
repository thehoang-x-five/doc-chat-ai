import type { ReactNode } from 'react';
import type { ChatRuntimeMetadata } from '@/lib/api';
import { MessageContent } from '@/components/chat/MessageContent';
import { AgentAvatar } from './AgentAvatar';
import { AgentFileDownload } from './AgentFileDownload';
import { AgentReplyMetadata } from './AgentReplyMetadata';
import { SourcePolicyNotice } from '@/components/chat/SourcePolicyNotice';

type Exchange = NonNullable<ChatRuntimeMetadata['collaboration']>[number];

export function AgentReplies({ exchanges, vi, coordinatorId, renderActions }: { exchanges: Exchange[]; vi: boolean; coordinatorId?: string; renderActions?: (exchange: Exchange) => ReactNode }) {
  // One delivery owns its reply and files; separate calls to the same Agent stay separate.
  const deliveries = new Map<string, { id: string; author: Exchange['author']; messages: Exchange[] }>();
  for (const exchange of exchanges) {
    if (!['response', 'question', 'file'].includes(exchange.kind)) continue;
    const key = exchange.actor_run_id || exchange.id;
    const delivery = deliveries.get(key) || { id: key, author: exchange.author, messages: [] };
    delivery.messages.push(exchange);
    deliveries.set(key, delivery);
  }
  return <>{Array.from(deliveries.values()).map(delivery => {
    return <section key={delivery.id} data-agent-reply={delivery.author.id} data-actor-run={delivery.id} className="flex max-w-full items-start gap-2.5 sm:max-w-[85%]">
    <AgentAvatar agent={delivery.author} />
    <div className="min-w-0 flex-1">
      <p className="mb-2 flex min-h-7 flex-wrap items-center gap-2 text-xs text-muted-foreground"><span className="min-w-0 [overflow-wrap:anywhere]">{delivery.author.name}</span>{delivery.author.id === coordinatorId && <span className="text-[11px] text-primary">{vi ? 'Trưởng nhóm' : 'Team lead'}</span>}</p>
      <div data-answer-body className="space-y-2 text-sm [overflow-wrap:anywhere]">
        {delivery.messages.map(exchange => <div key={exchange.id} id={`agent-answer-${exchange.id}`} data-agent-message={exchange.id}>{exchange.artifact ? <AgentFileDownload id={exchange.artifact.artifact_id} filename={exchange.artifact.filename} /> : <><MessageContent content={exchange.content} /><SourcePolicyNotice policy={exchange.source_policy} vi={vi} /><AgentReplyMetadata metrics={exchange.metrics} vi={vi} />{renderActions?.(exchange)}</>}</div>)}
      </div>
    </div>
  </section>; })}</>;
}
