import { useState } from 'react';
import { FileText, Target } from 'lucide-react';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import type { Citation } from '@/utils/citationParser';
import { formatCitationPages, formatRelevance, getRelevanceColor, truncateText } from '@/utils/citationParser';
import { useI18n } from '@/lib/i18n';

interface CollapsibleCitationsProps {
  citations: Citation[];
  label?: string;
  onCitationClick?: (index: number) => void;
  iconOnly?: boolean;
}

export function CollapsibleCitations({ citations, label, onCitationClick, iconOnly = false }: CollapsibleCitationsProps) {
  const { t } = useI18n();
  const [isOpen, setIsOpen] = useState(false);

  if (!citations.length) return null;

  const displayLabel = label || t.chat.referenceDocs;

  return (
    <Popover open={isOpen} onOpenChange={setIsOpen}>
      <PopoverTrigger asChild>
        <button
          type="button"
          className={iconOnly
            ? "p-1.5 rounded-lg text-muted-foreground transition hover:bg-muted hover:text-foreground flex items-center gap-1"
            : "mt-2 inline-flex max-w-xl items-center gap-2 rounded-lg border border-border bg-card/70 px-3 py-2 text-left text-xs font-medium text-muted-foreground transition hover:bg-muted/60 hover:text-foreground"
          }
          title={displayLabel}
        >
          <FileText className="h-3.5 w-3.5 shrink-0" />
          {iconOnly ? (
            <span className="text-xs font-semibold">({citations.length})</span>
          ) : (
            <span className="truncate">{displayLabel} ({citations.length})</span>
          )}
        </button>
      </PopoverTrigger>

      <PopoverContent className="w-[360px] max-w-[calc(100vw-1rem)] p-0" align="start" sideOffset={8}>
        <div className="border-b border-border px-3 py-1.5">
          <p className="text-xs font-semibold text-foreground">{displayLabel}</p>
          <p className="text-xs text-muted-foreground">{citations.length} {t.chat.retrievedSources.toLowerCase()}</p>
        </div>
        <div className="max-h-[360px] space-y-1 overflow-y-auto p-2">
          {citations.map((citation, index) => {
            const pageLabel = formatCitationPages(citation);
            return (
            <button
              key={`${citation.chunk_id || citation.id || index}`}
              type="button"
              onClick={() => {
                onCitationClick?.(index + 1);
                setIsOpen(false);
              }}
              className="group flex w-full items-start gap-2 rounded-md border border-transparent p-2 text-left transition hover:border-primary/20 hover:bg-primary/5"
            >
              <span className="flex h-5 min-w-5 items-center justify-center rounded border border-border bg-background text-xs font-medium text-muted-foreground">
                {index + 1}
              </span>
              <span className="min-w-0 flex-1">
                <span className="block truncate text-xs font-medium transition group-hover:text-primary">
                  {citation.document_title}
                </span>
                <span className="mt-0.5 flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
                  {pageLabel ? <span>{t.chat.pageLabel} {pageLabel}</span> : null}
                  <span className={getRelevanceColor(citation.relevance_score)}>
                    {formatRelevance(citation.relevance_score)}
                  </span>
                </span>
                {citation.quote ? (
                  <span className="mt-1 block rounded-md bg-muted/50 px-2 py-1 text-xs leading-relaxed text-muted-foreground">
                    {truncateText(citation.quote, 180)}
                  </span>
                ) : null}
              </span>
            </button>
            );
          })}
        </div>
        <div className="flex items-center gap-1.5 border-t border-border px-3 py-2 text-xs text-muted-foreground">
          <Target className="h-3.5 w-3.5" />
          <span>{t.chat.clickSourceToView}</span>
        </div>
      </PopoverContent>
    </Popover>
  );
}
