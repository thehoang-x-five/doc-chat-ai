import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Dialog, DialogContent, DialogHeader, DialogTitle } from '@/components/ui/dialog';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Clock, ExternalLink, FileText, Hash, Target } from 'lucide-react';
import type { Citation, ParsedCitation } from '@/utils/citationParser';
import { formatCitationPages, formatRelevance, getRelevanceColor } from '@/utils/citationParser';
import { useI18n } from '@/lib/i18n';
import { useEffect } from 'react';
import { useOptionalWorkspace } from '@/components/workspace/WorkspaceContext';

interface CitationModalProps {
  standalone?: boolean;
  isOpen: boolean;
  onClose: () => void;
  citation: ParsedCitation | null;
  allCitations: Citation[];
}

function cleanQuote(quote?: string | null): string {
  return (quote || '').replace(/^\s*>\s?/gm, '').replace(/\n{3,}/g, '\n\n').trim();
}

function formatTimestamp(milliseconds: unknown): string | null {
  if (typeof milliseconds !== 'number' || milliseconds < 0) return null;
  const totalSeconds = Math.floor(milliseconds / 1000);
  const hours = Math.floor(totalSeconds / 3600);
  const minutes = Math.floor((totalSeconds % 3600) / 60);
  const seconds = totalSeconds % 60;
  return hours > 0
    ? `${hours}:${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`
    : `${minutes}:${String(seconds).padStart(2, '0')}`;
}

export function CitationModal({ isOpen, onClose, citation, allCitations, standalone = false }: CitationModalProps) {
  const { t } = useI18n();
  const workspace = useOptionalWorkspace();
  const openCitation = standalone ? undefined : workspace?.openCitation;
  useEffect(() => {
    if (openCitation && isOpen && citation) {
      openCitation(citation);
      onClose();
    }
  }, [openCitation, isOpen, citation, onClose]);

  if (!citation || (workspace && !standalone)) return null;

  const documentTitle = citation.citationData?.document_title || citation.documentTitle;
  const selectedChunk = citation.citationData || allCitations[citation.index - 1] || null;

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-h-[84vh] max-w-4xl overflow-hidden p-0">
        <DialogHeader className="border-b border-border bg-muted/40 px-4 py-2">
          <div className="flex items-center gap-2.5">
            <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg border border-border bg-background text-primary">
              <FileText className="h-3.5 w-3.5" />
            </div>
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-muted-foreground/80">
                <span>
                  {t.chat.sourceLabel} [{citation.index}]
                </span>
              </div>
              <DialogTitle className="break-words text-sm font-bold leading-normal mt-0.5">
                {documentTitle}
              </DialogTitle>
            </div>
          </div>
        </DialogHeader>

        <ScrollArea className="max-h-[calc(84vh-150px)]">
          <div className="space-y-3 px-5 py-4">
            {!selectedChunk ? (
              <div className="rounded-lg border border-dashed border-border p-6 text-center text-xs text-muted-foreground">
                {t.chat.noSnippets}
              </div>
            ) : (
              [selectedChunk].map((chunk) => {
                const quote = cleanQuote(chunk.quote);
                const pageLabel = formatCitationPages(chunk);
                const sourceUrl = typeof chunk.locator?.source_url === 'string'
                  ? chunk.locator.source_url
                  : null;
                const timestampStart = formatTimestamp(chunk.locator?.timestamp_start_ms);
                const timestampEnd = formatTimestamp(chunk.locator?.timestamp_end_ms);
                return (
                  <article key={`${chunk.chunk_id || citation.index}-${chunk.page_number || 'no-page'}`} className="overflow-hidden rounded-lg border border-border">
                    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-border bg-muted/40 px-3.5 py-2">
                      <div className="flex items-center gap-2">
                        <span className="inline-flex h-6 w-6 items-center justify-center rounded-md bg-primary/10 text-xs font-semibold text-primary">
                           {citation.index}
                         </span>
                        <span className="text-xs font-semibold">{t.chat.snippetLabel} [{citation.index}]</span>
                      </div>
                      <div className="flex flex-wrap items-center gap-1.5 text-xs">
                        {pageLabel ? (
                          <span className="inline-flex items-center gap-1 rounded-full bg-background px-2 py-0.5 text-muted-foreground">
                            <Hash className="h-3 w-3" />
                            {t.chat.pageLabel} {pageLabel}
                          </span>
                        ) : null}
                        {chunk.relevance_score !== undefined ? (
                          <span className={`inline-flex items-center gap-1 rounded-full bg-background px-2 py-0.5 ${getRelevanceColor(chunk.relevance_score)}`}>
                            <Target className="h-3 w-3" />
                            {t.chat.relevanceLabel} {formatRelevance(chunk.relevance_score)}
                          </span>
                        ) : null}
                        {timestampStart ? (
                          <span className="inline-flex items-center gap-1 rounded-full bg-background px-2 py-0.5 text-muted-foreground">
                            <Clock className="h-3 w-3" />
                            {timestampStart}{timestampEnd && timestampEnd !== timestampStart ? ` - ${timestampEnd}` : ''}
                          </span>
                        ) : null}
                      </div>
                    </div>
                    <div className="p-3">
                      {quote ? (
                        <div className="prose prose-sm max-w-none rounded-lg border border-border bg-muted/20 px-3.5 py-2.5 dark:prose-invert text-sm leading-relaxed prose-p:my-1 prose-headings:text-xs prose-headings:font-bold prose-ul:my-1 prose-ol:my-1 prose-li:my-0.5">
                          <ReactMarkdown remarkPlugins={[remarkGfm]}>{quote}</ReactMarkdown>
                        </div>
                      ) : (
                        <p className="rounded-lg border border-dashed border-border px-3 py-2 text-xs text-muted-foreground">
                          {t.chat.noPreview}
                        </p>
                      )}
                      {sourceUrl ? (
                        <a
                          href={sourceUrl}
                          target="_blank"
                          rel="noreferrer"
                          className="mt-2 inline-flex max-w-full items-center gap-1.5 text-xs font-medium text-primary hover:underline"
                        >
                          <ExternalLink className="h-3.5 w-3.5 shrink-0" />
                          <span className="truncate">{sourceUrl}</span>
                        </a>
                      ) : null}
                    </div>
                  </article>
                );
              })
            )}
          </div>
        </ScrollArea>
      </DialogContent>
    </Dialog>
  );
}
