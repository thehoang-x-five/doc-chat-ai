import { useState, useEffect, useLayoutEffect, useRef, useMemo, useCallback, type ReactNode } from 'react';
import { useIsMobile } from '@/hooks/use-mobile';
import { Sheet, SheetContent, SheetTitle } from '@/components/ui/sheet';
import { useLocation, useNavigate, useOutletContext } from 'react-router-dom';
import { useI18n } from '@/lib/i18n';
import { useAuthStore } from '@/lib/authStore';
import { apiClient, type AIModel, type Citation, type Workspace, type Conversation, type Category, type Document, type ChatStreamOptions, type ChatRuntimeMetadata, type ChatQualityWarning, type StudyToolCall, type WorkspaceImage } from '@/lib/api';
import { getDisplayModels, getModelDisplayName, getSelectedModel, getSelectedModelName } from '@/lib/modelDisplay';
import { useMessages } from '@/lib/hooks/useMessages';
import { useConversations } from '@/lib/hooks/useConversations';
import { invalidateToolSideEffects, queryClient, QUERY_KEYS } from '@/lib/queryClient';
import { MemorySidebar } from '@/components/memori/MemorySidebar';
import { ProgressiveSearchUI } from '@/components/search/ProgressiveSearchUI';
import { FeedbackButtons } from '@/components/chat/FeedbackButtons';
import { SpeakerButton } from '@/components/chat/SpeakerButton';
import { VoiceMicButton } from '@/components/chat/VoiceMicButton';
import { CitationModal } from '@/components/chat/CitationModal';
import { CollapsibleCitations } from '@/components/chat/CollapsibleCitations';
import { MessageContent } from '@/components/chat/MessageContent';
import { StudyRunStatusCard } from '@/components/study/StudyRunStatusCard';
import { ToolEvidencePopover } from '@/components/chat/ToolEvidencePopover';
import { AgentTracePanel } from '@/components/chat/AgentTracePanel';
import { LearningDecisionCard } from '@/components/chat/LearningDecisionCard';
import { formatCitationPages, normalizeCitations, parseCitations, type Citation as NormalizedCitation, type ParsedCitation } from '@/utils/citationParser';
import { globalAbortControllers, useChatStore } from '@/stores/chatStore';
import { useBubbleStore } from '@/stores/bubbleStore';
import { ImageLightbox } from '@/components/common/ImageLightbox';
import { Square, RotateCcw, Pencil, Check, X, Copy, Pin, Archive, FolderArchive, MessageSquare, ChevronDown, Image as ImageIcon, Plus, FileText, Sparkles, MoreHorizontal, Trash, ListChecks, Loader2, PanelLeft } from 'lucide-react';
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from '@/components/ui/alert-dialog';
import type { AppOutletContext } from '@/App';

interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  citations?: Citation[];
  model?: string;
  displayModel?: string;
  latencyMs?: number;
  isGrounded?: boolean;
  evidenceScore?: number;
  mode?: string;
  // Image generation support
  images?: string[];
  isImageResponse?: boolean;
  // Image input (user attached image)
  attachedImage?: string;
  tokenUsage?: { prompt: number; completion: number };
  contextStats?: { memory_tokens: number; chunk_tokens: number; total_tokens: number };
  status?: 'pending' | 'saved' | 'error' | 'cancelled';
  createdAt?: string;
  paragraphCitations?: Record<string, number[]>;
  messageMetadata?: ChatRuntimeMetadata;
  imageGenerationMode?: boolean;
  isLocalStreaming?: boolean;
  toolCalls?: StudyToolCall[];
  quality?: Record<string, unknown>;
  qualityWarnings?: ChatQualityWarning[];
}

interface ImageAttachment {
  data: string; // base64
  mimeType: string;
  preview: string; // data URL for preview
}



const WORKSPACE_CHANGED_EVENT = 'workspace-changed';
const getLastConversationKey = (workspaceId: string) => `lastConversationId:${workspaceId}`;
const getChatUiKey = (workspaceId: string) => `chat-ui:${workspaceId}`;
const DEFAULT_CONVERSATION_TITLES = new Set([
  '',
  'New Chat',
  'New Conversation',
  'Untitled',
  'Cuộc hội thoại mới',
]);

const hasDefaultConversationTitle = (title?: string | null) => (
  DEFAULT_CONVERSATION_TITLES.has((title || '').trim())
);

interface ChatUiSnapshot {
  input: string;
  selectedModel: string;
  isImageGenMode: boolean;
  selectedCategoryIds: string[];
  selectAllDocs: boolean;
  showMemorySidebar: boolean;
}

const loadChatUiSnapshot = (workspaceId?: string | null): Partial<ChatUiSnapshot> => {
  if (!workspaceId) return {};
  try {
    return JSON.parse(sessionStorage.getItem(getChatUiKey(workspaceId)) || '{}');
  } catch {
    return {};
  }
};
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;

function validPageNumber(pageNumber?: number | null): number | undefined {
  return typeof pageNumber === 'number' && pageNumber > 0 ? pageNumber : undefined;
}

function getDisplayCitations(content: string, citations: ReturnType<typeof normalizeCitations>) {
  const parsed = parseCitations(content, citations);
  const parsedCitations = Array.from(parsed.citationMap.values()).sort((a, b) => a.index - b.index);
  const displayCitations = parsedCitations.length > 0
    ? parsedCitations.map((item) => ({
      chunk_id: item.citationData?.chunk_id,
      evidence_id: item.citationData?.evidence_id,
      document_title: item.citationData?.document_title || item.documentTitle,
      page_number: validPageNumber(item.citationData?.page_number) ?? validPageNumber(item.pageNumber),
      relevance_score: item.citationData?.relevance_score,
      quote: item.citationData?.quote,
      modality: item.citationData?.modality,
      locator: item.citationData?.locator,
    }))
    : [];

  return { parsedCitations, displayCitations };
}

function formatLatency(latencyMs?: number): string | null {
  if (latencyMs === undefined || latencyMs === null) return null;
  if (latencyMs >= 1000) return `${(latencyMs / 1000).toFixed(1)}s`;
  return `${latencyMs}ms`;
}

function getTokenTotal(message: ChatMessage): number | null {
  if (message.tokenUsage) {
    return (message.tokenUsage.prompt || 0) + (message.tokenUsage.completion || 0);
  }
  const words = String(message.content || '').trim().split(/\s+/).filter(Boolean).length;
  return words > 0 ? Math.ceil(words * 1.35) : null;
}

function getVisibleModel(message: ChatMessage): string | null {
  if (message.displayModel) return message.displayModel;

  const requestedModel = String(message.messageMetadata?.model_requested || '').trim();
  if (requestedModel) {
    return requestedModel === 'auto' ? 'Auto' : requestedModel;
  }

  const model = String(message.messageMetadata?.model_used || '').trim();
  if (!model) return null;

  return getInternalMetadata(message) ? null : model;
}

function getInternalMetadata(message: ChatMessage): { label: 'processing' | 'source' | 'route'; value: string } | null {
  const model = String(message.messageMetadata?.model_used || message.model || '').trim();
  if (!model) return null;

  const lowerModel = model.toLowerCase();
  if (lowerModel.includes('internal-docs')) {
    return { label: 'source', value: 'Tài liệu nội bộ' };
  }
  if (lowerModel.includes('guardrails')) {
    return { label: 'processing', value: 'Kiểm duyệt an toàn' };
  }
  if (lowerModel.includes('system')) {
    return { label: 'processing', value: 'Hệ thống' };
  }
  if (lowerModel.includes('function-calling')) {
    return { label: 'processing', value: 'Công cụ' };
  }
  if (lowerModel.includes('intent_direct')) {
    return { label: 'route', value: 'Định tuyến tự động' };
  }
  if (lowerModel.includes('auto-image') || lowerModel.includes('image-gen')) {
    return { label: 'route', value: 'Tạo ảnh' };
  }
  if (lowerModel.includes('gradual')) {
    return { label: 'route', value: 'Sinh nội dung dần' };
  }

  return null;
}

function getModeLabel(message: ChatMessage): string | null {
  if (message.imageGenerationMode || message.messageMetadata?.image_generation_mode) return 'Image Gen';
  const mode = message.mode || message.messageMetadata?.mode;
  if (mode === 'hybrid') return 'Hybrid';
  if (message.citations && message.citations.length > 0) return 'RAG';
  return null;
}
function formatChatDate(dateStr?: string | null): string {
  if (!dateStr) return '';
  try {
    const date = new Date(dateStr);
    return date.toLocaleDateString('vi-VN', {
      hour: '2-digit',
      minute: '2-digit',
      day: '2-digit',
      month: '2-digit',
      year: 'numeric'
    });
  } catch (e) {
    return '';
  }
}


function ChatSidePanel({ mobile, open, onOpenChange, title, side = 'right', children }: {
  mobile: boolean;
  open: boolean;
  onOpenChange: (open: boolean) => void;
  title: string;
  side?: 'left' | 'right';
  children: ReactNode;
}) {
  if (!mobile) return <>{children}</>;
  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent side={side} aria-describedby={undefined}
        className="flex w-[calc(100vw-1rem)] max-w-sm flex-col gap-0 p-0 [&>button]:hidden">
        <SheetTitle className="sr-only">{title}</SheetTitle>
        <div className="flex min-h-0 flex-1 [&>*]:!w-full [&>*]:!min-w-0 [&>*]:!max-w-none">
          {children}
        </div>
      </SheetContent>
    </Sheet>
  );
}

