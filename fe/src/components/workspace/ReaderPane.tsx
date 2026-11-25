import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { FileText, Quote, Target, Loader2, X } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import DocumentViewer from '@/components/common/DocumentViewer';
import { apiClient } from '@/lib/api';
import { useI18n } from '@/lib/i18n';
import { formatCitationPages, formatRelevance } from '@/utils/citationParser';
import { useWorkspace, readerKey, type ReaderTarget } from './WorkspaceContext';
import { sameWorkspace } from '@/lib/workspaceModel';
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';

function ReaderDocument({ target, active, expanded, onToggleExpand }: { target: ReaderTarget; active: boolean; expanded: boolean; onToggleExpand: () => void }) {
  const { workspaceId, closeReaderTab } = useWorkspace();
  const { language, t } = useI18n();
  const [tab, setTab] = useState<'source' | 'excerpt'>('source');
  const [toolbarHost, setToolbarHost] = useState<HTMLDivElement | null>(null);
  const vi = language === 'vi';
  const document = useQuery({
    queryKey: ['reader-document', workspaceId, target.documentId],
    queryFn: async () => {
      const result = await apiClient.getDocument(target.documentId!);
      if (!sameWorkspace(result.workspaceId, workspaceId)) throw new Error('Workspace mismatch');
      return result;
    },
    enabled: Boolean(target.documentId && target.workspaceId === workspaceId), retry: false,
  });
  const quote = target.citation?.citationData?.quote;
  const page = target.citation?.citationData ? formatCitationPages(target.citation.citationData) : null;
  const evidence = target.citation?.citationData;
  if (document.isError) return <section className="reader-document-panel" hidden={!active} role="tabpanel" id={`reader-panel-${readerKey(target)}`} aria-labelledby={`reader-tab-${readerKey(target)}`}>
    <div role="alert" data-reader-load-error className="reader-excerpt text-sm text-muted-foreground">
      <p>{vi ? 'Không tải được tài liệu. Kiểm tra kết nối và quyền truy cập.' : 'Could not load this document. Check your connection and access.'}</p>
      <button type="button" onClick={() => void document.refetch()}>{vi ? 'Thử lại' : 'Retry'}</button>
    </div>
  </section>;
  return <section className="reader-document-panel" hidden={!active} role="tabpanel" id={`reader-panel-${readerKey(target)}`} aria-labelledby={`reader-tab-${readerKey(target)}`}>
    <div className="reader-source-toolbar">
      {target.citation && <div className="reader-tabs" role="tablist" aria-label={vi ? 'Nội dung nguồn' : 'Source content'} onKeyDown={event => {
        if (event.key === 'ArrowLeft' || event.key === 'ArrowRight' || event.key === 'Home' || event.key === 'End') {
          event.preventDefault();
          const next = event.key === 'Home' ? 'source' : event.key === 'End' ? 'excerpt' : tab === 'source' ? 'excerpt' : 'source';
          setTab(next);
          event.currentTarget.querySelector<HTMLButtonElement>(`[data-reader-view="${next}"]`)?.focus();
        }
      }}>
        <button type="button" role="tab" data-reader-view="source" tabIndex={tab === 'source' ? 0 : -1} aria-selected={tab === 'source'} title={vi ? 'Tài liệu gốc' : 'Original'} aria-label={vi ? 'Tài liệu gốc' : 'Original'} onClick={() => setTab('source')}><FileText size={14} /><span className="reader-view-label">{vi ? 'Tài liệu gốc' : 'Original'}</span></button>
        <button type="button" role="tab" data-reader-view="excerpt" tabIndex={tab === 'excerpt' ? 0 : -1} aria-selected={tab === 'excerpt'} title={vi ? 'Đoạn trích' : 'Excerpt'} aria-label={vi ? 'Đoạn trích' : 'Excerpt'} onClick={() => setTab('excerpt')}><Quote size={14} /><span className="reader-view-label">{vi ? 'Đoạn trích' : 'Excerpt'}</span></button>
      </div>}
      {tab === 'source' ? <div className="reader-viewer-controls" ref={setToolbarHost} /> : <Popover>
        <PopoverTrigger asChild><button type="button" className="reader-relevance" title={vi ? 'Chi tiết độ liên quan' : 'Relevance details'}><Target size={14} /><span>{vi ? 'Độ liên quan' : 'Relevance'} {formatRelevance(evidence?.relevance_score)}</span></button></PopoverTrigger>
        <PopoverContent className="reader-relevance-details" data-reader-relevance-details align="end" sideOffset={8} collisionPadding={10}>
          <dl>
            <dt>{vi ? 'Độ liên quan' : 'Relevance'}</dt><dd>{formatRelevance(evidence?.relevance_score)}</dd>
            {page && <><dt>{vi ? 'Trang' : 'Page'}</dt><dd>{page}</dd></>}
            {Number.isFinite(evidence?.raw_score) && <><dt>{vi ? 'Điểm gốc' : 'Raw score'}</dt><dd>{evidence!.raw_score}</dd></>}
            {evidence?.score_source && <><dt>{vi ? 'Nguồn điểm' : 'Score source'}</dt><dd>{evidence.score_source}</dd></>}
          </dl>
          <p>{vi ? 'Điểm truy hồi, không phải độ chính xác của câu trả lời.' : 'Retrieval relevance, not answer accuracy.'}</p>
        </PopoverContent>
      </Popover>}
    </div>
    <div className="reader-body">
      {tab === 'excerpt' && target.citation ? <article className="reader-excerpt prose prose-sm max-w-none dark:prose-invert"><ReactMarkdown remarkPlugins={[remarkGfm]}>{quote || (vi ? 'Nguồn này chưa có đoạn trích.' : 'No excerpt is available for this source.')}</ReactMarkdown></article>
        : document.isLoading ? <div className="source-empty"><Loader2 className="animate-spin" size={22} /></div>
          : document.data ? <DocumentViewer embedded toolbarHost={toolbarHost} onToggleExpand={onToggleExpand} expanded={expanded} expandLabel={vi ? 'Phóng to / thu nhỏ' : 'Expand / collapse'} documentId={document.data.id} contentRevision={String(document.data.version)} documentName={document.data.name} mimeType={document.data.mimeType} downloadUrl={apiClient.getDocumentDownloadUrl(document.data.id)} attachmentUrl={apiClient.getDocumentAttachmentUrl(document.data.id)} fetchOriginalBlob={signal => apiClient.downloadDocumentBlob(document.data!.id, signal)} fetchOcrText={() => apiClient.getDocumentContent(document.data!.id)} onClose={() => closeReaderTab(readerKey(target))} t={t} />
            : <div className="reader-excerpt"><p className="text-sm text-muted-foreground">{vi ? 'Không mở được bản gốc hoặc nguồn không có tài liệu đính kèm.' : 'The original is unavailable or this source has no attached document.'}</p>{quote && <ReactMarkdown remarkPlugins={[remarkGfm]}>{quote}</ReactMarkdown>}</div>}
    </div>
  </section>;
}

