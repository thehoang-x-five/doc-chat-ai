import { useState } from 'react';
import { Check, Copy } from 'lucide-react';
import type { ChatRuntimeMetadata } from '@/lib/api';
import { MessageContent } from '@/components/chat/MessageContent';
import { AgentAvatar } from './AgentAvatar';
import { AgentFileDownload } from './AgentFileDownload';

type Exchange = NonNullable<ChatRuntimeMetadata['collaboration']>[number];

export function AgentReplies({ exchanges, vi }: { exchanges: Exchange[]; vi: boolean }) {
  const [copied, setCopied] = useState<string | null>(null);
  const [copyError, setCopyError] = useState('');
  // One delivery owns its reply and files; separate calls to the same Agent stay separate.
  const deliveries = new Map<string, { id: string; author: Exchange['author']; messages: Exchange[] }>();
  for (const exchange of exchanges) {
    if (!['response', 'question', 'file'].includes(exchange.kind)) continue;
    const key = exchange.actor_run_id || exchange.id;
    const delivery = deliveries.get(key) || { id: key, author: exchange.author, messages: [] };
    delivery.messages.push(exchange);
    deliveries.set(key, delivery);
  }
  return <>{Array.from(deliveries.values()).map(delivery => <section key={delivery.id} data-agent-reply={delivery.author.id} data-actor-run={delivery.id} className="flex max-w-full items-start gap-2.5 sm:max-w-[85%]">
    <AgentAvatar agent={delivery.author} />
    <div className="min-w-0 flex-1">
      <p className="mb-1 text-xs text-muted-foreground">{delivery.author.name}</p>
      <div className="space-y-2 rounded-lg border border-border/70 bg-muted/50 px-3 py-3 text-sm [overflow-wrap:anywhere]">
        {delivery.messages.map(exchange => <div key={exchange.id} data-agent-message={exchange.id}>{exchange.artifact ? <AgentFileDownload id={exchange.artifact.artifact_id} filename={exchange.artifact.filename} /> : <MessageContent content={exchange.content} />}</div>)}
      </div>
      {delivery.messages.some(message => message.kind !== 'file') && <button type="button" className="workspace-icon-button mt-1" title={vi ? 'Sao chép trả lời' : 'Copy reply'} aria-label={`${vi ? 'Sao chép trả lời của' : 'Copy reply from'} ${delivery.author.name}`} onClick={() => {
        const text = delivery.messages.filter(message => message.kind !== 'file').map(message => message.content).join('\n\n');
        void navigator.clipboard.writeText(text).then(() => { setCopied(delivery.id); setCopyError(''); }).catch(() => setCopyError(vi ? 'Không thể sao chép.' : 'Could not copy.'));
      }}>{copied === delivery.id ? <Check size={14} /> : <Copy size={14} />}</button>}
    </div>
  </section>)}{copyError && <p role="alert" className="text-xs text-destructive">{copyError}</p>}</>;
}
