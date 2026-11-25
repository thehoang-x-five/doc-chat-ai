import { useState, useEffect, useMemo, useRef } from 'react';
import { createPortal } from 'react-dom';
import type { ReactNode } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Download, Maximize2, Minimize2, X } from 'lucide-react';

/* ─────────────────────────────────────────────────────────────
 * SUPPORTED EXTENSIONS — single source of truth (frontend)
 * Must match backend config.py ALLOWED_EXTENSIONS exactly.
 * ──────────────────────────────────────────────────────────── */
export const SUPPORTED_EXTENSIONS = [
  'pdf',
  'docx', 'pptx', 'xlsx',
  'jpg', 'jpeg', 'png', 'bmp', 'tif', 'tiff', 'webp', 'gif',
  'txt', 'md', 'csv', 'json', 'rtf', 'odt', 'html', 'xhtml',
  'mp3', 'wav', 'ogg', 'oga', 'flac', 'm4a', 'aac', 'opus',
] as const;

/** Build the `accept` attribute string for <input type="file"> */
export const FILE_INPUT_ACCEPT = SUPPORTED_EXTENSIONS.map(e => `.${e}`).join(',');

/* ─────────────────────────────────────────────────────────────
 * Helpers
 * ──────────────────────────────────────────────────────────── */
function extOf(name: string): string {
  return (name.split('.').pop() || '').toLowerCase();
}

type ViewerMode = 'original' | 'ocr';
type RendererType = 'pdf' | 'image' | 'audio' | 'video' | 'docx' | 'spreadsheet' | 'text' | 'html' | 'extracted' | 'placeholder';

interface DocumentViewerProps {
  embedded?: boolean;
  /** Optional external toolbar; null waits for the host to mount. */
  toolbarHost?: HTMLElement | null;
  onToggleExpand?: () => void;
  expanded?: boolean;
  expandLabel?: string;
  /** Document ID for API calls */
  documentId: string;
  /** Changes when a new processed version is available for the same document ID. */
  contentRevision?: string;
  /** Display name shown in header */
  documentName: string;
  /** MIME type from backend (e.g. application/pdf, image/jpeg) */
  mimeType: string;
  /** Bearer-free fallback URL; authenticated viewers use fetchOriginalBlob. */
  downloadUrl: string;
  /** Attachment download URL (for Save-As) */
  attachmentUrl: string;
  /** Async function that returns the original document blob with auth refresh support */
  fetchOriginalBlob?: (signal?: AbortSignal) => Promise<{ blob: Blob; filename: string; mimeType: string }>;
  /** Async function that returns the OCR/markdown text */
  fetchOcrText: () => Promise<string>;
  /** Called when close button is clicked */
  onClose: () => void;
  /** i18n translations (optional) */
  t?: Record<string, any>;
}

const DIRECT_RENDERERS: RendererType[] = ['placeholder', 'extracted'];
const BLOB_RENDERERS: RendererType[] = [
  'pdf', 'image', 'html', 'text', 'audio', 'video', 'docx', 'spreadsheet',
];

/* ─────────────────────────────────────────────────────────────
 * Component
 * ──────────────────────────────────────────────────────────── */