export function ReaderPane() {
  const { reader, readers, closeReader, selectReader, closeReaderTab } = useWorkspace();
  const { language } = useI18n();
  const [expanded, setExpanded] = useState(false);
  const vi = language === 'vi';
  if (!reader) return null;
  return <aside className={`workspace-reader ${expanded ? 'reader-expanded' : ''}`} data-reader-pane aria-label={vi ? 'Xem nguồn' : 'Source reader'}>
    <div className="reader-file-tabs" role="tablist" aria-label={vi ? 'Các tệp đang mở' : 'Open files'} data-reader-file-tabs>
      {readers.map(target => { const key = readerKey(target); const selected = key === readerKey(reader); return <div className="reader-file-tab" key={key} data-active={selected}>
        <button type="button" role="tab" id={`reader-tab-${key}`} aria-controls={`reader-panel-${key}`} aria-selected={selected} tabIndex={selected ? 0 : -1} title={target.title} onClick={() => selectReader(key)} onKeyDown={event => {
          const index = readers.findIndex(item => readerKey(item) === key);
          const next = event.key === 'ArrowRight' ? readers[(index + 1) % readers.length] : event.key === 'ArrowLeft' ? readers[(index + readers.length - 1) % readers.length] : event.key === 'Home' ? readers[0] : event.key === 'End' ? readers.at(-1) : null;
          if (next) { event.preventDefault(); selectReader(readerKey(next)); document.getElementById(`reader-tab-${readerKey(next)}`)?.focus(); }
          if (event.key === 'Delete') { event.preventDefault(); closeReaderTab(key); }
        }}><FileText size={13} /><span>{target.title}</span></button>
        <button type="button" data-close-reader-tab={key} onClick={() => closeReaderTab(key)} title={`${vi ? 'Đóng' : 'Close'} ${target.title}`} aria-label={`${vi ? 'Đóng' : 'Close'} ${target.title}`}><X size={13} /></button>
      </div>; })}
      <button type="button" className="workspace-icon-button reader-close-all" onClick={closeReader} aria-label={vi ? 'Đóng trình đọc' : 'Close reader'} title={vi ? 'Đóng tất cả tệp' : 'Close all files'}><X size={15} /></button>
    </div>
    {readers.map(target => <ReaderDocument key={readerKey(target)} target={target} active={readerKey(target) === readerKey(reader)} expanded={expanded} onToggleExpand={() => setExpanded(value => !value)} />)}
  </aside>;
}
