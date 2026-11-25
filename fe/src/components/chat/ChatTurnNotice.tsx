import type { ReactNode } from 'react';
import { RotateCcw, Square } from 'lucide-react';
import { Button } from '@/components/ui/button';

export function ChatTurnNotice({ status, unanswered, streaming, stopping, vi, onRetry, onStop, children }: {
  status?: string; unanswered: boolean; streaming: boolean; stopping: boolean; vi: boolean;
  onRetry: () => void; onStop: () => void; children?: ReactNode;
}) {
  if (streaming || !status && !unanswered) return null;
  const active = status === 'running';
  const queued = status === 'queued' || status === 'resume_queued';
  const waiting = status === 'waiting_human';
  const retry = unanswered && !active && !queued && !waiting;
  const label = active ? (vi ? 'Agent đang xử lý trên server.' : 'Agent is running on the server.')
    : queued ? (vi ? 'Đang chờ tiếp tục.' : 'Waiting to continue.')
    : waiting ? (vi ? 'Đang chờ câu trả lời làm rõ.' : 'Waiting for clarification.')
    : status === 'cancelled' ? (vi ? 'Đã dừng trả lời.' : 'Response stopped.')
    : status ? (vi ? 'Agent chưa hoàn tất. Có thể gửi lại yêu cầu.' : 'Agent did not finish. You can retry the request.')
    : (vi ? 'Tin nhắn cuối chưa có câu trả lời.' : 'The last message has no reply.');
  return <div data-chat-turn-notice data-agent-run-control={status ? '' : undefined}
    role="status" className="mb-2 rounded-lg border border-border px-3 py-2 text-xs">
    {active && children}
    <div className="flex min-w-0 items-center gap-2">
      <span className="min-w-0 flex-1 break-words">{label}</span>
      {active && <button type="button" className="workspace-icon-button shrink-0" disabled={stopping}
        onClick={onStop} title={vi ? 'Dừng Agent' : 'Stop Agent'} aria-label={vi ? 'Dừng Agent' : 'Stop Agent'}><Square size={13} /></button>}
      {retry && <Button type="button" size="sm" variant="outline" className="h-7 shrink-0 gap-1.5 px-2 text-xs"
        disabled={stopping} onClick={onRetry}><RotateCcw size={13} />{vi ? 'Gửi lại' : 'Retry'}</Button>}
    </div>
  </div>;
}
