import type { ChatRuntimeMetadata } from './api';

type Exchange = NonNullable<ChatRuntimeMetadata['collaboration']>[number];

export function partitionAgentFiles(exchanges: Exchange[], authorId?: string, actorRunId?: string) {
  const peerReplies = new Set(exchanges.filter(item => ['response', 'question'].includes(item.kind)).map(item => item.actor_run_id));
  const rootFiles = exchanges.filter(item => item.artifact && item.author.id === authorId &&
    (actorRunId ? item.actor_run_id === actorRunId : !peerReplies.has(item.actor_run_id)));
  const rootIds = new Set(rootFiles.map(item => item.id));
  return { rootFiles, peerExchanges: exchanges.filter(item => !rootIds.has(item.id)) };
}
