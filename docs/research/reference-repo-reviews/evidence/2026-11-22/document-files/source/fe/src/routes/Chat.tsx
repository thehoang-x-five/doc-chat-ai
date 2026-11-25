import { startTransition, useState, useEffect, useLayoutEffect, useRef, useMemo, useCallback } from 'react';
import { createPortal } from 'react-dom';
import { useQuery } from '@tanstack/react-query';
import { ChatComposer } from '@/components/deeptutor/ChatComposer';
import { ChatAgentPicker } from '@/components/agents/ChatAgentPicker';
import { AgentGroupPanel } from '@/components/agents/AgentGroupPanel';
import { AgentProfilePanel, type AgentProfileView } from '@/components/agents/AgentProfilePanel';
import { AgentAvatar } from '@/components/agents/AgentAvatar';
import { AgentReplies } from '@/components/agents/AgentReplies';
import { AgentFileDownload } from '@/components/agents/AgentFileDownload';
import { DocumentFileLinks } from '@/components/chat/DocumentExportMenu';
import { partitionAgentFiles } from '@/lib/agentFiles';
import { AgentReplyMetadata } from '@/components/agents/AgentReplyMetadata';
import { GroupThinking } from '@/components/agents/GroupThinking';
import { activeGroupAgents } from '@/lib/agentActivity';
import { AgentRuntimeMenu } from '@/components/agents/AgentRuntimeMenu';
import { readAgentTarget, writeAgentTarget } from '@/lib/agentTargetStorage';
import { AGENT_DIRECTORY_CHANGED, agentsApi, type AgentDefinition, type AgentGroup } from '@/lib/agentsApi';
import { SourceExplorer } from '@/components/workspace/SourceExplorer';
import { Popover, PopoverTrigger, PopoverContent } from '@/components/ui/popover';
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogFooter, AlertDialogHeader, AlertDialogTitle } from '@/components/ui/alert-dialog';
import { useIsMobile } from '@/hooks/use-mobile';
import { ChatSidePanel } from '@/components/chat/ChatSidePanel';
import { useLocation, useNavigate, useOutletContext } from 'react-router-dom';
import { useI18n } from '@/lib/i18n';
import { useAuthStore } from '@/lib/authStore';
import { apiClient, ApiRequestError, type AIModel, type Citation, type Workspace, type Conversation, type ChatStreamOptions, type ChatRuntimeMetadata, type ChatQualityWarning, type StudyToolCall, type WorkspaceImage } from '@/lib/api';
import { getDisplayModels, getModelDisplayName, getSelectedModel, getSelectedModelName } from '@/lib/modelDisplay';
import { useMessages } from '@/lib/hooks/useMessages';
import { isResourceUnavailable } from '@/lib/resourceAccess';
import { RefreshCw } from 'lucide-react';
import { useConversations } from '@/lib/hooks/useConversations';
import { CONVERSATIONS_REMOVED_EVENT } from '@/lib/hooks/useConversationActions';
import { invalidateToolSideEffects, queryClient, QUERY_KEYS } from '@/lib/queryClient';
import { MemorySidebar } from '@/components/memori/MemorySidebar';
import { NotebookSidebar, type NotebookDraftRequest } from '@/components/notebook/NotebookSidebar';
import { NOTEBOOK_DRAFT_MAX_BYTES } from '@/lib/notebookChatDraft';
import { ProgressiveSearchUI } from '@/components/search/ProgressiveSearchUI';
import { CompletedAnswerActions } from '@/components/chat/CompletedAnswerActions';
import { answerActionsReady, peerAnswerActionsReady } from '@/lib/answerActions';
import { VoiceMicButton } from '@/components/chat/VoiceMicButton';
import { CitationModal } from '@/components/chat/CitationModal';
import { CollapsibleCitations } from '@/components/chat/CollapsibleCitations';
import { MessageContent } from '@/components/chat/MessageContent';
import { StudyRunStatusCard } from '@/components/study/StudyRunStatusCard';
import { ToolEvidencePopover } from '@/components/chat/ToolEvidencePopover';
import { LearningDecisionCard } from '@/components/chat/LearningDecisionCard';
import { formatCitationPages, normalizeCitations, parseCitations, type Citation as NormalizedCitation, type ParsedCitation } from '@/utils/citationParser';
import { globalAbortControllers, useChatStore } from '@/stores/chatStore';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import { sourceIds } from '@/lib/workspaceModel';
import { composerMediaAllowed, editableImageAttachment, type SurfaceCapabilityCatalog } from '@/lib/surfaceCapabilities';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import { Settings2, Users, BookOpen, Brain, GraduationCap, NotebookPen, Lightbulb, SquareRadical, Map as MapIcon, Search } from 'lucide-react';
import { ImageLightbox } from '@/components/common/ImageLightbox';
import { Square, RotateCcw, Pencil, Check, X, Copy, MessageSquare, ChevronDown, Image as ImageIcon, Plus, FileText, Sparkles, ListChecks, ArrowUp } from 'lucide-react';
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


