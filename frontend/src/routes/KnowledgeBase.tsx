import { useState, useEffect, useCallback, useRef, useMemo, type DragEvent } from 'react';
import { useOutletContext, useSearchParams } from 'react-router-dom';
import { useI18n } from '@/lib/i18n';
import { apiClient, ApiRequestError, type Document, type Category } from '@/lib/api';
import { QUERY_KEYS, queryClient, WORKSPACE_DATA_CHANGED_EVENT } from '@/lib/queryClient';
import type { AppOutletContext } from '@/App';
import DocumentViewer, { FILE_INPUT_ACCEPT } from '@/components/common/DocumentViewer';
import { getFileExtension, validateFile, type FileValidationErrorCode } from '@/utils/file';
import { isYoutubeUrl } from '@/utils/sourceUrls';

// Upload progress state
interface UploadState {
  isUploading: boolean;
  currentFile: string;
  currentIndex: number;
  totalFiles: number;
  uploadPercent: number;
  stage: 'uploading' | 'categorizing' | 'done' | 'error';
  error?: string;
}

const WORKSPACE_CHANGED_EVENT = 'workspace-changed';
const notifyWorkspaceDataChanged = (workspaceId: string) => {
  window.dispatchEvent(new CustomEvent(WORKSPACE_DATA_CHANGED_EVENT, {
    detail: { workspaceId, domains: ['documents', 'categories', 'transformations'] },
  }));
};
const DIRECT_MEDIA_URL_EXTENSIONS = new Set([
  'mp3', 'wav', 'ogg', 'oga', 'flac', 'm4a', 'aac', 'opus',
  'mp4', 'webm', 'mov', 'mkv', 'avi', 'mpeg', 'mpg', '3gp', '3g2',
]);
const VIDEO_EXTENSIONS = new Set([
  'mp4', 'webm', 'mov', 'mkv', 'avi', 'mpeg', 'mpg', '3gp', '3g2',
]);

const parseSourceUrls = (value: string) => value
  .split(/\r?\n/)
  .map((item) => item.trim())
  .filter(Boolean);

const isDirectMediaUrl = (value: string) => {
  try {
    const parsed = new URL(value);
    const extension = parsed.pathname.split('.').pop()?.toLowerCase() || '';
    return DIRECT_MEDIA_URL_EXTENSIONS.has(extension);
  } catch {
    return false;
  }
};

const isProcessingDocumentStatus = (status?: string) => (
  status === 'NEW' || status === 'INDEXING' || status === 'processing'
);

const isFailedDocumentStatus = (status?: string) => (
  status === 'FAILED' || status === 'error'
);

const isPendingGraphEnrichment = (doc: Document) => {
  if (doc.status !== 'READY_BASIC') return false;
  const step = (doc.processingStep || '').toUpperCase();
  return step.includes('ENRICHMENT')
    && /(QUEUED|RETRYING|LOADING|PREPARING|INITIALIZING|BUILDING)/.test(step);
};

