import { useMemo } from 'react';
import { CheckCircle2, Database, SearchX, TriangleAlert } from 'lucide-react';
import type { StudyToolCall } from '@/lib/api';
import { useI18n } from '@/lib/i18n';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';

const METADATA_TOOLS = new Set([
  'count_documents',
  'list_documents',
  'search_documents',
  'get_document_info',
  'get_recent_documents',
  'get_document_stats',
]);

const TOOL_LABELS: Record<string, { vi: string; en: string }> = {
  count_documents: { vi: 'Đếm tài liệu', en: 'Document count' },
  list_documents: { vi: 'Danh sách tài liệu', en: 'Document list' },
  search_documents: { vi: 'Tìm tài liệu', en: 'Document search' },
  get_document_info: { vi: 'Thông tin tài liệu', en: 'Document details' },
  get_recent_documents: { vi: 'Tài liệu gần đây', en: 'Recent documents' },
  get_document_stats: { vi: 'Thống kê học liệu', en: 'Library statistics' },
};

function resultCount(call: StudyToolCall): number | null {
  const result = call.result;
  if (!result) return null;
  if (typeof result.total === 'number') return result.total;
  if (typeof result.total_documents === 'number') return result.total_documents;
  if (Array.isArray(result.documents)) return result.documents.length;
  return null;
}

export function ToolEvidencePopover({ toolCalls, compact = false }: { toolCalls?: StudyToolCall[]; compact?: boolean }) {
  const { language, t } = useI18n();
  const calls = useMemo(
    () => (toolCalls || []).filter((call) => call.tool && METADATA_TOOLS.has(call.tool)),
    [toolCalls],
  );

  if (calls.length === 0) return null;
  const labels = t.chat.toolEvidence;

  return (
    <Popover>
      <PopoverTrigger asChild>
        <button
          type="button"
          className={`inline-flex items-center justify-center gap-1.5 rounded-lg text-muted-foreground transition hover:bg-muted hover:text-foreground ${compact ? 'h-7 w-7' : 'h-8 px-2'}`}
          title={labels.title}
          aria-label={labels.title}
        >
          <Database className="h-4 w-4" />
          {!compact && <span className="text-xs font-medium">{labels.source}</span>}
        </button>
      </PopoverTrigger>
      <PopoverContent className="w-[min(360px,calc(100vw-24px))] p-0" align="start" sideOffset={8}>
        <div className="border-b border-border px-3 py-2.5">
          <p className="text-sm font-semibold">{labels.title}</p>
          <p className="mt-0.5 text-xs text-muted-foreground">{labels.description}</p>
        </div>
        <div className="space-y-2 p-2">
          {calls.map((call, index) => {
            const outcome = call.outcome || (call.result ? 'success' : 'error');
            const count = resultCount(call);
            const observedAt = call.result?.evidence?.observed_at;
            const Icon = outcome === 'error' ? TriangleAlert : outcome === 'empty' ? SearchX : CheckCircle2;
            return (
              <div key={`${call.tool}-${index}`} className="rounded-md border border-border bg-background p-2.5">
                <div className="flex items-start gap-2">
                  <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${outcome === 'error' ? 'text-destructive' : 'text-primary'}`} />
                  <div className="min-w-0 flex-1">
                    <p className="text-xs font-semibold">{TOOL_LABELS[call.tool || '']?.[language] || call.tool}</p>
                    <p className="mt-0.5 text-xs text-muted-foreground">
                      {outcome === 'error' ? labels.failed : outcome === 'empty' ? labels.noResults : labels.verified}
                      {count !== null ? ` · ${count} ${labels.records}` : ''}
                      {typeof call.duration_ms === 'number' ? ` · ${call.duration_ms} ms` : ''}
                    </p>
                    {observedAt && (
                      <p className="mt-1 text-[11px] text-muted-foreground">
                        {labels.checkedAt}: {new Date(observedAt).toLocaleString(language === 'vi' ? 'vi-VN' : 'en-US')}
                      </p>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </PopoverContent>
    </Popover>
  );
}