export default function Chat() {
  const { t, language } = useI18n();
  const workspace = useWorkspace();
  const { pushToast } = useOutletContext<AppOutletContext>();
  const { user } = useAuthStore();
  const navigate = useNavigate();
  const location = useLocation();
  const viewportMobile = useIsMobile();
  const [compactLayout, setCompactLayout] = useState(false);
  const isMobile = useIsMobile(1100);
  const [sourcesOpen, setSourcesOpen] = useState(false);
  const [mobileDetailsOpen, setMobileDetailsOpen] = useState(false);
  const layoutRef = useRef<HTMLDivElement>(null);
  const [layoutHeight, setLayoutHeight] = useState<number>();
  const [composerOptionsHost, setComposerOptionsHost] = useState<HTMLDivElement | null>(null);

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
  const [chatUiWorkspaceId, setChatUiWorkspaceId] = useState(initialWorkspaceId);
  const [isImageGenMode, setIsImageGenMode] = useState(Boolean(initialUi.isImageGenMode));
  const [showAgentGroup, setShowAgentGroup] = useState(false);
  const [showAgentProfile, setShowAgentProfile] = useState(false);
  const [agentProfileView, setAgentProfileView] = useState<AgentProfileView>('configure');
  const [agentMemoryRequest, setAgentMemoryRequest] = useState<string | null>(null);
  const [agentProfileDirty, setAgentProfileDirty] = useState(false);
  const [pendingPanelAction, setPendingPanelAction] = useState<{ scope: string; run: () => void } | null>(null);
  const [groupMemoryRequest, setGroupMemoryRequest] = useState<string | null>(null);
  const [showUploadPopover, setShowUploadPopover] = useState(false);
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [selectedWorkspaceId, setSelectedWorkspaceId] = useState<string | null>(null);
  const [showModelSelector, setShowModelSelector] = useState(false);
  const [imageAttachment, setImageAttachment] = useState<ImageAttachment | null>(null);
  const [showMemorySidebar, setShowMemorySidebar] = useState(initialUi.showMemorySidebar ?? true);
  const [showNotebookSidebar, setShowNotebookSidebar] = useState(false);
  const [notebookDraftRequest, setNotebookDraftRequest] = useState<(NotebookDraftRequest & { workspaceId: string; entityId: string }) | null>(null);
  const restoringChatUiRef = useRef(false);
  const [showSearchPanel, setShowSearchPanel] = useState(false); // New state for search panel
  const [showImageGallery, setShowImageGallery] = useState(false);
  const [galleryImages, setGalleryImages] = useState<WorkspaceImage[]>([]);
  const [lightboxUrl, setLightboxUrl] = useState<string | null>(null);
  const [lastSentQuery, setLastSentQuery] = useState<string>('');
  const [selectedCitation, setSelectedCitation] = useState<ParsedCitation | null>(null);
  const [modalCitations, setModalCitations] = useState<NormalizedCitation[]>([]);
  const [editingMessage, setEditingMessage] = useState<{ id: string; content: string } | null>(null);
  const [userCopiedId, setUserCopiedId] = useState<string | null>(null);
  const [viewingArchived, setViewingArchived] = useState(false);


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

  // Conversation management (using hook)
  const {
    conversations,
    isLoading: loadingConversations,
    createConversation,
  } = useConversations(selectedWorkspaceId, viewingArchived);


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
  const { setActiveConversationId } = workspace;
  const agentScope = `${user?.id || ''}:${selectedWorkspaceId || ''}`;
  const [agentTarget, setAgentTarget] = useState<{ scope: string; conversationId: string | null; agent: AgentDefinition | null } | null>(null);
  const selectedAgent = agentTarget?.scope === agentScope && agentTarget.conversationId === currentConversationId ? agentTarget.agent : null;
  const agentSelectionScope = `${agentScope}:${currentConversationId || 'new'}`;
  useEffect(() => { setShowAgentProfile(false); setMobileDetailsOpen(false); setAgentProfileDirty(false); setPendingPanelAction(null); }, [agentSelectionScope, selectedAgent?.id]);
  const runControlKey = ['agent-run-control', agentScope, currentConversationId];
  const runControlQuery = useQuery({ queryKey: runControlKey,
    queryFn: () => apiClient.listConversationAgentRuns(currentConversationId!),
    enabled: Boolean(user && selectedWorkspaceId && currentConversationId
      && workspace.workspaceId === selectedWorkspaceId && location.pathname === '/chat'),
    retry: false, refetchOnMount: 'always', refetchIntervalInBackground: false,
    refetchInterval: query => query.state.data?.some(run => run.status === 'running') ? 2000 : false,
  });
  const visibleRuns = isResourceUnavailable(runControlQuery.error) ? [] : runControlQuery.data || [];
  const unfinishedRun = visibleRuns[0]?.response_message_id ? undefined : visibleRuns[0];
  const [stoppingRun, setStoppingRun] = useState<string | null>(null);
  const [stopError, setStopError] = useState<{ scope: string; text: string } | null>(null);
  const liveAgentRuns = useRef(new Map<string, string>());
  const activeChatScope = useRef(agentSelectionScope);
  activeChatScope.current = agentSelectionScope;
  useEffect(() => { liveAgentRuns.current.clear(); setStopError(null); setStoppingRun(null); }, [agentScope]);
  const [pendingAgentScope, setPendingAgentScope] = useState<string | null>(null);
  const [restoringAgentScope, setRestoringAgentScope] = useState<string | null>(null);
  const selectingAgent = pendingAgentScope === agentSelectionScope || restoringAgentScope === agentSelectionScope;
  const [agentLinkError, setAgentLinkError] = useState('');
  useEffect(() => { setAgentLinkError(''); }, [agentScope, currentConversationId]);
  useEffect(() => {
    const params = new URLSearchParams(location.search);
    if (!selectedWorkspaceId || !currentConversationId || workspace.workspaceId !== selectedWorkspaceId) { setRestoringAgentScope(null); return; }
    const linkedId = params.get('agent_id');
    const cached = readAgentTarget(sessionStorage, agentScope, currentConversationId);
    const id = linkedId || cached?.id;
    if (!id || (linkedId && (params.get('workspace_id') !== selectedWorkspaceId || params.get('conversation_id') !== currentConversationId))) { setRestoringAgentScope(null); return; }
    if (!linkedId && selectedAgent?.id === cached?.id && selectedAgent?.current_revision === cached?.revision) { setRestoringAgentScope(null); return; }
    const revision = linkedId ? Number(params.get('agent_revision')) : cached!.revision;
    let active = true;
    setRestoringAgentScope(agentSelectionScope);
    setAgentLinkError('');
    void (async () => {
      const agent = await agentsApi.get(selectedWorkspaceId!, id);
      const joined = await agentsApi.members(selectedWorkspaceId!, currentConversationId!);
      if (agent.current_revision !== revision || agent.status !== 'enabled' || !joined.items.some(item => item.agent_id === id && item.status === 'active')) throw new Error(language === 'vi' ? 'Agent đã thay đổi hoặc không còn trong hội thoại. Chọn lại Agent.' : 'Agent changed or is no longer a member. Select it again.');
      if (!active) return;
      setRestoringAgentScope(null);
      setAgentTarget({ scope: agentScope, conversationId: currentConversationId, agent });
      writeAgentTarget(sessionStorage, agentScope, currentConversationId, agent);
      if (linkedId) {
        params.delete('agent_id'); params.delete('agent_revision');
        navigate(`/chat?${params}`, { replace: true });
      }
    })().catch(cause => {
      if (active) {
        writeAgentTarget(sessionStorage, agentScope, currentConversationId, null);
        setAgentTarget(null);
        setAgentLinkError(cause instanceof Error ? cause.message : String(cause));
      }
    }).finally(() => { if (active) setRestoringAgentScope(old => old === agentSelectionScope ? null : old); });
    return () => { active = false; };
  }, [location.search, selectedWorkspaceId, currentConversationId, agentScope, language, navigate, workspace.workspaceId, agentSelectionScope, selectedAgent?.id, selectedAgent?.current_revision]);
  const {
    messages: rawMessages,
    isLoading: isMessageLoading,
    error: messagesError,
    refetch: retryMessages,
    setMessages: setCachedMessages,
    addOptimisticMessage,
    updateMessage: updateCachedMessage,
    clearMessages
  } = useMessages(currentConversationId);
  const groupQueryKey = ['agent-group', agentScope, currentConversationId];
  const groupQuery = useQuery({ queryKey: groupQueryKey,
    queryFn: () => agentsApi.group(selectedWorkspaceId!, currentConversationId!),
    enabled: Boolean(user && selectedWorkspaceId && currentConversationId && workspace.workspaceId === selectedWorkspaceId), retry: false });
  const currentGroup = isResourceUnavailable(groupQuery.error) || isResourceUnavailable(messagesError) ? undefined : groupQuery.data;
  const groupEnabled = Boolean(currentGroup?.config.enabled);
  const hasAgentGroup = Boolean(currentGroup?.revision);
  const chatContextLoading = selectingAgent || (Boolean(currentConversationId) && groupQuery.isPending);
  const chatContextAvailable = !selectingAgent && (!currentConversationId || Boolean(currentGroup));
  const isPersonalChat = chatContextAvailable && !hasAgentGroup && !selectedAgent;
  const surfaceCatalog = useQuery({
    queryKey: ['ai-surface-capabilities', agentScope, currentConversationId],
    queryFn: () => apiClient.request<SurfaceCapabilityCatalog>('/api/v1/chat/capabilities', {}, true),
    enabled: Boolean((showUploadPopover || imageAttachment || isImageGenMode) && user && selectedWorkspaceId && chatContextAvailable),
    retry: false, staleTime: 60000,
  });
  const composerSurface = !chatContextAvailable ? null : hasAgentGroup ? 'group' : selectedAgent ? 'agent' : 'chat';
  const coordinatorId = currentGroup?.config.coordinator_id;
  const coordinatorMediaQuery = useQuery({
    queryKey: ['agent-media-recipient', agentScope, currentConversationId, coordinatorId, currentGroup?.revision],
    queryFn: () => agentsApi.get(selectedWorkspaceId!, coordinatorId!),
    enabled: Boolean(!selectedAgent && hasAgentGroup && coordinatorId && user && selectedWorkspaceId && chatContextAvailable
      && (showUploadPopover || imageAttachment || isImageGenMode)), retry: false, staleTime: 15000,
  });
  const mediaRecipient = selectedAgent || (!coordinatorMediaQuery.isError
    && coordinatorMediaQuery.data?.id === coordinatorId ? coordinatorMediaQuery.data : null);
  const recipientGrants = mediaRecipient?.status === 'enabled' ? mediaRecipient.config.tool_ids : undefined;
  const imageInputConnected = !surfaceCatalog.isError && composerMediaAllowed(surfaceCatalog.data, composerSurface, 'vision', recipientGrants);
  const imageGenerationConnected = !surfaceCatalog.isError && composerMediaAllowed(surfaceCatalog.data, composerSurface, 'image_generation', recipientGrants);
  const mediaUnavailableTitle = !chatContextAvailable || surfaceCatalog.isPending
    || (hasAgentGroup && !selectedAgent && coordinatorMediaQuery.isPending)
    ? (language === 'vi' ? 'Đang kiểm tra khả năng xử lý ảnh' : 'Checking image support')
    : surfaceCatalog.isError
      ? (language === 'vi' ? 'Chưa tải được khả năng xử lý ảnh. Mở lại menu để thử.' : 'Image support could not be loaded. Reopen the menu to retry.')
      : (composerSurface === 'agent' || composerSurface === 'group')
        ? (language === 'vi' ? 'Agent nhận yêu cầu chưa được cấp quyền xử lý ảnh này.' : 'The recipient Agent has not been granted this image action.')
        : (language === 'vi' ? 'Xử lý ảnh chưa được nối với luồng này' : 'Images are not connected to this turn type');
  const memoryTitle = selectedAgent ? (language === 'vi' ? 'Bộ nhớ Agent' : 'Agent memory') : t.chat.memory;
  const imagesTitle = language === 'vi' ? 'Ảnh trong workspace' : 'Workspace images';
  const searchTitle = language === 'vi' ? 'Tìm trong workspace' : 'Search workspace';
  const notebookTitle = language === 'vi' ? 'Sổ tay cá nhân' : 'Personal notebook';
  useEffect(() => {
    if (!showMemorySidebar || chatContextLoading || (!hasAgentGroup && !selectedAgent)) return;
    // Do not carry the personal-memory pane into a different conversation context.
    setShowMemorySidebar(false);
    setMobileDetailsOpen(false);
  }, [hasAgentGroup, selectedAgent, showMemorySidebar, chatContextLoading]);
  useEffect(() => {
    if (!selectedWorkspaceId || !currentConversationId) return;
    const refresh = () => { void queryClient.invalidateQueries({ queryKey: ['agent-group', agentScope, currentConversationId] }); };
    if (location.pathname === '/chat') refresh();
    window.addEventListener(AGENT_DIRECTORY_CHANGED, refresh);
    return () => window.removeEventListener(AGENT_DIRECTORY_CHANGED, refresh);
  }, [location.pathname, selectedWorkspaceId, currentConversationId, agentScope]);
  useEffect(() => {
    if (showAgentGroup && !hasAgentGroup && !groupQuery.isPending) {
      setShowAgentGroup(false);
      setMobileDetailsOpen(false);
    }
  }, [showAgentGroup, hasAgentGroup, groupQuery.isPending]);
  const [dismissedMention, setDismissedMention] = useState<string | null>(null);
  const mentionMatch = /(?:^|\s)@([^@\n]*)$/.exec(input);
  const sendAdmission = useRef(false);
  const currentAgentScope = useRef(agentScope);
  currentAgentScope.current = agentScope;
  useEffect(() => {
    if (selectedWorkspaceId === workspace.workspaceId) setActiveConversationId(currentConversationId);
  }, [currentConversationId, selectedWorkspaceId, workspace.workspaceId, setActiveConversationId]);
  const consumedDraft = useRef('');
  useEffect(() => {
    const params = new URLSearchParams(location.search);
    const draft = params.get('draft');
    if (!draft || consumedDraft.current === draft || params.get('workspace_id') !== workspace.workspaceId || selectedWorkspaceId !== workspace.workspaceId) return;
    consumedDraft.current = draft;
    localStorage.removeItem(getLastConversationKey(selectedWorkspaceId!));
    setCurrentConversationId(null);
    setViewingArchived(false);
    setInput('');
    preVoiceInputRef.current = '';
    setImageAttachment(null);
    setEditingMessage(null);
    navigate('/chat', { replace: true });
  }, [location.search, selectedWorkspaceId, workspace.workspaceId, navigate]);

  useEffect(() => {
    if (!selectedWorkspaceId) return;
    const snapshot = loadChatUiSnapshot(selectedWorkspaceId);
    restoringChatUiRef.current = true;
    setInput(snapshot.input || '');
    setSelectedModel(snapshot.selectedModel || 'auto');
    setIsImageGenMode(Boolean(snapshot.isImageGenMode));
    setShowAgentGroup(false);
    setShowMemorySidebar(snapshot.showMemorySidebar ?? true);
    setChatUiWorkspaceId(selectedWorkspaceId);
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
      showMemorySidebar,
    };
    sessionStorage.setItem(getChatUiKey(selectedWorkspaceId), JSON.stringify(snapshot));
  }, [
    input,
    isImageGenMode,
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

  // Cast raw messages to ChatMessage[] (types are compatible)
  const messages = rawMessages as ChatMessage[];
  const selectedDisplayModel = selectedModel === 'auto' ? 'auto' : selectedModel;
  const currentStreamContent = currentConversationId ? streamsMap[currentConversationId] || '' : '';
  const displayedMessages = useMemo(() => {
    if (isResourceUnavailable(messagesError)) return [];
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
  }, [currentConversationId, currentStreamContent, messages, messagesError, selectedDisplayModel, sendingMap]);

  const isCurrentLoading = currentConversationId
    ? isMessageLoading || Boolean(localLoadingMap[currentConversationId]) || Boolean(sendingMap[currentConversationId])
    : false;
  const isLoading = isCurrentLoading;
  const mentionQuery = !isLoading && location.pathname === '/chat' && dismissedMention !== input ? mentionMatch?.[1] ?? null : null;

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
  const uploadPopoverRef = useRef<HTMLDivElement>(null);

  // Global click outside listener to close all dropdowns/popovers
  useEffect(() => {
    const handleOutsideClick = (e: MouseEvent) => {
      const target = e.target as HTMLElement;

      // Close upload popover if click is outside
      if (showUploadPopover && uploadPopoverRef.current && !uploadPopoverRef.current.contains(target)) {
        setShowUploadPopover(false);
      }
    };

    document.addEventListener('mousedown', handleOutsideClick);
    return () => document.removeEventListener('mousedown', handleOutsideClick);
  }, [showUploadPopover]);

  useEffect(() => {
    setSourcesOpen(false);
    setShowUploadPopover(false);
    setShowModelSelector(false);
  }, [location.pathname, workspace.workspaceId]);

  // Close all dropdowns helper
  const closeAllDropdowns = () => {
    setSourcesOpen(false);
    setShowModelSelector(false);
    setShowUploadPopover(false);
  };

  // Reset selected model when toggling image generation mode
  useEffect(() => {
    setSelectedModel('auto');
  }, [isImageGenMode]);

  // Toggle dropdown with mutual exclusion


  const toggleUploadPopover = () => {
    const newState = !showUploadPopover;
    closeAllDropdowns();
    setShowUploadPopover(newState);
  };

  // ... (rest of the file until rendering)


  // Load initial data
  useEffect(() => queryClient.getQueryCache().subscribe(event => {
    if (event.query.queryKey[0] !== 'ai-models') return;
    const fresh = event.query.state.data as AIModel[] | undefined;
    if (fresh) { setModels(fresh); setModelsLoaded(true); }
  }), []);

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
      } else {
        setWorkspaces([]);
        setSelectedWorkspaceId(null);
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
      const changedWorkspace = localStorage.getItem('currentWorkspaceId') !== workspaceId;
      localStorage.setItem('currentWorkspaceId', workspaceId);
      localStorage.setItem(getLastConversationKey(workspaceId), conversationId);
      if (changedWorkspace) window.dispatchEvent(new CustomEvent(WORKSPACE_CHANGED_EVENT, { detail: { workspaceId } }));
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

  const stopGeneration = async () => {
    if (!currentConversationId) return;
    const conversationId = currentConversationId;
    const startedScope = agentSelectionScope;
    const transport = globalAbortControllers.get(conversationId);
    const generation = sessionGeneration();
    if (stoppingRun === conversationId) return;
    setStoppingRun(conversationId);
    setStopError(null);
    try {
      // Independent runs need a server acknowledgement before transport abort.
      // Ordinary Chat retains its local transport Stop.
      let runId = liveAgentRuns.current.get(conversationId)
        || ((!isStreaming || selectedAgent || groupEnabled)
          ? visibleRuns.find(run => run.status === 'running')?.id : undefined);
      if (!runId && (selectedAgent || groupEnabled)) {
        const runs = await apiClient.listConversationAgentRuns(conversationId);
        if (!isCurrentSession(generation)) return;
        queryClient.setQueryData(['agent-run-control', agentScope, conversationId], runs);
        runId = runs.find(run => run.status === 'running')?.id;
        // Before root admission (including image turns), Stop cancels this
        // request's transport. Disconnect cancels the server stream task.
        // There is no independent root to acknowledge or a reason to retry Send.
      }
      if (runId) {
        try { await apiClient.stopAgentRun(runId); }
        catch (cause) {
          if (!(cause instanceof ApiRequestError) || cause.status !== 409) throw cause;
          const runs = await apiClient.listConversationAgentRuns(conversationId);
          if (!isCurrentSession(generation)) return;
          const finished = runs.find(run => run.id === runId);
          if (!finished || !['completed', 'refused', 'failed', 'cancelled'].includes(finished.status)) throw cause;
          // Completion won the race; reload its saved answer rather than show
          // an unconfirmed Stop error or attempt to cancel a newer turn.
          queryClient.setQueryData(['agent-run-control', agentScope, conversationId], runs);
          void queryClient.invalidateQueries({ queryKey: QUERY_KEYS.messages(conversationId) });
        }
      }
      if (!isCurrentSession(generation)) return;
      liveAgentRuns.current.delete(conversationId);
      void queryClient.invalidateQueries({ queryKey: ['agent-run-control', agentScope, conversationId] });
    } catch {
      if (isCurrentSession(generation)) setStopError({ scope: startedScope,
        text: language === 'vi' ? 'Chưa xác nhận được lệnh dừng. Hãy thử lại.' : 'Stop was not confirmed. Please retry.' });
      return;
    } finally {
      if (isCurrentSession(generation)) setStoppingRun(value => value === conversationId ? null : value);
    }
    const stillActive = activeChatScope.current === startedScope;
    const stoppedContent = (stillActive ? currentStreamedContentRef.current : '') || (t.chat?.stoppedGenerating || '(Đã dừng tạo phản hồi)');

    transport?.abort();
    if (globalAbortControllers.get(conversationId) === transport) globalAbortControllers.delete(conversationId);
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
    if (stillActive) {
      currentStreamedContentRef.current = '';
      setIsLoading(false);
    }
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
    const previousImage = message.attachedImage || (currentConversationId
      ? sessionStorage.getItem(`msg_img_${currentConversationId}_${message.content}`) || undefined : undefined);
    setImageAttachment(editableImageAttachment(previousImage));
  };

  const cancelEditingMessage = () => {
    setEditingMessage(null);
    setImageAttachment(null);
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
    overrideEditTarget?: { id: string; content: string } | null,
    overrideResearchId?: string
  ) => {
    const requestGeneration = sessionGeneration();
    const currentInput = (overrideInput ?? input).trim();
    if (!currentInput || isLoading || selectingAgent || sendAdmission.current || isResourceUnavailable(messagesError) || !selectedWorkspaceId || workspace.workspaceId !== selectedWorkspaceId) return;

    const editTarget = overrideEditTarget === undefined ? editingMessage : overrideEditTarget;
    const isRegenerating = Boolean(
      editTarget &&
      currentConversationId &&
      UUID_PATTERN.test(editTarget.id)
    );
    const selectedDocumentIds = sourceIds(workspace.selection);
    if (new URLSearchParams(location.search).has('agent_id')) {
      pushToast({ type: 'info', message: agentLinkError || (language === 'vi' ? 'Đang xác nhận Agent cho hội thoại…' : 'Verifying the conversation Agent…') });
      return;
    }
    if (agentLinkError) { pushToast({ type: 'info', message: agentLinkError }); return; }
    const targetAgent = selectedAgent;
    const cachedTarget = currentConversationId ? readAgentTarget(sessionStorage, agentScope, currentConversationId) : null;
    if (cachedTarget && targetAgent?.id !== cachedTarget.id) {
      pushToast({ type: 'info', message: language === 'vi' ? 'Đang xác nhận Agent cho hội thoại…' : 'Verifying the conversation Agent…' });
      return;
    }
    if ((imageAttachment && !imageInputConnected) || (isImageGenMode && !imageGenerationConnected)) {
      pushToast({ type: 'info', message: mediaUnavailableTitle });
      return;
    }
    if (selectedDocumentIds?.length === 0) {
      pushToast({
        type: 'info',
        message: language === 'vi' ? 'Chọn ít nhất một học liệu trước khi gửi.' : 'Select at least one source before sending.',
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
    sendAdmission.current = true;
    let convId = currentConversationId;
    if (isRegenerating && editTarget) {
      convId = currentConversationId;
    } else if (!convId) {
      try {
        const conv = await apiClient.createConversation(selectedWorkspaceId, 'New Chat');
        if (!isCurrentSession(requestGeneration) || currentAgentScope.current !== agentScope) { sendAdmission.current = false; return; }
        // Optimistically add to cache
        queryClient.setQueryData(
          QUERY_KEYS.conversations(selectedWorkspaceId || ''),
          (old: Conversation[] | undefined) => [conv, ...(old || [])]
        );
        convId = conv.id;
        setCurrentConversationId(convId);
        localStorage.setItem(getLastConversationKey(selectedWorkspaceId), convId);
      } catch (error) {
        sendAdmission.current = false;
        console.error('Failed to create conversation:', error);
        return;
      }
    }

    if (targetAgent && convId) {
      try {
        await agentsApi.invite(selectedWorkspaceId, convId, targetAgent.id);
        if (!isCurrentSession(requestGeneration) || currentAgentScope.current !== agentScope) { sendAdmission.current = false; return; }
        setAgentTarget({ scope: agentScope, conversationId: convId, agent: targetAgent });
        writeAgentTarget(sessionStorage, agentScope, convId, targetAgent);
      } catch (cause) {
        sendAdmission.current = false;
        pushToast({ type: 'error', message: cause instanceof Error ? cause.message : String(cause) });
        return;
      }
    }
    if (!isCurrentSession(requestGeneration) || currentAgentScope.current !== agentScope) { sendAdmission.current = false; return; }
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
    sendAdmission.current = false;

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
        messageMetadata: { request_source: isRegenerating ? 'edit_reprocess' : 'new_message' },
      };

      queryClient.setQueryData(
        QUERY_KEYS.messages(convId || ''),
        (old: ChatMessage[] | undefined) => [...(old || []), placeholderMsg]
      );
      try {
        const streamOptions: ChatStreamOptions & { workspaceId: string } = {
          workspaceId: selectedWorkspaceId!,
          idempotencyKey,
          webResearchId: overrideResearchId,
          model: selectedModel === 'auto' ? (isImageGenMode ? 'auto-image' : undefined) : selectedModel,
          documentIds: selectedDocumentIds,
          agentId: targetAgent?.id,
          agentRevision: targetAgent?.current_revision,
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
            if (currentAgentScope.current !== agentScope) return;
            if (event.event_type === 'run_started'
              && ['independent-agents:v2', 'independent-agents:v3'].includes(String(event.payload.workflow_version))) {
              liveAgentRuns.current.set(convId!, event.run_id);
            }
            if ((event.event_type === 'completed' || event.event_type === 'failed')
              && liveAgentRuns.current.get(convId!) === event.run_id) liveAgentRuns.current.delete(convId!);
            void queryClient.invalidateQueries({ queryKey: ['agent-run-control', agentScope, convId] });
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
                const collaboration = [...message.messageMetadata?.collaboration ?? []];
                if (event.event_type === 'agent_message' && typeof event.payload.id === 'string' && typeof event.payload.content === 'string' && event.payload.author && !collaboration.some(item => item.id === event.payload.id)) {
                  collaboration.push(event.payload as unknown as NonNullable<ChatRuntimeMetadata['collaboration']>[number]);
                }
                return {
                  ...message,
                  messageMetadata: {
                    ...(message.messageMetadata || {}),
                    execution_mode: 'multi_agent',
                    agent_run_id: event.run_id,
                    agent_status: terminalStatus,
                    agent_trace: trace,
                    collaboration,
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
      } catch (error) {
        if (!isCurrentSession(requestGeneration)) return;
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
        if (isCurrentSession(requestGeneration)) {
        queryClient.invalidateQueries({ queryKey: QUERY_KEYS.messages(convId || '') });

        // Cleanup
        clearSending(convId!);
        clearProgress(convId!);
        clearStream(convId!);
        clearElapsed(convId!);
        currentStreamedContentRef.current = '';
        globalAbortControllers.delete(convId!);
        }
      }

      // The server is authoritative for counts because stopped/failed streams
      // may persist a different number of messages than the optimistic pair.
      if (!isCurrentSession(requestGeneration)) return;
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
      if (!isCurrentSession(requestGeneration)) return;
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
      if (isCurrentSession(requestGeneration)) setIsLoading(false);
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

  const quotaFormatter = useMemo(() => new Intl.NumberFormat(language === 'vi' ? 'vi-VN' : 'en-US', { maximumFractionDigits: 1 }), [language]);
  const renderModelOption = (model: AIModel) => <button key={model.id} type="button" data-chat-model-option={model.id}
    disabled={!model.available} aria-pressed={selectedModel === model.id} className="chat-model-option"
    title={getModelDisplayName(model)} onClick={() => { if (model.available) { setSelectedModel(model.id); setShowModelSelector(false); } }}>
    <span className="chat-model-identity"><span>{getModelDisplayName(model)}</span>
      {isImageGenMode && <span className="chat-model-provider">{model.provider}</span>}
      <span className="chat-model-upstream">{model.upstreamId}</span></span>
    {model.quota !== undefined && Number.isFinite(model.quota) && <span className="chat-model-quota">{quotaFormatter.format(model.quota)}%</span>}
  </button>;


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

  useEffect(() => {
    const removed = (event: Event) => {
      const detail = (event as CustomEvent<{ workspaceId: string; ids: string[] }>).detail;
      if (detail?.workspaceId !== selectedWorkspaceId || !currentConversationId || !detail.ids.includes(currentConversationId)) return;
      setCurrentConversationId(null);
      setEditingMessage(null);
      if (location.pathname === '/chat') navigate('/chat', { replace: true });
    };
    window.addEventListener(CONVERSATIONS_REMOVED_EVENT, removed);
    return () => window.removeEventListener(CONVERSATIONS_REMOVED_EVENT, removed);
  }, [selectedWorkspaceId, currentConversationId, location.pathname, navigate]);

  const requestPanelAction = (run: () => void) => {
    if (showAgentProfile && mobileDetailsOpen && agentProfileDirty) setPendingPanelAction({ scope: agentSelectionScope, run });
    else run();
  };
  const closeDetails = () => requestPanelAction(() => { setMobileDetailsOpen(false); setShowAgentProfile(false); });
  const saveAgentProfile = (saved: AgentDefinition) => {
    if (!currentConversationId || !selectedWorkspaceId) return;
    writeAgentTarget(sessionStorage, agentScope, currentConversationId, saved.status === 'enabled' ? saved : null);
    setAgentTarget({ scope: agentScope, conversationId: currentConversationId, agent: saved.status === 'enabled' ? saved : null });
    if (saved.status !== 'enabled') navigate(`/agents/${saved.id}?workspace_id=${selectedWorkspaceId}&tab=configure`);
  };
  const toggleDetails = (kind: 'memory' | 'notebook' | 'images' | 'search' | 'group' | 'agent') => {
    const active = kind === 'agent' ? showAgentProfile : kind === 'group' ? showAgentGroup : kind === 'memory' ? showMemorySidebar : kind === 'notebook' ? showNotebookSidebar : kind === 'images' ? showImageGallery : showSearchPanel;
    const open = !(mobileDetailsOpen && active);
    requestPanelAction(() => startTransition(() => {
      setGroupMemoryRequest(null);
      setAgentMemoryRequest(null);
      setMobileDetailsOpen(open);
      setShowAgentProfile(open && kind === 'agent');
      setShowAgentGroup(open && kind === 'group');
      setShowMemorySidebar(open && kind === 'memory');
      setShowNotebookSidebar(open && kind === 'notebook');
      setShowImageGallery(open && kind === 'images');
      setShowSearchPanel(open && kind === 'search');
      setSourcesOpen(false);
      workspace.closeReader();
      if (open && new URLSearchParams(location.search).get('study') === '1') {
        const params = new URLSearchParams(location.search);
        for (const key of ['study', 'tab', 'run']) params.delete(key);
        navigate({ pathname: '/chat', search: params.toString() }, { replace: true, state: null });
      }
    }));
  };

  const consumedAgentProfileRequest = useRef('');
  useEffect(() => {
    const params = new URLSearchParams(location.search);
    const view = params.get('agent_panel');
    if (!selectedAgent || hasAgentGroup || location.pathname !== '/chat' || !chatContextAvailable
      || workspace.workspaceId !== selectedWorkspaceId || !['configure', 'memory', 'history'].includes(view || '')) return;
    const requestKey = `${location.key}:${agentSelectionScope}:${selectedAgent.id}`;
    if (consumedAgentProfileRequest.current === requestKey) return;
    consumedAgentProfileRequest.current = requestKey;
    setAgentProfileView(view as AgentProfileView);
    setAgentMemoryRequest(params.get('review_memory'));
    setShowAgentProfile(true); setMobileDetailsOpen(true);
    setShowAgentGroup(false); setShowMemorySidebar(false); setShowNotebookSidebar(false); setShowImageGallery(false); setShowSearchPanel(false);
    setSourcesOpen(false); workspace.closeReader();
    params.delete('agent_panel'); params.delete('review_memory');
    navigate({ pathname: '/chat', search: params.toString() }, { replace: true, state: null });
  }, [location.pathname, location.search, location.key, selectedAgent, hasAgentGroup, chatContextAvailable, workspace, selectedWorkspaceId, agentSelectionScope, navigate]);

  const consumedGroupRequest = useRef('');
  useEffect(() => {
    const params = new URLSearchParams(location.search);
    if (location.pathname !== '/chat' || params.get('agent_group') !== '1' || !hasAgentGroup || groupQuery.isFetching
        || params.get('workspace_id') !== selectedWorkspaceId || params.get('conversation_id') !== currentConversationId
        || workspace.workspaceId !== selectedWorkspaceId || chatUiWorkspaceId !== selectedWorkspaceId) return;
    const requestKey = `${location.key}:${selectedWorkspaceId}:${currentConversationId}`;
    if (consumedGroupRequest.current === requestKey) return;
    consumedGroupRequest.current = requestKey;
    startTransition(() => {
      setGroupMemoryRequest(params.get('group_memory') === '1' ? params.get('review_memory') || requestKey : null);
      setMobileDetailsOpen(true); setShowAgentGroup(true); setShowMemorySidebar(false);
      setShowAgentProfile(false);
      setShowNotebookSidebar(false); setShowImageGallery(false); setShowSearchPanel(false); setSourcesOpen(false);
      workspace.closeReader();
      for (const key of ['agent_group', 'group_memory', 'review_memory', 'study', 'tab', 'run']) params.delete(key);
      navigate({ pathname: '/chat', search: params.toString() }, { replace: true, state: null });
    });
  }, [location.pathname, location.search, location.key, hasAgentGroup, groupQuery.isFetching, selectedWorkspaceId, currentConversationId, workspace, chatUiWorkspaceId, navigate]);

  const writeAnswerToNotebook = (content: string) => {
    if (!selectedWorkspaceId || !user || !content.trim()) return;
    if (new TextEncoder().encode(content).length > NOTEBOOK_DRAFT_MAX_BYTES) {
      pushToast({ type: 'error', message: language === 'vi' ? 'Ghi chú tối đa 120 KB. Hãy sao chép phần cần lưu.' : 'Notes must be at most 120 KB. Copy the part you need.' });
      return;
    }
    startTransition(() => {
      setNotebookDraftRequest({ id: crypto.randomUUID(), markdown: content, workspaceId: selectedWorkspaceId, entityId: user.id });
      if (!showNotebookSidebar || !mobileDetailsOpen) toggleDetails('notebook');
    });
  };

  useEffect(() => {
    if (location.pathname === '/chat' && new URLSearchParams(location.search).get('study') !== '1') return;
    setMobileDetailsOpen(false);
    setShowAgentProfile(false);
    setShowMemorySidebar(false);
    setShowNotebookSidebar(false);
    setShowImageGallery(false);
    setShowSearchPanel(false);
  }, [location.pathname, location.search]);

  const consumedMemoryRequest = useRef('');
  useEffect(() => {
    const params = new URLSearchParams(location.search);
    if (location.pathname !== '/chat' || params.get('memory') !== '1' || !selectedWorkspaceId
      || workspace.workspaceId !== selectedWorkspaceId || chatUiWorkspaceId !== selectedWorkspaceId || !chatContextAvailable) return;
    const requestKey = `${location.key}:${selectedWorkspaceId}`;
    if (consumedMemoryRequest.current === requestKey) return;
    consumedMemoryRequest.current = requestKey;
    startTransition(() => {
      setMobileDetailsOpen(true);
      setShowAgentProfile(Boolean(selectedAgent) && !hasAgentGroup);
      setAgentProfileView('memory'); setAgentMemoryRequest(requestKey);
      setShowMemorySidebar(!hasAgentGroup && !selectedAgent);
      setShowAgentGroup(hasAgentGroup);
      setGroupMemoryRequest(hasAgentGroup ? requestKey : null);
      setShowNotebookSidebar(false);
      setShowImageGallery(false);
      setShowSearchPanel(false);
      setSourcesOpen(false);
      workspace.closeReader();
      for (const key of ['memory', 'study', 'tab', 'run']) params.delete(key);
      navigate({ pathname: '/chat', search: params.toString() }, { replace: true, state: null });
    });
  }, [location.pathname, location.search, location.key, selectedWorkspaceId, workspace, chatUiWorkspaceId, navigate, chatContextAvailable, selectedAgent, hasAgentGroup]);

  const openStudy = useCallback(() => {
    if (!selectedWorkspaceId || workspace.workspaceId !== selectedWorkspaceId || chatUiWorkspaceId !== selectedWorkspaceId) return;
    if (new URLSearchParams(location.search).get('study') === '1') {
      const params = new URLSearchParams(location.search);
      params.delete('study');
      navigate(`/chat${params.size ? `?${params}` : ''}`);
      return;
    }
    const ids = sourceIds(workspace.selection);
    const documentIds = (ids ?? workspace.documents.map(doc => doc.id)).filter(id => workspace.documents.some(doc => doc.id === id && ['READY', 'READY_BASIC', 'READY_ENRICHED', 'INDEXED'].includes(doc.status)));
    startTransition(() => {
      setMobileDetailsOpen(false);
      setShowAgentProfile(false);
      setShowMemorySidebar(false);
      setShowNotebookSidebar(false);
      setShowImageGallery(false);
      setShowSearchPanel(false);
      workspace.closeReader();
      setShowUploadPopover(false);
      const params = new URLSearchParams(location.search);
      params.set('study', '1');
      navigate({ pathname: '/chat', search: params.toString() }, { replace: (location.state as { studyLaunchRequested?: string } | null)?.studyLaunchRequested === selectedWorkspaceId, state: { studyLaunch: { workspaceId: selectedWorkspaceId, documentIds, model: selectedModel, conversationId: currentConversationId || undefined } } });
    });
  }, [selectedWorkspaceId, chatUiWorkspaceId, workspace, location.search, location.state, navigate, selectedModel, currentConversationId]);

  const consumedStudyRequest = useRef<string | null>(null);
  useEffect(() => {
    const requested = (location.state as { studyLaunchRequested?: string } | null)?.studyLaunchRequested;
    if (location.pathname !== '/chat' || !requested || requested !== selectedWorkspaceId || requested !== workspace.workspaceId || requested !== chatUiWorkspaceId || workspace.documentsLoading) return;
    const requestKey = `${location.key}:${requested}`;
    if (consumedStudyRequest.current === requestKey) return;
    // Local UI updates can render before Router commits the navigation transition.
    consumedStudyRequest.current = requestKey;
    openStudy();
  }, [location.key, location.pathname, location.state, selectedWorkspaceId, chatUiWorkspaceId, workspace.workspaceId, workspace.documentsLoading, openStudy]);

  return (
    <div ref={layoutRef} style={{ height: layoutHeight }} className="flex h-[calc(100dvh-88px)] min-w-0 gap-0 overflow-hidden">

      {/* Chat Area - 3/4 width */}
      <div data-chat-main data-empty={displayedMessages.length === 0} className="flex-1 flex flex-col min-w-0 overflow-hidden">
        {/* Header with controls */}
        <div className="chat-session-toolbar" data-chat-context={!chatContextAvailable ? (chatContextLoading ? 'loading' : 'unavailable') : hasAgentGroup ? 'group' : selectedAgent ? 'agent' : 'chat'}>
          <div className="flex min-w-0 flex-1 items-center gap-2">
            <span className="chat-location-pill" title={hasAgentGroup ? (language === 'vi' ? 'Nhóm Agent' : 'Agent group') : selectedAgent?.name || 'Chat'}>{hasAgentGroup ? <><Users size={16} strokeWidth={1.6} /><span className="hidden sm:inline">{language === 'vi' ? 'Nhóm' : 'Group'}</span></> : selectedAgent ? <><AgentAvatar agent={selectedAgent} size={24} /><span className="hidden max-w-28 truncate md:block">{selectedAgent.name}</span></> : <><MessageSquare size={16} strokeWidth={1.6} />Chat</>}</span><span className="chat-location-divider">/</span>
            <div className="min-w-0">
            <h1 className="chat-session-title" title={currentGroup?.config.name || conversations.find(item => item.id === currentConversationId)?.title}>{currentGroup?.config.name || conversations.find(item => item.id === currentConversationId)?.title || (language === 'vi' ? 'Hội thoại mới' : 'New chat')}</h1>
            <p className="hidden text-xs text-muted-foreground md:block">{t.chat?.subtitle || 'Ask questions about your documents'}</p>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-0.5 sm:gap-1" data-chat-header-right>
            {selectedAgent && !hasAgentGroup && chatContextAvailable && <button type="button" className="workspace-icon-button" data-agent-profile-open title={language === 'vi' ? 'Hồ sơ Agent' : 'Agent profile'} aria-label={language === 'vi' ? 'Hồ sơ Agent' : 'Agent profile'} aria-pressed={mobileDetailsOpen && showAgentProfile} onClick={() => toggleDetails('agent')}><Settings2 size={16} strokeWidth={1.6} /></button>}
            {hasAgentGroup && <button type="button" className={`workspace-icon-button ${groupEnabled ? 'text-primary' : ''}`} data-chat-group data-group-active={groupEnabled} disabled={!selectedWorkspaceId} aria-pressed={mobileDetailsOpen && showAgentGroup} onClick={() => toggleDetails('group')} title={language === 'vi' ? 'Hồ sơ nhóm' : 'Group profile'} aria-label={language === 'vi' ? 'Hồ sơ nhóm' : 'Group profile'}><Users size={16} strokeWidth={1.6} /></button>}
            <button type="button" className="workspace-icon-button" data-chat-images disabled={!selectedWorkspaceId} aria-pressed={mobileDetailsOpen && showImageGallery} onClick={() => toggleDetails('images')} title={imagesTitle} aria-label={imagesTitle}><ImageIcon size={16} strokeWidth={1.6} /></button>
            {isPersonalChat && <button type="button" className="workspace-icon-button" data-chat-memory data-memory-scope="personal" disabled={!selectedWorkspaceId} aria-pressed={mobileDetailsOpen && showMemorySidebar} onClick={() => toggleDetails('memory')} title={memoryTitle} aria-label={memoryTitle}><Brain size={16} strokeWidth={1.6} /></button>}
            <button type="button" className="workspace-icon-button" data-chat-search disabled={!selectedWorkspaceId} aria-pressed={mobileDetailsOpen && showSearchPanel} onClick={() => toggleDetails('search')} title={searchTitle} aria-label={searchTitle}><Search size={16} strokeWidth={1.6} /></button>
            <button type="button" className="workspace-icon-button" data-chat-notebook disabled={!selectedWorkspaceId} aria-pressed={mobileDetailsOpen && showNotebookSidebar} onClick={() => toggleDetails('notebook')} title={notebookTitle} aria-label={notebookTitle}><NotebookPen size={16} strokeWidth={1.6} /></button>
          </div>
          {composerOptionsHost && createPortal(<div className="chat-composer-options">
            <Popover open={location.pathname === '/chat' && sourcesOpen} onOpenChange={open => { closeAllDropdowns(); setSourcesOpen(open); }}><PopoverTrigger asChild><button type="button" data-chat-sources title={language === 'vi' ? 'Chọn nguồn học liệu' : 'Select study sources'} aria-label={language === 'vi' ? 'Chọn nguồn học liệu' : 'Select study sources'} className="chat-sources-trigger"><BookOpen size={15} strokeWidth={1.6} /><span>{language === 'vi' ? 'Nguồn' : 'Sources'}</span></button></PopoverTrigger><PopoverContent align="start" side="top" className="chat-source-popover w-[min(340px,calc(100vw-24px))] p-3"><SourceExplorer onOpen={() => setSourcesOpen(false)} /></PopoverContent></Popover>
            {selectedWorkspaceId && <AgentRuntimeMenu active={location.pathname === '/chat'} key={`resources:${agentScope}:${currentConversationId || 'new'}`} workspaceId={selectedWorkspaceId} agent={selectedAgent} group={groupEnabled ? currentGroup?.config : undefined} disabled={isLoading || workspace.workspaceId !== selectedWorkspaceId} />}
            {selectedWorkspaceId && <ChatAgentPicker active={location.pathname === '/chat'} placement="tray" key={`${agentScope}:${currentConversationId || 'new'}`} workspaceId={selectedWorkspaceId} conversationId={currentConversationId} selected={selectedAgent}
              groupEnabled={groupEnabled}
              onPendingChange={pending => setPendingAgentScope(old => pending ? agentSelectionScope : old === agentSelectionScope ? null : old)}
              disabled={isLoading || workspace.workspaceId !== selectedWorkspaceId} mention={mentionQuery} onMentionClose={() => setDismissedMention(input)}
              onSelect={agent => {
                setAgentLinkError('');
                if (currentConversationId) writeAgentTarget(sessionStorage, agentScope, currentConversationId, agent);
                setAgentTarget({ scope: agentScope, conversationId: currentConversationId, agent });
                const params = new URLSearchParams(location.search);
                if (params.has('agent_id')) { params.delete('agent_id'); params.delete('agent_revision'); navigate(`/chat?${params}`, { replace: true }); }
                if (mentionMatch) setInput(input.slice(0, mentionMatch.index).trimEnd());
              }} />}
            <div>
              <Popover open={!selectedAgent && !groupEnabled && location.pathname === '/chat' && showModelSelector} onOpenChange={open => { closeAllDropdowns(); setShowModelSelector(open); }}>
                <PopoverTrigger asChild><button type="button" disabled={!isImageGenMode && (Boolean(selectedAgent) || groupEnabled)} data-chat-model-toggle aria-label={language === 'vi' ? 'Chọn model AI' : 'Select AI model'} className="flex min-w-0 items-center gap-1 rounded-lg px-2.5 py-1 text-sm disabled:opacity-60">
                  <span className="block max-w-[120px] truncate font-normal sm:max-w-[150px]" title={selectedModel === 'auto' ? (t.chat?.modelAuto || 'Auto') : getSelectedModelName(selectedModel, models)}>
                    {groupEnabled ? (language === 'vi' ? 'Theo Agent' : 'Per Agent') : selectedAgent ? selectedAgent.config.model || 'Auto' : selectedModel === 'auto' ? (t.chat?.modelAuto || 'Auto') : getSelectedModelName(selectedModel, models)}
                  </span><ChevronDown className="h-3 w-3 shrink-0 opacity-60" />
                </button></PopoverTrigger>
                <PopoverContent side="top" align="end" sideOffset={8} collisionPadding={12} className="chat-model-popover" data-chat-model-popover>
                  <button type="button" data-chat-model-option="auto" aria-pressed={selectedModel === 'auto'} className="chat-model-option chat-model-auto" onClick={() => { setSelectedModel('auto'); setShowModelSelector(false); }}>
                    <Sparkles size={15} /><span>Auto</span>{selectedModel === 'auto' && <Check size={15} className="ml-auto" />}
                  </button>
                  <div className="my-2 shrink-0 border-t border-border" />
                  <div className="chat-model-list">
                    {isImageGenMode ? filteredModelsForSelect.map(renderModelOption) : Object.entries(groupedModels).map(([provider, providerModels]) => <div key={provider} role="group" aria-label={provider}>
                      <h3 className="chat-model-provider-heading">{provider}</h3>{providerModels.map(renderModelOption)}
                    </div>)}
                    {!filteredModelsForSelect.length && <p className="p-3 text-xs text-muted-foreground">{modelsLoaded ? (language === 'vi' ? 'Chưa có model.' : 'No models.') : (language === 'vi' ? 'Đang tải model...' : 'Loading models...')}</p>}
                  </div>
                </PopoverContent>
              </Popover>
            </div>
          </div>, composerOptionsHost)}
        </div>

        {/* Messages Area */}
        <div className="flex-1 overflow-y-auto overflow-x-hidden p-3 pr-2 chat-scrollbar" data-chat-messages>
          {messagesError && <div role="alert" data-chat-load-error className="flex items-center justify-between gap-3 p-3 text-sm text-muted-foreground">
            <span>{language === 'vi' ? 'Không tải được hội thoại. Kiểm tra kết nối và quyền truy cập.' : 'Could not load this conversation. Check your connection and access.'}</span>
            <button type="button" className="workspace-icon-button" onClick={() => void retryMessages()} aria-label={language === 'vi' ? 'Thử lại' : 'Retry'} title={language === 'vi' ? 'Thử lại' : 'Retry'}><RefreshCw size={16} /></button>
          </div>}
          {displayedMessages.length === 0 && !messagesError ? (
            <div className="chat-empty-greeting">
              <div className="chat-welcome">
                <BookOpen className="chat-welcome-mark" size={40} strokeWidth={1.5} />
                <h2>{language === 'vi' ? (new Date().getHours() < 12 ? 'Chào buổi sáng.' : new Date().getHours() < 18 ? 'Chào buổi chiều.' : 'Chào buổi tối.') : (new Date().getHours() < 12 ? 'Good morning.' : new Date().getHours() < 18 ? 'Good afternoon.' : 'Good evening.')}</h2>
              </div>
            </div>
          ) : (
            <div className="space-y-4">
              {displayedMessages.map((msg, messageIndex) => {
                const editDraft = msg.role === 'user' && editingMessage?.id === msg.id ? editingMessage : null;
                const isEditingThisMessage = Boolean(editDraft);
                const actionsReady = answerActionsReady(msg);
                const { rootFiles, peerExchanges } = partitionAgentFiles(msg.messageMetadata?.collaboration || [],
                  msg.messageMetadata?.responding_agent?.id, msg.messageMetadata?.responding_agent_metrics?.actor_run_id);
                const peerRunId = msg.messageMetadata?.request_source === 'edit_reprocess' && !actionsReady ? undefined : msg.messageMetadata?.agent_run_id;
                const actionProps = {
                  ready: actionsReady, messageId: msg.id, conversationId: currentConversationId!,
                  workspaceId: selectedWorkspaceId || undefined, vi: language === 'vi',
                  group: hasAgentGroup ? currentGroup || undefined : undefined,
                  active: location.pathname === '/chat',
                  onGroupSaved: (saved: AgentGroup) => queryClient.setQueryData(groupQueryKey, saved),
                  onNotebook: selectedWorkspaceId && user ? writeAnswerToNotebook : undefined,
                };

                return (
                  <div id={`message-${msg.id}`} key={msg.id} className={msg.role === 'user' ? 'flex group justify-end' : 'group space-y-4'}>
                    {msg.role === 'assistant' && peerExchanges.length > 0 && <AgentReplies exchanges={peerExchanges} vi={language === 'vi'} coordinatorId={msg.messageMetadata?.group_coordinator?.id || currentGroup?.config.coordinator_id || undefined} onCitationClick={(citation, citations) => { setSelectedCitation(citation); setModalCitations(citations); }} renderActions={exchange => <CompletedAnswerActions {...actionProps} ready={peerAnswerActionsReady(exchange, peerRunId, actionsReady)} sourceRunId={peerRunId} exchangeId={exchange.id} content={exchange.content} />} />}
                    <div className={`relative flex flex-col ${msg.role === 'user' ? 'items-end max-w-[85%]' : 'items-start max-w-full sm:max-w-[85%]'} ${msg.messageMetadata?.responding_agent ? 'pl-[42px]' : ''} min-w-0`}>
                      {msg.role === 'assistant' && msg.messageMetadata?.responding_agent && <div className="absolute left-0 top-0"><AgentAvatar agent={msg.messageMetadata.responding_agent} /></div>}
                      <div data-answer-body={msg.role === 'assistant' ? true : undefined} className={`relative w-full break-words ${msg.role === 'user'
                        ? 'rounded-lg bg-primary px-3 py-3 text-primary-foreground sm:px-4'
                        : 'text-foreground'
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

                        {msg.role === 'assistant' && msg.messageMetadata?.responding_agent && <div data-responding-agent={msg.messageMetadata.responding_agent.id} className="mb-2 flex min-h-7 flex-wrap items-center gap-2 text-xs text-muted-foreground"><span className="min-w-0 [overflow-wrap:anywhere]">{msg.messageMetadata.responding_agent.name}</span>{msg.messageMetadata.responding_agent.id === (msg.messageMetadata.group_coordinator?.id || currentGroup?.config.coordinator_id) && <span className="text-[11px] text-primary">{language === 'vi' ? 'Trưởng nhóm' : 'Team lead'}</span>}</div>}
                        {rootFiles.length > 0 && <div data-agent-answer-files className="mb-2 flex flex-wrap gap-2">{rootFiles.map(file => file.artifact && <AgentFileDownload key={file.id} id={file.artifact.artifact_id} filename={file.artifact.filename} />)}</div>}
                        <DocumentFileLinks files={msg.messageMetadata?.document_files} error={msg.messageMetadata?.document_file_error} vi={language === 'vi'} />
                        {/* Thinking indicator for streaming - shown INSTEAD of content when empty */}
                        {msg.role === 'assistant' && msg.content === '' && isStreaming ? (
                          hasAgentGroup && activeGroupAgents(msg.messageMetadata?.agent_trace || [], msg.messageMetadata?.agent_run_id).length ? <GroupThinking events={msg.messageMetadata?.agent_trace || []} runId={msg.messageMetadata?.agent_run_id} vi={language === 'vi'} /> : <div className="flex items-center gap-3 py-2">
                            <div className="flex space-x-1">
                              <span className="h-2 w-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></span>
                              <span className="h-2 w-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></span>
                              <span className="h-2 w-2 bg-primary rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></span>
                            </div>
                            <span className="text-sm text-muted-foreground">
                              {streamProgress?.message || (hasAgentGroup ? (language === 'vi' ? 'Đang xử lý kết quả nhóm...' : 'Processing team results...') : (language === 'vi' ? 'Đang suy nghĩ...' : 'Thinking...'))} ({elapsedTime}s)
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
                              className="min-h-[88px] w-full resize-none rounded-xl border border-primary/30 bg-background px-3 py-2 text-sm leading-relaxed text-foreground outline-none focus:border-primary focus:ring-1 focus:ring-primary/20"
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
                                data-chat-edit-save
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
                                  className="block w-full min-w-0 cursor-zoom-in overflow-hidden rounded-lg text-left focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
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


                        {/* Token Usage Display - Hidden by default, can enable for debugging */}
                      </div>

                      {msg.role === 'assistant' && msg.status !== 'pending' && (() => {
                        if (msg.isLocalStreaming) return null;
                        if (msg.messageMetadata?.responding_agent) return <AgentReplyMetadata metrics={msg.messageMetadata.responding_agent_metrics} vi={language === 'vi'} />;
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
                            data-edit-message={msg.id}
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
                        <CompletedAnswerActions {...actionProps} content={msg.content}>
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
                        </CompletedAnswerActions>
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
        <div className="chat-composer-shell">
          {unfinishedRun && !isStreaming && <div data-agent-run-control className="mb-2 rounded-lg border border-border px-3 py-2 text-xs">
            {hasAgentGroup && unfinishedRun.status === 'running' && <GroupThinking key={`${agentScope}:${currentConversationId}:${unfinishedRun.id}`} events={[]} runId={unfinishedRun.id} poll vi={language === 'vi'} />}
            <div className="flex items-center gap-2"><span>{unfinishedRun.status === 'running'
              ? (language === 'vi' ? 'Agent đang xử lý trên server.' : 'Agent is running on the server.')
              : unfinishedRun.status === 'cancelled'
                ? (language === 'vi' ? 'Đã dừng Agent.' : 'Agent stopped.')
                : (language === 'vi' ? 'Agent chưa hoàn tất. Có thể gửi lại yêu cầu.' : 'Agent did not finish. You can retry the request.')}</span>
              {unfinishedRun.status === 'running' && <button className="workspace-icon-button ml-auto" disabled={stoppingRun === currentConversationId}
                onClick={() => { void stopGeneration(); }} title={language === 'vi' ? 'Dừng Agent' : 'Stop Agent'} aria-label={language === 'vi' ? 'Dừng Agent' : 'Stop Agent'}><Square size={13} /></button>}
            </div>
          </div>}
          {stopError?.scope === agentSelectionScope && <p role="alert" className="mb-2 text-xs text-destructive">{stopError.text}</p>}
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

          {agentLinkError && <p role="alert" className="mb-2 text-xs text-destructive">{agentLinkError}<button className="ml-2 underline" onClick={() => { setAgentLinkError(''); navigate('/agents'); }}>{language === 'vi' ? 'Chọn lại Agent' : 'Choose Agent again'}</button></p>}
          {selectedAgent && <div data-selected-agent className="mb-2 flex min-w-0 items-center gap-2 text-xs text-muted-foreground"><AgentAvatar agent={selectedAgent} size={20} /><span className="min-w-0 truncate" title={selectedAgent.name}>@{selectedAgent.name}</span><span className="min-w-0 truncate">· {selectedAgent.config.model || 'Auto'}</span><button className="workspace-icon-button" disabled={isLoading} onClick={() => { if (currentConversationId) writeAgentTarget(sessionStorage, agentScope, currentConversationId, null); setAgentTarget(null); }} title={language === 'vi' ? 'Bỏ chọn tác tử' : 'Clear agent'} aria-label={language === 'vi' ? 'Bỏ chọn tác tử' : 'Clear agent'}><X size={13} /></button></div>}
          <ChatComposer value={input} onChange={value => { setInput(value); setDismissedMention(null); preVoiceInputRef.current = value; }}
            onKeyDown={event => {
              if (mentionQuery === null || event.nativeEvent.isComposing) return;
              if (event.key === 'Escape') { event.preventDefault(); setDismissedMention(input); }
              if ((event.key === 'Enter' && !event.shiftKey) || event.key === 'ArrowDown') {
                event.preventDefault();
                const option = document.querySelector<HTMLButtonElement>('[data-agent-option]:not([disabled])');
                if (event.key === 'Enter') option?.click(); else option?.focus();
              }
            }}
            onSend={() => { void handleSend(); }} onStop={() => { void stopGeneration(); }} disabled={isLoading || Boolean(stoppingRun && stoppingRun === currentConversationId)} streaming={isStreaming}
            sendDisabled={!isStreaming && (isLoading || selectingAgent || Boolean(agentLinkError) || !input.trim())}
            label={t.chat?.placeholder || 'Message'}
            placeholder={imageAttachment ? (t.chat?.askAboutImage || 'Ask about this image...') : (language === 'vi' ? 'Hôm nay tôi có thể giúp gì cho bạn?' : 'How can I help you today?')}
            contextHost={setComposerOptionsHost}>
            {/* Hidden file input */}
            <input
              ref={fileInputRef}
              type="file"
              accept="image/*"
              onChange={handleImageSelect}
              className="hidden"
            />

            {/* Plus button with rich Popover */}
            <div className="relative chat-composer-add" ref={uploadPopoverRef}>
              <button
                onClick={toggleUploadPopover}
                disabled={isLoading || Boolean(editingMessage)}
                className={`rounded-xl border border-border bg-background px-3 py-2 text-sm transition hover:bg-muted disabled:opacity-50 ${showUploadPopover ? 'border-primary bg-primary/5 text-primary' : ''
                  }`}
                title={t.chat?.plusTooltip || "Thêm tài liệu, ảnh hoặc tạo ảnh"}
                aria-label={t.chat?.plusTooltip || "Thêm tài liệu, ảnh hoặc tạo ảnh"}
                aria-expanded={showUploadPopover}
                aria-controls="chat-attachment-menu"
                data-chat-add-toggle
              >
                <Plus className="h-4 w-4" />
              </button>

              {showUploadPopover && (
                <div id="chat-attachment-menu" data-chat-add-menu className="absolute bottom-full left-0 z-50 mb-2 w-64 max-w-[calc(100vw-2rem)] rounded-xl border border-border bg-background p-2 shadow-xl animate-in fade-in slide-in-from-bottom-2 duration-200">
                  <button type="button" onClick={openStudy} className="flex w-full items-center gap-3 rounded-md px-3 py-2.5 text-left text-[13px] leading-5 font-semibold hover:bg-muted"><GraduationCap size={20} className="text-primary shrink-0" /><span data-chat-add-title>{language === 'vi' ? 'Tạo tác vụ học tập' : 'Create learning task'}</span></button>
                  {/* Upload Document / File */}
                  <button
                    onClick={() => {
                      setShowUploadPopover(false);
                      navigate('/knowledge');
                    }}
                    className="flex w-full items-start gap-3 rounded-lg px-3 py-2.5 text-left text-[13px] leading-5 font-semibold hover:bg-muted transition-colors text-foreground"
                  >
                    <FileText className="h-5 w-5 text-sky-500 flex-shrink-0 mt-0.5" />
                    <div className="flex min-w-0 flex-col">
                      <span data-chat-add-title>{t.chat?.plusFileTitle || "Học liệu"}</span>
                      <span data-chat-add-description className="text-[11px] leading-4 text-muted-foreground font-normal mt-0.5">{t.chat?.plusFileDesc || "Tải lên kho tri thức học tập"}</span>
                    </div>
                  </button>

                  {/* Upload Image */}
                  <button
                    data-chat-image-input
                    disabled={!imageInputConnected}
                    title={!imageInputConnected ? mediaUnavailableTitle : undefined}
                    onClick={() => {
                      setShowUploadPopover(false);
                      fileInputRef.current?.click();
                    }}
                    className="flex w-full items-start gap-3 rounded-lg px-3 py-2.5 text-left text-[13px] leading-5 font-semibold enabled:hover:bg-muted disabled:opacity-40 disabled:cursor-not-allowed transition-colors text-foreground"
                  >
                    <ImageIcon className="h-5 w-5 text-emerald-500 flex-shrink-0 mt-0.5" />
                    <div className="flex min-w-0 flex-col">
                      <span data-chat-add-title>{t.chat?.plusImageTitle || "Hình ảnh (Image)"}</span>
                      <span data-chat-add-description className="text-[11px] leading-4 text-muted-foreground font-normal mt-0.5">{t.chat?.plusImageDesc || "Tải ảnh lên để phân tích"}</span>
                    </div>
                  </button>

                  <div className="my-1 border-t border-border" />

                  {/* Image Generation Toggle */}
                  <button
                    data-chat-image-generation
                    disabled={!imageGenerationConnected && !isImageGenMode}
                    title={!imageGenerationConnected ? mediaUnavailableTitle : undefined}
                    onClick={() => {
                      setIsImageGenMode(!isImageGenMode);
                      setShowUploadPopover(false);
                    }}
                    className={`flex w-full items-start gap-3 rounded-lg px-3 py-2.5 text-left text-[13px] leading-5 font-semibold enabled:hover:bg-muted disabled:opacity-40 disabled:cursor-not-allowed transition-colors ${isImageGenMode ? 'bg-primary/10 text-primary' : 'text-foreground'
                      }`}
                  >
                    <Sparkles className={`h-5 w-5 flex-shrink-0 mt-0.5 ${isImageGenMode ? 'text-primary animate-pulse' : 'text-violet-500'}`} />
                    <div className="flex min-w-0 flex-col">
                      <span data-chat-add-title>{t.chat?.plusImageGenTitle || "Chế độ tạo ảnh"}</span>
                      <span data-chat-add-description className="text-[11px] leading-4 text-muted-foreground font-normal mt-0.5">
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

          </ChatComposer>
        </div>
        {displayedMessages.length === 0 && <div className="chat-starter-suggestions" data-chat-starters>
          {[
            { icon: Lightbulb, vi: 'Giải thích', en: 'Explain', prompt: language === 'vi' ? 'Giải thích các khái niệm chính trong học liệu đã chọn.' : 'Explain the key concepts in my selected materials.' },
            { icon: SquareRadical, vi: 'Giải bài', en: 'Solve', prompt: language === 'vi' ? 'Hướng dẫn tôi giải bài tập trong học liệu từng bước.' : 'Help me solve the exercises in my materials step by step.' },
            { icon: ListChecks, vi: 'Luyện tập', en: 'Practice', prompt: language === 'vi' ? 'Tạo câu hỏi ôn tập từ tài liệu đã chọn.' : 'Create review questions from my selected materials.' },
            { icon: MapIcon, vi: 'Lập kế hoạch', en: 'Plan', prompt: language === 'vi' ? 'Đề xuất kế hoạch học tập dựa trên học liệu và tiến độ của tôi.' : 'Suggest a study plan based on my materials and progress.' },
            { icon: Search, vi: 'Đối chiếu', en: 'Compare', prompt: language === 'vi' ? 'Đối chiếu các khái niệm giữa những nguồn đã chọn, chỉ ra bằng chứng.' : 'Compare the concepts across my selected sources with supporting evidence.' },
          ].map(item => <button key={item.en} type="button" onClick={() => { setInput(item.prompt); document.querySelector<HTMLTextAreaElement>('[data-chat-input]')?.focus(); }}><item.icon size={17} strokeWidth={1.5} /><span>{language === 'vi' ? item.vi : item.en}</span></button>)}
        </div>}
      </div>

      {/* Search Panel - Right side (mutually exclusive with Memory) */}
      <ChatSidePanel mobile={isMobile} open={mobileDetailsOpen && (!showMemorySidebar || isPersonalChat)} onOpenChange={open => open ? setMobileDetailsOpen(true) : closeDetails()}
        title={showAgentProfile ? (language === 'vi' ? 'Hồ sơ Agent' : 'Agent profile') : showAgentGroup ? (language === 'vi' ? 'Nhóm Agent' : 'Agent group') : showNotebookSidebar ? (language === 'vi' ? 'Sổ tay' : 'Notebook') : showSearchPanel ? t.common.search : showImageGallery ? t.chat.imageGallery : t.chat.memory}>
      {showAgentProfile && selectedAgent && !hasAgentGroup && selectedWorkspaceId && user && <AgentProfilePanel key={`${agentSelectionScope}:${selectedAgent.id}`} workspaceId={selectedWorkspaceId} agent={selectedAgent} initialView={agentProfileView} reviewRequest={agentMemoryRequest} conversationId={currentConversationId} currentQuery={[...messages].reverse().find(message => message.role === 'user')?.content} contextUsage={[...messages].reverse().find(message => message.role === 'assistant' && message.messageMetadata?.responding_agent?.id === selectedAgent.id && message.messageMetadata?.context_usage)?.messageMetadata?.context_usage} disabled={isLoading} onDirtyChange={setAgentProfileDirty} onClose={closeDetails} onAgentSaved={saveAgentProfile} />}
      {showAgentGroup && hasAgentGroup && selectedWorkspaceId && user && <AgentGroupPanel key={`${agentScope}:${currentConversationId}`} workspaceId={selectedWorkspaceId} conversationId={currentConversationId} currentQuery={[...messages].reverse().find(message => message.role === 'user')?.content} contextUsage={[...messages].reverse().find(message => message.role === 'assistant' && message.messageMetadata?.context_usage)?.messageMetadata?.context_usage} memoryRequest={groupMemoryRequest} disabled={isLoading} savedGroup={currentGroup} onSaved={saved => { queryClient.setQueryData(groupQueryKey, saved); void queryClient.invalidateQueries({ queryKey: QUERY_KEYS.conversations(selectedWorkspaceId) }); }} onClose={() => { setShowAgentGroup(false); setMobileDetailsOpen(false); }} />}
      {!showAgentGroup && showNotebookSidebar && selectedWorkspaceId && user && <NotebookSidebar
        key={`${selectedWorkspaceId}:${user.id}`}
        workspaceId={selectedWorkspaceId} entityId={user.id} currentQuery={[...messages].reverse().find(message => message.role === 'user')?.content || ''}
        draftRequest={notebookDraftRequest?.workspaceId === selectedWorkspaceId && notebookDraftRequest.entityId === user.id ? notebookDraftRequest : undefined}
        onDraftRequestHandled={() => setNotebookDraftRequest(null)}
        onClose={() => { setShowNotebookSidebar(false); setMobileDetailsOpen(false); }}
      />}
      {
        !showAgentGroup && showSearchPanel && selectedWorkspaceId && (
          <div className="chat-details-surface" data-chat-panel="search">
            <ProgressiveSearchUI
              key={selectedWorkspaceId}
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
        !showAgentGroup && showMemorySidebar && isPersonalChat && selectedWorkspaceId && user && (
          <MemorySidebar
            key={`${selectedWorkspaceId}:${user.id}`}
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
        !showAgentGroup && showImageGallery && selectedWorkspaceId && (
          <div className="chat-details-surface" data-chat-panel="images">
            {/* Header */}
            <header className="reader-toolbar chat-panel-header">
                <ImageIcon size={17} />
                <h3>{t.chat?.imageGallery || 'Thư viện ảnh'}</h3>
              <button
                onClick={() => { setShowImageGallery(false); setMobileDetailsOpen(false); }}
                className="workspace-icon-button"
                title={t.common?.close || 'Đóng'}
                aria-label={t.common?.close || 'Đóng'}
              >
                <X size={17} />
              </button>
            </header>
            {/* Content */}
            <div className="flex-1 overflow-y-auto p-2 pr-1.5 space-y-2 chat-scrollbar">
              {galleryImages && galleryImages.length > 0 ? (
                galleryImages.map((item, idx) => (
                  <div key={idx} className="chat-panel-item group relative overflow-hidden p-1.5 cursor-pointer"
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
      <AlertDialog open={Boolean(pendingPanelAction)} onOpenChange={open => { if (!open) setPendingPanelAction(null); }}><AlertDialogContent><AlertDialogHeader><AlertDialogTitle>{language === 'vi' ? 'Bỏ thay đổi chưa lưu?' : 'Discard unsaved changes?'}</AlertDialogTitle><AlertDialogDescription>{language === 'vi' ? 'Cấu hình Agent chưa được lưu.' : 'The Agent configuration has not been saved.'}</AlertDialogDescription></AlertDialogHeader><AlertDialogFooter><AlertDialogCancel>{language === 'vi' ? 'Ở lại' : 'Stay'}</AlertDialogCancel><AlertDialogAction onClick={() => { const action = pendingPanelAction; setPendingPanelAction(null); setAgentProfileDirty(false); if (action?.scope === activeChatScope.current) action.run(); }}>{language === 'vi' ? 'Tiếp tục' : 'Continue'}</AlertDialogAction></AlertDialogFooter></AlertDialogContent></AlertDialog>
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

    </div >
  );
}