const makeSafeTextFilename = (title: string) => {
  const printable = Array.from(title.trim())
    .map((char) => char.charCodeAt(0) < 32 ? '-' : char)
    .join('');
  const safe = printable.replace(/[<>:"/\\|?*]+/g, '-').replace(/\s+/g, ' ').trim();
  return `${(safe || 'pasted-study-note').slice(0, 80)}.md`;
};

export default function KnowledgeBase() {
  const { t } = useI18n();
  const { pushToast } = useOutletContext<AppOutletContext>();
  const [documents, setDocuments] = useState<Document[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [loadFailed, setLoadFailed] = useState(false);
  const dataRequestRef = useRef(0);
  const [searchQuery, setSearchQuery] = useState(() => sessionStorage.getItem('kb-search') || '');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [selectedCategory, setSelectedCategory] = useState<string | null>(() => (
    sessionStorage.getItem('kb-selected-category') || null
  ));
  const [uploadState, setUploadState] = useState<UploadState>({
    isUploading: false,
    currentFile: '',
    currentIndex: 0,
    totalFiles: 0,
    uploadPercent: 0,
    stage: 'done',
  });
  const [showSourcePopover, setShowSourcePopover] = useState(false);
  const [isMaterialDragOver, setIsMaterialDragOver] = useState(false);
  const [sourceUrl, setSourceUrl] = useState('');
  const [sourceTitle, setSourceTitle] = useState('');
  const [sourceInputMode, setSourceInputMode] = useState<'file' | 'url' | 'text'>('file');
  const [pastedSourceText, setPastedSourceText] = useState('');
  const [isImportingSource, setIsImportingSource] = useState(false);
  const [showCategoryModal, setShowCategoryModal] = useState(false);
  const [newCategoryName, setNewCategoryName] = useState('');
  const [newCategoryDescription, setNewCategoryDescription] = useState('');
  const [workspaceId, setWorkspaceId] = useState<string>('');
  const [processingDocs, setProcessingDocs] = useState<Set<string>>(new Set());
  const [processingDocsInfo, setProcessingDocsInfo] = useState<Map<string, Document>>(new Map());
  const [hasBackgroundDocumentWork, setHasBackgroundDocumentWork] = useState(false);
  const pollingRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const documentStatusRef = useRef<Map<string, string>>(new Map());
  const seenProcessingDocIdsRef = useRef<Set<string>>(new Set());
  const notifiedFailedDocIdsRef = useRef<Set<string>>(new Set());
  const sourceFileInputRef = useRef<HTMLInputElement | null>(null);

  // --- New states for enhancements ---
  const [viewMode, setViewMode] = useState<'active' | 'archived'>(() => (
    sessionStorage.getItem('kb-view-mode') === 'archived' ? 'archived' : 'active'
  ));
  const [deletePopoverId, setDeletePopoverId] = useState<string | null>(null);
  const [deleteCatPopoverId, setDeleteCatPopoverId] = useState<string | null>(null);
  const [deletingDocIds, setDeletingDocIds] = useState<Set<string>>(new Set());
  const [retryingEnrichmentIds, setRetryingEnrichmentIds] = useState<Set<string>>(new Set());
  const [deletingCatId, setDeletingCatId] = useState<string | null>(null);
  const [viewDocId, setViewDocId] = useState<string | null>(null);
  const [viewDocMimeType, setViewDocMimeType] = useState<string>('');
  const [viewDocName, setViewDocName] = useState<string>('');
  const [openCategoryDropdown, setOpenCategoryDropdown] = useState<string | null>(null);
  const [cardMenuOpenId, setCardMenuOpenId] = useState<string | null>(null);

  // --- Sort state ---
  const [sortBy, setSortBy] = useState<'date' | 'name' | 'size' | 'status'>(() => {
    const saved = sessionStorage.getItem('kb-sort-by');
    return saved === 'name' || saved === 'size' || saved === 'status' ? saved : 'date';
  });
  const [sortOrder, setSortOrder] = useState<'asc' | 'desc'>(() => (
    sessionStorage.getItem('kb-sort-order') === 'asc' ? 'asc' : 'desc'
  ));
  const [showSortMenu, setShowSortMenu] = useState(false);

  useEffect(() => {
    sessionStorage.setItem('kb-search', searchQuery);
    sessionStorage.setItem('kb-view-mode', viewMode);
    sessionStorage.setItem('kb-sort-by', sortBy);
    sessionStorage.setItem('kb-sort-order', sortOrder);
    if (selectedCategory) sessionStorage.setItem('kb-selected-category', selectedCategory);
    else sessionStorage.removeItem('kb-selected-category');
  }, [searchQuery, selectedCategory, sortBy, sortOrder, viewMode]);

  // --- Batch selection state ---
  const [selectedDocIds, setSelectedDocIds] = useState<Set<string>>(new Set());
  const [showBatchDeleteConfirm, setShowBatchDeleteConfirm] = useState(false);

  // --- Queue dropdown states ---
  const [showUploadQueue, setShowUploadQueue] = useState(false);
  const [showDownloadQueue, setShowDownloadQueue] = useState(false);
  const [downloadQueue, setDownloadQueue] = useState<Map<string, { name: string; progress: number; status: 'downloading' | 'done' | 'error' }>>(new Map());
  // On mount, clear any stale download queue from session (don't restore stuck items)
  useEffect(() => {
    sessionStorage.removeItem('ocr_ink_download_queue');
  }, []);
  const [showDownloadHistory, setShowDownloadHistory] = useState(false);
  const [downloadHistory, setDownloadHistory] = useState<Array<{ id: string; name: string; time: Date }>>(() => {
    try {
      const saved = localStorage.getItem('ocr_ink_download_history');
      if (saved) {
        const parsed: unknown = JSON.parse(saved);
        if (Array.isArray(parsed)) {
          return parsed.flatMap((item) => {
            if (!item || typeof item !== 'object') return [];
            const value = item as { id?: unknown; name?: unknown; time?: unknown };
            if (typeof value.id !== 'string' || typeof value.name !== 'string') return [];
            return [{ id: value.id, name: value.name, time: new Date(String(value.time || '')) }];
          });
        }
      }
    } catch (e) {
      console.error('Failed to parse download history', e);
    }
    return [];
  });

  // Persist download history
  useEffect(() => {
    localStorage.setItem('ocr_ink_download_history', JSON.stringify(downloadHistory));
  }, [downloadHistory]);

  const [searchParams, setSearchParams] = useSearchParams();

  useEffect(() => {
    const docId = searchParams.get('docId');
    if (docId) {
      apiClient.getDocument(docId)
        .then((doc) => {
          if (doc) {
            setViewDocId(doc.id);
            setViewDocName(doc.name || doc.originalName || doc.title || 'document');
            setViewDocMimeType(doc.mimeType || '');
          }
        })
        .catch((err) => {
          console.error('Failed to auto-load doc detail:', err);
        })
        .finally(() => {
          const newParams = new URLSearchParams(searchParams);
          newParams.delete('docId');
          setSearchParams(newParams, { replace: true });
        });
    }
  }, [searchParams, setSearchParams]);

  // Download queue is ephemeral - no session persistence (downloads die on F5)

  const getErrorMessage = (error: unknown) => {
    if (error instanceof Error && error.message) return error.message;
    if (typeof error === 'string') return error;
    return t.common?.error || 'Error';
  };

  const saveBlobAsFile = (blob: Blob, filename: string) => {
    const objectUrl = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = objectUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    window.setTimeout(() => URL.revokeObjectURL(objectUrl), 1000);
  };

  // Debounced search
  useEffect(() => {
    const timer = setTimeout(() => setDebouncedSearch(searchQuery), 300);
    return () => clearTimeout(timer);
  }, [searchQuery]);

  // NOTE: Removed pre-fetch logic that caused 500/CORS errors when files don't exist on disk.
  // Documents are loaded on-demand when the user opens the viewer.

  // Load workspace on mount
  useEffect(() => {
    const loadWorkspace = async () => {
      try {
        const workspaces = await apiClient.getWorkspaces();
        if (workspaces.length > 0) {
          const savedId = localStorage.getItem('currentWorkspaceId');
          const selectedWorkspace = workspaces.find((workspace) => workspace.id === savedId) || workspaces[0];
          setWorkspaceId(selectedWorkspace.id);
          localStorage.setItem('currentWorkspaceId', selectedWorkspace.id);
        }
      } catch (error) {
        console.error('Failed to load workspaces:', error);
      }
    };
    loadWorkspace();
  }, []);

  useEffect(() => {
    const handleWorkspaceChanged = (event: Event) => {
      const nextWorkspaceId = (event as CustomEvent<{ workspaceId?: string | null }>).detail?.workspaceId
        || localStorage.getItem('currentWorkspaceId');
      if (!nextWorkspaceId || nextWorkspaceId === workspaceId) return;

      setWorkspaceId(nextWorkspaceId);
      setSelectedCategory(null);
      setSelectedDocIds(new Set());
      setViewDocId(null);
      setHasBackgroundDocumentWork(false);
      documentStatusRef.current = new Map();
      seenProcessingDocIdsRef.current = new Set();
      notifiedFailedDocIdsRef.current = new Set();
    };

    window.addEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
    window.addEventListener('storage', handleWorkspaceChanged as EventListener);
    return () => {
      window.removeEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
      window.removeEventListener('storage', handleWorkspaceChanged as EventListener);
    };
  }, [workspaceId]);

  const loadData = useCallback(async (silent = false) => {
    if (!workspaceId) return;
    const requestId = ++dataRequestRef.current;

    try {
      const includeArchived = viewMode === 'archived';
      const cachedDocs = queryClient.getQueryData<Document[]>(QUERY_KEYS.documents(workspaceId, includeArchived));
      if (cachedDocs) setDocuments(cachedDocs);
      else if (!silent) {
        setDocuments([]);
        setCategories([]);
      }
      if (!silent && !cachedDocs) setIsLoading(true);
      const [docs, cats] = await Promise.all([
        apiClient.getDocuments(workspaceId, {
          includeArchived,
        }),
        apiClient.getCategories(workspaceId),
      ]);
      if (requestId !== dataRequestRef.current) return;
      setDocuments(docs);
      setCategories(cats);
      setLoadFailed(false);
      queryClient.setQueryData(QUERY_KEYS.documents(workspaceId, includeArchived), docs);

      // Track processing documents with their info
      const processing = new Set<string>();
      const processingInfo = new Map<string, Document>();
      const nextStatuses = new Map<string, string>();
      let backgroundWorkPending = false;
      docs.forEach(doc => {
        const status = doc.status || '';
        const previousStatus = documentStatusRef.current.get(doc.id);
        nextStatuses.set(doc.id, status);

        if (isProcessingDocumentStatus(status)) {
          backgroundWorkPending = true;
          processing.add(doc.id);
          processingInfo.set(doc.id, doc);
          seenProcessingDocIdsRef.current.add(doc.id);
          notifiedFailedDocIdsRef.current.delete(doc.id);
        } else if (isFailedDocumentStatus(status)) {
          const wasProcessing = isProcessingDocumentStatus(previousStatus) || seenProcessingDocIdsRef.current.has(doc.id);
          if (wasProcessing && !notifiedFailedDocIdsRef.current.has(doc.id)) {
            const docName = doc.name || doc.originalName || doc.title || (t.kb?.document || 'Document');
            const detail = doc.processingStep || doc.contentSummary || t.kb?.processingFailedGeneric || 'Processing failed.';
            pushToast({
              type: 'error',
              message: `${t.kb?.processingFailed || 'Processing failed'}: ${docName} (${detail})`,
            });
            notifiedFailedDocIdsRef.current.add(doc.id);
          }
        }
        if (isPendingGraphEnrichment(doc)) {
          backgroundWorkPending = true;
        }
      });
      documentStatusRef.current = nextStatuses;
      setProcessingDocs(processing);
      setProcessingDocsInfo(processingInfo);
      setHasBackgroundDocumentWork(backgroundWorkPending);

    } catch (error) {
      if (requestId !== dataRequestRef.current) return;
      setLoadFailed(true);
      console.error('Failed to load data:', error);
    } finally {
      if (requestId === dataRequestRef.current) setIsLoading(false);
    }
  }, [workspaceId, viewMode, pushToast, t]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  // Prevent background scrolling when popovers or modals are active
  useEffect(() => {
    const contentArea = document.getElementById('kb-content-area');
    const isOverlayOpen = !!(
      cardMenuOpenId ||
      openCategoryDropdown ||
      showDownloadHistory ||
      deletePopoverId ||
      deleteCatPopoverId ||
      showCategoryModal ||
      viewDocId ||
      showSourcePopover
    );

    if (isOverlayOpen) {
      document.body.style.overflow = 'hidden';
      if (contentArea) contentArea.style.overflow = 'hidden';
    } else {
      document.body.style.overflow = '';
      if (contentArea) contentArea.style.overflow = 'auto';
    }
    return () => {
      document.body.style.overflow = '';
      if (contentArea) contentArea.style.overflow = 'auto';
    };
  }, [
    cardMenuOpenId,
    openCategoryDropdown,
    showDownloadHistory,
    deletePopoverId,
    deleteCatPopoverId,
    showCategoryModal,
    viewDocId,
    showSourcePopover
  ]);

  // Poll the document list while background jobs are active. This keeps the
  // queue realtime without issuing one request per processing document.
  useEffect(() => {
    if (hasBackgroundDocumentWork) {
      pollingRef.current = setInterval(async () => {
        await loadData(true);
      }, 2000);
    } else {
      if (pollingRef.current) {
        clearInterval(pollingRef.current);
        pollingRef.current = null;
      }
    }

    return () => {
      if (pollingRef.current) {
        clearInterval(pollingRef.current);
      }
    };
  }, [hasBackgroundDocumentWork, loadData]);

  // --- Download a single document ---
  const handleDownloadDoc = async (docId: string, docName: string) => {
    // Use actual document name from the found document object
    const doc = documents.find(d => d.id === docId);
    const realName = doc?.name || doc?.originalName || doc?.title || docName;
    const key = docId;
    setDownloadQueue(prev => {
      const next = new Map(prev);
      next.set(key, { name: realName, progress: 10, status: 'downloading' });
      return next;
    });
    try {
      // Fetch first so failed/empty downloads do not get recorded as success.
      const { blob, filename, mimeType } = await apiClient.downloadDocumentBlob(docId);
      if (blob.size <= 0) {
        throw new Error(t.kb?.downloadEmpty || 'Downloaded file is empty');
      }
      if (mimeType.includes('application/json')) {
        const body = await blob.text().catch(() => '');
        throw new Error(body || t.kb?.downloadFailed || 'Download failed');
      }

      setDownloadQueue(prev => {
        const next = new Map(prev);
        next.set(key, { name: realName, progress: 90, status: 'downloading' });
        return next;
      });

      const verifiedName = filename && filename !== 'document' ? filename : realName;
      saveBlobAsFile(blob, verifiedName);

      setDownloadQueue(prev => {
        const next = new Map(prev);
        next.set(key, { name: verifiedName, progress: 100, status: 'done' });
        return next;
      });
      // Save to download history with REAL filename
      setDownloadHistory(prev => [{ id: docId, name: verifiedName, time: new Date() }, ...prev].slice(0, 50));
      pushToast({ type: 'success', message: `${t.kb?.downloaded || 'Downloaded'}: ${verifiedName}` });
      // Auto-remove from active queue after 3s
      setTimeout(() => {
        setDownloadQueue(prev => {
          const next = new Map(prev);
          next.delete(key);
          return next;
        });
      }, 3000);
    } catch (error: unknown) {
      console.error('Download failed:', error);
      setDownloadQueue(prev => {
        const next = new Map(prev);
        next.set(key, { name: realName, progress: 0, status: 'error' });
        return next;
      });
      pushToast({ type: 'error', message: `${t.kb?.downloadFailed || 'Download failed'}: ${realName} (${getErrorMessage(error)})` });
      // Auto-remove error from queue after 5s
      setTimeout(() => {
        setDownloadQueue(prev => {
          const next = new Map(prev);
          next.delete(key);
          return next;
        });
      }, 5000);
    }
  };

  const handleImportSource = async () => {
    const urls = parseSourceUrls(sourceUrl);
    if (!workspaceId || urls.length === 0) return;

    const invalidUrls = urls.filter((url) => {
      try {
        const parsed = new URL(url);
        return !['http:', 'https:'].includes(parsed.protocol);
      } catch {
        return true;
      }
    });
    if (invalidUrls.length > 0) {
      pushToast({ type: 'error', message: `${t.kb?.invalidSourceUrls || 'Invalid URL'}: ${invalidUrls[0]}` });
      return;
    }

    const directMediaUrl = urls.find(isDirectMediaUrl);
    if (directMediaUrl) {
      pushToast({
        type: 'error',
        message: t.kb?.directMediaUrlBlocked || 'Direct media links are not supported. Upload audio or add a YouTube transcript source.',
      });
      return;
    }

    setIsImportingSource(true);
    let successCount = 0;
    try {
      for (const url of urls) {
        const sourceType = isYoutubeUrl(url) ? 'youtube' : 'web';
        const doc = await apiClient.uploadDocumentFromUrl(workspaceId, {
          url,
          title: urls.length === 1 ? sourceTitle.trim() || undefined : undefined,
          sourceType,
        });
        successCount += 1;
        setProcessingDocs(prev => new Set(prev).add(doc.id));
        setProcessingDocsInfo(prev => {
          const next = new Map(prev);
          next.set(doc.id, doc);
          return next;
        });
      }
      setSourceUrl('');
      setSourceTitle('');
      setShowSourcePopover(false);
      await loadData();
      pushToast({
        type: 'success',
        message: successCount > 1
          ? `${t.kb?.sourcesAdded || 'Sources queued'}: ${successCount}`
          : (t.kb?.sourceAdded || 'Source added and queued for processing.'),
      });
    } catch (error) {
      const prefix = successCount > 0 ? `${successCount}/${urls.length} ${t.kb?.sourcesAdded || 'sources queued'}. ` : '';
      pushToast({ type: 'error', message: `${prefix}${t.kb?.sourceAddFailed || 'Could not add source'}: ${getErrorMessage(error)}` });
    } finally {
      setIsImportingSource(false);
    }
  };

  const handleImportPastedText = async () => {
    const text = pastedSourceText.trim();
    if (!workspaceId || !text) return;
    if (text.length < 40) {
      pushToast({ type: 'error', message: t.kb?.pastedTextTooShort || 'Paste a little more content before adding it.' });
      return;
    }

    setIsImportingSource(true);
    try {
      const title = sourceTitle.trim() || t.kb?.pastedTextDefaultTitle || 'Pasted study note';
      const markdown = `# ${title}\n\n${text}\n`;
      const file = new File([markdown], makeSafeTextFilename(title), { type: 'text/markdown' });
      const doc = await apiClient.uploadDocument(workspaceId, file);
      setProcessingDocs(prev => new Set(prev).add(doc.id));
      setProcessingDocsInfo(prev => {
        const next = new Map(prev);
        next.set(doc.id, doc);
        return next;
      });
      setPastedSourceText('');
      setSourceTitle('');
      setShowSourcePopover(false);
      await loadData();
      pushToast({ type: 'success', message: t.kb?.pastedTextAdded || 'Pasted text added and queued for processing.' });
    } catch (error) {
      pushToast({ type: 'error', message: `${t.kb?.sourceAddFailed || 'Could not add source'}: ${getErrorMessage(error)}` });
    } finally {
      setIsImportingSource(false);
    }
  };

  const handleMaterialDrop = (event: DragEvent<HTMLDivElement>) => {
    event.preventDefault();
    event.stopPropagation();
    setIsMaterialDragOver(false);
    const files = event.dataTransfer.files;
    if (files && files.length > 0) {
      setShowSourcePopover(false);
      handleUpload(files);
    }
  };

  // --- Upload: auto-assign to selected category ---
  const handleUpload = async (files: FileList) => {
    if (!workspaceId) return;

    const fileArray = Array.from(files);
    const validFiles: File[] = [];
    let emptyCount = 0;

    for (const file of fileArray) {
      if (file.size <= 0) {
        emptyCount++;
        continue;
      }

      const validation = validateFile(file);
      if (validation.valid === false) {
        const validationMessages: Record<FileValidationErrorCode, string> = {
          video_not_supported: t.kb?.videoUploadUnsupported
            || 'Không hỗ trợ tải lên video. Hãy tải tệp âm thanh hoặc thêm liên kết YouTube.',
          type_not_supported: `${t.kb?.unsupportedFileType || 'Loại tệp không được hỗ trợ'}${validation.extension ? ` (.${validation.extension})` : ''}.`,
          file_too_large: `${t.kb?.fileTooLarge || 'Tệp vượt quá dung lượng tối đa'}${validation.maxSize ? ` (${validation.maxSize})` : ''}.`,
        };
        pushToast({ type: 'error', message: `${file.name}: ${validationMessages[validation.code]}` });
        continue;
      }

      validFiles.push(file);
    }

    if (emptyCount > 0) {
      pushToast({
        type: 'info',
        message: `${emptyCount} ${t.kb.emptyFileSkipped}`,
      });
    }

    if (validFiles.length === 0) return;

    setUploadState({
      isUploading: true,
      currentFile: validFiles[0]?.name || '',
      currentIndex: 0,
      totalFiles: validFiles.length,
      uploadPercent: 0,
      stage: 'uploading',
    });

    let successCount = 0;
    let skipCount = 0;
    let completedCount = 0;
    let currentIndex = 0;

    const uploadNext = async (): Promise<void> => {
      if (currentIndex >= validFiles.length) return;

      const file = validFiles[currentIndex++];

      try {
        const doc = await apiClient.uploadDocument(workspaceId, file);
        successCount++;
        setProcessingDocs(prev => new Set(prev).add(doc.id));
        setProcessingDocsInfo(prev => {
          const next = new Map(prev);
          next.set(doc.id, doc);
          return next;
        });

        // Auto-assign to selected category if one is selected
        if (selectedCategory && selectedCategory !== 'uncategorized') {
          apiClient.setDocumentCategory(doc.id, selectedCategory).catch(e => {
            console.warn('Auto-assign category failed:', e);
            pushToast({ type: 'error', message: `${t.kb?.autoAssignCategoryFailed || 'Auto-assign category failed'}: ${file.name}` });
          });
        }

        // Fire-and-forget auto-categorize (DON'T await - this was causing 95% stuck!)
        apiClient.categorizeDocument(doc.id).catch(e => {
          console.warn('Auto-categorize pending:', e);
          pushToast({ type: 'error', message: `${t.kb?.autoCategorizeFailed || 'Auto-categorize failed'}: ${file.name}` });
        });
      } catch (error) {
        skipCount++;
        const rawMsg = error instanceof Error ? error.message : 'Upload failed';
        // Translate common backend errors to i18n
        let msg = rawMsg;
        if ((error instanceof ApiRequestError && error.status === 409)
          || /trùng lặp|cùng nội dung|duplicate|already exists|đã tồn tại/i.test(rawMsg)) {
          msg = t.kb?.duplicateDocument || 'This study material already exists in the workspace.';
        } else if ((error instanceof ApiRequestError && error.status === 415)
          || /not allowed|not supported|unsupported|executable|forbidden/i.test(rawMsg)) {
          const extension = getFileExtension(file.name);
          msg = VIDEO_EXTENSIONS.has(extension) || file.type.toLowerCase().startsWith('video/')
            ? t.kb?.videoUploadUnsupported
              || 'Không hỗ trợ tải lên video. Hãy tải tệp âm thanh hoặc thêm liên kết YouTube.'
            : `${t.kb?.unsupportedFileType || 'Loại tệp không được hỗ trợ'}${extension ? ` (.${extension})` : ''}.`;
        }
        pushToast({ type: 'error', message: `${file.name}: ${msg}` });
        console.warn(`Skipped file ${file.name}:`, rawMsg);
      } finally {
        completedCount++;
        setUploadState(prev => ({
          ...prev,
          currentFile: file.name,
          currentIndex: completedCount - 1,
          uploadPercent: Math.floor((completedCount / validFiles.length) * 100),
          stage: 'uploading',
        }));
        await uploadNext();
      }
    };

    // Start MAX 3 concurrent upload workers
    const workers = [];
    for (let i = 0; i < Math.min(3, validFiles.length); i++) {
      workers.push(uploadNext());
    }
    await Promise.all(workers);

    setUploadState(prev => ({ ...prev, stage: 'done', isUploading: false, uploadPercent: 100 }));
    await loadData();

    if (successCount > 0) {
      pushToast({ type: 'success', message: `${successCount} ${t.kb?.filesUploaded || 'file(s) uploaded successfully'}` });
    }

    setTimeout(() => {
      setUploadState({
        isUploading: false,
        currentFile: '',
        currentIndex: 0,
        totalFiles: 0,
        uploadPercent: 0,
        stage: 'done',
      });
    }, 3000);
  };

  // --- Delete with popover (supports concurrent deletions) ---
  const handleDelete = (docId: string) => {
    setDeletePopoverId(null);
    // Add to deleting set immediately for instant UI feedback
    setDeletingDocIds(prev => new Set(prev).add(docId));

    // Also remove from processing panel immediately so it doesn't show as ghost
    setProcessingDocs(prev => {
      const next = new Set(prev);
      next.delete(docId);
      return next;
    });
    setProcessingDocsInfo(prev => {
      const next = new Map(prev);
      next.delete(docId);
      return next;
    });

    // Fire-and-forget async deletion (non-blocking)
    (async () => {
      try {
        const doc = documents.find(d => d.id === docId);
        const wasProcessing = doc && (doc.status === 'NEW' || doc.status === 'INDEXING');
        await apiClient.deleteDocument(docId);
        if (wasProcessing) {
          pushToast({ type: 'info', message: t.kb?.canceledProcessing || 'Processing canceled and document deleted' });
        }
        // Remove from local list immediately for snappy UI
        setDocuments(prev => prev.filter(d => d.id !== docId));
      } catch (error) {
        console.error('Delete failed:', error);
        pushToast({ type: 'error', message: `${t.kb?.deleteFailed || 'Delete failed'}: ${getErrorMessage(error)}` });
      } finally {
        setDeletingDocIds(prev => {
          const next = new Set(prev);
          next.delete(docId);
          return next;
        });
        loadData();
      }
    })();
  };

  // --- Batch delete handler ---
  const handleBatchDelete = async () => {
    setShowBatchDeleteConfirm(false);
    const idsToDelete = Array.from(selectedDocIds);
    if (idsToDelete.length === 0) return;
    // Immediately add all to deleting state
    setDeletingDocIds(prev => {
      const next = new Set(prev);
      idsToDelete.forEach(id => next.add(id));
      return next;
    });
    setSelectedDocIds(new Set());

    pushToast({ type: 'info', message: `${t.kb?.batchDeleting || 'Deleting documents...'} (${idsToDelete.length})` });

    const results = await Promise.allSettled(
      idsToDelete.map(async (docId) => {
        try {
          await apiClient.deleteDocument(docId);
          setDocuments(prev => prev.filter(d => d.id !== docId));
          return { docId, ok: true };
        } catch (error) {
          console.error(`Batch delete failed for ${docId}:`, error);
          return { docId, ok: false, error };
        } finally {
          setDeletingDocIds(prev => {
            const next = new Set(prev);
            next.delete(docId);
            return next;
          });
        }
      })
    );

    const failed = results.filter(result =>
      result.status === 'rejected' || (result.status === 'fulfilled' && !result.value.ok)
    );
    const successCount = idsToDelete.length - failed.length;

    if (failed.length > 0) {
      pushToast({
        type: 'error',
        message: `${t.kb?.batchDeleteFailed || 'Delete failed for a document'} (${failed.length}/${idsToDelete.length})`,
      });
    } else {
      pushToast({
        type: 'success',
        message: `${t.kb?.batchDeleteSuccess || 'Documents deleted'} (${successCount})`,
      });
    }

    await loadData();
  };

  // --- Toggle selection ---
  const toggleDocSelection = (docId: string) => {
    setSelectedDocIds(prev => {
      const next = new Set(prev);
      if (next.has(docId)) {
        next.delete(docId);
      } else {
        next.add(docId);
      }
      return next;
    });
  };

  const toggleSelectAll = () => {
    if (selectedDocIds.size === filteredDocuments.length) {
      setSelectedDocIds(new Set());
    } else {
      setSelectedDocIds(new Set(filteredDocuments.map(d => d.id)));
    }
  };

  // --- Archive ---
  const handleArchive = async (docId: string) => {
    try {
      await apiClient.archiveDocument(docId);
      await loadData();
      pushToast({ type: 'success', message: t.kb?.archiveSuccess || 'Document archived' });
    } catch (error) {
      console.error('Archive failed:', error);
      pushToast({ type: 'error', message: `${t.kb?.archiveFailed || 'Archive failed'}: ${getErrorMessage(error)}` });
    }
  };

  // --- Restore ---
  const handleRestore = async (docId: string) => {
    try {
      await apiClient.restoreDocument(docId);
      await loadData();
      pushToast({ type: 'success', message: t.kb?.restoreSuccess || 'Document restored' });
    } catch (error) {
      console.error('Restore failed:', error);
      pushToast({ type: 'error', message: `${t.kb?.restoreFailed || 'Restore failed'}: ${getErrorMessage(error)}` });
    }
  };

  // --- View document (opens DocumentViewer modal) ---
  const handleViewDocument = (docId: string) => {
    const doc = documents.find(d => d.id === docId);
    setViewDocId(docId);
    setViewDocName(doc?.name || doc?.originalName || doc?.title || 'document');
    setViewDocMimeType(doc?.mimeType || '');
  };

  const closeDocViewer = () => {
    setViewDocId(null);
    setViewDocMimeType('');
    setViewDocName('');
  };

  const handleCreateCategory = async () => {
    if (!workspaceId || !newCategoryName.trim()) return;
    try {
      await apiClient.createCategory(workspaceId, {
        name: newCategoryName.trim(),
        description: newCategoryDescription.trim() || undefined,
      });
      setNewCategoryName('');
      setNewCategoryDescription('');
      setShowCategoryModal(false);
      await loadData();
      notifyWorkspaceDataChanged(workspaceId);
      pushToast({ type: 'success', message: t.kb?.createCategorySuccess || 'Category created' });
    } catch (error) {
      console.error('Create category failed:', error);
      pushToast({ type: 'error', message: `${t.kb?.createCategoryFailed || 'Create category failed'}: ${getErrorMessage(error)}` });
    }
  };

  const handleDeleteCategory = async (categoryId: string) => {
    try {
      setDeleteCatPopoverId(null);
      setDeletingCatId(categoryId);
      await apiClient.deleteCategory(categoryId);
      if (selectedCategory === categoryId) {
        setSelectedCategory(null);
      }
      await loadData();
      if (workspaceId) notifyWorkspaceDataChanged(workspaceId);
      pushToast({ type: 'success', message: t.kb?.deleteCategorySuccess || 'Category deleted' });
    } catch (error) {
      console.error('Delete category failed:', error);
      pushToast({ type: 'error', message: `${t.kb?.deleteCategoryFailed || 'Delete category failed'}: ${getErrorMessage(error)}` });
    } finally {
      setDeletingCatId(null);
    }
  };

  const handleMoveToCategory = async (docId: string, categoryId: string | null) => {
    try {
      setDocuments(prev => prev.map(doc =>
        doc.id === docId ? { ...doc, categoryId: categoryId || undefined } : doc
      ));
      await apiClient.setDocumentCategory(docId, categoryId);
      setOpenCategoryDropdown(null);
      await loadData();
      if (workspaceId) notifyWorkspaceDataChanged(workspaceId);
      pushToast({ type: 'success', message: t.kb?.moveCategorySuccess || 'Document category updated' });
    } catch (error) {
      console.error('Move to category failed:', error);
      pushToast({ type: 'error', message: `${t.kb?.moveCategoryFailed || 'Move to category failed'}: ${getErrorMessage(error)}` });
      await loadData();
    }
  };

  const formatSize = (bytes: number) => {
    if (!bytes || bytes === 0) return '—';
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
  };

  const getStatusInfo = (status: string) => {
    switch (status) {
      case 'READY':
      case 'READY_BASIC':
      case 'indexed':
        return { color: 'bg-green-500/20 text-green-700 dark:text-green-400', label: t.kb?.statusReady || 'Ready', icon: '✓' };
      case 'READY_ENRICHED':
        return { color: 'bg-purple-500/20 text-purple-700 dark:text-purple-400', label: t.kb?.statusEnriched || 'Enriched', icon: '⚡' };
      case 'INDEXING':
      case 'processing':
        return { color: 'bg-blue-500/20 text-blue-700 dark:text-blue-400', label: t.kb?.statusProcessing || 'Processing', icon: '⟳' };
      case 'NEW':
        return { color: 'bg-yellow-500/20 text-yellow-700 dark:text-yellow-400', label: t.kb?.statusQueued || 'Queued', icon: '⏳' };
      case 'FAILED':
      case 'error':
        return { color: 'bg-red-500/20 text-red-700 dark:text-red-400', label: t.kb?.statusError || 'Error', icon: '✗' };
      case 'DELETED':
        return { color: 'bg-gray-500/20 text-gray-500', label: t.kb?.statusDeleted || 'Deleted', icon: '🗑' };
      case 'ARCHIVED':
        return { color: 'bg-amber-500/20 text-amber-700 dark:text-amber-400', label: t.kb?.statusArchived || t.kb?.archived || 'Archived', icon: '📦' };
      default:
        return { color: 'bg-gray-500/20 text-gray-700 dark:text-gray-400', label: status, icon: '?' };
    }
  };

  const isProcessing = (status: string) => {
    return isProcessingDocumentStatus(status);
  };

  const handleRetryEnrichment = async (docId: string) => {
    setRetryingEnrichmentIds(prev => new Set(prev).add(docId));
    setHasBackgroundDocumentWork(true);
    setDocuments(prev => prev.map(doc => doc.id === docId
      ? { ...doc, processingProgress: 0, processingStep: 'STRICT_NEO4J enrichment queued by user' }
      : doc));
    try {
      await apiClient.retryDocumentEnrichment(docId);
      pushToast({
        type: 'success',
        message: t.kb?.enrichmentRetryQueued || 'Graph enrichment was queued again.',
      });
      await loadData(true);
    } catch (error) {
      console.error('Retry enrichment failed:', error);
      pushToast({
        type: 'error',
        message: `${t.kb?.enrichmentRetryFailed || 'Could not retry graph enrichment'}: ${getErrorMessage(error)}`,
      });
      await loadData(true);
    } finally {
      setRetryingEnrichmentIds(prev => {
        const next = new Set(prev);
        next.delete(docId);
        return next;
      });
    }
  };

  const getStrictNeo4jWarning = (doc: Document) => {
    const step = doc.processingStep || '';
    const normalized = step.toUpperCase();
    if (doc.status !== 'READY_BASIC' || !normalized.includes('ENRICHMENT')) return null;
    if (!/(STRICT_NEO4J|FAILED|SKIPPED|QUEUED|RETRYING)/.test(normalized)) return null;
    return step;
  };

  const getGraphEnrichmentStage = (doc: Document) => {
    const step = (doc.processingStep || '').toUpperCase();
    if (step.includes('RETRYING')) return t.kb?.enrichmentStageRetrying || 'Retrying';
    if (step.includes('QUEUED')) return t.kb?.enrichmentStageQueued || 'Queued';
    if (step.includes('LOADING')) return t.kb?.enrichmentStageLoading || 'Loading content';
    if (step.includes('PREPARING')) return t.kb?.enrichmentStagePreparing || 'Preparing content';
    if (step.includes('INITIALIZING')) return t.kb?.enrichmentStageInitializing || 'Initializing';
    if (step.includes('BUILDING')) return t.kb?.enrichmentStageBuilding || 'Building graph';
    return t.kb?.enrichmentRetrying || 'Retrying graph enrichment...';
  };

  // Filter documents: category + client-side search + active/archived + sort
  const filteredDocuments = useMemo(() => {
    let filtered = documents;

    // Filter by archived mode
    if (viewMode === 'archived') {
      filtered = filtered.filter(d => d.status === 'ARCHIVED');
    } else {
      filtered = filtered.filter(d => d.status !== 'ARCHIVED' && d.status !== 'DELETED');
    }

    // Filter by category
    if (selectedCategory === 'uncategorized') {
      filtered = filtered.filter(d => !d.categoryId);
    } else if (selectedCategory) {
      filtered = filtered.filter(d => d.categoryId === selectedCategory);
    }

    // Client-side search filter
    if (debouncedSearch) {
      const q = debouncedSearch.toLowerCase();
      filtered = filtered.filter(d =>
        (d.title?.toLowerCase().includes(q)) ||
        (d.name?.toLowerCase().includes(q)) ||
        (d.originalName?.toLowerCase().includes(q))
      );
    }

    // Sort
    const sorted = [...filtered].sort((a, b) => {
      let cmp = 0;
      switch (sortBy) {
        case 'name':
          cmp = (a.name || a.title || '').localeCompare(b.name || b.title || '');
          break;
        case 'date':
          cmp = new Date(a.createdAt).getTime() - new Date(b.createdAt).getTime();
          break;
        case 'size':
          cmp = (a.size || 0) - (b.size || 0);
          break;
        case 'status':
          cmp = (a.status || '').localeCompare(b.status || '');
          break;
      }
      return sortOrder === 'asc' ? cmp : -cmp;
    });

    return sorted;
  }, [documents, selectedCategory, debouncedSearch, viewMode, sortBy, sortOrder]);

  // Count documents respecting active/archived tab
  const tabDocuments = viewMode === 'archived'
    ? documents.filter(d => d.status === 'ARCHIVED')
    : documents.filter(d => d.status !== 'DELETED' && d.status !== 'ARCHIVED');
  const uncategorizedCount = tabDocuments.filter(d => !d.categoryId).length;

  return (
    <div className="flex min-h-[calc(100vh-88px)] min-w-0 flex-col gap-2 md:h-[calc(100vh-88px)] md:min-h-0 md:flex-row md:overflow-hidden">
      {/* Categories Sidebar */}
      <div className="flex max-h-56 w-full shrink-0 flex-col gap-2 md:max-h-none md:w-60">
        {/* Categories Header */}
        <div className="flex items-center justify-between rounded-xl border border-border bg-card/50 p-2">
          <h2 className="font-semibold">{t.kb?.categories || 'Categories'}</h2>
          <button
            onClick={() => setShowCategoryModal(true)}
            className="p-1.5 rounded-lg hover:bg-muted transition"
            title={t.kb?.addCategory || 'Add Category'}
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
          </button>
        </div>

        {/* Categories List */}
        <div className="flex-1 flex flex-col gap-1 rounded-xl border border-border bg-card/50 p-2 overflow-hidden">
          <div className="space-y-1 flex-1 overflow-y-auto scrollbar-thin pr-1">
            <button
              onClick={() => setSelectedCategory(null)}
              className={`w-full text-left px-2.5 py-2 rounded-lg text-sm transition flex items-center justify-between ${selectedCategory === null ? 'bg-primary/10 text-primary font-medium' : 'hover:bg-muted'
                }`}
            >
              <span className="flex items-center gap-2">
                <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10" />
                </svg>
                {t.kb?.allDocuments || 'All Documents'}
              </span>
              <span className="text-xs bg-muted px-2 py-0.5 rounded-full">{tabDocuments.length}</span>
            </button>

            {/* Category List */}
            {categories.map((cat) => {
              const isDeletingCat = deletingCatId === cat.id;
              return (
                <div
                  key={cat.id}
                  className={`group rounded-lg transition relative ${selectedCategory === cat.id ? 'bg-primary/10' : 'hover:bg-muted'
                    } ${isDeletingCat ? 'opacity-50 pointer-events-none' : ''}`}
                >
                  <button
                    onClick={() => setSelectedCategory(cat.id)}
                    className={`w-full text-left px-3 py-2.5 text-sm flex items-center justify-between ${selectedCategory === cat.id ? 'text-primary font-medium' : ''
                      }`}
                  >
                    <span className="flex items-center gap-2 flex-1 min-w-0">
                      <span
                        className="w-3 h-3 rounded-sm flex-shrink-0"
                        style={{ backgroundColor: cat.color || '#6366f1' }}
                      />
                      <span className="truncate">{cat.name}</span>
                    </span>
                    <span className="flex items-center gap-1">
                      {isDeletingCat ? (
                        <svg className="w-4 h-4 animate-spin text-destructive mr-1" viewBox="0 0 24 24" fill="none">
                          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                        </svg>
                      ) : (
                        <>
                          <span className="text-xs bg-muted px-2 py-0.5 rounded-full">{tabDocuments.filter(d => d.categoryId === cat.id).length}</span>
                          <button
                            onClick={(e) => { e.stopPropagation(); setDeleteCatPopoverId(cat.id); }}
                            className="p-1 rounded opacity-0 group-hover:opacity-100 hover:bg-destructive/10 hover:text-destructive transition"
                            title={t.kb?.deleteCategory || 'Delete category'}
                          >
                            <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                            </svg>
                          </button>
                        </>
                      )}
                    </span>
                  </button>
                  {cat.description && selectedCategory === cat.id && (
                    <p className="px-3 pb-2 text-xs text-muted-foreground">{cat.description}</p>
                  )}

                  {/* Delete Category Popover */}
                  {deleteCatPopoverId === cat.id && (
                    <>
                      <div className="fixed inset-0 z-40" onClick={(e) => { e.stopPropagation(); setDeleteCatPopoverId(null); }} />
                      <div className="absolute left-0 right-0 top-full z-50 mt-1 p-3.5 rounded-xl border border-destructive/30 bg-card shadow-lg animate-in fade-in slide-in-from-top-1 duration-200">
                        <p className="text-sm font-medium text-foreground mb-3 leading-relaxed">{t.kb?.confirmDeleteCategory || 'Delete this category? Documents will become uncategorized.'}</p>
                        <div className="flex gap-2">
                          <button
                            onClick={() => handleDeleteCategory(cat.id)}
                            className="flex-1 px-3 py-2 text-sm font-semibold rounded-lg bg-destructive text-destructive-foreground hover:bg-destructive/90 transition"
                          >
                            {t.common?.delete || 'Delete'}
                          </button>
                          <button
                            onClick={() => setDeleteCatPopoverId(null)}
                            className="flex-1 px-3 py-2 text-sm font-semibold rounded-lg border border-border bg-background hover:bg-muted transition"
                          >
                            {t.common?.cancel || 'Cancel'}
                          </button>
                        </div>
                      </div>
                    </>
                  )}
                </div>
              )
            })}

            {/* Uncategorized */}
            <button
              onClick={() => setSelectedCategory('uncategorized')}
              className={`w-full text-left px-3 py-2.5 rounded-lg text-sm transition flex items-center justify-between ${selectedCategory === 'uncategorized' ? 'bg-primary/10 text-primary font-medium' : 'hover:bg-muted text-muted-foreground'
                }`}
            >
              <span className="flex items-center gap-2">
                <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 8h14M5 8a2 2 0 110-4h14a2 2 0 110 4M5 8v10a2 2 0 002 2h10a2 2 0 002-2V8m-9 4h4" />
                </svg>
                {t.kb?.uncategorized || 'Uncategorized'}
              </span>
              <span className="text-xs bg-muted px-2 py-0.5 rounded-full">{uncategorizedCount}</span>
            </button>
          </div>

          {/* Category Summary - FIXED AT BOTTOM */}
          {selectedCategory && selectedCategory !== 'uncategorized' && (
            <div className="flex-shrink-0 mt-0 p-3 rounded-xl border border-border bg-card/50">
              {(() => {
                const cat = categories.find(c => c.id === selectedCategory);
                if (!cat) return null;
                return (
                  <div className="text-xs space-y-2">
                    {cat.contentSummary && cat.contentSummary.trim() !== '' ? (
                      <div className="max-h-[160px] overflow-y-auto pr-1 text-muted-foreground scrollbar-thin">
                        <p>{cat.contentSummary}</p>
                      </div>
                    ) : (
                      <p className="text-muted-foreground italic">{t.kb?.noSummary || 'No summary available for this category.'}</p>
                    )}
                    {cat.keywords && cat.keywords.length > 0 && (
                      <div className="flex flex-wrap gap-1">
                        {cat.keywords.slice(0, 5).map((kw, i) => (
                          <span key={i} className="bg-muted px-2 py-0.5 rounded-full">{kw}</span>
                        ))}
                      </div>
                    )}
                    <button
                      onClick={async () => {
                        try {
                          setCategories(prev => prev.map(c =>
                            c.id === selectedCategory ? { ...c, contentSummary: `⏳ ${t.kb?.generatingSummary || 'Generating summary...'}` } : c
                          ));
                          const result = await apiClient.refreshCategorySummary(selectedCategory);
                          if (result?.summary) {
                            setCategories(prev => prev.map(c =>
                              c.id === selectedCategory ? { ...c, contentSummary: result.summary } : c
                            ));
                          }
                          await loadData();
                          pushToast({ type: 'success', message: t.kb?.refreshSummarySuccess || 'Summary refreshed' });
                        } catch (error) {
                          console.error('Refresh summary failed:', error);
                          pushToast({ type: 'error', message: `${t.kb?.refreshSummaryFailed || 'Refresh summary failed'}: ${getErrorMessage(error)}` });
                          setCategories(prev => prev.map(c =>
                            c.id === selectedCategory ? { ...c, contentSummary: `❌ ${t.kb?.summaryFailed || 'Could not generate summary.'}` } : c
                          ));
                        }
                      }}
                      className="w-full mt-2 px-3 py-2.5 rounded-lg text-sm font-semibold text-center bg-primary/10 text-primary hover:bg-primary/20 transition flex items-center justify-center gap-1.5"
                      title={t.kb?.createAiSummary || 'Generate AI summary'}
                    >
                      <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                      </svg>
                      {cat.contentSummary && !cat.contentSummary.startsWith('⏳') ? (t.kb?.refreshSummary || 'Refresh summary') : (t.kb?.createAiSummary || 'Generate AI summary')}
                    </button>
                  </div>
                );
              })()}
            </div>
          )}
        </div>
      </div>

      {/* Main Content */}
      <div data-testid="knowledge-main" className="flex min-h-96 min-w-0 flex-1 flex-col gap-2 md:min-h-0 md:overflow-hidden">
        {loadFailed && (
          <div role="alert" className="flex shrink-0 items-center justify-between gap-3 rounded-md border border-destructive/40 bg-destructive/5 px-3 py-2 text-sm">
            <span>{t.kb.loadFailed}</span>
            <button type="button" onClick={() => void loadData()} disabled={isLoading} className="text-primary disabled:opacity-60">{t.common.retry}</button>
          </div>
        )}
        {/* Header Section */}
        <div className="flex shrink-0 flex-wrap items-center justify-between gap-2">
          <div>
            <h1 className="text-xl font-bold">{t.kb?.title || 'Learning Library'}</h1>
            <p className="text-xs text-muted-foreground">
              {selectedCategory === 'uncategorized'
                ? t.kb?.documentsWithoutCategory || 'Documents without category'
                : selectedCategory
                  ? categories.find(c => c.id === selectedCategory)?.name
                  : t.kb?.subtitle || 'Manage your documents'}
            </p>
          </div>

          <div className="ml-auto flex min-w-[5rem] items-center justify-end gap-2 pr-2">
            {/* Upload Queue Indicator */}
            {(uploadState.isUploading || processingDocsInfo.size > 0) && (
              <div className="relative">
                <button
                  onClick={() => { setShowUploadQueue(!showUploadQueue); setShowDownloadQueue(false); }}
                  className="relative p-2 rounded-xl border border-blue-300 dark:border-blue-700 bg-blue-50 dark:bg-blue-900/30 text-blue-600 dark:text-blue-400 hover:bg-blue-100 dark:hover:bg-blue-900/50 transition"
                  title={t.kb?.uploadQueue || 'Upload queue'}
                >
                  <svg className="w-4 h-4 animate-pulse" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
                  </svg>
                  <span className="absolute -top-1 -right-1 w-4 h-4 bg-blue-500 text-white text-[10px] font-bold rounded-full flex items-center justify-center">
                    {uploadState.isUploading ? uploadState.totalFiles : processingDocsInfo.size}
                  </span>
                </button>

                {/* Upload Queue Dropdown */}
                {showUploadQueue && (
                  <>
                    <div className="fixed inset-0 z-40" onClick={() => setShowUploadQueue(false)} />
                    <div className="absolute right-0 top-full z-50 mt-2 w-80 rounded-xl border border-border bg-card shadow-xl animate-in fade-in slide-in-from-top-2 duration-200">
                      <div className="p-3 border-b border-border flex items-center gap-2">
                        <svg className="w-4 h-4 text-blue-500 animate-spin" viewBox="0 0 24 24" fill="none">
                          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                        </svg>
                        <span className="text-sm font-medium">{t.kb?.uploadQueue || 'Upload & Processing Queue'}</span>
                      </div>
                      <div className="max-h-64 overflow-auto p-2 space-y-2">
                        {/* Current upload */}
                        {uploadState.isUploading && (
                          <div className="p-2.5 rounded-lg bg-primary/5 border border-primary/20 space-y-1.5">
                            <div className="flex items-center justify-between text-sm gap-2">
                              <span className="truncate font-semibold text-foreground">{uploadState.currentFile}</span>
                              <span className="text-primary font-semibold flex-shrink-0">{uploadState.uploadPercent}%</span>
                            </div>
                            <div className="h-1.5 bg-muted rounded-full overflow-hidden">
                              <div className="h-full bg-primary transition-all duration-300" style={{ width: `${uploadState.uploadPercent}%` }} />
                            </div>
                            <div className="text-[11px] text-muted-foreground">
                              {uploadState.currentIndex + 1} / {uploadState.totalFiles} • {uploadState.stage === 'uploading' ? (t.kb?.uploading || 'Uploading') : (t.kb?.categorizing || 'Categorizing')}
                            </div>
                          </div>
                        )}
                        {/* Processing docs */}
                        {Array.from(processingDocsInfo.values()).map((doc) => {
                          const progress = doc.processingProgress || 0;
                          const step = doc.processingStep || (doc.status === 'NEW' ? (t.kb?.waitingInQueue || 'Waiting...') : (t.kb?.processingStatus || 'Processing...'));
                          return (
                            <div key={doc.id} className="p-2.5 rounded-lg bg-muted/50 space-y-1.5">
                              <div className="flex items-center justify-between text-sm gap-2">
                                <span className="truncate font-semibold text-foreground">{doc.title || doc.name || doc.originalName}</span>
                                <span className="text-blue-500 font-semibold flex-shrink-0">{progress}%</span>
                              </div>
                              <div className="h-1.5 bg-muted rounded-full overflow-hidden">
                                <div className={`h-full transition-all duration-500 ${doc.status === 'NEW' ? 'bg-yellow-400' : 'bg-blue-500'}`} style={{ width: `${Math.max(progress, 2)}%` }} />
                              </div>
                              <div className="text-[11px] text-muted-foreground truncate">{step}</div>
                            </div>
                          );
                        })}
                        {!uploadState.isUploading && processingDocsInfo.size === 0 && (
                          <p className="text-xs text-muted-foreground text-center py-3">{t.kb?.noActiveUploads || 'No active uploads'}</p>
                        )}
                      </div>
                    </div>
                  </>
                )}
              </div>
            )}

            {/* Download Queue Indicator */}
            {downloadQueue.size > 0 && (
              <div className="relative">
                <button
                  onClick={() => { setShowDownloadQueue(!showDownloadQueue); setShowUploadQueue(false); }}
                  className="relative p-2 rounded-xl border border-primary/30 bg-primary/10 text-primary hover:bg-primary/15 transition"
                  title={t.kb?.downloadQueue || 'Download queue'}
                >
                  <svg className="w-4 h-4 animate-pulse" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                  </svg>
                  <span className="absolute -top-1 -right-1 w-4 h-4 bg-primary text-primary-foreground text-[10px] font-bold rounded-full flex items-center justify-center">
                    {downloadQueue.size}
                  </span>
                </button>

                {/* Download Queue Dropdown */}
                {showDownloadQueue && (
                  <>
                    <div className="fixed inset-0 z-40" onClick={() => setShowDownloadQueue(false)} />
                    <div className="absolute right-0 top-full z-50 mt-2 w-72 rounded-xl border border-border bg-card shadow-xl animate-in fade-in slide-in-from-top-2 duration-200">
                      <div className="p-3 border-b border-border flex items-center gap-2">
                        <svg className="w-4 h-4 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                        </svg>
                        <span className="text-sm font-medium">{t.kb?.downloadQueue || 'Download Queue'}</span>
                      </div>
                      <div className="max-h-48 overflow-auto p-2 space-y-2">
                        {Array.from(downloadQueue.entries()).map(([id, info]) => (
                          <div key={id} className="p-2 rounded-lg bg-muted/50 space-y-1">
                            <div className="flex items-center justify-between text-sm gap-2">
                              <span className="truncate font-semibold text-foreground">{info.name}</span>
                              <span className={`font-semibold flex-shrink-0 ${info.status === 'done' ? 'text-green-500' : info.status === 'error' ? 'text-destructive' : 'text-blue-500'}`}>
                                {info.status === 'done' ? '✓' : info.status === 'error' ? '✗' : `${info.progress}%`}
                              </span>
                            </div>
                            <div className="h-1 bg-muted rounded-full overflow-hidden">
                              <div className={`h-full transition-all duration-300 ${info.status === 'done' ? 'bg-green-500' : info.status === 'error' ? 'bg-destructive' : 'bg-primary'}`} style={{ width: `${info.progress}%` }} />
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  </>
                )}
              </div>
            )}

            {/* Add learning material */}
            <div className="relative">
              <button
                onClick={() => {
                  setShowSourcePopover(!showSourcePopover);
                  setShowUploadQueue(false);
                  setShowDownloadQueue(false);
                  setShowDownloadHistory(false);
                }}
                disabled={uploadState.isUploading}
                className={`flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-semibold transition ${uploadState.isUploading
                  ? 'cursor-wait bg-primary/50 text-primary-foreground'
                  : 'bg-primary text-primary-foreground hover:bg-primary/90'
                  }`}
                title={t.kb?.addMaterial || t.kb?.upload || 'Add material'}
              >
                {uploadState.isUploading ? (
                  <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                  </svg>
                ) : (
                  <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                  </svg>
                )}
                {uploadState.isUploading
                  ? `${t.kb?.uploading || 'Uploading'}...`
                  : (t.kb?.addMaterial || 'Thêm học liệu')}
              </button>

              {showSourcePopover && (
                <>
                  <div className="fixed inset-0 z-40" onClick={() => setShowSourcePopover(false)} />
                  <div className="absolute right-0 top-full z-50 mt-2 w-[34rem] max-w-[calc(100vw-2rem)] rounded-xl border border-border bg-card shadow-xl animate-in fade-in slide-in-from-top-2 duration-200">
                    <div className="border-b border-border px-3 pb-2 pt-3">
                      <h3 className="text-sm font-semibold">{t.kb?.addMaterial || 'Thêm học liệu'}</h3>
                      <p className="mt-0.5 text-xs text-muted-foreground">
                        {t.kb?.addMaterialDesc || 'Tải file học tập hoặc lưu một trang web để hệ thống xử lý và dùng trong Chat học tập.'}
                      </p>
                    </div>
                    <div className="space-y-2 p-2 pt-1.5">
                      <input
                        ref={sourceFileInputRef}
                        type="file"
                        multiple
                        accept={FILE_INPUT_ACCEPT}
                        className="hidden"
                        onChange={(event) => {
                          if (event.target.files) {
                            setShowSourcePopover(false);
                            handleUpload(event.target.files);
                          }
                          event.target.value = '';
                        }}
                        disabled={uploadState.isUploading}
                      />

                      <div className="grid grid-cols-3 gap-2">
                        {([
                          ['file', t.kb?.uploadFileTab || 'Tệp'],
                          ['url', t.kb?.webLink || 'Link Web / YouTube'],
                          ['text', t.kb?.pastedTextTab || 'Văn bản đã sao chép'],
                        ] as const).map(([mode, label]) => (
                          <button
                            key={mode}
                            type="button"
                            onClick={() => setSourceInputMode(mode)}
                            className={`rounded-lg border px-3 py-2 text-sm font-semibold transition ${
                              sourceInputMode === mode
                                ? 'border-primary bg-primary/10 text-primary'
                                : 'border-border bg-background hover:bg-muted'
                            }`}
                          >
                            {label}
                          </button>
                        ))}
                      </div>

                      {sourceInputMode === 'file' && (
                      <div
                        onDragOver={(event) => {
                          event.preventDefault();
                          setIsMaterialDragOver(true);
                        }}
                        onDragLeave={() => setIsMaterialDragOver(false)}
                        onDrop={handleMaterialDrop}
                        className={`  rounded-xl border border-dashed p-5 text-center transition ${isMaterialDragOver
                          ? 'border-primary bg-primary/10'
                          : 'border-border bg-background/60 hover:border-primary/40 hover:bg-muted/30'
                          }`}
                      >
                        <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-2xl bg-primary/10 text-primary">
                          <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
                          </svg>
                        </div>
                        <p className="text-base font-semibold text-foreground">
                          {t.kb?.dragDropFiles || 'Kéo thả file học liệu vào đây'}
                        </p>
                        <p className="mt-1 text-xs text-muted-foreground">
                          {t.kb?.supportedMaterials || 'PDF, ảnh, Office, văn bản và audio'}{' '}
                          <span
                            className="cursor-help underline decoration-dotted"
                            title={FILE_INPUT_ACCEPT.replace(/\./g, '').replace(/,/g, ', ')}
                          >
                            {t.kb?.otherFormats || 'và các định dạng khác'}
                          </span>
                        </p>
                        <div className="mt-4 flex flex-wrap items-center justify-center gap-2">
                          <button
                            type="button"
                            onClick={() => sourceFileInputRef.current?.click()}
                            disabled={uploadState.isUploading}
                            className="inline-flex items-center gap-2 rounded-lg border border-border bg-card px-3 py-2 text-sm font-semibold transition hover:bg-muted disabled:cursor-wait disabled:opacity-60"
                          >
                            <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
                            </svg>
                            {t.kb?.chooseFiles || 'Chọn file'}
                          </button>
                        </div>
                      </div>
                      )}

                      {sourceInputMode === 'url' && (
                      <div className="rounded-xl border border-border bg-background/60 p-3">
                        <div className="mb-2 flex items-center gap-2">
                          <svg className="h-4 w-4 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.828 10.172a4 4 0 010 5.656l-1.414 1.414a4 4 0 01-5.656-5.656l1.414-1.414m7.656 0l1.414-1.414a4 4 0 00-5.656-5.656l-1.414 1.414" />
                          </svg>
                          <span className="text-sm font-semibold">{t.kb?.webLink || 'Nguồn web'}</span>
                        </div>
                        <div className="grid gap-2 md:grid-cols-[1fr_0.75fr]">
                          <textarea
                            value={sourceUrl}
                            onChange={(event) => setSourceUrl(event.target.value)}
                            placeholder={t.kb?.webUrlPlaceholder || 'Paste an article or website URL...'}
                            rows={sourceUrl.includes('\n') ? 4 : 2}
                            className="min-h-[5rem] w-full resize-none rounded-lg border border-border bg-background px-3 py-2 text-sm outline-none transition focus:border-primary/50"
                          />
                          <input
                            value={sourceTitle}
                            onChange={(event) => setSourceTitle(event.target.value)}
                            placeholder={t.kb?.sourceTitlePlaceholder || 'Tiêu đề nguồn (tùy chọn)'}
                            className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm outline-none transition focus:border-primary/50"
                          />
                        </div>
                        <p className="mt-2 text-xs text-muted-foreground">
                          {t.kb?.webSourceHint || 'Dán liên kết bài viết Web hoặc YouTube.'}
                        </p>
                      </div>

                      )}

                      {sourceInputMode === 'text' && (
                      <div className="rounded-xl border border-border bg-background/60 p-3">
                        <div className="mb-2 flex items-center gap-2">
                          <svg className="h-4 w-4 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                          </svg>
                          <span className="text-sm font-semibold">{t.kb?.pastedTextTab || 'Văn bản đã sao chép'}</span>
                        </div>
                        <input
                          value={sourceTitle}
                          onChange={(event) => setSourceTitle(event.target.value)}
                          placeholder={t.kb?.sourceTitlePlaceholder || 'Tiêu đề nguồn (tùy chọn)'}
                          className="mb-2 w-full rounded-lg border border-border bg-background px-3 py-2 text-sm outline-none transition focus:border-primary/50"
                        />
                        <textarea
                          value={pastedSourceText}
                          onChange={(event) => setPastedSourceText(event.target.value)}
                          placeholder={t.kb?.pastedTextPlaceholder || 'Dán nội dung bài viết, ghi chú hoặc tài liệu ngắn vào đây...'}
                          rows={7}
                          className="w-full resize-none rounded-lg border border-border bg-background px-3 py-2 text-sm outline-none transition focus:border-primary/50"
                        />
                        <p className="mt-2 text-xs text-muted-foreground">
                          {t.kb?.pastedTextHint || 'Nội dung sẽ được lưu thành tài liệu Markdown và lập chỉ mục như học liệu khác.'}
                        </p>
                      </div>
                      )}

                      {sourceInputMode !== 'file' && (
                      <div className="flex justify-end gap-2">
                        <button
                          onClick={sourceInputMode === 'text' ? handleImportPastedText : handleImportSource}
                          disabled={
                            isImportingSource ||
                            (sourceInputMode === 'url' && !sourceUrl.trim()) ||
                            (sourceInputMode === 'text' && !pastedSourceText.trim())
                          }
                          className={`inline-flex items-center gap-2 rounded-lg bg-primary px-3 py-2 text-sm font-semibold text-primary-foreground transition ${
                            isImportingSource
                              ? 'cursor-wait opacity-70'
                              : 'hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-50 disabled:pointer-events-none'
                          }`}
                        >
                          {isImportingSource && (
                            <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none">
                              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                            </svg>
                          )}
                          {t.kb?.addToLibrary || 'Thêm vào kho'}
                        </button>
                      </div>
                      )}
                    </div>
                  </div>
                </>
              )}
            </div>

            {/* Download History Button (always visible) */}
            <div className="hidden">
              <button
                onClick={() => { setShowDownloadHistory(!showDownloadHistory); setShowUploadQueue(false); setShowDownloadQueue(false); }}
                className="flex items-center gap-1.5 px-3 py-2 rounded-xl border border-green-300 dark:border-green-700 bg-green-50 dark:bg-green-900/20 text-green-700 dark:text-green-400 hover:bg-green-100 dark:hover:bg-green-900/40 transition text-sm font-medium"
                title={t.kb?.downloadHistory || 'Download history'}
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3M3 17V7a2 2 0 012-2h6l2 2h6a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2z" />
                </svg>
                {t.kb?.downloadHistory || 'Downloads'}
                {downloadHistory.length > 0 && (
                  <span className="w-5 h-5 bg-green-500 text-white text-[10px] font-bold rounded-full flex items-center justify-center">
                    {downloadHistory.length}
                  </span>
                )}
              </button>

              {/* Download History Popover */}
              {showDownloadHistory && (
                <>
                  <div className="fixed inset-0 z-40" onClick={() => setShowDownloadHistory(false)} />
                  <div className="absolute right-0 top-full z-50 mt-2 w-80 rounded-xl border border-border bg-card shadow-xl animate-in fade-in slide-in-from-top-2 duration-200">
                    <div className="p-3 border-b border-border flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <svg className="w-4 h-4 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3M3 17V7a2 2 0 012-2h6l2 2h6a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2z" />
                        </svg>
                        <span className="text-sm font-medium">{t.kb?.downloadHistory || 'Download History'}</span>
                      </div>
                      {downloadHistory.length > 0 && (
                        <button
                          onClick={() => setDownloadHistory([])}
                          className="text-[12px] text-muted-foreground hover:text-destructive transition"
                        >
                          {t.common?.clearAll || 'Clear all'}
                        </button>
                      )}
                    </div>
                    <div className="max-h-64 overflow-auto p-2 space-y-1">
                      {downloadHistory.length === 0 ? (
                        <p className="text-[12px] text-muted-foreground text-center py-4">{t.kb?.noDownloads || 'No download history yet'}</p>
                      ) : (
                        downloadHistory.map((item, idx) => (
                          <div key={`${item.id}-${idx}`} className="flex items-center gap-2 p-2 rounded-lg hover:bg-muted/50 transition">
                            <svg className="w-3.5 h-3.5 text-green-500 flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                            </svg>
                            <div className="flex-1 min-w-0">
                              <p className="text-[12px] font-medium truncate">{item.name}</p>
                              <p className="text-[10px] text-muted-foreground">
                                {item.time.toLocaleTimeString()} — {item.time.toLocaleDateString()}
                              </p>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </>
              )}
            </div>
          </div>
        </div>

        {/* Documents Panel: filters + list share one frame */}
        <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-xl border border-border bg-card/50">
          {/* Search Bar + Sort + Archive Toggle + Downloads */}
          <div className="flex shrink-0 flex-wrap items-center gap-2 border-b border-border bg-card p-2">
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder={t.kb?.searchPlaceholder || 'Search study materials...'}
              className="min-w-0 basis-full rounded-lg border border-border bg-background px-4 py-2 text-sm focus:border-primary focus:outline-none md:flex-1 md:basis-0"
            />

            {/* Sort Dropdown */}
            <div className="relative">
              <button
                onClick={() => setShowSortMenu(!showSortMenu)}
                className="flex items-center gap-1.5 px-3 py-2 rounded-lg border border-border bg-background hover:bg-muted text-sm transition"
                title={t.kb?.sortDocuments || 'Sort documents'}
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 4h13M3 8h9m-9 4h6m4 0l4-4m0 0l4 4m-4-4v12" />
                </svg>
                <span className="hidden sm:inline">{sortBy === 'date' ? (t.kb?.sortDate || 'Date') : sortBy === 'name' ? (t.kb?.sortName || 'Name') : sortBy === 'size' ? (t.kb?.sortSize || 'Size') : (t.kb?.sortStatus || 'Status')}</span>
                <svg className={`w-3 h-3 transition-transform ${sortOrder === 'asc' ? 'rotate-180' : ''}`} fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                </svg>
              </button>

              {showSortMenu && (
                <>
                  <div className="fixed inset-0 z-40" onClick={() => setShowSortMenu(false)} />
                  <div className="absolute right-0 top-full z-50 mt-1 w-44 rounded-xl border border-border bg-card shadow-lg py-1 animate-in fade-in slide-in-from-top-1 duration-150">
                    {(['date', 'name', 'size', 'status'] as const).map((key) => (
                      <button
                        key={key}
                        onClick={() => {
                          if (sortBy === key) {
                            setSortOrder(prev => prev === 'asc' ? 'desc' : 'asc');
                          } else {
                            setSortBy(key);
                            setSortOrder(key === 'name' ? 'asc' : 'desc');
                          }
                          setShowSortMenu(false);
                        }}
                        className={`w-full text-left px-3 py-2.5 text-sm hover:bg-muted transition flex items-center justify-between ${sortBy === key ? 'bg-primary/10 text-primary font-medium' : ''}`}
                      >
                        <span>{key === 'date' ? `📅 ${t.kb?.sortDate || 'Date created'}` : key === 'name' ? `🔤 ${t.kb?.sortName || 'Name'}` : key === 'size' ? `📦 ${t.kb?.sortSize || 'File size'}` : `🏷️ ${t.kb?.sortStatus || 'Status'}`}</span>
                        {sortBy === key && (
                          <span className="text-xs">{sortOrder === 'asc' ? '↑' : '↓'}</span>
                        )}
                      </button>
                    ))}
                  </div>
                </>
              )}
            </div>

            <div className="flex overflow-hidden rounded-lg border border-border bg-background">
              <button
                onClick={() => setViewMode('active')}
                className={`px-3 py-2 text-sm font-medium transition ${viewMode === 'active'
                  ? 'bg-primary/10 text-primary'
                  : 'hover:bg-muted text-muted-foreground'
                  }`}
              >
                {t.kb?.activeDocuments || 'Active'}
              </button>
              <button
                onClick={() => setViewMode('archived')}
                className={`px-3 py-2 text-sm font-medium transition flex items-center gap-1 ${viewMode === 'archived'
                  ? 'bg-amber-500/10 text-amber-600 dark:text-amber-400'
                  : 'hover:bg-muted text-muted-foreground'
                  }`}
              >
                📦 {t.kb?.archivedDocuments || 'Archive'}
              </button>
            </div>

            <div className="relative">
              <button
                onClick={() => { setShowDownloadHistory(!showDownloadHistory); setShowUploadQueue(false); setShowDownloadQueue(false); }}
                className="flex items-center gap-1.5 px-3 py-2 rounded-lg border border-primary/30 bg-primary/10 text-primary hover:bg-primary/15 transition text-sm font-semibold whitespace-nowrap"
                title={t.kb?.downloadAction || t.kb?.downloadHistory || 'Downloads'}
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3M3 17V7a2 2 0 012-2h6l2 2h6a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2z" />
                </svg>
                {t.kb?.downloadAction || t.kb?.downloadHistory || 'Downloads'}
                {downloadHistory.length > 0 && (
                  <span className="w-5 h-5 bg-primary text-primary-foreground text-[10px] font-bold rounded-full flex items-center justify-center">
                    {downloadHistory.length}
                  </span>
                )}
              </button>

              {showDownloadHistory && (
                <>
                  <div className="fixed inset-0 z-40" onClick={() => setShowDownloadHistory(false)} />
                  <div className="absolute right-0 top-full z-50 mt-2 w-80 rounded-xl border border-border bg-card shadow-xl animate-in fade-in slide-in-from-top-2 duration-200">
                    <div className="p-3 border-b border-border flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <svg className="w-4 h-4 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 10v6m0 0l-3-3m3 3l3-3M3 17V7a2 2 0 012-2h6l2 2h6a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2z" />
                        </svg>
                        <span className="text-sm font-medium">{t.kb?.downloadAction || t.kb?.downloadHistory || 'Downloads'}</span>
                      </div>
                      {downloadHistory.length > 0 && (
                        <button
                          onClick={() => setDownloadHistory([])}
                          className="text-sm text-muted-foreground hover:text-destructive transition"
                        >
                          {t.common?.clearAll || 'Clear all'}
                        </button>
                      )}
                    </div>
                    <div className="max-h-64 overflow-auto p-2 space-y-1">
                      {downloadHistory.length === 0 ? (
                        <p className="py-4 text-center text-sm text-muted-foreground">{t.kb?.noDownloads || 'No downloads yet'}</p>
                      ) : (
                        downloadHistory.map((item, idx) => (
                          <div key={`${item.id}-${idx}`} className="flex items-center gap-2 p-2 rounded-lg hover:bg-muted/50 transition">
                            <svg className="w-3.5 h-3.5 text-primary flex-shrink-0" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                            </svg>
                            <div className="flex-1 min-w-0">
                              <p className="truncate text-sm font-medium">{item.name}</p>
                              <p className="text-xs text-muted-foreground">
                                {item.time.toLocaleTimeString()} - {item.time.toLocaleDateString()}
                              </p>
                            </div>
                          </div>
                        ))
                      )}
                    </div>
                  </div>
                </>
              )}
            </div>
          </div>

          {/* Batch Selection Toolbar */}
          {selectedDocIds.size > 0 && (
            <div className="mx-3 mt-2.5 flex flex-shrink-0 items-center gap-3 rounded-xl border border-primary/30 bg-primary/5 px-4 py-2 animate-in fade-in slide-in-from-top-1 duration-200">
              <button
                onClick={toggleSelectAll}
                className="flex items-center gap-2 text-sm font-medium text-primary hover:underline"
              >
                <input
                  type="checkbox"
                  checked={selectedDocIds.size === filteredDocuments.length}
                  readOnly
                  className="rounded border-primary accent-primary"
                />
                {selectedDocIds.size === filteredDocuments.length ? (t.kb?.deselectAll || 'Deselect all') : (t.kb?.selectAll || 'Select all')}
              </button>
              <span className="text-[12px] text-muted-foreground">
                {selectedDocIds.size} {t.kb?.selected || 'selected'}
              </span>
              <div className="flex-1" />
              <button
                onClick={() => setShowBatchDeleteConfirm(true)}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium bg-destructive text-destructive-foreground hover:bg-destructive/90 transition"
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                </svg>
                {t.kb?.deleteSelected || 'Delete'} {selectedDocIds.size}
              </button>
              <button
                onClick={() => setSelectedDocIds(new Set())}
                className="p-1.5 rounded-lg hover:bg-muted transition text-muted-foreground"
                title={t.kb?.cancelSelection || 'Cancel selection'}
              >
                <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
          )}

          {/* Batch Delete Confirmation Modal */}
          {showBatchDeleteConfirm && (
            <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
              <div className="bg-card border border-destructive/30 rounded-2xl p-6 w-96 shadow-xl animate-in fade-in zoom-in-95 duration-200">
                <div className="w-10 h-10 rounded-full bg-destructive/10 text-destructive flex items-center justify-center mx-auto mb-3">
                  <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                  </svg>
                </div>
                <h3 className="text-lg font-semibold text-center mb-2">{t.kb?.batchDeleteTitle || 'Delete documents?'} ({selectedDocIds.size})</h3>
                <p className="text-sm text-muted-foreground text-center mb-4">
                  {t.kb?.batchDeleteMessage || 'This action is permanent and cannot be undone. All data including OCR text and embeddings will be removed.'}
                </p>
                <div className="flex gap-2">
                  <button
                    onClick={() => setShowBatchDeleteConfirm(false)}
                    className="flex-1 px-4 py-2 rounded-lg text-sm font-medium border border-border bg-background hover:bg-muted transition"
                  >
                    {t.common?.cancel || 'Cancel'}
                  </button>
                  <button
                    onClick={handleBatchDelete}
                    className="flex-1 px-4 py-2 rounded-lg text-sm font-medium bg-destructive text-destructive-foreground hover:bg-destructive/90 transition"
                  >
                    {t.kb?.batchDeleteConfirm || 'Delete all'}
                  </button>
                </div>
              </div>
            </div>
          )}

          {/* Bordered Content Area */}
          <div id="kb-content-area" className="flex-1 overflow-auto p-3 space-y-3">


            {isLoading ? (
              <div className="flex items-center justify-center py-12">
                <svg className="h-8 w-8 animate-spin text-primary" viewBox="0 0 24 24" fill="none">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                </svg>
              </div>
            ) : loadFailed && filteredDocuments.length === 0 ? null : filteredDocuments.length === 0 ? (
              <div className="rounded-2xl border border-dashed border-border bg-card/50 p-12 text-center">
                <svg className="mx-auto h-12 w-12 text-muted-foreground opacity-50" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
                <p className="mt-4 text-muted-foreground">{viewMode === 'archived'
                  ? (t.kb?.noDocuments || 'No archived documents.')
                  : (t.kb?.noDocuments || 'No documents yet. Upload some to get started.')}</p>
              </div>
            ) : (
              <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {filteredDocuments.map(doc => {
                  const statusInfo = getStatusInfo(doc.status);
                  const processing = isProcessing(doc.status) || processingDocsInfo.has(doc.id);
                  const isDeletingDoc = deletingDocIds.has(doc.id);
                  const strictNeo4jWarning = getStrictNeo4jWarning(doc);
                  const graphEnrichmentPending = retryingEnrichmentIds.has(doc.id) || isPendingGraphEnrichment(doc);
                  const graphEnrichmentProgress = Math.max(
                    0,
                    Math.min(100, Number(doc.processingProgress ?? 0)),
                  );
                  const indexCapabilities = Object.entries(doc.indexCapabilities || {})
                    .filter(([, capability]) => capability.status !== 'not_applicable')
                    .sort(([left], [right]) => left.localeCompare(right));

                  // Helper for smart filename truncation
                  const docNameStr = doc.name || doc.originalName || 'document';
                  const lastDot = docNameStr.lastIndexOf('.');
                  const extCandidate = lastDot > 0 ? docNameStr.slice(lastDot) : '';
                  const hasRealExt = lastDot > 0 && extCandidate.length <= 6 && !extCandidate.includes(' ');
                  const nameBase = hasRealExt ? docNameStr.substring(0, lastDot) : docNameStr;
                  const nameExt = hasRealExt ? extCandidate : '';

                  const isSelected = selectedDocIds.has(doc.id);

                  return (
                    <div
                      key={doc.id}
                      className={`relative rounded-2xl border bg-card p-4 transition hover:shadow-md group cursor-pointer ${isSelected ? 'border-primary ring-2 ring-primary/20' : ''} ${isDeletingDoc ? 'border-destructive/30 bg-destructive/5 pointer-events-none' :
                        processing ? 'border-blue-200 dark:border-blue-800 bg-blue-50/30 dark:bg-blue-900/10' :
                          doc.status === 'ARCHIVED' ? 'border-amber-200 dark:border-amber-800 bg-amber-50/20 dark:bg-amber-900/10' :
                            'border-border'
                        }`}
                      onClick={(e) => {
                        // Only toggle selection if clicking on the card body (not on buttons/dropdowns)
                        const target = e.target as HTMLElement;
                        if (target.closest('button') || target.closest('select') || target.closest('input') || target.closest('[role="menu"]')) return;
                        toggleDocSelection(doc.id);
                      }}
                    >
                      {/* Selection checkbox - only visible when in selection mode */}
                      {selectedDocIds.size > 0 && (
                        <div className="absolute top-4 left-3.5 z-10 flex items-center justify-center">
                          <input
                            type="checkbox"
                            checked={isSelected}
                            onChange={() => toggleDocSelection(doc.id)}
                            className="w-4 h-4 rounded border-border accent-primary cursor-pointer"
                          />
                        </div>
                      )}
                      <div className={`flex items-start justify-between gap-2 transition-all ${selectedDocIds.size > 0 ? 'pl-6' : ''}`}>
                        <div className="flex-1 min-w-0">
                          <h3 className="truncate font-medium text-[15px] min-w-0 w-full" title={docNameStr}>
                            <span>{nameBase}</span>
                            {nameExt && <span className="text-muted-foreground">{nameExt}</span>}
                          </h3>
                          <p className="mt-1 text-xs text-muted-foreground truncate">
                            {formatSize(doc.size)} • {doc.mimeType?.split('/')[1] || t.kb?.fileLabel || 'file'}
                          </p>
                        </div>
                        <span className={`ml-2 inline-flex flex-shrink-0 items-center gap-1 rounded-full px-2 py-0.5 text-xs font-semibold leading-5 ${isDeletingDoc
                          ? 'bg-destructive/10 text-destructive'
                          : graphEnrichmentPending
                            ? 'bg-primary/10 text-primary'
                            : statusInfo.color}`}>
                          {isDeletingDoc ? (
                            <>
                              <svg className="h-3 w-3 animate-spin" viewBox="0 0 24 24" fill="none">
                                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                              </svg>
                              <span>{t.kb?.deleting || 'Deleting...'}</span>
                            </>
                          ) : processing || graphEnrichmentPending ? (
                            <svg className="h-3 w-3 animate-spin" viewBox="0 0 24 24" fill="none">
                              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                            </svg>
                          ) : (
                            <span className="text-[11px] leading-none">{statusInfo.icon}</span>
                          )}
                          {!isDeletingDoc && (graphEnrichmentPending
                            ? (t.kb?.enrichmentStatus || 'Enriching')
                            : statusInfo.label)}
                          {!isDeletingDoc && strictNeo4jWarning && !processing && !graphEnrichmentPending && (
                            <button
                              type="button"
                              onClick={(event) => {
                                event.stopPropagation();
                                if (!graphEnrichmentPending) void handleRetryEnrichment(doc.id);
                              }}
                              disabled={graphEnrichmentPending}
                              className="ml-0.5 inline-flex h-5 w-5 items-center justify-center rounded-full bg-amber-500/15 text-[10px] font-bold leading-none text-amber-600 ring-1 ring-amber-500/30 transition hover:bg-amber-500/25 hover:ring-amber-500/60 disabled:cursor-wait disabled:opacity-70 dark:text-amber-300"
                              title={graphEnrichmentPending
                                ? (t.kb?.enrichmentRetrying || 'Retrying graph enrichment...')
                                : `${strictNeo4jWarning} ${t.kb?.enrichmentRetryAction || 'Click to retry.'}`}
                              aria-label={t.kb?.strictNeo4jReadyBasic || 'Graph enrichment failed'}
                            >
                              {graphEnrichmentPending ? (
                                <svg className="h-3 w-3 animate-spin" viewBox="0 0 24 24" fill="none">
                                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
                                </svg>
                              ) : '!'}
                            </button>
                          )}
                        </span>
                      </div>

                      {graphEnrichmentPending && (
                        <div
                          className="mt-3 rounded-lg border border-primary/20 bg-primary/5 px-3 py-2"
                          role="progressbar"
                          aria-label={t.kb?.enrichmentProgress || 'Graph enrichment progress'}
                          aria-valuemin={0}
                          aria-valuemax={100}
                          aria-valuenow={graphEnrichmentProgress}
                        >
                          <div className="mb-1.5 flex items-center justify-between gap-3 text-xs">
                            <span className="truncate font-medium text-foreground">
                              {getGraphEnrichmentStage(doc)}
                            </span>
                            <span className="shrink-0 tabular-nums text-muted-foreground">
                              {graphEnrichmentProgress}%
                            </span>
                          </div>
                          <div className="h-1.5 overflow-hidden rounded-full bg-muted">
                            <div
                              className="h-full rounded-full bg-primary transition-[width] duration-500 ease-out motion-safe:animate-pulse"
                              style={{ width: `${Math.max(graphEnrichmentProgress, 4)}%` }}
                            />
                          </div>
                        </div>
                      )}

                      <div className="mt-3 flex items-center justify-between text-xs text-muted-foreground">
                        <span>{doc.chunkCount || 0} {t.kb?.chunks || 'chunks'}</span>
                        <span>{new Date(doc.createdAt).toLocaleDateString()}</span>
                      </div>

                      {indexCapabilities.length > 0 && (
                        <div className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-[11px] text-muted-foreground">
                          {indexCapabilities.map(([name, capability]) => {
                            const healthy = capability.status === 'ready';
                            const pending = capability.status === 'pending';
                            return (
                              <span
                                key={name}
                                className="inline-flex items-center gap-1"
                                title={`${name}: ${capability.status}${capability.itemCount ? ` (${capability.itemCount})` : ''}`}
                              >
                                <span
                                  className={`h-1.5 w-1.5 rounded-full ${healthy
                                    ? 'bg-emerald-500'
                                    : pending
                                      ? 'bg-amber-500'
                                      : 'bg-destructive'}`}
                                  aria-hidden="true"
                                />
                                {name}
                              </span>
                            );
                          })}
                        </div>
                      )}

                      <div className="mt-3 flex items-center gap-1.5">
                        {/* Custom Category Combobox */}
                        <div className="relative flex-1 min-w-0">
                          <button
                            onClick={() => setOpenCategoryDropdown(openCategoryDropdown === doc.id ? null : doc.id)}
                            disabled={doc.status === 'DELETED' || doc.status === 'ARCHIVED'}
                            className="w-full rounded-xl border border-border bg-background px-3 py-1.5 text-sm text-left flex items-center justify-between gap-1 hover:border-primary/50 transition disabled:opacity-50"
                          >
                            <span className="truncate">
                              {doc.categoryId
                                ? categories.find(c => c.id === doc.categoryId)?.name || (t.kb?.noCategory || 'No Category')
                                : (t.kb?.noCategory || 'No Category')}
                            </span>
                            <svg className="w-3 h-3 flex-shrink-0 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                            </svg>
                          </button>

                          {openCategoryDropdown === doc.id && (
                            <>
                              <div className="fixed inset-0 z-40" onClick={(e) => { e.stopPropagation(); setOpenCategoryDropdown(null); }} />
                              <div className="absolute left-0 right-0 top-full z-50 mt-1 rounded-xl border border-border bg-card shadow-lg py-1 max-h-44 overflow-auto animate-in fade-in slide-in-from-top-1 duration-150">
                                <button
                                  onClick={() => handleMoveToCategory(doc.id, null)}
                                  className={`w-full text-left px-3 py-2.5 text-sm hover:bg-muted transition ${!doc.categoryId ? 'bg-primary/10 text-primary font-medium' : ''}`}
                                >
                                  {t.kb?.noCategory || 'No Category'}
                                </button>
                                {categories.map((cat) => (
                                  <button
                                    key={cat.id}
                                    onClick={() => handleMoveToCategory(doc.id, cat.id)}
                                    className={`w-full text-left px-3 py-2.5 text-sm hover:bg-muted transition flex items-center gap-2 ${doc.categoryId === cat.id ? 'bg-primary/10 text-primary font-medium' : ''}`}
                                  >
                                    <span className="w-2.5 h-2.5 rounded-sm flex-shrink-0" style={{ backgroundColor: cat.color || '#6366f1' }} />
                                    <span className="truncate">{cat.name}</span>
                                  </button>
                                ))}
                              </div>
                            </>
                          )}
                        </div>

                        {/* Kebab Action Menu */}
                        <div className="relative flex-shrink-0">
                          <button
                            onClick={() => setCardMenuOpenId(cardMenuOpenId === doc.id ? null : doc.id)}
                            className="rounded-xl border border-border px-2 py-1.5 text-xs transition hover:bg-muted"
                            title={t.kb?.actions || 'Actions'}
                          >
                            <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 12h.01M12 12h.01M19 12h.01M6 12a1 1 0 11-2 0 1 1 0 012 0zm7 0a1 1 0 11-2 0 1 1 0 012 0zm7 0a1 1 0 11-2 0 1 1 0 012 0z" />
                            </svg>
                          </button>

                          {cardMenuOpenId === doc.id && (
                            <>
                              <div className="fixed inset-0 z-40" onClick={(e) => { e.stopPropagation(); setCardMenuOpenId(null); }} />
                              <div className="absolute right-0 top-full z-50 mt-1 w-56 rounded-xl border border-border bg-card shadow-lg py-1 animate-in fade-in slide-in-from-top-1 duration-150">
                                {/* View (opens tab-based viewer with Original + OCR tabs) */}
                                <button
                                  onClick={() => { setCardMenuOpenId(null); handleViewDocument(doc.id); }}
                                  disabled={doc.status === 'DELETED' || processing}
                                  className="w-full text-left px-3 py-2.5 text-sm hover:bg-muted transition flex items-center gap-2 disabled:opacity-50"
                                >
                                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                                  </svg>
                                  {t.kb?.viewDocument || 'View document'}
                                </button>
                                {/* Download */}
                                <button
                                  onClick={() => { setCardMenuOpenId(null); handleDownloadDoc(doc.id, doc.name || doc.originalName || 'document'); }}
                                  disabled={doc.status === 'DELETED' || processing}
                                  className="w-full text-left px-3 py-2.5 text-sm hover:bg-muted transition flex items-center gap-2 disabled:opacity-50"
                                >
                                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4" />
                                  </svg>
                                  {t.kb?.downloadFile || 'Download file'}
                                </button>
                                {/* Archive / Restore */}
                                {viewMode === 'archived' ? (
                                  <button
                                    onClick={() => { setCardMenuOpenId(null); handleRestore(doc.id); }}
                                    className="w-full text-left px-3 py-2.5 text-sm hover:bg-muted transition flex items-center gap-2 text-green-700 dark:text-green-400"
                                  >
                                    <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                                    </svg>
                                    {t.kb?.restore || 'Restore'}
                                  </button>
                                ) : (
                                  <button
                                    onClick={() => { setCardMenuOpenId(null); handleArchive(doc.id); }}
                                    disabled={doc.status === 'DELETED' || processing}
                                    className="w-full text-left px-3 py-2.5 text-sm hover:bg-muted transition flex items-center gap-2 text-amber-700 dark:text-amber-400 disabled:opacity-50"
                                  >
                                    <span className="text-sm">📦</span>
                                    {t.kb?.archive || 'Archive'}
                                  </button>
                                )}
                                {/* Divider */}
                                <div className="my-1 border-t border-border" />
                                {/* Delete */}
                                <button
                                  onClick={() => { setCardMenuOpenId(null); setDeletePopoverId(doc.id); }}
                                  disabled={doc.status === 'DELETED'}
                                  className="w-full text-left px-3 py-2.5 text-sm hover:bg-destructive/10 transition flex items-center gap-2 text-destructive disabled:opacity-50"
                                >
                                  <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                                  </svg>
                                  {t.kb?.delete || 'Delete'}
                                </button>
                              </div>
                            </>
                          )}
                        </div>

                        {/* Full-card Delete Popover overlay */}
                        {deletePopoverId === doc.id && (
                          <>
                            <div className="fixed inset-0 z-[60]" onClick={(e) => { e.stopPropagation(); setDeletePopoverId(null); }} />
                            <div className="absolute inset-0 z-[61] flex flex-col items-center justify-center p-4 rounded-2xl bg-background/95 backdrop-blur-sm border-2 border-destructive shadow-lg animate-in fade-in zoom-in-95 duration-200">
                              <div className="relative z-50 text-center space-y-3.5 w-full max-w-[260px]">
                                <p className="text-sm font-medium text-foreground leading-snug">{t.kb?.confirmDeletePermanent || 'Delete permanently? Data removed from DB.'}</p>
                                <div className="flex gap-2">
                                  <button
                                    onClick={(e) => { e.stopPropagation(); handleDelete(doc.id); }}
                                    className="flex-1 px-3 py-2 text-sm font-semibold rounded-lg bg-destructive text-destructive-foreground hover:bg-destructive/90 transition"
                                  >
                                    {t.kb?.deleteConfirm || 'Confirm delete'}
                                  </button>
                                  <button
                                    onClick={(e) => { e.stopPropagation(); setDeletePopoverId(null); }}
                                    className="flex-1 px-3 py-2 text-sm font-semibold rounded-lg border border-border bg-background hover:bg-muted transition"
                                  >
                                    {t.common?.cancel || 'Cancel'}
                                  </button>
                                </div>
                              </div>
                            </div>
                          </>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Create Category Modal - with border for dark theme */}
      {showCategoryModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-card border border-border rounded-2xl p-6 w-96 shadow-xl">
            <h3 className="text-lg font-semibold mb-4">{t.kb?.createCategory || 'Create Category'}</h3>
            <div className="space-y-4">
              <div>
                <label className="text-sm text-muted-foreground">{t.kb?.categoryName || 'Name'}</label>
                <input
                  type="text"
                  value={newCategoryName}
                  onChange={(e) => setNewCategoryName(e.target.value)}
                  placeholder={t.kb?.categoryNamePlaceholder || 'e.g., Contracts, Reports...'}
                  className="w-full mt-1 rounded-xl border border-border bg-background px-4 py-2 text-sm focus:border-primary focus:outline-none"
                  autoFocus
                />
              </div>
              <div>
                <label className="text-sm text-muted-foreground">{t.kb?.categoryDescription || 'Description (optional)'}</label>
                <textarea
                  value={newCategoryDescription}
                  onChange={(e) => setNewCategoryDescription(e.target.value)}
                  placeholder={t.kb?.categoryDescriptionPlaceholder || 'Brief description of this category...'}
                  rows={2}
                  className="w-full mt-1 rounded-xl border border-border bg-background px-4 py-2 text-sm focus:border-primary focus:outline-none resize-none"
                />
              </div>
            </div>
            <div className="flex gap-2 justify-end mt-6">
              <button
                onClick={() => { setShowCategoryModal(false); setNewCategoryName(''); setNewCategoryDescription(''); }}
                className="px-4 py-2 rounded-lg text-sm hover:bg-muted transition"
              >
                {t.kb?.cancel || 'Cancel'}
              </button>
              <button
                onClick={handleCreateCategory}
                disabled={!newCategoryName.trim()}
                className="px-4 py-2 rounded-lg text-sm bg-primary text-primary-foreground hover:bg-primary/90 transition disabled:opacity-50"
              >
                {t.kb?.create || 'Create'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Tab-based Document Viewer (Original + OCR Text) */}
      {viewDocId && (
        <DocumentViewer
          documentId={viewDocId}
          contentRevision={(() => {
            const doc = documents.find(item => item.id === viewDocId);
            return doc ? `${doc.version}:${doc.status}:${doc.updatedAt}` : viewDocId;
          })()}
          documentName={viewDocName}
          mimeType={viewDocMimeType}
          downloadUrl={apiClient.getDocumentDownloadUrl(viewDocId)}
          attachmentUrl={apiClient.getDocumentAttachmentUrl(viewDocId)}
          fetchOriginalBlob={(signal) => apiClient.downloadDocumentBlob(viewDocId, signal)}
          fetchOcrText={() => apiClient.getDocumentContent(viewDocId)}
          onClose={closeDocViewer}
          t={t}
        />
      )}
    </div>
  );
}