export default function DocumentViewer({
  embedded = false,
  toolbarHost,
  onToggleExpand,
  expanded = false,
  expandLabel = 'Expand / collapse',
  documentId,
  contentRevision,
  documentName,
  mimeType,
  downloadUrl,
  attachmentUrl,
  fetchOriginalBlob,
  fetchOcrText,
  onClose,
  t,
}: DocumentViewerProps) {
  const [activeTab, setActiveTab] = useState<ViewerMode>('original');
  const [ocrText, setOcrText] = useState<string | null>(null);
  const [ocrLoading, setOcrLoading] = useState(false);
  const [rawText, setRawText] = useState<string | null>(null);
  const [rawLoading, setRawLoading] = useState(false);
  const [originalObjectUrl, setOriginalObjectUrl] = useState<string | null>(null);
  const [originalLoading, setOriginalLoading] = useState(false);
  const [originalError, setOriginalError] = useState<string | null>(null);
  const [downloadLoading, setDownloadLoading] = useState(false);
  const docxContainerRef = useRef<HTMLDivElement>(null);
  const fetchOriginalBlobRef = useRef(fetchOriginalBlob);
  const fetchOcrTextRef = useRef(fetchOcrText);
  const originalLoadingRef = useRef(false);
  const rawLoadingRef = useRef(false);
  const ext = extOf(documentName);

  /* ── Determine renderer type for original file ── */
  const rendererType = getRendererType(ext, mimeType);
  const sourceUrl = originalObjectUrl || downloadUrl;
  const needsBlob = BLOB_RENDERERS.includes(rendererType) && !!fetchOriginalBlob;
  const isDirect = DIRECT_RENDERERS.includes(rendererType);
  const sourceReady = isDirect || !needsBlob || !!originalObjectUrl;

  const downloadOriginal = async () => {
    if (downloadLoading) return;
    if (!fetchOriginalBlob) {
      window.location.assign(attachmentUrl);
      return;
    }
    setDownloadLoading(true);
    try {
      const { blob, filename } = await fetchOriginalBlob();
      const objectUrl = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = objectUrl;
      link.download = filename || documentName;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(objectUrl);
    } finally {
      setDownloadLoading(false);
    }
  };

  useEffect(() => {
    fetchOriginalBlobRef.current = fetchOriginalBlob;
  }, [fetchOriginalBlob]);

  useEffect(() => {
    fetchOcrTextRef.current = fetchOcrText;
  }, [fetchOcrText]);

  useEffect(() => {
    setOcrText(null);
    setRawText(null);
    setRawLoading(false);
    rawLoadingRef.current = false;
    setOriginalError(null);
    setOriginalLoading(false);
    originalLoadingRef.current = false;
    setOriginalObjectUrl(prev => {
      if (prev) URL.revokeObjectURL(prev);
      return null;
    });
  }, [documentId, contentRevision]);

  useEffect(() => {
    return () => {
      if (originalObjectUrl) URL.revokeObjectURL(originalObjectUrl);
    };
  }, [originalObjectUrl]);

  /* Load original file through authenticated fetch to avoid stale token URLs */
  useEffect(() => {
    if (
      activeTab !== 'original' ||
      isDirect ||
      !needsBlob ||
      originalObjectUrl ||
      originalLoadingRef.current
    ) return;
    const loader = fetchOriginalBlobRef.current;
    if (!loader) return;

    const controller = new AbortController();
    originalLoadingRef.current = true;
    setOriginalLoading(true);
    setOriginalError(null);
    loader(controller.signal)
      .then(async ({ blob }) => {
        if (controller.signal.aborted) return;
        setOriginalObjectUrl(URL.createObjectURL(blob));
      })
      .catch((err) => {
        if (controller.signal.aborted) return;
        console.error('Original document load failed:', err);
        setOriginalError(t?.kb?.fileLoadFailed || 'Failed to load file.');
      })
      .finally(() => {
        if (controller.signal.aborted) return;
        originalLoadingRef.current = false;
        setOriginalLoading(false);
      });

    return () => {
      originalLoadingRef.current = false;
      controller.abort();
    };
  }, [activeTab, needsBlob, isDirect, originalObjectUrl, documentId, t?.kb?.fileLoadFailed]);

  useEffect(() => {
    if (activeTab !== 'original' || rendererType !== 'extracted' || rawText !== null || rawLoadingRef.current) return;

    let cancelled = false;
    rawLoadingRef.current = true;
    setRawLoading(true);
    fetchOcrTextRef.current()
      .then(text => {
        if (cancelled) return;
        const content = text || (t?.kb?.noExtractedContent || '(No extracted content available)');
        setRawText(content);
        setOcrText(prev => prev ?? content);
      })
      .catch(() => {
        if (cancelled) return;
        setRawText(t?.kb?.extractedContentLoadFailed || '(Failed to load extracted content)');
      })
      .finally(() => {
        rawLoadingRef.current = false;
        if (!cancelled) setRawLoading(false);
      });

    return () => {
      cancelled = true;
      rawLoadingRef.current = false;
    };
  }, [activeTab, rendererType, rawText, documentId, contentRevision, t?.kb?.noExtractedContent, t?.kb?.extractedContentLoadFailed]);

  /* ── Lazy-load OCR text when switching to Tab 2 ── */
  useEffect(() => {
    if (activeTab === 'ocr' && ocrText === null && !ocrLoading) {
      setOcrLoading(true);
      fetchOcrText()
        .then(text => setOcrText(text || (t?.kb?.noOcrText || '(No text available)')))
        .catch(() => setOcrText(t?.kb?.ocrTextLoadFailed || '(Failed to load text)'))
        .finally(() => setOcrLoading(false));
    }
  }, [activeTab, ocrText, ocrLoading, fetchOcrText, t?.kb?.noOcrText, t?.kb?.ocrTextLoadFailed]);

  /* ── Lazy-load raw text for TXT/MD/CSV viewers ── */
  useEffect(() => {
    if (activeTab !== 'original' || rendererType !== 'text' || rawText !== null || rawLoadingRef.current) return;

    const controller = new AbortController();
    const loader = fetchOriginalBlobRef.current;

    rawLoadingRef.current = true;
    setRawLoading(true);
    setOriginalError(null);

    const loadText = loader
      ? loader(controller.signal).then(({ blob }) => blob.text())
      : fetch(downloadUrl, { signal: controller.signal }).then(response => {
          if (!response.ok) throw new Error(`Text download failed: ${response.status}`);
          return response.text();
        });

    loadText
      .then(text => {
        if (controller.signal.aborted) return;
        setRawText(text);
      })
      .catch((err) => {
        if (controller.signal.aborted) return;
        console.error('Text document load failed:', err);
        setOriginalError(t?.kb?.fileLoadFailed || 'Failed to load file.');
        setRawText('');
      })
      .finally(() => {
        rawLoadingRef.current = false;
        if (!controller.signal.aborted) setRawLoading(false);
      });

    return () => {
      rawLoadingRef.current = false;
      controller.abort();
    };
  }, [activeTab, rendererType, rawText, downloadUrl, documentId, t]);

  /* ── Lazy-load DOCX rendering ── */
  useEffect(() => {
    if (rendererType === 'docx' && activeTab === 'original' && sourceReady && docxContainerRef.current) {
      renderDocx(sourceUrl, docxContainerRef.current, {
        loading: t?.kb?.docxPreviewLoading || 'Loading DOCX preview...',
        failed: t?.kb?.docxPreviewFailed || 'Could not render DOCX preview',
      });
    }
  }, [rendererType, activeTab, sourceUrl, sourceReady, t]);

  /* ── Keyboard: Escape to close ── */
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (!embedded && e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [embedded, onClose]);

  /* ── Render ── */
  return (
    <div
      className={embedded ? 'embedded-document-viewer' : 'fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 animate-in fade-in duration-200'}
      onClick={(e) => { if (e.target === e.currentTarget) onClose(); }}
    >
      <div className="bg-card border border-border rounded-2xl w-[90vw] max-w-[1100px] h-[88vh] shadow-2xl flex flex-col animate-in zoom-in-95 duration-200">

        {/* ═══════════ Header ═══════════ */}
        <ViewerToolbar host={toolbarHost}>
          {/* Left: doc icon + name */}
          {toolbarHost === undefined && <div className="flex items-center gap-3 min-w-0 flex-1">
            <div className="w-8 h-8 rounded-lg bg-primary/10 flex items-center justify-center flex-shrink-0">
              {fileIcon(ext)}
            </div>
            <div className="min-w-0 flex-1">
              <h3 className={`text-sm ${embedded ? 'font-normal' : 'font-semibold'} truncate`} title={documentName}>{documentName}</h3>
              {!embedded && <p className="text-xs text-muted-foreground truncate">{mimeType || ext.toUpperCase()}</p>}
            </div>
          </div>}

          {/* Right: tabs + actions */}
          <div className="document-viewer-actions flex items-center gap-2 flex-shrink-0">
            {/* Tab switcher */}
            <div className="flex rounded-lg border border-border overflow-hidden text-sm">
              <button
                type="button"
                aria-pressed={activeTab === 'original'}
                data-viewer-mode="original"
                onClick={() => setActiveTab('original')}
                className={`px-3 py-1.5 font-semibold transition ${
                  activeTab === 'original'
                    ? 'bg-primary text-primary-foreground'
                    : 'bg-background hover:bg-muted text-muted-foreground'
                }`}
              >
                {t?.kb?.originalFile || 'Original'}
              </button>
              <button
                type="button"
                aria-pressed={activeTab === 'ocr'}
                data-viewer-mode="ocr"
                onClick={() => setActiveTab('ocr')}
                className={`px-3 py-1.5 font-semibold transition ${
                  activeTab === 'ocr'
                    ? 'bg-primary text-primary-foreground'
                    : 'bg-background hover:bg-muted text-muted-foreground'
                }`}
              >
                {t?.kb?.ocrText || 'Text'}
              </button>
            </div>

            {/* Download button */}
            <button
              type="button"
              onClick={() => void downloadOriginal()}
              disabled={downloadLoading}
              className="p-2 rounded-lg hover:bg-muted transition text-muted-foreground hover:text-foreground"
              title={t?.kb?.download || 'Download'}
              aria-label={t?.kb?.download || 'Download'}
              data-viewer-download
            >
              <Download size={16} />
            </button>
            {onToggleExpand && <button type="button" className="p-2 rounded-lg hover:bg-muted transition text-muted-foreground hover:text-foreground" data-viewer-expand aria-label={expandLabel} title={expandLabel} aria-pressed={expanded} onClick={onToggleExpand}>{expanded ? <Minimize2 size={16} /> : <Maximize2 size={16} />}</button>}

            {/* Close button */}
            {toolbarHost === undefined && <button
              onClick={onClose}
              className="p-2 rounded-lg hover:bg-destructive/10 hover:text-destructive transition"
              title={t?.common?.close || t?.kb?.close || 'Close'}
            >
              <X size={16} />
            </button>}
          </div>
        </ViewerToolbar>

        {/* ═══════════ Content Area ═══════════ */}
        <div className="flex-1 overflow-hidden">
          {activeTab === 'original' ? (
            <OriginalViewer
              rendererType={rendererType}
              downloadUrl={sourceUrl}
              attachmentUrl={attachmentUrl}
              documentName={documentName}
              mimeType={mimeType}
              rawText={rawText}
              rawLoading={rawLoading || (rendererType === 'text' && originalLoading)}
              sourceReady={sourceReady}
              originalLoading={originalLoading}
              originalError={originalError}
              docxContainerRef={docxContainerRef}
              t={t}
            />
          ) : (
            <OcrTextViewer
              text={ocrText}
              loading={ocrLoading}
              documentName={documentName}
              t={t}
            />
          )}
        </div>
      </div>
    </div>
  );
}

