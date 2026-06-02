import { FileText, Target } from 'lucide-react';
import { HoverCard, HoverCardContent, HoverCardTrigger } from '@/components/ui/hover-card';
import type { ParsedCitation } from '@/utils/citationParser';
import { formatRelevance, getRelevanceColor, truncateText } from '@/utils/citationParser';
import { useI18n } from '@/lib/i18n';

interface InlineCitationProps {
  citation: ParsedCitation;
  onClick?: () => void;
}

function pageDisplay(citation: ParsedCitation): string | null {
  const pages = citation.pageNumbers?.filter((page) => page > 0);
  if (pages && pages.length > 1) return pages.length === 2 ? `${pages[0]}, ${pages[1]}` : `${pages[0]}-${pages[pages.length - 1]}`;
  const page = citation.citationData?.page_number || citation.pageNumber;
  return page && page > 0 ? String(page) : null;
}

export function InlineCitation({ citation, onClick }: InlineCitationProps) {
  const { t } = useI18n();
  const source = citation.citationData;
  const pages = pageDisplay(citation);

  return (
    <HoverCard openDelay={180} closeDelay={100}>
      <HoverCardTrigger asChild>
        <button
          type="button"
          onClick={onClick}
          className="mx-0.5 inline-flex h-5 min-w-5 items-center justify-center rounded border border-border bg-background px-1 text-xs font-medium text-primary transition hover:border-primary/50 hover:bg-primary/10"
          aria-label={`${t.chat.sourceLabel} ${citation.index}`}
        >
          {citation.index}
        </button>
      </HoverCardTrigger>
      <HoverCardContent className="w-80 p-3" side="top" align="start">
        <div className="space-y-2">
          <div className="flex items-start gap-2">
            <FileText className="mt-0.5 h-4 w-4 shrink-0 text-muted-foreground" />
            <div className="min-w-0">
              <p className="break-words text-sm font-medium">
                {source?.document_title || citation.documentTitle}
              </p>
              {pages && <p className="mt-0.5 text-xs text-muted-foreground">{t.chat.pageLabel} {pages}</p>}
            </div>
          </div>

          {source?.quote && (
            <p className="rounded-md border border-border bg-muted/50 p-2 text-xs leading-relaxed text-muted-foreground">
              {truncateText(source.quote, 220)}
            </p>
          )}

          {source?.relevance_score !== undefined && (
            <div className="flex items-center gap-1.5 text-xs">
              <Target className="h-3.5 w-3.5 text-muted-foreground" />
              <span className="text-muted-foreground">{t.chat.relevanceLabel}</span>
              <span className={getRelevanceColor(source.relevance_score)}>
                {formatRelevance(source.relevance_score)}
              </span>
            </div>
          )}
        </div>
      </HoverCardContent>
    </HoverCard>
  );
}
