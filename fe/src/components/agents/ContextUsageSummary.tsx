import type { ContextUsage } from '@/lib/api';

export function ContextUsageSummary({ usage, vi }: { usage?: ContextUsage; vi: boolean }) {
  if (!usage || usage.version !== 'scoped-context:v1') return null;
  const labels = vi ? { recent: 'Tin nhắn gần đây', summary: 'Tóm tắt hội thoại', episode: 'Trao đổi được tìm lại' }
    : { recent: 'Recent messages', summary: 'Conversation summaries', episode: 'Recalled exchanges' };
  const rows = Object.entries(labels).map(([kind, label]) => ({ label, count: usage.items?.filter(item => item.kind === kind).length || 0 })).filter(row => row.count);
  return <details data-context-usage className="min-w-0 text-xs text-muted-foreground">
    <summary className="cursor-pointer py-2">{vi ? 'Đã đưa vào ngữ cảnh' : 'Included in context'}</summary>
    <dl className="mt-1 space-y-2">{rows.map(row => <div key={row.label} className="flex items-center justify-between gap-3"><dt>{row.label}</dt><dd>{row.count}</dd></div>)}
      <div className="flex items-center justify-between gap-3"><dt>{usage.memory_scope === 'group' ? (vi ? 'Ghi nhớ nhóm' : 'Group memories') : (vi ? 'Ghi nhớ riêng' : 'Private memories')}</dt><dd>{usage.memory_items?.length || 0}</dd></div>
    </dl>
  </details>;
}