function ViewerToolbar({ host, children }: { host?: HTMLElement | null; children: ReactNode }) {
  if (host !== undefined) return host ? createPortal(children, host) : null;
  return <div className="document-viewer-toolbar flex items-center justify-between gap-6 px-5 py-3 border-b border-border bg-muted/30 rounded-t-2xl flex-shrink-0">{children}</div>;
}

/* ═══════════════════════════════════════════════════════════════
 * Sub-components
 * ═══════════════════════════════════════════════════════════════ */

function getNormalizedMediaMime(ext: string, mimeType: string): string {
  const e = (ext || '').toLowerCase();
  const m = (mimeType || '').toLowerCase();
  if (e === 'm4a' || m.includes('m4a')) return 'audio/mp4';
  if (e === 'mp3' || m.includes('mp3')) return 'audio/mpeg';
  if (e === 'aac' || m.includes('aac')) return 'audio/aac';
  if (e === 'wav' || m.includes('wav')) return 'audio/wav';
  if (e === 'ogg' || e === 'oga' || m.includes('ogg')) return 'audio/ogg';
  if (e === 'flac' || m.includes('flac')) return 'audio/flac';

  if (e === 'mp4' || m.includes('mp4')) return 'video/mp4';
  if (e === 'webm' || m.includes('webm')) return 'video/webm';
  if (e === 'mov' || m.includes('quicktime')) return 'video/mp4';

  return mimeType || 'audio/mp4';
}

function getRendererType(ext: string, mimeType: string): RendererType {
  const normalizedMime = (mimeType || '').toLowerCase();
  if (ext === 'pdf' || mimeType === 'application/pdf') return 'pdf';
  if (['jpg', 'jpeg', 'png', 'bmp', 'tif', 'tiff', 'webp', 'gif'].includes(ext) || normalizedMime.startsWith('image/'))
    return 'image';
  if (['mp3', 'wav', 'ogg', 'oga', 'flac', 'm4a', 'aac', 'opus'].includes(ext) || normalizedMime.startsWith('audio/'))
    return 'audio';
  if (['mp4', 'webm', 'mov', 'mkv', 'avi', 'mpeg', 'mpg', '3gp', '3g2'].includes(ext) || normalizedMime.startsWith('video/'))
    return 'video';
  if (ext === 'docx' || normalizedMime.includes('wordprocessingml.document')) return 'docx';
  if (ext === 'xlsx' || normalizedMime.includes('spreadsheetml.sheet')) return 'spreadsheet';
  if (
    ['pptx', 'rtf', 'odt'].includes(ext) ||
    normalizedMime.includes('presentationml.presentation')
  ) return 'extracted';
  if (normalizedMime.includes('html')) return 'html';
  if (
    normalizedMime.startsWith('text/') ||
    normalizedMime.includes('markdown') ||
    normalizedMime.includes('json') ||
    normalizedMime.includes('csv')
  ) return 'text';
  if (['txt', 'md', 'csv', 'json'].includes(ext)) return 'text';
  if (['html', 'xhtml'].includes(ext)) return 'html';
  return 'placeholder';
}