export default function Chat() {
  const { t } = useI18n();
  const { pushToast } = useOutletContext<AppOutletContext>();
  const { user } = useAuthStore();
  const navigate = useNavigate();
  const location = useLocation();
  const viewportMobile = useIsMobile();
  const [compactLayout, setCompactLayout] = useState(false);
  const isMobile = viewportMobile || compactLayout;
  const [mobileConversationsOpen, setMobileConversationsOpen] = useState(false);
  const [mobileDetailsOpen, setMobileDetailsOpen] = useState(false);
  const layoutRef = useRef<HTMLDivElement>(null);
  const [layoutHeight, setLayoutHeight] = useState<number>();

  useLayoutEffect(() => {
    const root = layoutRef.current;
    if (!root) return;
    const resize = () => {
      setLayoutHeight(Math.max(160, window.innerHeight - root.getBoundingClientRect().top - 12));
      // Account for the global navigation as well as both local side panels.
      setCompactLayout(root.clientWidth < 840);
    };
    resize();
    const observer = new ResizeObserver(resize);
    observer.observe(root);
    const header = root.closest('main')?.previousElementSibling;
    if (header) observer.observe(header);
    window.addEventListener('resize', resize);
    return () => {
      observer.disconnect();
      window.removeEventListener('resize', resize);
    };
  }, []);
  // State declarations

  const initialWorkspaceId = localStorage.getItem('currentWorkspaceId');
  const initialUi = loadChatUiSnapshot(initialWorkspaceId);
  const [input, setInput] = useState(initialUi.input || '');
  const [localLoadingMap, setLocalLoadingMap] = useState<Record<string, boolean>>({});
  const [models, setModels] = useState<AIModel[]>([]);
  const [modelsLoaded, setModelsLoaded] = useState(false);
  const [selectedModel, setSelectedModel] = useState<string>(initialUi.selectedModel || 'auto');
  const [isImageGenMode, setIsImageGenMode] = useState(Boolean(initialUi.isImageGenMode));
  const [showUploadPopover, setShowUploadPopover] = useState(false);
  const [availableCategories, setAvailableCategories] = useState<Category[]>([]);
  const [workspaceDocuments, setWorkspaceDocuments] = useState<Document[]>([]);
  const [selectedCategoryIds, setSelectedCategoryIds] = useState<string[]>(initialUi.selectedCategoryIds || []);
  const [showCategorySelector, setShowCategorySelector] = useState(false);
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [selectedWorkspaceId, setSelectedWorkspaceId] = useState<string | null>(null);
  const [showModelSelector, setShowModelSelector] = useState(false);
  const [selectAllDocs, setSelectAllDocs] = useState(initialUi.selectAllDocs ?? true);
  const [imageAttachment, setImageAttachment] = useState<ImageAttachment | null>(null);
  const [showMemorySidebar, setShowMemorySidebar] = useState(initialUi.showMemorySidebar ?? true);
  const restoringChatUiRef = useRef(false);
  const [showSearchPanel, setShowSearchPanel] = useState(false); // New state for search panel
  const [showImageGallery, setShowImageGallery] = useState(false);
  const [galleryImages, setGalleryImages] = useState<WorkspaceImage[]>([]);
  const [lightboxUrl, setLightboxUrl] = useState<string | null>(null);
  const [lastSentQuery, setLastSentQuery] = useState<string>('');
  const [selectedCitation, setSelectedCitation] = useState<ParsedCitation | null>(null);
  const [modalCitations, setModalCitations] = useState<NormalizedCitation[]>([]);
  const [editingMessage, setEditingMessage] = useState<{ id: string; content: string } | null>(null);
  const [deleteConvPopoverId, setDeleteConvPopoverId] = useState<string | null>(null);
  const [conversationSelectionMode, setConversationSelectionMode] = useState(false);
  const [selectedConversationIds, setSelectedConversationIds] = useState<Set<string>>(new Set());
  const [bulkConversationDeleteOpen, setBulkConversationDeleteOpen] = useState(false);
  const [userCopiedId, setUserCopiedId] = useState<string | null>(null);

  // Pin, Archive, and Note States
  const [viewingArchived, setViewingArchived] = useState(false);
  const [editingNoteId, setEditingNoteId] = useState<string | null>(null);
  const [noteInput, setNoteInput] = useState('');
  const [openMenuConvId, setOpenMenuConvId] = useState<string | null>(null);

  useEffect(() => {
    const handleOutsideClick = () => {
      setOpenMenuConvId(null);
    };
    document.addEventListener('click', handleOutsideClick);
    return () => {
      document.removeEventListener('click', handleOutsideClick);
    };
  }, []);


  const handleUserCopy = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setUserCopiedId(id);
      setTimeout(() => setUserCopiedId(null), 2000);
    } catch (err) {
      console.error('Failed to copy user message:', err);
    }
  };

  // Streaming state
  const currentStreamedContentRef = useRef<string>('');
  const preVoiceInputRef = useRef<string>('');
  const titleSyncTimersRef = useRef<Map<string, number[]>>(new Map());
  const conversationMutationsRef = useRef(new Set<string>());

  // Conversation management (using hook)
  const {
    conversations,
    conversationTotal,
    hasMore: hasMoreConversations,
    loadMore: loadMoreConversations,
    isLoadingMore: loadingMoreConversations,
    isLoading: loadingConversations,
    createConversation,
    deleteConversation: deleteConversationMutation,
    deleteConversations: deleteConversationsMutation,
    isBulkDeleting: bulkDeletingConversations,
  } = useConversations(selectedWorkspaceId, viewingArchived);

  useEffect(() => {
    setConversationSelectionMode(false);
    setSelectedConversationIds(new Set());
    setBulkConversationDeleteOpen(false);
  }, [selectedWorkspaceId, viewingArchived]);

  useEffect(() => {
    const visibleIds = new Set(conversations.map((conversation) => conversation.id));
    setSelectedConversationIds((current) => {
      const next = new Set(Array.from(current).filter((id) => visibleIds.has(id)));
      return next.size === current.size ? current : next;
    });
  }, [conversations]);

  useEffect(() => () => {
    titleSyncTimersRef.current.forEach((timers) => timers.forEach(window.clearTimeout));
    titleSyncTimersRef.current.clear();
  }, []);

  const scheduleConversationTitleSync = (workspaceId: string, conversationId: string) => {
    const existingTimers = titleSyncTimersRef.current.get(conversationId) || [];
    existingTimers.forEach(window.clearTimeout);

    const delays = [0, 2500, 7000];
    const timers = delays.map((delay) => window.setTimeout(async () => {
      const cached = queryClient.getQueryData<Conversation[]>(
        QUERY_KEYS.conversations(workspaceId, false)
      );
      const cachedConversation = cached?.find((item) => item.id === conversationId);
      if (cachedConversation && !hasDefaultConversationTitle(cachedConversation.title)) {
        const pending = titleSyncTimersRef.current.get(conversationId) || [];
        pending.forEach(window.clearTimeout);
        titleSyncTimersRef.current.delete(conversationId);
        return;
      }

      try {
        const refreshedConversation = await apiClient.getConversation(conversationId);
        queryClient.setQueryData(
          QUERY_KEYS.conversations(workspaceId, false),
          (current: Conversation[] | undefined) => current?.map((item) => (
            item.id === conversationId ? refreshedConversation : item
          )) || [],
        );
        if (refreshedConversation && !hasDefaultConversationTitle(refreshedConversation.title)) {
          const pending = titleSyncTimersRef.current.get(conversationId) || [];
          pending.forEach(window.clearTimeout);
          titleSyncTimersRef.current.delete(conversationId);
        }
      } catch (error) {
        console.warn('Failed to synchronize the generated conversation title', error);
      }
    }, delay));

    titleSyncTimersRef.current.set(conversationId, timers);
  };

  // Restore last conversation ID
  const [currentConversationId, setCurrentConversationId] = useState<string | null>(() => {
    const workspaceId = localStorage.getItem('currentWorkspaceId');
    return workspaceId ? localStorage.getItem(getLastConversationKey(workspaceId)) : null;
  });

  useEffect(() => {
    if (!selectedWorkspaceId) return;
    const snapshot = loadChatUiSnapshot(selectedWorkspaceId);
    restoringChatUiRef.current = true;
    setInput(snapshot.input || '');
    setSelectedModel(snapshot.selectedModel || 'auto');
    setIsImageGenMode(Boolean(snapshot.isImageGenMode));
    setSelectedCategoryIds(snapshot.selectedCategoryIds || []);
    setSelectAllDocs(snapshot.selectAllDocs ?? true);
    setShowMemorySidebar(snapshot.showMemorySidebar ?? true);
  }, [selectedWorkspaceId]);

  useEffect(() => {
    if (!selectedWorkspaceId) return;
    if (restoringChatUiRef.current) {
      restoringChatUiRef.current = false;
      return;
    }
    const snapshot: ChatUiSnapshot = {
      input,
      selectedModel,
      isImageGenMode,
      selectedCategoryIds,
      selectAllDocs,
      showMemorySidebar,
    };
    sessionStorage.setItem(getChatUiKey(selectedWorkspaceId), JSON.stringify(snapshot));
  }, [
    input,
    isImageGenMode,
    selectAllDocs,
    selectedCategoryIds,
    selectedModel,
    selectedWorkspaceId,
    showMemorySidebar,
  ]);

  const {
    sendingMap,
    streamsMap,
    progressMap,
    elapsedMap,
    setSending,
    clearSending,
    setStream,
    clearStream,
    setProgress,
    clearProgress,
    startElapsed,
    clearElapsed,
  } = useChatStore();
  const isStreaming = currentConversationId ? Boolean(sendingMap[currentConversationId]) : false;
  const streamProgress = currentConversationId ? progressMap[currentConversationId] || null : null;
  const elapsedTime = currentConversationId ? elapsedMap[currentConversationId] || 0 : 0;

  // Message management with caching
  const {
    messages: rawMessages,
    isLoading: isMessageLoading,
    setMessages: setCachedMessages,
    addOptimisticMessage,
    updateMessage: updateCachedMessage,
    clearMessages
  } = useMessages(currentConversationId);

  // Cast raw messages to ChatMessage[] (types are compatible)
  const messages = rawMessages as ChatMessage[];
  const selectedDisplayModel = selectedModel === 'auto' ? 'auto' : selectedModel;
  const currentStreamContent = currentConversationId ? streamsMap[currentConversationId] || '' : '';
  const displayedMessages = useMemo(() => {
    if (!currentConversationId || !sendingMap[currentConversationId]) return messages;
    const localStreamingBubble = messages.find((message) => message.isLocalStreaming);
    const nonStreamingMessages = messages.filter((message) => !message.isLocalStreaming && !String(message.id).startsWith('streaming-'));

    const streamingMessage: ChatMessage = {
      ...localStreamingBubble,
      id: localStreamingBubble?.id || `streaming-${currentConversationId}`,
      role: 'assistant',
      content: currentStreamContent || localStreamingBubble?.content || '',
      mode: 'hybrid',
      displayModel: localStreamingBubble?.displayModel || selectedDisplayModel,
      status: 'pending',
      isLocalStreaming: true,
      createdAt: localStreamingBubble?.createdAt || new Date().toISOString(),
    };

    return [...nonStreamingMessages, streamingMessage];
  }, [currentConversationId, currentStreamContent, messages, selectedDisplayModel, sendingMap]);

  const isCurrentLoading = currentConversationId
    ? isMessageLoading || Boolean(localLoadingMap[currentConversationId]) || Boolean(sendingMap[currentConversationId])
    : false;
  const isLoading = isCurrentLoading;

  const setIsLoading = useCallback((loading: boolean) => {
    if (currentConversationId) {
      setLocalLoadingMap(prev => {
        if (loading) {
          return { ...prev, [currentConversationId]: true };
        } else {
          const next = { ...prev };
          delete next[currentConversationId];
          return next;
        }
      });
    }
  }, [currentConversationId]);

  const loadGalleryImages = useCallback(async () => {
    if (!selectedWorkspaceId) return;
    try {
      const data = await apiClient.getWorkspaceImages(selectedWorkspaceId);
      setGalleryImages(data);
    } catch (error) {
      console.error('Failed to load workspace images:', error);
    }
  }, [selectedWorkspaceId]);

  useEffect(() => {
    if (showImageGallery && selectedWorkspaceId) {
      void loadGalleryImages();
    }
  }, [loadGalleryImages, showImageGallery, selectedWorkspaceId]);

  // Sync isMessageLoading with local isLoading state
  useEffect(() => {
    setIsLoading(isMessageLoading);
  }, [isMessageLoading, setIsLoading]);

  // Restore last conversation from list
  useEffect(() => {
    if (!selectedWorkspaceId) return;
    if (loadingConversations) return;

    if (currentConversationId && !conversations.some(c => c.id === currentConversationId)) {
      let active = true;
      void apiClient.getConversation(currentConversationId)
        .then((conversation) => {
          if (!active) return;
          if (
            conversation.workspaceId === selectedWorkspaceId
            && Boolean(conversation.isArchived) === viewingArchived
          ) {
            queryClient.setQueryData(
              QUERY_KEYS.conversations(selectedWorkspaceId, viewingArchived),
              (current: Conversation[] | undefined) => [
                conversation,
                ...(current || []).filter((item) => item.id !== conversation.id),
              ],
            );
            return;
          }
          setCurrentConversationId(null);
          setLastSentQuery('');
        })
        .catch(() => {
          if (!active) return;
          setCurrentConversationId(null);
          setLastSentQuery('');
        });
      return () => {
        active = false;
      };
    }

    if (conversations.length > 0 && !currentConversationId) {
      const lastConvId = localStorage.getItem(getLastConversationKey(selectedWorkspaceId));
      if (lastConvId && conversations.some(c => c.id === lastConvId)) {
        setCurrentConversationId(lastConvId);
      }
    }
  }, [conversations, currentConversationId, loadingConversations, selectedWorkspaceId, viewingArchived]);

  const messagesEndRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const modelSelectorRef = useRef<HTMLDivElement>(null);
  const categorySelectorRef = useRef<HTMLDivElement>(null);
  const uploadPopoverRef = useRef<HTMLDivElement>(null);

  // Global click outside listener to close all dropdowns/popovers
  useEffect(() => {
    const handleOutsideClick = (e: MouseEvent) => {
      const target = e.target as HTMLElement;

      // Close upload popover if click is outside
      if (showUploadPopover && uploadPopoverRef.current && !uploadPopoverRef.current.contains(target)) {
        setShowUploadPopover(false);
      }
      // Close model selector if click is outside
      if (showModelSelector && modelSelectorRef.current && !modelSelectorRef.current.contains(target)) {
        setShowModelSelector(false);
      }
      // Close category selector if click is outside
      if (showCategorySelector && categorySelectorRef.current && !categorySelectorRef.current.contains(target)) {
        setShowCategorySelector(false);
      }
    };

    document.addEventListener('mousedown', handleOutsideClick);
    return () => document.removeEventListener('mousedown', handleOutsideClick);
  }, [showUploadPopover, showModelSelector, showCategorySelector]);

  // Close all dropdowns helper
  const closeAllDropdowns = () => {
    setShowCategorySelector(false);
    setShowModelSelector(false);
    setShowUploadPopover(false);
  };

  // Reset selected model when toggling image generation mode
  useEffect(() => {
    setSelectedModel('auto');
  }, [isImageGenMode]);

  // Toggle dropdown with mutual exclusion

  const toggleCategorySelector = () => {
    const newState = !showCategorySelector;
    closeAllDropdowns();
    setShowCategorySelector(newState);
  };

  const toggleModelSelector = () => {
    const newState = !showModelSelector;
    closeAllDropdowns();
    setShowModelSelector(newState);
  };

  const toggleUploadPopover = () => {
    const newState = !showUploadPopover;
    closeAllDropdowns();
    setShowUploadPopover(newState);
  };

  // ... (rest of the file until rendering)


  // Load initial data
  useEffect(() => {
    // Load models
    queryClient.fetchQuery({
      queryKey: QUERY_KEYS.models(),
      queryFn: () => apiClient.getModels(),
      staleTime: 5 * 60 * 1000,
    }).then((loadedModels) => {
      setModels(loadedModels);
      setModelsLoaded(true);
    }).catch(console.error);

    // Load workspaces and use the workspace selected from the topbar when available.
    apiClient.getWorkspaces().then(async (ws) => {
      if (ws.length > 0) {
        setWorkspaces(ws);
        const savedId = localStorage.getItem('currentWorkspaceId');
        const selectedWorkspace = ws.find((workspace) => workspace.id === savedId) || ws[0];
        localStorage.setItem('currentWorkspaceId', selectedWorkspace.id);
        setSelectedWorkspaceId(selectedWorkspace.id);
        apiClient.getCategories(selectedWorkspace.id).then(setAvailableCategories).catch(() => setAvailableCategories([]));
      } else {
        // Create default workspace
        try {
          const newWs = await apiClient.createWorkspace({ name: 'Default Workspace' });
          setWorkspaces([newWs]);
          setSelectedWorkspaceId(newWs.id);
          localStorage.setItem('currentWorkspaceId', newWs.id);
          window.dispatchEvent(new CustomEvent(WORKSPACE_CHANGED_EVENT, { detail: { workspaceId: newWs.id } }));
        } catch (e) {
          console.error('Failed to create default workspace:', e);
        }
      }
    }).catch(console.error);
  }, []);

  useEffect(() => {
    if (!modelsLoaded || selectedModel === 'auto') return;
    const canonical = getSelectedModel(selectedModel, models);
    if (!canonical?.available) {
      setSelectedModel('auto');
    } else if (canonical.id !== selectedModel) {
      setSelectedModel(canonical.id);
    }
  }, [models, modelsLoaded, selectedModel]);

  useEffect(() => {
    const params = new URLSearchParams(location.search);
    const workspaceId = params.get('workspace_id');
    const conversationId = params.get('conversation_id');
    if (!workspaceId || !conversationId || !workspaces.some((item) => item.id === workspaceId)) return;

    let active = true;
    void apiClient.getConversation(conversationId).then((conversation) => {
      if (!active || conversation.workspaceId !== workspaceId) return;
      localStorage.setItem('currentWorkspaceId', workspaceId);
      window.dispatchEvent(new CustomEvent(WORKSPACE_CHANGED_EVENT, { detail: { workspaceId } }));
      setSelectedWorkspaceId(workspaceId);
      setViewingArchived(Boolean(conversation.isArchived));
      setCurrentConversationId(conversationId);
    }).catch((error) => {
      console.warn('Unable to open notification conversation:', error);
    });
    return () => { active = false; };
  }, [location.search, workspaces]);

  useEffect(() => {
    const handleWorkspaceChanged = (event: Event) => {
      const workspaceId = (event as CustomEvent<{ workspaceId?: string | null }>).detail?.workspaceId
        || localStorage.getItem('currentWorkspaceId');
      if (!workspaceId) return;

      const applyWorkspace = (id: string) => {
        setSelectedWorkspaceId(id);
        const lastConvId = localStorage.getItem(getLastConversationKey(id));
        setCurrentConversationId(lastConvId || null);
        setLastSentQuery('');
        setSelectedCategoryIds([]);
        setSelectAllDocs(true);
      };

      if (workspaces.some((workspace) => workspace.id === workspaceId)) {
        applyWorkspace(workspaceId);
        return;
      }

      apiClient.getWorkspaces().then((ws) => {
        setWorkspaces(ws);
        if (ws.some((workspace) => workspace.id === workspaceId)) {
          applyWorkspace(workspaceId);
        }
      }).catch(console.error);
    };

    window.addEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
    window.addEventListener('storage', handleWorkspaceChanged as EventListener);
    return () => {
      window.removeEventListener(WORKSPACE_CHANGED_EVENT, handleWorkspaceChanged as EventListener);
      window.removeEventListener('storage', handleWorkspaceChanged as EventListener);
    };
  }, [workspaces]);

  // Load categories when workspace changes
  useEffect(() => {
    if (selectedWorkspaceId) {
      apiClient.getCategories(selectedWorkspaceId).then(setAvailableCategories).catch(() => setAvailableCategories([]));
      queryClient.fetchQuery({
        queryKey: QUERY_KEYS.documents(selectedWorkspaceId, false),
        queryFn: () => apiClient.getDocuments(selectedWorkspaceId),
        staleTime: 60 * 1000,
      }).then(setWorkspaceDocuments).catch(() => setWorkspaceDocuments([]));
    } else {
      setAvailableCategories([]);
      setWorkspaceDocuments([]);
      setCurrentConversationId(null);
    }
  }, [selectedWorkspaceId]);

  // Create new conversation
  const handleNewConversation = () => {
    if (!selectedWorkspaceId) return;
    createConversation(
      { title: 'New Chat' },
      {
        onSuccess: (newConv) => {
          handleSelectConversation(newConv.id);
        }
      }
    );
  };

  // Select conversation
  const handleSelectConversation = async (convId: string) => {
    setMobileConversationsOpen(false);
    setMobileDetailsOpen(false);
    setCurrentConversationId(convId);
    if (convId) {
      apiClient.getConversation(convId)
        .then((conv) => {
          if (conv) {
            setViewingArchived(Boolean(conv.isArchived));
          }
        })
        .catch((err) => {
          console.warn('Failed to fetch conversation archive status:', err);
        });
    }
    // Messages will be loaded from cache instantly if available via useMessages hook
    if (selectedWorkspaceId) {
      if (convId) {
        localStorage.setItem(getLastConversationKey(selectedWorkspaceId), convId);
      } else {
        localStorage.removeItem(getLastConversationKey(selectedWorkspaceId));
      }
    }

    // Set lastSentQuery for memory recall if messages exist in cache
    // We use a small timeout to allow the hook to update its data if needed
    setTimeout(() => {
      const queryData = queryClient.getQueryData<ChatMessage[]>(QUERY_KEYS.messages(convId));
      if (queryData && queryData.length > 0) {
        const lastUserMsg = [...queryData].reverse().find(m => m.role === 'user');
        setLastSentQuery(lastUserMsg?.content || '');
      } else {
        setLastSentQuery('');
      }
    }, 0);
  };



  // Delete conversation — open popover
  const handleDeleteConversation = (convId: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setDeleteConvPopoverId(prev => prev === convId ? null : convId);
  };

  // Confirm delete conversation
  const confirmDeleteConversation = (convId: string) => {
    setDeleteConvPopoverId(null);
    deleteConversationMutation(convId, {
      onSuccess: () => {
        if (currentConversationId === convId) {
          handleSelectConversation(''); // Clear selection
          clearMessages();
        }
      }
    });
  };

  const toggleConversationSelection = (conversationId: string) => {
    setSelectedConversationIds((current) => {
      const next = new Set(current);
      if (next.has(conversationId)) next.delete(conversationId);
      else next.add(conversationId);
      return next;
    });
  };

  const toggleAllConversations = () => {
    setSelectedConversationIds((current) => (
      current.size === conversations.length
        ? new Set()
        : new Set(conversations.map((conversation) => conversation.id))
    ));
  };

  const confirmBulkDeleteConversations = async () => {
    const ids = Array.from(selectedConversationIds);
    if (ids.length === 0 || bulkDeletingConversations) return;
    try {
      await deleteConversationsMutation(ids);
      if (currentConversationId && selectedConversationIds.has(currentConversationId)) {
        handleSelectConversation('');
        clearMessages();
      }
      setSelectedConversationIds(new Set());
      setConversationSelectionMode(false);
      setBulkConversationDeleteOpen(false);
      pushToast({ type: 'success', message: t.chat?.bulkDeleteSuccess || 'Selected conversations deleted.' });
    } catch (error) {
      pushToast({
        type: 'error',
        message: error instanceof Error ? error.message : (t.chat?.bulkDeleteFailed || 'Could not delete selected conversations.'),
      });
    }
  };

  // Pin Conversation
  const handleTogglePin = async (conv: Conversation, e: React.MouseEvent) => {
    e.stopPropagation();
    if (conversationMutationsRef.current.has(conv.id)) return;
    conversationMutationsRef.current.add(conv.id);
    const cacheKey = QUERY_KEYS.conversations(selectedWorkspaceId || '', viewingArchived);
    const newPinState = !conv.isPinned;

    // Optimistically update cache
    queryClient.setQueryData(
      cacheKey,
      (old: Conversation[] | undefined) =>
        old?.map(c => c.id === conv.id ? { ...c, isPinned: newPinState } : c)
          .sort((a, b) => {
            const pinA = a.isPinned ? 1 : 0;
            const pinB = b.isPinned ? 1 : 0;
            if (pinA !== pinB) return pinB - pinA;
            return new Date(b.updatedAt || b.createdAt).getTime() - new Date(a.updatedAt || a.createdAt).getTime();
          }) || []
    );

    try {
      await apiClient.togglePinConversation(conv.id, newPinState);
      queryClient.invalidateQueries({ queryKey: cacheKey });
    } catch (err) {
      queryClient.setQueryData(cacheKey, (old: Conversation[] | undefined) => old?.map(c => c.id === conv.id ? { ...c, isPinned: conv.isPinned } : c));
      void queryClient.invalidateQueries({ queryKey: cacheKey });
      pushToast({ type: 'error', message: t.common.error });
      console.error('Failed to toggle pin:', err);
    } finally {
      conversationMutationsRef.current.delete(conv.id);
    }
  };

  // Archive Conversation
  const handleToggleArchive = async (conv: Conversation, e: React.MouseEvent) => {
    e.stopPropagation();
    if (conversationMutationsRef.current.has(conv.id)) return;
    conversationMutationsRef.current.add(conv.id);
    const workspaceAtStart = selectedWorkspaceId || '';
    const cacheKey = QUERY_KEYS.conversations(workspaceAtStart, viewingArchived);
    const newArchiveState = !conv.isArchived;

    // Optimistically remove from current cache list
    queryClient.setQueryData(
      cacheKey,
      (old: Conversation[] | undefined) => old?.filter(c => c.id !== conv.id) || []
    );

    try {
      await apiClient.toggleArchiveConversation(conv.id, newArchiveState);
      if (newArchiveState) {
        setCurrentConversationId(current => current === conv.id ? null : current);
        if (localStorage.getItem(getLastConversationKey(workspaceAtStart)) === conv.id) {
          localStorage.removeItem(getLastConversationKey(workspaceAtStart));
        }
      }
      // Invalidate both caches to ensure accurate sync
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.conversations(workspaceAtStart, false) });
      queryClient.invalidateQueries({ queryKey: QUERY_KEYS.conversations(workspaceAtStart, true) });
    } catch (err) {
      queryClient.setQueryData(cacheKey, (old: Conversation[] | undefined) => old?.some(c => c.id === conv.id) ? old : [...(old || []), conv]);
      void queryClient.invalidateQueries({ queryKey: cacheKey });
      pushToast({ type: 'error', message: t.common.error });
      console.error('Failed to toggle archive:', err);
    } finally {
      conversationMutationsRef.current.delete(conv.id);
    }
  };

  // Start Note Editing
  const startEditingNote = (conv: Conversation, e: React.MouseEvent) => {
    e.stopPropagation();
    setEditingNoteId(conv.id);
    setNoteInput(conv.note || '');
  };

  // Save Note
  const saveConversationNote = async (convId: string, e?: React.MouseEvent) => {
    if (e) e.stopPropagation();
    if (conversationMutationsRef.current.has(convId)) return;
    conversationMutationsRef.current.add(convId);
    const cacheKey = QUERY_KEYS.conversations(selectedWorkspaceId || '', viewingArchived);
    const previousNote = queryClient.getQueryData<Conversation[]>(cacheKey)?.find(c => c.id === convId)?.note;
    setEditingNoteId(null);

    // Optimistically update note in cache
    queryClient.setQueryData(
      cacheKey,
      (old: Conversation[] | undefined) =>
        old?.map(c => c.id === convId ? { ...c, note: noteInput.trim() || null } : c) || []
    );

    try {
      await apiClient.updateConversationNote(convId, noteInput.trim() || null);
      queryClient.invalidateQueries({ queryKey: cacheKey });
    } catch (err) {
      queryClient.setQueryData(cacheKey, (old: Conversation[] | undefined) => old?.map(c => c.id === convId ? { ...c, note: previousNote } : c));
      void queryClient.invalidateQueries({ queryKey: cacheKey });
      pushToast({ type: 'error', message: t.common.error });
      console.error('Failed to save note:', err);
    } finally {
      conversationMutationsRef.current.delete(convId);
    }
  };

  useEffect(() => {
    const scrollToId = localStorage.getItem('scrollToMessageId');
    if (scrollToId && messages.some(m => m.id === scrollToId)) {
      setTimeout(() => {
        const el = document.getElementById(`message-${scrollToId}`);
        if (el) {
          el.scrollIntoView({ behavior: 'smooth', block: 'center' });
          el.classList.add('animate-pulse', 'bg-primary/10', 'rounded-2xl', 'p-2', 'border', 'border-primary/20');
          setTimeout(() => {
            el.classList.remove('animate-pulse', 'bg-primary/10', 'p-2', 'border', 'border-primary/20');
          }, 3000);
        }
      }, 300);
      localStorage.removeItem('scrollToMessageId');
    } else {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages]);

  const latestUserWithoutAssistant = (() => {
    if (messages.length === 0 || isStreaming) return null;
    const last = messages[messages.length - 1];
    return last?.role === 'user' ? last : null;
  })();

  const stopGeneration = () => {
    if (!currentConversationId) return;
    const conversationId = currentConversationId;
    const stoppedContent = currentStreamedContentRef.current || (t.chat?.stoppedGenerating || '(Đã dừng tạo phản hồi)');

    globalAbortControllers.get(conversationId)?.abort();
    globalAbortControllers.delete(conversationId);
    queryClient.setQueryData(
      QUERY_KEYS.messages(conversationId),
      (old: ChatMessage[] | undefined) =>
        old?.map((message) =>
          message.role === 'assistant' && (message.status === 'pending' || message.isLocalStreaming)
            ? {
              ...message,
              content: message.content || stoppedContent,
              status: 'cancelled' as const,
              isLocalStreaming: false,
            }
            : message
        ) || []
    );
    clearSending(conversationId);
    clearProgress(conversationId);
    clearStream(conversationId);
    clearElapsed(conversationId);
    currentStreamedContentRef.current = '';
    setIsLoading(false);
  };

  const handleRetryLastUserMessage = async () => {
    if (!latestUserWithoutAssistant) return;
    const editableId = await resolveEditableMessageId(latestUserWithoutAssistant);
    if (editableId) {
      void handleSend(latestUserWithoutAssistant.content, {
        id: editableId,
        content: latestUserWithoutAssistant.content,
      });
      return;
    }

    queryClient.setQueryData(
      QUERY_KEYS.messages(currentConversationId || ''),
      (old: ChatMessage[] | undefined) => old?.filter((message) => message.id !== latestUserWithoutAssistant.id) || []
    );
    void handleSend(latestUserWithoutAssistant.content, null);
  };

  const resolveEditableMessageId = async (message: ChatMessage): Promise<string | null> => {
    if (UUID_PATTERN.test(message.id)) return message.id;
    if (!currentConversationId) return null;

    try {
      const serverMessages = await apiClient.getMessages(currentConversationId);
      const localIndex = messages.findIndex((item) => item.id === message.id);
      const indexedCandidate = localIndex >= 0 ? serverMessages[localIndex] : null;
      if (
        indexedCandidate?.id &&
        indexedCandidate.role === 'user' &&
        String(indexedCandidate.content || '').trim() === message.content.trim()
      ) {
        queryClient.setQueryData(
          QUERY_KEYS.messages(currentConversationId),
          (old: ChatMessage[] | undefined) =>
            old?.map((item) => item.id === message.id ? { ...item, id: String(indexedCandidate.id) } : item) || []
        );
        return String(indexedCandidate.id);
      }

      const localUserOrdinal = messages
        .slice(0, localIndex + 1)
        .filter((item) => item.role === 'user').length - 1;
      const ordinalCandidate = serverMessages.filter((item) => item.role === 'user')[localUserOrdinal];
      if (ordinalCandidate?.id && String(ordinalCandidate.content || '').trim() === message.content.trim()) {
        queryClient.setQueryData(
          QUERY_KEYS.messages(currentConversationId),
          (old: ChatMessage[] | undefined) =>
            old?.map((item) => item.id === message.id ? { ...item, id: String(ordinalCandidate.id) } : item) || []
        );
        return String(ordinalCandidate.id);
      }

      const matched = [...serverMessages]
        .reverse()
        .find((serverMessage) =>
          serverMessage.role === 'user' &&
          String(serverMessage.content || '').trim() === message.content.trim()
        );

      if (!matched?.id) return null;

      queryClient.setQueryData(
        QUERY_KEYS.messages(currentConversationId),
        (old: ChatMessage[] | undefined) =>
          old?.map((item) => item.id === message.id ? { ...item, id: String(matched.id) } : item) || []
      );

      return String(matched.id);
    } catch (error) {
      console.warn('Failed to resolve editable message id', error);
      return null;
    }
  };

  const handleEditUserMessage = async (message: ChatMessage) => {
    if (isStreaming || isLoading) return;
    const editableId = await resolveEditableMessageId(message);
    if (!editableId && UUID_PATTERN.test(message.id)) return;
    setEditingMessage({ id: editableId || message.id, content: message.content });
    setImageAttachment(null);
  };

  const cancelEditingMessage = () => {
    setEditingMessage(null);
  };

  const submitEditedMessage = async () => {
    if (!editingMessage?.content.trim() || isLoading || isStreaming) return;

    let editTarget = editingMessage;
    if (!UUID_PATTERN.test(editTarget.id)) {
      const localMessage = messages.find((message) => message.id === editTarget.id);
      if (localMessage) {
        const persistedId = await resolveEditableMessageId(localMessage);
        if (persistedId) editTarget = { ...editTarget, id: persistedId };
      }
    }

    void handleSend(editTarget.content, editTarget);
  };

  const handleSend = async (
    overrideInput?: string,
    overrideEditTarget?: { id: string; content: string } | null
  ) => {
    const currentInput = (overrideInput ?? input).trim();
    if (!currentInput || isLoading || !selectedWorkspaceId) return;

    const editTarget = overrideEditTarget === undefined ? editingMessage : overrideEditTarget;
    const isRegenerating = Boolean(
      editTarget &&
      currentConversationId &&
      UUID_PATTERN.test(editTarget.id) &&
      !imageAttachment
    );
    const selectedDocumentIds = selectAllDocs || selectedCategoryIds.length === 0
      ? undefined
      : workspaceDocuments
        .filter(doc => doc.categoryId && selectedCategoryIds.includes(doc.categoryId))
        .map(doc => doc.id);
    const hasEmptyCategoryFilter = !selectAllDocs
      && selectedCategoryIds.length > 0
      && selectedDocumentIds?.length === 0;
    if (hasEmptyCategoryFilter) {
      pushToast({
        type: 'info',
        message: t.chat?.selectedCategoriesEmpty || 'The selected categories contain no study materials.',
      });
      return;
    }

    let streamingMsgId: string | null = null;
    let finalModel = '';
    const selectedDisplayModel = selectedModel === 'auto' ? 'auto' : selectedModel;
    let finalCitations: Citation[] = [];
    let savedConfirmed = false;
    let confirmedMessageId: string | null = null;
    let streamErrorHandled = false;
    let terminalErrorMessage = '';
    let editFailureNotified = false;
    const idempotencyKey = typeof crypto.randomUUID === 'function'
      ? crypto.randomUUID()
      : `chat-${Date.now()}-${Math.random().toString(36).slice(2)}`;

    // Auto-create conversation if none selected
    let convId = currentConversationId;
    if (isRegenerating && editTarget) {
      convId = currentConversationId;
    } else if (!convId) {
      try {
        const conv = await apiClient.createConversation(selectedWorkspaceId, 'New Chat');
        // Optimistically add to cache
        queryClient.setQueryData(
          QUERY_KEYS.conversations(selectedWorkspaceId || ''),
          (old: Conversation[] | undefined) => [conv, ...(old || [])]
        );
        convId = conv.id;
        setCurrentConversationId(convId);
        localStorage.setItem(getLastConversationKey(selectedWorkspaceId), convId);
      } catch (error) {
        console.error('Failed to create conversation:', error);
        return;
      }
    }

    const optimisticStartedAt = Date.now();
    const userMessage: ChatMessage = {
      id: isRegenerating && editTarget ? editTarget.id : `temp-${optimisticStartedAt}`,
      role: 'user',
      content: currentInput,
      mode: 'hybrid',
      attachedImage: imageAttachment?.preview,
      createdAt: new Date(optimisticStartedAt).toISOString(),
    };

    // Cancel any outgoing refetches to prevent overwriting our optimistic data
    await queryClient.cancelQueries({ queryKey: QUERY_KEYS.messages(convId || '') });
    const messagesBeforeRequest = [
      ...(queryClient.getQueryData<ChatMessage[]>(QUERY_KEYS.messages(convId || '')) || messages),
    ];

    // Optimistically add/update user message using direct queryClient access to avoid stale closures
    queryClient.setQueryData(
      QUERY_KEYS.messages(convId || ''),
      (old: ChatMessage[] | undefined) => {
        let merged = old || [];
        if (!editTarget) {
          merged = [...merged, userMessage];
        } else {
          const targetIndex = merged.findIndex((message) => message.id === editTarget.id);
          if (targetIndex < 0) return [...merged, userMessage];
          merged = [...merged.slice(0, targetIndex), userMessage];
        }
        return merged;
      }
    );
    const currentImage = imageAttachment;
    if (currentImage?.preview && convId) {
      try {
        sessionStorage.setItem(`msg_img_${convId}_${currentInput}`, currentImage.preview);
      } catch (e) {
        console.warn('Failed to save image to sessionStorage:', e);
      }
    }
    setInput('');
    setEditingMessage(null);
    setImageAttachment(null);
    setIsLoading(true);

    // Track last sent query for memory sidebar recall
    setLastSentQuery(currentInput);

    try {
      // Send and Edit share the conversation-backed streaming pipeline.
      currentStreamedContentRef.current = '';
      const streamController = new AbortController();
      globalAbortControllers.set(convId!, streamController);
      setSending(convId!, true);
      setStream(convId!, '');
      setProgress(convId!, { step: 'starting', progress: 0, message: 'Đang suy nghĩ...' });
      startElapsed(convId!);

      // Add placeholder assistant message for streaming
      streamingMsgId = `temp-${optimisticStartedAt + 1}`;
      const placeholderMsg: ChatMessage = {
        id: streamingMsgId,
        role: 'assistant',
        content: '',
        mode: 'hybrid',
        displayModel: selectedDisplayModel,
        status: 'pending',
        isLocalStreaming: true,
        createdAt: new Date(optimisticStartedAt + 1).toISOString(),
      };

      queryClient.setQueryData(
        QUERY_KEYS.messages(convId || ''),
        (old: ChatMessage[] | undefined) => [...(old || []), placeholderMsg]
      );
      try {
        if (hasEmptyCategoryFilter) {
          const emptyFilterMessage = 'Không có tài liệu nào trong nhóm đã chọn.';
          currentStreamedContentRef.current = emptyFilterMessage;
          setStream(convId!, emptyFilterMessage);
          queryClient.setQueryData(
            QUERY_KEYS.messages(convId || ''),
            (old: ChatMessage[] | undefined) =>
              old?.map(m => m.id === streamingMsgId ? {
                ...m,
                content: emptyFilterMessage,
                model: 'internal-docs',
                displayModel: selectedDisplayModel,
                status: 'saved',
                isLocalStreaming: false,
                messageMetadata: {
                  mode: 'hybrid',
                  model_requested: selectedModel === 'auto' ? 'auto' : selectedModel,
                  model_used: 'internal-docs',
                  provider: 'hybrid-rag',
                  citations: [],
                  quality: { filter: { reason: 'selected_categories_have_no_documents' } },
                },
                citations: [],
                quality: { filter: { reason: 'selected_categories_have_no_documents' } },
              } : m) || []
          );
        } else {
          const streamOptions: ChatStreamOptions & { workspaceId: string } = {
            workspaceId: selectedWorkspaceId!,
            idempotencyKey,
            model: selectedModel === 'auto' ? (isImageGenMode ? 'auto-image' : undefined) : selectedModel,
            documentIds: selectedDocumentIds,
            hasImage: !!currentImage,
            imageData: currentImage?.data,
            imageMimeType: currentImage?.mimeType,
            imageGenerationMode: isImageGenMode,
            executionMode: 'auto',
            agentVariant: 'p3',
            onProgress: (step, progress, message) => {
              // Only show progress if we haven't received any content yet
              if (!currentStreamedContentRef.current) {
                setProgress(convId!, { step, progress, message: message || `${step}... ${progress}%` });
              }
            },
            onToken: (token) => {
              clearProgress(convId!); // Hide progress once tokens arrive

              currentStreamedContentRef.current += token;
              setStream(convId!, currentStreamedContentRef.current);

              // Debug log to verify token reception
              // console.log('Token:', token, 'Total:', currentStreamedContentRef.current);

              // Update the streaming message in real-time
              queryClient.setQueryData(
                QUERY_KEYS.messages(convId || ''),
                (old: ChatMessage[] | undefined) =>
                  old?.map(m => m.id === streamingMsgId ? { ...m, content: currentStreamedContentRef.current } : m) || []
              );
            },
            onMetadata: (metadata) => {
              finalModel = metadata.model || '';
              finalCitations = metadata.citations || [];
              invalidateToolSideEffects(selectedWorkspaceId || '', metadata.tool_calls);
              // Update message with metadata + quality scores
              queryClient.setQueryData(
                QUERY_KEYS.messages(convId || ''),
                (old: ChatMessage[] | undefined) =>
                  old?.map(m => m.id === streamingMsgId ? {
                    ...m,
                    model: finalModel,
                    displayModel: selectedDisplayModel,
                    citations: finalCitations,
                    paragraphCitations: metadata.paragraph_citations,
                    messageMetadata: { ...(m.messageMetadata || {}), ...metadata },
                    mode: metadata.mode || 'hybrid',
                    imageGenerationMode: metadata.image_generation_mode,
                    toolCalls: metadata.tool_calls,
                    quality: metadata.quality,
                    qualityWarnings: metadata.quality_warnings,
                    images: metadata.images,
                    isImageResponse: metadata.is_image_response,
                  } : m) || []
              );
            },
            onAgentEvent: (event) => {
              clearProgress(convId!);
              const terminalStatus = ['completed', 'failed'].includes(event.event_type)
                && typeof event.payload?.status === 'string'
                ? event.payload.status
                : event.event_type;
              queryClient.setQueryData(
                QUERY_KEYS.messages(convId || ''),
                (old: ChatMessage[] | undefined) => old?.map((message) => {
                  if (message.id !== streamingMsgId) return message;
                  const existing = message.messageMetadata?.agent_trace || [];
                  const byId = new Map(existing.map((item) => [item.event_id, item]));
                  byId.set(event.event_id, event);
                  const trace = [...byId.values()].sort((a, b) => a.sequence - b.sequence);
                  return {
                    ...message,
                    messageMetadata: {
                      ...(message.messageMetadata || {}),
                      execution_mode: 'multi_agent',
                      agent_run_id: event.run_id,
                      agent_status: terminalStatus,
                      agent_trace: trace,
                    },
                  };
                }) || [],
              );
            },
            onCitations: (citations) => {
              finalCitations = citations || [];
              queryClient.setQueryData(
                QUERY_KEYS.messages(convId || ''),
                (old: ChatMessage[] | undefined) =>
                  old?.map(m => m.id === streamingMsgId ? { ...m, citations: finalCitations } : m) || []
              );
            },
            onSaved: (messageId, _savedConversationId, conversationTitle, savedUserMessageId) => {
              savedConfirmed = true;
              confirmedMessageId = messageId;
              if (savedUserMessageId) {
                queryClient.setQueryData(
                  QUERY_KEYS.messages(convId || ''),
                  (old: ChatMessage[] | undefined) => old?.map((message) =>
                    message.id === userMessage.id
                      ? { ...message, id: savedUserMessageId, status: 'saved' as const }
                      : message
                  ) || []
                );
              }
              if (conversationTitle) {
                queryClient.setQueryData(
                  QUERY_KEYS.conversations(selectedWorkspaceId || ''),
                  (old: Conversation[] | undefined) =>
                    old?.map(conversation => conversation.id === convId
                      ? { ...conversation, title: conversationTitle }
                      : conversation) || []
                );
              }
              // Keep the optimistic temp message untouched until getMessages()
              // replaces it with the persisted server message. Updating id/status
              // here makes the metadata footer render once, then get replaced.
              void loadGalleryImages();
            },
            onError: (message, code) => {
              streamErrorHandled = true;
              terminalErrorMessage = `[${code || 'CHAT_FAILED'}] ${message}`;
              if (isRegenerating) {
                queryClient.setQueryData(
                  QUERY_KEYS.messages(convId || ''),
                  messagesBeforeRequest,
                );
                clearSending(convId!);
                if (!editFailureNotified) {
                  editFailureNotified = true;
                  pushToast({
                    type: 'error',
                    message: t.chat?.regenerateFailedPreserved
                      || 'Could not regenerate the response. The previous conversation was preserved.',
                  });
                }
                return;
              }
              queryClient.setQueryData(
                QUERY_KEYS.messages(convId || ''),
                (old: ChatMessage[] | undefined) =>
                  old?.map(m => m.id === streamingMsgId ? {
                    ...m,
                    content: m.content || `${t.chat?.errorPrefix || 'Lỗi'}: ${message}`,
                    status: 'error',
                    isLocalStreaming: false,
                  } : m) || []
              );
            },
            onDone: (totalTimeMs) => {
              // Update message with final latency
              queryClient.setQueryData(
                QUERY_KEYS.messages(convId || ''),
                (old: ChatMessage[] | undefined) =>
                  old?.map(m => m.id === streamingMsgId ? { ...m, latencyMs: totalTimeMs } : m) || []
              );
              console.log(`⏱️ Stream completed in ${totalTimeMs}ms`);
            },
            onQualityWarning: (warning) => {
              console.warn('⚠️ Quality warning:', warning);
              // Append warning indicator to the message
              queryClient.setQueryData(
                QUERY_KEYS.messages(convId || ''),
                (old: ChatMessage[] | undefined) =>
                  old?.map(m => m.id === streamingMsgId ? {
                    ...m,
                    qualityWarnings: [...(m.qualityWarnings || []), warning],
                  } : m) || []
              );
            },
            onReplaceResponse: (newContent) => {
              console.log('🔄 Replacing response with validated content');
              currentStreamedContentRef.current = newContent;
              setStream(convId!, newContent);
              queryClient.setQueryData(
                QUERY_KEYS.messages(convId || ''),
                (old: ChatMessage[] | undefined) =>
                  old?.map(m => m.id === streamingMsgId ? { ...m, content: newContent } : m) || []
              );
            },
            signal: streamController.signal,
          };

          if (isRegenerating && editTarget) {
            await apiClient.editMessageStream(convId!, editTarget.id, currentInput, streamOptions);
          } else {
            await apiClient.sendMessageStream(convId!, currentInput, streamOptions);
          }

          try {
            const serverMessages = await apiClient.getMessages(convId!);
            const matchingAssistant = confirmedMessageId
              ? serverMessages.find((message) => String(message.id) === String(confirmedMessageId))
              : [...serverMessages]
                .reverse()
                .find((message) =>
                  message.role === 'assistant' &&
                  String(message.content || '').trim() === currentStreamedContentRef.current.trim()
                );

            if (matchingAssistant?.id) {
              savedConfirmed = true;
              confirmedMessageId = String(matchingAssistant.id);
            } else if (!savedConfirmed) {
              console.warn('Timed out waiting for saved chat message confirmation', { convId });
            }

            const syncedMessages: ChatMessage[] = serverMessages.map((sm) => {
              if (confirmedMessageId && String(sm.id) === String(confirmedMessageId)) {
                return {
                  ...sm,
                  displayModel: selectedDisplayModel,
                  status: 'saved' as const,
                };
              }
              return sm;
            });

            const serverHasUserMessage = syncedMessages.some((message) =>
              message.role === 'user' && (
                String(message.id) === String(userMessage.id) ||
                String(message.content || '').trim() === userMessage.content.trim()
              )
            );
            if (!serverHasUserMessage) {
              syncedMessages.push({ ...userMessage, status: 'error' as const });
            }

            const localMessages = queryClient.getQueryData<ChatMessage[]>(QUERY_KEYS.messages(convId || '')) || [];
            const localAssistant = localMessages.find((message) => message.id === streamingMsgId);
            const serverHasAssistant = syncedMessages.some((message) =>
              message.role === 'assistant' && (
                (confirmedMessageId && String(message.id) === String(confirmedMessageId)) ||
                (
                  localAssistant?.content &&
                  String(message.content || '').trim() === String(localAssistant.content).trim()
                )
              )
            );
            if (!serverHasAssistant && localAssistant?.content) {
              syncedMessages.push({
                ...localAssistant,
                status: localAssistant.status === 'pending' ? 'error' : localAssistant.status,
                isLocalStreaming: false,
              });
            }

            syncedMessages.sort((left, right) => {
              const leftTime = Date.parse(left.createdAt || '') || 0;
              const rightTime = Date.parse(right.createdAt || '') || 0;
              return leftTime - rightTime;
            });

            // Replace, do not merge. After edit/regenerate the server is the source of truth;
            // keeping local optimistic messages is what creates duplicate user bubbles.
            queryClient.setQueryData(
              QUERY_KEYS.messages(convId || ''),
              syncedMessages
            );
          } catch (confirmationError) {
            console.warn('Failed to synchronize saved chat messages', confirmationError);
          }
        }
      } catch (error) {
        if (streamController.signal.aborted || (error instanceof Error && (error.name === 'AbortError' || error.message.toLowerCase().includes('abort')))) {
          console.log('Stream aborted by user');
          if (isRegenerating) {
            queryClient.setQueryData(
              QUERY_KEYS.messages(convId || ''),
              messagesBeforeRequest,
            );
            clearSending(convId!);
          } else {
            queryClient.setQueryData(
              QUERY_KEYS.messages(convId || ''),
                  (old: ChatMessage[] | undefined) =>
                old?.map(m => m.id === streamingMsgId ? {
                  ...m,
                  status: 'cancelled',
                  content: m.content || (t.chat?.stoppedGenerating || '⏹️ (Đã dừng)')
                } : m) || []
            );
          }
        } else {
          console.error('Streaming error caught locally:', error);
          if (isRegenerating) {
            queryClient.setQueryData(
              QUERY_KEYS.messages(convId || ''),
              messagesBeforeRequest,
            );
            clearSending(convId!);
            if (!editFailureNotified) {
              editFailureNotified = true;
              pushToast({
                type: 'error',
                message: t.chat?.regenerateFailedPreserved
                  || 'Could not regenerate the response. The previous conversation was preserved.',
              });
            }
          } else {
            queryClient.setQueryData(
              QUERY_KEYS.messages(convId || ''),
              (old: ChatMessage[] | undefined) =>
                old?.map(m => m.id === streamingMsgId ? {
                  ...m,
                  content: streamErrorHandled
                    ? (m.content || terminalErrorMessage)
                    : (m.content || `${t.chat?.errorPrefix || 'Lỗi'}: ${error instanceof Error ? error.message : 'Unknown error'}`),
                  status: 'error'
                } : m) || []
            );
          }
        }
      } finally {
        queryClient.invalidateQueries({ queryKey: QUERY_KEYS.messages(convId || '') });

        // Cleanup
        clearSending(convId!);
        clearProgress(convId!);
        clearStream(convId!);
        clearElapsed(convId!);
        currentStreamedContentRef.current = '';
        globalAbortControllers.delete(convId!);
      }

      // The server is authoritative for counts because stopped/failed streams
      // may persist a different number of messages than the optimistic pair.
      if (!isRegenerating && savedConfirmed) {
        const cachedConversations = queryClient.getQueryData<Conversation[]>(
          QUERY_KEYS.conversations(selectedWorkspaceId || '')
        );
        const cachedConversation = cachedConversations?.find((conversation) => conversation.id === convId);
        // The title is generated in a backend background task after the second
        // USER turn. Refresh the list without blocking the completed chat stream.
        if (
          selectedWorkspaceId &&
          cachedConversation &&
          hasDefaultConversationTitle(cachedConversation.title) &&
          (cachedConversation.messageCount || 0) >= 2
        ) {
          scheduleConversationTitleSync(selectedWorkspaceId, convId!);
        }
      }
      void queryClient.invalidateQueries({
        queryKey: QUERY_KEYS.conversations(selectedWorkspaceId || ''),
      });
    } catch (error) {
      const isAbort = (
        (error instanceof Error && error.name === 'AbortError') ||
        String(error).toLowerCase().includes('abort') ||
        (convId && globalAbortControllers.get(convId)?.signal.aborted)
      );

      if (isAbort) {
        console.log('Outer catch: Stream aborted by user');
        queryClient.setQueryData(
          QUERY_KEYS.messages(convId || ''),
          (old: ChatMessage[] | undefined) =>
            old?.map(m => (m.id === streamingMsgId || (confirmedMessageId && m.id === confirmedMessageId)) ? {
              ...m,
              status: 'cancelled',
              content: m.content || (t.chat?.stoppedGenerating || '⏹️ (Đã dừng)')
            } : m) || []
        );
      } else {
        const errorMessage: ChatMessage = {
          id: `temp-${Date.now() + 1}`,
          role: 'assistant',
          content: `Error: ${error instanceof Error ? error.message : 'Unknown error'}`,
        };

        queryClient.setQueryData(
          QUERY_KEYS.messages(convId || ''),
          (old: ChatMessage[] | undefined) => [...(old || []), errorMessage]
        );
      }
    } finally {
      setIsLoading(false);
    }
  };

  const filteredModelsForSelect = useMemo(() => {
    if (!Array.isArray(models)) return [];
    return getDisplayModels(models).filter((model) => {
      if (isImageGenMode) {
        return model.type === 'image';
      } else {
        return model.type === 'text' || model.type === 'thinking';
      }
    });
  }, [models, isImageGenMode]);

  const groupedModels = useMemo(() => {
    return filteredModelsForSelect.reduce((acc, model) => {
      if (!acc[model.provider]) acc[model.provider] = [];
      acc[model.provider].push(model);
      return acc;
    }, {} as Record<string, AIModel[]>);
  }, [filteredModelsForSelect]);

  const toggleCategory = (categoryId: string) => {
    setSelectAllDocs(false);
    setSelectedCategoryIds(prev =>
      prev.includes(categoryId) ? prev.filter(id => id !== categoryId) : [...prev, categoryId]
    );
  };

  const clearCategories = () => {
    setSelectedCategoryIds([]);
    setSelectAllDocs(true);
  };

  const handleSelectAll = () => {
    setSelectAllDocs(true);
    setSelectedCategoryIds([]);
  };

  // Handle image file selection
  const handleImageSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    // Validate file type
    if (!file.type.startsWith('image/')) {
      pushToast({
        type: 'error',
        message: t.chat?.invalidImageType || 'Please select an image file',
      });
      e.target.value = '';
      return;
    }

    // Validate file size (max 10MB)
    if (file.size > 10 * 1024 * 1024) {
      pushToast({
        type: 'error',
        message: t.chat?.imageTooLarge || 'Image size must be less than 10MB',
      });
      e.target.value = '';
      return;
    }

    const reader = new FileReader();
    reader.onload = () => {
      const dataUrl = reader.result as string;
      // Extract base64 data (remove data:image/xxx;base64, prefix)
      const base64Data = dataUrl.split(',')[1];
      setImageAttachment({
        data: base64Data,
        mimeType: file.type,
        preview: dataUrl,
      });
    };
    reader.readAsDataURL(file);

    // Reset input
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const removeImageAttachment = () => {
    setImageAttachment(null);
  };

  return (
    <div ref={layoutRef} style={{ height: layoutHeight }} className="flex h-[calc(100dvh-88px)] min-w-0 gap-2 overflow-hidden">
      {/* Conversation Sidebar - 1/4 width */}
      <ChatSidePanel mobile={isMobile} open={mobileConversationsOpen} onOpenChange={setMobileConversationsOpen}
        title={t.chat.conversations} side="left">
      <div className="w-1/4 min-w-[180px] max-w-[260px] flex flex-col rounded-xl border border-border bg-card/50 overflow-hidden">
        {/* Sidebar Header */}
        <div className="p-2 border-b border-border bg-muted/30">
          {conversationSelectionMode ? (
            <div className="flex h-8 items-center gap-1">
              <span className="min-w-0 flex-1 truncate px-1 text-xs font-semibold text-foreground">
                {selectedConversationIds.size} {t.common?.selectedItems || 'items selected'}
              </span>
              <button
                type="button"
                onClick={toggleAllConversations}
                disabled={conversations.length === 0}
                className="flex h-8 w-8 items-center justify-center rounded-lg border border-border text-muted-foreground transition hover:bg-muted hover:text-foreground disabled:opacity-40"
                title={selectedConversationIds.size === conversations.length ? t.common?.deselectAll : t.common?.selectAll}
                aria-label={selectedConversationIds.size === conversations.length ? t.common?.deselectAll : t.common?.selectAll}
              >
                <ListChecks className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={() => setBulkConversationDeleteOpen(true)}
                disabled={selectedConversationIds.size === 0 || bulkDeletingConversations}
                className="flex h-8 w-8 items-center justify-center rounded-lg border border-destructive/30 text-destructive transition hover:bg-destructive/10 disabled:opacity-40"
                title={t.common?.deleteSelected || 'Delete selected'}
                aria-label={t.common?.deleteSelected || 'Delete selected'}
              >
                {bulkDeletingConversations ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Trash className="h-3.5 w-3.5" />}
              </button>
              <button
                type="button"
                onClick={() => {
                  setConversationSelectionMode(false);
                  setSelectedConversationIds(new Set());
                }}
                className="flex h-8 w-8 items-center justify-center rounded-lg border border-border text-muted-foreground transition hover:bg-muted hover:text-foreground"
                title={t.common?.cancelSelection || 'Cancel selection'}
                aria-label={t.common?.cancelSelection || 'Cancel selection'}
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </div>
          ) : viewingArchived ? (
            <div className="flex items-center justify-between px-1.5 py-1">
              <span className="text-sm font-bold text-amber-600 dark:text-amber-400 flex items-center gap-1.5">
                <Archive className="w-4 h-4" />
                {t.chat?.archiveBox || 'Hộp lưu trữ'}
              </span>
              <button
                type="button"
                onClick={() => setConversationSelectionMode(true)}
                disabled={conversations.length === 0}
                className="flex h-7 w-7 items-center justify-center rounded-lg border border-border text-muted-foreground transition hover:bg-muted hover:text-foreground disabled:opacity-40"
                title={t.common?.selectItems || 'Select multiple'}
                aria-label={t.common?.selectItems || 'Select multiple'}
              >
                <ListChecks className="h-3.5 w-3.5" />
              </button>
            </div>
          ) : (
            <div className="flex gap-2">
              <button
                onClick={handleNewConversation}
                className="flex-1 h-8 flex items-center justify-center gap-1.5 rounded-lg bg-primary text-sm font-semibold text-primary-foreground transition hover:bg-primary/90 shadow-sm px-2.5"
                title={t.chat?.newChat || 'New Chat'}
              >
                <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                </svg>
                <span className="hidden xl:inline">{t.chat?.newChat || 'New Chat'}</span>
              </button>

              {/* Image Gallery Toggle Button */}
              <button
                onClick={() => {
                  if (!selectedWorkspaceId) return;
                  const nextVal = isMobile || !showImageGallery;
                  setShowImageGallery(nextVal);
                  if (nextVal) {
                    setMobileConversationsOpen(false);
                    setMobileDetailsOpen(true);
                    setShowSearchPanel(false);
                    setShowMemorySidebar(false);
                  }
                }}
                disabled={!selectedWorkspaceId}
                title={t.chat?.imageGallery || "Thư viện ảnh"}
                className={`w-8 h-8 flex items-center justify-center rounded-lg border transition ${showImageGallery
                  ? 'border-primary bg-primary/10 text-primary'
                  : 'border-border bg-background hover:bg-muted text-muted-foreground'
                  }`}
              >
                <ImageIcon className="h-3.5 w-3.5" />
              </button>

              {/* Search Toggle Button */}
              <button
                onClick={() => {
                  if (!selectedWorkspaceId) return;
                  const nextVal = isMobile || !showSearchPanel;
                  setShowSearchPanel(nextVal);
                  if (nextVal) {
                    setMobileConversationsOpen(false);
                    setMobileDetailsOpen(true);
                    setShowImageGallery(false);
                    setShowMemorySidebar(false);
                  }
                }}
                disabled={!selectedWorkspaceId}
                title={t.common.search}
                className={`w-8 h-8 flex items-center justify-center rounded-lg border transition ${showSearchPanel
                  ? 'border-primary bg-primary/10 text-primary'
                  : !selectedWorkspaceId
                    ? 'opacity-50 cursor-not-allowed bg-muted border-border'
                    : 'border-border bg-background hover:bg-muted text-muted-foreground'
                  }`}
              >
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
                </svg>
              </button>

              {/* Memory Toggle Button */}
              <button
                onClick={() => {
                  const nextVal = isMobile || !showMemorySidebar;
                  setShowMemorySidebar(nextVal);
                  if (nextVal) {
                    setMobileConversationsOpen(false);
                    setMobileDetailsOpen(true);
                    setShowImageGallery(false);
                    setShowSearchPanel(false);
                  }
                }}
                className={`w-8 h-8 flex items-center justify-center rounded-lg border transition ${showMemorySidebar
                  ? 'border-primary bg-primary/10 text-primary'
                  : 'border-border bg-background hover:bg-muted text-muted-foreground'
                  }`}
                title={t.chat.memory}
              >
                <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 2a3 3 0 0 0-3 3v4a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3z M12 15v7M8 22h8M15 9a5 5 0 0 1 5 5v1a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2v-1a5 5 0 0 1 5-5" />
                </svg>
              </button>
            </div>
          )}
        </div>

        {/* Conversation List */}
        <div className="flex-1 overflow-y-auto p-2 pr-1.5 space-y-1.5 conversation-scrollbar">
          {loadingConversations ? (
            <div className="flex items-center justify-center py-8">
              <svg className="h-5 w-5 animate-spin text-muted-foreground" viewBox="0 0 24 24" fill="none">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" />
              </svg>
            </div>
          ) : conversations.length === 0 ? (
            <div className="text-center py-8 text-xs text-muted-foreground">
              <svg className="mx-auto h-8 w-8 opacity-50 mb-2" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
              </svg>
              <p>{viewingArchived ? 'Không có cuộc trò chuyện đã lưu trữ' : (t.chat?.noConversations || 'No conversations yet')}</p>
            </div>
          ) : (
            <>
            {conversations.map(conv => (
              <div
                key={conv.id}
                onClick={() => conversationSelectionMode
                  ? toggleConversationSelection(conv.id)
                  : handleSelectConversation(conv.id)}
                className={`group relative flex flex-col rounded-lg px-3 py-2 cursor-pointer transition ${currentConversationId === conv.id
                  ? 'bg-primary/10 text-primary'
                  : 'hover:bg-muted'
                  } ${conv.isPinned ? 'border-l-2 border-primary/70 bg-primary/5' : ''} ${selectedConversationIds.has(conv.id) ? 'ring-1 ring-primary/60 bg-primary/10' : ''}`}
              >
                <div className="flex items-start justify-between w-full">
                  {conversationSelectionMode && (
                    <input
                      type="checkbox"
                      checked={selectedConversationIds.has(conv.id)}
                      onChange={() => toggleConversationSelection(conv.id)}
                      onClick={(event) => event.stopPropagation()}
                      className="mr-2 mt-0.5 h-4 w-4 shrink-0 accent-primary"
                      aria-label={`${t.common?.selected || 'Selected'}: ${conv.title || 'Untitled'}`}
                    />
                  )}
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-semibold truncate leading-snug">{conv.title || 'Untitled'}</p>
                    <p className="text-xs text-muted-foreground/80 mt-0.5">
                      {conv.messageCount || 0} {t.chat?.messagesCount || 'messages'} · {formatChatDate(conv.updatedAt || conv.createdAt)}
                    </p>
                  </div>

                  {/* Actions Toolbar */}
                  {!conversationSelectionMode && <div className="flex items-center gap-1.5 ml-1" onClick={(e) => e.stopPropagation()}>
                    {/* Show pin icon next to the 3-dots if pinned */}
                    {conv.isPinned && (
                      <Pin className="h-3.5 w-3.5 text-primary fill-primary flex-shrink-0" />
                    )}

                    {/* 3-dots Menu Button */}
                    <div className="relative">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          setOpenMenuConvId(openMenuConvId === conv.id ? null : conv.id);
                        }}
                        className={`p-1 rounded hover:bg-muted-foreground/10 text-muted-foreground hover:text-foreground transition ${openMenuConvId === conv.id
                            ? 'opacity-100 bg-muted-foreground/10 text-foreground'
                            : 'opacity-0 group-hover:opacity-100'
                          }`}
                        title={t.common?.options || 'Tùy chọn'}
                      >
                        <MoreHorizontal className="h-3.5 w-3.5" />
                      </button>

                      {openMenuConvId === conv.id && (
                        <div className="absolute right-0 top-full z-20 mt-1 w-52 rounded-xl border border-border bg-background p-1.5 shadow-xl text-sm animate-in fade-in slide-in-from-top-1 duration-150">
                          {/* Pin/Unpin */}
                          <button
                            onClick={(e) => {
                              handleTogglePin(conv, e);
                              setOpenMenuConvId(null);
                            }}
                            className="flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-left font-medium text-foreground hover:bg-muted transition"
                          >
                            <Pin className="h-4 w-4 text-muted-foreground" />
                            <span>{conv.isPinned ? (t.chat?.unpin || 'Bỏ ghim') : (t.chat?.pin || 'Ghim')}</span>
                          </button>

                          {/* Archive/Unarchive */}
                          <button
                            onClick={(e) => {
                              handleToggleArchive(conv, e);
                              setOpenMenuConvId(null);
                            }}
                            className="flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-left font-medium text-foreground hover:bg-muted transition"
                          >
                            <Archive className="h-4 w-4 text-muted-foreground" />
                            <span>{conv.isArchived ? (t.chat?.unarchive || 'Hủy lưu trữ') : (t.chat?.archive || 'Lưu trữ')}</span>
                          </button>

                          {/* Open in Bubble */}
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              useBubbleStore.getState().openBubble({
                                conversationId: conv.id,
                                workspaceId: selectedWorkspaceId || '',
                                title: conv.title || 'Chat',
                                model: selectedModel,
                              });
                              setOpenMenuConvId(null);
                            }}
                            className="flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-left font-medium text-foreground hover:bg-muted transition"
                          >
                            <MessageSquare className="h-4 w-4 text-muted-foreground" />
                            <span>{t.chat?.openInBubble || 'Mở trong bong bóng'}</span>
                          </button>

                          <div className="my-1 border-t border-border" />

                          {/* Delete */}
                          <button
                            onClick={(e) => {
                              handleDeleteConversation(conv.id, e);
                              setOpenMenuConvId(null);
                            }}
                            className="flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-left font-semibold text-destructive hover:bg-destructive/10 transition"
                          >
                            <Trash className="h-4 w-4" />
                            <span>{t.common?.delete || 'Xóa'}</span>
                          </button>
                        </div>
                      )}
                    </div>
                  </div>}
                </div>

                {/* Note Area */}
                {!conversationSelectionMode && <div className="w-full mt-1.5 border-t border-border/20 pt-1">
                  {editingNoteId === conv.id ? (
                    <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
                      <input
                        type="text"
                        value={noteInput}
                        onChange={(e) => setNoteInput(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter') saveConversationNote(conv.id);
                          if (e.key === 'Escape') setEditingNoteId(null);
                        }}
                        className="flex-1 rounded border border-primary/30 bg-background px-1.5 py-0.5 text-xs outline-none text-foreground"
                        placeholder={t.chat?.addNotePlaceholder || 'Thêm ghi chú...'}
                        autoFocus
                      />
                      <button
                        onClick={() => saveConversationNote(conv.id)}
                        className="p-0.5 text-green-600 hover:bg-green-100 rounded transition"
                      >
                        <Check className="w-3 h-3" />
                      </button>
                      <button
                        onClick={() => setEditingNoteId(null)}
                        className="p-0.5 text-muted-foreground hover:bg-muted rounded transition"
                      >
                        <X className="w-3 h-3" />
                      </button>
                    </div>
                  ) : (
                    <p
                      onClick={(e) => startEditingNote(conv, e)}
                      className="text-xs text-muted-foreground/65 truncate hover:text-foreground cursor-pointer flex items-center gap-1 transition"
                      title={conv.note || (t.chat?.addNote || 'Thêm ghi chú')}
                    >
                      <span className="opacity-70">📝</span>
                      <span className="italic truncate">{conv.note || `+ ${t.chat?.addNotePlaceholder || 'Thêm ghi chú...'}`}</span>
                    </p>
                  )}
                </div>}

                {/* Delete Confirmation Popover */}
                {deleteConvPopoverId === conv.id && (
                  <>
                    <div className="fixed inset-0 z-40" onClick={(e) => { e.stopPropagation(); setDeleteConvPopoverId(null); }} />
                    <div className="absolute left-0 right-0 top-full z-50 mt-1 p-2.5 rounded-xl border border-destructive/30 bg-card shadow-lg animate-in fade-in slide-in-from-top-1 duration-200" onClick={(e) => e.stopPropagation()}>
                      <p className="text-sm text-muted-foreground mb-2">{t.chat?.confirmDelete || 'Delete this conversation?'}</p>
                      <div className="flex gap-1.5">
                        <button
                          onClick={(e) => { e.stopPropagation(); confirmDeleteConversation(conv.id); }}
                          className="flex-1 px-2 py-1 text-xs font-semibold rounded-lg bg-destructive text-destructive-foreground hover:bg-destructive/90 transition shadow-sm"
                        >
                          {t.common?.delete || 'Delete'}
                        </button>
                        <button
                          onClick={(e) => { e.stopPropagation(); setDeleteConvPopoverId(null); }}
                          className="flex-1 px-2 py-1 text-xs font-semibold rounded-lg border border-border bg-background hover:bg-muted transition"
                        >
                          {t.common?.cancel || 'Cancel'}
                        </button>
                      </div>
                    </div>
                  </>
                )}
              </div>
            ))}
            {hasMoreConversations && (
              <button
                type="button"
                onClick={() => void loadMoreConversations()}
                disabled={loadingMoreConversations}
                className="flex w-full items-center justify-center gap-2 rounded-lg border border-border bg-background px-3 py-2 text-xs font-semibold text-muted-foreground transition hover:bg-muted hover:text-foreground disabled:cursor-wait disabled:opacity-60"
              >
                {loadingMoreConversations && <Loader2 className="h-3.5 w-3.5 animate-spin" />}
                <span>
                  {loadingMoreConversations
                    ? (t.common?.loading || 'Loading...')
                    : `${t.common?.loadMore || 'Load more'} (${conversations.length}/${conversationTotal})`}
                </span>
              </button>
            )}
            </>
          )}
        </div>

        {isMobile && (
          <button type="button" onClick={() => setMobileConversationsOpen(false)}
            className="m-2 flex h-8 items-center justify-center gap-2 rounded-md border border-border text-sm"
            aria-label={t.common.close} title={t.common.close}>
            <X className="h-4 w-4" />{t.common.close}
          </button>
        )}
        {/* Sidebar Footer - Archive toggle */}
        <div className="flex gap-1.5 p-2 border-t border-border bg-muted/20">
          <button
            onClick={() => setViewingArchived(!viewingArchived)}
            className={`min-w-0 flex-1 flex items-center justify-center gap-2 rounded-lg px-3 py-1.5 text-sm font-semibold border transition shadow-sm ${viewingArchived
              ? 'bg-amber-500/10 border-amber-500/30 text-amber-600 dark:text-amber-400 hover:bg-amber-500/20'
              : 'bg-background border-border hover:bg-muted text-muted-foreground hover:text-foreground'
              }`}
          >
            <FolderArchive className="w-3.5 h-3.5" />
            <span>{viewingArchived ? (t.chat?.backToMessages || 'Quay lại tin nhắn') : (t.chat?.viewArchive || 'Xem lưu trữ')}</span>
          </button>
          {!viewingArchived && (
            <button
              type="button"
              onClick={() => setConversationSelectionMode(true)}
              disabled={conversations.length === 0}
              className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-border bg-background text-muted-foreground transition hover:bg-muted hover:text-foreground disabled:opacity-40"
              title={t.common?.selectItems || 'Select multiple'}
              aria-label={t.common?.selectItems || 'Select multiple'}
            >
              <ListChecks className="h-3.5 w-3.5" />
            </button>
          )}
        </div>
      </div>
      </ChatSidePanel>

      {/* Chat Area - 3/4 width */}
      <div data-chat-main className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Header with controls */}
        <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
          <div className="flex min-w-0 items-center gap-2">
            {isMobile && (
              <button type="button" onClick={() => setMobileConversationsOpen(true)}
                aria-label={t.chat.conversations} title={t.chat.conversations} data-chat-conversations
                className="flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-border hover:bg-muted">
                <PanelLeft className="h-4 w-4" />
              </button>
            )}
            <div className="min-w-0">
            <h1 className="text-xl font-bold">{t.chat?.title || 'Chat'}</h1>
            <p className="hidden text-xs text-muted-foreground md:block">{t.chat?.subtitle || 'Ask questions about your documents'}</p>
            </div>
          </div>

          <div className="flex min-w-0 max-w-full flex-wrap items-center gap-2">
            {/* Category Filter */}
            {(
              <div className="relative" ref={categorySelectorRef}>
                <button
                  onClick={toggleCategorySelector}
                  className={`flex items-center gap-1 rounded-lg border px-2.5 py-1 text-sm transition whitespace-nowrap ${!selectAllDocs && selectedCategoryIds.length > 0
                    ? 'border-primary bg-primary/10 text-primary'
                    : 'border-border bg-background hover:bg-muted'
                    }`}
                >
                  <svg className="h-3 w-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M7 7h.01M7 3h5c.512 0 1.024.195 1.414.586l7 7a2 2 0 010 2.828l-7 7a2 2 0 01-2.828 0l-7-7A1.994 1.994 0 013 12V7a4 4 0 014-4z" />
                  </svg>
                  {selectAllDocs ? (
                    <span className="hidden sm:inline">{t.chat?.allDocuments || 'All'}</span>
                  ) : selectedCategoryIds.length > 0 ? (
                    <span>{selectedCategoryIds.length}</span>
                  ) : (
                    <span className="hidden sm:inline">{t.chat?.selectCategories || 'Filter'}</span>
                  )}
                </button>

                {showCategorySelector && (
                  <div className="absolute left-0 top-full z-10 mt-1 w-72 max-w-[calc(100vw-7rem)] rounded-xl border border-border bg-background p-3 shadow-lg sm:left-auto sm:right-0">
                    <div className="mb-2 flex items-center justify-between">
                      <span className="text-xs sm:text-sm font-semibold text-muted-foreground">
                        {t.chat?.filterByCategory || 'Lọc theo danh mục'}
                      </span>
                      {selectedCategoryIds.length > 0 && (
                        <button
                          onClick={() => setSelectedCategoryIds([])}
                          className="text-xs text-primary hover:underline font-bold"
                        >
                          {t.chat?.clearFilters || 'Xóa bộ lọc'}
                        </button>
                      )}
                    </div>

                    {/* All Documents Option */}
                    <button
                      onClick={handleSelectAll}
                      className={`mb-1.5 flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-sm transition ${selectAllDocs ? 'bg-primary/10 text-primary' : 'hover:bg-muted'
                        }`}
                    >
                      <span className="font-normal">{t.chat?.allDocuments || 'Tất cả tài liệu'}</span>
                      {selectAllDocs && (
                        <svg className="h-4 w-4 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                        </svg>
                      )}
                    </button>

                    {availableCategories.length > 0 && (
                      <>
                        <div className="my-2 border-t border-border" />
                        <div className="max-h-48 space-y-1 overflow-y-auto">
                          {availableCategories.map(category => (
                            <button
                              key={category.id}
                              onClick={() => toggleCategory(category.id)}
                              className={`flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-sm transition ${selectedCategoryIds.includes(category.id)
                                ? 'bg-primary/10 text-primary'
                                : 'hover:bg-muted'
                                }`}
                            >
                              <span className="flex items-center gap-2">
                                <span
                                  className="w-2.5 h-2.5 rounded-sm flex-shrink-0"
                                  style={{ backgroundColor: category.color || '#6366f1' }}
                                />
                                {category.name}
                              </span>
                              <span className="text-xs text-muted-foreground">{category.documentCount || 0}</span>
                            </button>
                          ))}
                        </div>
                      </>
                    )}
                  </div>
                )}
              </div>
            )}


            {/* Model Selector */}
            <div className="relative" ref={modelSelectorRef}>
              <button
                onClick={() => setShowModelSelector(!showModelSelector)}
                className="flex items-center gap-1 rounded-lg border border-border bg-background px-2.5 py-1 text-sm transition hover:bg-muted whitespace-nowrap min-w-0"
              >
                <span className="font-normal truncate max-w-[120px] sm:max-w-[150px] block" title={
                  selectedModel === 'auto'
                    ? (t.chat?.modelAuto || 'Tự động (Auto)')
                    : getSelectedModelName(selectedModel, models)
                }>
                  {selectedModel === 'auto'
                    ? (t.chat?.modelAuto || 'Tự động (Auto)')
                    : getSelectedModelName(selectedModel, models)
                  }
                </span>
                <ChevronDown className="h-3 w-3 opacity-60 flex-shrink-0" />
              </button>

              {showModelSelector && (
                <div className="absolute right-0 top-full z-20 mt-1 w-64 max-w-[calc(100vw-7rem)] rounded-xl border border-border bg-background p-2 shadow-lg">
                  {/* Auto option */}
                  <button
                    onClick={() => { setSelectedModel('auto'); setShowModelSelector(false); }}
                    className={`flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-sm transition ${selectedModel === 'auto' ? 'bg-primary/10 text-primary' : 'hover:bg-muted'
                      }`}
                  >
                    <span>✨ Auto</span>
                    {selectedModel === 'auto' && (
                      <svg className="h-4 w-4 text-primary" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                      </svg>
                    )}
                  </button>

                  <div className="my-2 border-t border-border" />

                  {/* Grouped models or Flat list based on Image Gen Mode */}
                  <div className="max-h-64 overflow-y-auto">
                    {isImageGenMode ? (
                      filteredModelsForSelect.map(model => (
                        <button
                          key={model.id}
                          onClick={() => { if (model.available) { setSelectedModel(model.id); setShowModelSelector(false); } }}
                          disabled={!model.available}
                          className={`flex w-full items-center justify-between rounded-lg px-3 py-1.5 text-sm transition ${selectedModel === model.id
                            ? 'bg-primary/10 text-primary'
                            : model.available
                              ? 'hover:bg-muted'
                              : 'opacity-50 cursor-not-allowed'
                            }`}
                        >
                          <div className="flex flex-col items-start text-left min-w-0">
                            <span className="font-medium text-sm leading-normal truncate max-w-[170px]" title={getModelDisplayName(model)}>{getModelDisplayName(model)}</span>
                            <span className="text-[10px] text-muted-foreground uppercase leading-none mt-0.5">{model.provider}</span>
                            <span className="max-w-[190px] whitespace-normal break-all text-[10px] text-muted-foreground">{model.upstreamId}</span>
                          </div>
                          {model.quota !== undefined && (
                            <span className="text-xs text-muted-foreground ml-2 flex-shrink-0">{model.quota}%</span>
                          )}
                        </button>
                      ))
                    ) : (
                      Object.entries(groupedModels).map(([provider, providerModels]) => (
                        <div key={provider} className="mb-2">
                          <div className="px-3 py-1 text-xs font-bold text-muted-foreground uppercase">{provider}</div>
                          {providerModels.map(model => (
                            <button
                              key={model.id}
                              onClick={() => { if (model.available) { setSelectedModel(model.id); setShowModelSelector(false); } }}
                              disabled={!model.available}
                              className={`flex w-full items-center justify-between rounded-lg px-3 py-1.5 text-sm transition ${selectedModel === model.id
                                ? 'bg-primary/10 text-primary'
                                : model.available
                                  ? 'hover:bg-muted'
                                  : 'opacity-50 cursor-not-allowed'
                                }`}
                            >
                              <span className="min-w-0 text-left">
                                <span className="block max-w-[170px] truncate font-medium text-sm" title={getModelDisplayName(model)}>{getModelDisplayName(model)}</span>
                                <span className="block max-w-[190px] whitespace-normal break-all text-[10px] text-muted-foreground">{model.upstreamId}</span>
                              </span>
                              {model.quota !== undefined && (
                                <span className="text-xs text-muted-foreground ml-2 flex-shrink-0">{model.quota}%</span>
                              )}
                            </button>
                          ))}
                        </div>
                      ))
                    )}
                  </div>
                </div>

              )}
            </div>
          </div>
        </div>

        {/* Messages Area */}
        <div className="flex-1 overflow-y-auto overflow-x-hidden rounded-xl border border-border bg-card/50 p-3 pr-2 chat-scrollbar">
          {displayedMessages.length === 0 ? (
            <div className="flex h-full items-center justify-center text-muted-foreground">
              <div className="text-center">
                <svg className="mx-auto h-12 w-12 opacity-50" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
                </svg>
                <p className="mt-2">{t.chat?.startConversation || 'Start a conversation'}</p>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              {displayedMessages.map((msg) => {
                const editDraft = msg.role === 'user' && editingMessage?.id === msg.id ? editingMessage : null;
                const isEditingThisMessage = Boolean(editDraft);

                return (
                  <div id={`message-${msg.id}`} key={msg.id} className={`flex group ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                    <div className={`flex flex-col ${msg.role === 'user' ? 'items-end max-w-[85%]' : 'items-start max-w-full sm:max-w-[85%]'} min-w-0`}>
                      <div className={`relative w-full rounded-2xl px-3 py-3 sm:px-4 break-words ${msg.role === 'user'
                        ? 'bg-primary text-primary-foreground'
                        : 'border border-border/70 bg-muted/75 text-foreground shadow-sm'
                        } min-w-0`} style={{ wordWrap: 'break-word', overflowWrap: 'break-word' }}>
                        {/* Display attached image for user messages */}
                        {msg.role === 'user' && (msg.attachedImage || (currentConversationId && sessionStorage.getItem(`msg_img_${currentConversationId}_${msg.content}`))) && (
                          <div className="mb-2 overflow-hidden rounded-lg cursor-pointer" onClick={(e) => {
                            e.stopPropagation();
                            const src = msg.attachedImage || sessionStorage.getItem(`msg_img_${currentConversationId!}_${msg.content}`);
                            if (src) setLightboxUrl(src);
                          }}>
                            <img
                              src={msg.attachedImage || sessionStorage.getItem(`msg_img_${currentConversationId!}_${msg.content}`)!}
                              alt="Attached"
                              className="max-w-full max-h-32 object-contain hover:opacity-80 transition-opacity"
                            />
                          </div>
                        )}

                        {/* Thinking indicator for streaming - shown INSTEAD of content when empty */}
                        {msg.role === 'assistant' && msg.content === '' && isStreaming ? (
                          <div className="flex items-center gap-3 py-2">
                            <div className="flex space-x-1">
                              <span className="h-2 w-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></span>
                              <span className="h-2 w-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></span>
                              <span className="h-2 w-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></span>
                            </div>
                            <span className="text-sm text-muted-foreground">
                              {streamProgress?.message || 'Đang suy nghĩ...'} ({elapsedTime}s)
                            </span>
                          </div>
                        ) : isEditingThisMessage ? (
                          <div className="space-y-2">
                            <textarea
                              value={editDraft?.content || ''}
                              onChange={(event) => editDraft && setEditingMessage({ id: editDraft.id, content: event.target.value })}
                              onKeyDown={(event) => {
                                if (event.key === 'Enter' && (event.ctrlKey || event.metaKey)) {
                                  event.preventDefault();
                                  submitEditedMessage();
                                }
                                if (event.key === 'Escape') {
                                  event.preventDefault();
                                  cancelEditingMessage();
                                }
                              }}
                              className="min-h-[88px] w-full resize-none rounded-xl border border-primary/30 bg-background px-3 py-2 text-sm leading-relaxed text-foreground outline-none focus:border-primary focus:ring-2 focus:ring-primary/20"
                              autoFocus
                            />
                            <div className="flex justify-end gap-2">
                              <button
                                type="button"
                                onClick={cancelEditingMessage}
                                className="inline-flex items-center gap-1 rounded-lg border border-border bg-background px-3 py-1.5 text-sm font-semibold text-muted-foreground transition hover:bg-muted hover:text-foreground"
                              >
                                <X className="h-3.5 w-3.5" />
                                {t.common?.cancel || 'Hủy'}
                              </button>
                              <button
                                type="button"
                                onClick={submitEditedMessage}
                                disabled={!editDraft?.content.trim() || isLoading}
                                className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-sm font-semibold text-white transition hover:bg-emerald-700 disabled:opacity-50 shadow-sm"
                              >
                                <Check className="h-3.5 w-3.5" />
                                {t.common?.save || 'Lưu'}
                              </button>
                            </div>
                          </div>
                        ) : (
                          msg.role === 'assistant' ? (
                            <MessageContent
                              content={msg.content}
                              citations={normalizeCitations(msg.citations)}
                              paragraphCitations={msg.paragraphCitations}
                              onCitationClick={(citation) => {
                                const normalized = normalizeCitations(msg.citations);
                                const { displayCitations } = getDisplayCitations(
                                  msg.content,
                                  normalized,
                                );
                                setSelectedCitation(citation);
                                setModalCitations(displayCitations);
                              }}
                            />
                          ) : (
                            <div className="whitespace-pre-wrap text-sm leading-relaxed">
                              {msg.content}
                            </div>
                          )
                        )}

                        {/* Display generated images */}
                        {msg.isImageResponse && msg.images && msg.images.length > 0 && (
                          <div className="mt-3 grid w-full min-w-0 gap-3">
                            {msg.images.map((img, idx) => {
                              const fullImgUrl = img.startsWith('data:') || img.startsWith('http') ? img : `data:image/png;base64,${img}`;
                              return (
                                <button
                                  type="button"
                                  key={idx}
                                  className="block w-full min-w-0 cursor-zoom-in overflow-hidden rounded-lg text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
                                  aria-label={`Generated image ${idx + 1}`}
                                  onClick={(e) => {
                                    e.stopPropagation();
                                    setLightboxUrl(fullImgUrl);
                                  }}
                                >
                                  <img
                                    src={fullImgUrl}
                                    alt={`Generated image ${idx + 1}`}
                                    className="block h-auto w-full rounded-lg object-contain transition-opacity hover:opacity-85"
                                  />
                                </button>
                              );
                            })}
                          </div>
                        )}

                        {msg.role === 'assistant' && (
                          <StudyRunStatusCard toolCalls={msg.toolCalls || msg.messageMetadata?.tool_calls} />
                        )}

                        {msg.role === 'assistant' && (
                          <LearningDecisionCard
                            runId={msg.messageMetadata?.agent_run_id}
                            decision={msg.messageMetadata?.learning_decision}
                            events={msg.messageMetadata?.agent_trace}
                          />
                        )}

                        {msg.role === 'assistant' && (
                          <AgentTracePanel
                            runId={msg.messageMetadata?.agent_run_id}
                            status={msg.messageMetadata?.agent_status}
                            events={msg.messageMetadata?.agent_trace}
                          />
                        )}

                        {/* Token Usage Display - Hidden by default, can enable for debugging */}
                      </div>

                      {msg.role === 'assistant' && msg.status !== 'pending' && (() => {
                        if (msg.isLocalStreaming) return null;
                        const hasStableMetadata = Boolean(
                          msg.messageMetadata ||
                          msg.latencyMs ||
                          msg.tokenUsage ||
                          (msg.citations && msg.citations.length > 0)
                        );
                        if (!hasStableMetadata) return null;
                        const normalizedSources = normalizeCitations(msg.citations);
                        const sourceCount = normalizedSources.length > 0
                          ? getDisplayCitations(msg.content, normalizedSources).displayCitations.length
                          : 0;
                        const tokenTotal = getTokenTotal(msg);
                        const latency = formatLatency(msg.latencyMs);
                        const visibleModel = getVisibleModel(msg);
                        const internalMetadata = getInternalMetadata(msg);
                        const modeLabel = getModeLabel(msg);
                        const cacheHit = Boolean(msg.messageMetadata?.cache?.hit);
                        const internalLabel = internalMetadata?.label === 'source'
                          ? (t.chat.sourceLabel || 'Nguồn')
                          : internalMetadata?.label === 'route'
                            ? (t.chat.routeLabel || 'Luồng')
                            : (t.chat.processingLabel || 'Xử lý');
                        const metadataItems = [
                          modeLabel,
                          cacheHit ? 'Cached' : null,
                          visibleModel ? `${t.chat.model}: ${visibleModel}` : null,
                          internalMetadata ? `${internalLabel}: ${internalMetadata.value}` : null,
                          tokenTotal ? `Tokens: ${tokenTotal}` : null,
                          latency ? `${t.chat.timeLabel}: ${latency}` : null,
                          sourceCount > 0 ? `${t.chat.citationsLabel}: ${sourceCount}` : null,
                        ].filter(Boolean);

                        if (metadataItems.length === 0) return null;
                        return (
                          <div className="mt-1 px-1 text-xs leading-5 text-muted-foreground">
                            {metadataItems.join(' · ')}
                          </div>
                        );
                      })()}

                      {msg.role === 'user' && !isEditingThisMessage && currentConversationId && (
                        <div className="mt-1 flex items-center gap-1 px-1">
                          <button
                            type="button"
                            onClick={() => void handleEditUserMessage(msg)}
                            disabled={isStreaming || isLoading}
                            className="rounded-lg p-1.5 text-muted-foreground transition hover:bg-muted hover:text-foreground disabled:cursor-not-allowed disabled:opacity-40 disabled:hover:bg-transparent disabled:hover:text-muted-foreground"
                            title={t.common?.edit || 'Chỉnh sửa'}
                          >
                            <Pencil className="h-3.5 w-3.5" />
                          </button>
                          <button
                            type="button"
                            onClick={() => void handleUserCopy(msg.id, msg.content)}
                            className="p-1.5 rounded-lg text-muted-foreground transition hover:bg-muted hover:text-foreground"
                            title={t.chat?.feedbackCopy || 'Sao chép'}
                          >
                            {userCopiedId === msg.id ? (
                              <Check className="h-3.5 w-3.5 text-green-600 animate-in zoom-in-50 duration-200" />
                            ) : (
                              <Copy className="h-3.5 w-3.5" />
                            )}
                          </button>
                        </div>
                      )}

                      {/* Feedback Buttons & Collapsible Citations - Below bubble */}
                      {msg.role === 'assistant' && (
                        <div className="flex items-center gap-2 mt-1 px-1 opacity-100 transition-opacity">
                          <FeedbackButtons
                            messageId={msg.id}
                            conversationId={currentConversationId!}
                            content={msg.content}
                            isStreaming={isStreaming && msg.status === 'pending'}
                          />
                          <SpeakerButton
                            content={msg.content}
                            disabled={isStreaming && msg.status === 'pending'}
                          />
                          <ToolEvidencePopover toolCalls={msg.toolCalls || msg.messageMetadata?.tool_calls} compact />
                          {(() => {
                            const normalized = normalizeCitations(msg.citations);
                            if (normalized.length === 0) return null;
                            const { parsedCitations, displayCitations } = getDisplayCitations(msg.content, normalized);
                            if (displayCitations.length === 0) return null;

                            return (
                              <CollapsibleCitations
                                citations={displayCitations}
                                label={parsedCitations.length > 0 ? t.chat.referenceDocs : t.chat.retrievedSources}
                                iconOnly={true}
                                onCitationClick={(index) => {
                                  const parsed = parsedCitations[index - 1];
                                  if (parsed) {
                                    setSelectedCitation(parsed);
                                    setModalCitations(displayCitations);
                                    return;
                                  }

                                  const citation = displayCitations[index - 1];
                                  if (citation) {
                                    const pageLabel = formatCitationPages(citation);
                                    setSelectedCitation({
                                      index,
                                      originalText: pageLabel
                                        ? `[${citation.document_title}, ${t.chat.pageLabel?.toLowerCase() || 'trang'} ${pageLabel}]`
                                        : `[${citation.document_title}]`,
                                      documentTitle: citation.document_title,
                                      pageNumber: validPageNumber(citation.page_number) ?? null,
                                      citationData: citation,
                                    });
                                    setModalCitations(displayCitations);
                                  }
                                }}
                              />
                            );
                          })()}
                        </div>
                      )}
                    </div>
                  </div>
                );
              })}
              <div ref={messagesEndRef} />
            </div>
          )}
        </div>

        {/* Input Area */}
        <div className="mt-3">
          {latestUserWithoutAssistant && (
            <div className="mb-2 flex items-center justify-between rounded-lg border border-yellow-500/30 bg-yellow-500/10 px-3 py-2 text-sm font-medium">
              <span className="text-yellow-700 dark:text-yellow-300">
                {t.chat.lastMessageNoAnswer || 'Tin nhắn cuối chưa có câu trả lời.'}
              </span>
              <button
                onClick={handleRetryLastUserMessage}
                className="inline-flex items-center gap-1 rounded-md border border-yellow-500/40 px-2.5 py-1 text-xs text-yellow-700 transition hover:bg-yellow-500/10 dark:text-yellow-300 font-semibold"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                {t.chat.resend || 'Gửi lại'}
              </button>
            </div>
          )}
          {/* Image preview */}
          {imageAttachment && (
            <div className="mb-2 flex items-start gap-2">
              <div className="relative inline-block">
                <img
                  src={imageAttachment.preview}
                  alt="Attachment preview"
                  className="h-16 w-16 rounded-lg object-cover border border-border"
                />
                <button
                  onClick={removeImageAttachment}
                  className="absolute -right-1.5 -top-1.5 rounded-full bg-destructive p-0.5 text-destructive-foreground shadow-md hover:bg-destructive/90"
                >
                  <svg className="h-3 w-3" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>
            </div>
          )}

          <div className="flex gap-2">
            {/* Hidden file input */}
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              onChange={handleImageSelect}
              className="hidden"
            />

            {/* Plus button with rich Popover */}
            <div className="relative" ref={uploadPopoverRef}>
              <button
                onClick={toggleUploadPopover}
                disabled={isLoading || Boolean(editingMessage)}
                className={`rounded-xl border border-border bg-background px-3 py-2 text-sm transition hover:bg-muted disabled:opacity-50 ${showUploadPopover ? 'border-primary bg-primary/5 text-primary' : ''
                  }`}
                title={t.chat?.plusTooltip || "Thêm tài liệu, ảnh hoặc tạo ảnh"}
              >
                <Plus className="h-4 w-4" />
              </button>

              {showUploadPopover && (
                <div className="absolute bottom-full left-0 z-50 mb-2 w-64 rounded-xl border border-border bg-background p-2 shadow-xl animate-in fade-in slide-in-from-bottom-2 duration-200">
                  {/* Upload Document / File */}
                  <button
                    onClick={() => {
                      setShowUploadPopover(false);
                      navigate('/knowledge');
                    }}
                    className="flex w-full items-start gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-semibold hover:bg-muted transition-colors text-foreground"
                  >
                    <FileText className="h-5 w-5 text-sky-500 flex-shrink-0 mt-0.5" />
                    <div className="flex flex-col">
                      <span>{t.chat?.plusFileTitle || "Học liệu"}</span>
                      <span className="text-xs text-muted-foreground font-normal mt-0.5">{t.chat?.plusFileDesc || "Tải lên kho tri thức học tập"}</span>
                    </div>
                  </button>

                  {/* Upload Image */}
                  <button
                    onClick={() => {
                      setShowUploadPopover(false);
                      fileInputRef.current?.click();
                    }}
                    className="flex w-full items-start gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-semibold hover:bg-muted transition-colors text-foreground"
                  >
                    <ImageIcon className="h-5 w-5 text-emerald-500 flex-shrink-0 mt-0.5" />
                    <div className="flex flex-col">
                      <span>{t.chat?.plusImageTitle || "Hình ảnh (Image)"}</span>
                      <span className="text-xs text-muted-foreground font-normal mt-0.5">{t.chat?.plusImageDesc || "Tải ảnh lên để phân tích"}</span>
                    </div>
                  </button>

                  <div className="my-1 border-t border-border" />

                  {/* Image Generation Toggle */}
                  <button
                    onClick={() => {
                      setIsImageGenMode(!isImageGenMode);
                      setShowUploadPopover(false);
                    }}
                    className={`flex w-full items-start gap-3 rounded-lg px-3 py-2.5 text-left text-sm font-semibold hover:bg-muted transition-colors ${isImageGenMode ? 'bg-primary/10 text-primary' : 'text-foreground'
                      }`}
                  >
                    <Sparkles className={`h-5 w-5 flex-shrink-0 mt-0.5 ${isImageGenMode ? 'text-primary animate-pulse' : 'text-violet-500'}`} />
                    <div className="flex flex-col">
                      <span>{t.chat?.plusImageGenTitle || "Chế độ tạo ảnh"}</span>
                      <span className="text-xs text-muted-foreground font-normal mt-0.5">
                        {isImageGenMode ? (t.chat?.plusImageGenActive || "Đang bật") : (t.chat?.plusImageGenInactive || "Bấm để bật tạo ảnh")}
                      </span>
                    </div>
                  </button>
                </div>
              )}
            </div>

            {/* Voice input button */}
            <VoiceMicButton
              onTranscript={(text) => {
                const finalVal = preVoiceInputRef.current ? `${preVoiceInputRef.current} ${text}` : text;
                setInput(finalVal);
                preVoiceInputRef.current = finalVal;
              }}
              onInterimTranscript={(text) => {
                setInput(preVoiceInputRef.current ? `${preVoiceInputRef.current} ${text}` : text);
              }}
              disabled={isLoading || isStreaming}
            />

            <input
              type="text"
              value={input}
              onChange={(e) => {
                setInput(e.target.value);
                preVoiceInputRef.current = e.target.value;
              }}
              onKeyDown={(e) => e.key === 'Enter' && !e.shiftKey && handleSend()}
              placeholder={imageAttachment ? (t.chat?.askAboutImage || 'Ask about this image...') : (t.chat?.placeholder || 'Ask a question...')}
              disabled={isLoading}
              className="min-w-0 flex-1 rounded-xl border border-border bg-background px-3 py-2 text-sm focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20 disabled:opacity-50"
            />
            <button
              onClick={() => {
                if (isStreaming) {
                  stopGeneration();
                  return;
                }
                void handleSend();
              }}
              disabled={!isStreaming && (isLoading || !input.trim())}
              className={`rounded-xl px-5 py-2 text-sm font-semibold transition disabled:opacity-50 ${isStreaming
                ? 'bg-destructive text-destructive-foreground hover:bg-destructive/90'
                : 'bg-primary text-primary-foreground hover:bg-primary/90'
                }`}
            >
              {isStreaming ? (
                <Square className="h-4 w-4" />
              ) : isLoading ? (
                <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z" />
                </svg>
              ) : (
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
                </svg>
              )}
            </button>
          </div>
        </div>
      </div>

      {/* Search Panel - Right side (mutually exclusive with Memory) */}
      <ChatSidePanel mobile={isMobile} open={mobileDetailsOpen} onOpenChange={setMobileDetailsOpen}
        title={showSearchPanel ? t.common.search : showImageGallery ? t.chat.imageGallery : t.chat.memory}>
      {
        showSearchPanel && selectedWorkspaceId && (
          <div className="w-1/4 min-w-[180px] max-w-[260px] flex flex-col rounded-xl border border-border bg-card overflow-hidden h-full">
            <ProgressiveSearchUI
              workspaceId={selectedWorkspaceId}
              onClose={() => { setShowSearchPanel(false); setMobileDetailsOpen(false); }}
              onSelectConversation={handleSelectConversation}
              currentConversationId={currentConversationId}
            />
          </div>
        )
      }

      {/* Memory Sidebar - Right side */}
      {
        showMemorySidebar && selectedWorkspaceId && user && (
          <MemorySidebar
            workspaceId={selectedWorkspaceId}
            entityId={user.id}
            currentQuery={lastSentQuery} // Pass the last sent query
            onClose={() => { setShowMemorySidebar(false); setMobileDetailsOpen(false); }}
            className="h-full"
          />
        )
      }

      {/* Image Gallery Panel - Right side */}
      {
        showImageGallery && selectedWorkspaceId && (
          <div className="w-1/4 min-w-[180px] max-w-[260px] flex flex-col rounded-xl border border-border bg-card/50 overflow-hidden h-full">
            {/* Header */}
            <div className="p-3 border-b border-border bg-muted/30 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <ImageIcon className="w-4 h-4 text-primary" />
                <h3 className="text-sm font-bold">{t.chat?.imageGallery || 'Thư viện ảnh'}</h3>
              </div>
              <button
                onClick={() => { setShowImageGallery(false); setMobileDetailsOpen(false); }}
                className="p-1.5 hover:bg-muted rounded-lg transition-colors text-muted-foreground"
                title={t.common?.close || 'Đóng'}
              >
                <svg className="w-3.5 h-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </button>
            </div>
            {/* Content */}
            <div className="flex-1 overflow-y-auto p-2 pr-1.5 space-y-2 chat-scrollbar">
              {galleryImages && galleryImages.length > 0 ? (
                galleryImages.map((item, idx) => (
                  <div key={idx} className="group relative overflow-hidden rounded-lg border border-border bg-card/50 p-1.5 transition hover:shadow-md hover:border-primary/40 cursor-pointer"
                    title={`${t.common?.view || 'Xem'} ${item.conversation_title}`}
                  >
                    <img
                      src={item.url}
                      alt="Gallery item"
                      className="w-full h-28 object-cover rounded hover:opacity-80 transition-opacity"
                      onClick={(e) => {
                        e.stopPropagation();
                        setLightboxUrl(item.url);
                      }}
                    />
                    <div className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity">
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          if (currentConversationId === item.conversation_id) {
                            // Already in the same conversation, scroll and highlight immediately
                            const el = document.getElementById(`message-${item.message_id}`);
                            if (el) {
                              el.scrollIntoView({ behavior: 'smooth', block: 'center' });
                              el.classList.add('animate-pulse', 'bg-primary/10', 'rounded-2xl', 'p-2', 'border', 'border-primary/20');
                              setTimeout(() => {
                                el.classList.remove('animate-pulse', 'bg-primary/10', 'p-2', 'border', 'border-primary/20');
                              }, 3000);
                            }
                          } else {
                            // Different conversation, set localStorage fallback and select conversation
                            if (item.message_id) {
                              localStorage.setItem('scrollToMessageId', item.message_id);
                            }
                            handleSelectConversation(item.conversation_id);
                          }
                        }}
                        className="p-1 rounded bg-black/50 hover:bg-black/70 text-white text-xs"
                        title={t.chat?.goToConversation || 'Đi tới cuộc trò chuyện'}
                      >
                        <MessageSquare className="w-3 h-3" />
                      </button>
                    </div>
                    <div className="mt-1 flex flex-col gap-0.5">
                      <span className="text-xs font-medium text-muted-foreground truncate">
                        {item.conversation_title}
                      </span>
                      <span className="text-[11px] text-muted-foreground/80 self-end">
                        {new Date(item.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} · {new Date(item.created_at).toLocaleDateString([], { month: 'short', day: 'numeric' })}
                      </span>
                    </div>
                  </div>
                ))
              ) : (
                <div className="flex flex-col items-center justify-center py-12 text-muted-foreground/80">
                  <ImageIcon className="w-8 h-8 opacity-40 mb-2" />
                  <p className="text-sm">{t.chat?.noImages || 'Không có hình ảnh nào'}</p>
                </div>
              )}
            </div>
          </div>
        )
      }
      </ChatSidePanel>
      {/* Floating Chat Bubble is now rendered globally in App.tsx via FloatingChatBubble component */}

      <CitationModal
        isOpen={!!selectedCitation}
        onClose={() => setSelectedCitation(null)}
        citation={selectedCitation}
        allCitations={modalCitations}
      />

      {/* Image Lightbox */}
      <ImageLightbox
        isOpen={!!lightboxUrl}
        imageUrl={lightboxUrl || ''}
        onClose={() => setLightboxUrl(null)}
      />

      <AlertDialog open={bulkConversationDeleteOpen} onOpenChange={setBulkConversationDeleteOpen}>
        <AlertDialogContent className="max-w-sm">
          <AlertDialogHeader>
            <AlertDialogTitle>{t.common?.bulkDeleteTitle || 'Delete selected items?'}</AlertDialogTitle>
            <AlertDialogDescription>
              {t.chat?.bulkDeleteDescription || 'The selected conversations and their message history will be deleted.'}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={bulkDeletingConversations}>{t.common?.cancel || 'Cancel'}</AlertDialogCancel>
            <AlertDialogAction
              onClick={(event) => {
                event.preventDefault();
                void confirmBulkDeleteConversations();
              }}
              disabled={selectedConversationIds.size === 0 || bulkDeletingConversations}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {bulkDeletingConversations ? (t.common?.deleting || 'Deleting...') : `${t.common?.delete || 'Delete'} ${selectedConversationIds.size}`}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div >
  );
}
