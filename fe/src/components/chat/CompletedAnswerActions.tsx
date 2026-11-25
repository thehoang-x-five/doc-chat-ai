import type { ReactNode } from 'react';
import type { AgentGroup } from '@/lib/agentsApi';
import { AnswerActions } from './AnswerActions';
import { FeedbackButtons } from './FeedbackButtons';
import { GroupAnswerPin } from '@/components/agents/GroupAnswerPin';
import { DocumentExportMenu } from './DocumentExportMenu';

export function CompletedAnswerActions({ ready, messageId, exchangeId, sourceRunId, conversationId, workspaceId, content, vi, group, active, onGroupSaved, onNotebook, children, exportAvailable = true }: {
  ready: boolean; messageId: string; exchangeId?: string; sourceRunId?: string; conversationId: string; workspaceId?: string;
  content: string; vi: boolean; group?: AgentGroup; active: boolean;
  onGroupSaved: (group: AgentGroup) => void; onNotebook?: (content: string) => void; children?: ReactNode; exportAvailable?: boolean;
}) {
  if (!ready) return null;
  return <AnswerActions content={content} vi={vi} onNotebook={onNotebook}>
    <FeedbackButtons messageId={messageId} exchangeId={exchangeId} sourceRunId={sourceRunId} conversationId={conversationId} content={content} hideCopy />
    {workspaceId && exportAvailable && <DocumentExportMenu workspaceId={workspaceId} conversationId={conversationId} messageId={messageId} exchangeId={exchangeId} sourceRunId={sourceRunId} vi={vi} />}
    {group && workspaceId && <GroupAnswerPin workspaceId={workspaceId} conversationId={conversationId} messageId={messageId} exchangeId={exchangeId} sourceRunId={sourceRunId} content={content} group={group} active={active} disabled={false} onSaved={onGroupSaved} />}
    {children}
  </AnswerActions>;
}