function fileIcon(ext: string) {
  // Color-coded icons per file type
  if (ext === 'pdf')
    return <svg className="w-4 h-4 text-red-500" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z" /></svg>;
  if (['jpg','jpeg','png','bmp','tif','tiff','webp','gif'].includes(ext))
    return <svg className="w-4 h-4 text-green-500" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" /></svg>;
  if (['mp3','wav','ogg','oga','flac','m4a','aac','opus'].includes(ext))
    return <svg className="w-4 h-4 text-cyan-500" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 19V6l12-2v13M9 19c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2zm12-2c0 1.105-1.343 2-3 2s-3-.895-3-2 1.343-2 3-2 3 .895 3 2z" /></svg>;
  if (['mp4','webm','mov','mkv','avi','mpeg','mpg','3gp','3g2'].includes(ext))
    return <svg className="w-4 h-4 text-pink-500" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 10l4.553-2.276A1 1 0 0121 8.618v6.764a1 1 0 01-1.447.894L15 14M5 6h8a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2V8a2 2 0 012-2z" /></svg>;
  if (ext === 'docx')
    return <svg className="w-4 h-4 text-blue-500" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>;
  if (ext === 'xlsx')
    return <svg className="w-4 h-4 text-emerald-600" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 10h18M3 14h18M8 4v16m8-16v16M5 4h14a2 2 0 012 2v12a2 2 0 01-2 2H5a2 2 0 01-2-2V6a2 2 0 012-2z" /></svg>;
  if (ext === 'pptx')
    return <svg className="w-4 h-4 text-orange-500" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 4h10a2 2 0 012 2v12a2 2 0 01-2 2H7a2 2 0 01-2-2V6a2 2 0 012-2zm3 5h4.5a2.5 2.5 0 010 5H10V9z" /></svg>;
  return <svg className="w-4 h-4 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" /></svg>;
}

/** Original-view renderer — routes to the appropriate viewer */
function OriginalViewer({
  rendererType,
  downloadUrl,
  attachmentUrl,
  documentName,
  mimeType,
  rawText,
  rawLoading,
  sourceReady,
  originalLoading,
  originalError,
  docxContainerRef,
  t,
}: {
  rendererType: RendererType;
  downloadUrl: string;
  attachmentUrl: string;
  documentName: string;
  mimeType: string;
  rawText: string | null;
  rawLoading: boolean;
  sourceReady: boolean;
  originalLoading: boolean;
  originalError: string | null;
  docxContainerRef: React.RefObject<HTMLDivElement | null>;
  t?: Record<string, any>;
}) {
  if (!sourceReady && originalError) {
    return (
      <div className="flex flex-col items-center justify-center h-full text-destructive p-8">
        <p>{originalError}</p>
      </div>
    );
  }

  if (!sourceReady || originalLoading) {
    return <LoadingSpinner label={t?.kb?.loadingContent || 'Loading...'} />;
  }

  switch (rendererType) {
    case 'pdf':
      return <PdfViewer url={downloadUrl} documentName={documentName} />;

    case 'image':
      return (
        <div className="flex items-center justify-center h-full p-6 bg-muted/20 overflow-auto">
          <img
            src={downloadUrl}
            alt={documentName}
            className="max-w-full max-h-full object-contain rounded-lg shadow-lg"
          />
        </div>
      );



    case 'audio': {
      const audioMime = getNormalizedMediaMime(extOf(documentName), mimeType);
      return (
        <div className="flex h-full items-center justify-center bg-muted/20 p-8">
          <div className="w-full max-w-2xl rounded-2xl border border-border bg-card p-6 shadow-sm">
            <div className="mb-4 flex items-center gap-3">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary/10 text-primary">
                {fileIcon(extOf(documentName))}
              </div>
              <div className="min-w-0">
                <p className="truncate text-sm font-semibold text-foreground">{documentName}</p>
                <p className="text-xs text-muted-foreground">{audioMime}</p>
              </div>
            </div>
            <audio controls className="w-full" key={downloadUrl} preload="metadata">
              <source src={downloadUrl} type={audioMime} />
              <source src={downloadUrl} />
              <track kind="captions" />
              {t?.kb?.audioUnsupported || 'Your browser does not support playing this audio file.'}
            </audio>
          </div>
        </div>
      );
    }

    case 'video': {
      const videoMime = getNormalizedMediaMime(extOf(documentName), mimeType);
      return (
        <div className="flex h-full items-center justify-center bg-black p-4">
          <video controls className="max-h-full max-w-full rounded-lg shadow-lg" key={downloadUrl} preload="metadata">
            <source src={downloadUrl} type={videoMime} />
            <source src={downloadUrl} />
            <track kind="captions" />
            {t?.kb?.videoUnsupported || 'Your browser does not support playing this video file.'}
          </video>
        </div>
      );
    }

    case 'docx':
      return (
        <div className="h-full overflow-auto bg-white">
          <div
            ref={docxContainerRef}
            className="docx-preview-container p-4"
            style={{ minHeight: '100%' }}
          />
        </div>
      );

    case 'spreadsheet':
      return <SpreadsheetViewer url={downloadUrl} documentName={documentName} t={t} />;

    case 'text':
      if (originalError) {
        return (
          <div className="flex flex-col items-center justify-center h-full text-destructive p-8">
            <p>{originalError}</p>
          </div>
        );
      }
      if (rawLoading) return <LoadingSpinner label={t?.kb?.loadingContent || 'Loading...'} />;
      // CSV gets a table renderer; TXT/MD stay as <pre>
      if (extOf(documentName) === 'csv' && rawText) {
        return <CsvTableViewer rawText={rawText} />;
      }
      if (extOf(documentName) === 'md' && rawText) {
        return (
          <div className="h-full overflow-auto p-5">
            <div className="prose prose-sm dark:prose-invert max-w-none text-sm font-sans break-words">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {rawText}
              </ReactMarkdown>
            </div>
          </div>
        );
      }
      return (
        <div className="h-full overflow-auto p-5">
          <pre className="whitespace-pre-wrap text-sm font-sans leading-relaxed text-foreground break-words">
            {rawText || ''}
          </pre>
        </div>
      );

    case 'html':
      return (
        <iframe
          src={downloadUrl}
          className="w-full h-full border-0 bg-white"
          sandbox="allow-same-origin"
          title={documentName}
        />
      );

    case 'extracted':
      if (rawLoading) return <LoadingSpinner label={t?.kb?.loadingContent || 'Loading...'} />;
      return <ExtractedContentViewer rawText={rawText || ''} documentName={documentName} t={t} />;

    case 'placeholder':
      return (
        <div className="flex flex-col items-center justify-center h-full gap-4 text-center p-8">
          <div className="w-16 h-16 rounded-2xl bg-muted/50 flex items-center justify-center">
            <svg className="w-8 h-8 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
            </svg>
          </div>
          <div>
            <p className="text-sm font-medium text-foreground">
              {t?.kb?.previewNotAvailable || 'Preview not available for this file type'}
            </p>
            <p className="text-xs text-muted-foreground mt-1">
              {t?.kb?.downloadToView || 'Download the file to view it in a native application'}
            </p>
          </div>
          <a
            href={attachmentUrl}
            download={documentName}
            className="px-4 py-2 rounded-lg bg-primary text-primary-foreground text-sm font-medium hover:bg-primary/90 transition flex items-center gap-2"
          >
            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
            </svg>
            {t?.kb?.downloadFile || 'Download File'}
          </a>
        </div>
      );
  }
}

