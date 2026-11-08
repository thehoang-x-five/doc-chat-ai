import { useEffect, useMemo, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Link, useOutletContext, useSearchParams } from 'react-router-dom';
import {
  AudioLines,
  ArrowUpRight,
  BookOpen,
  Brain,
  CalendarDays,
  Check,
  CheckCircle2,
  ChevronDown,
  ClipboardList,
  Download,
  FileText,
  GraduationCap,
  GitCompare,
  HelpCircle,
  Layers3,
  ListFilter,
  ListChecks,
  Loader2,
  Map as MapIcon,
  NotebookPen,
  PencilLine,
  Plus,
  RotateCcw,
  RefreshCw,
  Search,
  Settings2,
  Sparkles,
  Trash2,
  Workflow,
  X,
} from 'lucide-react';
import {
  apiClient,
  type AIModel,
  type Category,
  type Document,
  type StudyArtifact,
  type StudyFlashcard,
  type StudyFlashcardDeck,
  type StudyQuizQuestion,
  type StudyQuizSet,
  type StudySourceChunk,
  type StudyTransformationRun,
} from '@/lib/api';
import { getDisplayModels, getModelDisplayName, getSelectedModel, getSelectedModelName } from '@/lib/modelDisplay';
import { scopedStudyLaunch, type StudyActivity, type StudyLaunch, type StudyViewState } from '@/lib/workspaceStudy';
import { useWorkspace } from '@/components/workspace/WorkspaceContext';
import { StudyResultTabs } from '@/components/study/StudyResultTabs';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import type { AppOutletContext } from '@/App';
import { useI18n } from '@/lib/i18n';
import { QUERY_KEYS, queryClient, WORKSPACE_DATA_CHANGED_EVENT } from '@/lib/queryClient';
import { isCurrentSession, sessionGeneration } from '@/lib/sessionScope';
import { artifactLearningState } from '@/lib/learningProgress';
import {
  type TransformationsUiSnapshot,
  useTransformationsStore,
} from '@/stores/transformationsStore';
import {
  ArtifactViewer,
  type ArtifactProgress,
  type ArtifactRenderPayload,
} from '@/components/study/ArtifactViewer';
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
import { Popover, PopoverContent, PopoverTrigger } from '@/components/ui/popover';
import { Dialog, DialogPortal, DialogOverlay, DialogTitle, DialogDescription, DialogContent as ConfigDialogContent } from '@/components/ui/dialog';
import { Content as DialogContent } from '@radix-ui/react-dialog';
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip';

import { transformations, summaryLevels, summaryPrompt, type TransformationId, type SummaryLevel } from '@/lib/studyTaskCatalog';

type OutputArtifact =
  | { kind: 'quiz'; quizId?: string; questions: StudyQuizQuestion[] }
  | { kind: 'flashcards'; deckId?: string; cards: StudyFlashcard[] }
  | { kind: 'diagram'; artifactId?: string }
  | { kind: 'markdown'; artifactId?: string };

type OutputItem = {
  id: string;
  type: TransformationId;
  title: string;
  content: string;
  createdAt: string;
  persisted: boolean;
  status?: 'pending' | 'completed' | 'failed';
  runId?: string;
  progress?: number;
  stage?: string;
  error?: string;
  notebookSaved?: boolean;
  sources: string[];
  sourceChunks: StudySourceChunk[];
  meta?: Record<string, unknown>;
  artifact: OutputArtifact;
};

type StudyResultDeleteRef = {
  kind: 'run' | 'artifact' | 'quiz' | 'flashcards';
  id: string;
};

const resultDeleteRef = (item: OutputItem): StudyResultDeleteRef | null => {
  if (item.runId) return { kind: 'run', id: item.runId };
  if ((item.artifact.kind === 'markdown' || item.artifact.kind === 'diagram') && item.artifact.artifactId) {
    return { kind: 'artifact', id: item.artifact.artifactId };
  }
  if (item.artifact.kind === 'quiz' && item.artifact.quizId) {
    return { kind: 'quiz', id: item.artifact.quizId };
  }
  if (item.artifact.kind === 'flashcards' && item.artifact.deckId) {
    return { kind: 'flashcards', id: item.artifact.deckId };
  }
  return null;
};


type TransformationFamily = {
  id: string;
  icon: typeof Sparkles;
  title: string;
  shortTitle: string;
  desc: string;
  actions: TransformationId[];
};

type TransformationsBootstrap = {
  documents: Document[];
  categories: Category[];
  quizzes: StudyQuizSet[];
  decks: StudyFlashcardDeck[];
  artifacts: StudyArtifact[];
  models: AIModel[];
  runs: StudyTransformationRun[];
};

const readyStatuses = new Set(['READY', 'READY_BASIC', 'READY_ENRICHED']);


const transformationFamilies: TransformationFamily[] = [
  {
    id: 'learning_notes',
    icon: BookOpen,
    title: 'Ghi chú học tập',
    shortTitle: 'Ghi chú',
    desc: 'Tóm tắt nhanh hoặc biên soạn sổ tay có cấu trúc.',
    actions: ['summary', 'study_guide'],
  },
  {
    id: 'key_concepts',
    icon: Brain,
    title: 'Trích xuất khái niệm',
    shortTitle: 'Khái niệm',
    desc: 'Lọc thuật ngữ, định nghĩa, quy tắc và liên hệ.',
    actions: ['key_concepts'],
  },
  {
    id: 'guided_practice',
    icon: NotebookPen,
    title: 'Luyện tập',
    shortTitle: 'Luyện tập',
    desc: 'Chọn hỏi đáp có gợi ý hoặc case study vận dụng.',
    actions: ['faq', 'case_study'],
  },
  {
    id: 'assessment',
    icon: ListChecks,
    title: 'Bài kiểm tra',
    shortTitle: 'Kiểm tra',
    desc: 'Chọn quiz nhanh hoặc đề thi mô phỏng đầy đủ.',
    actions: ['quiz', 'mock_exam'],
  },
  {
    id: 'flashcards',
    icon: Layers3,
    title: 'Flashcard ôn tập',
    shortTitle: 'Flashcard',
    desc: 'Ôn nhớ chủ động và đánh dấu thẻ cần xem lại.',
    actions: ['flashcards'],
  },
  {
    id: 'knowledge_diagram',
    icon: MapIcon,
    title: 'Sơ đồ kiến thức',
    shortTitle: 'Sơ đồ',
    desc: 'Chọn cây phân cấp hoặc luồng kiến thức nối tiếp.',
    actions: ['mind_map', 'canvas_board'],
  },
  {
    id: 'source_overview',
    icon: GitCompare,
    title: 'Tổng quan nguồn',
    shortTitle: 'Tổng quan',
    desc: 'Chọn so sánh nhiều nguồn hoặc đọc và chú thích.',
    actions: ['compare_sources', 'annotated_reading'],
  },
  {
    id: 'lesson_media',
    icon: AudioLines,
    title: 'Bài giảng',
    shortTitle: 'Bài giảng',
    desc: 'Chọn podcast đối thoại hoặc video bài giảng 5 phút.',
    actions: ['audio_script', 'five_min_lesson'],
  },
  {
    id: 'study_planning',
    icon: CalendarDays,
    title: 'Kế hoạch ôn tập',
    shortTitle: 'Kế hoạch',
    desc: 'Chọn lịch học theo ngày hoặc đề cương thi.',
    actions: ['study_plan', 'exam_outline'],
  },
];

const normalizeStatus = (status?: string) => (status || '').toUpperCase();
const isReadyDocument = (doc: Document) => readyStatuses.has(normalizeStatus(doc.status));
const documentTitle = (doc: Document) => doc.title || doc.originalName || doc.name || 'Học liệu';
const formatDate = (value?: string) => {
  if (!value) return '';
  return new Intl.DateTimeFormat('vi-VN', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }).format(new Date(value));
};

const cleanMarkdown = (text: string) =>
  text
    .replace(/```(?:markdown)?/gi, '')
    .replace(/```/g, '')
    .trim();

const artifactTypeToTransformation = (type: string): TransformationId => {
  if (type === 'briefing') return 'summary';
  if (type === 'formula_sheet') return 'key_concepts';
  if (type === 'socratic_tutor') return 'faq';
  return transformations.some((item) => item.id === type) ? (type as TransformationId) : 'study_guide';
};

const baseConfigById = new Map(transformations.map((item) => [item.id, item]));

const RUN_STAGE_LABELS: Record<string, string> = {
  queued: 'Đang chờ xử lý',
  retrying: 'Đang chờ thử lại',
  initializing: 'Đang khởi tạo',
  retrieving: 'Đang tìm nguồn phù hợp',
  generating: 'Đang tạo nội dung',
  validating: 'Đang kiểm tra chất lượng',
  correcting: 'Đang hiệu chỉnh kết quả',
  rendering_media: 'Đang dựng nội dung đa phương tiện',
  completed: 'Đã hoàn tất',
  failed: 'Xử lý thất bại',
  canceled: 'Đã hủy',
};

const runStageLabel = (stage?: string) => RUN_STAGE_LABELS[stage || 'queued'] || 'Đang xử lý';

const runToOutput = (run: StudyTransformationRun): OutputItem => {
  const type = artifactTypeToTransformation(run.artifactType);
  const failed = run.status === 'ERROR';
  return {
    id: `run-${run.id}`,
    runId: run.id,
    type,
    title: run.title,
    content: failed
      ? run.error || 'Tạo nội dung thất bại.'
      : `${runStageLabel(run.stage)} · ${run.progress}%`,
    createdAt: run.createdAt,
    persisted: true,
    status: failed ? 'failed' : 'pending',
    error: run.error,
    progress: run.progress,
    stage: runStageLabel(run.stage),
    sources: [],
    sourceChunks: [],
    meta: {
      trace_id: run.traceId,
      quality: run.quality,
      attempt: run.attempt,
      max_attempts: run.maxAttempts,
    },
    artifact: type === 'quiz'
      ? { kind: 'quiz', questions: [] }
      : type === 'flashcards'
        ? { kind: 'flashcards', cards: [] }
        : { kind: type === 'mind_map' || type === 'canvas_board' ? 'diagram' : 'markdown' },
  };
};

