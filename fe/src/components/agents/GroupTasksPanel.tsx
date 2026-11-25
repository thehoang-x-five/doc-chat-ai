import { useMemo, useState } from 'react';
import { CheckCircle2, Circle, CircleHelp, Clock3, Loader2, XCircle } from 'lucide-react';
import type { AgentIdentity } from '@/lib/agentIdentity';
import { groupTaskTurns, type TaskMessage, type TaskState } from '@/lib/groupTasks';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { AgentMention } from './AgentMention';
import { AgentReplies } from './AgentReplies';
import type { Citation, ParsedCitation } from '@/utils/citationParser';

export function GroupTasksPanel({ messages, participants, coordinator, vi, onCitationClick }: { messages: TaskMessage[]; participants: AgentIdentity[]; coordinator?: AgentIdentity; vi: boolean; onCitationClick?: (citation: ParsedCitation, citations: Citation[]) => void }) {
  const turns = useMemo(() => groupTaskTurns(messages, participants, coordinator), [messages, participants, coordinator]);
  const [selected, setSelected] = useState('latest');
  const turn = selected === 'latest' ? turns[0] : turns.find(item => item.id === selected) || turns[0];
  const labels: Record<TaskState, string> = vi ? {
    queued: 'Đã giao', claimed: 'Đã nhận việc', thinking: 'Đang xử lý', tool: 'Đang dùng công cụ', waiting_peer: 'Chờ thành viên',
    waiting_human: 'Cần bổ sung', completed: 'Đã trả kết quả', failed: 'Không hoàn tất', cancelled: 'Đã dừng', not_recorded: 'Chưa có kết quả công khai',
    blocked: 'Bị chặn', deferred: 'Cần lượt tiếp',
  } : { queued: 'Assigned', claimed: 'Claimed', thinking: 'Working', tool: 'Using tool', waiting_peer: 'Waiting for teammate', waiting_human: 'Needs input',
    completed: 'Result returned', failed: 'Not completed', cancelled: 'Stopped', blocked: 'Blocked', deferred: 'Next turn needed', not_recorded: 'No public result recorded' };
  function status(state: TaskState, live = true) {
    const active = live && (state === 'thinking' || state === 'tool');
    const Icon = state === 'completed' ? CheckCircle2 : state === 'failed' || state === 'cancelled' ? XCircle
      : active ? Loader2 : !live && (state === 'thinking' || state === 'tool' || state === 'claimed') ? CheckCircle2 : state === 'waiting_peer' || state === 'blocked' || state === 'deferred' ? Clock3 : state === 'waiting_human' ? CircleHelp : Circle;
    const label = !live && state === 'thinking' ? vi ? 'Đã xử lý' : 'Processing step'
      : !live && state === 'tool' ? vi ? 'Đã gọi công cụ' : 'Tool invocation' : labels[state];
    return <span data-task-state={state} data-task-live={active || undefined} className="inline-flex min-w-0 items-center gap-1.5 text-[11px] text-muted-foreground"><Icon size={12} className={'shrink-0' + (active ? ' animate-spin' : '')} />{label}</span>;
  }
  function toolLabel(tool: string) {
    const names: Record<string, [string, string]> = {
      'read_source_chunks:v1': ['Đọc đoạn nguồn', 'Read source chunks'], 'list_source_documents:v1': ['Liệt kê học liệu', 'List sources'],
      'search_lexical_evidence:v2': ['Tìm trong văn bản', 'Search source text'], 'search_multimodal_evidence:v2': ['Tìm bằng chứng', 'Search evidence'],
      'create_text_file:v1': ['Soạn tệp Markdown', 'Draft Markdown'], 'create_document_file:v1': ['Soạn tài liệu', 'Draft document'],
    };
    return names[tool]?.[vi ? 0 : 1] || tool;
  }
  if (!turn) return <p data-group-tasks-empty className="py-5 text-xs text-muted-foreground">{vi ? 'Chưa có nhiệm vụ trong hội thoại này.' : 'No tasks in this conversation.'}</p>;
  return <div data-group-tasks className="min-w-0 space-y-4 text-xs">
    <Select value={selected === 'latest' || turns.some(item => item.id === selected) ? selected : 'latest'} onValueChange={setSelected}>
      <SelectTrigger aria-label={vi ? 'Lượt làm việc' : 'Work turn'} className="h-8 text-xs"><SelectValue /></SelectTrigger>
      <SelectContent><SelectItem value="latest">{vi ? 'Lượt mới nhất' : 'Latest turn'}</SelectItem>{turns.slice(1).map((item, index) => <SelectItem key={item.id} value={item.id}>{vi ? 'Lượt trước' : 'Earlier turn'} {index + 1} · {item.goal.slice(0, 60)}</SelectItem>)}</SelectContent>
    </Select>
    <section data-team-goal className="min-w-0 space-y-2 border-b border-border pb-4">
      <div className="flex flex-wrap items-center justify-between gap-2"><h4 className="text-xs font-medium">{vi ? 'Yêu cầu' : 'Request'}</h4>{status(turn.state)}</div>
      <p className="whitespace-pre-wrap break-words [overflow-wrap:anywhere]">{turn.goal}</p>
      {turn.lead && <p className="text-muted-foreground">{vi ? 'Điều phối: ' : 'Coordinator: '}<AgentMention agent={turn.lead} /></p>}
    </section>
    <div className="flex items-center justify-between gap-2"><h4 className="text-xs font-medium">{vi ? 'Phân công' : 'Assignments'}</h4><span className="text-muted-foreground">{turn.tasks.filter(task => task.state === 'completed').length}/{turn.tasks.length}</span></div>
    {!turn.tasks.length && <p className="text-muted-foreground">{vi ? 'Chưa ghi nhận giao việc cho thành viên.' : 'No teammate assignments recorded.'}</p>}
    <ol className="min-w-0 divide-y divide-border">{turn.tasks.map((task, index) => <li key={task.id} data-team-task={task.id} className="min-w-0 space-y-2 py-3 first:pt-0">
      <div className="flex flex-wrap items-start justify-between gap-2"><span className="text-muted-foreground">#{index + 1}</span>{status(task.state)}</div>
      {task.title && <h5 data-task-title className="break-words text-xs font-medium [overflow-wrap:anywhere]">{task.title}</h5>}
      <p className="flex flex-wrap items-center gap-x-1.5 gap-y-1"><AgentMention agent={task.assignment.author} /><span aria-hidden="true">→</span>{task.assignee ? <AgentMention agent={task.assignee} /> : <span className="text-muted-foreground">{task.assignment.recipient_id ? '@' + task.assignment.recipient_id : vi ? 'Chờ thành viên nhận' : 'Awaiting teammate'}</span>}</p>
      <dl className="min-w-0 space-y-2">
        <div><dt className="mb-1 text-[11px] text-muted-foreground">{vi ? 'Việc được giao' : 'Assigned work'}</dt><dd data-task-assignment className="whitespace-pre-wrap break-words leading-relaxed [overflow-wrap:anywhere]">{task.assignment.content}</dd></div>
        <div><dt className="mb-1 text-[11px] text-muted-foreground">{vi ? 'Kết quả cần trả' : 'Expected result'}</dt><dd data-task-expected className="whitespace-pre-wrap break-words leading-relaxed [overflow-wrap:anywhere]">{task.expectedOutput || (vi ? 'Chưa được ghi nhận' : 'Not recorded')}</dd></div>
        {!!task.dependsOn.length && <div><dt className="mb-1 text-[11px] text-muted-foreground">{vi ? 'Phụ thuộc' : 'Dependencies'}</dt><dd data-task-dependencies className="space-y-1">{task.dependsOn.map(id => { const dependency = turn.tasks.find(item => item.id === id); return <div key={id} className="flex min-w-0 flex-wrap items-center gap-2"><span className="break-words">{dependency?.title || (dependency ? '#' + (turn.tasks.indexOf(dependency) + 1) : id)}</span>{dependency && status(dependency.state, false)}</div>; })}</dd></div>}
      </dl>
      {task.reason && <p data-task-blocker className="text-[11px] text-muted-foreground">{task.reason === 'shared_budget_limit' || task.reason === 'AGENT_TEAM_TASK_BUDGET' ? vi ? 'Đã chạm ngân sách lượt này' : 'Turn budget reached' : task.reason === 'dependency_not_completed' ? vi ? 'Nhiệm vụ phụ thuộc chưa trả kết quả đạt yêu cầu' : 'Dependency has no completed result' : vi ? 'Nhiệm vụ chưa hoàn tất' : 'Task not completed'}</p>}
      {!!task.messages.length && <details data-task-discussion open><summary className="cursor-pointer text-muted-foreground">{vi ? 'Trao đổi' : 'Discussion'} · {task.messages.length}</summary><div className="mt-2 min-w-0 [&_section]:max-w-full [&_[data-answer-body]]:text-xs"><AgentReplies exchanges={task.messages} addressingExchanges={task.messages.concat(turn.tasks.map(item => item.assignment))} anchorPrefix="task-discussion" vi={vi} /></div></details>}
      {!!task.activities.length && <details data-task-progress><summary className="cursor-pointer text-muted-foreground">{vi ? 'Tiến trình' : 'Progress'} · {task.activities.length}</summary><ol className="mt-2 space-y-2 border-l border-border pl-3">{task.activities.map(item => <li key={item.id} data-task-step-live={item.ongoing || undefined} className="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1">{status(item.state, item.ongoing)}{item.tool && <span title={item.tool} className="break-all text-[11px]">{toolLabel(item.tool)}</span>}{item.occurredAt && !Number.isNaN(Date.parse(item.occurredAt)) && <time dateTime={item.occurredAt} className="ml-auto text-[10px] text-muted-foreground">{new Date(item.occurredAt).toLocaleTimeString(vi ? 'vi-VN' : 'en-GB', { hour: '2-digit', minute: '2-digit', second: '2-digit' })}</time>}</li>)}</ol></details>}
      {!!task.replies.length && <details data-task-result open><summary className="cursor-pointer text-muted-foreground">{vi ? 'Kết quả nhiệm vụ' : 'Task result'}</summary><div className="mt-3 min-w-0 [&_section]:max-w-full [&_[data-answer-body]]:text-xs"><AgentReplies exchanges={task.replies} addressingExchanges={[task.assignment, ...task.replies]} anchorPrefix="task-answer" vi={vi} coordinatorId={turn.lead?.id} onCitationClick={onCitationClick} /></div></details>}
    </li>)}</ol>
    {turn.answer && <details data-team-synthesis className="border-t border-border pt-3"><summary className="cursor-pointer text-muted-foreground">{vi ? 'Tổng hợp của lượt' : 'Turn synthesis'}</summary><p className="mt-2 whitespace-pre-wrap break-words leading-relaxed [overflow-wrap:anywhere]">{turn.answer}</p></details>}
  </div>;
}