/** CSV table renderer — parses raw CSV text and renders as styled table */
type MarkdownBlock =
  | { type: 'text'; lines: string[] }
  | { type: 'table'; rows: string[][] };

function ExtractedContentViewer({ rawText, t }: { rawText: string; documentName: string; t?: Record<string, any> }) {
  const blocks = parseMarkdownBlocks(rawText);

  if (!rawText.trim()) {
    return (
      <div className="flex items-center justify-center h-full p-8 text-sm text-muted-foreground">
        {t?.kb?.noExtractedContent || 'No extracted content available.'}
      </div>
    );
  }

  return (
    <div className="h-full overflow-auto bg-background">
      <div className="p-5 space-y-5">
        {blocks.map((block, index) => {
          if (block.type === 'table') {
            return <MarkdownTable key={`table-${index}`} rows={block.rows} />;
          }

          return (
            <pre
              key={`text-${index}`}
              className="whitespace-pre-wrap text-sm font-mono leading-relaxed text-foreground"
            >
              {block.lines.join('\n')}
            </pre>
          );
        })}
      </div>
    </div>
  );
}

function MarkdownTable({ rows }: { rows: string[][] }) {
  if (rows.length === 0) return null;

  const header = rows[0];
  const body = rows.slice(1);
  const columnCount = Math.max(...rows.map(row => row.length));

  const columnWidths = getColumnWidths(rows, columnCount);

  return (
    <div className="max-w-full overflow-x-auto">
      <table
        className="table-fixed border-collapse text-left text-sm"
        style={{ width: columnWidths.reduce((total, width) => total + width, 0) }}
      >
        <colgroup>
          {columnWidths.map((width, index) => <col key={index} style={{ width }} />)}
        </colgroup>
        <thead className="sticky top-0 z-10">
          <tr>
            {Array.from({ length: columnCount }).map((_, index) => (
              <th
                key={index}
                className="border border-border bg-primary/10 px-3 py-2 text-left text-sm font-semibold text-primary align-top whitespace-pre-wrap break-words"
              >
                {header[index] || ''}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {body.map((row, rowIndex) => (
            <tr
              key={rowIndex}
              className={`hover:bg-muted/40 ${rowIndex % 2 === 1 ? 'bg-muted/20' : ''}`}
            >
              {Array.from({ length: columnCount }).map((_, cellIndex) => (
                <td key={cellIndex} className="border border-border px-3 py-2 text-sm text-foreground align-top whitespace-pre-wrap break-words">
                  {row[cellIndex] || ''}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

type SpreadsheetCell = string | number | boolean | Date | null;
type SpreadsheetSheet = { sheet: string; data: SpreadsheetCell[][] };

const MAX_SPREADSHEET_COLUMNS = 200;
const MAX_SPREADSHEET_ROWS = 5000;
const MAX_RENDERED_SPREADSHEET_CELLS = 50_000;

function SpreadsheetViewer({
  url,
  documentName,
  t,
}: {
  url: string;
  documentName: string;
  t?: Record<string, any>;
}) {
  const [sheets, setSheets] = useState<SpreadsheetSheet[]>([]);
  const [activeSheet, setActiveSheet] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    let cancelled = false;

    setSheets([]);
    setActiveSheet('');
    setLoading(true);
    setError(null);

    async function loadWorkbook() {
      try {
        const response = await fetch(url, { signal: controller.signal });
        if (!response.ok) throw new Error(`Spreadsheet download failed: ${response.status}`);

        const blob = await response.blob();
        const { default: readXlsxFile } = await import('read-excel-file/browser');
        const workbook = await readXlsxFile(blob, {
          trim: false,
          parseNumber: value => value,
        });
        if (cancelled) return;

        const parsedSheets = workbook as SpreadsheetSheet[];
        setSheets(parsedSheets);
        setActiveSheet(parsedSheets[0]?.sheet || '');
      } catch (loadError) {
        if (controller.signal.aborted || cancelled) return;
        console.error('XLSX preview failed:', loadError);
        setError(t?.kb?.spreadsheetPreviewFailed || 'Could not render spreadsheet preview.');
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    loadWorkbook();
    return () => {
      cancelled = true;
      controller.abort();
    };
  }, [url, documentName, t?.kb?.spreadsheetPreviewFailed]);

  const selectedSheet = useMemo(
    () => sheets.find(sheet => sheet.sheet === activeSheet) || sheets[0],
    [activeSheet, sheets],
  );

  const table = useMemo(() => {
    const data = selectedSheet?.data || [];
    const totalColumns = data.reduce((largest, row) => Math.max(largest, row.length), 0);
    const visibleColumns = Math.min(totalColumns, MAX_SPREADSHEET_COLUMNS);
    const rowLimitByCells = visibleColumns > 0
      ? Math.max(1, Math.floor(MAX_RENDERED_SPREADSHEET_CELLS / visibleColumns))
      : MAX_SPREADSHEET_ROWS;
    const visibleRows = Math.min(data.length, MAX_SPREADSHEET_ROWS, rowLimitByCells);
    const rows = data.slice(0, visibleRows).map(row => row.slice(0, visibleColumns));

    return {
      rows,
      totalRows: data.length,
      totalColumns,
      visibleRows,
      visibleColumns,
      columnWidths: getColumnWidths(rows, visibleColumns),
    };
  }, [selectedSheet]);

  if (loading) {
    return <LoadingSpinner label={t?.kb?.spreadsheetPreviewLoading || 'Loading spreadsheet...'} />;
  }

  if (error) {
    return (
      <div className="flex h-full items-center justify-center p-8 text-sm text-destructive">
        {error}
      </div>
    );
  }

  if (!selectedSheet || table.totalColumns === 0) {
    return (
      <div className="flex h-full flex-col">
        <SpreadsheetSheetTabs sheets={sheets} activeSheet={activeSheet} onSelect={setActiveSheet} />
        <div className="flex flex-1 items-center justify-center p-8 text-sm text-muted-foreground">
          {t?.kb?.spreadsheetEmptySheet || 'This sheet is empty.'}
        </div>
      </div>
    );
  }

  const truncated = table.visibleRows < table.totalRows || table.visibleColumns < table.totalColumns;
  const truncatedTemplate = t?.kb?.spreadsheetTruncated
    || 'Showing {rows} of {totalRows} rows and {columns} of {totalColumns} columns.';
  const truncatedLabel = truncatedTemplate
    .replace('{rows}', String(table.visibleRows))
    .replace('{totalRows}', String(table.totalRows))
    .replace('{columns}', String(table.visibleColumns))
    .replace('{totalColumns}', String(table.totalColumns));
  const tableWidth = 52 + table.columnWidths.reduce((total, width) => total + width, 0);

  return (
    <div className="flex h-full min-h-0 flex-col bg-background">
      <SpreadsheetSheetTabs sheets={sheets} activeSheet={activeSheet} onSelect={setActiveSheet} />
      {truncated && (
        <div className="shrink-0 border-b border-border bg-amber-50 px-4 py-2 text-xs text-amber-900 dark:bg-amber-950/40 dark:text-amber-200">
          {truncatedLabel}
        </div>
      )}
      <div className="min-h-0 flex-1 overflow-auto bg-white dark:bg-background">
        <table
          aria-label={`${documentName} - ${selectedSheet.sheet}`}
          className="table-fixed border-separate border-spacing-0 text-left text-sm"
          style={{ width: tableWidth }}
        >
          <colgroup>
            <col style={{ width: 52 }} />
            {table.columnWidths.map((width, index) => <col key={index} style={{ width }} />)}
          </colgroup>
          <thead>
            <tr>
              <th className="sticky left-0 top-0 z-30 border-b border-r border-border bg-muted px-2 py-2 text-center text-xs font-medium text-muted-foreground" />
              {Array.from({ length: table.visibleColumns }).map((_, columnIndex) => (
                <th
                  key={columnIndex}
                  className="sticky top-0 z-20 border-b border-r border-border bg-muted px-3 py-2 text-center text-xs font-semibold text-muted-foreground"
                >
                  {spreadsheetColumnLabel(columnIndex)}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {table.rows.map((row, rowIndex) => (
              <tr key={rowIndex} className="hover:bg-muted/30">
                <th className="sticky left-0 z-10 border-b border-r border-border bg-muted px-2 py-2 text-center text-xs font-medium text-muted-foreground">
                  {rowIndex + 1}
                </th>
                {Array.from({ length: table.visibleColumns }).map((_, columnIndex) => {
                  const value = formatSpreadsheetCell(row[columnIndex]);
                  return (
                    <td
                      key={columnIndex}
                      className="border-b border-r border-border px-3 py-2 align-top text-foreground whitespace-pre-wrap break-words"
                      title={value}
                    >
                      {value}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function SpreadsheetSheetTabs({
  sheets,
  activeSheet,
  onSelect,
}: {
  sheets: SpreadsheetSheet[];
  activeSheet: string;
  onSelect: (sheet: string) => void;
}) {
  if (sheets.length === 0) return null;

  return (
    <div className="flex shrink-0 items-end gap-1 overflow-x-auto border-b border-border bg-muted/30 px-3 pt-2">
      {sheets.map(sheet => (
        <button
          key={sheet.sheet}
          type="button"
          onClick={() => onSelect(sheet.sheet)}
          className={`max-w-56 shrink-0 truncate border-b-2 px-3 py-2 text-xs font-medium transition-colors ${
            sheet.sheet === activeSheet
              ? 'border-primary bg-background text-foreground'
              : 'border-transparent text-muted-foreground hover:border-border hover:text-foreground'
          }`}
          title={sheet.sheet}
        >
          {sheet.sheet}
        </button>
      ))}
    </div>
  );
}

function formatSpreadsheetCell(value: SpreadsheetCell | undefined): string {
  if (value === null || value === undefined) return '';
  if (value instanceof Date) return value.toLocaleString();
  if (typeof value === 'boolean') return value ? 'TRUE' : 'FALSE';
  return String(value);
}

function spreadsheetColumnLabel(columnIndex: number): string {
  let value = columnIndex + 1;
  let label = '';
  while (value > 0) {
    value--;
    label = String.fromCharCode(65 + (value % 26)) + label;
    value = Math.floor(value / 26);
  }
  return label;
}

function getColumnWidths(rows: Array<Array<unknown>>, columnCount: number): number[] {
  const sampledRows = rows.slice(0, 200);
  return Array.from({ length: columnCount }, (_, columnIndex) => {
    const longest = sampledRows.reduce((length, row) => {
      const value = row[columnIndex];
      const text = value instanceof Date ? value.toLocaleString() : String(value ?? '');
      const longestLine = text.split(/\r?\n/).reduce((max, line) => Math.max(max, line.length), 0);
      return Math.max(length, longestLine);
    }, spreadsheetColumnLabel(columnIndex).length);
    return Math.max(96, Math.min(320, 28 + longest * 8));
  });
}

function parseMarkdownBlocks(text: string): MarkdownBlock[] {
  const lines = text.split(/\r?\n/);
  const blocks: MarkdownBlock[] = [];
  let index = 0;

  while (index < lines.length) {
    if (isMarkdownTableStart(lines, index)) {
      const tableLines: string[] = [];
      while (index < lines.length && lines[index].includes('|') && lines[index].trim()) {
        tableLines.push(lines[index]);
        index++;
      }

      const rows = tableLines
        .filter(line => !isMarkdownSeparatorRow(line))
        .map(splitMarkdownRow)
        .filter(row => row.length > 0);

      if (rows.length > 0) {
        blocks.push({ type: 'table', rows });
      }
      continue;
    }

    const textLines: string[] = [];
    while (index < lines.length && !isMarkdownTableStart(lines, index)) {
      textLines.push(lines[index]);
      index++;
    }

    const trimmed = trimBlankEdges(textLines);
    if (trimmed.length > 0) {
      blocks.push({ type: 'text', lines: trimmed });
    }
  }

  return blocks;
}

function isMarkdownTableStart(lines: string[], index: number): boolean {
  return Boolean(
    lines[index]?.includes('|') &&
    lines[index + 1]?.includes('|') &&
    isMarkdownSeparatorRow(lines[index + 1])
  );
}

function isMarkdownSeparatorRow(line: string): boolean {
  const cells = splitMarkdownRow(line);
  return cells.length > 0 && cells.every(cell => /^:?-{3,}:?$/.test(cell.replace(/\s/g, '')));
}

function splitMarkdownRow(line: string): string[] {
  let value = line.trim();
  if (value.startsWith('|')) value = value.slice(1);
  if (value.endsWith('|')) value = value.slice(0, -1);

  const cells: string[] = [];
  let current = '';
  let inCode = false;

  for (let index = 0; index < value.length; index++) {
    const char = value[index];
    const next = value[index + 1];
    if (char === '\\' && (next === '|' || next === '\\')) {
      current += next;
      index++;
    } else if (char === '`') {
      inCode = !inCode;
      current += char;
    } else if (char === '|' && !inCode) {
      cells.push(current.trim());
      current = '';
    } else {
      current += char;
    }
  }

  cells.push(current.trim());
  return cells;
}

function trimBlankEdges(lines: string[]): string[] {
  let start = 0;
  let end = lines.length;
  while (start < end && !lines[start].trim()) start++;
  while (end > start && !lines[end - 1].trim()) end--;
  return lines.slice(start, end);
}

function CsvTableViewer({ rawText }: { rawText: string }) {
  const rows = parseCsv(rawText);
  if (rows.length === 0) return <pre className="p-5 text-sm text-muted-foreground">(Empty CSV)</pre>;

  const columnCount = Math.max(...rows.map(row => row.length));
  const header = [...rows[0], ...Array(Math.max(0, columnCount - rows[0].length)).fill('')];
  const body = rows.slice(1);

  return (
    <div className="h-full overflow-auto">
      <table className="w-max min-w-full border-collapse text-sm">
        <thead className="sticky top-0 z-10">
          <tr>
            {header.map((cell, i) => (
              <th
                key={i}
                className="min-w-40 border border-border bg-primary/10 px-3 py-2.5 text-left text-xs font-semibold uppercase tracking-wider text-primary whitespace-nowrap"
              >
                {cell}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {body.map((row, ri) => (
            <tr
              key={ri}
              className={`hover:bg-muted/40 transition ${ri % 2 === 1 ? 'bg-muted/20' : ''}`}
            >
              {Array.from({ length: columnCount }).map((_, ci) => (
                <td key={ci} className="min-w-40 border border-border px-3 py-2 text-foreground align-top whitespace-pre-wrap break-words">
                  {row[ci] || ''}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/** Simple CSV parser that handles quoted fields */
function parseCsv(text: string): string[][] {
  const rows: string[][] = [];
  let row: string[] = [];
  let current = '';
  let inQuotes = false;
  const source = text.replace(/^\uFEFF/, '');
  const delimiter = detectCsvDelimiter(source);

  const pushRow = () => {
    row.push(current.trim());
    if (row.some(cell => cell.length > 0)) rows.push(row);
    row = [];
    current = '';
  };

  for (let index = 0; index < source.length; index++) {
    const char = source[index];
    if (inQuotes) {
      if (char === '"' && source[index + 1] === '"') {
        current += '"';
        index++;
      } else if (char === '"') {
        inQuotes = false;
      } else {
        current += char;
      }
    } else if (char === '"') {
      inQuotes = true;
    } else if (char === delimiter) {
      row.push(current.trim());
      current = '';
    } else if (char === '\n') {
      pushRow();
    } else if (char !== '\r') {
      current += char;
    }
  }

  if (current.length > 0 || row.length > 0) pushRow();
  return rows;
}

function detectCsvDelimiter(text: string): string {
  const counts = new Map([[',', 0], [';', 0], ['\t', 0], ['|', 0]]);
  let inQuotes = false;
  for (let index = 0; index < text.length; index++) {
    const char = text[index];
    if (char === '"' && text[index + 1] === '"' && inQuotes) {
      index++;
      continue;
    }
    if (char === '"') {
      inQuotes = !inQuotes;
      continue;
    }
    if (!inQuotes && (char === '\n' || char === '\r')) break;
    if (!inQuotes && counts.has(char)) counts.set(char, (counts.get(char) || 0) + 1);
  }
  return [...counts.entries()].sort((left, right) => right[1] - left[1])[0]?.[0] || ',';
}

function OcrTextViewer({
  text,
  loading,
  documentName,
  t,
}: {
  text: string | null;
  loading: boolean;
  documentName: string;
  t?: Record<string, any>;
}) {
  if (loading) return <LoadingSpinner label={t?.kb?.loadingOcr || 'Loading OCR text...'} />;
  if (!text) {
    return (
      <div className="flex h-full items-center justify-center p-5 text-sm text-muted-foreground">
        {t?.kb?.noContent || 'No content available.'}
      </div>
    );
  }
  if (extOf(documentName) === 'csv' && !isMarkdownTableStart(text.split(/\r?\n/), 0)) {
    return <CsvTableViewer rawText={text} />;
  }
  return (
    <div className="h-full overflow-auto bg-white p-5 text-black">
      <div className="prose prose-sm max-w-none text-sm font-sans text-black break-words prose-headings:text-black prose-p:text-black prose-a:text-black prose-blockquote:text-black prose-strong:text-black prose-code:text-black prose-li:text-black prose-th:text-black prose-td:text-black">
        <ReactMarkdown
          remarkPlugins={[remarkGfm]}
          components={{
            table: ({ children }) => (
              <div className="my-4 w-max min-w-full">
                <table className="m-0 w-max min-w-full border-collapse text-left text-sm">{children}</table>
              </div>
            ),
            thead: ({ children }) => <thead className="bg-slate-100 text-black">{children}</thead>,
            tr: ({ children }) => <tr className="even:bg-muted/20 hover:bg-muted/40">{children}</tr>,
            th: ({ children }) => (
              <th className="min-w-40 border border-slate-400 px-3 py-2 text-left text-sm font-semibold text-black align-top whitespace-pre-wrap break-words">
                {children}
              </th>
            ),
            td: ({ children }) => (
              <td className="min-w-40 border border-slate-400 px-3 py-2 text-sm text-black align-top whitespace-pre-wrap break-words">
                {children}
              </td>
            ),
          }}
        >
          {text}
        </ReactMarkdown>
      </div>
    </div>
  );
}

/** Shared loading spinner */
function LoadingSpinner({ label }: { label: string }) {
  return (
    <div className="flex flex-col items-center justify-center h-full gap-3">
      <svg className="h-10 w-10 animate-spin text-primary" viewBox="0 0 24 24" fill="none">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
      </svg>
      <span className="text-sm text-muted-foreground">{label}</span>
    </div>
  );
}

/** Native browser PDF viewer component */
function PdfViewer({ url, documentName }: { url: string; documentName: string }) {
  return (
    <div className="h-full bg-muted/20">
      <iframe
        key={url}
        src={`${url}#toolbar=1&navpanes=0`}
        title={documentName}
        className="w-full h-full border-0 bg-white"
      />
    </div>
  );
}

/* ─────────────────────────────────────────────────────────────
 * DOCX rendering helper (async import to avoid bundle bloat)
 * ──────────────────────────────────────────────────────────── */
async function renderDocx(
  url: string,
  container: HTMLElement,
  labels: { loading: string; failed: string }
) {
  container.innerHTML = '<div style="text-align:center;padding:2rem;color:#888">Loading DOCX preview…</div>';
  container.innerHTML = `<div style="text-align:center;padding:2rem;color:#888">${labels.loading}</div>`;
  try {
    const response = await fetch(url);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const blob = await response.blob();
    const { renderAsync } = await import('docx-preview');
    container.innerHTML = '';
    await renderAsync(blob, container, container, {
      className: 'docx-rendered',
      inWrapper: true,
      ignoreWidth: false,
      ignoreHeight: true,
      ignoreFonts: false,
      breakPages: true,
      experimental: true,
    });
  } catch (err) {
    console.error('DOCX preview failed:', err);
    container.innerHTML = `
      <div style="text-align:center;padding:2rem;color:#ef4444">
        <p style="font-weight:600">${labels.failed}</p>
        <p style="font-size:12px;margin-top:4px;color:#888">${String(err)}</p>
      </div>
    `;
  }
}