export default function Transformations({ surface = 'chat', launch, dockHost, viewerHost, onViewChange, onShowStudio, homeLabel, homePanelId, onOpenActivity }: {
  surface?: 'chat' | 'library'; launch?: StudyLaunch;
  dockHost?: HTMLElement | null; viewerHost?: HTMLElement | null;
  onViewChange?: (view: StudyViewState) => void; onShowStudio?: () => void;
  homeLabel?: string; homePanelId?: string;
  onOpenActivity?: (activity: StudyActivity) => void;
}) {
  const [searchParams, setSearchParams] = useSearchParams();
  const { workspaceId: validatedWorkspaceId } = useWorkspace();
  const { pushToast } = useOutletContext<AppOutletContext>();
  const { t, language } = useI18n();
  const tx = t.transformations;
  const localizedSummaryLevels = useMemo(() => summaryLevels.map((level) => ({
    ...level,
    ...tx.summaryLevels[level.id],
  })), [tx]);
  const localizedTransformations = useMemo(() => transformations.map((item) => ({
    ...item,
    ...tx.tasks[item.id],
    defaultPrompt: item.id === 'summary'
      ? tx.summaryLevels.standard.prompt
      : tx.tasks[item.id].prompt || item.defaultPrompt,
  })), [tx]);
  const configById = useMemo(
    () => new Map(localizedTransformations.map((item) => [item.id, item])),
    [localizedTransformations]
  );
  const localizedFamilies = useMemo(() => transformationFamilies.map((family) => ({
    ...family,
    ...tx.families[family.id as keyof typeof tx.families],
  })), [tx]);
  const localizedSummaryPrompt = (level: SummaryLevel) =>
    localizedSummaryLevels.find((item) => item.id === level)?.prompt
    || localizedSummaryLevels[1].prompt;

  const workspaceId = validatedWorkspaceId || '';
  const initialLaunch = useRef(scopedStudyLaunch(launch, workspaceId)).current;
  const initialUiStateRef = useRef(
    useTransformationsStore.getState().workspaceState[workspaceId]
  );
  const initialUiState = initialUiStateRef.current;
  const saveWorkspaceState = useTransformationsStore((state) => state.saveWorkspaceState);
  const [documents, setDocuments] = useState<Document[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [models, setModels] = useState<AIModel[]>([]);
  const [selectedModel, setSelectedModel] = useState(initialLaunch?.model || initialUiState?.selectedModel || 'auto');
  const [outputLanguageOverride, setOutputLanguageOverride] = useState<'vi' | 'en' | null>(initialUiState?.outputLanguage || null);
  const outputLanguage = outputLanguageOverride || language;
  const [configPopoverOpen, setConfigPopoverOpen] = useState(false);
  const [modelPopoverOpen, setModelPopoverOpen] = useState(false);
  const [taskPopoverOpen, setTaskPopoverOpen] = useState<string | null>(null);
  const [selectedDocumentIds, setSelectedDocumentIds] = useState<string[]>(initialLaunch?.documentIds ?? initialUiState?.selectedDocumentIds ?? []);
  const [selectedCategoryId, setSelectedCategoryId] = useState<string | null>(initialUiState?.selectedCategoryId || null);
  const [sourceSearch, setSourceSearch] = useState(initialUiState?.sourceSearch || '');
  const [manualText, setManualText] = useState(initialUiState?.manualText || '');
  const [activeAction, setActiveAction] = useState<TransformationId>(
    artifactTypeToTransformation(searchParams.get('tab') || initialUiState?.activeAction || 'summary')
  );
  const [summaryLevel, setSummaryLevel] = useState<SummaryLevel>(
    (initialUiState?.summaryLevel as SummaryLevel) || 'standard'
  );
  const [instruction, setInstruction] = useState(
    initialUiState?.instruction
    || configById.get(activeAction)?.defaultPrompt
    || baseConfigById.get(activeAction)?.defaultPrompt
    || ''
  );
  const [count, setCount] = useState(initialUiState?.count || 8);
  const [mockExamChoiceCount, setMockExamChoiceCount] = useState(initialUiState?.mockExamChoiceCount || 8);
  const [mockExamEssayCount, setMockExamEssayCount] = useState(initialUiState?.mockExamEssayCount || 2);
  const [outputs, setOutputs] = useState<OutputItem[]>([]);
  const [selectedOutputId, setSelectedOutputId] = useState<string | null>(initialUiState?.selectedOutputId || null);
  const [studyModalOpen, setStudyModalOpen] = useState(false);
  const [openOutputIds, setOpenOutputIds] = useState<string[]>([]);
  const [loadingDocs, setLoadingDocs] = useState(false);
  const creatingRunWorkspacesRef = useRef(new Set<string>());
  const [creatingRunWorkspaces, setCreatingRunWorkspaces] = useState<Set<string>>(new Set());
  const [savingNotebookId, setSavingNotebookId] = useState<string | null>(null);
  const [markingStudiedId, setMarkingStudiedId] = useState<string | null>(null);
  const markingStudied = useRef(false);
  const [deletingOutputId, setDeletingOutputId] = useState<string | null>(null);
  const [downloadingOutputId, setDownloadingOutputId] = useState<string | null>(null);
  const [downloadProgress, setDownloadProgress] = useState<Record<string, number>>({});
  const [pendingDelete, setPendingDelete] = useState<OutputItem | null>(null);
  const [deletePopoverId, setDeletePopoverId] = useState<string | null>(null);
  const [resultSelectionMode, setResultSelectionMode] = useState(false);
  const [selectedResultIds, setSelectedResultIds] = useState<Set<string>>(new Set());
  const [bulkResultDeleteOpen, setBulkResultDeleteOpen] = useState(false);
  const [bulkDeletingResults, setBulkDeletingResults] = useState(false);
  const [updatingCardKey, setUpdatingCardKey] = useState<string | null>(null);
  const [resettingDeckId, setResettingDeckId] = useState<string | null>(null);
  const [quizAnswers, setQuizAnswers] = useState<Record<string, Record<number, number>>>({});
  const [quizSubmitted, setQuizSubmitted] = useState<Record<string, boolean>>({});
  const [quizSubmitting, setQuizSubmitting] = useState<Record<string, boolean>>({});
  const quizSubmittingRef = useRef(new Set<string>());
  const quizAttemptKeys = useRef(new Map<string, { answers: string; key: string }>());
  const [revealedCards, setRevealedCards] = useState<Record<string, boolean>>({});
  const [activeFlashcardIndexes, setActiveFlashcardIndexes] = useState<Record<string, number>>({});
  const completedRunIds = useRef(new Set<string>());
  const reportedFailedRunIds = useRef(new Set<string>());
  const pollingRuns = useRef(false);
  const runsHydrated = useRef(false);
  const hasActiveRuns = useRef(false);
  const lastIdlePollAt = useRef(0);
  const loadInitialDataRef = useRef<(workspaceId: string, forceRefresh?: boolean) => Promise<void>>(async () => undefined);
  const syncTransformationRunsRef = useRef<(workspaceId: string) => Promise<void>>(async () => undefined);
  const activeWorkspaceId = useRef(workspaceId);
  activeWorkspaceId.current = workspaceId;
  const creatingRun = creatingRunWorkspaces.has(workspaceId);
  const requestedRunId = searchParams.get('run');
  const requestedAction = searchParams.get('tab');
  useEffect(() => {
    if (workspaceId && requestedRunId) void loadInitialDataRef.current(workspaceId);
  }, [workspaceId, requestedRunId]);
  useEffect(() => {
    if (!requestedAction || !configById.has(requestedAction as TransformationId)) return;
    const id = requestedAction as TransformationId;
    setActiveAction(previous => previous === id ? previous : id);
  }, [requestedAction, configById]);

  const setWorkspaceRunBusy = (targetWorkspaceId: string, busy: boolean) => {
    if (busy) creatingRunWorkspacesRef.current.add(targetWorkspaceId);
    else creatingRunWorkspacesRef.current.delete(targetWorkspaceId);
    setCreatingRunWorkspaces(new Set(creatingRunWorkspacesRef.current));
  };

  const cacheRunForWorkspace = (targetWorkspaceId: string, run: StudyTransformationRun) => {
    queryClient.setQueryData<TransformationsBootstrap>(
      QUERY_KEYS.transformations(targetWorkspaceId),
      (previous) => previous
        ? { ...previous, runs: [run, ...previous.runs.filter((item) => item.id !== run.id)] }
        : previous,
    );
  };

  const current = configById.get(activeAction) || localizedTransformations[0];
  const currentPromptTemplate = activeAction === 'summary'
    ? localizedSummaryPrompt(summaryLevel)
    : current.defaultPrompt;
  const selectedOutput = outputs.find((item) => item.id === selectedOutputId);
  const openOutputs = openOutputIds.flatMap(id => {
    const item = outputs.find(output => output.id === id && output.persisted && !output.status);
    return item ? [item] : [];
  });
  const resultActive = studyModalOpen && Boolean(selectedOutput?.persisted && !selectedOutput.status);
  useEffect(() => {
    if (resultActive && selectedOutputId) setOpenOutputIds(ids => ids.includes(selectedOutputId) ? ids : [...ids, selectedOutputId]);
  }, [resultActive, selectedOutputId]);
  const hasTabs = openOutputs.length > 0;
  useEffect(() => { onViewChange?.({ hasTabs: !onOpenActivity && hasTabs, active: !onOpenActivity && resultActive }); }, [hasTabs, resultActive, onViewChange, onOpenActivity]);
  useEffect(() => {
    if (!onOpenActivity || !resultActive || !selectedOutput) return;
    const artifact = selectedOutput.artifact;
    const id = artifact.kind === 'quiz' ? artifact.quizId : artifact.kind === 'flashcards' ? artifact.deckId : artifact.artifactId;
    if (!id) return;
    setStudyModalOpen(false);
    onOpenActivity({ id, kind: selectedOutput.type, title: selectedOutput.title });
  }, [onOpenActivity, resultActive, selectedOutput]);
  const runningJobCount = outputs.filter((item) => item.status === 'pending').length;
  const deletableOutputs = useMemo(
    () => outputs.filter((item) => item.status !== 'pending' && resultDeleteRef(item)),
    [outputs]
  );

  useEffect(() => {
    setResultSelectionMode(false);
    setSelectedResultIds(new Set());
    setBulkResultDeleteOpen(false);
  }, [workspaceId]);

  useEffect(() => {
    const deletableIds = new Set(deletableOutputs.map((item) => item.id));
    setSelectedResultIds((current) => {
      const next = new Set(Array.from(current).filter((id) => deletableIds.has(id)));
      return next.size === current.size ? current : next;
    });
  }, [deletableOutputs]);

  const filteredDocuments = useMemo(() => {
    const keyword = sourceSearch.trim().toLowerCase();
    return documents.filter((doc) => {
      const matchesSearch = !keyword || documentTitle(doc).toLowerCase().includes(keyword);
      const matchesCategory = !selectedCategoryId
        || (selectedCategoryId === 'uncategorized' ? !doc.categoryId : doc.categoryId === selectedCategoryId);
      return matchesSearch && matchesCategory;
    });
  }, [documents, selectedCategoryId, sourceSearch]);

  const selectedDocuments = useMemo(
    () => documents.filter((doc) => selectedDocumentIds.includes(doc.id)),
    [documents, selectedDocumentIds]
  );
  const uncategorizedDocumentCount = useMemo(
    () => documents.filter((document) => !document.categoryId).length,
    [documents]
  );
  const selectableDocumentIds = useMemo(
    () => filteredDocuments.filter(isReadyDocument).map((doc) => doc.id),
    [filteredDocuments]
  );
  const allVisibleDocumentsSelected =
    selectableDocumentIds.length > 0
    && selectableDocumentIds.every((id) => selectedDocumentIds.includes(id));
  const selectedModelLabel =
    selectedModel === 'auto'
      ? tx.autoModel
      : getSelectedModelName(selectedModel, models);
  const groupedModels = useMemo(
    () =>
      getDisplayModels(models).reduce<Record<string, AIModel[]>>((groups, model) => {
        (groups[model.provider] ||= []).push(model);
        return groups;
      }, {}),
    [models]
  );
  const localizedRunToOutput = (run: StudyTransformationRun): OutputItem => {
    const output = runToOutput(run);
    const stageKey = (run.stage || 'queued') as keyof typeof tx.stages;
    const stage = tx.stages[stageKey] || tx.stages.processing;
    return {
      ...output,
      content: run.status === 'ERROR'
        ? run.error || tx.messages.generationFailed
        : `${stage} · ${run.progress}%`,
      stage,
    };
  };

  useEffect(() => {
    const nextDefault = activeAction === 'summary'
      ? localizedSummaryLevels.find((item) => item.id === summaryLevel)?.prompt || localizedSummaryLevels[1].prompt
      : configById.get(activeAction)?.defaultPrompt || '';
    setInstruction((currentInstruction) => {
      const knownDefaults = [
        baseConfigById.get(activeAction)?.defaultPrompt,
        ...summaryLevels.map((item) => item.prompt),
        ...localizedSummaryLevels.map((item) => item.prompt),
      ].filter(Boolean);
      return !currentInstruction.trim() || knownDefaults.includes(currentInstruction)
        ? nextDefault
        : currentInstruction;
    });
  }, [activeAction, configById, language, localizedSummaryLevels, summaryLevel]);

  useEffect(() => {
    activeWorkspaceId.current = workspaceId;
    return () => { activeWorkspaceId.current = ''; };
  }, [workspaceId]);

  useEffect(() => {
    const handleWorkspaceDataChanged = (event: Event) => {
      const detail = (event as CustomEvent<{ workspaceId?: string; domains?: string[] }>).detail;
      if (
        detail?.workspaceId !== workspaceId
        || !detail.domains?.some((domain) => ['documents', 'categories', 'transformations'].includes(domain))
      ) return;
      void loadInitialDataRef.current(workspaceId, true);
    };
    window.addEventListener(WORKSPACE_DATA_CHANGED_EVENT, handleWorkspaceDataChanged as EventListener);
    return () => window.removeEventListener(WORKSPACE_DATA_CHANGED_EVENT, handleWorkspaceDataChanged as EventListener);
  }, [workspaceId]);

  useEffect(() => {
    const snapshot: TransformationsUiSnapshot = {
      selectedModel,
      outputLanguage: outputLanguageOverride || undefined,
      selectedDocumentIds,
      selectedCategoryId,
      sourceSearch,
      manualText,
      activeAction,
      summaryLevel,
      instruction,
      count,
      mockExamChoiceCount,
      mockExamEssayCount,
      selectedOutputId,
    };
    saveWorkspaceState(workspaceId, snapshot);
  }, [
    activeAction,
    count,
    instruction,
    manualText,
    mockExamChoiceCount,
    mockExamEssayCount,
    saveWorkspaceState,
    selectedCategoryId,
    selectedDocumentIds,
    selectedModel,
    outputLanguageOverride,
    selectedOutputId,
    sourceSearch,
    summaryLevel,
    workspaceId,
  ]);

  useEffect(() => {
    if (!workspaceId) return;
    runsHydrated.current = false;
    hasActiveRuns.current = false;
    lastIdlePollAt.current = 0;
    completedRunIds.current.clear();
    reportedFailedRunIds.current.clear();
    void loadInitialDataRef.current(workspaceId, true);
  }, [workspaceId]);

  const loadInitialData = async (requestedWorkspaceId: string, forceRefresh = false) => {
    const cacheKey = QUERY_KEYS.transformations(requestedWorkspaceId);
    const cached = queryClient.getQueryData<TransformationsBootstrap>(cacheKey);

    const hydrate = ({
      documents: docs,
      categories: sourceCategories = [],
      quizzes,
      decks,
      artifacts,
      models: availableModels,
      runs,
    }: TransformationsBootstrap) => {
      if (activeWorkspaceId.current !== requestedWorkspaceId) return;

      setDocuments(docs);
      setCategories(sourceCategories);
      const textModels = availableModels.filter(
        (model) => model.type === 'text' || model.type === 'thinking'
      );
      setModels(textModels);
      setSelectedModel((currentModel) => currentModel === 'auto' ? currentModel : getSelectedModel(currentModel, textModels)?.id ?? currentModel);
      setSelectedDocumentIds((prev) => {
        return prev.filter((id) => docs.some((doc) => doc.id === id));
      });
      setSelectedCategoryId((currentCategoryId) => (
        !currentCategoryId
        || currentCategoryId === 'uncategorized'
        || sourceCategories.some((category) => category.id === currentCategoryId)
          ? currentCategoryId
          : null
      ));

      const persistedOutputs: OutputItem[] = [
        ...quizzes.map((quiz): OutputItem => ({
          id: `quiz-${quiz.id}`,
          type: 'quiz',
          title: quiz.title,
          content: `${tx.dynamic.quizContains} ${quiz.questions.length} ${tx.dynamic.question.toLowerCase()}.`,
          createdAt: quiz.createdAt,
          persisted: true,
          notebookSaved: Boolean(quiz.meta?.notebook_saved ?? quiz.meta?.notebookSaved),
          sources: quiz.documentIds,
          sourceChunks: quiz.sourceChunks,
          meta: quiz.meta,
          artifact: { kind: 'quiz', quizId: quiz.id, questions: quiz.questions },
        })),
        ...decks.map((deck): OutputItem => ({
          id: `flashcards-${deck.id}`,
          type: 'flashcards',
          title: deck.title,
          content: `${tx.dynamic.deckContains} ${deck.cards.length} ${tx.dynamic.card.toLowerCase()}.`,
          createdAt: deck.createdAt,
          persisted: true,
          notebookSaved: Boolean(deck.meta?.notebook_saved ?? deck.meta?.notebookSaved),
          sources: deck.documentIds,
          sourceChunks: deck.sourceChunks,
          meta: deck.meta,
          artifact: { kind: 'flashcards', deckId: deck.id, cards: deck.cards },
        })),
        ...artifacts.map(artifactToOutput),
      ].sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime());

      const activeRuns = runs.filter((run) =>
        run.status === 'QUEUED' || run.status === 'RUNNING' || run.status === 'RETRYING' || run.status === 'ERROR'
      );
      hasActiveRuns.current = runs.some((run) =>
        run.status === 'QUEUED' || run.status === 'RUNNING' || run.status === 'RETRYING'
      );
      runs.filter((run) => run.status === 'DONE').forEach((run) => completedRunIds.current.add(run.id));
      runs.filter((run) => run.status === 'ERROR').forEach((run) => reportedFailedRunIds.current.add(run.id));
      runsHydrated.current = true;
      const combinedOutputs = [
        ...activeRuns.map(localizedRunToOutput),
        ...persistedOutputs,
      ].sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime());

      setOutputs(combinedOutputs);
      const requestedRunId = searchParams.get('run');
      const requestedRun = requestedRunId ? runs.find((run) => run.id === requestedRunId) : undefined;
      let requestedOutputId: string | null = null;
      if (requestedRun?.status === 'DONE' && requestedRun.result?.output_id) {
        const prefix = requestedRun.result.kind === 'quiz'
          ? 'quiz'
          : requestedRun.result.kind === 'flashcards'
            ? 'flashcards'
            : 'artifact';
        requestedOutputId = `${prefix}-${requestedRun.result.output_id}`;
      } else if (requestedRun) {
        requestedOutputId = `run-${requestedRun.id}`;
      }
      const resolvedOutputId = requestedOutputId && combinedOutputs.some((item) => item.id === requestedOutputId)
        ? requestedOutputId
        : null;
      setSelectedOutputId((prev) => resolvedOutputId || prev || persistedOutputs[0]?.id || null);
      if (resolvedOutputId && requestedRun?.status === 'DONE') setStudyModalOpen(true);
    };

    if (cached) {
      hydrate(cached);
      setLoadingDocs(false);
    } else {
      setLoadingDocs(true);
    }

    try {
      if (forceRefresh) {
        await queryClient.invalidateQueries({ queryKey: cacheKey, exact: true });
      }
      const data = await queryClient.fetchQuery<TransformationsBootstrap>({
        queryKey: cacheKey,
        staleTime: forceRefresh ? 0 : 60_000,
        queryFn: async () => {
          const results = await Promise.allSettled([
            queryClient.fetchQuery({
              queryKey: QUERY_KEYS.documents(requestedWorkspaceId, false),
              queryFn: () => apiClient.getDocuments(requestedWorkspaceId, { includeArchived: false }),
              staleTime: forceRefresh ? 0 : 60_000,
            }),
            apiClient.listStudyQuizzes(requestedWorkspaceId),
            apiClient.listStudyFlashcards(requestedWorkspaceId),
            apiClient.listStudyArtifacts(requestedWorkspaceId),
            queryClient.fetchQuery({
              queryKey: QUERY_KEYS.models(),
              queryFn: () => apiClient.getModels(),
              staleTime: forceRefresh ? 0 : 5 * 60_000,
            }),
            apiClient.listStudyTransformationRuns(requestedWorkspaceId, { limit: 30 }),
            apiClient.getCategories(requestedWorkspaceId),
          ]);

          const previous = queryClient.getQueryData<TransformationsBootstrap>(cacheKey);
          const failedSections: string[] = [];
          const resolveSection = <T,>(
            result: PromiseSettledResult<T>,
            fallback: T,
            section: string,
          ): T => {
            if (result.status === 'fulfilled') return result.value;
            failedSections.push(section);
            return fallback;
          };

          const documents = resolveSection(results[0], previous?.documents ?? [], 'documents');
          const quizzes = resolveSection(results[1], previous?.quizzes ?? [], 'quizzes');
          const decks = resolveSection(results[2], previous?.decks ?? [], 'flashcards');
          const artifacts = resolveSection(results[3], previous?.artifacts ?? [], 'artifacts');
          const models = resolveSection(results[4], previous?.models ?? [], 'models');
          const runs = resolveSection(results[5], previous?.runs ?? [], 'runs');
          const categories = resolveSection(results[6], previous?.categories ?? [], 'categories');

          if (failedSections.length > 0) {
            pushToast({
              type: 'error',
              message: `${tx.messages.partialLoadFailed} (${failedSections.join(', ')})`,
            });
          }
          return { documents, categories, quizzes, decks, artifacts, models, runs };
        },
      });
      hydrate(data);
    } catch (error) {
      if (activeWorkspaceId.current === requestedWorkspaceId) {
        runsHydrated.current = true;
        pushToast({ type: 'error', message: error instanceof Error ? error.message : tx.messages.loadFailed });
      }
    } finally {
      if (activeWorkspaceId.current === requestedWorkspaceId) setLoadingDocs(false);
    }
  };
  loadInitialDataRef.current = loadInitialData;

  const artifactToOutput = (artifact: StudyArtifact): OutputItem => {
    const type = artifactTypeToTransformation(artifact.artifactType);
    return {
      id: `artifact-${artifact.id}`,
      type,
      title: artifact.title,
      content: artifact.contentMarkdown,
      createdAt: artifact.createdAt,
      persisted: true,
      notebookSaved: Boolean(artifact.meta?.notebook_saved ?? artifact.meta?.notebookSaved),
      sources: artifact.documentIds,
      sourceChunks: artifact.sourceChunks,
      meta: artifact.meta,
      artifact: {
        kind: type === 'mind_map' || type === 'canvas_board' ? 'diagram' : 'markdown',
        artifactId: artifact.id,
      },
    };
  };

  const syncTransformationRuns = async (requestedWorkspaceId: string) => {
    const runs = await apiClient.listStudyTransformationRuns(requestedWorkspaceId, { limit: 30 });
    if (activeWorkspaceId.current !== requestedWorkspaceId) return;
    const cacheKey = QUERY_KEYS.transformations(requestedWorkspaceId);
    queryClient.setQueryData<TransformationsBootstrap>(cacheKey, (previous) =>
      previous ? { ...previous, runs } : previous
    );
    const newCompletedRuns = runs.filter(
      (run) => run.status === 'DONE' && !completedRunIds.current.has(run.id)
    );
    const newFailedRuns = runs.filter(
      (run) => run.status === 'ERROR' && !reportedFailedRunIds.current.has(run.id)
    );
    hasActiveRuns.current = runs.some((run) =>
      run.status === 'QUEUED' || run.status === 'RUNNING' || run.status === 'RETRYING'
    );
    let refreshedOutputs: OutputItem[] | null = null;
    if (newCompletedRuns.length > 0) {
      const [quizzes, decks, artifacts] = await Promise.all([
        apiClient.listStudyQuizzes(requestedWorkspaceId),
        apiClient.listStudyFlashcards(requestedWorkspaceId),
        apiClient.listStudyArtifacts(requestedWorkspaceId),
      ]);
      if (activeWorkspaceId.current !== requestedWorkspaceId) return;
      queryClient.setQueryData<TransformationsBootstrap>(cacheKey, (previous) =>
        previous ? { ...previous, quizzes, decks, artifacts, runs } : previous
      );
      refreshedOutputs = [
        ...quizzes.map((quiz): OutputItem => ({
          id: `quiz-${quiz.id}`,
          type: 'quiz',
          title: quiz.title,
          content: `${tx.dynamic.quizContains} ${quiz.questions.length} ${tx.dynamic.question.toLowerCase()}.`,
          createdAt: quiz.createdAt,
          persisted: true,
          notebookSaved: Boolean(quiz.meta?.notebook_saved ?? quiz.meta?.notebookSaved),
          sources: quiz.documentIds,
          sourceChunks: quiz.sourceChunks,
          meta: quiz.meta,
          artifact: { kind: 'quiz', quizId: quiz.id, questions: quiz.questions },
        })),
        ...decks.map((deck): OutputItem => ({
          id: `flashcards-${deck.id}`,
          type: 'flashcards',
          title: deck.title,
          content: `${tx.dynamic.deckContains} ${deck.cards.length} ${tx.dynamic.card.toLowerCase()}.`,
          createdAt: deck.createdAt,
          persisted: true,
          notebookSaved: Boolean(deck.meta?.notebook_saved ?? deck.meta?.notebookSaved),
          sources: deck.documentIds,
          sourceChunks: deck.sourceChunks,
          meta: deck.meta,
          artifact: { kind: 'flashcards', deckId: deck.id, cards: deck.cards },
        })),
        ...artifacts.map(artifactToOutput),
      ];
    }

    runs.filter((run) => run.status === 'DONE').forEach((run) => completedRunIds.current.add(run.id));
    newFailedRuns.forEach((run) => reportedFailedRunIds.current.add(run.id));
    const runOutputs = runs
      .filter((run) => run.status === 'QUEUED' || run.status === 'RUNNING' || run.status === 'RETRYING' || run.status === 'ERROR')
      .map(localizedRunToOutput);
    setOutputs((previous) => {
      const persisted = refreshedOutputs || previous.filter((item) => !item.runId);
      return [...runOutputs, ...persisted]
        .sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime());
    });
    if (newCompletedRuns.length === 1) {
      pushToast({ type: 'success', message: `${newCompletedRuns[0].title} ${tx.messages.resultReady}` });
    } else if (newCompletedRuns.length > 1) {
      pushToast({ type: 'success', message: `${newCompletedRuns.length} ${tx.messages.resultsReady}` });
    }
    if (newFailedRuns.length > 0) {
      pushToast({
        type: 'error',
        message: newFailedRuns.length === 1
          ? newFailedRuns[0].error || `${newFailedRuns[0].title} ${tx.dynamic.failedProcessing}`
          : `${newFailedRuns.length} ${tx.messages.tasksFailed}`,
      });
    }

    const requestedRunId = searchParams.get('run');
    const requestedCompletedRun = requestedRunId
      ? newCompletedRuns.find((run) => run.id === requestedRunId)
      : undefined;
    if (requestedCompletedRun?.result?.output_id) {
      const prefix = requestedCompletedRun.result.kind === 'quiz'
        ? 'quiz'
        : requestedCompletedRun.result.kind === 'flashcards'
          ? 'flashcards'
          : 'artifact';
      setSelectedOutputId(`${prefix}-${requestedCompletedRun.result.output_id}`);
      setStudyModalOpen(true);
    }
  };
  syncTransformationRunsRef.current = syncTransformationRuns;

  useEffect(() => {
    if (!workspaceId) return;
    let disposed = false;
    const requestedWorkspaceId = workspaceId;
    const poll = async () => {
      if (!runsHydrated.current || pollingRuns.current || document.visibilityState === 'hidden') return;
      const now = Date.now();
      if (!hasActiveRuns.current && now - lastIdlePollAt.current < 15_000) return;
      if (!hasActiveRuns.current) lastIdlePollAt.current = now;
      pollingRuns.current = true;
      try {
        if (!disposed) await syncTransformationRunsRef.current(requestedWorkspaceId);
      } catch {
        // Keep the last durable state visible during transient network failures.
      } finally {
        pollingRuns.current = false;
      }
    };
    void poll();
    const interval = window.setInterval(() => void poll(), 2000);
    return () => {
      disposed = true;
      window.clearInterval(interval);
    };
  }, [workspaceId]);

  const selectTask = (id: TransformationId) => {
    const next = configById.get(id) || localizedTransformations[0];
    setActiveAction(id);
    setInstruction(id === 'summary' ? localizedSummaryPrompt(summaryLevel) : next.defaultPrompt);
    setSearchParams(previous => {
      const next = new URLSearchParams(previous);
      next.set('tab', id);
      next.delete('run');
      return next;
    });
    if (next.requiresCount) setCount(id === 'flashcards' ? 12 : 8);
  };

  const toggleDocument = (doc: Document) => {
    if (!isReadyDocument(doc)) {
      pushToast({ type: 'info', message: tx.messages.sourceNotReady });
      return;
    }
    setSelectedDocumentIds((prev) =>
      prev.includes(doc.id) ? prev.filter((id) => id !== doc.id) : [...prev, doc.id]
    );
  };

  const selectAllDocuments = () => {
    setSelectedDocumentIds((previous) => Array.from(new Set([...previous, ...selectableDocumentIds])));
  };

  const clearSelectedDocuments = () => {
    setSelectedDocumentIds([]);
  };

  const buildInstruction = () => instruction.trim() || currentPromptTemplate;

  const failBackgroundJob = (jobId: string, message: string) => {
    setOutputs((previous) => previous.map((output) => (
      output.id === jobId
        ? { ...output, status: 'failed', error: message, content: message }
        : output
    )));
  };

  const runTransformation = async () => {
    if (creatingRunWorkspacesRef.current.has(workspaceId)) return;
    const jobType = activeAction;
    const jobConfig = current;
    const jobCount = count;
    const jobWorkspaceId = workspaceId;
    const sourceText = manualText.trim().slice(0, 60000);
    const readyDocumentIds = selectedDocuments.filter(isReadyDocument).map((document) => document.id);
    const sourceDocumentCount = readyDocumentIds.length;
    const requestedModel = selectedModel === 'auto' ? undefined : selectedModel;
    const requestedModelConfig = models.find((model) => model.id === selectedModel);

    if (requestedModel && !requestedModelConfig?.available) {
      pushToast({
        type: 'error',
        message: tx.messages.modelUnavailable,
      });
      return;
    }
    if (!sourceText && sourceDocumentCount === 0) {
      pushToast({ type: 'error', message: tx.messages.sourceRequired });
      return;
    }
    if (jobType === 'compare_sources' && sourceDocumentCount + (sourceText ? 1 : 0) < 2) {
      pushToast({ type: 'error', message: tx.messages.compareNeedsTwo });
      return;
    }

    const instructionSnapshot = buildInstruction();
    const idempotencyKey = typeof crypto !== 'undefined' && 'randomUUID' in crypto
      ? crypto.randomUUID()
      : `study-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
    const jobId = `optimistic-${idempotencyKey}`;
    const jobStartedAt = new Date().toISOString();
    const modelLabel = requestedModelConfig?.name || (requestedModel ? requestedModel : 'Auto');
    const pendingOutput: OutputItem = {
      id: jobId,
      type: jobType,
      title: `${jobConfig.shortTitle} ${tx.dynamic.creating}`,
      content: `${tx.messages.processingWith} ${modelLabel}...`,
      createdAt: jobStartedAt,
      persisted: false,
      status: 'pending',
      sources: readyDocumentIds,
      sourceChunks: [],
      meta: { model_requested: requestedModel || 'auto', started_at: jobStartedAt },
      artifact: { kind: 'markdown' },
    };
    setOutputs((previous) => [pendingOutput, ...previous]);

    setWorkspaceRunBusy(jobWorkspaceId, true);
    try {
      const run = await apiClient.createStudyTransformationRun({
        workspaceId: jobWorkspaceId,
        artifactType: jobType,
        title: `${jobConfig.shortTitle} - ${new Date().toLocaleDateString('vi-VN')}`,
        instruction: instructionSnapshot,
        sourceText: sourceText || undefined,
        documentIds: readyDocumentIds.length ? readyDocumentIds : undefined,
        model: requestedModel,
        count: jobType === 'mock_exam' ? mockExamChoiceCount + mockExamEssayCount : jobCount,
        outputLanguage,
        multipleChoiceCount: jobType === 'mock_exam' ? mockExamChoiceCount : undefined,
        essayCount: jobType === 'mock_exam' ? mockExamEssayCount : undefined,
        summaryLevel: jobType === 'summary' ? summaryLevel : undefined,
        idempotencyKey,
      });
      cacheRunForWorkspace(jobWorkspaceId, run);
      if (activeWorkspaceId.current === jobWorkspaceId) {
        const runOutput = localizedRunToOutput(run);
        setOutputs((previous) => previous.some((output) => output.id === jobId)
          ? previous.map((output) => output.id === jobId ? runOutput : output)
          : [runOutput, ...previous]
        );
        pushToast({ type: 'success', message: `${jobConfig.shortTitle} ${tx.messages.queued}` });
        setConfigPopoverOpen(false);
        setSearchParams(previous => {
          const next = new URLSearchParams(previous);
          next.set('run', run.id);
          return next;
        }, { replace: true });
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : tx.messages.generationFailed;
      if (activeWorkspaceId.current === jobWorkspaceId) {
        failBackgroundJob(jobId, message);
        pushToast({ type: 'error', message });
      }
    } finally {
      setWorkspaceRunBusy(jobWorkspaceId, false);
    }
  };

  const notebookContent = (item: OutputItem) => {
    if (item.artifact.kind === 'quiz') {
      return item.artifact.questions
        .map(
          (question, index) =>
            `## ${tx.dynamic.question} ${index + 1}. ${question.question}\n\n` +
            `**${tx.practice.answer}:** ${question.options[question.correctIndex] || ''}\n\n${question.explanation || ''}`
        )
        .join('\n\n');
    }
    if (item.artifact.kind === 'flashcards') {
      return item.artifact.cards
        .map((card, index) => `## ${tx.dynamic.card} ${index + 1}. ${card.front}\n\n${card.back}`)
        .join('\n\n');
    }
    return item.content;
  };

  const saveToNotebook = async (item: OutputItem) => {
    if (savingNotebookId) return;
    const identity =
      item.artifact.kind === 'quiz'
        ? { outputKind: 'quiz' as const, outputId: item.artifact.quizId }
        : item.artifact.kind === 'flashcards'
          ? { outputKind: 'flashcards' as const, outputId: item.artifact.deckId }
          : { outputKind: 'artifact' as const, outputId: item.artifact.artifactId };
    if (!identity.outputId) {
      pushToast({ type: 'error', message: tx.messages.notebookRequiresSaved });
      return;
    }
    setSavingNotebookId(item.id);
    try {
      const result = await apiClient.saveStudyOutputToNotebook({
        workspaceId,
        outputKind: identity.outputKind,
        outputId: identity.outputId,
        title: item.title,
        content: notebookContent(item),
      });
      setOutputs((prev) => prev.map((old) => (old.id === item.id ? { ...old, notebookSaved: true } : old)));
      void queryClient.invalidateQueries({ queryKey: ['memory', 'facts', workspaceId] });
      void queryClient.invalidateQueries({ queryKey: ['memory', 'graph', workspaceId] });
      void queryClient.invalidateQueries({ queryKey: ['memory', 'stats', workspaceId] });
      pushToast({
        type: result.alreadySaved ? 'info' : 'success',
        message: result.alreadySaved ? tx.messages.notebookExists : tx.messages.notebookSaved,
      });
    } catch (error) {
      pushToast({ type: 'error', message: error instanceof Error ? error.message : tx.messages.notebookFailed });
    } finally {
      setSavingNotebookId(null);
    }
  };

  const deleteOutput = async (item: OutputItem) => {
    if (deletingOutputId) return;
    setDeletingOutputId(item.id);
    try {
      if (item.runId) {
        if (item.status === 'pending') {
          await apiClient.cancelStudyTransformationRun(item.runId);
        } else {
          await apiClient.deleteStudyTransformationRun(item.runId);
        }
      } else if (item.artifact.kind === 'markdown' || item.artifact.kind === 'diagram') {
        const artifactId = item.artifact.artifactId;
        if (artifactId) await apiClient.deleteStudyArtifact(artifactId);
      } else if (item.artifact.kind === 'quiz' && item.artifact.quizId) {
        await apiClient.deleteStudyQuiz(item.artifact.quizId);
      } else if (item.artifact.kind === 'flashcards' && item.artifact.deckId) {
        await apiClient.deleteStudyFlashcards(item.artifact.deckId);
      }
      setOutputs((prev) => prev.filter((old) => old.id !== item.id));
      setSelectedOutputId((prev) => (prev === item.id ? null : prev));
      setStudyModalOpen(false);
      setPendingDelete(null);
      setDeletePopoverId(null);
      pushToast({ type: 'success', message: tx.messages.deleted });
    } catch (error) {
      pushToast({ type: 'error', message: error instanceof Error ? error.message : tx.messages.deleteFailed });
    } finally {
      setDeletingOutputId(null);
    }
  };

  const toggleResultSelection = (resultId: string) => {
    setSelectedResultIds((current) => {
      const next = new Set(current);
      if (next.has(resultId)) next.delete(resultId);
      else next.add(resultId);
      return next;
    });
  };

  const toggleAllResults = () => {
    setSelectedResultIds((current) => (
      current.size === deletableOutputs.length
        ? new Set()
        : new Set(deletableOutputs.map((item) => item.id))
    ));
  };

  const deleteSelectedResults = async () => {
    if (selectedResultIds.size === 0 || bulkDeletingResults) return;
    const selectedOutputs = deletableOutputs.filter((item) => selectedResultIds.has(item.id));
    const refs = selectedOutputs
      .map(resultDeleteRef)
      .filter((item): item is StudyResultDeleteRef => item !== null);
    if (refs.length === 0) return;

    setBulkDeletingResults(true);
    try {
      await apiClient.deleteStudyResults(workspaceId, refs);
      const deletedIds = new Set(selectedOutputs.map((item) => item.id));
      setOutputs((current) => current.filter((item) => !deletedIds.has(item.id)));
      setSelectedOutputId((current) => current && deletedIds.has(current) ? null : current);
      setSelectedResultIds(new Set());
      setResultSelectionMode(false);
      setBulkResultDeleteOpen(false);
      setStudyModalOpen(false);
      await queryClient.invalidateQueries({ queryKey: QUERY_KEYS.transformations(workspaceId), exact: true });
      pushToast({ type: 'success', message: tx.bulkDeleteSuccess });
    } catch (error) {
      pushToast({
        type: 'error',
        message: error instanceof Error ? error.message : tx.bulkDeleteFailed,
      });
    } finally {
      setBulkDeletingResults(false);
    }
  };

  const retryTransformation = async (item: OutputItem) => {
    const jobWorkspaceId = workspaceId;
    if (!item.runId || creatingRunWorkspacesRef.current.has(jobWorkspaceId)) return;
    setWorkspaceRunBusy(jobWorkspaceId, true);
    try {
      const run = await apiClient.retryStudyTransformationRun(item.runId);
      cacheRunForWorkspace(jobWorkspaceId, run);
      if (activeWorkspaceId.current === jobWorkspaceId) {
        setOutputs((previous) => previous.map((output) => (
          output.id === item.id ? localizedRunToOutput(run) : output
        )));
        pushToast({ type: 'success', message: tx.messages.retryQueued });
      }
    } catch (error) {
      if (activeWorkspaceId.current === jobWorkspaceId) {
        pushToast({ type: 'error', message: error instanceof Error ? error.message : tx.messages.retryFailed });
      }
    } finally {
      setWorkspaceRunBusy(jobWorkspaceId, false);
    }
  };

  const downloadOutput = async (item: OutputItem) => {
    if (downloadingOutputId || !item.persisted || item.status) return;
    setDownloadingOutputId(item.id);
    try {
      let blob: Blob;
      let filename: string;
      if ((item.artifact.kind === 'markdown' || item.artifact.kind === 'diagram') && item.artifact.artifactId) {
        const result = await apiClient.downloadStudyArtifact(
          item.artifact.artifactId,
          (status) => setDownloadProgress((currentProgress) => ({
            ...currentProgress,
            [item.id]: status.progress,
          })),
        );
        blob = result.blob;
        filename = result.filename;
      } else if (item.artifact.kind === 'quiz') {
        blob = new Blob([JSON.stringify({ title: item.title, questions: item.artifact.questions }, null, 2)], {
          type: 'application/json;charset=utf-8',
        });
        filename = `${item.title || 'quiz'}.json`;
      } else if (item.artifact.kind === 'flashcards') {
        blob = new Blob([JSON.stringify({ title: item.title, cards: item.artifact.cards }, null, 2)], {
          type: 'application/json;charset=utf-8',
        });
        filename = `${item.title || 'flashcards'}.json`;
      } else {
        blob = new Blob([item.content], { type: 'text/markdown;charset=utf-8' });
        filename = `${item.title || 'study-output'}.md`;
      }
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = filename.replace(/[\\/:*?"<>|]+/g, '-');
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
      pushToast({ type: 'success', message: tx.messages.downloaded });
    } catch (error) {
      pushToast({ type: 'error', message: error instanceof Error ? error.message : tx.messages.downloadFailed });
    } finally {
      setDownloadingOutputId(null);
      setDownloadProgress((currentProgress) => {
        const nextProgress = { ...currentProgress };
        delete nextProgress[item.id];
        return nextProgress;
      });
    }
  };

  const quizScore = (item: OutputItem, questions: StudyQuizQuestion[]) => {
    if (item.artifact.kind === 'quiz' && item.artifact.quizId && quizSubmitted[item.id]) {
      const attempts = item.meta?.attempts;
      const latest = Array.isArray(attempts) ? attempts.at(-1) : undefined;
      if (typeof latest?.score === 'number') return latest.score;
    }
    const answers = quizAnswers[item.id] || {};
    return questions.reduce((score, question, index) => score + (answers[index] === question.correctIndex ? 1 : 0), 0);
  };

  const submitQuiz = async (item: OutputItem, questions: StudyQuizQuestion[]) => {
    if (quizSubmittingRef.current.has(item.id) || quizSubmitted[item.id]) return;
    if (item.artifact.kind === 'quiz' && item.artifact.quizId) {
      const answerSnapshot = JSON.stringify(questions.map((_, index) => quizAnswers[item.id]?.[index]));
      let attempt = quizAttemptKeys.current.get(item.id);
      if (!attempt || attempt.answers !== answerSnapshot) {
        attempt = { answers: answerSnapshot, key: crypto.randomUUID() };
        quizAttemptKeys.current.set(item.id, attempt);
      }
      quizSubmittingRef.current.add(item.id);
      setQuizSubmitting((prev) => ({ ...prev, [item.id]: true }));
      try {
        const updated = await apiClient.recordStudyQuizAttempt(
          item.artifact.quizId,
          questions.map((_, index) => quizAnswers[item.id]?.[index] ?? null),
          undefined,
          attempt.key,
        );
        setOutputs((current) => current.map((output) => output.id === item.id
          ? { ...output, meta: updated.meta }
          : output));
        setQuizSubmitted((prev) => ({ ...prev, [item.id]: true }));
      } catch (error) {
        pushToast({
          type: 'error',
          message: error instanceof Error
            ? `${tx.dynamic.scoringNotSaved}: ${error.message}`
            : tx.dynamic.scoringNotSaved,
        });
      } finally {
        quizSubmittingRef.current.delete(item.id);
        setQuizSubmitting((prev) => ({ ...prev, [item.id]: false }));
      }
    } else {
      setQuizSubmitted((prev) => ({ ...prev, [item.id]: true }));
    }
  };

  const markFlashcard = async (item: OutputItem, card: StudyFlashcard, status: 'known' | 'review') => {
    if (item.artifact.kind !== 'flashcards' || !item.artifact.deckId) return;
    const cardKey = `${item.id}-${card.id}`;
    if (updatingCardKey) return;
    setUpdatingCardKey(cardKey);
    try {
      const deck = await apiClient.updateStudyFlashcardStatus(item.artifact.deckId, card.id, status);
      setOutputs((prev) =>
        prev.map((old) =>
          old.id === item.id
            ? { ...old, artifact: { kind: 'flashcards', deckId: deck.id, cards: deck.cards } }
            : old
        )
      );
    } catch (error) {
      pushToast({ type: 'error', message: error instanceof Error ? error.message : tx.messages.flashcardUpdateFailed });
    } finally {
      setUpdatingCardKey(null);
    }
  };

  const resetFlashcards = async (item: OutputItem) => {
    if (item.artifact.kind !== 'flashcards' || !item.artifact.deckId || resettingDeckId) return;
    setResettingDeckId(item.id);
    try {
      const deck = await apiClient.resetStudyFlashcards(item.artifact.deckId);
      setOutputs((prev) =>
        prev.map((old) =>
          old.id === item.id
            ? { ...old, artifact: { kind: 'flashcards', deckId: deck.id, cards: deck.cards } }
            : old
        )
      );
      pushToast({ type: 'success', message: tx.messages.flashcardReset });
    } catch (error) {
      pushToast({ type: 'error', message: error instanceof Error ? error.message : tx.messages.flashcardResetFailed });
    } finally {
      setResettingDeckId(null);
    }
  };

  const renderQuiz = (item: OutputItem, questions: StudyQuizQuestion[]) => {
    const submitted = Boolean(quizSubmitted[item.id]);
    const submitting = Boolean(quizSubmitting[item.id]);
    const answers = quizAnswers[item.id] || {};
    const answeredCount = Object.keys(answers).length;
    return (
      <div className="space-y-4">
        <div className="rounded-xl border border-primary/20 bg-primary/5 p-4">
          <div className="flex items-center justify-between gap-3">
            <div>
              <p className="text-sm font-semibold">{tx.practice.quizWork}</p>
              <p className="text-xs text-muted-foreground">
                {submitted
                  ? `${tx.practice.result}: ${quizScore(item, questions)}/${questions.length}`
                  : `${tx.practice.answered} ${answeredCount}/${questions.length} ${tx.practice.questions}`}
              </p>
            </div>
            {submitted && (
              <button
                type="button"
                onClick={() => {
                  quizAttemptKeys.current.delete(item.id);
                  setQuizSubmitted((prev) => ({ ...prev, [item.id]: false }));
                  setQuizAnswers((prev) => ({ ...prev, [item.id]: {} }));
                }}
                className="flex items-center gap-1.5 rounded-lg border border-border bg-background px-3 py-2 text-sm font-medium hover:bg-muted"
              >
                <RefreshCw className="h-3.5 w-3.5" />
                {tx.practice.retryQuiz}
              </button>
            )}
          </div>
          {!submitted && (
            <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-muted">
              <div className="h-full bg-primary transition-[width]" style={{ width: `${(answeredCount / Math.max(1, questions.length)) * 100}%` }} />
            </div>
          )}
        </div>
        {questions.map((question, index) => (
          <div key={question.id || index} className="rounded-xl border border-border bg-card p-4">
            <div className="flex items-start justify-between gap-3">
              <p className="text-sm font-semibold">{tx.dynamic.question} {index + 1}. {question.question}</p>
              <div className="flex shrink-0 items-center gap-1.5">
                {question.skill && <span className="rounded-full bg-muted px-2 py-1 text-xs text-muted-foreground">{question.skill}</span>}
                <span className={`rounded-full px-2 py-1 text-xs font-semibold ${
                  question.difficulty === 'hard'
                    ? 'bg-rose-500/10 text-rose-600 dark:text-rose-300'
                    : question.difficulty === 'easy'
                      ? 'bg-emerald-500/10 text-emerald-600 dark:text-emerald-300'
                      : 'bg-amber-500/10 text-amber-600 dark:text-amber-300'
                }`}>
                  {question.difficulty === 'hard' ? tx.practice.hard : question.difficulty === 'easy' ? tx.practice.easy : tx.practice.medium}
                </span>
              </div>
            </div>
            <div className="mt-4 space-y-2.5">
              {question.options.map((option, optionIndex) => {
                const selected = answers[index] === optionIndex;
                const correct = submitted && optionIndex === question.correctIndex;
                const wrong = submitted && selected && optionIndex !== question.correctIndex;
                return (
                  <button
                    key={optionIndex}
                    type="button"
                    disabled={submitted || submitting}
                    onClick={() =>
                      setQuizAnswers((prev) => ({
                        ...prev,
                        [item.id]: { ...(prev[item.id] || {}), [index]: optionIndex },
                      }))
                    }
                    className={`flex w-full items-start gap-3 rounded-xl border px-3.5 py-3 text-left text-sm leading-relaxed transition ${correct
                        ? 'border-emerald-500 bg-emerald-500/10 text-emerald-700 dark:text-emerald-200'
                        : wrong
                          ? 'border-red-500 bg-red-500/10 text-red-700 dark:text-red-200'
                          : selected
                            ? 'border-primary bg-primary/10'
                            : 'border-border bg-background hover:bg-muted'
                      }`}
                  >
                    <span className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border text-xs font-bold ${selected || correct ? 'border-current bg-current/10' : 'border-muted-foreground/30'}`}>
                      {String.fromCharCode(65 + optionIndex)}
                    </span>
                    <span className="min-w-0 flex-1 whitespace-normal">{option}</span>
                  </button>
                );
              })}
            </div>
            {submitted && question.explanation && (
              <div className="mt-3 rounded-lg bg-muted/70 p-3 text-xs leading-relaxed text-muted-foreground">
                <p>{question.explanation}</p>
                {question.sourceHint && <p className="mt-2 border-t border-border pt-2">{tx.practice.sourceHint}: {question.sourceHint}</p>}
              </div>
            )}
          </div>
        ))}
        {!submitted && (
          <button
            type="button"
            onClick={() => submitQuiz(item, questions)}
            disabled={submitting || answeredCount !== questions.length}
            aria-busy={submitting}
            className="w-full rounded-xl bg-primary px-4 py-3 text-sm font-semibold text-primary-foreground transition hover:bg-primary/90 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {answeredCount === questions.length
              ? tx.practice.submit
              : `${tx.practice.unansweredPrefix} ${questions.length - answeredCount} ${tx.practice.unansweredSuffix}`.trim()}
          </button>
        )}
      </div>
    );
  };

  const renderFlashcards = (item: OutputItem, cards: StudyFlashcard[]) => {
    const knownCount = cards.filter((card) => card.status === 'known').length;
    const reviewCount = cards.filter((card) => card.status === 'review').length;
    const activeIndex = Math.min(activeFlashcardIndexes[item.id] || 0, Math.max(0, cards.length - 1));
    const card = cards[activeIndex];
    if (!card) return <p className="text-sm text-muted-foreground">{tx.practice.emptyCards}</p>;
    const key = `${item.id}-${card.id || activeIndex}`;
    const revealed = Boolean(revealedCards[key]);
    const setActiveIndex = (next: number) => {
      setActiveFlashcardIndexes((current) => ({ ...current, [item.id]: Math.max(0, Math.min(cards.length - 1, next)) }));
    };
    return (
    <div className="mx-auto max-w-3xl space-y-4">
      <section className="rounded-xl border border-primary/20 bg-primary/[0.04] p-4">
        <div className="flex items-center justify-between gap-3">
          <div>
            <p className="text-sm font-semibold">{tx.practice.deckProgress}</p>
            <p className="mt-0.5 text-xs text-muted-foreground">{knownCount} {tx.practice.known} · {reviewCount} {tx.practice.review} · {cards.length - knownCount - reviewCount} {tx.practice.unseen}</p>
          </div>
          <span className="text-sm font-semibold text-primary">{Math.round((knownCount / Math.max(1, cards.length)) * 100)}%</span>
        </div>
        <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-muted">
          <div className="h-full rounded-full bg-emerald-500 transition-[width]" style={{ width: `${(knownCount / Math.max(1, cards.length)) * 100}%` }} />
        </div>
      </section>
      <section className="overflow-hidden rounded-2xl border border-border bg-card shadow-sm">
        <div className="flex items-center justify-between gap-2 border-b border-border px-4 py-3">
              <span className="rounded-full bg-primary/10 px-2.5 py-1 text-xs font-semibold text-primary">{tx.practice.card} {activeIndex + 1}/{cards.length}</span>
              <div className="text-right text-xs text-muted-foreground">
                {card.status && <p>{card.status === 'known' ? tx.practice.remembered : tx.practice.needReview}</p>}
                {card.nextReviewAt && <p className="mt-0.5">{tx.practice.nextReview}: {new Date(card.nextReviewAt).toLocaleDateString(language === 'vi' ? 'vi-VN' : 'en-US')}</p>}
              </div>
        </div>
            <button
              type="button"
              onClick={() => setRevealedCards((prev) => ({ ...prev, [key]: !prev[key] }))}
              className="flex min-h-[290px] w-full flex-col items-center justify-center bg-gradient-to-b from-background to-muted/20 px-8 py-10 text-center transition hover:bg-muted/30"
            >
              <span className="mb-5 text-xs font-semibold uppercase tracking-wider text-muted-foreground">{revealed ? tx.practice.answer : tx.practice.question}</span>
              <p className="max-w-2xl whitespace-pre-line text-lg font-semibold leading-relaxed">{revealed ? card.back : card.front}</p>
              {revealed && card.source && <p className="mt-5 text-xs text-muted-foreground">{tx.dynamic.source}: {card.source}</p>}
              <p className="mt-6 text-xs text-muted-foreground">{revealed ? tx.practice.clickForQuestion : tx.practice.clickToReveal}</p>
            </button>
            <div className="grid grid-cols-2 gap-2 border-t border-border p-4">
              <button
                type="button"
                onClick={() => markFlashcard(item, card, 'review')}
                disabled={Boolean(updatingCardKey)}
                className="rounded-lg border border-border px-3 py-2 text-sm font-medium hover:bg-muted disabled:opacity-50"
              >
                {tx.practice.needReview}
              </button>
              <button
                type="button"
                onClick={() => markFlashcard(item, card, 'known')}
                disabled={Boolean(updatingCardKey)}
                className="rounded-lg bg-emerald-600 px-3 py-2 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
              >
                {tx.practice.remembered}
              </button>
            </div>
      </section>
      <div className="flex items-center justify-between gap-3">
        <button
          type="button"
          onClick={() => setActiveIndex(activeIndex - 1)}
          disabled={activeIndex === 0}
          className="inline-flex items-center gap-1.5 rounded-lg border border-border px-3 py-2 text-sm font-medium hover:bg-muted disabled:opacity-40"
        >
          <ChevronDown className="h-4 w-4 rotate-90" />
          {tx.practice.previous}
        </button>
        <div className="flex max-w-[55%] gap-1 overflow-hidden">
          {cards.map((_, index) => (
            <button
              key={index}
              type="button"
              onClick={() => setActiveIndex(index)}
              className={`h-2 rounded-full transition-all ${index === activeIndex ? 'w-7 bg-primary' : 'w-2 bg-muted-foreground/25 hover:bg-muted-foreground/50'}`}
              aria-label={`${tx.dynamic.openCard} ${index + 1}`}
            />
          ))}
        </div>
        <button
          type="button"
          onClick={() => setActiveIndex(activeIndex + 1)}
          disabled={activeIndex === cards.length - 1}
          className="inline-flex items-center gap-1.5 rounded-lg border border-border px-3 py-2 text-sm font-medium hover:bg-muted disabled:opacity-40"
        >
          {tx.practice.next}
          <ChevronDown className="h-4 w-4 -rotate-90" />
        </button>
      </div>
    </div>
    );
  };

  const saveArtifactProgress = async (item: OutputItem, progress: Record<string, unknown>) => {
    if (item.artifact.kind !== 'markdown' && item.artifact.kind !== 'diagram') return;
    if (!item.artifact.artifactId) return;
    try {
      const updated = await apiClient.updateStudyArtifactProgress(item.artifact.artifactId, progress);
      setOutputs((current) => current.map((output) => output.id === item.id
        ? { ...output, meta: updated.meta }
        : output));
      void queryClient.invalidateQueries({ queryKey: QUERY_KEYS.learningAnalytics(workspaceId) });
      pushToast({ type: 'success', message: tx.messages.progressSaved });
    } catch (error) {
      pushToast({ type: 'error', message: error instanceof Error ? error.message : tx.messages.progressSaveFailed });
      throw error;
    }
  };

  const renderOutputContent = (item: OutputItem) => {
    if (item.artifact.kind === 'quiz') {
      return renderQuiz(item, item.artifact.questions);
    }
    if (item.artifact.kind === 'flashcards') {
      return renderFlashcards(item, item.artifact.cards);
    }
    return (
      <ArtifactViewer
        key={item.id}
        artifactId={(item.artifact.kind === 'markdown' || item.artifact.kind === 'diagram') ? item.artifact.artifactId : undefined}
        artifactType={item.type}
        title={item.title}
        content={item.content}
        payload={(item.meta?.render_payload ?? item.meta?.renderPayload) as ArtifactRenderPayload | undefined}
        outputLanguage={item.meta?.output_language === 'en' || item.meta?.outputLanguage === 'en' ? 'en'
          : item.meta?.output_language === 'vi' || item.meta?.outputLanguage === 'vi' ? 'vi' : undefined}
        sourceChunks={item.sourceChunks}
        showSources={false}
        initialProgress={(item.meta?.learning_progress ?? item.meta?.learningProgress) as ArtifactProgress | undefined}
        onProgress={(progress) => saveArtifactProgress(item, progress)}
      />
    );
  };

  const openOutputForStudy = (id: string) => {
    setSelectedOutputId(id);
    setStudyModalOpen(true);
  };

  const markOutputStudied = async (item: OutputItem) => {
    if ((item.artifact.kind !== 'markdown' && item.artifact.kind !== 'diagram') || !item.artifact.artifactId || markingStudied.current) return;
    const generation = sessionGeneration();
    markingStudied.current = true; setMarkingStudiedId(item.id);
    try {
      const updated = await apiClient.markStudyArtifact(item.artifact.artifactId, artifactLearningState({ studyStatus: item.meta?.study_status as { status?: string } }).selfReported ? 'in_progress' : 'completed');
      if (!isCurrentSession(generation) || localStorage.getItem('currentWorkspaceId') !== workspaceId) return;
      setOutputs(current => current.map(output => output.id === item.id ? { ...output, meta: updated.meta } : output));
      void queryClient.invalidateQueries({ queryKey: QUERY_KEYS.learningAnalytics(workspaceId) });
    } catch {
      if (isCurrentSession(generation) && localStorage.getItem('currentWorkspaceId') === workspaceId) pushToast({ type: 'error', message: tx.messages.progressSaveFailed });
    } finally { markingStudied.current = false; if (isCurrentSession(generation)) setMarkingStudiedId(null); }
  };

  const renderStudyHeaderActions = (item: OutputItem) => (
    <div className="flex shrink-0 gap-1">
      {(item.artifact.kind === 'markdown' || item.artifact.kind === 'diagram') && item.artifact.artifactId && <button type="button" className="workspace-icon-button" data-study-mark-complete
        disabled={Boolean(markingStudiedId)} aria-pressed={artifactLearningState({ studyStatus: item.meta?.study_status as { status?: string } }).selfReported}
        title={artifactLearningState({ studyStatus: item.meta?.study_status as { status?: string } }).selfReported ? (language === 'vi' ? 'Học lại' : 'Study again') : (language === 'vi' ? 'Đánh dấu đã học' : 'Mark studied')}
        aria-label={language === 'vi' ? 'Đánh dấu đã học' : 'Mark studied'} onClick={() => void markOutputStudied(item)}>
        {markingStudiedId === item.id ? <Loader2 size={15} className="animate-spin" /> : <CheckCircle2 size={15} className={artifactLearningState({ studyStatus: item.meta?.study_status as { status?: string } }).selfReported ? 'text-primary' : ''} />}
      </button>}
      {item.artifact.kind === 'flashcards' && (
        <button
          type="button"
          onClick={() => void resetFlashcards(item)}
          disabled={resettingDeckId === item.id}
          className="rounded-lg border border-border p-1.5 text-muted-foreground hover:bg-muted disabled:opacity-50"
          title={tx.dynamic.resetFlashcards}
          aria-label={tx.dynamic.resetFlashcards}
        >
          <RefreshCw className={`h-4 w-4 ${resettingDeckId === item.id ? 'animate-spin' : ''}`} />
        </button>
      )}
      <button
        type="button"
        onClick={() => saveToNotebook(item)}
        disabled={savingNotebookId === item.id || item.notebookSaved}
        className="rounded-lg border border-border p-1.5 text-muted-foreground hover:bg-muted disabled:opacity-50"
        title={tx.saveNotebook}
        aria-label={tx.saveNotebook}
      >
        {savingNotebookId === item.id ? <Loader2 className="h-4 w-4 animate-spin" /> : <NotebookPen className="h-4 w-4" />}
      </button>
      <button
        type="button"
        onClick={() => void downloadOutput(item)}
        disabled={Boolean(downloadingOutputId) || !item.persisted || Boolean(item.status)}
        className="rounded-lg border border-border p-1.5 text-muted-foreground hover:bg-muted disabled:opacity-50"
        title={`${tx.downloadResult}${downloadingOutputId === item.id ? ` (${downloadProgress[item.id] || 0}%)` : ''}`}
        aria-label={tx.downloadResult}
      >
        {downloadingOutputId === item.id
          ? <span className="min-w-5 text-[10px] font-semibold tabular-nums">{downloadProgress[item.id] || 0}%</span>
          : <Download className="h-4 w-4" />}
      </button>
      <button
        type="button"
        onClick={() => setPendingDelete(item)}
        disabled={deletingOutputId === item.id}
        className="rounded-lg border border-border p-1.5 text-red-500 hover:bg-red-500/10 disabled:opacity-50"
        title={tx.deleteResult}
        aria-label={tx.deleteResult}
      >
        {deletingOutputId === item.id ? <Loader2 className="h-4 w-4 animate-spin" /> : <Trash2 className="h-4 w-4" />}
      </button>
    </div>
  );

  const dockContent = (
    <div className={`study-surface study-${surface}`} data-study-surface={surface}>
      {surface === 'chat' ? <>
        <div className="studio-actions" data-testid="study-task-grid" tabIndex={0} role="region" aria-label={language === 'vi' ? 'Tác vụ học tập' : 'Learning tasks'}>
          {localizedTransformations.map(task => {
            const Icon = task.icon;
            return <button type="button" key={task.id} data-study-action={task.id} data-study-actions={task.id}
              className="studio-action" aria-pressed={activeAction === task.id} title={task.title}
              onClick={() => { selectTask(task.id); setConfigPopoverOpen(true); }}>
              <Icon size={18} strokeWidth={1.6} /><span>{task.shortTitle}</span>
            </button>;
          })}
        </div>
        <Dialog open={configPopoverOpen} onOpenChange={setConfigPopoverOpen}>
          <ConfigDialogContent className="max-h-[90dvh] w-[calc(100%-2rem)] max-w-lg overflow-y-auto rounded-lg" aria-describedby="studio-config-description" data-study-config>
            <DialogTitle>{current.title}</DialogTitle>
            <DialogDescription id="studio-config-description" className="sr-only">{current.title}</DialogDescription>
            <div className="studio-options">
              <label>{tx.chooseModel}
                <Select value={selectedModel} onValueChange={setSelectedModel}><SelectTrigger data-study-model aria-label={tx.chooseModel}><SelectValue /></SelectTrigger><SelectContent className="studio-select-menu">
                  <SelectItem value="auto">{tx.autoModel}</SelectItem>
                  {selectedModel !== 'auto' && !models.some(model => model.id === selectedModel) && <SelectItem value={selectedModel} disabled>{selectedModel}</SelectItem>}
                  {getDisplayModels(models).map(model => <SelectItem key={model.id} value={model.id} disabled={!model.available}>{getModelDisplayName(model)}</SelectItem>)}
                </SelectContent></Select>
              </label>
              <label>{tx.outputLanguage}<Select value={outputLanguage} onValueChange={value => setOutputLanguageOverride(value as 'vi' | 'en')}><SelectTrigger data-study-language aria-label={tx.outputLanguage}><SelectValue /></SelectTrigger><SelectContent className="studio-select-menu"><SelectItem value="vi">Tiếng Việt</SelectItem><SelectItem value="en">English</SelectItem></SelectContent></Select></label>
              {activeAction === 'summary' && <label>{tx.summaryLevel}<Select value={summaryLevel} onValueChange={value => { const level = value as SummaryLevel; setSummaryLevel(level); setInstruction(localizedSummaryPrompt(level)); }}><SelectTrigger data-study-summary-level aria-label={tx.summaryLevel}><SelectValue /></SelectTrigger><SelectContent className="studio-select-menu">{localizedSummaryLevels.map(level => <SelectItem key={level.id} value={level.id}>{level.label}</SelectItem>)}</SelectContent></Select></label>}
              {current.requiresCount && <label>{tx.quantity}<input type="number" min={3} max={activeAction === 'flashcards' ? 30 : 20} value={count} onChange={event => setCount(Math.max(3, Math.min(activeAction === 'flashcards' ? 30 : 20, Number(event.target.value) || 3)))} /></label>}
              {activeAction === 'mock_exam' && <div className="grid grid-cols-2 gap-3"><label>{tx.multipleChoice}<input type="number" min={1} max={30} value={mockExamChoiceCount} onChange={event => setMockExamChoiceCount(Math.max(1, Math.min(30, Number(event.target.value) || 1)))} /></label><label>{tx.essay}<input type="number" min={1} max={10} value={mockExamEssayCount} onChange={event => setMockExamEssayCount(Math.max(1, Math.min(10, Number(event.target.value) || 1)))} /></label></div>}
              <details open>
                <summary className="cursor-pointer text-sm font-medium">{tx.sourceLibrary} · {selectedDocumentIds.length}</summary>
                <div className="mt-3 flex items-center gap-2">
                  <button type="button" data-study-select-all onClick={allVisibleDocumentsSelected ? clearSelectedDocuments : selectAllDocuments} className="text-xs text-primary">{allVisibleDocumentsSelected ? tx.clearSelection : tx.selectAll}</button>
                  <Link to="/knowledge" className="ml-auto text-xs text-primary">{tx.openLibrary}</Link>
                  <button type="button" onClick={() => void loadInitialData(workspaceId, true)} className="workspace-icon-button" aria-label={tx.refresh} title={tx.refresh}><RefreshCw size={14} className={loadingDocs ? 'animate-spin' : ''} /></button>
                </div>
                <label className="mt-2"><span className="sr-only">{tx.searchSources}</span><input type="search" value={sourceSearch} onChange={event => setSourceSearch(event.target.value)} placeholder={tx.searchSources} className="w-full rounded-md border border-border bg-background px-2 py-1.5 text-xs" /></label>
                <label className="mt-2"><span className="sr-only">{tx.filterByCategory}</span><Select value={selectedCategoryId || '__all__'} onValueChange={value => setSelectedCategoryId(value === '__all__' ? null : value)}><SelectTrigger data-study-category aria-label={tx.filterByCategory}><SelectValue /></SelectTrigger><SelectContent className="studio-select-menu"><SelectItem value="__all__">{tx.allCategories}</SelectItem><SelectItem value="uncategorized">{tx.uncategorized}</SelectItem>{categories.map(category => <SelectItem key={category.id} value={category.id}>{category.name}</SelectItem>)}</SelectContent></Select></label>
                <div className="mt-2 max-h-40 overflow-y-auto">{filteredDocuments.map(doc => <label key={doc.id} className="!flex min-w-0 items-center gap-2 py-2"><input type="checkbox" className="shrink-0" data-study-source={doc.id} checked={selectedDocumentIds.includes(doc.id)} disabled={!isReadyDocument(doc)} onChange={() => toggleDocument(doc)} /><span className="min-w-0 truncate" title={documentTitle(doc)}>{documentTitle(doc)}</span></label>)}{!filteredDocuments.length && <p className="py-3 text-xs text-muted-foreground">{tx.noSources}</p>}</div>
              </details>
              <details><summary className="cursor-pointer text-sm">{tx.manualContent}</summary><label className="mt-2"><span className="sr-only">{tx.manualContent}</span><textarea rows={4} value={manualText} onChange={event => setManualText(event.target.value)} placeholder={tx.manualContentPlaceholder} /></label></details>
              <details><summary className="cursor-pointer text-sm">{tx.aiInstruction}</summary><label className="mt-2"><span className="sr-only">{tx.aiInstruction}</span><textarea rows={6} value={instruction} onChange={event => setInstruction(event.target.value)} /></label></details>
              <button type="button" data-study-submit onClick={() => void runTransformation()} disabled={creatingRun || loadingDocs} className="notebook-primary">{creatingRun ? <Loader2 size={16} className="animate-spin" /> : <Sparkles size={16} />}{tx.create} {current.shortTitle}</button>
            </div>
          </ConfigDialogContent>
        </Dialog>
      </> : <div className="mb-4 flex items-center justify-between gap-3"><h2 className="text-base font-medium">{language === 'vi' ? 'Sản phẩm học tập' : 'Learning products'}</h2><Link to="/chat?study=1" className="inline-flex items-center gap-1.5 text-sm text-primary"><Plus size={15} />{language === 'vi' ? 'Tạo' : 'Create'}</Link></div>}
      <section className="studio-result-section">
        <header className="flex items-center justify-between gap-2 border-b border-border pb-2">
          <h2 className="!text-sm font-medium">{surface === 'chat' ? (language === 'vi' ? 'Kết quả' : 'Results') : (language === 'vi' ? 'Đã tạo' : 'Created')} <span className="ml-1 text-xs font-normal text-muted-foreground">{outputs.length}</span></h2>
          <div className="flex items-center gap-1">
            {resultSelectionMode && <><span className="text-xs text-muted-foreground">{selectedResultIds.size}</span><button type="button" onClick={toggleAllResults} className="workspace-icon-button" title={t.common.selectAll} aria-label={t.common.selectAll}><Check size={14} /></button><button type="button" onClick={() => setBulkResultDeleteOpen(true)} disabled={!selectedResultIds.size || bulkDeletingResults} className="workspace-icon-button" title={t.common.deleteSelected} aria-label={t.common.deleteSelected}><Trash2 size={14} /></button></>}
            <button type="button" onClick={() => { setResultSelectionMode(!resultSelectionMode); setSelectedResultIds(new Set()); }} className="workspace-icon-button" disabled={!deletableOutputs.length} title={resultSelectionMode ? t.common.cancel : t.common.selectItems} aria-label={resultSelectionMode ? t.common.cancel : t.common.selectItems}>{resultSelectionMode ? <X size={15} /> : <ListChecks size={15} />}</button>
            <button type="button" onClick={() => void loadInitialData(workspaceId, true)} className="workspace-icon-button" title={tx.refresh} aria-label={tx.refresh}><RefreshCw size={14} className={loadingDocs ? 'animate-spin' : ''} /></button>
          </div>
        </header>
        <div className="studio-results-scroll" tabIndex={0} role="region" aria-label={language === 'vi' ? 'Kết quả tác vụ' : 'Task results'}>
        <div className={surface === 'library' ? 'studio-library-results' : ''}>
          {outputs.map(item => {
            const config = configById.get(item.type);
            const Icon = config?.icon || FileText;
            const pending = item.status === 'pending';
            const failed = item.status === 'failed';
            const canDelete = !pending && Boolean(resultDeleteRef(item));
            return <article key={item.id} className="studio-result" data-study-result={item.id}>
              {resultSelectionMode && canDelete && <input type="checkbox" checked={selectedResultIds.has(item.id)} onChange={() => toggleResultSelection(item.id)} aria-label={`${t.common.selected}: ${item.title}`} />}
              <span className="shrink-0 text-primary">{pending ? <Loader2 size={17} className="animate-spin" /> : <Icon size={17} />}</span>
              <button type="button" className="min-w-0 flex-1 text-left" disabled={pending || failed} onClick={() => openOutputForStudy(item.id)}>
                <span className="block truncate text-xs font-medium">{item.title}</span>
                <span className={`mt-1 block text-[11px] ${failed ? 'text-destructive' : 'text-muted-foreground'}`}>{pending ? `${item.stage || tx.stages.processing} · ${item.progress || 0}%` : failed ? (item.error || tx.stages.failed) : formatDate(item.createdAt)}</span>
                {pending && <progress className="mt-2 h-1 w-full accent-primary" max={100} value={item.progress || 0} />}
              </button>
              {item.persisted && !pending && !failed && <button type="button" data-study-download={item.id} onClick={() => void downloadOutput(item)} disabled={Boolean(downloadingOutputId)} className="workspace-icon-button" aria-label={`${tx.downloadResult}: ${item.title}`} title={`${tx.downloadResult}${downloadingOutputId === item.id ? ` (${downloadProgress[item.id] || 0}%)` : ''}`}>
                {downloadingOutputId === item.id ? <Loader2 size={14} className="animate-spin" /> : <Download size={14} />}
              </button>}
              {failed && item.runId && <button type="button" onClick={() => void retryTransformation(item)} disabled={creatingRun} className="workspace-icon-button" aria-label={tx.retry} title={tx.retry}><RotateCcw size={14} /></button>}
              {!resultSelectionMode && <button type="button" onClick={() => setPendingDelete(item)} disabled={deletingOutputId === item.id} className="workspace-icon-button" title={pending ? tx.cancelTask : tx.deleteResult} aria-label={pending ? tx.cancelTask : tx.deleteResult}><Trash2 size={14} /></button>}
            </article>;
          })}
          {!outputs.length && <div className="flex flex-col items-center gap-3 py-10 text-xs text-muted-foreground"><Layers3 size={25} strokeWidth={1.3} /><span>{loadingDocs ? (language === 'vi' ? 'Đang tải…' : 'Loading…') : (language === 'vi' ? 'Chưa có kết quả' : 'No results yet')}</span></div>}
        </div>
        </div>
      </section>
      {surface === 'library' && studyModalOpen && selectedOutput && (
        <Dialog open={studyModalOpen} onOpenChange={setStudyModalOpen}>
          <DialogPortal>
            <DialogOverlay className="bg-black/55 backdrop-blur-sm" />
            <DialogContent
              aria-modal="true"
              className="fixed left-1/2 top-1/2 z-50 flex max-h-[90vh] w-[calc(100%-2rem)] max-w-6xl min-h-0 -translate-x-1/2 -translate-y-1/2 flex-col overflow-hidden rounded-xl border border-border bg-background shadow-2xl"
            >
              <div className="flex items-start justify-between gap-3 border-b border-border p-4">
                <div className="min-w-0">
                  <p className="text-xs font-semibold uppercase tracking-wide text-primary">{tx.learnNow}</p>
                  <DialogTitle className="truncate text-lg font-bold">{selectedOutput.title}</DialogTitle>
                  <DialogDescription className="text-sm text-muted-foreground">
                    {formatDate(selectedOutput.createdAt)} · {configById.get(selectedOutput.type)?.title}
                    {selectedOutput.meta?.model_used || selectedOutput.meta?.modelUsed
                      ? ` · ${selectedOutput.meta?.model_used || selectedOutput.meta?.modelUsed}`
                      : ''}
                    {selectedOutput.sourceChunks.length ? ` · ${selectedOutput.sourceChunks.length} ${tx.dynamic.sourceUnit}` : ''}
                  </DialogDescription>
                </div>
                <div className="flex shrink-0 items-center gap-1.5">
                  {renderStudyHeaderActions(selectedOutput)}
                  <button
                    type="button"
                    onClick={() => setStudyModalOpen(false)}
                    className="rounded-lg border border-border px-2.5 py-1.5 text-sm font-semibold text-muted-foreground transition hover:bg-muted"
                    aria-label={tx.closeViewer}
                  >
                    <X className="h-4 w-4" aria-hidden="true" />
                  </button>
                </div>
              </div>
              <div className={`scrollbar-thin min-h-0 overflow-y-auto p-4 ${selectedOutput.type === 'five_min_lesson' ? 'flex-initial' : 'flex-1'}`}>
                {renderOutputContent(selectedOutput)}
              </div>
            </DialogContent>
          </DialogPortal>
        </Dialog>
      )}

      <AlertDialog open={bulkResultDeleteOpen} onOpenChange={setBulkResultDeleteOpen}>
        <AlertDialogContent className="max-w-sm">
          <AlertDialogHeader>
            <AlertDialogTitle>{t.common.bulkDeleteTitle}</AlertDialogTitle>
            <AlertDialogDescription>{tx.bulkDeleteDescription}</AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel disabled={bulkDeletingResults}>{t.common.cancel}</AlertDialogCancel>
            <AlertDialogAction
              onClick={(event) => {
                event.preventDefault();
                void deleteSelectedResults();
              }}
              disabled={selectedResultIds.size === 0 || bulkDeletingResults}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {bulkDeletingResults ? t.common.deleting : `${t.common.delete} ${selectedResultIds.size}`}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>

      <AlertDialog open={Boolean(pendingDelete)} onOpenChange={(open) => !open && setPendingDelete(null)}>
        <AlertDialogContent className="max-w-sm">
          <AlertDialogHeader>
            <AlertDialogTitle>{pendingDelete?.status === 'pending' ? tx.cancelTask : tx.deleteResultQuestion}</AlertDialogTitle>
            <AlertDialogDescription>
              {tx.deleteResultDescription}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel>{tx.practice.cancel}</AlertDialogCancel>
            <AlertDialogAction
              onClick={() => pendingDelete && void deleteOutput(pendingDelete)}
              className="bg-destructive text-destructive-foreground hover:bg-destructive/90"
            >
              {tx.deleteResult}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );

  const closeOutputTab = (id: string) => {
    setOpenOutputIds(ids => ids.filter(item => item !== id));
    if (selectedOutputId === id) {
      const remaining = openOutputs.filter(item => item.id !== id);
      setSelectedOutputId(remaining.at(-1)?.id || null);
      setStudyModalOpen(remaining.length > 0);
    }
  };
  const centerContent = hasTabs && <div className={`study-center-view${resultActive ? ' is-active' : ''}`}>
    <StudyResultTabs items={openOutputs} activeId={resultActive ? selectedOutputId : null} onSelect={openOutputForStudy} onClose={closeOutputTab} onChat={() => setStudyModalOpen(false)} onShowStudio={onShowStudio} homeLabel={homeLabel} homePanelId={homePanelId} />
    {resultActive && selectedOutput && <section className="study-center-result" data-study-viewer role="tabpanel" id={`panel-${selectedOutput.id}`} aria-labelledby={`tab-${selectedOutput.id}`} tabIndex={0}>
      <header className="study-result-header">
        <h2 className="min-w-0 flex-1 text-sm font-normal" title={selectedOutput.title}>{selectedOutput.title}</h2>
        {renderStudyHeaderActions(selectedOutput)}
      </header>
      <div className="study-result-content" data-result-type={selectedOutput.type}>{renderOutputContent(selectedOutput)}</div>
    </section>}
  </div>;
  return <>
    {dockHost === undefined ? dockContent : dockHost && createPortal(dockContent, dockHost)}
    {surface === 'chat' && !onOpenActivity && viewerHost && createPortal(centerContent, viewerHost)}
  </>;
}
